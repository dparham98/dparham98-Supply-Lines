class_name ProductionExit
extends RefCounted
## Where a unit a building makes appears: the first free cell on the rings round the building. With a rally point it
## is the free cell nearest the first stop, so the unit leaves by the side facing where it is sent
## (docs/RALLY_POINTS.md); without one it tries the middle of the south side, then east, west and north.

static func find_cell(ground: Node, point: Vector3, footprint: Vector2i, layer: int = 0, toward: Variant = null) -> Vector2i:
	var center = ground.get_tile_at_position(point)
	if center == null: return Vector2i(-1,-1)
	return first_free(ground,center,maxi(footprint.x,footprint.y)/2+2,func(cell: Vector2i) -> bool: return ground.can_traverse(cell,layer) and not ground.is_apron(cell),toward)

## The first cell `free` takes, ring by ring outward from `from_radius` cells round `center`: on each ring the one
## nearest the point `toward`, or without one the middle of the south, east, west then north side.
static func first_free(ground: Node, center: Vector2i, from_radius: int, free: Callable, toward: Variant = null) -> Vector2i:
	for radius in range(from_radius,16):
		if toward == null:
			for offset in [Vector2i(0,radius),Vector2i(radius,0),Vector2i(-radius,0),Vector2i(0,-radius)]:
				if free.call(center+offset): return center+offset
			continue
		var best := Vector2i(-1,-1)
		var best_distance := INF
		for dx in range(-radius,radius+1):
			for dy in range(-radius,radius+1):
				if maxi(absi(dx),absi(dy)) != radius: continue
				var cell: Vector2i = center+Vector2i(dx,dy)
				var spot: Vector3 = ground.tile_to_world(cell)
				var distance := Vector2(spot.x-toward.x,spot.z-toward.z).length_squared()
				if distance < best_distance and free.call(cell):
					best = cell
					best_distance = distance
		if best.x >= 0: return best
	return Vector2i(-1,-1)
