extends SceneTree
## Rendered (docs/SKY_PAVILION_MODEL.md): the Sky-Pavilion lifting off the Keep's dock, in flight with its pylons
## folded and its card, swinging its pylons down over the site, lowering the Keep's frame on its cables, letting go,
## flying off, the site it leaves (the frame and the Wood and Iron piles) and the Keep going up round the frame.
const TestOutput = preload("res://tests/test_output.gd")
var game: Node3D
var hud: CanvasLayer
var rig: Node3D
func _initialize() -> void: call_deferred("run")
func shot(name: String) -> void:
	hud._process(0)
	for _frame in range(6): await process_frame
	await RenderingServer.frame_post_draw
	TestOutput.save_png(self,root.get_texture().get_image(),name+".png")
func look(point: Vector3, distance: float) -> void:
	rig.focus_position(point,distance)
	for _f in range(180): rig.advance_camera(1.0/60.0)
func run() -> void:
	root.size = Vector2i(1280,900)
	game = load("res://scenes/maps/arthurian_skirmish.tscn").instantiate()
	root.add_child(game)
	await process_frame
	hud = game.get_node("Interface")
	rig = game.get_node("CameraRig")
	rig.set_process(false)
	var keep := game.get_node("Entities/Buildings/Keep")
	var network: Node = game.get_node("DepotNetwork")
	# The open Keep site farthest from anything that would shoot the pavilion down.
	var site = null
	var safest := 0.0
	for d in [56.0,64.0,72.0,84.0]:
		for angle in range(0,360,15):
			var point: Vector3 = keep.global_position+Vector3.RIGHT.rotated(Vector3.UP,deg_to_rad(angle))*d
			if not network.keep_site_refusal(point,"player").is_empty(): continue
			var clear := INF
			for foe in get_nodes_in_group("enemies"): clear = minf(clear,minf(foe.global_position.distance_to(point),foe.global_position.distance_to(keep.global_position.lerp(point,0.5))))
			if clear > safest: safest = clear; site = point
	if site == null: push_error("There should be a Keep site"); quit(1); return
	keep.pavilion_sites.append(site)
	keep._launch_pavilion()
	var pavilion: Node3D = get_nodes_in_group("sky_pavilions")[-1]
	if pavilion.get_node("Visuals/Model/Rig").find_child("pylon_FL",true,false) == null: push_error("The Sky-Pavilion should show its own model"); quit(1); return
	# 1. Lifting off the Keep.
	for i in range(45): await process_frame
	look(keep.global_position+Vector3(0,0,4),30.0)
	await shot("sky_pavilion_liftoff")
	# 2. In flight, selected.
	while is_instance_valid(pavilion) and pavilion.global_position.distance_to(keep.global_position) < 14.0: await process_frame
	for u in get_nodes_in_group("units"): u.set_selected(u == pavilion)
	look(pavilion.global_position,24.0)
	await shot("sky_pavilion_flight")
	# 3. Over the site: the fans up, the pylons swinging down and their legs running out.
	var waited := 0
	while is_instance_valid(pavilion) and not pavilion.unfolding and waited < 60*90: await process_frame; waited += 1
	var began := Time.get_ticks_msec()
	while is_instance_valid(pavilion) and Time.get_ticks_msec()-began < 1500: await process_frame
	if is_instance_valid(pavilion):
		look(pavilion.global_position,22.0)
		await shot("sky_pavilion_landing")
	# 4. Standing on its legs, the frame half way down on its cables.
	waited = 0
	while is_instance_valid(pavilion) and not pavilion.delivering and waited < 60*20: await process_frame; waited += 1
	began = Time.get_ticks_msec()
	while is_instance_valid(pavilion) and Time.get_ticks_msec()-began < 1900: await process_frame
	if not is_instance_valid(pavilion): push_error("The Sky-Pavilion should still be lowering its cargo"); quit(1); return
	if not get_nodes_in_group("construction_plans").filter(func(p): return p.kind == &"keep" and p.set_down).is_empty(): push_error("The site should not be down before the cargo is"); quit(1); return
	look(pavilion.global_position,22.0)
	await shot("sky_pavilion_lowering")
	# 5. Set down: the frame and the two piles where it left them, the craft winding in its hooks.
	waited = 0
	while is_instance_valid(pavilion) and waited < 60*20: await process_frame; waited += 1
	if is_instance_valid(pavilion): push_error("The Sky-Pavilion should have set its cargo down"); quit(1); return
	var plans := get_nodes_in_group("construction_plans").filter(func(p): return p.kind == &"keep" and p.set_down)
	if plans.size() != 1 or plans[0].progress_percent() != 50: push_error("It should set down a half-built Keep site"); quit(1); return
	var plan: Node3D = plans[0]
	if plan.get_node_or_null("Visuals/SetDown") == null: push_error("The site should show the frame it was given"); quit(1); return
	if plan.get_node_or_null("Visuals/Site") != null: push_error("A site that came by air has no fence"); quit(1); return
	if plan.shown_fraction() > 0.001: push_error("The Keep's own model should not have started"); quit(1); return
	var piles := get_nodes_in_group("material_piles").filter(func(p): return p.global_position.distance_to(plan.get_node("Visuals/SetDown").global_position) < 3.5)
	if piles.size() != 2: push_error("The Wood and the Iron should lie in front of the frame: %d piles" % piles.size()); quit(1); return
	began = Time.get_ticks_msec()
	while Time.get_ticks_msec()-began < 900: await process_frame
	look(site,22.0)
	await shot("sky_pavilion_released")
	# 6. Lifting off, pylons folding.
	began = Time.get_ticks_msec()
	while Time.get_ticks_msec()-began < 2300: await process_frame
	look(site,34.0)
	await shot("sky_pavilion_departing")
	# 7. The site alone, selected.
	for i in range(420): await process_frame
	game.selected_building = plan
	look(site,26.0)
	await shot("sky_pavilion_site")
	# 8. A Maiden's work: the Keep goes up round the frame.
	for step in [[15,"sky_pavilion_site_65"],[20,"sky_pavilion_site_85"]]:
		plan.work(null,step[0])
		for i in range(20): await process_frame
		look(site,30.0)
		await shot(step[1])
	print("SKY_PAVILION_RUNTIME_CHECK_PASSED")
	quit(TestOutput.exit_code())
