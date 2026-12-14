class_name RailGrid
extends RefCounted
## Tile-grid checks for track (docs/RAIL_GRID.md). Track needs a chain of open tiles, so every question the lattice
## router asks of the ground is answered here from flat arrays, not from the tile dictionaries:
##
## - `open`: one byte per tile, 1 where track may be laid, 0 where not, 2 not read yet. A tile is read from the
##   ground once (`RailNetwork.ground_clear`'s rule) and kept until `forget()`, which the network calls whenever a
##   search starts, so a building or a tree gone since is seen.
## - Footprints: the tiles under a piece depend only on its kind, its heading and where its start sits inside a
##   tile. They are worked out once for each such case, as offsets from the start tile, and reused by the router,
##   the plan and the laid piece alike. A tile centre on a piece's edge can no longer round one way for a search
##   and the other for the laid piece, which is why plans needed `unfit_moves` retries.
##
## The grid owns no scene state and has no node dependencies beyond the terrain grid it reads, so it can be tested
## and timed headless.
var ground
var size := Vector2i.ZERO
var open := PackedByteArray()
## Tiles the search treats as blocked though the ground is clear (build sites; docs/ENEMY_AI.md).
var blocked := {}
var _read := 0
## {footprint id: [index offsets: PackedInt32Array, cell offsets: Array[Vector2i], low: Vector2i, high: Vector2i]}
var _footprints := {}
## How many tiles one footprint query touched in total, for timing.
var checks := 0
## The ground rule for one tile, or true to ask the network (set by the network: it knows `rail` and `occupied_by`).
var rule: Callable
func _init(terrain_grid, tile_rule: Callable) -> void:
	ground = terrain_grid
	rule = tile_rule
	size = ground.grid_size
	forget()
## Drops every tile read so far; the next question reads the ground afresh.
func forget() -> void:
	if size != ground.grid_size: size = ground.grid_size
	open.resize(size.x*size.y)
	open.fill(2)
	for cell in blocked:
		if in_bounds(cell): open[cell.y*size.x+cell.x] = 0
	_read = 0
func in_bounds(cell: Vector2i) -> bool:
	return cell.x >= 0 and cell.y >= 0 and cell.x < size.x and cell.y < size.y
## Whether track may be laid on one tile.
func tile_open(cell: Vector2i) -> bool:
	if not in_bounds(cell): return false
	var index := cell.y*size.x+cell.x
	var known := open[index]
	if known == 2:
		known = 1 if rule.call(cell) else 0
		open[index] = known
		_read += 1
	return known == 1
## Tiles read from the ground since the last forget().
func tiles_read() -> int: return _read
## Whether every tile of a footprint placed with its start tile at `base` is open. `entry` is a footprint from
## footprint().
func footprint_open(base: Vector2i, entry: Array) -> bool:
	var low: Vector2i = base+entry[2]
	var high: Vector2i = base+entry[3]
	if low.x < 0 or low.y < 0 or high.x >= size.x or high.y >= size.y: return false
	var start := base.y*size.x+base.x
	var offsets: Array = entry[1]
	var indices: PackedInt32Array = entry[0]
	checks += indices.size()
	for i in range(indices.size()):
		var index := start+indices[i]
		var known := open[index]
		if known == 2:
			known = 1 if rule.call(base+(offsets[i] as Vector2i)) else 0
			open[index] = known
			_read += 1
		if known == 0: return false
	return true
## The footprint stored under `id`, or null.
func footprint(id) -> Variant:
	return _footprints.get(id)
## Stores a footprint worked out by the caller: tile offsets from the start tile.
func set_footprint(id, offsets: Array[Vector2i]) -> Array:
	var low := Vector2i(1000000,1000000)
	var high := -low
	var indices := PackedInt32Array()
	for offset in offsets:
		low = low.min(offset)
		high = high.max(offset)
		indices.append(offset.y*size.x+offset.x)
	var entry := [indices,offsets,low,high]
	_footprints[id] = entry
	return entry
## The tiles whose centres lie within `half_width` of the segment a-b (tile units, tile centres at +0.5), between the
## ends: the footprint of a straight run, without sampling or float transforms of nodes. Used by the asset study.
static func segment_cells(a: Vector2, b: Vector2, half_width: float) -> Array[Vector2i]:
	var found: Array[Vector2i] = []
	var low := Vector2i(floori(minf(a.x,b.x)-half_width),floori(minf(a.y,b.y)-half_width))
	var high := Vector2i(ceili(maxf(a.x,b.x)+half_width),ceili(maxf(a.y,b.y)+half_width))
	var along := b-a
	var length_squared := along.length_squared()
	for z in range(low.y,high.y+1):
		for x in range(low.x,high.x+1):
			var centre := Vector2(x+0.5,z+0.5)
			var t := 0.0 if length_squared == 0.0 else clampf((centre-a).dot(along)/length_squared,0.0,1.0)
			if centre.distance_to(a+along*t) <= half_width: found.append(Vector2i(x,z))
	return found

# ---- regions: which ground can be joined at all
## The ground a track bed could ever cross, as connected regions (docs/RAIL_GRID.md). A bed is 3 tiles wide and always
## covers the 2x2 tiles round every point of its centre line, so its centre line runs through "corners" (the points
## where four tiles meet) whose four tiles are all open terrain, from one corner to a neighbouring one. Two places
## with no chain of such corners between them can never be joined by track, however the search is run, and the
## search is not started. Only the terrain counts (grass and desert; not buildings, units or track), so a region is
## never smaller than the ground really allows: this turns down no path that exists. Forest cleared later joins
## regions (join_cleared()).
##
## `_parent` is a union-find over the corners (size.x+1 by size.y+1 points; corner (x, y) is the top-left of tile
## (x, y)); a corner that is not a chain link holds -1.
var _parent := PackedInt32Array()
var _corners := Vector2i.ZERO
var regions_built := false
## The terrain a bed can cross (RailNetwork.ground_clear: grass 0 and desert 2).
func _terrain_open(cell: Vector2i) -> bool:
	if not in_bounds(cell): return false
	var terrain: int = ground.get_terrain(cell)
	return terrain == 0 or terrain == 2
func _corner_open(x: int, y: int) -> bool:
	return _terrain_open(Vector2i(x-1,y-1)) and _terrain_open(Vector2i(x,y-1)) and _terrain_open(Vector2i(x-1,y)) and _terrain_open(Vector2i(x,y))
func _find(index: int) -> int:
	var parent := _parent
	while parent[index] != index:
		parent[index] = parent[parent[index]]
		index = parent[index]
	return index
func _link(a: int, b: int) -> void:
	var ra := _find(a)
	var rb := _find(b)
	if ra != rb: _parent[maxi(ra,rb)] = mini(ra,rb)
## Starts labelling the regions on a worker thread, from a copy of the map's terrain (it reads nothing else, so
## the game carries on meanwhile). Until it is done nothing is turned down. regions_ready() picks the result up.
var _task := -1
## Forest cleared while the worker was labelling, joined once it is done.
var _cleared_early: Array[Vector2i] = []
func start_regions() -> void:
	if _task >= 0 or regions_built: return
	var bytes: PackedByteArray = ground.terrain_cells.duplicate()
	_task = WorkerThreadPool.add_task(build_regions.bind(bytes),false,"rail regions")
## Whether the regions are labelled, collecting the worker's result when it has finished.
func regions_ready() -> bool:
	if regions_built: return true
	if _task < 0 or not WorkerThreadPool.is_task_completed(_task): return false
	WorkerThreadPool.wait_for_task_completion(_task)
	_task = -1
	regions_built = true
	var early := _cleared_early
	_cleared_early = []
	for cell in early: join_cleared(cell)
	return true
## Labels the regions from `terrain_bytes` (the map's terrain, one byte a tile; the ground's own when empty). Takes
## about 0.4 s on a 500 by 500 map, which is why start_regions() runs it on a worker thread. Touches only this
## object's arrays, so it is safe there.
func build_regions(terrain_bytes := PackedByteArray()) -> void:
	if terrain_bytes.is_empty(): terrain_bytes = ground.terrain_cells
	_corners = size+Vector2i.ONE
	var parent := PackedInt32Array()
	parent.resize(_corners.x*_corners.y)
	parent.fill(-1)
	var width := size.x
	# Corners are open where four open tiles (grass 0, desert 2) meet.
	for y in range(1,size.y):
		var row := y*width
		for x in range(1,width):
			var here := terrain_bytes[row+x]
			var left := terrain_bytes[row+x-1]
			var up := terrain_bytes[row-width+x]
			var diagonal := terrain_bytes[row-width+x-1]
			if (here == 0 or here == 2) and (left == 0 or left == 2) and (up == 0 or up == 2) and (diagonal == 0 or diagonal == 2):
				parent[y*_corners.x+x] = y*_corners.x+x
	_parent = parent
	for y in range(1,size.y):
		for x in range(1,width):
			var index := y*_corners.x+x
			if _parent[index] < 0: continue
			if _parent[index-1] >= 0: _link(index,index-1)
			var above := index-_corners.x
			if _parent[above] >= 0: _link(index,above)
			if _parent[above-1] >= 0: _link(index,above-1)
			if _parent[above+1] >= 0: _link(index,above+1)
	if _task < 0: regions_built = true
## Terrain that became open (forest cleared, `ground.forest_cleared`): its corners join their neighbours.
func join_cleared(cell: Vector2i) -> void:
	if not regions_built:
		if _task >= 0: _cleared_early.append(cell)
		return
	if not in_bounds(cell): return
	for corner in [cell,cell+Vector2i(1,0),cell+Vector2i(0,1),cell+Vector2i(1,1)]:
		if corner.x < 1 or corner.y < 1 or corner.x >= size.x or corner.y >= size.y: continue
		var index: int = corner.y*_corners.x+corner.x
		if _parent[index] < 0:
			if not _corner_open(corner.x,corner.y): continue
			_parent[index] = index
		for dy in range(-1,2):
			for dx in range(-1,2):
				if dx == 0 and dy == 0: continue
				var other: int = (corner.y+dy)*_corners.x+corner.x+dx
				if corner.x+dx >= 0 and corner.y+dy >= 0 and corner.x+dx < _corners.x and corner.y+dy < _corners.y and _parent[other] >= 0: _link(index,other)
## The region of the corner nearest `tile_position` (tile units, tile centres at +0.5), or -1 for none.
func region_at(tile_position: Vector2) -> int:
	var x := roundi(tile_position.x)
	var y := roundi(tile_position.y)
	if x < 0 or y < 0 or x >= _corners.x or y >= _corners.y: return -1
	var index := y*_corners.x+x
	return _find(index) if _parent[index] >= 0 else -1
## The regions that have a corner within `radius` tiles of `centre`.
func regions_near(centre: Vector2, radius: float) -> Dictionary:
	var found := {}
	var span := ceili(radius)
	var cx := roundi(centre.x)
	var cy := roundi(centre.y)
	for dy in range(-span,span+1):
		for dx in range(-span,span+1):
			if Vector2(cx+dx-centre.x,cy+dy-centre.y).length() > radius: continue
			var region := region_at(Vector2(cx+dx,cy+dy))
			if region >= 0: found[region] = true
	return found
## Whether some ground within `a_radius` of `a` and some within `b_radius` of `b` (tile units) can be joined at all.
func can_join(a: Vector2, a_radius: float, b: Vector2, b_radius: float) -> bool:
	if not regions_built: return true
	var near_a := regions_near(a,a_radius)
	if near_a.is_empty(): return false
	for region in regions_near(b,b_radius):
		if near_a.has(region): return true
	return false
## The regions the corners of `cells` (tiles) belong to.
func regions_of_cells(cells: Array) -> Dictionary:
	var found := {}
	for cell in cells:
		for corner in [Vector2(cell.x,cell.y),Vector2(cell.x+1,cell.y),Vector2(cell.x,cell.y+1),Vector2(cell.x+1,cell.y+1)]:
			var region := region_at(corner)
			if region >= 0: found[region] = true
	return found
## Whether some ground under `a_cells` and some under `b_cells` can be joined at all (true until the regions are ready).
func cells_can_join(a_cells: Array, b_cells: Array) -> bool:
	if not regions_ready(): return true
	var near_a := regions_of_cells(a_cells)
	if near_a.is_empty(): return false
	for region in regions_of_cells(b_cells):
		if near_a.has(region): return true
	return false
