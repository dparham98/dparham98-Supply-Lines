extends SceneTree
# Headless, on Two Lakes (docs/RAIL_GRID.md): the cached tile footprints (RailNetwork.cells_for) match the geometric
# rule except on tiles whose centre lies on a piece's edge, give the same tiles for the same lattice spot however
# float noise falls, are far cheaper, and every piece the router plans can be laid as shown (no unfit moves).
var game: Node3D
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
## Whether `cell`'s centre is within 2 mm of the piece's edge: a tile the geometric rule may round either way.
func on_edge(rails, kind: String, xf: Transform3D, cell: Vector2i) -> bool:
	var p: Node3D = rails.probe(kind)
	var local: Vector3 = xf.affine_inverse()*game.ground.tile_to_world(cell)
	var verdicts := {}
	for dx in [-0.002,0.0,0.002]:
		for dz in [-0.002,0.0,0.002]: verdicts[p.local_inside(local+Vector3(dx,0,dz))] = true
	return verdicts.size() > 1
func run() -> void:
	game = load("res://scenes/maps/lakes_skirmish.tscn").instantiate()
	root.add_child(game)
	for frame in range(3): await process_frame
	game.set_process(false)
	var rails = game.get_node("RailNetwork")
	rails.set_process(false)
	var ground = game.ground
	var rng := RandomNumberGenerator.new()
	rng.seed = 12
	var step: float = rails.probe("straight").length()*0.5
	# 1. Agreement with the geometric rule, on lattice spots and off them.
	var compared := 0
	var edge_ties := 0
	for kind in ["straight","curve","fork_left","fork_right"]:
		for heading in range(4):
			for i in range(60):
				var spot := Vector3(rng.randf_range(-200,200),0,rng.randf_range(-200,200))
				if i < 40: spot = Vector3(roundf(spot.x/step)*step,0,roundf(spot.z/step)*step)
				var xf: Transform3D = rails.transform_for(kind,spot,Vector3(cos(heading*PI*0.5),0,sin(heading*PI*0.5)),0)
				var cached: Array[Vector2i] = rails.cells_for(kind,xf)
				var geometric: Array[Vector2i] = rails.cells_for_geometric(kind,xf)
				compared += 1
				for cell in cached:
					if not geometric.has(cell):
						if not check(on_edge(rails,kind,xf,cell),"%s heading %d at %s: cached tile %s is not an edge tile" % [kind,heading,spot,cell]): return
						edge_ties += 1
				for cell in geometric:
					if not cached.has(cell):
						if not check(on_edge(rails,kind,xf,cell),"%s heading %d at %s: geometric tile %s is missing and not an edge tile" % [kind,heading,spot,cell]): return
						edge_ties += 1
	print("%d pieces compared, %d edge-tile differences" % [compared,edge_ties])
	# A 3 m bed covers 3 tiles across, whichever way it faces and wherever its centre line lies (tile edge or centre).
	for heading in range(4):
		for offset in [0.0,0.25,0.5,0.75]:
			var spot := Vector3(40.0+offset,0,40.0+offset*0.5)
			var direction := Vector3(cos(heading*PI*0.5),0,sin(heading*PI*0.5))
			var run_xf: Transform3D = rails.transform_for("straight",spot,direction,0)
			var along := {}
			for cell in rails.cells_for("straight",run_xf):
				var line: int = cell.x if heading%2 == 0 else cell.y
				along[line] = along.get(line,0)+1
			var best: int = along.values().max()
			if not check(best == 3,"A straight facing %d at offset %.2f covers %d tiles across, not 3" % [heading,offset,best]): return
	# 2. The same lattice spot gives the same tiles whatever float noise lies on its transform.
	for i in range(200):
		var spot := Vector3(roundf(rng.randf_range(-200,200)/step)*step,0,roundf(rng.randf_range(-200,200)/step)*step)
		var heading := rng.randi_range(0,3)
		var kind: String = ["straight","curve"][rng.randi_range(0,1)]
		var direction := Vector3(cos(heading*PI*0.5),0,sin(heading*PI*0.5))
		var xf: Transform3D = rails.transform_for(kind,spot,direction,0)
		var noisy := xf
		noisy.origin += Vector3(rng.randf_range(-1e-6,1e-6),0,rng.randf_range(-1e-6,1e-6))
		noisy.basis = noisy.basis.rotated(Vector3.UP,rng.randf_range(-1e-7,1e-7))
		if not check(rails.cells_for(kind,xf) == rails.cells_for(kind,noisy),"%s at %s: float noise changed the tiles" % [kind,spot]): return
	# 3. Speed: laid footprints are looked up, not worked out.
	var xf: Transform3D = rails.transform_for("curve",Vector3(30,0,30),Vector3.RIGHT,0)
	rails.cells_for("curve",xf)
	var t := Time.get_ticks_usec()
	for i in range(500): rails.cells_for("curve",xf)
	var cached_us := (Time.get_ticks_usec()-t)/500.0
	t = Time.get_ticks_usec()
	for i in range(50): rails.cells_for_geometric("curve",xf)
	var geometric_us := (Time.get_ticks_usec()-t)/50.0
	print("a curve's tiles: %.1f us cached, %.1f us geometric" % [cached_us,geometric_us])
	if not check(cached_us*5.0 < geometric_us,"Cached footprints should be at least 5 times cheaper"): return
	# 4. Every piece of a planned route can be laid as planned.
	var depot: Node3D = game.depot
	var mines := get_nodes_in_group("mines")
	mines.sort_custom(func(a,b): return a.global_position.distance_to(depot.global_position) < b.global_position.distance_to(depot.global_position))
	var routes := 0
	for mine in mines.slice(0,8):
		var pieces: int = rails.suggest_route(depot,mine)
		if pieces == 0: rails._set_plan([]); continue
		routes += 1
		var unfit: Dictionary = rails.unfit_moves(rails.pending.map(func(e): return {kind = e.kind, transform = e.transform, move = 0}),{})
		if not check(unfit.is_empty(),"%s: a planned piece's tiles are not clear" % mine.name): return
		rails._set_plan([])
	if not check(routes >= 4,"Expected at least 4 routes planned, got %d" % routes): return
	print("RAIL_GRID_TEST_PASSED")
	quit(0)
