extends SceneTree
# Headless: a command armed through Shift-queued orders is put away, and the pointer is plain again, once Shift and
# the mouse button are both up (docs/COMMAND_QUEUE.md, play-test of 2026-12-06). Shift alone, with no order queued,
# leaves it armed; Shift let go mid-click waits for the button; a Fell drag finished after Shift is let go is still
# given, as a plain order. Real events go through Input, so its Shift and button state follow them.
var game: Node3D
var camera: Camera3D
var overlay: Node
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
## The point on the window a player clicks for `point` on the map (the UI is stretched to the window, 64 x 64
## headless).
func screen(point: Vector3) -> Vector2:
	return root.get_final_transform()*camera.unproject_position(point)
func shift(down: bool) -> void:
	var event := InputEventKey.new()
	event.keycode = KEY_SHIFT
	event.physical_keycode = KEY_SHIFT
	event.pressed = down
	event.shift_pressed = down
	Input.parse_input_event(event)
	Input.flush_buffered_events()
func mouse(at: Vector2, down: bool, with_shift: bool) -> void:
	var event := InputEventMouseButton.new()
	event.button_index = MOUSE_BUTTON_LEFT
	event.position = at
	event.global_position = at
	event.pressed = down
	event.button_mask = MOUSE_BUTTON_MASK_LEFT if down else 0
	event.shift_pressed = with_shift
	Input.parse_input_event(event)
	Input.flush_buffered_events()
func motion(at: Vector2, with_shift: bool) -> void:
	var event := InputEventMouseMotion.new()
	event.position = at
	event.global_position = at
	event.button_mask = MOUSE_BUTTON_MASK_LEFT
	event.shift_pressed = with_shift
	Input.parse_input_event(event)
	Input.flush_buffered_events()
## Open ground near `here` that shows in the clear middle of the screen, above the console, unlike `avoid`.
func open_spot(ground: Node3D, unit: Node3D, here: Vector2i, avoid: Array) -> Vector3:
	var view := Rect2(300,150,1000,330)
	for r in range(4,12):
		for offset in [Vector2i(r,0),Vector2i(-r,0),Vector2i(0,-r),Vector2i(r,-r),Vector2i(-r,-r)]:
			var cell: Vector2i = here+offset
			if not ground.can_traverse(cell,unit.mobility_layer()): continue
			var point: Vector3 = ground.tile_to_world(cell)
			if view.has_point(camera.unproject_position(point)) and avoid.all(func(p): return p.distance_to(point) > 3.0): return point
	return Vector3.INF
## Brings the camera over `point` and lets it get there (the rig is not processed).
func look_at_point(rig: Node, point: Vector3) -> void:
	rig.focus_position(point,40)
	for frame in range(180): rig.advance_camera(1.0/60)
func settle() -> void:
	for frame in range(2): await process_frame
func run() -> void:
	root.size = Vector2i(1600,900)
	game = load("res://scenes/maps/resource_skirmish.tscn").instantiate()
	root.add_child(game)
	for frame in range(3): await process_frame
	game.set_process(false)
	var hud = game.get_node("Interface")
	hud.set_process(false)
	overlay = hud.get_node_or_null("MapOverlay")
	var ai = game.get_node_or_null("EnemyPlayer")
	if ai != null: ai.set_process(false)
	for node in get_nodes_in_group("units"): node.set_process(false)
	var ground: Node3D = game.ground
	var worker: Node3D = game.get_node("Entities/Units/Infantry")
	var rig = game.get_node("CameraRig")
	rig.set_process(false)
	look_at_point(rig,worker.global_position)
	camera = root.get_camera_3d()
	await settle()
	for unit in get_nodes_in_group("units"): unit.set_selected(unit == worker)
	game.selected_building = null
	var here: Vector2i = ground.get_tile_at_position(worker.global_position)
	var a := open_spot(ground,worker,here,[])
	var b := open_spot(ground,worker,here,[a])
	var c := open_spot(ground,worker,here,[a,b])
	if not check(c != Vector3.INF,"No open ground on screen near the worker"): return

	# Shift-clicks queue moves and keep Move armed while Shift is held.
	game.pending_unit_command = "move"
	shift(true)
	for point in [a,b]:
		mouse(screen(point),true,true)
		mouse(screen(point),false,true)
		await settle()
	if not check(game.pending_unit_command == "move" and worker.order == "move" and worker.order_queue.size() == 1,"Shift-clicks should queue and keep Move armed: '%s', %s, %d queued" % [game.pending_unit_command,worker.order,worker.order_queue.size()]): return
	# Shift let go: Move is put away and the pointer is plain; the queue stays.
	shift(false)
	await settle()
	if not check(not game.armed() and (overlay == null or overlay.armed_kind().is_empty()),"Letting go of Shift should put Move away: '%s'" % game.pending_unit_command): return
	if not check(worker.order == "move" and worker.order_queue.size() == 1,"The queued orders should stay"): return

	# Shift pressed and let go with no order queued leaves the command armed.
	game.pending_unit_command = "move"
	shift(true)
	shift(false)
	await settle()
	if not check(game.pending_unit_command == "move","Shift alone should not put an armed command away"): return

	# Shift let go while the button is still down: armed until the button comes up.
	shift(true)
	mouse(screen(c),true,true)
	await settle()
	shift(false)
	await settle()
	if not check(game.pending_unit_command == "move" and worker.order_queue.size() == 2,"With the button still down Move should stay armed: '%s', %d queued" % [game.pending_unit_command,worker.order_queue.size()]): return
	mouse(screen(c),false,false)
	await settle()
	if not check(not game.armed() and worker.order_queue.size() == 2,"The button coming up should put Move away: '%s'" % game.pending_unit_command): return

	# A Fell drag: Shift-dragged and let go, the box is queued and Fell put away once Shift is up.
	hud.stop_units()
	var forest := Vector2i(-1,-1)
	for r in range(2,150):
		for z in range(here.y-r,here.y+r+1):
			for x in ([here.x-r,here.x+r] if absi(z-here.y) < r else range(here.x-r,here.x+r+1)):
				if forest.x < 0 and ground.forest_amount(Vector2i(x,z)) > 0: forest = Vector2i(x,z)
		if forest.x >= 0: break
	if not check(forest.x >= 0,"No forest near the worker"): return
	look_at_point(rig,ground.tile_to_world(forest))
	await settle()
	var from := screen(ground.tile_to_world(forest)-Vector3(2,0,2))
	var to := screen(ground.tile_to_world(forest)+Vector3(2,0,2))
	game.pending_unit_command = "fell"
	shift(true)
	mouse(from,true,true)
	motion(to,true)
	mouse(to,false,true)
	await settle()
	if not check(game.pending_unit_command == "fell" and worker.order == "fell","The Shift-dragged box should be ordered with Fell still armed: '%s', %s" % [game.pending_unit_command,worker.order]): return
	shift(false)
	await settle()
	if not check(not game.armed(),"Letting go of Shift should put Fell away"): return
	# Shift let go mid-drag: the drag still gives its box, as a plain order, and Fell is put away.
	game.pending_unit_command = "move"
	shift(true)
	mouse(screen(a),true,true)
	mouse(screen(a),false,true)
	await settle()
	game.pending_unit_command = "fell"
	mouse(from,true,true)
	shift(false)
	await settle()
	if not check(game.pending_unit_command == "fell" and game.fell_dragging,"Fell should stay armed through a drag after Shift is let go"): return
	motion(to,false)
	mouse(to,false,false)
	await settle()
	if not check(not game.armed() and worker.order == "fell" and worker.order_queue.is_empty(),"The drag should give its box as a plain order and put Fell away: '%s', %s, %d queued" % [game.pending_unit_command,worker.order,worker.order_queue.size()]): return
	print("QUEUE_CURSOR_TEST_PASSED")
	quit(0)
