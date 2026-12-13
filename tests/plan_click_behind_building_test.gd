extends SceneTree
# Headless: a click where the armed plan's footprint shows green places it, even when a building's model stands in
# front of that ground (play-test of 2026-12-10, docs/PLACEMENT_GUIDE.md). On Two Lakes a Farm fits in the strip
# between your Keep and the mountain behind it, and from the game camera the Keep's towers stand in front of part
# of that strip.
# - A Farm plan clicked there goes down, and the Keep is not selected instead.
# - A click on the Keep itself, where the Farm can't go, still selects the Keep and puts the Build page away.
var game: Node3D
var setup: Node
func _initialize() -> void: call_deferred("run")
func check(ok: bool, message: String) -> bool:
	if ok: return true
	push_error(message); setup.configured = false; quit(1); return false
func mouse(point: Vector2, pressed: bool) -> void:
	var motion := InputEventMouseMotion.new()
	motion.position = point
	root.push_input(motion,true)
	var event := InputEventMouseButton.new()
	event.position = point; event.button_index = MOUSE_BUTTON_LEFT; event.pressed = pressed
	root.push_input(event,true)
func farm_plans() -> Array[Node]:
	var result: Array[Node] = []
	for plan in get_nodes_in_group("construction_plans"):
		if plan.kind == &"farm" and plan.team == "player": result.append(plan)
	return result
func run() -> void:
	root.size = Vector2i(1600,900)
	setup = root.get_node("MatchSetup")
	setup.configured = true
	setup.mode = "ai"
	setup.map_id = "two_lakes"
	setup.factions = {"player": &"arthurian_knights", "enemy": &"cyborgs"}
	game = load(setup.map_path()).instantiate()
	root.add_child(game)
	for i in range(3): await process_frame
	for name in ["EnemyPlayer","PlayerAI","KnightsPlayer"]:
		var ai = game.get_node_or_null(name)
		if ai != null: ai.set_process(false)
	for node in get_nodes_in_group("units"): node.set_process(false)
	var keep: Node3D
	for node in get_nodes_in_group("keeps"):
		if node.team == "player": keep = node
	if not check(keep != null,"You should start with a Keep"): return
	var rig = game.get_node("CameraRig")
	rig.set_process(false)
	rig.focus_position(keep.global_position,rig.default_zoom)
	for frame in range(200): rig.advance_camera(1.0/60)
	await process_frame
	var camera: Camera3D = rig.camera
	var network = game.get_node("DepotNetwork")
	var picker = root.get_node("SelectionManager")
	var hud = game.get_node("Interface")
	# The spot: behind the Keep (away from the camera), where the Farm shows green but the Keep's model is in front.
	# The match starts with the Keep selected, so nothing is selected first.
	game.selected_building = null
	hud.open_global_build(); game.global_plan_kind = &"farm"
	var spot := Vector3.INF
	for dz in range(-24,-15):
		for dx in range(-16,17):
			var point: Vector3 = keep.global_position+Vector3(dx*0.5,0,dz*0.5)
			point.y = 0
			if network.update_global_preview(point) and picker.pick_object(camera.unproject_position(point)) == keep:
				spot = point; break
		if spot != Vector3.INF: break
	if not check(spot != Vector3.INF,"Behind the Keep there should be a green Farm spot with the Keep's model in front of it"): return
	if not check(farm_plans().is_empty(),"No Farm plan should stand yet"): return
	var screen := camera.unproject_position(spot)
	mouse(screen,true); mouse(screen,false)
	await process_frame
	var plans := farm_plans()
	if not check(plans.size() == 1,"A click on the green spot behind the Keep should place the Farm plan"): return
	var start: Vector2i = network.footprint_start(spot,network.plan_spec(&"farm").size)
	if not check(plans[0].start == start,"The Farm plan should stand where the footprint showed green"): return
	if not check(game.selected_building != keep,"The click should not select the Keep instead"): return
	# On the Keep itself the Farm can't go, so a click there selects the Keep as before.
	hud.open_global_build(); game.global_plan_kind = &"farm"
	var on_keep := camera.unproject_position(keep.global_position+Vector3(0,2,0))
	if not check(not network.update_global_preview(Plane(Vector3.UP,0).intersects_ray(camera.project_ray_origin(on_keep),camera.project_ray_normal(on_keep))),"The Farm should not fit on the Keep"): return
	mouse(on_keep,true); mouse(on_keep,false)
	await process_frame
	if not check(game.selected_building == keep and game.global_plan_kind.is_empty() and not hud.global_build_open,"A click on the Keep should select it and put the Build page away"): return
	if not check(farm_plans().size() == 1,"The click on the Keep should place nothing"): return
	setup.configured = false
	print("PLAN_CLICK_BEHIND_BUILDING_TEST_PASSED")
	quit(0)
