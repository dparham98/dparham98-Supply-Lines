extends SceneTree
# Headless (docs/SENTINEL_MANA.md): a Grail Sentinel's healing reserve is shown as mana. It has a Mana row on the HUD
# beside Fuel and Cargo, a blue bar under its health over the unit, and the game's text calls it mana.
# The Chapterhouse is shown as the Academy.
var game: Node3D
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
func spawn(id: String, team: String, point: Vector3) -> Node3D:
	var unit = load("res://scenes/gameplay/%s.tscn" % id).instantiate()
	unit.team = team
	unit.position = point
	game.get_node("Entities/Units").add_child(unit,true)
	unit.set_process(false)
	unit.global_position = point
	return unit
func select_only(unit: Node3D) -> void:
	game.selected_building = null
	for u in get_nodes_in_group("units"): u.set_selected(false)
	if unit != null: unit.set_selected(true)
func run() -> void:
	game = load("res://scenes/maps/arthurian_skirmish.tscn").instantiate()
	root.add_child(game)
	for i in range(3): await process_frame
	for name in ["EnemyPlayer","KnightsPlayer"]:
		var ai = game.get_node_or_null(name)
		if ai != null: ai.set_process(false)
	var hud = game.get_node("Interface")
	var overlay = hud.get_node("MapOverlay")
	var bars: GridContainer = hud.bars
	var keep: Node3D = null
	for node in get_nodes_in_group("keeps"):
		if node.team == "player": keep = node
	var spot: Vector3 = keep.global_position+Vector3(-120,0,0)
	var sentinel := spawn("grail_sentinel","player",spot)
	var marine := spawn("round_table_marine","player",spot+Vector3(3,0,0))
	if not check(sentinel.med_reserve_capacity > 0,"A Grail Sentinel should carry mana"): return

	# The HUD's Mana row: shown for a selected Sentinel, with its mana out of its most.
	sentinel.med_reserve = 60
	select_only(sentinel)
	hud._process(0)
	var mana_bar: ProgressBar = bars.get_node("Mana")
	if not check(bars.get_node("ManaLabel").visible and mana_bar.visible and bars.get_node("ManaValue").visible,"A selected Sentinel should show the Mana row"): return
	if not check(bars.get_node("ManaLabel").text == "Mana" and mana_bar.max_value == sentinel.med_reserve_capacity and mana_bar.value == 60,"The Mana bar should read 60 of %d (%s of %s)" % [sentinel.med_reserve_capacity,mana_bar.value,mana_bar.max_value]): return
	if not check(bars.get_node("ManaValue").text == "60 / %d" % sentinel.med_reserve_capacity,"The Mana row should read 60 / %d: '%s'" % [sentinel.med_reserve_capacity,bars.get_node("ManaValue").text]): return
	var fill: StyleBoxFlat = mana_bar.get_theme_stylebox("fill")
	if not check(fill.bg_color.b > fill.bg_color.r and fill.bg_color.b > fill.bg_color.g,"The Mana bar should be blue: %s" % fill.bg_color): return
	sentinel.med_reserve = 0
	hud._process(0)
	if not check(mana_bar.value == 0 and bars.get_node("ManaValue").text == "0 / %d" % sentinel.med_reserve_capacity,"The Mana row should follow the Sentinel to empty"): return
	# Not for a unit that has no mana.
	select_only(marine)
	hud._process(0)
	if not check(not bars.get_node("ManaLabel").visible and not mana_bar.visible and not bars.get_node("ManaValue").visible,"A Marine should show no Mana row"): return

	# Over the unit: a mana bar under the health bar whenever the Sentinel isn't full, or is selected or hovered.
	select_only(null)
	overlay.hovered = null
	sentinel.med_reserve = sentinel.med_reserve_capacity
	if not check(overlay.status_for(sentinel).mana < 0,"A full, unselected Sentinel should show no mana bar"): return
	sentinel.med_reserve = sentinel.med_reserve_capacity/2
	var entry: Dictionary = overlay.status_for(sentinel)
	if not check(is_equal_approx(entry.mana,float(sentinel.med_reserve)/sentinel.med_reserve_capacity),"A Sentinel at half mana should show half a bar: %s" % entry.mana): return
	if not check(overlay.entries().any(func(e): return e.node == sentinel),"The overlay should draw the Sentinel's mana bar"): return
	sentinel.med_reserve = sentinel.med_reserve_capacity
	select_only(sentinel)
	if not check(is_equal_approx(overlay.status_for(sentinel).mana,1.0),"A selected Sentinel should show its full mana bar"): return
	select_only(null)
	overlay.hovered = sentinel
	if not check(is_equal_approx(overlay.status_for(sentinel).mana,1.0),"A hovered Sentinel should show its full mana bar"): return
	overlay.hovered = null
	if not check(overlay.status_for(marine).mana < 0,"A Marine has no mana bar"): return
	# Not an enemy's.
	var foe := spawn("grail_sentinel","enemy",spot+Vector3(0,0,6))
	foe.med_reserve = 0
	if not check(overlay.status_for(foe).mana < 0,"An enemy Sentinel's mana stays hidden"): return

	# The word is mana.
	sentinel.med_reserve = 0
	if not check(sentinel.spell_blocker("mist").contains("mana") and not sentinel.spell_blocker("mist").contains("reserve"),"Mist's refusal should speak of mana: '%s'" % sentinel.spell_blocker("mist")): return
	marine.health = 20
	sentinel.command_heal(marine)
	for i in range(3):
		sentinel._work_timer = sentinel.heal_interval
		sentinel._process(0.0)
	if not check(sentinel.state.begins_with("Out of mana"),"A Sentinel with no mana should say so: '%s'" % sentinel.state): return
	select_only(sentinel)
	hud._process(0)
	var heal_tip: String = hud.card.get_node("Heal").tooltip_text
	if not check(heal_tip.contains("mana") and not heal_tip.contains("reserve"),"The Heal tooltip should speak of mana: '%s'" % heal_tip): return
	for spell in ["Mist","Slow","Stimulus"]:
		var button = hud.card.get_node_or_null(spell)
		if button == null: continue
		var detail: String = str(button.get_meta("detail","")) + button.tooltip_text
		if not check(not detail.contains("reserve"),"%s's card should speak of mana: '%s'" % [spell,detail]): return

	# The Academy.
	var academy = game.get_node("Entities/Buildings/Academy")
	if not check(academy.stats.building_id == &"chapterhouse" and academy.stats.display_name == "Academy","The Chapterhouse should be shown as the Academy, keeping its id"): return
	if not check(game.get_node("DepotNetwork").plan_spec(&"chapterhouse").title == "Academy","The Academy's plan should be titled Academy"): return
	var built: Node3D = load("res://scenes/gameplay/chapterhouse.tscn").instantiate()
	var built_name := str(built.name)
	built.free()
	if not check(built_name == "Academy","A built Academy should be named Academy: %s" % built_name): return
	select_only(null)
	game.selected_building = academy
	hud._process(0)
	if not check(hud.commands.get_node("Title").text.begins_with("ACADEMY"),"The Academy's card should be titled ACADEMY: '%s'" % hud.commands.get_node("Title").text): return
	game.queue_free()
	await process_frame
	print("SENTINEL_MANA_TEST_PASSED")
	quit(0)
