extends SceneTree
# Headless: forest stands (docs/FOREST_STANDS.md).
# - A stand is the Forest cells of a 2 x 2 block: every cell reads the stand's wood (20 a cell) and answers with one
#   handle at its middle; taking its last wood opens every cell at once.
# - A Fell box dragged on screen takes exactly the stands whose middles are inside it.
# - Workers ordered together share the list of stands; a felled stand is struck off for all, and the list empties.
# - A selected worker names its stands, current and queued (fell_marks), for the overlay's circles.
var game: Node3D
var ground: Node3D
var camera: Camera3D
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
func step(nodes: Array, seconds: float, done: Callable) -> bool:
	for i in range(ceili(seconds*60)):
		for node in nodes:
			if is_instance_valid(node): node._process(1.0/60)
		if done.call(): return true
	return false
## A whole stand (four Forest cells) within `reach` cells of `near`, nearest first, as its anchor.
func full_stand(near: Vector2i, reach: int, skip := {}) -> Vector2i:
	for r in range(0,reach):
		for z in range(near.y-r,near.y+r+1):
			for x in range(near.x-r,near.x+r+1):
				var cell := Vector2i(x,z)
				if maxi(absi(x-near.x),absi(z-near.y)) != r or not ground.is_tile_in_bounds(cell): continue
				if ground.stand_cells(cell).size() == 4 and not skip.has(ground.stand_of(cell)): return ground.stand_anchor(cell)
	return Vector2i(-1,-1)
func worker_at(cell: Vector2i) -> Node3D:
	var worker: Node3D = load("res://scenes/gameplay/infantry.tscn").instantiate()
	worker.team = "player"
	game.get_node("Entities/Units").add_child(worker)
	var spot: Vector2i = ground.nearest_actor_cell(cell,MobilityRules.Layer.GROUND)
	worker.global_position = ground.tile_to_world(spot)
	worker.set_process(false)
	return worker
func run() -> void:
	root.size = Vector2i(1280,900)
	game = load("res://scenes/maps/balanced_skirmish.tscn").instantiate()
	root.add_child(game)
	for frame in range(3): await process_frame
	game.set_process(false)
	ground = game.ground
	game.depot.set_process(false)
	for node in get_nodes_in_group("units"): node.set_process(false)
	var rules = ground.harvesting_rules
	var home: Vector2i = ground.get_tile_at_position(game.depot.global_position)

	# One stand: four cells, one amount, one handle at the middle.
	var anchor := full_stand(home,80)
	if not check(anchor.x >= 0,"No whole stand near the Depot"): return
	var cells: Array[Vector2i] = ground.stand_cells(anchor)
	var full: int = rules.forest_wood_per_tile*4
	var handle: Node3D = ground.forest_source(anchor)
	for cell in cells:
		if not check(ground.forest_amount(cell) == full and ground.forest_source(cell) == handle,"Every cell of a stand should read its %d wood and share its handle: %s" % [full,cell]): return
		if not check(ground.stand_of(cell) == ground.stand_of(anchor) and ground.stand_anchor(cell) == anchor,"Every cell should name the same stand"): return
	if not check(handle.cell == anchor and handle.amount == full and handle.global_position.is_equal_approx(ground.stand_center(anchor)),"The handle stands at the stand's middle"): return
	var middle: Vector3 = (ground.tile_to_world(cells[0])+ground.tile_to_world(cells[3]))*0.5
	if not check(handle.global_position.distance_to(middle) < 0.01,"A whole stand's middle is between its four cells"): return
	if not check(ground.forest_patch(anchor).wood % full == 0 or ground.forest_patch(anchor).tiles >= 1,"The patch counts stands"): return
	if not check(handle.extract(30) == 30 and ground.forest_amount(cells[3]) == full-30 and ground.get_terrain(cells[0]) == 3,"Taking wood from one cell takes it from the stand"): return
	handle.extract(full)
	for cell in cells:
		if not check(ground.get_terrain(cell) != 3 and ground.forest_amount(cell) == 0 and ground.can_traverse(cell),"The stand should fall all at once: %s" % cell): return

	# A box on screen takes exactly the stands whose middles are inside it.
	camera = root.get_camera_3d()
	var rig: Node = game.get_node("CameraRig")
	rig.set_process(false)
	var target := full_stand(home,80,{ground.stand_of(anchor): true})
	if not check(target.x >= 0,"No second stand"): return
	rig.focus_position(ground.stand_center(target),40)
	for frame in range(300): rig.advance_camera(1.0/60)
	var at := camera.unproject_position(ground.stand_center(target))
	var from := at-Vector2(70,50)
	var to := at+Vector2(70,50)
	var boxed: Array = game.fell_box_stands(from,to)
	var screen := Rect2(from,to-from)
	if not check(boxed.has(target),"The stand under the box's middle should be in it"): return
	var near_box: Array = ground.stands_in(Rect2i(ground.get_tile_at_position(ground.stand_center(target))-Vector2i(30,30),Vector2i(61,61)))
	for stand in near_box:
		var inside := screen.has_point(camera.unproject_position(ground.stand_center(stand)))
		if not check(boxed.has(stand) == inside,"Stand %s is %s the box on screen but %s the order" % [stand,"inside" if inside else "outside","in" if boxed.has(stand) else "not in"]): return
	if not check(boxed.size() >= 2,"The box should take a few stands: %d" % boxed.size()): return
	# Dragging shows them.
	game.pending_unit_command = "fell"
	var press := InputEventMouseButton.new()
	press.button_index = MOUSE_BUTTON_LEFT; press.pressed = true; press.position = from
	game._unhandled_input(press)
	var motion := InputEventMouseMotion.new()
	motion.position = to
	game._unhandled_input(motion)
	if not check(game.fell_dragging and game.fell_drag_stands == boxed,"Dragging should circle the box's stands: %d of %d" % [game.fell_drag_stands.size(),boxed.size()]): return

	# Two workers share the list and strike off felled stands.
	var first := worker_at(ground.get_tile_at_position(ground.stand_center(target)))
	var second := worker_at(ground.get_tile_at_position(ground.stand_center(target)))
	for node in get_nodes_in_group("units"): node.set_selected(false)
	first.set_selected(true); second.set_selected(true)
	var release := InputEventMouseButton.new()
	release.button_index = MOUSE_BUTTON_LEFT; release.pressed = false; release.position = to
	game._unhandled_input(release)
	if not check(first.order == "fell" and second.order == "fell" and is_same(first._fell_stands,second._fell_stands),"Both workers should take the one list: %s, %s" % [first.order,second.order]): return
	if not check(first._fell_stands == boxed,"The order should hold exactly the boxed stands"): return
	# The selected worker names its stands for the overlay, current and queued.
	var extra := full_stand(home,120,{ground.stand_of(target): true})
	for stand in boxed:
		if ground.stand_of(stand) == ground.stand_of(extra): extra = Vector2i(-1,-1)
	if extra.x >= 0:
		first.queue_order({kind = "fell", cell = extra, stands = [extra]})
		var marks: Array[Vector2i] = first.fell_marks()
		if not check(marks.has(extra) and boxed.all(func(stand): return marks.has(stand)),"A selected worker should name its boxed and queued stands"): return
		first.order_queue.clear()
	var list: Array = first._fell_stands
	var seconds: float = boxed.size()*full/float(first.harvest_amount)*first.harvest_interval+120.0
	if not check(step([first,second],seconds,func(): return first.order != "fell" and second.order != "fell"),"The workers never finished: %s, %s, %d stands left" % [first.state,second.state,list.size()]): return
	if not check(list.is_empty() and boxed.all(func(stand): return ground.forest_amount(stand) <= 0),"Every boxed stand should be down and off the list: %d left" % list.size()): return
	# The one that finished first may have gone on to Idle.
	if not check([first.state,second.state].has("Felled") and not [first.state,second.state].has("Trees unreachable") and first.fell_marks().is_empty(),"Both should stop with the trees down: %s, %s" % [first.state,second.state]): return
	print("FOREST_STANDS_TEST_PASSED")
	quit(0)
