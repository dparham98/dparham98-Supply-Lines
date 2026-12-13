extends MeshInstance3D

## MINE_SITE is a recess cut into the side of a mountain, 4 cells across and 3 deep, in which only an Iron Mine can stand
## (docs/MINE_SITES.md). ORE is the older kind of deposit: a field of cells on which mines go anywhere.
enum Terrain { GRASS, WATER, DESERT, FOREST, MOUNTAIN, ORE, COAL, MINE_SITE }
const TERRAIN_NAMES = ["Grass", "Water", "Desert", "Forest", "Mountains", "Ore deposit (unassigned)", "Coal deposit", "Mine site"]
var grid_size := Vector2i(500, 500)
var tile_size := 1.0
## The map this grid plays on: one category byte per cell, row by row. Each map has its own file
## (docs/BALANCED_MAP.md); the terrain scene's material, mountains and scenery must be baked from the same file.
@export_file("*.bin") var cells_path := "res://assets/maps/terrain_cells.bin"
@export var harvesting_rules: HarvestingRules
## Wood left in each forest stand, keyed by stand (stand_of). A stand is the Forest cells of one STAND_CELLS x
## STAND_CELLS block of the grid: it holds forest_wood_per_tile for each of them, is cut and felled as one, and falls
## all at once (docs/FOREST_STANDS.md).
var forest_reserves: Dictionary = {}
const STAND_CELLS := 2
var iron_reserves: Dictionary = {}
var forest_sources: Dictionary = {}
var iron_mines: Dictionary = {}
var coal_reserves: Dictionary = {}
var coal_sources: Dictionary = {}
## Coal cells dug out this match. They are open ground from then on.
var cleared_coal: Dictionary = {}
## Each connected group of Coal cells: {cells: Array[Vector2i], center: Vector3}.
var coal_fields: Array[Dictionary] = []
var _coal_field_of: Dictionary = {}
signal coal_depleted(cell: Vector2i)
var tiles: Array = []
var terrain_cells: PackedByteArray
var navigation_grid := AStarGrid2D.new()
var forest_navigation: AStarGrid2D
var air_navigation: AStarGrid2D
var air_occupancy: Dictionary = {}
var cleared_forest: Dictionary = {}
signal forest_cleared(cell: Vector2i)
## Mines and mine sites hide the ore rocks drawn on and around their footprint (docs/IRON_MINE_MODEL.md).
signal ore_cover_changed(cells: Array, covered: bool)
## Cell -> how many mines or mine sites cover its ore rocks.
var ore_covered: Dictionary = {}
var _ore_covers: Dictionary = {}
## Cells of open ground kept clear in front of each mine site, out from its mouth.
const MINE_FRONT_DEPTH := 2
var _site_of: Dictionary = {}
var _clearing_mask: Image
var _clearing_texture: ImageTexture
var _mask_dirty := false

func _ready() -> void:
	terrain_cells = FileAccess.get_file_as_bytes(cells_path)
	assert(terrain_cells.size() == grid_size.x * grid_size.y)
	_find_coal_fields()
	navigation_grid.region = Rect2i(Vector2i.ZERO, grid_size)
	navigation_grid.cell_size = Vector2.ONE
	navigation_grid.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	navigation_grid.update()
	tiles.resize(grid_size.x * grid_size.y)
	for z in range(grid_size.y):
		for x in range(grid_size.x):
			var t := int(terrain_cells[z * grid_size.x + x])
			var open := t == Terrain.GRASS or t == Terrain.DESERT
			tiles[z * grid_size.x + x] = {"terrain": t, "terrain_buildable": open, "walkable": open, "buildable": open, "occupied_by": null}
			navigation_grid.set_point_solid(Vector2i(x, z), not open)
	_mark_mine_fronts()
	# State texture belongs to this match, never to the shared saved material/map.
	if material_override is ShaderMaterial:
		material_override = material_override.duplicate()
		# Red: cleared cells. Green: coal seams and the cells beside them, where the trees thin their leaves.
		_clearing_mask = Image.create(grid_size.x,grid_size.y,false,Image.FORMAT_RG8)
		_clearing_mask.fill(Color.BLACK)
		for field in coal_fields:
			for cell in field.cells: _mark_seam_near(cell)
		_clearing_texture = ImageTexture.create_from_image(_clearing_mask)
		material_override.set_shader_parameter("cleared_cells",_clearing_texture)
		# A Terrain3D ground (docs/TERRAIN3D.md) draws cleared cells from the same mask, on its own copy of its
		# material.
		var sculpted := get_node_or_null("../Terrain3D")
		if sculpted != null and sculpted.material != null:
			sculpted.material = sculpted.material.duplicate()
			sculpted.material.set_shader_param("cleared_cells",_clearing_texture)
	print("Terrain grid ready: ", tiles.size(), " cells")

func is_tile_in_bounds(pos: Vector2i) -> bool:
	return Rect2i(Vector2i.ZERO, grid_size).has_point(pos)

func get_terrain(pos: Vector2i) -> int:
	return int(tiles[pos.y * grid_size.x + pos.x]["terrain"]) if is_tile_in_bounds(pos) else -1

func get_tile_at_position(world_pos: Vector3) -> Variant:
	var local := to_local(world_pos)
	var pos := Vector2i(floori(local.x / tile_size + grid_size.x * 0.5), floori(local.z / tile_size + grid_size.y * 0.5))
	return pos if is_tile_in_bounds(pos) else null

## Whether every cell the straight segment from `from` to `to` passes through is open to a unit on `layer` that
## owns cells as `owner` (docs/PATHING.md). Each cell crossed is visited once, in order (a grid walk), rather than
## sampling points along the line: movement asks this hundreds of times a frame in a big battle. With `road_team`,
## every cell must also be that team's road (docs/KINGS_ROADS.md).
func segment_open(from: Vector3, to: Vector3, layer: int, owner: String, road_team := "") -> bool:
	var a := to_local(from)
	var b := to_local(to)
	var x0 := a.x/tile_size+grid_size.x*0.5
	var z0 := a.z/tile_size+grid_size.y*0.5
	var dx := b.x/tile_size+grid_size.x*0.5-x0
	var dz := b.z/tile_size+grid_size.y*0.5-z0
	var cell := Vector2i(floori(x0),floori(z0))
	var end := Vector2i(floori(x0+dx),floori(z0+dz))
	var step := Vector2i(1 if dx > 0.0 else -1,1 if dz > 0.0 else -1)
	# How far along the segment (0 to 1) each step across a cell edge costs, and where the next edge is.
	var t_dx := absf(1.0/dx) if dx != 0.0 else INF
	var t_dz := absf(1.0/dz) if dz != 0.0 else INF
	var next_x := ((cell.x+1-x0) if dx > 0.0 else (x0-cell.x))*t_dx if dx != 0.0 else INF
	var next_z := ((cell.y+1-z0) if dz > 0.0 else (z0-cell.y))*t_dz if dz != 0.0 else INF
	var left := absi(end.x-cell.x)+absi(end.y-cell.y)
	while true:
		if not can_traverse(cell,layer,owner): return false
		if not road_team.is_empty() and tiles[cell.y*grid_size.x+cell.x].get("road","") != road_team: return false
		if left <= 0: return true
		left -= 1
		if next_x < next_z: cell.x += step.x; next_x += t_dx
		else: cell.y += step.y; next_z += t_dz
	return true

## The cell under `world_pos`, or the nearest cell on the map when it lies off the edge.
func clamped_tile_at(world_pos: Vector3) -> Vector2i:
	var local := to_local(world_pos)
	var pos := Vector2i(floori(local.x / tile_size + grid_size.x * 0.5), floori(local.z / tile_size + grid_size.y * 0.5))
	return pos.clamp(Vector2i.ZERO, grid_size - Vector2i.ONE)

func tile_to_world(pos: Vector2i, height := 0.0) -> Vector3:
	return to_global(Vector3((pos.x + 0.5 - grid_size.x * 0.5) * tile_size, height, (pos.y + 0.5 - grid_size.y * 0.5) * tile_size))

func set_tile_feature(pos: Vector2i, feature: String, value) -> void:
	if not is_tile_in_bounds(pos): return
	var tile: Dictionary = tiles[pos.y * grid_size.x + pos.x]
	# Existing unit scripts may release an occupied cell; they must never make water/ore buildable.
	if feature == "buildable": tile[feature] = bool(value) and bool(tile["terrain_buildable"])
	elif feature == "occupied_by": tile[feature] = value
	else: return
	_sync_navigation(pos)

func is_tile_valid(pos: Vector2i) -> bool:
	if not is_tile_in_bounds(pos): return false
	var tile: Dictionary = tiles[pos.y * grid_size.x + pos.x]
	return bool(tile["terrain_buildable"]) and bool(tile["buildable"]) and tile["occupied_by"] == null

## Kept clear beside a Depot for building trucks (depot.gd): no building, and no unit is set down there.
func is_apron(pos: Vector2i) -> bool:
	return is_tile_in_bounds(pos) and tiles[pos.y * grid_size.x + pos.x].has("apron")

## `allow_units`: units standing on the footprint do not count against it, for walkable buildings (a Farm's
## field) whose plan need not wait for passers-by.
func is_footprint_valid(pos: Vector2i, size: Vector2i, allow_units := false) -> bool:
	if not is_tile_in_bounds(pos) or not is_tile_in_bounds(pos + size - Vector2i.ONE): return false
	for z in range(pos.y, pos.y + size.y):
		for x in range(pos.x, pos.x + size.x):
			var tile: Dictionary = tiles[z*grid_size.x+x]
			var open := is_tile_valid(Vector2i(x, z))
			if not open and allow_units and tile.occupied_by != null and str(tile.occupied_by).begins_with("agent_"): open = bool(tile.terrain_buildable) and bool(tile.buildable)
			if not open or tile.has("rail") or tile.has("apron") or tile.has("mine_front") or tile.has("field") or tile.has("road"): return false
	return true

## Round 3 (docs/ROUND3_CYBORG_ECONOMY.md): water channels between lakes where a Cyborg Hydro Dam may stand,
## crossing each one along x. Set per map on its TerrainGrid; a map with none has no dam sites.
@export var dam_channels: Array[Rect2i] = []
## The dam channel holding `cell`, or within `margin` cells of it; an empty Rect2i if none.
func dam_channel_at(cell: Vector2i, margin := 0) -> Rect2i:
	for channel in dam_channels:
		if channel.grow(margin).has_point(cell): return channel
	return Rect2i()
## Whether a Hydro Dam footprint fits: it lies inside one dam channel, and every cell is open water with nothing on
## it (no other dam, no track).
func dam_site_valid(start: Vector2i, size: Vector2i) -> bool:
	var rect := Rect2i(start,size)
	if not is_tile_in_bounds(start) or not is_tile_in_bounds(start+size-Vector2i.ONE): return false
	if not dam_channels.any(func(channel: Rect2i): return channel.encloses(rect)): return false
	for z in range(start.y,start.y+size.y):
		for x in range(start.x,start.x+size.x):
			var tile: Dictionary = tiles[z*grid_size.x+x]
			if int(tile.terrain) != Terrain.WATER or tile.occupied_by != null or tile.has("rail"): return false
	return true

## A Farm's field (docs/KNIGHTS_ECONOMY.md): any unit walks over it, nothing is built on it.
func is_field(pos: Vector2i) -> bool:
	return is_tile_in_bounds(pos) and tiles[pos.y * grid_size.x + pos.x].has("field")
## Marks or clears a Farm's field cell. The cell's walking and navigation are unchanged.
func set_field(pos: Vector2i, owner: String, on: bool) -> void:
	if not is_tile_in_bounds(pos): return
	var tile: Dictionary = tiles[pos.y * grid_size.x + pos.x]
	if on: tile["field"] = owner
	elif tile.get("field") == owner: tile.erase("field")
	if land_navigation != null: land_navigation.set_point_solid(pos,not land_open(pos))

## Kept clear in front of a mine site for the mine's rails and carts: units cross it, nothing is built on it.
func is_mine_front(pos: Vector2i) -> bool:
	return is_tile_in_bounds(pos) and tiles[pos.y * grid_size.x + pos.x].has("mine_front")

## The whole mine site a cell belongs to, or an empty rectangle for any other cell.
func mine_site_rect(cell: Vector2i) -> Rect2i:
	if get_terrain(cell) != Terrain.MINE_SITE: return Rect2i()
	if _site_of.has(cell): return _site_of[cell]
	var patch: Array[Vector2i] = [cell]
	var seen := {cell: true}
	var low := cell
	var high := cell
	var head := 0
	while head < patch.size():
		var at := patch[head]; head += 1
		low = Vector2i(mini(low.x,at.x),mini(low.y,at.y))
		high = Vector2i(maxi(high.x,at.x),maxi(high.y,at.y))
		for next in [at+Vector2i(1,0),at-Vector2i(1,0),at+Vector2i(0,1),at-Vector2i(0,1)]:
			if get_terrain(next) == Terrain.MINE_SITE and not seen.has(next):
				seen[next] = true
				patch.append(next)
	var rect := Rect2i(low,high-low+Vector2i.ONE)
	for member in patch: _site_of[member] = rect
	return rect

func _mark_mine_fronts() -> void:
	for z in range(grid_size.y):
		for x in range(grid_size.x):
			var cell := Vector2i(x,z)
			if int(tiles[z*grid_size.x+x].terrain) != Terrain.MINE_SITE: continue
			var rect := mine_site_rect(cell)
			if rect.position != cell: continue
			var facing := mine_site_facing(rect.position,rect.size)
			if facing == Vector2i.ZERO: continue
			for depth in range(MINE_FRONT_DEPTH):
				for step in range(rect.size.x if facing.x == 0 else rect.size.y):
					var front := Vector2i(rect.position.x+step,rect.end.y+depth if facing.y > 0 else rect.position.y-1-depth) if facing.x == 0 else Vector2i(rect.end.x+depth if facing.x > 0 else rect.position.x-1-depth,rect.position.y+step)
					if is_tile_in_bounds(front) and bool(tiles[front.y*grid_size.x+front.x].terrain_buildable): tiles[front.y*grid_size.x+front.x]["mine_front"] = true

func find_buildable_footprint(origin: Vector2i, size: Vector2i) -> Vector2i:
	if is_footprint_valid(origin, size): return origin
	for radius in range(1, maxi(grid_size.x, grid_size.y)):
		for offset in range(-radius, radius + 1):
			for p in [origin + Vector2i(offset, -radius), origin + Vector2i(offset, radius), origin + Vector2i(-radius, offset), origin + Vector2i(radius, offset)]:
				if is_footprint_valid(p, size): return p
	return Vector2i(-1, -1)

func find_nearest_open_tile(origin: Vector2i) -> Vector2i:
	return find_buildable_footprint(origin, Vector2i.ONE)

func get_terrain_path(start: Vector2i, goal: Vector2i) -> Array[Vector2i]:
	if not is_tile_in_bounds(start) or not is_tile_valid(goal): return []
	# The starting cell is occupied by this unit. Temporarily permit only that point.
	var was_solid := navigation_grid.is_point_solid(start)
	navigation_grid.set_point_solid(start, false)
	var path: Array[Vector2i] = navigation_grid.get_id_path(start, goal)
	navigation_grid.set_point_solid(start, was_solid)
	return path

func print_tile_state(pos: Vector2i) -> void:
	if is_tile_in_bounds(pos): print("Tile ", pos, ": ", tiles[pos.y * grid_size.x + pos.x])


# Existing ground APIs stay available for legacy actors, construction and logistics.
func can_traverse(pos: Vector2i, layer: int = 0, owner: String = "") -> bool:
	if not is_tile_in_bounds(pos): return false
	if layer == MobilityRules.Layer.AIR:
		return not air_occupancy.has(pos) or (not owner.is_empty() and air_occupancy[pos] == owner)
	var tile: Dictionary = tiles[pos.y*grid_size.x+pos.x]
	if tile.occupied_by != null and (owner.is_empty() or tile.occupied_by != owner): return false
	if layer == MobilityRules.Layer.FOREST and tile.terrain == Terrain.FOREST: return true
	return bool(tile.terrain_buildable) and bool(tile.buildable)
func _sync_navigation(pos: Vector2i) -> void:
	var solid := not can_traverse(pos)
	navigation_grid.set_point_solid(pos,solid)
	for grid in road_navigation.values(): grid.set_point_solid(pos,solid)
	if forest_navigation != null: forest_navigation.set_point_solid(pos,not can_traverse(pos,MobilityRules.Layer.FOREST))
	if land_navigation != null: land_navigation.set_point_solid(pos,not land_open(pos))
func set_air_occupant(pos: Vector2i, owner: String, occupied: bool) -> void:
	if not is_tile_in_bounds(pos): return
	if occupied:
		assert(can_traverse(pos,MobilityRules.Layer.AIR,owner))
		air_occupancy[pos] = owner
	elif air_occupancy.get(pos) == owner: air_occupancy.erase(pos)
	if air_navigation != null: air_navigation.set_point_solid(pos,air_occupancy.has(pos))
func navigation_for(layer: int) -> AStarGrid2D:
	if layer == MobilityRules.Layer.GROUND: return navigation_grid
	var grid := forest_navigation if layer == MobilityRules.Layer.FOREST else air_navigation
	if grid != null: return grid
	grid = _new_grid()
	for z in range(grid_size.y):
		for x in range(grid_size.x): grid.set_point_solid(Vector2i(x,z),not can_traverse(Vector2i(x,z),layer))
	if layer == MobilityRules.Layer.FOREST: forest_navigation = grid
	else: air_navigation = grid
	return grid
## `team`: the side the unit is on. A ground unit's trip from and to land near its side's roads is planned on that
## side's road grid, so it takes the road where the road is quicker (docs/KINGS_ROADS.md).
func actor_path(start: Vector2i, goal: Vector2i, layer: int, owner: String, team := "") -> Array[Vector2i]:
	if not is_tile_in_bounds(start) or not can_traverse(start,layer,owner) or not can_traverse(goal,layer,owner): return []
	var grid := navigation_for(layer)
	if layer == MobilityRules.Layer.GROUND:
		var roads := road_grid(team,start,goal)
		if roads != null: grid = roads
	var start_solid := grid.is_point_solid(start)
	var goal_solid := grid.is_point_solid(goal)
	grid.set_point_solid(start,false)
	grid.set_point_solid(goal,false)
	# A search that cannot succeed floods every cell it can reach first, ten times the cost of a long route; a crowd
	# of units walling in a free cell near a rally point or a target set that off for every unit headed there, each
	# time it planned again. A goal or start sealed in a small pocket is turned down before the search.
	var path: Array[Vector2i] = []
	if not sealed(grid,goal,start) and not sealed(grid,start,goal): path = grid.get_id_path(start,goal)
	grid.set_point_solid(start,start_solid)
	grid.set_point_solid(goal,goal_solid)
	return path
## Pockets smaller than this are found by `sealed`; larger ones are left to the route search itself.
const POCKET_CELLS := 256
## Whether `from` lies in a pocket of open cells, smaller than POCKET_CELLS, that does not hold `other`. The
## grid moves diagonally only past open corners, so side neighbours alone decide what is joined.
func sealed(grid: AStarGrid2D, from: Vector2i, other: Vector2i) -> bool:
	var seen := {from: true}
	var queue: Array[Vector2i] = [from]
	var head := 0
	while head < queue.size():
		var cell := queue[head]
		head += 1
		for next in [cell+Vector2i.RIGHT,cell+Vector2i.LEFT,cell+Vector2i.DOWN,cell+Vector2i.UP]:
			if next == other: return false
			if seen.has(next) or not grid.is_in_boundsv(next) or grid.is_point_solid(next): continue
			if queue.size() >= POCKET_CELLS: return false
			seen[next] = true
			queue.append(next)
	return true
func nearest_actor_cell(origin: Vector2i, layer: int, owner: String = "") -> Vector2i:
	if can_traverse(origin,layer,owner): return origin
	for radius in range(1,maxi(grid_size.x,grid_size.y)):
		for offset in range(-radius,radius+1):
			for point in [origin+Vector2i(offset,-radius),origin+Vector2i(offset,radius),origin+Vector2i(-radius,offset),origin+Vector2i(radius,offset)]:
				if can_traverse(point,layer,owner): return point
	return Vector2i(-1,-1)
## Clears the forest stand `pos` is in: all its cells open at once (docs/FOREST_STANDS.md).
func clear_forest(pos: Vector2i) -> bool:
	if get_terrain(pos) != Terrain.FOREST: return false
	forest_reserves[stand_of(pos)] = 0
	for cell in stand_cells(pos):
		cleared_forest[cell] = true
		_open_cell(cell)
		forest_cleared.emit(cell)
	return true
## The forest stand a cell is in: its STAND_CELLS x STAND_CELLS block of the grid.
static func stand_of(cell: Vector2i) -> Vector2i:
	return Vector2i(floori(cell.x/float(STAND_CELLS)),floori(cell.y/float(STAND_CELLS)))
## The Forest cells still standing in the stand `cell` is in, row by row.
func stand_cells(cell: Vector2i) -> Array[Vector2i]:
	var found: Array[Vector2i] = []
	var first := stand_of(cell)*STAND_CELLS
	for z in range(first.y,first.y+STAND_CELLS):
		for x in range(first.x,first.x+STAND_CELLS):
			var at := Vector2i(x,z)
			if is_tile_in_bounds(at) and get_terrain(at) == Terrain.FOREST: found.append(at)
	return found
## The cell that stands for the stand `cell` is in (its first Forest cell, row by row), or (-1,-1) when it is gone.
## Every cell of a stand answers for the stand; this one is used to tell stands apart.
func stand_anchor(cell: Vector2i) -> Vector2i:
	var cells := stand_cells(cell)
	return cells[0] if not cells.is_empty() else Vector2i(-1,-1)
## The middle of the stand `cell` is in, on the ground: where its handle stands and its circle is drawn.
func stand_center(cell: Vector2i) -> Vector3:
	var cells := stand_cells(cell)
	if cells.is_empty(): return tile_to_world(cell)
	var total := Vector3.ZERO
	for at in cells: total += tile_to_world(at)
	return total/cells.size()
## The anchors of the stands with wood left that have a cell in `area`, row by row.
func stands_in(area: Rect2i) -> Array[Vector2i]:
	var found: Array[Vector2i] = []
	var seen := {}
	for z in range(area.position.y,area.end.y):
		for x in range(area.position.x,area.end.x):
			var at := Vector2i(x,z)
			if forest_amount(at) <= 0: continue
			var stand := stand_of(at)
			if seen.has(stand): continue
			seen[stand] = true
			found.append(stand_anchor(at))
	return found
# Turns a cell into bare open ground for the rest of the match: navigation, building and the drawn surface.
func _open_cell(pos: Vector2i) -> void:
	var tile: Dictionary = tiles[pos.y*grid_size.x+pos.x]
	tile.terrain = Terrain.GRASS
	tile.terrain_buildable = true
	tile.walkable = true
	tile.buildable = true
	_sync_navigation(pos)
	if _clearing_mask != null:
		_clearing_mask.set_pixel(pos.x,pos.y,Color(1.0,_clearing_mask.get_pixel(pos.x,pos.y).g,0.0))
		_mask_dirty = true
## Hides the ore rocks on `footprint` and `margin` cells around it until uncover_ore(key). Covers may overlap.
func cover_ore(key: String, footprint: Array, margin := 1) -> void:
	uncover_ore(key)
	var cells: Array[Vector2i] = []
	var seen := {}
	for at in footprint:
		for dz in range(-margin,margin+1):
			for dx in range(-margin,margin+1):
				var cell: Vector2i = at+Vector2i(dx,dz)
				if seen.has(cell) or not is_tile_in_bounds(cell): continue
				seen[cell] = true
				cells.append(cell)
	_ore_covers[key] = cells
	var changed: Array[Vector2i] = []
	for cell in cells:
		ore_covered[cell] = int(ore_covered.get(cell,0))+1
		if ore_covered[cell] == 1: changed.append(cell)
	if not changed.is_empty(): ore_cover_changed.emit(changed,true)
func uncover_ore(key: String) -> void:
	if not _ore_covers.has(key): return
	var changed: Array[Vector2i] = []
	for cell in _ore_covers[key]:
		ore_covered[cell] = int(ore_covered.get(cell,1))-1
		if ore_covered[cell] <= 0:
			ore_covered.erase(cell)
			changed.append(cell)
	_ore_covers.erase(key)
	if not changed.is_empty(): ore_cover_changed.emit(changed,false)
func _process(_delta: float) -> void:
	if _mask_dirty:
		_clearing_texture.update(_clearing_mask)
		_mask_dirty = false

## Wood left in the stand `cell` is in, or 0 when `cell` is not standing Forest.
func forest_amount(cell: Vector2i) -> int:
	if get_terrain(cell) != Terrain.FOREST: return 0
	var stand := stand_of(cell)
	if not forest_reserves.has(stand): forest_reserves[stand] = stand_wood(cell)
	return forest_reserves[stand]
## The wood a stand holds when untouched: forest_wood_per_tile for each of its Forest cells.
func stand_wood(cell: Vector2i) -> int:
	return harvesting_rules.forest_wood_per_tile*stand_cells(cell).size()
## The joined Forest round `cell` (edges touching), for inspecting it (docs/CURSORS.md): {tiles, wood, capped}. The
## search stops at `limit` tiles, and `capped` says so.
func forest_patch(cell: Vector2i, limit := 4000) -> Dictionary:
	var result := {tiles = 0, wood = 0, capped = false}
	if forest_amount(cell) <= 0: return result
	var seen := {cell: true}
	var queue: Array[Vector2i] = [cell]
	var stands := {}
	while not queue.is_empty():
		var at: Vector2i = queue.pop_back()
		# A stand is one tile, whichever of its cells the search reaches first.
		var stand := stand_of(at)
		if not stands.has(stand):
			stands[stand] = true
			result.tiles += 1
			result.wood += forest_amount(at)
		if result.tiles >= limit:
			result.capped = true
			break
		for step in [Vector2i.LEFT,Vector2i.RIGHT,Vector2i.UP,Vector2i.DOWN]:
			var next: Vector2i = at+step
			if seen.has(next) or not is_tile_in_bounds(next) or forest_amount(next) <= 0: continue
			seen[next] = true
			queue.append(next)
	return result
## Takes wood from the stand `cell` is in; the stand falls when the last is taken.
func harvest_forest(cell: Vector2i, requested: int) -> int:
	var taken := mini(maxi(0,requested),forest_amount(cell))
	if taken <= 0: return 0
	var stand := stand_of(cell)
	forest_reserves[stand] = forest_amount(cell)-taken
	if forest_reserves[stand] == 0: clear_forest(cell)
	return taken
## The Forest cell to cut after `cell` runs out (docs/FOREST_HAND_ON.md): the nearest one with wood left within
## harvesting_rules.forest_search_cells, or (-1,-1). Nearest to the cut cell first, so the worker keeps eating into
## the edge it has opened; ties go to the worker's side.
func next_forest_cell(cell: Vector2i, near: Vector3) -> Vector2i:
	var reach: int = harvesting_rules.forest_search_cells
	var best := Vector2i(-1,-1)
	var best_distance := INF
	for z in range(cell.y-reach,cell.y+reach+1):
		for x in range(cell.x-reach,cell.x+reach+1):
			var other := Vector2i(x,z)
			if stand_of(other) == stand_of(cell) or forest_amount(other) <= 0: continue
			var cells := cell.distance_squared_to(other)
			if cells > reach*reach: continue
			var d: float = cells+tile_to_world(other).distance_to(near)*0.001
			if d < best_distance: best = other; best_distance = d
	return best
## The harvest handle of the stand `cell` is in, one per stand, standing at its middle; null when it has no wood.
func forest_source(cell: Vector2i) -> Node3D:
	if forest_amount(cell) <= 0: return null
	var stand := stand_of(cell)
	if forest_sources.has(stand) and is_instance_valid(forest_sources[stand]): return forest_sources[stand]
	var anchor := stand_anchor(cell)
	var source = load("res://scripts/economy/forest_harvest_source.gd").new()
	source.ground = self; source.cell = anchor
	source.full = stand_wood(anchor)
	source.name = "Forest_%d_%d" % [anchor.x,anchor.y]
	add_child(source)
	source.global_position = stand_center(anchor)
	forest_sources[stand] = source
	return source
## Coal (docs/BALANCED_MAP.md): every Coal cell holds harvesting_rules.coal_per_tile. Workers take it straight from
## the cell, as they take wood from a Forest cell, and a cell that runs out is dug out to open ground.
func _find_coal_fields() -> void:
	var at := terrain_cells.find(Terrain.COAL)
	while at >= 0:
		var first := Vector2i(at%grid_size.x,at/grid_size.x)
		if not _coal_field_of.has(first):
			var field := {"cells": [] as Array[Vector2i], "center": Vector3.ZERO}
			var open: Array[Vector2i] = [first]
			_coal_field_of[first] = coal_fields.size()
			while not open.is_empty():
				var cell: Vector2i = open.pop_back()
				field.cells.append(cell)
				field.center += tile_to_world(cell)
				for dz in range(-1,2):
					for dx in range(-1,2):
						var next := cell+Vector2i(dx,dz)
						if is_tile_in_bounds(next) and not _coal_field_of.has(next) and terrain_cells[next.y*grid_size.x+next.x] == Terrain.COAL:
							_coal_field_of[next] = coal_fields.size()
							open.append(next)
			field.center /= field.cells.size()
			coal_fields.append(field)
		at = terrain_cells.find(Terrain.COAL,at+1)
## How strongly the trees thin their leaves over a coal cell, and over the cells around it, in the clearing
## mask's green channel. The leaves stay thick a cell further out.
const SEAM_THIN := 1.0
const SEAM_EDGE_THIN := 0.55
func _seam_thin_at(cell: Vector2i) -> float:
	var thin := 0.0
	for dz in range(-1,2):
		for dx in range(-1,2):
			var other := cell+Vector2i(dx,dz)
			if coal_amount(other) > 0: thin = maxf(thin,SEAM_THIN if other == cell else SEAM_EDGE_THIN)
	return thin
func _set_seam_thin(cell: Vector2i) -> void:
	if not is_tile_in_bounds(cell): return
	var pixel := _clearing_mask.get_pixel(cell.x,cell.y)
	pixel.g = _seam_thin_at(cell)
	_clearing_mask.set_pixel(cell.x,cell.y,pixel)
func _mark_seam_near(cell: Vector2i) -> void:
	for dz in range(-1,2):
		for dx in range(-1,2):
			_set_seam_thin(cell+Vector2i(dx,dz))
## A dug-out cell no longer thins the leaves around it, unless coal is left beside them.
func _unmark_seam_near(cell: Vector2i) -> void:
	if _clearing_mask == null: return
	_mark_seam_near(cell)
	_mask_dirty = true
func coal_amount(cell: Vector2i) -> int:
	if get_terrain(cell) != Terrain.COAL: return 0
	return coal_reserves.get(cell,harvesting_rules.coal_per_tile)
func harvest_coal(cell: Vector2i, requested: int) -> int:
	var taken := mini(maxi(0,requested),coal_amount(cell))
	if taken <= 0: return 0
	coal_reserves[cell] = coal_amount(cell)-taken
	if coal_reserves[cell] == 0:
		cleared_coal[cell] = true
		_open_cell(cell)
		_unmark_seam_near(cell)
		coal_depleted.emit(cell)
	return taken
## Coal taken through a mine on the seam (docs/COAL_MINES.md): from anywhere in the field the cell belongs to, and
## the ground is left as it is. Nothing is dug out or opened.
func mine_coal(cell: Vector2i, requested: int) -> int:
	var field := coal_field_at(cell)
	if field.is_empty(): return 0
	var taken := 0
	for other in field.cells:
		if taken >= requested: break
		var part := mini(requested-taken,coal_amount(other))
		if part <= 0: continue
		coal_reserves[other] = coal_amount(other)-part
		taken += part
	return taken
## The mine standing on a Coal cell's field, if there is one.
func coal_mine_at(cell: Vector2i) -> Node3D:
	var field := coal_field_at(cell)
	if field.is_empty(): return null
	for other in field.cells:
		var mine = iron_mines.get(other)
		if is_instance_valid(mine): return mine
	return null
## The field a Coal cell belongs to, also after it has been dug out. Empty for any other cell.
func coal_field_at(cell: Vector2i) -> Dictionary:
	return coal_fields[_coal_field_of[cell]] if _coal_field_of.has(cell) else {}
func coal_field_remaining(field: Dictionary) -> int:
	var total := 0
	for cell in field.get("cells",[]): total += coal_amount(cell)
	return total
## The cell of the same field to work after `cell` runs out: the nearest one that still holds coal.
func next_coal_cell(cell: Vector2i, near: Vector3) -> Vector2i:
	var best := Vector2i(-1,-1)
	var best_distance := INF
	for other in coal_field_at(cell).get("cells",[]):
		if coal_amount(other) <= 0: continue
		# Nearest to the dug-out cell, which is open ground a worker can stand on; ties go to the worker's side.
		var d: float = cell.distance_squared_to(other)+tile_to_world(other).distance_to(near)*0.001
		if d < best_distance: best = other; best_distance = d
	return best
func coal_source(cell: Vector2i) -> Node3D:
	if coal_amount(cell) <= 0: return null
	if coal_sources.has(cell): return coal_sources[cell]
	var source = load("res://scripts/economy/coal_harvest_source.gd").new()
	source.ground = self; source.cell = cell
	source.name = "Coal_%d_%d" % [cell.x,cell.y]
	add_child(source)
	source.global_position = tile_to_world(cell)
	coal_sources[cell] = source
	return source
func iron_amount(cell: Vector2i) -> int:
	if get_terrain(cell) == Terrain.MINE_SITE: return iron_reserves.get(cell,harvesting_rules.iron_per_site_tile)
	return iron_reserves.get(cell,harvesting_rules.iron_per_tile) if get_terrain(cell) == Terrain.ORE else 0
## The way a mine on this footprint looks out of its recess: the side with open ground all along it and Mountain
## all along the side opposite. Zero when the footprint has no such side.
func mine_site_facing(start: Vector2i, size: Vector2i) -> Vector2i:
	for facing in [Vector2i(0,1),Vector2i(0,-1),Vector2i(1,0),Vector2i(-1,0)]:
		var backed := true
		for i in range(size.x if facing.x == 0 else size.y):
			var behind := Vector2i(start.x+i,start.y-1 if facing.y > 0 else start.y+size.y) if facing.x == 0 else Vector2i(start.x-1 if facing.x > 0 else start.x+size.x,start.y+i)
			var front := Vector2i(start.x+i,start.y+size.y if facing.y > 0 else start.y-1) if facing.x == 0 else Vector2i(start.x+size.x if facing.x > 0 else start.x-1,start.y+i)
			if get_terrain(behind) != Terrain.MOUNTAIN or not (get_terrain(front) in [Terrain.GRASS,Terrain.DESERT]): backed = false
		if backed: return facing
	return Vector2i.ZERO
## Sets the iron left in a cell (a mine's `site_reserve`).
func set_iron_amount(cell: Vector2i, amount: int) -> void:
	iron_reserves[cell] = maxi(0,amount)
func extract_iron(cell: Vector2i, requested: int) -> int:
	var taken := mini(maxi(0,requested),iron_amount(cell))
	iron_reserves[cell] = iron_amount(cell)-taken
	return taken
func ore_footprint_valid(start: Vector2i, size: Vector2i) -> bool:
	if not is_tile_in_bounds(start) or not is_tile_in_bounds(start+size-Vector2i.ONE): return false
	var reserves := 0
	# All of one kind: an ore field, a mine site (which must also have its back to a mountain), or a coal seam.
	var kind := get_terrain(start)
	if kind != Terrain.ORE and kind != Terrain.MINE_SITE and kind != Terrain.COAL: return false
	for z in range(start.y,start.y+size.y):
		for x in range(start.x,start.x+size.x):
			var cell := Vector2i(x,z)
			if get_terrain(cell) != kind or tiles[z*500+x].occupied_by != null or tiles[z*500+x].has("rail") or tiles[z*500+x].has("apron"): return false
			reserves += iron_amount(cell)
	# A coal mine draws on its whole seam, and a seam takes one mine.
	if kind == Terrain.COAL: return coal_field_remaining(coal_field_at(start)) > 0 and coal_mine_at(start) == null
	# A mine takes its whole site, which must open onto ground on one side.
	if kind == Terrain.MINE_SITE and (mine_site_rect(start) != Rect2i(start,size) or mine_site_facing(start,size) == Vector2i.ZERO): return false
	return reserves > 0

func _new_grid() -> AStarGrid2D:
	var grid := AStarGrid2D.new()
	grid.region = Rect2i(Vector2i.ZERO,grid_size)
	grid.cell_size = Vector2.ONE
	grid.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	grid.update()
	return grid

# ---- King's Roads (docs/KINGS_ROADS.md)
## A road cell's "road" feature holds the team whose road it is. Each team with a road has its own ground route grid
## here: the ground grid with every cell off that team's roads costing 1 / its path weight. Raising the cost off the
## road, rather than lowering it on the road, keeps the search's straight-line estimate from ever overestimating, so
## the route found really is the quickest. Built when the team lays its first road, then kept in step.
var road_navigation: Dictionary = {}
## Per team, the ROAD_BUCKET-metre squares within ROAD_REACH_BUCKETS squares of its roads. A trip from and to such
## squares is planned on the team's road grid; any other trip on the ground grid, which is quicker to search.
var _road_near: Dictionary = {}
var _road_buckets: Dictionary = {}
const ROAD_BUCKET := 8
const ROAD_REACH_BUCKETS := 3
## Where a road may be laid (land_open), whatever units stand there: built the first time a road is planned.
var land_navigation: AStarGrid2D
## The team whose road the cell is, or "".
func road_team(cell: Vector2i) -> String:
	return String(tiles[cell.y*grid_size.x+cell.x].get("road","")) if is_tile_in_bounds(cell) else ""
func is_road(cell: Vector2i, team: String) -> bool:
	return is_tile_in_bounds(cell) and tiles[cell.y*grid_size.x+cell.x].get("road","") == team
func has_roads(team: String) -> bool: return road_navigation.has(team)
## The team whose road is under `world_pos`, or "".
func road_team_at(world_pos: Vector3) -> String:
	var cell = get_tile_at_position(world_pos)
	return road_team(cell) if cell != null else ""
## Whether a road may run over the cell: grass or desert (or cleared forest) with no building, Farm field, Depot
## apron or mine front on it. Units standing there don't count. A cell already a road is open too.
func land_open(pos: Vector2i) -> bool:
	if not is_tile_in_bounds(pos): return false
	var tile: Dictionary = tiles[pos.y*grid_size.x+pos.x]
	if not bool(tile.terrain_buildable) or tile.has("field") or tile.has("apron") or tile.has("mine_front"): return false
	return tile.occupied_by == null or str(tile.occupied_by).begins_with("agent_")
## The centre line of a road from `from` to `to` over open land, both cells included, or [] when there is none.
func road_route(from: Vector2i, to: Vector2i) -> Array[Vector2i]:
	if from == to or not land_open(from) or not land_open(to): return []
	if land_navigation == null:
		land_navigation = _new_grid()
		for z in range(grid_size.y):
			for x in range(grid_size.x):
				if not land_open(Vector2i(x,z)): land_navigation.set_point_solid(Vector2i(x,z))
	# _sync_navigation and set_field keep the grid up; a Depot's apron is written straight to its cells, so a cell
	# found closed on the route is shut and the route searched again round it.
	for attempt in range(8):
		if sealed(land_navigation,from,to) or sealed(land_navigation,to,from): return []
		var path: Array[Vector2i] = land_navigation.get_id_path(from,to)
		var closed := path.filter(func(cell): return not land_open(cell))
		if closed.is_empty(): return path
		for cell in closed: land_navigation.set_point_solid(cell)
	return []
## Lays `team`'s road over `cells` (docs/KINGS_ROADS.md). A cell that is not open land, or is a road already (the
## team's or another's), is left as it is. `path_weight`: a road cell's share of the usual route cost for the team's
## units. Returns the cells newly laid.
func lay_road(cells: Array[Vector2i], team: String, path_weight: float) -> Array[Vector2i]:
	var grid: AStarGrid2D = road_navigation.get(team)
	if grid == null:
		grid = _new_grid()
		grid.fill_weight_scale_region(grid.region,1.0/clampf(path_weight,0.05,1.0))
		for z in range(grid_size.y):
			for x in range(grid_size.x):
				if navigation_grid.is_point_solid(Vector2i(x,z)): grid.set_point_solid(Vector2i(x,z))
		road_navigation[team] = grid
		_road_near[team] = {}
		_road_buckets[team] = {}
	var near: Dictionary = _road_near[team]
	var buckets: Dictionary = _road_buckets[team]
	var laid: Array[Vector2i] = []
	for cell in cells:
		if not land_open(cell) or tiles[cell.y*grid_size.x+cell.x].has("road"): continue
		tiles[cell.y*grid_size.x+cell.x]["road"] = team
		grid.set_point_weight_scale(cell,1.0)
		laid.append(cell)
		var bucket := Vector2i(cell.x/ROAD_BUCKET,cell.y/ROAD_BUCKET)
		if buckets.has(bucket): continue
		buckets[bucket] = true
		for z in range(-ROAD_REACH_BUCKETS,ROAD_REACH_BUCKETS+1):
			for x in range(-ROAD_REACH_BUCKETS,ROAD_REACH_BUCKETS+1): near[bucket+Vector2i(x,z)] = true
	return laid
## The team's road grid for a trip from `start` to `goal` near its roads, or null: plan on the ground grid.
func road_grid(team: String, start: Vector2i, goal: Vector2i) -> AStarGrid2D:
	if team.is_empty() or not _road_near.has(team): return null
	var near: Dictionary = _road_near[team]
	if not near.has(Vector2i(start.x/ROAD_BUCKET,start.y/ROAD_BUCKET)) or not near.has(Vector2i(goal.x/ROAD_BUCKET,goal.y/ROAD_BUCKET)): return null
	return road_navigation[team]
