extends SceneTree
# Headless: riders aboard a Hearth-Wain aren't selected by themselves (play-test of 2026-12-10: a pitched Wain with
# riders "can't move"). From the game camera its riders stand on the deck in front of much of the Wain, and a click
# there selected a rider, which takes no orders while aboard, so a move order moved nothing.
# - A click on a rider aboard selects the Wain, and no rider.
# - A box round the Wain selects the Wain and none of its riders, and so does recalling a control group they were in.
# - Ordered to move, the pitched Wain packs up and goes, riders and all.
const Bounds = preload("res://scripts/units/selection_bounds.gd")
var game: Node3D
func _initialize() -> void: call_deferred("run")
func check(ok: bool, message: String) -> bool:
	if ok: return true
	push_error(message); quit(1); return false
func place(node: Node3D, point: Vector3) -> void:
	for cell in node._claimed.duplicate(): node._release(cell)
	node._stop_route()
	node.grid_position = game.ground.nearest_actor_cell(game.ground.get_tile_at_position(point),node.mobility_layer(),node._owner_key())
	node.global_position = game.ground.tile_to_world(node.grid_position)
	node._claim(node.grid_position)
func spawn(path: String, point: Vector3) -> Node3D:
	var unit: Node3D = load(path).instantiate()
	unit.team = "player"
	game.get_node("Entities/Units").add_child(unit)
	unit.set_process(false)
	place(unit,point)
	return unit
func mouse(point: Vector2, pressed: bool) -> void:
	var motion := InputEventMouseMotion.new()
	motion.position = point
	root.push_input(motion,true)
	var event := InputEventMouseButton.new()
	event.position = point; event.button_index = MOUSE_BUTTON_LEFT; event.pressed = pressed
	root.push_input(event,true)
func selected() -> Array[Node3D]:
	var result: Array[Node3D] = []
	for unit in get_nodes_in_group("units"):
		if unit.team == "player" and unit.is_selected: result.append(unit)
	return result
func run() -> void:
	root.size = Vector2i(1280,900)
	game = load("res://scenes/maps/arthurian_skirmish.tscn").instantiate()
	root.add_child(game)
	for i in range(3): await process_frame
	for name in ["EnemyPlayer","KnightsPlayer","PlayerAI"]:
		var ai = game.get_node_or_null(name)
		if ai != null: ai.process_mode = Node.PROCESS_MODE_DISABLED
	for fog in get_nodes_in_group("fog_of_war"): fog.free()
	for group in ["units","depots","production_buildings","farms","houses"]:
		for node in get_nodes_in_group(group): node.set_process(false)
	var keep := game.get_node("Entities/Buildings/Keep") as Node3D
	var origin := keep.global_position+Vector3(16,0,14)
	var wain := spawn("res://scenes/gameplay/hearth_wain.tscn",origin)
	var riders: Array[Node3D] = []
	for i in range(6): riders.append(spawn("res://scenes/gameplay/round_table_marine.tscn",origin+Vector3(-3+i*1.2,0,5)))
	# The riders are in control group 1 before they board.
	var manager = root.get_node("SelectionManager")
	for rider in riders: rider.set_selected(true)
	manager.save_group(1)
	for rider in riders:
		if not check(wain.take_passenger(rider),"%s should board the Wain" % rider.name): return
	if not check(selected().is_empty(),"Boarding should leave no rider selected"): return
	wain.deploy_supplies()
	for frame in range(90): wain._process(1.0/30)
	if not check(wain.pitched(),"The Wain should be pitched"): return
	for rider in riders: rider._process(1.0/30)
	var rig = game.get_node("CameraRig")
	rig.set_process(false)
	rig.focus_position(wain.global_position,rig.default_zoom)
	for frame in range(200): rig.advance_camera(1.0/60)
	await process_frame
	var camera: Camera3D = rig.camera
	# A spot over the Wain where a rider's model is nearer the camera than the Wain's.
	var spot := Vector2.INF
	var box: Rect2 = Bounds.screen_rect(wain,camera)
	for y in range(int(box.position.y),int(box.end.y),2):
		for x in range(int(box.position.x),int(box.end.x),2):
			var at := Vector2(x,y)
			var wain_hit := Bounds.hit_distance(wain,camera,at)
			for rider in riders:
				if Bounds.hit_distance(rider,camera,at) < wain_hit: spot = at; break
			if spot != Vector2.INF: break
		if spot != Vector2.INF: break
	if not check(spot != Vector2.INF,"Somewhere over the Wain a rider should stand in front of it"): return
	mouse(spot,true); mouse(spot,false)
	await process_frame
	if not check(selected().size() == 1 and selected()[0] == wain,"A click on a rider aboard should select the Wain alone (selected: %s)" % [selected().map(func(u): return u.name)]): return
	if not check(game.selected_building == null,"The click should select no building"): return
	# A box round the Wain and its deck.
	mouse(box.position-Vector2(10,10),true)
	var drag := InputEventMouseMotion.new()
	drag.position = box.end+Vector2(10,10)
	root.push_input(drag,true)
	mouse(box.end+Vector2(10,10),false)
	await process_frame
	if not check(wain.is_selected and riders.all(func(rider): return not rider.is_selected),"A box round the Wain should select the Wain and none of its riders (selected: %s)" % [selected().map(func(u): return u.name)]): return
	# Group 1 holds only riders aboard, so recalling it selects none of them.
	manager.recall_group(1)
	await process_frame
	if not check(riders.all(func(rider): return not rider.is_selected),"Recalling a group should not select riders aboard"): return
	# Ordered to move, it packs up and goes with its riders.
	for unit in get_nodes_in_group("units"): unit.set_selected(false)
	wain.set_selected(true)
	var start := wain.global_position
	var target := origin+Vector3(22,0,-2)
	game.issue_order(camera.unproject_position(target))
	if not check(wain.order == "move","The pitched Wain should take the move order (order %s, state %s)" % [wain.order,wain.state]): return
	for frame in range(30*10):
		wain._process(1.0/30)
		for rider in riders: rider._process(1.0/30)
	if not check(wain.global_position.distance_to(start) > 15.0,"The Wain should have packed up and moved (%.1f m, state %s)" % [wain.global_position.distance_to(start),wain.state]): return
	if not check(wain.passengers.size() == 6 and riders.all(func(rider): return rider.global_position.distance_to(wain.global_position) < 4.0),"Its riders should go with it"): return
	print("HEARTH_WAIN_RIDER_CLICK_TEST_PASSED")
	quit(0)
