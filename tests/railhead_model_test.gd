extends SceneTree
# Headless: the Forward Railhead model (assets/models/buildings/railhead.glb via
# scenes/models/railhead_model.tscn, docs/RAILHEAD_MODEL.md) fits its 4 x 4 m footprint with boarding
# steps toward +Z, keeps baked painterly textures plus live team_color surfaces, starts every track on
# frame 0, scrubs Build during construction, runs its jib crane while a train is docked, and leaves a
# collapsing wreck with RailheadDeathFx on destruction.
const Burst = preload("res://scripts/components/burst_effect.gd")
const TeamPaint = preload("res://scripts/components/team_paint.gd")
const ROOT := "Rig/railhead_root/"
const MODEL := "res://scenes/models/railhead_model.tscn"
var game: Node3D
var network: Node
var rails: Node
func _initialize() -> void: call_deferred("run")
func check(ok: bool, message: String) -> bool:
	if ok: return true
	push_error(message); quit(1); return false
func part(model: Node3D, name: String) -> Node3D:
	return model.get_node(ROOT+name)
func _in_effect(mesh: Node, top: Node) -> bool:
	var node := mesh.get_parent()
	while node != null and node != top:
		if node.get_script() == Burst: return true
		node = node.get_parent()
	return false
func extent(node: Node3D, space: Node3D) -> AABB:
	var box := AABB()
	var first := true
	for mesh in node.find_children("*","MeshInstance3D",true,false):
		if _in_effect(mesh,node): continue
		if not (mesh as MeshInstance3D).is_visible_in_tree(): continue
		if mesh.global_transform.basis.get_scale().x < 0.01: continue
		for i in range(8):
			var p: Vector3 = space.global_transform.affine_inverse()*(mesh.global_transform*mesh.get_aabb().get_endpoint(i))
			if first: box = AABB(p,Vector3.ZERO); first = false
			else: box = box.expand(p)
	return box
func lay_from(depot: Node3D) -> Node3D:
	var reach: float = rails.depot_reach(depot)
	for angle in range(0,360,15):
		var out := Vector3.FORWARD.rotated(Vector3.UP,deg_to_rad(angle))
		for d in [reach-2.0,reach-4.0,reach-6.0]:
			var piece = rails.place("straight",depot.global_position+out*d,out,0,depot)
			if piece != null: return piece
	return null
func extend(piece: Node3D, depot: Node3D, count: int) -> Node3D:
	var last := piece
	for i in range(count):
		var far: Dictionary = {}
		for end in last.ends():
			if far.is_empty() or end.position.distance_to(depot.global_position) > far.position.distance_to(depot.global_position): far = end
		var spot: Dictionary = rails.placement("straight",far.position,far.out)
		if spot.is_empty(): return null
		var next: Node3D = rails.lay("straight",spot.transform,depot)
		if next == null: return null
		last = next
	return last
func find_railhead_spot(piece: Node3D, depot: Node3D) -> Vector3:
	var spec: Dictionary = network.plan_spec(&"railhead")
	var far: Dictionary = {}
	for e in piece.ends():
		if far.is_empty() or e.position.distance_to(depot.global_position) > far.position.distance_to(depot.global_position): far = e
	var side: Vector3 = (far.out as Vector3).cross(Vector3.UP).normalized()
	for sgn in [1.0,-1.0]:
		for along in [2.4,1.2,3.6]:
			var candidate: Vector3 = far.position-far.out*along+side*sgn*(2.0+piece.half_width()+1.0)
			var start: Vector2i = network.footprint_start(candidate,spec.size)
			if network.plan_terrain_valid(start,spec.size,&"railhead") and not network.plan_overlaps(start,spec.size) and rails.track_beside(start,spec.size,"player"):
				return candidate
	return Vector3.INF
func run() -> void:
	game = load("res://scenes/maps/resource_skirmish.tscn").instantiate()
	root.add_child(game)
	for i in range(3): await process_frame
	network = game.get_node("DepotNetwork")
	rails = game.get_node("RailNetwork")
	game.set_process(false)
	for group in ["units","depots","production_buildings","energy_generators"]:
		for node in get_nodes_in_group(group): node.set_process(false)
	var depot = game.depot
	depot.storage_capacity = 10000
	depot.energy = 2000; depot.iron = 2000
	# 1. Clips, loop modes, frame-0 start keys, baked painterly atlas & team_color preservation.
	var probe: Node3D = load(MODEL).instantiate()
	root.add_child(probe)
	var player: AnimationPlayer = probe.player
	for clip in ["Idle","Run","Build","Die"]:
		if not check(player.has_animation(clip),"Railhead clip %s missing: %s" % [clip,player.get_animation_list()]): return
		var animation := player.get_animation(clip)
		if not check((animation.loop_mode == Animation.LOOP_LINEAR) == (clip in ["Idle","Run"]),"%s loop mode wrong" % clip): return
		for track in range(animation.get_track_count()):
			if not check(animation.track_get_key_count(track) > 0 and is_zero_approx(animation.track_get_key_time(track,0)),"%s track %s does not start at frame 0" % [clip,animation.track_get_path(track)]): return
	var has_painted := false
	var has_team := false
	var has_signal := false
	for mesh_inst in probe.find_children("*","MeshInstance3D",true,false):
		var mesh: Mesh = (mesh_inst as MeshInstance3D).mesh
		if mesh == null: continue
		for s in range(mesh.get_surface_count()):
			var mat := mesh.surface_get_material(s)
			if mat == null: continue
			if mat.resource_name == "railhead_painted_pbr":
				has_painted = true
				var sm := mat as StandardMaterial3D
				if not check(sm != null and sm.albedo_texture != null and sm.normal_texture != null,"railhead_painted_pbr missing albedo or normal texture"): return
			elif mat.resource_name == "team_color":
				has_team = true
			elif mat.resource_name == "rhd_signal_glass":
				has_signal = true
	if not check(has_painted and has_team and has_signal,"Missing expected materials: painted=%s team=%s signal=%s" % [has_painted,has_team,has_signal]): return
	# TeamPaint should recolour team_color and team_color_shadow on canopy and pennant for player and enemy.
	var painted_count := TeamPaint.apply(probe,"player")
	if not check(painted_count >= 3,"Expected >=3 team_color/shadow surfaces painted, got %d" % painted_count): return
	var canopy: MeshInstance3D = part(probe,"canopy")
	var team_surf := -1
	for s in range(canopy.mesh.get_surface_count()):
		if canopy.mesh.surface_get_material(s).resource_name == "team_color": team_surf = s
	if not check(team_surf >= 0 and canopy.get_surface_override_material(team_surf) == TeamPaint.paint_for("player"),"Player team_color not painted on canopy"): return
	TeamPaint.apply(probe,"enemy")
	if not check(canopy.get_surface_override_material(team_surf) == TeamPaint.paint_for("enemy"),"Enemy team_color not painted on canopy"): return
	probe.free()
	# 2. Lay track and queue a Railhead construction plan beside it: verify Build scrubbing.
	var first_piece := lay_from(depot)
	if not check(first_piece != null,"Could not lay track from Depot"): return
	var far_piece := extend(first_piece,depot,3)
	if not check(far_piece != null,"Could not extend track"): return
	var spot := find_railhead_spot(far_piece,depot)
	if not check(spot != Vector3.INF,"Could not find valid Railhead spot beside track"): return
	var plan = network.queue_plan(spot,&"railhead",null,false,false)
	if not check(plan != null,"Railhead plan not placed: "+game.message): return
	plan.set_process(false)
	var site_model: Node3D = plan.get_node_or_null("Visuals/Model")
	if not check(site_model != null and site_model.scene_file_path == MODEL,"Railhead plan should display railhead_model.tscn"): return
	var grid: Node3D = plan.get_node("Visuals/Grid")
	if not check(Vector2(site_model.position.x,site_model.position.z).is_equal_approx(Vector2(grid.position.x,grid.position.z)),"Site model should align with footprint grid"): return
	if not check(part(site_model,"plinth").scale.y < 0.01 and part(site_model,"shelter_frame").scale.y < 0.01,"Nothing should stand before construction starts"): return
	var iron: int = plan.spec.iron
	plan.added = {&"iron": iron/2}
	plan.refresh_label()
	var half: float = plan.progress_fraction()
	if not check(site_model.player.assigned_animation == &"Build" and absf(site_model.player.current_animation_position/site_model.player.get_animation(&"Build").length-half) < 0.01,"Build clip should track progress: %.2f" % half): return
	if not check(part(site_model,"shelter_frame").scale.y > 0.99 and part(site_model,"cargo_bales").scale.y < 0.01,"Half built: shelter up, cargo bales not yet"): return
	plan.added = {&"iron": iron}
	plan.refresh_label()
	for n in ["plinth","shelter_frame","canopy","signal_mast","cargo_crates","cargo_bales"]:
		if not check(part(site_model,n).scale.is_equal_approx(Vector3.ONE),"Fully built site should show %s" % n): return
	# 3. Finish the Railhead and verify footprint bounds, height, Idle & Run animation.
	var head: Node3D = network.finish_plan(plan)
	plan.queue_free()
	if not check(is_instance_valid(head) and head.is_in_group("railheads"),"Railhead did not finish"): return
	head.set_process(false)
	await process_frame
	var model: Node3D = head.get_node("Visuals/Model")
	if not check(model.scene_file_path == MODEL and model.has_method("show_running"),"Railhead does not use the rigged model"): return
	var box := extent(model,head)
	if not check(absf(box.position.y) < 0.05 and box.end.y > 3.8 and box.end.y < 4.2,"Railhead height wrong: y %.2f..%.2f" % [box.position.y,box.end.y]): return
	if not check(box.position.x > -2.01 and box.end.x < 2.01 and box.position.z > -2.01 and box.end.z < 2.01,"Railhead outside 4 x 4 footprint: %s" % box): return
	if not check(box.size.x > 3.7 and box.size.z > 3.7,"Railhead should fill its 4 x 4 footprint: %s" % box): return
	# Idle with no train stopped.
	head._process(0.1)
	if not check(not model.running() and model.player.assigned_animation == &"Idle","Railhead without train should stand Idle"): return
	var turret := part(model,"crane_base/crane_turret")
	var idle_basis := turret.transform.basis
	model.player.advance(0.8)
	if not check(turret.transform.basis.is_equal_approx(idle_basis),"Idle: jib crane turret should stay still"): return
	# Run animation moves jib crane turret smoothly.
	model.show_running(true)
	if not check(model.running() and model.player.assigned_animation == &"Run","Railhead show_running(true) should play Run"): return
	model.player.advance(0.4)
	model.player.advance(1.6)
	if not check(not turret.transform.basis.is_equal_approx(idle_basis),"Run: jib crane turret should swivel"): return
	# 4. Destruction leaves wreck playing Die + Burst death FX, then sinks and frees itself.
	var parent := head.get_parent()
	head.take_damage(head.max_health)
	if not check(head.is_queued_for_deletion() and not head.is_in_group("railheads"),"Destroyed Railhead should free and leave groups"): return
	if not check(model.get_parent() == parent and model.dying() and model.player.assigned_animation == &"Die","Destroyed Railhead should leave dying model behind"): return
	var effects := model.get_children().filter(func(n): return n.get_script() == Burst)
	if not check(effects.size() == 1,"Dying Railhead should spawn RailheadDeathFx"): return
	model.player.advance(model.player.get_animation(&"Die").length+0.1)
	await process_frame
	if not check(not is_instance_valid(model) or model.is_queued_for_deletion(),"Railhead wreck should free itself after Die"): return
	game.free()
	print("RAILHEAD_MODEL_TEST_PASSED")
	quit(0)
