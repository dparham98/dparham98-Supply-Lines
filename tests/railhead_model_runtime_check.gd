extends SceneTree
# Rendered: the Forward Railhead (docs/RAILHEAD_MODEL.md) on Two Lakes Terrain3D grass beside live
# Maglev track: construction site half-built, finished player-blue halt (play zoom & close-up), crane
# working in Run, enemy-red variant, and mid-collapse with RailheadDeathFx. Saves railhead_*.png.
const Bounds = preload("res://scripts/units/selection_bounds.gd")
const TestOutput = preload("res://tests/test_output.gd")
const Burst = preload("res://scripts/components/burst_effect.gd")
const TeamPaint = preload("res://scripts/components/team_paint.gd")
var game: Node3D
var network: Node
var rails: Node
var rig: Node
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
func lay_line_and_spot(depot: Node3D) -> Vector3:
	var reach: float = rails.depot_reach(depot)
	for angle in range(0,360,15):
		var out := Vector3.FORWARD.rotated(Vector3.UP,deg_to_rad(angle))
		for d in [reach-2.0,reach-4.0]:
			var first = rails.place("straight",depot.global_position+out*d,out,0,depot)
			if first == null: continue
			var mid := extend(first,depot,2)
			if mid != null:
				extend(mid,depot,2)
				var spot := find_railhead_spot(mid,depot)
				if spot != Vector3.INF: return spot
	return Vector3.INF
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
func shot(at: Vector3, distance: float, name: String) -> void:
	rig.focus_position(at,distance)
	for frame in range(150): rig.advance_camera(1.0/60)
	for frame in range(6): await process_frame
	await RenderingServer.frame_post_draw
	TestOutput.save_png(self,root.get_texture().get_image(),name+".png")
func run() -> void:
	root.size = Vector2i(1280,900)
	game = load("res://scenes/maps/lakes_skirmish.tscn").instantiate()
	root.add_child(game)
	for frame in range(5): await process_frame
	network = game.get_node("DepotNetwork")
	rails = game.get_node("RailNetwork")
	game.set_process(false)
	for name in ["EnemyPlayer","KnightsPlayer"]:
		var ai = game.get_node_or_null(name)
		if ai != null: ai.set_process(false)
	for group in ["units","depots","production_buildings","energy_generators","farms","houses","mines"]:
		for node in get_nodes_in_group(group): node.set_process(false)
	for fog in get_nodes_in_group("fog_of_war"): fog.free()
	game.get_node("Interface").visible = false
	var depot = game.depot
	depot.storage_capacity = 10000
	depot.energy = 2000; depot.iron = 2000
	rig = game.get_node("CameraRig")
	rig.set_process(false)
	rig.min_zoom = 4.0
	var spot := lay_line_and_spot(depot)
	if not check(spot != Vector3.INF,"No Railhead spot beside track on Two Lakes"): return
	# 1. Half-built construction site beside Maglev track.
	var plan = network.queue_plan(spot,&"railhead",null,false,false)
	if not check(plan != null,"Railhead plan not placed"): return
	plan.set_process(false)
	plan.added = {&"iron": int(plan.spec.iron*0.52)}
	plan.refresh_label()
	var centre: Vector3 = plan.get_node("Visuals/Model").global_position
	await shot(centre+Vector3(0,0.8,0),9.5,"railhead_site_close")
	# 2. Finished player-blue Railhead: play zoom and close-up, plus selection pick check.
	var head: Node3D = network.finish_plan(plan)
	plan.queue_free()
	if not check(is_instance_valid(head),"Railhead did not finish"): return
	head.set_process(false)
	if head.has_node("Label"): head.get_node("Label").visible = false
	await process_frame
	var model: Node3D = head.get_node("Visuals/Model")
	model.player.advance(0.6)
	await shot(head.global_position,28.0,"railhead_playzoom")
	var screen: Vector2 = rig.camera.unproject_position(head.global_position+Vector3(0,1.6,0))
	if not check(Bounds.hit_distance(head,rig.camera,screen) < INF,"Railhead not pickable on its shelter"): return
	await shot(head.global_position+Vector3(0,1.1,0),9.5,"railhead_idle_close")
	# 3. Working state (Run: jib crane swivelled toward track).
	model.show_running(true)
	model.player.advance(0.4)
	model.player.advance(1.6)
	await shot(head.global_position+Vector3(0,1.1,0),9.5,"railhead_working_close")
	# 4. Enemy-red team paint preview.
	TeamPaint.apply(model,"enemy")
	await shot(head.global_position+Vector3(0,1.1,0),9.5,"railhead_enemy_close")
	TeamPaint.apply(model,"player")
	# 5. Mid-collapse with RailheadDeathFx.
	head.take_damage(head.max_health)
	var effects: Node = model.get_children().filter(func(n): return n.get_script() == Burst)[0]
	model.player.advance(0.55); effects.player.advance(0.55)
	await shot(model.global_position+Vector3(0,1.0,0),11.0,"railhead_dying")
	game.free()
	print("RAILHEAD_MODEL_RUNTIME_CHECK_PASSED")
	quit(TestOutput.exit_code())
