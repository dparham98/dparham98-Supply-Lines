extends SceneTree
# Headless: Iron Mines are part of the map (docs/PERMANENT_IRON_MINES.md). Every iron field on the shipped maps has an
# Iron Mine holding its iron; none can be planned or built; nothing damages one or fires on it; a Coal Mine still can
# be built and destroyed; switched off, the rule brings back building them. The Build page's keys: Foundry F,
# Academy A, House E, the hidden Iron Mine tile I.
var game: Node3D
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
func key_of(action: String) -> int:
	for event in InputMap.action_get_events(action):
		if event is InputEventKey: return event.physical_keycode
	return 0
## Each iron field (connected ORE or MINE_SITE cells) of the loaded map: its cells and the mine on it, if any.
func fields(ground) -> Array:
	var seen := {}
	var found := []
	for z in range(500):
		for x in range(500):
			var start := Vector2i(x,z)
			var kind = ground.get_terrain(start)
			if seen.has(start) or (kind != ground.Terrain.ORE and kind != ground.Terrain.MINE_SITE): continue
			var stack := [start]; seen[start] = true
			var cells := []
			while not stack.is_empty():
				var cell: Vector2i = stack.pop_back(); cells.append(cell)
				for step in [Vector2i(1,0),Vector2i(-1,0),Vector2i(0,1),Vector2i(0,-1)]:
					var next: Vector2i = cell+step
					if not seen.has(next) and ground.is_tile_in_bounds(next) and ground.get_terrain(next) == kind: seen[next] = true; stack.append(next)
			var mine = null
			for cell in cells:
				if is_instance_valid(ground.iron_mines.get(cell)): mine = ground.iron_mines[cell]
			found.append({cells = cells, mine = mine, site = kind == ground.Terrain.MINE_SITE})
	return found
func run() -> void:
	root.size = Vector2i(1280,900)
	# --- Every iron field on the shipped maps has its mine; on an ore field the mine holds the whole field's iron.
	for path in ["res://scenes/maps/lakes_skirmish.tscn","res://scenes/maps/balanced_skirmish.tscn","res://scenes/maps/resource_skirmish.tscn","res://scenes/maps/arthurian_skirmish.tscn"]:
		var map: Node3D = load(path).instantiate()
		root.add_child(map)
		for frame in range(2): await process_frame
		var listed := fields(map.ground)
		if not check(not listed.is_empty(),"%s has no iron fields" % path): return
		for field in listed:
			if not check(field.mine != null,"%s: the iron field at %s has no Iron Mine" % [path,field.cells[0]]): return
			if not field.site and not check(field.mine.remaining == field.cells.size()*map.ground.harvesting_rules.iron_per_tile,"%s: %s should hold its field's %d iron, not %d" % [path,field.mine.name,field.cells.size()*map.ground.harvesting_rules.iron_per_tile,field.mine.remaining]): return
		map.free()
		for frame in range(2): await process_frame

	game = load("res://scenes/maps/balanced_skirmish.tscn").instantiate()
	root.add_child(game)
	for frame in range(3): await process_frame
	game.set_process(false)
	var network = game.get_node("DepotNetwork")
	var hud = game.get_node("Interface")
	var rules: EngineeringRules = network.engineering_rules
	if not check(rules.permanent_iron_mines,"Iron Mines should be permanent by default"): return
	var mine: Node3D = game.get_node("Entities/Buildings/IronMine")
	if not check(mine.permanent() and mine.rules == rules,"The starter Iron Mine should be permanent"): return
	# --- No Iron Mine on the Build page, and no plan or build for one.
	hud.open_global_build()
	hud.refresh_global_menu()
	if not check(not hud.build_menu.get_node("Actions/Mine").visible and hud.build_menu.get_node("Actions/CoalMine").visible,"The Build page should drop the Iron Mine tile and keep the Coal Mine's"): return
	var field: Dictionary = {}
	for each in fields(game.ground):
		if each.mine != mine and not each.site: field = each; break
	var spot: Vector3 = Vector3.INF
	for cell in field.cells:
		if game.ground.ore_footprint_valid(cell-Vector2i.ONE,Vector2i(2,2)): spot = game.ground.tile_to_world(cell); break
	if not check(spot != Vector3.INF,"No free ore footprint to try a plan on"): return
	if not check(network.queue_plan(spot,&"iron_mine",game.depot,false,false) == null and game.message == network.PERMANENT_NOTICE,"An Iron Mine plan should be refused: '%s'" % game.message): return
	if not check(not network.construct_production(spot,&"iron_mine"),"An Iron Mine should not be built directly either"): return
	# --- Nothing damages it or fires on it, forced or not.
	var unit: Node3D = load("res://scenes/gameplay/tank.tscn").instantiate()
	unit.team = "player"
	game.get_node("Entities/Units").add_child(unit)
	unit.global_position = mine.global_position+Vector3(6,0,0)
	unit.set_process(false)
	var health: int = mine.health
	mine.take_damage(100000)
	if not check(mine.health == health and mine.is_in_group("mines") and not mine.is_queued_for_deletion(),"An Iron Mine should take no damage"): return
	if not check(CombatResolver.lasting(mine) and not CombatResolver.can_hit(unit,mine) and not CombatResolver.can_force(unit,mine),"Nothing should fire on an Iron Mine"): return
	if not check(not mine.get_node("Label").text.contains("HP"),"Its label should not show health: %s" % mine.get_node("Label").text): return
	# --- It has no health to show (asked for on 2026-12-06): not on its card, not over it on the map, even selected
	# or with Alt held, and not on the hover card.
	hud.close_build()
	game.selected_building = mine
	hud._process(0)
	if not check(not hud.info.get_node("Health").visible and hud.info.get_node("HealthText").text == "Part of the map","The Iron Mine's card should show no health: '%s'" % hud.info.get_node("HealthText").text): return
	var overlay = hud.get_node("MapOverlay")
	if not check(overlay.status_for(mine).health < 0 and overlay.seen_health(mine) == null,"No health bar should show over a selected Iron Mine"): return
	overlay.hovered = mine
	overlay.update_hover_card(Vector2.ZERO)
	if not check(not overlay.card.get_node("Body/Health").visible and not overlay.card.get_node("Body/Line").text.containsn("health"),"The hover card should show no health: '%s'" % overlay.card.get_node("Body/Line").text): return
	overlay.hovered = null
	# --- A Coal Mine is still built and destroyed.
	game.depot.storage_capacity = 100000; game.depot.energy = 20000; game.depot.iron = 20000
	var seams: Array = game.ground.coal_fields.duplicate()
	seams.sort_custom(func(a,b): return game.ground.tile_to_world(a.cells[0]).distance_to(game.depot.global_position) < game.ground.tile_to_world(b.cells[0]).distance_to(game.depot.global_position))
	var coal_plan = null
	for cell in seams[0].cells:
		coal_plan = network.queue_plan(game.ground.tile_to_world(cell),&"coal_mine",game.depot,false,false)
		if coal_plan != null: break
	if not check(coal_plan != null,"A Coal Mine plan should still be placed: '%s'" % game.message): return
	coal_plan.cancel()
	var coal_mine: Node3D = load("res://scenes/gameplay/iron_mine.tscn").instantiate()
	for cell in seams[0].cells:
		if game.ground.ore_footprint_valid(cell,Vector2i(2,2)): coal_mine.position = game.ground.tile_to_world(cell+Vector2i.ONE); break
	game.get_node("Entities/Buildings").add_child(coal_mine)
	if not check(is_instance_valid(coal_mine) and coal_mine.on_coal and not coal_mine.permanent(),"A Coal Mine should stand and not be permanent"): return
	if not check(CombatResolver.can_hit(unit,coal_mine),"A Coal Mine can still be fired on"): return
	coal_mine.take_damage(coal_mine.max_health)
	if not check(coal_mine.health == 0,"A Coal Mine can still be destroyed"): return
	# --- Switched off, the rule brings back building and destroying Iron Mines.
	rules.permanent_iron_mines = false
	hud.refresh_global_menu()
	if not check(hud.build_menu.get_node("Actions/Mine").visible and not mine.permanent() and CombatResolver.can_hit(unit,mine),"With the rule off the Iron Mine tile and damage should come back"): return
	if not check(overlay.status_for(mine).health >= 0,"With the rule off a selected Iron Mine should show its health again"): return
	game.selected_building = null
	var plan = network.queue_plan(spot,&"iron_mine",game.depot,false,false)
	if not check(plan != null,"With the rule off an Iron Mine plan should be placed: '%s'" % game.message): return
	plan.cancel()
	rules.permanent_iron_mines = true
	# --- Build page keys.
	for pair in [["build_foundry",KEY_F],["build_chapterhouse",KEY_A],["build_house",KEY_E],["build_mine",KEY_I],["build_forge",KEY_O],["build_farm",KEY_F]]:
		if not check(key_of(pair[0]) == pair[1],"%s should be on %s, not %s" % [pair[0],OS.get_keycode_string(pair[1]),OS.get_keycode_string(key_of(pair[0]))]): return
	print("PERMANENT_IRON_MINES_TEST_PASSED")
	quit(0)
