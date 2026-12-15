extends SceneTree
# Headless, on Two Lakes (docs/RAIL_GRID.md): the cached tile footprints (RailNetwork.cells_for) match the geometric
# rule except on tiles whose centre lies on a piece's edge, give the same tiles for the same lattice spot however
# float noise falls, are far cheaper, and every piece the router plans can be laid as shown (no unfit moves).
const Grid := preload("res://scripts/rails/rail_grid.gd")
## A small stand-in for the terrain grid: just what RailGrid reads.
class FakeGround:
	extends RefCounted
	var grid_size := Vector2i(12,12)
	var terrain_cells := PackedByteArray()
	var tiles: Array = []
	func _init() -> void:
		terrain_cells.resize(144)
		terrain_cells.fill(0)
		tiles.resize(144)
		for i in range(144): tiles[i] = {"terrain": 0}
	func set_terrain(cell: Vector2i, terrain: int) -> void:
		terrain_cells[cell.y*12+cell.x] = terrain
		tiles[cell.y*12+cell.x]["terrain"] = terrain
	func get_terrain(cell: Vector2i) -> int:
		return int(tiles[cell.y*12+cell.x]["terrain"]) if cell.x >= 0 and cell.y >= 0 and cell.x < 12 and cell.y < 12 else -1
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
	# A 2.4 m bed covers 2 or 3 tiles across, whichever way it faces and wherever its centre line lies (tile edge or centre).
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
			if not check(best == 2 or best == 3,"A straight facing %d at offset %.2f covers %d tiles across, not 2 or 3" % [heading,offset,best]): return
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
	# 5. Regions on a small map: a wall of water splits it; one tile of wall cleared joins it, but only if the gap is wide
	# enough for a bed (two tiles); a single-tile gap still holds back a 3 m bed.
	var fake := FakeGround.new()
	for y in range(12): fake.set_terrain(Vector2i(6,y),1)
	var small = Grid.new(fake,func(c): return true)
	small.build_regions()
	var west: Array = [Vector2i(2,5)]
	var east: Array = [Vector2i(9,5)]
	if not check(not small.cells_can_join(west,east),"A wall of water should split the map"): return
	if not check(small.cells_can_join(west,[Vector2i(3,8)]),"One side of the wall is one region"): return
	fake.set_terrain(Vector2i(6,5),0)
	small.join_cleared(Vector2i(6,5))
	if not check(not small.cells_can_join(west,east),"A one-tile gap is too narrow for a bed and should not join the regions"): return
	fake.set_terrain(Vector2i(6,6),0)
	small.join_cleared(Vector2i(6,6))
	if not check(small.cells_can_join(west,east),"A two-tile gap should join the regions"): return
	# The same, labelled on a worker thread, with a tile cleared while it ran.
	var fake2 := FakeGround.new()
	for y in range(12): fake2.set_terrain(Vector2i(6,y),1)
	var threaded = Grid.new(fake2,func(c): return true)
	threaded.start_regions()
	fake2.set_terrain(Vector2i(6,5),0); fake2.set_terrain(Vector2i(6,6),0)
	threaded.join_cleared(Vector2i(6,5)); threaded.join_cleared(Vector2i(6,6))
	var waited := 0
	while not threaded.regions_ready() and waited < 200: await process_frame; waited += 1
	if not check(threaded.regions_built and threaded.cells_can_join(west,east),"Tiles cleared while the worker ran should be joined once it is done"): return
	# 6. On Two Lakes: the four mines nothing can reach are turned down at once; the others are still planned.
	waited = 0
	while not rails.grid.regions_ready() and waited < 600: await process_frame; waited += 1
	if not check(rails.grid.regions_built,"The regions should be labelled"): return
	var walled := 0
	for mine in mines:
		var started := Time.get_ticks_usec()
		var found: int = rails.suggest_route(depot,mine)
		var spent := (Time.get_ticks_usec()-started)/1000.0
		if found == 0:
			walled += 1
			if not check(rails._router.last_expanded == 0 and spent < 100.0,"%s has no track: it should be turned down without a search (%d states, %.0f ms)" % [mine.name,rails._router.last_expanded,spent]): return
		rails._set_plan([])
	print("%d of %d mines turned down without a search" % [walled,mines.size()])
	if not check(walled == 4,"Expected 4 unreachable mines, got %d" % walled): return
	# 7. The router's bit-row footprint check answers as the plain tile rule does, for every move, with tiles it keeps
	# clear (blocked) and with forest planted where the lattice runs.
	var router = preload("res://scripts/rails/rail_router.gd").new(rails)
	var forest_cell := Vector2i(250,250)
	for dx in range(-3,4):
		for dz in range(-3,4):
			var tile: Dictionary = ground.tiles[(forest_cell.y+dz)*ground.grid_size.x+forest_cell.x+dx]
			tile.terrain = 3; tile.terrain_buildable = false; tile.walkable = false; tile.buildable = false
	var shut := {}
	for i in range(300): shut[Vector2i(rng.randi_range(20,480),rng.randi_range(20,480))] = true
	router.blocked = shut
	router._read_clear()
	var clear_count := 0
	var checked := 0
	for i in range(1500):
		var point := Vector2i(rng.randi_range(-95,95),rng.randi_range(-95,95))
		if i < 600:
			var near: Vector3 = ground.to_local(ground.tile_to_world(forest_cell+Vector2i(rng.randi_range(-12,12),rng.randi_range(-12,12))))/router.step
			point = Vector2i(roundi(near.x),roundi(near.z))
		for key in range(12):
			var move_xf: Transform3D = router._moves[key].transform
			move_xf.origin += router.world(point)
			var cells: Array[Vector2i] = rails.cells_for(router._kind_of[key],move_xf)
			var expected: bool = rails.ground_clear(cells) and not cells.any(func(c): return shut.has(c))
			var low := Vector2i(1000000,1000000)
			var high := -low
			for c in cells: low = low.min(c); high = high.max(c)
			if low.x < 0 or low.y < 0 or high.x >= ground.grid_size.x or high.y >= ground.grid_size.y: continue
			checked += 1
			var got: bool = router._move_clear(point,key)
			if got: clear_count += 1
			if not check(got == expected,"Move %d from %s: bit rows say %s, the tile rule says %s" % [key,point,got,expected]): return
	print("%d moves checked against the tile rule, %d clear" % [checked,clear_count])
	if not check(checked > 5000 and clear_count > 500 and clear_count < checked-500,"The bit-row check should be tried on both clear and blocked moves"): return
	print("RAIL_GRID_TEST_PASSED")
	quit(0)
