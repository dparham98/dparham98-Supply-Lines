extends SceneTree
# Headless: the HUD holds still and stays cheap (docs/HUD_PERFORMANCE.md). On Two Lakes, for both factions, in a
# 1920 x 1080 window:
# - the bottom panel stays 272 units tall and the portrait 172 x 204 in every state, the Build page included;
# - the Build page no longer builds a Depot, Keep and production building each frame to read their costs;
# - with nothing changing, the info and context columns are not laid out again frame after frame, and the alert feed's
#   buttons are not restyled;
# - panning the camera redraws only the minimap's view outline each frame, not the whole map;
# - the hover test skips actors well away from the pointer.
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
var game
var hud
func run() -> void:
	node_added.connect(func(node: Node):
		if node.name == "CameraRig" and node.get("edge_pan_enabled") != null:
			node.edge_pan_enabled = false
			node.confine_cursor = false)
	for faction in [&"arthurian_knights",&"cyborgs"]:
		if not await match_for(faction): return
	print("HUD_STEADY_LAYOUT_TEST_PASSED")
	quit(0)
func settle(frames := 4) -> void:
	for i in frames: await process_frame
func match_for(faction: StringName) -> bool:
	var setup = root.get_node("MatchSetup")
	setup.start("ai",faction,&"cyborgs")
	# The match loads behind the loading screen (docs/LOADING_SCREEN.md).
	for frame in range(1200):
		if not setup.loading: break
		await process_frame
	await settle(6)
	root.size = Vector2i(1920,1080)
	game = current_scene
	hud = game.get_node("Interface")
	for name in ["EnemyPlayer","PlayerAI"]:
		var ai = game.get_node_or_null(name)
		if ai != null: ai.process_mode = Node.PROCESS_MODE_DISABLED
	var mine: Array = []
	for unit in get_nodes_in_group("units"):
		unit.set_process(false); unit.set_physics_process(false)
		if unit.team == "player": mine.append(unit)
	if not check(mine.size() >= 2,"%s should start with units" % faction): return false
	if not await steady_panel(faction,mine): return false
	if not await cheap_build_page(faction): return false
	if not await no_relayout(faction,mine): return false
	if not await minimap_pans(faction): return false
	if not hover_skips(mine[0]): return false
	root.get_node("MatchSetup").configured = false
	return true
func select(units: Array, building: Node3D = null) -> void:
	for unit in get_nodes_in_group("units"): unit.set_selected(units.has(unit))
	game.selected_building = building
func layout_ok(label: String) -> bool:
	var bottom: Control = hud.get_node("Bottom")
	var portrait: TextureRect = hud.get_node("Bottom/Body/Row/Ornament/Portrait")
	if not check(is_equal_approx(bottom.size.y,272.0),"%s: the bottom panel should stay 272 px tall, is %.0f" % [label,bottom.size.y]): return false
	if portrait.is_visible_in_tree() and not check(portrait.size.is_equal_approx(Vector2(172,204)),"%s: the portrait should stay 172 x 204, is %s" % [label,portrait.size]): return false
	return true
func steady_panel(faction: StringName, mine: Array) -> bool:
	var worker: Node3D = mine[0]
	var production: Node3D
	for building in get_nodes_in_group("production_buildings"):
		if building.team == "player": production = building; break
	var states := [["nothing selected",[],null],["a unit",[worker],null],["the base",[],game.depot],["a group",mine,null]]
	if production != null: states.append(["a production building",[],production])
	for state in states:
		select(state[1],state[2])
		hud.close_build()
		await settle()
		if not layout_ok("%s, %s" % [faction,state[0]]): return false
		# The Build page over the same selection: every tile the faction has, in a grid that fits the panel.
		hud.open_global_build()
		await settle()
		if not check(hud.build_menu.visible,"%s: the Build page should open" % faction): return false
		if not layout_ok("%s, %s, Build page" % [faction,state[0]]): return false
	hud.close_build()
	# A truck's Worksite page.
	for unit in mine:
		if unit.get("is_depot_truck") == true:
			select([unit])
			await settle()
			hud.open_worksite()
			await settle()
			if not check(hud.worksite_open and hud.build_menu.visible,"%s: the Worksite page should open" % faction): return false
			if not layout_ok("%s, Worksite page" % faction): return false
			hud.close_build()
			break
	return true
func cheap_build_page(faction: StringName) -> bool:
	select([])
	hud.open_global_build()
	await settle()
	var network = game.get_node("DepotNetwork")
	var t := Time.get_ticks_usec()
	for i in 30: hud._process(0.0)
	var ms := (Time.get_ticks_usec()-t)/1000.0/30.0
	# It built three to nine building scenes a frame to read their costs: about 145 ms in a real window.
	if not check(ms < 20.0,"%s: the Build page should cost little to keep up: %.1f ms a frame" % [faction,ms]): return false
	if not check(network._facts.has(network.depot_scene),"The Depot's footprint should be read once and kept"): return false
	hud.close_build()
	return true
func no_relayout(faction: StringName, mine: Array) -> bool:
	select(mine)
	game.alert("Probe alert",mine[0].global_position,"steady_probe","attack")
	await settle(6)
	var counts := {"sorted": 0, "restyled": 0}
	var watched: Array[Container] = []
	for path in ["Bottom/Body/Row/Info","Bottom/Body/Row/Info/Bars","Bottom/Body/Row/Context","Bottom/Body/Row/Context/Stats","Bottom/Body/Row/Context/Production","Bottom/Body/Row/Info/Head/Text"]:
		var box: Container = hud.get_node(path)
		box.sort_children.connect(func(): counts.sorted += 1)
		watched.append(box)
	var feed_buttons: Array = hud.feed.get_children().filter(func(b): return b is Button and b.visible)
	if not check(not feed_buttons.is_empty(),"%s: the alert should show in the feed" % faction): return false
	for button in feed_buttons: button.theme_changed.connect(func(): counts.restyled += 1)
	await settle(20)
	if not check(counts.sorted == 0,"%s: with nothing changing, the info and context columns should not be laid out again: %d times in 20 frames" % [faction,counts.sorted]): return false
	if not check(counts.restyled == 0,"%s: the feed's buttons should not be restyled every frame: %d times in 20 frames" % [faction,counts.restyled]): return false
	return true
func minimap_pans(faction: StringName) -> bool:
	var map: Control = hud.get_node("Bottom/Body/Row/MapColumn/Map")
	var view: Control = map.get_node("View")
	var draws := {"map": 0, "view": 0}
	map.draw.connect(func(): draws.map += 1)
	view.draw.connect(func(): draws.view += 1)
	var rig = game.get_node("CameraRig")
	var start: Vector3 = game.depot.global_position
	var began := Time.get_ticks_msec()
	for i in 30:
		rig.focus_position(start+Vector3(i*0.5,0,0))
		await process_frame
	var seconds := (Time.get_ticks_msec()-began)/1000.0
	var allowed := int(seconds/map.REDRAW_SECONDS)+2
	if not check(draws.map <= allowed,"%s: panning should not redraw the whole minimap each frame: %d redraws in %.2f s" % [faction,draws.map,seconds]): return false
	if not check(draws.view >= 25,"%s: the minimap's view outline should follow the camera every frame: %d of 30" % [faction,draws.view]): return false
	return true
func hover_skips(unit: Node3D) -> bool:
	var camera := root.get_viewport().get_camera_3d()
	var bounds = preload("res://scripts/units/selection_bounds.gd")
	var at := camera.unproject_position(unit.global_position)
	if not check(bounds.near_pointer(unit,camera,at),"The pointer on a unit should be near it"): return false
	if not check(not bounds.near_pointer(unit,camera,at+Vector2(900,0)),"A pointer 900 px away should be skipped"): return false
	return true
