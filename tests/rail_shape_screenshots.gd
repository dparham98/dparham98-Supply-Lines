extends SceneTree
# Not a test: lays the Depot-to-mine track in each shape on Two Lakes and saves a picture of each (run with a display,
# e.g. xvfb-run). Output: docs/images/rail_shape_<label>.png
var game: Node3D
func _initialize() -> void: call_deferred("run")
func run() -> void:
	game = load("res://scenes/maps/lakes_skirmish.tscn").instantiate()
	root.add_child(game)
	for frame in range(5): await process_frame
	game.set_process(false)
	var rails = game.get_node("RailNetwork")
	rails.set_process(false)
	var depot: Node3D = game.depot
	depot.set_process(false)
	depot.storage_capacity = 100000; depot.iron = 50000; depot.energy = 50000
	for unit in get_nodes_in_group("units"): unit.set_process(false)
	for light in game.find_children("*","DirectionalLight3D",true,false): light.light_energy *= 2.5
	for env in game.find_children("*","WorldEnvironment",true,false):
		env.environment.ambient_light_energy = maxf(env.environment.ambient_light_energy,1.0)
	var mines := get_nodes_in_group("mines")
	mines.sort_custom(func(a,b): return a.global_position.distance_to(depot.global_position) < b.global_position.distance_to(depot.global_position))
	var mine: Node3D = null
	for m in mines: if m.name == "Mine13": mine = m
	if mine == null: mine = mines[3]
	root.size = Vector2i(1400,900)
	var rig = game.get_node("CameraRig"); rig.set_process(false)
	game.get_node("Interface").visible = false
	for fog in get_nodes_in_group("fog_of_war"): fog.queue_free()
	var fog_node := game.find_child("FogOfWar",true,false)
	if fog_node != null: fog_node.queue_free()
	var runs := [["standard",false,false],["compact",true,false],["compact_8heading",true,true]]
	for r in runs:
		rails.compact_shape = r[1]
		rails.eight_headings = r[2]
		var n: int = rails.suggest_route(depot,mine)
		var iron: int = rails.plan_cost()
		var laid: Array = rails.commit_plan()
		var lo := Vector3(INF,0,INF); var hi := Vector3(-INF,0,-INF)
		for p in laid:
			lo = Vector3(minf(lo.x,p.global_position.x),0,minf(lo.z,p.global_position.z))
			hi = Vector3(maxf(hi.x,p.global_position.x),0,maxf(hi.z,p.global_position.z))
		var centre := (lo+hi)*0.5
		var span := maxf(hi.x-lo.x,hi.z-lo.z)
		rig.focus_position(centre,maxf(40.0,span*1.15))
		for frame in range(200): rig.advance_camera(1.0/60)
		for frame in range(4): await process_frame
		await RenderingServer.frame_post_draw
		var img := root.get_texture().get_image()
		img.save_png("res://docs/images/rail_shape_%s.png" % r[0])
		print("SHOT %s pieces %d iron %d span %.0f" % [r[0],n,iron,span])
		for p in laid:
			rails.unregister(p,true)
			p.queue_free()
		await process_frame
	quit(0)
