extends SceneTree
# Headless: the end of a match (docs/END_SCREEN.md).
# - MatchStats takes what is there at the start as starting units; a unit added later is made, a unit or building
#   killed is lost by its side and killed or razed by the other, and resources a side gains and loses are collected
#   and spent, while goods moved between its own stores are neither.
# - An outcome stops the numbers; a moment later the banner says VICTORY with the reason and the match's length.
# - S opens the score screen: the Summary has both sides' numbers, the Units tab lists the kind killed, the keys 1 to 5
#   choose the tabs, and the graph has its points. Esc keeps playing, with a Score screen button to come back.
# - A DEFEAT line reads as a defeat, in red.
const EndScreen := preload("res://scripts/ui/end_screen.gd")
var game: Node
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
func press(keycode: Key) -> void:
	for pressed in [true,false]:
		var event := InputEventKey.new()
		event.keycode = keycode
		event.physical_keycode = keycode
		event.pressed = pressed
		root.push_input(event)
func frames(count: int) -> void:
	for i in range(count): await process_frame
func run() -> void:
	game = load("res://scenes/maps/balanced_skirmish.tscn").instantiate()
	root.add_child(game)
	await frames(3)
	# No AI or outcome checks of its own get in the way: this test decides the outcome.
	game.set_process(false)
	for name_ in ["EnemyPlayer","PlayerAI"]:
		var ai = game.get_node_or_null(name_)
		if ai != null: ai.process_mode = Node.PROCESS_MODE_DISABLED
	var end = game.get_node("Interface/EndScreen")
	var stats = end.get_node("Stats")
	if not check(stats.running and not end.visible,"The numbers should start with the match, and the end screen stay hidden"): return
	if not check(MatchStatsTotal(stats.teams.player.made) == 0 and MatchStatsTotal(stats.teams.enemy.made) == 0,"Starting units should not count as made"): return

	# A unit added later is made.
	var own: Node3D = null
	var foe: Node3D = null
	for unit in get_nodes_in_group("units"):
		if own == null and unit.team == "player" and unit.get("unit_stats") != null: own = unit
		if foe == null and unit.team == "enemy" and unit.get("unit_stats") != null: foe = unit
	if not check(own != null and foe != null,"The map should have a unit on each side"): return
	var extra: Node3D = load(own.scene_file_path).instantiate()
	extra.team = "player"
	own.get_parent().add_child(extra)
	extra.global_position = own.global_position+Vector3(3,0,3)
	await frames(2)
	stats.sample()
	var made_name: String = stats.name_of(extra)
	if not check(int(stats.teams.player.made.get(made_name,0)) == 1,"A unit added after the start should be made: %s" % stats.teams.player.made): return

	# A unit killed: lost by its side, killed by the other.
	var foe_name: String = stats.name_of(foe)
	foe.take_damage(100000)
	await frames(2)
	if not check(int(stats.teams.enemy.lost.get(foe_name,0)) == 1 and int(stats.teams.player.killed.get(foe_name,0)) == 1,"A unit killed should be lost by its side and killed by the other: %s %s" % [stats.teams.enemy.lost,stats.teams.player.killed]): return

	# A building destroyed: lost by its side, razed by the other.
	var building: Node3D = null
	# The map starts the enemy with no building of its own: it takes a mine, as a capture would.
	for node in get_nodes_in_group("mines"):
		if node.get("team") == "neutral" and node.get("health") is int: building = node; break
	if building != null: building.team = "enemy"
	if not check(building != null,"The map should have an enemy building"): return
	if true:
		var building_name: String = stats.name_of(building)
		building.health = 0
		building.queue_free()
		await frames(2)
		if not check(int(stats.teams.enemy.buildings_lost.get(building_name,0)) == 1 and int(stats.teams.player.razed.get(building_name,0)) == 1,"A building destroyed should be lost and razed: %s %s" % [stats.teams.enemy.buildings_lost,stats.teams.player.razed]): return

	# Resources gained are collected, resources gone are spent, and a move between stores is neither.
	var depots: Array = []
	for depot in get_nodes_in_group("depots"):
		if depot.team == "player": depots.append(depot)
	stats.sample()
	var before_iron: int = stats.teams.player.collected[&"iron"]
	var before_spent: int = stats.teams.player.spent[&"iron"]
	var store: ResourceStockpile = depots[0].stockpile
	store.deposit(&"iron",120)
	stats.sample()
	if not check(stats.teams.player.collected[&"iron"]-before_iron == 120,"Iron gained should be collected: %d" % (stats.teams.player.collected[&"iron"]-before_iron)): return
	store.spend({&"iron": 50})
	stats.sample()
	if not check(stats.teams.player.spent[&"iron"]-before_spent == 50,"Iron spent should count as spent"): return
	# Into a worker's hands is a move, not a gain or a loss.
	var worker: Node3D = null
	for unit in get_nodes_in_group("units"):
		if unit.team == "player" and unit.get("cargo") is int and int(unit.cargo) == 0 and unit.get("can_gather") == true: worker = unit; break
	if not check(worker != null,"The map should have an idle player worker"): return
	if true:
		var collected: int = stats.teams.player.collected[&"iron"]
		var spent: int = stats.teams.player.spent[&"iron"]
		store.withdraw(&"iron",10)
		worker.cargo_kind = &"iron"
		worker.cargo = 10
		stats.sample()
		if not check(stats.teams.player.collected[&"iron"] == collected and stats.teams.player.spent[&"iron"] == spent,"Goods moved into a worker's hands should be neither collected nor spent"): return
		worker.cargo = 0

	# The outcome: the numbers stop, and the banner follows a moment later.
	await create_timer(0.3).timeout
	game.outcome = "VICTORY — the enemy has nothing left."
	await frames(2)
	if not check(not stats.running and stats.outcome == game.outcome and not end.visible,"The outcome should stop the numbers, before the banner shows"): return
	var length: float = stats.time
	await create_timer(EndScreen.BANNER_DELAY+0.3).timeout
	if not check(is_equal_approx(stats.time,length),"The clock should stop with the outcome"): return
	if not check(end.visible and end.get_node("Banner").visible and not end.get_node("Score").visible,"The banner should show a moment after the outcome"): return
	if not check(end.get_node("%Title").text == "VICTORY" and end.get_node("%Reason").text == "The enemy has nothing left." and end.get_node("%MatchLine").text == EndScreen.clock(length),"The banner should read VICTORY, the reason and the length: %s / %s / %s" % [end.get_node("%Title").text,end.get_node("%Reason").text,end.get_node("%MatchLine").text]): return

	# S: the score screen.
	press(KEY_S)
	await frames(2)
	if not check(end.get_node("Score").visible and not end.get_node("Banner").visible and end.get_node("%SummaryPage").visible,"S should open the score screen on its Summary"): return
	var summary: GridContainer = end.get_node("%SummaryGrid")
	if not check(summary.get_child_count() == 3*(EndScreen.SUMMARY.size()+1),"The Summary should have a row for each line: %d cells" % summary.get_child_count()): return
	var texts: Array[String] = []
	for cell in summary.get_children(): texts.append(cell.text)
	var row := texts.find("Units killed")
	if not check(row >= 0 and texts[row+1] == "1" and texts[row+2] == "0","The Summary should count the kill for the player: %s" % [texts.slice(row,row+3)]): return
	var units_texts: Array[String] = []
	for cell in end.get_node("%UnitsGrid").get_children():
		if cell is Label: units_texts.append(cell.text)
	if not check(foe_name in units_texts and made_name in units_texts,"The Units tab should list the kinds made and killed: %s" % [units_texts]): return
	for i in range(EndScreen.TABS.size()):
		press([KEY_1,KEY_2,KEY_3,KEY_4,KEY_5][i])
		await frames(1)
		var shown: Array[String] = []
		for name_ in EndScreen.TABS:
			if end.get_node("%"+name_+"Page").visible: shown.append(name_)
		if not check(shown == [EndScreen.TABS[i]] and end.get_node("%Tab"+EndScreen.TABS[i]).button_pressed,"Key %d should show the %s tab alone: %s" % [i+1,EndScreen.TABS[i],shown]): return
	var graph = end.get_node("%Graph")
	if not check(graph.timeline.size() >= 2 and graph.top() >= 1.0,"The graph should have its points"): return
	end.get_node("%SeriesWorkers").pressed.emit()
	if not check(graph.series == "workers","The series buttons should change the graph"): return
	if not check(not end.get_node("%WatchReplay").visible,"With no replay recorded there should be no Watch replay"): return

	# Esc: back to the game, with the way back to the numbers.
	press(KEY_ESCAPE)
	await frames(2)
	if not check(not end.get_node("Score").visible and not end.get_node("Dim").visible and end.get_node("%Reopen").visible,"Esc should go back to the game, with the Score screen button"): return
	end.get_node("%Reopen").pressed.emit()
	if not check(end.get_node("Score").visible and end.get_node("%GraphsPage").visible,"The Score screen button should bring the numbers back on the last tab"): return

	# A defeat reads as one, in red.
	stats.outcome = "DEFEAT — no units or local production funds remaining."
	end._on_finished()
	end.show_banner()
	if not check(end.get_node("%Title").text == "DEFEAT" and end.get_node("%Title").get_theme_color(&"font_color") == EndScreen.LOSS_COLOUR and end.get_node("%Reason").text == "No units or local production funds remaining.","A DEFEAT line should read as a defeat, in red"): return
	print("END_SCREEN_TEST_PASSED")
	quit(0)
static func MatchStatsTotal(tally: Dictionary) -> int:
	var sum := 0
	for key in tally: sum += int(tally[key])
	return sum
