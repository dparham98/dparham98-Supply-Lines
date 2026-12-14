extends RefCounted
## Suggests a track path between two rail targets (docs/RAIL_PLANNING.md). The search runs on a lattice of half
## a straight's length: a straight moves two steps ahead, and a 90-degree curve, whose radius is two and a half
## straights, moves five steps ahead and five aside. States are a lattice point and one of four headings. The
## path starts where its first piece touches the first target's ring and ends once a piece touches the second's,
## over open buildable land clear of other track. It is the shortest such path in track length.
const DIRECTIONS := [Vector3(1,0,0),Vector3(0,0,1),Vector3(-1,0,0),Vector3(0,0,-1)]
## The moves from a state: the piece, which of its ends joins, and the end it leaves by.
const MOVES := [{kind = "straight", join = 0, leave = 1},{kind = "curve", join = 0, leave = 1},{kind = "curve", join = 1, leave = 0}]
## The eight-heading router (docs/RAIL_GRID.md, Curves), when the network's `eight_headings` is on: headings every 45
## degrees. An axis heading moves by a straight or a turn45 (left or right); a diagonal heading by a diagonal straight
## or a turn45 run from its far end (the piece from a diagonal back to an axis heading). 90-degree curves are left
## out unless `eight_curves` is set (they buy no iron: the study found two 45-degree pieces turn 90 degrees as well).
const DIRECTIONS8 := [Vector3(1,0,0),Vector3(0.70710678,0,0.70710678),Vector3(0,0,1),Vector3(-0.70710678,0,0.70710678),Vector3(-1,0,0),Vector3(-0.70710678,0,-0.70710678),Vector3(0,0,-1),Vector3(0.70710678,0,-0.70710678)]
var eight := false
var eight_curves := false
## Headings, and move slots a heading, for the mode; a move's key is heading*_m+slot, and `_valid` marks the slots a
## heading uses. `_kind_of` is each key's piece kind.
var _h := 4
var _m := 3
var _key_count := 12
var _directions: Array = DIRECTIONS
var _kind_of: Array[String] = []
var _valid := PackedByteArray()
## Upper bound on states expanded before the search gives up.
var max_expansions := 60000
## The bound for a search through a cursor point, which runs again as the cursor moves: on Two Lakes no open path
## through a point needed more than about 10500, and one that runs out keeps the track's last shape.
var via_expansions := 15000
## States the last search expanded (tests and timing).
var last_expanded := 0
## Before searching, the open ground round each end and the cursor point is flooded, up to this many cells. A flood
## that runs out first is a closed pocket (walled in by trees, water or buildings): when it does not hold the other
## end, no track can join them and the search is not run. Track needs a chain of open cells, so this never turns
## down a path that exists.
var pocket_cap := 4000
## The same for the cursor point, which is flooded afresh at each search.
var via_pocket_cap := 1200
## Pockets found for the current picks, keyed by end; dropped by forget() and when laid track changes.
var _pockets := {}
var _pockets_revision := -1
var network
var ground
var step := 2.4
## The lattice repeats against the 1 m cell grid every `period` steps, so a move's cells relative to its start
## cell depend only on the start's lattice position modulo the period.
var period := 5
## Per heading and move: {delta: Vector2i lattice offset, heading: int, length, samples: centre-line points
## relative to the start}.
var _moves := {}
## The furthest any move's centre line reaches from its start.
var _max_extent := 0.0
## Cells a move covers, relative to its start cell, keyed by lattice phase, heading and move.
var _cells := {}
## Per cell for one search: 2 not read yet, 1 where track may be laid (the network's own rule), 0 not.
var _clear := PackedByteArray()
var _one: Array[Vector2i] = [Vector2i.ZERO]
var _size := Vector2i.ZERO
func _init(rail_network) -> void:
	network = rail_network
	ground = rail_network.ground
	_ground_xf = ground.global_transform
	_ground_inverse = _ground_xf.affine_inverse()
	_size = ground.grid_size
	step = network.probe("straight").length()*0.5
	period = 1
	for p in range(1,51):
		var span: float = p*step/ground.tile_size
		if absf(span-roundf(span)) < 0.001: period = p; break
	eight = bool(network.get("eight_headings"))
	eight_curves = bool(network.get("eight_curves"))
	_h = 8 if eight else 4
	_m = 5 if eight else 3
	_key_count = _h*_m
	_directions = DIRECTIONS8 if eight else DIRECTIONS
	_kind_of.resize(_key_count)
	_valid.resize(_key_count)
	_valid.fill(0)
	for heading in range(_h):
		var slots := _slot_defs(heading)
		for m in range(_m):
			if slots[m] == null: continue
			var move: Dictionary = slots[m]
			_valid[heading*_m+m] = 1
			_kind_of[heading*_m+m] = move.kind
			var xf: Transform3D = network.transform_for(move.kind,Vector3.ZERO,_directions[heading],move.join)
			var out: Dictionary = network._world_end(move.kind,xf,move.leave)
			var piece: Node3D = network.probe(move.kind)
			var samples: Array[Vector3] = []
			var length: float = piece.length()
			for i in range(17): samples.append(xf*piece.local_point(length*i/16.0))
			var delta := Vector2i(roundi(out.position.x/step),roundi(out.position.z/step))
			if (Vector2(delta)*step-Vector2(out.position.x,out.position.z)).length() > 0.05: push_error("Move %s from heading %d does not land on the lattice: %s" % [move.kind,heading,out.position])
			_moves[heading*_m+m] = {delta = delta, heading = _heading_of(out.out), length = length, samples = samples, transform = xf, extent = _extent(samples)}
			_max_extent = maxf(_max_extent,_moves[heading*_m+m].extent)
## The move slots of a heading: {kind, join, leave} or null for a slot it does not use (see `_m`).
func _slot_defs(heading: int) -> Array:
	if not eight: return [MOVES[0],MOVES[1],MOVES[2]]
	var axis := heading%2 == 0
	return [
		{kind = "straight" if axis else "diagonal", join = 0, leave = 1},
		MOVES[1] if axis and eight_curves else null,
		MOVES[2] if axis and eight_curves else null,
		{kind = "turn45_left", join = 0 if axis else 1, leave = 1 if axis else 0},
		{kind = "turn45_right", join = 0 if axis else 1, leave = 1 if axis else 0}]
## How far a move's centre line reaches from its start, across the ground.
static func _extent(samples: Array[Vector3]) -> float:
	var far := 0.0
	for sample in samples: far = maxf(far,Vector2(sample.x,sample.z).length())
	return far
func _heading_of(direction: Vector3) -> int:
	var best := 0
	for i in range(_h):
		if (_directions[i] as Vector3).dot(direction) > (_directions[best] as Vector3).dot(direction): best = i
	return best
## World position of a lattice point.
func world(point: Vector2i) -> Vector3:
	return _ground_xf*Vector3(point.x*step,0,point.y*step)
func _cell(position: Vector3) -> Vector2i:
	var local: Vector3 = _ground_inverse*position
	return Vector2i(floori(local.x/ground.tile_size+_size.x*0.5),floori(local.z/ground.tile_size+_size.y*0.5))
## The cells a move from `point` covers, as offsets from the start cell, worked out once per lattice phase.
func _move_cells(point: Vector2i, key: int) -> Array:
	var phase := Vector2i(posmod(point.x,period),posmod(point.y,period))
	var id := (phase.x*period+phase.y)*_key_count+key
	if not _cells.has(id):
		_move_offsets(phase,key,id)
	return _cells[id]
## Works out the cells a move from lattice phase `phase` covers, as offsets from its start cell (`_cells`), and,
## for the search, as offsets into the cell grid with the box they span (`_indices`).
func _move_offsets(phase: Vector2i, key: int, id: int) -> void:
	var origin := world(phase)
	var move: Dictionary = _moves[key]
	var kind: String = _kind_of[key]
	var xf: Transform3D = move.transform
	xf.origin += origin
	var base := _cell(origin)
	var offsets: Array[Vector2i] = []
	for cell in network.cells_for(kind,xf): offsets.append(cell-base)
	_cells[id] = offsets
	var low := Vector2i(1000000,1000000)
	var high := -low
	var indices := PackedInt32Array()
	for offset in offsets:
		low = low.min(offset)
		high = high.max(offset)
		indices.append(offset.y*_size.x+offset.x)
	_indices[id] = [indices,offsets,low,high]
## Per move from each lattice phase: [grid index offsets, cell offsets, lowest offset, highest offset].
var _indices := {}
## Moves the search may not make, {Vector3i(point.x, point.y, move key): true}. A tile centre exactly on a piece's
## edge can round either way, so a move's cells worked out once per lattice phase can differ by a tile from the
## laid piece's own: a path can then hold a piece that can't be laid. The enemy player checks each found piece
## against the laid piece's cells and forbids the ones that fail before searching again (docs/ENEMY_AI.md).
var forbidden := {}
## Cells the search treats as blocked though the ground is clear, {Vector2i: true}: the enemy player keeps its track
## off unfinished build sites, which a piece over them would never let finish (docs/ENEMY_AI.md).
var blocked := {}
func _move_clear(point: Vector2i, key: int) -> bool:
	if not forbidden.is_empty() and forbidden.has(Vector3i(point.x,point.y,key)): return false
	var phase := Vector2i(posmod(point.x,period),posmod(point.y,period))
	var id := (phase.x*period+phase.y)*_key_count+key
	if not _indices.has(id): _move_offsets(phase,key,id)
	var entry: Array = _indices[id]
	var base := _cell(world(point))
	var low: Vector2i = base+entry[2]
	var high: Vector2i = base+entry[3]
	if low.x < 0 or low.y < 0 or high.x >= _size.x or high.y >= _size.y: return false
	var start := base.y*_size.x+base.x
	var offsets: Array = entry[1]
	var indices: PackedInt32Array = entry[0]
	for i in range(indices.size()):
		var index := start+indices[i]
		var known := _clear[index]
		if known == 2:
			_one[0] = base+offsets[i]
			known = 1 if network.ground_clear(_one) else 0
			_clear[index] = known
		if known == 0: return false
	return true
func _cell_clear(cell: Vector2i) -> bool:
	if cell.x < 0 or cell.y < 0 or cell.x >= _size.x or cell.y >= _size.y: return false
	var index := cell.y*_size.x+cell.x
	if _clear[index] == 2:
		_one[0] = cell
		_clear[index] = 1 if network.ground_clear(_one) else 0
	return _clear[index] == 1
## Forgets the pockets found so far: the picks changed.
func forget() -> void: _pockets.clear()
## The closed pocket of open cells round `seeds` as {cell: true} (empty when none of them is open), or null when
## the flood reaches `pocket_cap` cells: open ground. Cached under `key` unless it is null.
func _pocket(seeds: Array, key, cap := pocket_cap):
	if network.revision != _pockets_revision:
		_pockets.clear()
		_pockets_revision = network.revision
	if key != null and _pockets.has(key): return _pockets[key]
	var seen := {}
	var queue: Array[Vector2i] = []
	for cell in seeds:
		if not seen.has(cell) and _cell_clear(cell):
			seen[cell] = true
			queue.append(cell)
	var result = seen
	var i := 0
	while i < queue.size():
		if seen.size() >= cap: result = null; break
		var cell: Vector2i = queue[i]
		i += 1
		for next in [cell+Vector2i(1,0),cell+Vector2i(-1,0),cell+Vector2i(0,1),cell+Vector2i(0,-1)]:
			if not seen.has(next) and _cell_clear(next):
				seen[next] = true
				queue.append(next)
	if key != null: _pockets[key] = result
	return result
## Cells within `radius` of `centre`.
func _disc(centre: Vector3, radius: float) -> Array:
	var cells: Array = []
	var middle := _cell(centre)
	var span := int(ceil(radius/ground.tile_size))+1
	for dx in range(-span,span+1):
		for dz in range(-span,span+1):
			var cell := middle+Vector2i(dx,dz)
			var at: Vector3 = ground.to_global(Vector3((cell.x-_size.x*0.5+0.5)*ground.tile_size,0,(cell.y-_size.y*0.5+0.5)*ground.tile_size))
			if Vector2(at.x-centre.x,at.z-centre.z).length() <= radius: cells.append(cell)
	return cells
static func _holds(pocket: Dictionary, cells: Array) -> bool:
	for cell in cells:
		if pocket.has(cell): return true
	return false
## Whether no track can join `starts` to `goal` (by way of `via`): one of them is in a closed pocket of open ground
## that does not hold the other end, or has no open ground at all.
func _hopeless(starts: Array, goal: Dictionary, via) -> bool:
	var start_cells: Array = []
	for start in starts: start_cells.append(_cell(world(start[0])))
	# Ground no track bed could ever cross from one end to the other (docs/RAIL_GRID.md): no search, however big.
	var grid = network.grid
	if grid != null and grid.regions_ready():
		var reach_cells: Array = _disc(goal.centre,goal.reach+1.5) if goal.get("states",{}).is_empty() else []
		for key in goal.get("states",{}): reach_cells.append(_cell(world(Vector2i((key/_h)/4000-1000,(key/_h)%4000-1000))))
		if not grid.cells_can_join(start_cells,reach_cells): return true
	var goal_cells: Array = []
	var states: Dictionary = goal.get("states",{})
	if states.is_empty(): goal_cells = _disc(goal.centre,goal.reach)
	for key in states:
		var packed: int = key/_h
		goal_cells.append(_cell(world(Vector2i(packed/4000-1000,packed%4000-1000))))
	var start_key = "s%s:%d" % [starts[0][0],starts.size()] if not starts.is_empty() else null
	var goal_key := "g%s:%.2f:%d" % [goal.centre,goal.reach,states.size()]
	var ends := [[start_cells,start_key,goal_cells],[goal_cells,goal_key,start_cells]]
	if via != null: ends.append([_disc(via,step),null,start_cells])
	for end in ends:
		var pocket = _pocket(end[0],end[1],pocket_cap if end[1] != null else via_pocket_cap)
		if pocket != null and not _holds(pocket,end[2]): return true
	return false
## The ground's transform and its inverse, read at each search rather than asked for at every step.
var _ground_xf := Transform3D.IDENTITY
var _ground_inverse := Transform3D.IDENTITY
func _read_clear() -> void:
	_ground_xf = ground.global_transform
	_ground_inverse = _ground_xf.affine_inverse()
	if ground.grid_size != _size:
		_cells.clear()
		_indices.clear()
	_size = ground.grid_size
	_clear.resize(_size.x*_size.y)
	_clear.fill(2)
	for cell in blocked:
		if cell.x >= 0 and cell.y >= 0 and cell.x < _size.x and cell.y < _size.y: _clear[cell.y*_size.x+cell.x] = 0
## _move_clear() for a state whose start tile `base` and phase id base (phase_base) the search has worked out once for
## all three of its moves.
func _move_clear_at(point: Vector2i, key: int, base: Vector2i, phase_base: int) -> bool:
	if not forbidden.is_empty() and forbidden.has(Vector3i(point.x,point.y,key)): return false
	var id := phase_base+key
	var entry = _indices.get(id)
	if entry == null:
		_move_offsets(Vector2i(posmod(point.x,period),posmod(point.y,period)),key,id)
		entry = _indices[id]
	var low: Vector2i = base+(entry[2] as Vector2i)
	var high: Vector2i = base+(entry[3] as Vector2i)
	if low.x < 0 or low.y < 0 or high.x >= _size.x or high.y >= _size.y: return false
	var start := base.y*_size.x+base.x
	var indices: PackedInt32Array = entry[0]
	for i in range(indices.size()):
		var index := start+indices[i]
		var known := _clear[index]
		if known == 2:
			_one[0] = base+(entry[1][i] as Vector2i)
			known = 1 if network.ground_clear(_one) else 0
			_clear[index] = known
		if known == 0: return false
	return true
## _touches() from a move start whose world position `origin` is known.
func _touches_at(origin: Vector3, key: int, centre: Vector3, reach: float) -> bool:
	var move: Dictionary = _moves[key]
	if Vector2(origin.x-centre.x,origin.z-centre.z).length() > reach+move.extent: return false
	for sample in move.samples:
		var at: Vector3 = origin+sample
		if Vector2(at.x-centre.x,at.z-centre.z).length() <= reach: return true
	return false
## Whether a move from `point` comes within `reach` of `centre` along its centre line.
func _touches(point: Vector2i, key: int, centre: Vector3, reach: float) -> bool:
	var origin := world(point)
	var move: Dictionary = _moves[key]
	if Vector2(origin.x-centre.x,origin.z-centre.z).length() > reach+move.extent: return false
	for sample in move.samples:
		var at: Vector3 = origin+sample
		if Vector2(at.x-centre.x,at.z-centre.z).length() <= reach: return true
	return false
## Track keeps its lattice class (docs/RAIL_PLANNING.md, Lines in step). A straight moves two steps, keeping x and z
## each even or odd; a curve moves five ahead and five aside, flipping both as the heading turns along the other
## axis. So class_of() (x and z, each flipped while heading along x) is the same all along a line and its branches,
## and lines of different class can never be joined: on 2026-12-06 picking two lines often found no path.
## Track between two buildings therefore prefers CLASS: a start of another class costs OFF_CLASS_COST more, so a line
## leaves the class only where keeping it would take that much more track, as through a narrow gap. Lines the
## planner lays can then be joined.
const CLASS := 0
const OFF_CLASS_COST := 12.0
func class_of(point: Vector2i, heading: int) -> int:
	# Eight headings mix the classes: a diagonal moves one step each way, flipping both, so no line is stuck in one.
	if eight: return CLASS
	var flip := 1 if heading%2 == 0 else 0
	return posmod(point.x+flip,2)*2+posmod(point.y+flip,2)
## Every lattice state inside a ring: [point, heading, null, cost] for each heading. `cost` is what starting there
## adds: 0, or with `prefer_class` OFF_CLASS_COST for a start of another class than CLASS.
func ring_starts(centre: Vector3, reach: float, prefer_class := false) -> Array:
	var starts: Array = []
	var local_start: Vector3 = ground.to_local(centre)
	var span := int(ceil(reach/step))
	var centre_point := Vector2i(roundi(local_start.x/step),roundi(local_start.z/step))
	for dx in range(-span,span+1):
		for dz in range(-span,span+1):
			var point := centre_point+Vector2i(dx,dz)
			var at := world(point)
			if Vector2(at.x-centre.x,at.z-centre.z).length() > reach: continue
			for heading in range(_h): starts.append([point,heading,null,OFF_CLASS_COST if prefer_class and class_of(point,heading) != CLASS else 0.0])
	return starts
## The lattice point at `position`, or null when it is not on the lattice (track laid off it cannot be joined).
func lattice_point(position: Vector3):
	var local: Vector3 = ground.to_local(position)/step
	var point := Vector2i(roundi(local.x),roundi(local.z))
	if absf(local.x-point.x) > 0.02 or absf(local.z-point.y) > 0.02: return null
	return point
func heading_of(direction: Vector3) -> int: return _heading_of(direction)
func state_key(point: Vector2i, heading: int) -> int: return _state_key(point,heading)
## The shortest open path from any of `starts` ([point, heading, tag]: the first piece leaves `point` heading
## that way) to `goal`: {centre, reach}, a ring the last piece touches, or with `states` ({state key: tag}) one
## of those exact states, the last piece arriving at the point heading that way (docs/RAIL_PLANNING.md, joining
## track). Returns {path, start, goal}: the pieces and the tags of the start and goal states used, or {}.
func route(starts: Array, goal: Dictionary, via = null) -> Dictionary:
	var job := begin(starts,goal,via)
	advance(job,-1)
	return job.found
## The same search, run a little at a time so a long one does not hold the frame up (docs/RAIL_PLANNING.md, following
## the cursor): begin() sets it up, advance() works on it, and once `job.done` is true `job.found` is what route()
## would have returned. Only one search runs at once: beginning another drops the last.
func begin(starts: Array, goal: Dictionary, via = null) -> Dictionary:
	_read_clear()
	last_expanded = 0
	if _hopeless(starts,goal,via): return {done = true, found = {}}
	_prepare_states()
	var job := {done = false, found = {}, goal = goal.centre, reach = goal.reach, states = goal.get("states",{}), via = via,
		tags = {}, expanded = 0, epoch = _epoch,
		budget = max_expansions if via == null else mini(max_expansions,via_expansions)}
	var start_passed: bool = via == null
	for start in starts:
		var key := _flat(start[0],start[1],start_passed)
		if key < 0: continue
		# A start may cost something to take (ring_starts, prefer_class). Of two starts on one state the cheaper
		# stands, or at the same cost the later, as before costs.
		var cost: float = start[3] if start.size() > 3 else 0.0
		if _stamp[key] == _epoch and _g[key] < cost: continue
		_stamp[key] = _epoch
		_g[key] = cost
		_came[key] = -1
		_closed[key] = 0
		job.tags[key] = start[2] if start.size() > 2 else null
		_heap_push(cost+_estimate_via(world(start[0]),job.goal,job.reach,via,start_passed),key)
	return job
## Works on `job` for about `usec` microseconds (all of it when negative). Returns whether it is done.
func advance(job: Dictionary, usec: int) -> bool:
	if job.done: return true
	var found := _search(job,Time.get_ticks_usec()+usec if usec >= 0 else -1)
	if found.get("pending",false): return false
	job.done = true
	if found.is_empty(): return true
	var path: Array[Dictionary] = found.path
	# Shortest paths do not cross themselves; refuse the rare one that would rather than lay overlapping track.
	var used := {}
	for piece in path:
		for cell in piece.cells:
			if used.has(cell): return true
			used[cell] = true
	job.found = {path = path, start = found.start, goal = found.goal}
	return true
## A* by track length from any of the job's starts ([point, heading, tag]) until a piece comes within `goal.reach`
## of `goal.centre`, or arrives at one of `goal.states`, having first come within a lattice step of `via` when one
## is given: each state also records whether the track has passed `via` yet. Returns {path, point, heading, start,
## goal} for the state after the last piece and the tags of the start and goal, {} when none, or {pending = true}
## when `until` (a Time.get_ticks_usec() time; -1 for none) comes first.
func _search(job: Dictionary, until: int) -> Dictionary:
	# Another search has begun since: this one is dropped (only one runs at once).
	if job.epoch != _epoch: return {}
	var goal: Vector3 = job.goal
	var reach: float = job.reach
	var states: Dictionary = job.states
	var via = job.via
	var tags: Dictionary = job.tags
	var budget: int = job.budget
	var expanded: int = job.expanded
	while _heap_k.size() > 0 and expanded < budget:
		if until >= 0 and expanded%32 == 0 and Time.get_ticks_usec() >= until:
			job.expanded = expanded
			return {pending = true}
		var key := _heap_pop()
		if _closed[key] == 1: continue
		_closed[key] = 1
		expanded += 1
		last_expanded = expanded
		var passed := (key&1) == 1
		var rest := key>>1
		var heading := rest%_h
		var cell := rest/_h
		var point := Vector2i(cell/_dim-_origin,cell%_dim-_origin)
		var g := _g[key]
		# Worked out once for the state's three moves: where it starts, the tile it starts in, its lattice phase, and
		# whether the goal ring or the cursor point is near enough for any move to touch it.
		var origin := world(point)
		var base := _cell(origin)
		var phase_base := (posmod(point.x,period)*period+posmod(point.y,period))*_key_count
		var near_goal := states.is_empty() and Vector2(origin.x-goal.x,origin.z-goal.z).length() <= reach+_max_extent
		var near_via := via != null and not passed and Vector2(origin.x-via.x,origin.z-via.z).length() <= step+_max_extent
		for m in range(_m):
			var move_key := heading*_m+m
			if _valid[move_key] == 0: continue
			if not _move_clear_at(point,move_key,base,phase_base): continue
			var move: Dictionary = _moves[move_key]
			var next: Vector2i = point+move.delta
			var next_passed: bool = passed or (near_via and _touches_at(origin,move_key,via,step))
			var next_key := _flat(next,move.heading,next_passed)
			if next_key < 0: continue
			var next_g: float = g+move.length
			var arrived: bool = states.has(_state_key(next,move.heading)) if not states.is_empty() else (near_goal and _touches_at(origin,move_key,goal,reach))
			if next_passed and arrived:
				_stamp[next_key] = _epoch
				_came[next_key] = key
				_came_move[next_key] = move_key
				var first := next_key
				while _came[first] >= 0: first = _came[first]
				return {path = _path(next_key), point = next, heading = move.heading, start = tags.get(first), goal = states.get(_state_key(next,move.heading))}
			if _stamp[next_key] == _epoch and _g[next_key] <= next_g: continue
			_stamp[next_key] = _epoch
			_g[next_key] = next_g
			_closed[next_key] = 0
			_came[next_key] = key
			_came_move[next_key] = move_key
			_heap_push(next_g+_estimate_via(world(next),goal,reach,via,next_passed),next_key)
	job.expanded = expanded
	return {}
## Admissible estimate: straight to the goal ring, or by way of the via point when it is still to come.
func _estimate_via(at: Vector3, goal: Vector3, reach: float, via, passed: bool) -> float:
	if passed: return _estimate(at,goal,reach)
	var to_via: float = maxf(0.0,Vector2(at.x-via.x,at.z-via.z).length()-step)
	return to_via+_estimate(via,goal,reach)
func _state_key(point: Vector2i, heading: int) -> int:
	return ((point.x+1000)*4000+(point.y+1000))*_h+heading
func _estimate(at: Vector3, goal: Vector3, reach: float) -> float:
	return maxf(0.0,Vector2(at.x-goal.x,at.z-goal.z).length()-reach)
func _path(last: int) -> Array[Dictionary]:
	var reversed: Array[Dictionary] = []
	var key := last
	while _came[key] >= 0:
		var from := _came[key]
		var cell := (from>>1)/_h
		var point := Vector2i(cell/_dim-_origin,cell%_dim-_origin)
		var move_key: int = _came_move[key]
		var xf: Transform3D = _moves[move_key].transform
		xf.origin += world(point)
		# The cells it covers are known from its lattice phase, so laying it does not work them out again.
		var base := _cell(world(point))
		var cells: Array[Vector2i] = []
		for offset in _move_cells(point,move_key): cells.append(base+offset)
		reversed.append({kind = _kind_of[move_key], transform = xf, cells = cells, move = Vector3i(point.x,point.y,move_key)})
		key = from
	reversed.reverse()
	return reversed
# ---- search states, in flat arrays (docs/RAIL_GRID.md)
## A state is a lattice point, a heading and whether the track has passed the cursor point yet. Its index packs them:
## ((x+origin)*dim + y+origin)*8 + heading*2 + passed. The arrays are kept between searches and told apart by the
## search's epoch, so starting one clears nothing.
var _dim := 0
var _origin := 0
var _epoch := 0
var _stamp := PackedInt32Array()
var _g := PackedFloat64Array()
var _came := PackedInt32Array()
var _came_move := PackedByteArray()
var _closed := PackedByteArray()
## The open set, a binary heap in two parallel arrays: cost estimate and state.
var _heap_f := PackedFloat64Array()
var _heap_k := PackedInt32Array()
## Sizes the state arrays for the ground (when it has changed) and starts a new epoch with an empty open set.
func _prepare_states() -> void:
	var origin := ceili(maxf(_size.x,_size.y)*ground.tile_size*0.5/step)+8
	if origin != _origin or _stamp.is_empty():
		_origin = origin
		_dim = origin*2+1
		var count := _dim*_dim*_h*2
		_stamp.resize(count); _stamp.fill(0)
		_g.resize(count); _came.resize(count); _came_move.resize(count); _closed.resize(count)
		_epoch = 0
	_epoch += 1
	_heap_f.clear()
	_heap_k.clear()
## The index of a state, or -1 when its lattice point is off the arrays (off the map, so never a state).
func _flat(point: Vector2i, heading: int, passed: bool) -> int:
	var x := point.x+_origin
	var y := point.y+_origin
	if x < 0 or y < 0 or x >= _dim or y >= _dim: return -1
	return ((x*_dim+y)*_h+heading)*2+int(passed)
func _heap_push(f: float, key: int) -> void:
	_heap_f.append(f)
	_heap_k.append(key)
	var i := _heap_f.size()-1
	while i > 0:
		var parent := (i-1)/2
		if _heap_f[parent] <= f: break
		_heap_f[i] = _heap_f[parent]
		_heap_k[i] = _heap_k[parent]
		i = parent
	_heap_f[i] = f
	_heap_k[i] = key
func _heap_pop() -> int:
	var top := _heap_k[0]
	var last_f: float = _heap_f[_heap_f.size()-1]
	var last_k: int = _heap_k[_heap_k.size()-1]
	_heap_f.resize(_heap_f.size()-1)
	_heap_k.resize(_heap_k.size()-1)
	var n := _heap_f.size()
	if n == 0: return top
	var i := 0
	while true:
		var child := i*2+1
		if child >= n: break
		if child+1 < n and _heap_f[child+1] < _heap_f[child]: child += 1
		if _heap_f[child] >= last_f: break
		_heap_f[i] = _heap_f[child]
		_heap_k[i] = _heap_k[child]
		i = child
	_heap_f[i] = last_f
	_heap_k[i] = last_k
	return top
