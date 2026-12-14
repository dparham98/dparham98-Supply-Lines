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
