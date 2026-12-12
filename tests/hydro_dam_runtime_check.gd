extends SceneTree
## Rendered (docs/HYDRO_DAM_MODEL.md): the Yangtze Hydro Dam stood on the Two Lakes shore, running with its gates open
## and its water flowing. Saves hydro_dam_running.png.
const TestOutput = preload("res://tests/test_output.gd")
var game: Node3D
var hud: CanvasLayer
var rig: Node3D
func _initialize() -> void: call_deferred("run")
func fail(message: String) -> void:
	push_error(message); quit(1)
func shot(name: String) -> void:
	hud._process(0)
	for _frame in range(6): await process_frame
	await RenderingServer.frame_post_draw
	TestOutput.save_png(self,root.get_texture().get_image(),name+".png")
func run() -> void:
	root.size = Vector2i(1280,900)
	game = load("res://scenes/maps/lakes_skirmish.tscn").instantiate()
	root.add_child(game)
	for _f in range(3): await process_frame
	hud = game.get_node("Interface")
	rig = game.get_node("CameraRig")
	rig.set_process(false)
	var network: Node = game.get_node("DepotNetwork")
	var ground = game.ground
	var shore := Vector2i(-1,-1)
	for z in range(290,308):
		for x in range(220,280):
			if network.HYDRO_DAM_SCRIPT.shore_valid(ground,Vector2i(x,z),Vector2i(4,4),4.0):
				shore = Vector2i(x,z); break
		if shore.x >= 0: break
	if shore.x < 0: fail("Two Lakes should have open shore for a Hydro Dam"); return
	var centre: Vector3 = ground.tile_to_world(shore+Vector2i(2,2))
	var plan = network.queue_plan(centre,&"hydro_dam",null,false,false)
	if plan == null: fail("The Hydro Dam should plan on the shore"); return
	var dam: Node3D = network.finish_plan(plan)
	plan.queue_free()
	if dam == null: fail("The Hydro Dam should stand"); return
	var model: Node3D = dam.get_node("Visuals/Model")
	for part in ["surge_tower","spillway_wall","gate_1","water_chute_1","spray_1","turbine_rotor"]:
		if model.find_child(part,true,false) == null: fail("The dam model should have %s" % part); return
	model.show_running(true)
	for _f in range(120): await process_frame
	rig.focus_position(centre,22.0)
	for _f in range(180): rig.advance_camera(1.0/60.0)
	await shot("hydro_dam_running")
	print("HYDRO_DAM_RUNTIME_CHECK_PASSED")
	quit(0)
