extends SceneTree
# Study, not a pass/fail test (docs/RAIL_GRID.md, Curves): which curve set suits the lattice search on Two Lakes, in
# the iron a route costs (track length) and in the turns it gives the player. The same open-tile mask, the same
# half-step lattice (2.4 m), the same pairs, and a search over 4 or 8 headings:
#
#   - today: 90-degree curves of radius 12 m (5 steps), 4 headings;
#   - tight 90: radius 7.2 m (3 steps);
#   - 45-degree turn pieces ("a" is the arc's lateral gain in steps; the arc is followed by a short straight so
#     the piece ends on the lattice): they let a line run on the diagonals too (8 headings).
#
# A 45-degree piece from heading 0 to 45 degrees is an arc of radius R = a*s/(sqrt(2)-1) then a straight d, so that it
# moves (b*s, (b-a)*s). The piece from a diagonal heading back to an axis heading is the same piece run backwards,
# so it moves the same way and every end lands on the lattice. Trains have no cornering speed limit (train.gd), so a
# tight curve costs nothing but the room it needs.
#   godot --headless --path . -s tests/rail_curve_study.gd
const Grid := preload("res://scripts/rails/rail_grid.gd")
var size := Vector2i(500,500)
var open := PackedByteArray()
const STEP := 2.4
var half_width := 1.5
var dim := Vector2i.ZERO
# per shape
var moves: Array[Dictionary] = []          # {delta, to, length, samples}
var from_heading: Array = []               # [heading] -> move ids
var heading_count := 8
var cache := {}
var g_cost := PackedFloat32Array()
var stamp := PackedInt32Array()
var closed := PackedByteArray()
var epoch := 0
var heap_f := PackedFloat32Array()
var heap_k := PackedInt32Array()
var expanded := 0
func _initialize() -> void: call_deferred("run")
func angle_vector(k: int) -> Vector2:
	return Vector2(cos(k*PI/4.0),sin(k*PI/4.0))
## Samples of the axis-to-diagonal piece (left turn from heading 0 to 45 degrees): arc, then straight d.
func piece_p(a: float, b: float) -> Dictionary:
	var r := a*STEP/(sqrt(2.0)-1.0)
	var d := b*STEP*sqrt(2.0)-r
	var arc := r*PI*0.25
	var total := arc+d
	var samples := PackedVector2Array()
	var count := maxi(6,int(ceil(total/0.6)))
	for i in range(count+1):
		var u := total*i/count
		if u <= arc: samples.append(Vector2(r*sin(u/r),r*(1.0-cos(u/r))))
		else:
			var e := Vector2(r*sin(PI*0.25),r*(1.0-cos(PI*0.25)))
			samples.append(e+angle_vector(1)*(u-arc))
	return {samples = samples,length = total,disp = Vector2(b*STEP,(b-a)*STEP),radius = r,straight = d}
## The move set for a shape: {diag: a, b of the 45-degree piece or null, curve: steps of a 90-degree curve or 0}.
func build(shape: Dictionary) -> void:
	moves.clear()
	from_heading.clear()
	for h in range(8): from_heading.append([])
	heading_count = 8
	var diag: bool = shape.has("a")
	var headings: Array = range(8) if diag else [0,2,4,6]
	for h in headings:
		var forward := angle_vector(h)
		if h%2 == 0:
			add_move(h,forward*STEP*2.0,h,STEP*2.0,straight_samples(forward*STEP*2.0))
		else:
			add_move(h,forward*STEP*sqrt(2.0),h,STEP*sqrt(2.0),straight_samples(forward*STEP*sqrt(2.0)))
		if shape.get("curve",0) > 0 and h%2 == 0:
			var radius: float = shape.curve*STEP
			var left := Vector2(-forward.y,forward.x)
			for side in [1.0,-1.0]:
				var samples := PackedVector2Array()
				var arc := radius*PI*0.5
				var count := maxi(6,int(ceil(arc/0.6)))
				for i in range(count+1):
					var ang := (arc*i/count)/radius
					samples.append(forward*(radius*sin(ang))+left*side*(radius-radius*cos(ang)))
				add_move(h,forward*radius+left*side*radius,(h+(2 if side > 0 else 6))%8,arc,samples)
	if diag:
		var p := piece_p(shape.a,shape.b)
		var base: PackedVector2Array = p.samples
		var length: float = p.length
		for h in range(8):
			for t in [1,-1]:
				var target: int = (h+t+8)%8
				var samples := PackedVector2Array()
				var mirror: bool
				var turns: int
				if h%2 == 0:
					# axis to diagonal: the base piece, mirrored for a right turn, then turned to the heading
					mirror = t < 0
					turns = h/2
					for q in base: samples.append(rotate_quarter(Vector2(q.x,-q.y if mirror else q.y),turns))
				else:
					# diagonal to axis: the base piece run backwards from its end, mirrored for the other side
					mirror = t > 0
					turns = target/2
					var disp: Vector2 = p.disp
					for i in range(base.size()):
						var q: Vector2 = disp-base[base.size()-1-i]
						samples.append(rotate_quarter(Vector2(q.x,-q.y if mirror else q.y),turns))
				add_move(h,samples[samples.size()-1],target,length,samples)
func rotate_quarter(v: Vector2, turns: int) -> Vector2:
	for i in range(turns%4): v = Vector2(-v.y,v.x)
	return v
func straight_samples(offset: Vector2) -> PackedVector2Array:
	var samples := PackedVector2Array()
	var count := maxi(4,int(ceil(offset.length()/0.6)))
	for i in range(count+1): samples.append(offset*float(i)/count)
	return samples
func add_move(h: int, offset: Vector2, to: int, length: float, samples: PackedVector2Array) -> void:
	var delta := Vector2i(roundi(offset.x/STEP),roundi(offset.y/STEP))
	if (Vector2(delta)*STEP-offset).length() > 0.02:
		push_error("Move from %d to %d does not land on the lattice: %s" % [h,to,offset]); quit(1); return
	from_heading[h].append(moves.size())
	moves.append({delta = delta,to = to,length = length,samples = samples})
func run() -> void:
	var game: Node3D = load("res://scenes/maps/lakes_skirmish.tscn").instantiate()
	root.add_child(game)
	for frame in range(3): await process_frame
	game.set_process(false)
	var rails = game.get_node("RailNetwork")
	rails.set_process(false)
	var ground = game.ground
	size = ground.grid_size
	open.resize(size.x*size.y)
	var one: Array[Vector2i] = [Vector2i.ZERO]
	for z in range(size.y):
		for x in range(size.x):
			one[0] = Vector2i(x,z)
			open[z*size.x+x] = 1 if rails.ground_clear(one) else 0
	var waited := 0
	while not rails.grid.regions_ready() and waited < 600: await process_frame; waited += 1
	var depot: Node3D = game.depot
	var targets := [{position = to_tiles(ground,depot.global_position),reach = rails.target_reach(depot)}]
	for mine in get_nodes_in_group("mines"):
		if rails.suggest_route(depot,mine) > 0: targets.append({position = to_tiles(ground,mine.global_position),reach = rails.target_reach(mine)})
		rails._set_plan([])
	var pairs := []
	for i in range(1,targets.size()): pairs.append([0,i])
	for i in range(1,targets.size()):
		var near := -1
		var best := INF
		for j in range(1,targets.size()):
			var d: float = (targets[i].position-targets[j].position).length()
			if j != i and d < best and d > 20.0: best = d; near = j
		if near >= 0: pairs.append([i,near])
	print("%d reachable targets, %d pairs" % [targets.size(),pairs.size()])
	var shapes := [
		{label = "today: 90deg R12.0",curve = 5,note = "4 headings"},
		{label = "90deg R7.2",curve = 3,note = "4 headings"},
		{label = "45deg tight R5.8 (a1 b2)",a = 1.0,b = 2.0,note = "8 headings"},
		{label = "45deg big R11.6 (a2 b4)",a = 2.0,b = 4.0,note = "8 headings"},
		{label = "45deg big + 90deg R12.0",a = 2.0,b = 4.0,curve = 5,note = "8 headings"},
		{label = "45deg tight + 90deg R12.0",a = 1.0,b = 2.0,curve = 5,note = "8 headings"},
	]
	var lengths := []
	var rows := []
	for shape in shapes:
		build(shape)
		var row := study(targets,pairs)
		row.label = shape.label
		row.note = shape.note
		rows.append(row)
		lengths.append(row.lengths)
	# Compare route length only over the pairs every shape found.
	var common := []
	for i in range(pairs.size()):
		var all := true
		for l in lengths: if l[i] <= 0.0: all = false
		if all: common.append(i)
	print("%d pairs found by every shape" % common.size())
	print("%-30s %-10s %5s %12s %10s %9s" % ["curve set","headings","found","iron/route","vs today","ms/route"])
	var base_iron := 0.0
	for r in range(rows.size()):
		var total := 0.0
		for i in common: total += lengths[r][i]*2.0
		var iron: float = total/maxi(1,common.size())
		if r == 0: base_iron = iron
		print("%-30s %-10s %4d%% %12.0f %+9.1f%% %9.1f" % [rows[r].label,rows[r].note,rows[r].found*100.0/pairs.size(),iron,(iron/base_iron-1.0)*100.0,rows[r].ms])
	quit(0)
func to_tiles(ground, world: Vector3) -> Vector2:
	var local: Vector3 = ground.to_local(world)
	return Vector2(local.x/ground.tile_size+size.x*0.5,local.z/ground.tile_size+size.y*0.5)
func study(targets: Array, pairs: Array) -> Dictionary:
	dim = Vector2i(ceili(size.x/STEP)+2,ceili(size.y/STEP)+2)
	var states := dim.x*dim.y*8
	g_cost.resize(states); closed.resize(states); stamp.resize(states)
	stamp.fill(0); epoch = 0
	cache.clear()
	var found := 0
	var lengths := []
	var usec := 0
	for pair in pairs:
		var t := Time.get_ticks_usec()
		var length := search(targets[pair[0]],targets[pair[1]])
		usec += Time.get_ticks_usec()-t
		lengths.append(length)
		if length > 0.0: found += 1
	return {found = found,lengths = lengths,ms = usec/1000.0/pairs.size()}
func footprint(point: Vector2i, id: int) -> Array:
	var origin := Vector2(point)*STEP
	var base := Vector2i(floori(origin.x),floori(origin.y))
	var frac := origin-Vector2(base)
	var key := Vector3i(roundi(frac.x*1000.0),roundi(frac.y*1000.0),id)
	if cache.has(key): return cache[key]
	var found := {}
	var samples: PackedVector2Array = moves[id].samples
	for i in range(samples.size()-1):
		for cell in Grid.segment_cells(frac+samples[i],frac+samples[i+1],half_width): found[cell] = true
	var low := Vector2i(1000000,1000000)
	var high := -low
	var indices := PackedInt32Array()
	for cell in found:
		low = low.min(cell); high = high.max(cell)
		indices.append(cell.y*size.x+cell.x)
	var entry := [indices,low,high]
	cache[key] = entry
	return entry
func footprint_open(point: Vector2i, id: int) -> bool:
	var entry: Array = footprint(point,id)
	var origin := Vector2(point)*STEP
	var base := Vector2i(floori(origin.x),floori(origin.y))
	var low: Vector2i = base+entry[1]
	var high: Vector2i = base+entry[2]
	if low.x < 0 or low.y < 0 or high.x >= size.x or high.y >= size.y: return false
	var start := base.y*size.x+base.x
	var indices: PackedInt32Array = entry[0]
	for i in range(indices.size()):
		if open[start+indices[i]] != 1: return false
	return true
func state_of(point: Vector2i, heading: int) -> int:
	return ((point.y+1)*dim.x+(point.x+1))*8+heading
func search(a: Dictionary, b: Dictionary) -> float:
	epoch += 1
	heap_f.clear(); heap_k.clear()
	expanded = 0
	var goal: Vector2 = b.position
	var reach: float = b.reach
	var span := int(ceil(a.reach/STEP))
	var centre := Vector2i(roundi(a.position.x/STEP),roundi(a.position.y/STEP))
	for dz in range(-span,span+1):
		for dx in range(-span,span+1):
			var point := centre+Vector2i(dx,dz)
			if (Vector2(point)*STEP-a.position).length() > a.reach: continue
			for h in range(8):
				if from_heading[h].is_empty(): continue
				var s := state_of(point,h)
				if s < 0 or s >= g_cost.size(): continue
				stamp[s] = epoch; g_cost[s] = 0.0; closed[s] = 0
				push((Vector2(point)*STEP-goal).length()-reach,s)
	while heap_k.size() > 0:
		var s := pop()
		if closed[s] == 1: continue
		closed[s] = 1
		expanded += 1
		if expanded > 150000: return 0.0
		var heading := s%8
		var cell := s/8
		var point := Vector2i(cell%dim.x-1,cell/dim.x-1)
		var g := g_cost[s]
		for id in from_heading[heading]:
			if not footprint_open(point,id): continue
			var move: Dictionary = moves[id]
			var next: Vector2i = point+move.delta
			if next.x < 0 or next.y < 0 or next.x >= dim.x-2 or next.y >= dim.y-2: continue
			var ns := state_of(next,move.to)
			var ng: float = g+move.length
			var at := Vector2(next)*STEP
			if (at-goal).length() <= reach: return ng
			if stamp[ns] == epoch and (closed[ns] == 1 or g_cost[ns] <= ng): continue
			stamp[ns] = epoch; g_cost[ns] = ng; closed[ns] = 0
			push(ng+(at-goal).length()-reach,ns)
	return 0.0
func push(f: float, k: int) -> void:
	heap_f.append(f); heap_k.append(k)
	var i := heap_f.size()-1
	while i > 0:
		var parent := (i-1)>>1
		if heap_f[parent] <= heap_f[i]: break
		var tf := heap_f[parent]; heap_f[parent] = heap_f[i]; heap_f[i] = tf
		var tk := heap_k[parent]; heap_k[parent] = heap_k[i]; heap_k[i] = tk
		i = parent
func pop() -> int:
	var top := heap_k[0]
	var last := heap_f.size()-1
	heap_f[0] = heap_f[last]; heap_k[0] = heap_k[last]
	heap_f.resize(last); heap_k.resize(last)
	var i := 0
	while true:
		var l := i*2+1
		var r := l+1
		var m := i
		if l < last and heap_f[l] < heap_f[m]: m = l
		if r < last and heap_f[r] < heap_f[m]: m = r
		if m == i: break
		var tf := heap_f[m]; heap_f[m] = heap_f[i]; heap_f[i] = tf
		var tk := heap_k[m]; heap_k[m] = heap_k[i]; heap_k[i] = tk
		i = m
	return top
