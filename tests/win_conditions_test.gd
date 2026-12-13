extends SceneTree
# Headless: the official win conditions (docs/END_SCREEN.md).
# - A side stays in the match while it has a building; losing its last one loses the match, for the enemy (VICTORY)
#   and for the player (DEFEAT). A side that never had a building is not beaten by having none. Farms, track and
#   anything that moves (deployed trucks, a pitched Hearth-Wain, a Sky-Pavilion) do not keep a side in.
# - Conceding loses it too: the AI concedes with no headquarters, nothing to found one and a token army; the player
#   surrenders from the pause menu with two clicks. The first outcome stands.
# - Spectating, the line names the winning AI.
# - The end screen takes the player's faction's look: the Knights' cobalt panels and their motto; the tabs read
#   without numbers.
const EndScreen := preload("res://scripts/ui/end_screen.gd")
var game: Node
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
func frames(count: int) -> void:
	for i in range(count): await process_frame
func load_game(map := "balanced_skirmish") -> void:
	if game != null:
		game.free()
		await frames(2)
	game = load("res://scenes/maps/%s.tscn" % map).instantiate()
	root.add_child(game)
	await frames(3)
	game.set_process(false)
	for name_ in ["EnemyPlayer","PlayerAI"]:
		var ai = game.get_node_or_null(name_)
		if ai != null: ai.process_mode = Node.PROCESS_MODE_DISABLED
func buildings(team: String) -> Array:
	return (get_nodes_in_group("selectable_buildings")+get_nodes_in_group("construction_plans")).filter(func(node): return node.get("team") == team)
func run() -> void:
	await load_game()
	# The enemy starts with no building: none is not a loss until it has had one.
	if not check(buildings("enemy").is_empty() and game.has_buildings("player"),"Balanced should start the enemy with no building and the player with one"): return
	game._process(0)
	if not check(game.outcome.is_empty(),"A side that has not yet built should not lose for having no building: %s" % game.outcome): return
	# It takes a mine, then loses it.
	var mine: Node3D = null
	for node in get_nodes_in_group("mines"):
		if node.get("team") == "neutral" and node.get("health") is int and node.is_in_group("selectable_buildings"): mine = node; break
	if not check(mine != null,"The map should have a neutral mine"): return
	mine.team = "enemy"
	game._process(0)
	if not check(game.outcome.is_empty() and game.has_buildings("enemy"),"A side with a building is in the match"): return
	mine.health = 0
	if not check(not game.has_buildings("enemy"),"A building at no health should not count"): return
	game._process(0)
	if not check(game.outcome == "VICTORY — the enemy has no buildings left.","Losing the enemy's last building: '%s'" % game.outcome): return
	# The first outcome stands.
	game.concede("player")
	if not check(game.outcome.begins_with("VICTORY"),"A later concession should not change the outcome: %s" % game.outcome): return

	# The player losing every real building, with only things that are not buildings for this left: a Farm, a deployed
	# Cargo truck, a pitched Hearth-Wain, a Depot Truck and a Sky-Pavilion.
	game.outcome = ""
	var home: Vector3 = buildings("player")[0].global_position
	for node in buildings("player"): node.free()
	await frames(1)
	var farm: Node3D = load("res://scenes/gameplay/farm.tscn").instantiate()
	farm.team = "player"
	farm.position = home
	game.get_node("Entities/Buildings").add_child(farm)
	farm.set_process(false)
	var movers := []
	for path in ["cargo_vehicle","hearth_wain","depot_truck","sky_pavilion"]:
		var unit: Node3D = load("res://scenes/gameplay/%s.tscn" % path).instantiate()
		unit.team = "player"
		unit.position = home+Vector3(6.0*movers.size()+6.0,0,6)
		game.get_node("Entities/Units").add_child(unit)
		unit.set_process(false)
		unit.set_physics_process(false)
		if "deployed" in unit: unit.deployed = true
		movers.append(unit)
	await frames(1)
	if not check(farm.is_in_group("selectable_buildings") and farm.health > 0,"The Farm should stand as a building that can be attacked"): return
	for node in [farm]+movers:
		if not check(not game.counts_as_building(node),"%s should not keep a side in the match" % node.name): return
	var site: Node = load("res://scenes/gameplay/construction_plan.tscn").instantiate()
	site.kind = &"farm"
	if not check(not game.counts_as_building(site),"A Farm site should not keep a side in the match"): return
	site.kind = &"house"
	if not check(game.counts_as_building(site),"Another building's site should keep a side in the match"): return
	site.free()
	if not check(not game.has_buildings("player"),"A Farm, deployed trucks, a pitched Wain and a Sky-Pavilion are not buildings"): return
	game._process(0)
	if not check(game.outcome == "DEFEAT — you have no buildings left.","Losing the player's last real building: '%s'" % game.outcome): return

	# The AI concedes when the match is lost in all but name (Two Lakes starts it with its AI and a Depot).
	await load_game("lakes_skirmish")
	var ai = game.enemy_player()
	if not check(ai != null and ai.home() != null and not ai.should_concede(),"The enemy AI at the start should play on"): return
	for depot in get_nodes_in_group("depots"):
		if depot.team == ai.team: depot.free()
	if not check(not ai.should_concede(),"With its Depot gone but workers left the AI should play on"): return
	var trucks: Array = ai.own_units().filter(func(unit): return unit.get("is_depot_truck") == true or unit.get("can_gather") == true)
	if not check(not trucks.is_empty(),"The enemy should start with workers"): return
	for unit in trucks: unit.free()
	var army: Array = ai.own_units().filter(func(unit): return EndScreen.MatchStats.ReplayRecorder.role_of(unit) == "army")
	if army.size() > ai.CONCEDE_ARMY:
		if not check(not ai.should_concede(),"An army of %d should play on" % army.size()): return
		for i in range(army.size()-ai.CONCEDE_ARMY): army[i].free()
	if not check(ai.should_concede(),"No headquarters, nothing to found one and a token army: the AI should concede"): return
	ai.think()
	if not check(ai.defeated and game.outcome == "VICTORY — the enemy concedes.","The AI conceding: '%s'" % game.outcome): return

	# The player surrenders from the pause menu: the first click asks, the second concedes.
	await load_game("lakes_skirmish")
	var pause = game.get_node("Interface/PauseMenu")
	pause.open()
	if not check(pause.get_node("%Surrender").visible and pause.get_node("%Surrender").text == pause.SURRENDER_TEXT,"The pause menu should offer Surrender in a match against an AI"): return
	pause.get_node("%Surrender").pressed.emit()
	if not check(game.outcome.is_empty() and pause.visible and pause.get_node("%Surrender").text == pause.SURRENDER_SURE,"The first click should ask again"): return
	pause.close()
	pause.open()
	if not check(pause.get_node("%Surrender").text == pause.SURRENDER_TEXT,"Opening the menu again should ask from the start"): return
	pause.get_node("%Surrender").pressed.emit()
	pause.get_node("%Surrender").pressed.emit()
	if not check(game.outcome == "DEFEAT — you surrendered." and not pause.visible and not paused,"The second click should concede and close the menu: '%s'" % game.outcome): return
	pause.open()
	if not check(not pause.get_node("%Surrender").visible,"A decided match has nothing to surrender"): return
	pause.close()

	# The end screen, in the Knights' look.
	var end = game.get_node("Interface/EndScreen")
	end.get_node("Stats").finish(game.outcome)
	end.show_banner()
	if not check(end.get_node("%Motto").text == "SYSTEMS LOST" and end.get_node("%Title").text == "DEFEAT","A Cyborg defeat: %s" % end.get_node("%Motto").text): return
	var own_panel: StyleBox = end.get_node("Banner/Panel").get_theme_stylebox(&"panel")
	var setup = root.get_node("MatchSetup")
	setup.configured = true
	setup.factions = {"player": &"arthurian_knights", "enemy": &"cyborgs"}
	end.winner = "player"
	end.show_score()
	end.show_banner()
	if not check(end.get_node("%Motto").text == "THE REALM PREVAILS" and end.get_node("%Title").get_theme_color(&"font_color") == EndScreen.KNIGHTS_WIN_COLOUR,"A Knights victory: %s" % end.get_node("%Motto").text): return
	if not check(end.get_node("Banner/Panel").get_theme_stylebox(&"panel") == end.knights_panel and end.get_node("Score/Panel").get_theme_stylebox(&"panel") == end.knights_panel and end.get_node("%Pages").get_theme_stylebox(&"panel") == end.knights_page,"The Knights' panels should be shown"): return
	if not check(end.get_node("%TabSummary").get_theme_stylebox(&"pressed") == end.knights_pressed and end.get_node("%Frame").style == &"arthurian_knights","The Knights' tabs and frame should be shown"): return
	end.winner = "enemy"
	end.show_banner()
	if not check(end.get_node("%Motto").text == "THE REALM HAS FALLEN","A Knights defeat: %s" % end.get_node("%Motto").text): return
	# Back to the Cyborgs: the scene's own styles return.
	setup.factions = {"player": &"cyborgs", "enemy": &"cyborgs"}
	end.show_banner()
	if not check(end.get_node("Banner/Panel").get_theme_stylebox(&"panel") == own_panel and end.get_node("%Motto").text == "SYSTEMS LOST","The Cyborgs' look should come back"): return
	setup.configured = false
	# The tabs read without numbers; the keys are in their tooltips.
	for i in range(EndScreen.TABS.size()):
		var tab_button: Button = end.get_node("%Tab"+EndScreen.TABS[i])
		if not check(tab_button.text == EndScreen.TABS[i] and tab_button.tooltip_text.ends_with("Key %d." % (i+1)),"Tab %s: '%s'" % [EndScreen.TABS[i],tab_button.text]): return

	# Spectating, the line names the winning AI.
	game.outcome = ""
	game.spectating = true
	game.lose("player","concede")
	if not check(game.outcome == "EAST AI WINS — the West concedes.","Spectating, the West conceding: '%s'" % game.outcome): return
	game.outcome = ""
	game.lose("enemy","buildings")
	if not check(game.outcome == "WEST AI WINS — the East has no buildings left.","Spectating, the East with no buildings: '%s'" % game.outcome): return
	game.spectating = false
	print("WIN_CONDITIONS_TEST_PASSED")
	quit(0)
