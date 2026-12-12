extends SceneTree
# Rendered check of the forest stand circles (docs/FOREST_STANDS.md): a Fell box being dragged circles every stand
# whose middle is inside it in white, and the stands a selected worker is ordered to fell are circled in green.
# Saves forest_stands.png.
const TestOutput = preload("res://tests/test_output.gd")
var game: Node3D
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
func run() -> void:
	root.size = Vector2i(1280,720)
	game = load("res://scenes/maps/balanced_skirmish.tscn").instantiate()
	root.add_child(game)
	for frame in range(4): await process_frame
	var ground = game.ground
	for node in get_nodes_in_group("units"): node.set_process(false)
	var home: Vector2i = ground.get_tile_at_position(game.depot.global_position)
	var near := Vector2i(-1,-1)
	for r in range(1,80):
		for z in range(home.y-r,home.y+r+1):
			for x in range(home.x-r,home.x+r+1):
				if near.x < 0 and maxi(absi(x-home.x),absi(z-home.y)) == r and ground.stand_cells(Vector2i(x,z)).size() == 4: near = Vector2i(x,z)
		if near.x >= 0: break
	if not check(near.x >= 0,"No forest near the Depot"): return
	var rig: Node = game.get_node("CameraRig")
	rig.set_process(false)
	rig.focus_position(ground.stand_center(near),26)
	for frame in range(300): rig.advance_camera(1.0/60)
	await process_frame
	var camera := root.get_camera_3d()
	var at := camera.unproject_position(ground.stand_center(near))
	# A worker, selected, ordered to fell a small box to one side.
	var worker: Node3D = load("res://scenes/gameplay/infantry.tscn").instantiate()
	worker.team = "player"
	game.get_node("Entities/Units").add_child(worker)
	worker.global_position = ground.tile_to_world(ground.nearest_actor_cell(near,MobilityRules.Layer.GROUND))
	worker.set_process(false)
	for node in get_nodes_in_group("units"): node.set_selected(false)
	worker.set_selected(true)
	var ordered: Array = game.fell_box_stands(at+Vector2(-260,-60),at+Vector2(-120,60))
	worker.command_fell(near,Rect2i(),ordered)
	# A Fell box being dragged to the other side.
	game.pending_unit_command = "fell"
	game.fell_dragging = true
	game.fell_drag_from = at+Vector2(-60,-70)
	game.fell_drag_to = at+Vector2(140,70)
	game.fell_drag_stands = game.fell_box_stands(game.fell_drag_from,game.fell_drag_to)
	if not check(not ordered.is_empty() and not game.fell_drag_stands.is_empty(),"Both boxes should hold stands: %d ordered, %d dragged" % [ordered.size(),game.fell_drag_stands.size()]): return
	for frame in range(6): await process_frame
	TestOutput.save_png(self,root.get_texture().get_image(),"forest_stands.png")
	print("FOREST_STANDS_RUNTIME_CHECK_PASSED ordered=%d dragged=%d" % [ordered.size(),game.fell_drag_stands.size()])
	quit(0)
