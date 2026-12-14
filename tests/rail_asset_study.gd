extends SceneTree
# Study, not a pass/fail test (docs/RAIL_GRID.md): which straight length, curve radius and track width suit the
# lattice search best on Two Lakes. For each shape it runs the same search over the same open-tile mask (read once
# from the game's own rule) between the Depot and each mine, and each mine and its neighbours, and reports how often
# a path is found, how much longer than the straight line it is, and what the search cost.
#
# The search here is also the candidate for the tile-grid router: flat arrays for the states (no Dictionary per
# state) and a heap of two packed arrays (no Array per push).
#   godot --headless --path . -s tests/rail_asset_study.gd [-- quick]
const Grid := preload("res://scripts/rails/rail_grid.gd")
const HEADINGS := [Vector2(1,0),Vector2(0,1),Vector2(-1,0),Vector2(0,-1)]
var size := Vector2i(500,500)
var open := PackedByteArray()
# per shape
var step := 2.4
var radius_steps := 5
var half_width := 1.5
var dim := Vector2i.ZERO
var moves := []             # [heading*3+m] = {delta: Vector2i, heading: int, length: float, samples: PackedVector2Array}
var cache := {}             # footprint cache by phase
var g_cost := PackedFloat32Array()
var came := PackedInt32Array()
var closed := PackedByteArray()
var stamp := PackedInt32Array()
var epoch := 0
var heap_f := PackedFloat32Array()
var heap_k := PackedInt32Array()
var expanded := 0
func _initialize() -> void: call_deferred("run")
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
	var t0 := Time.get_ticks_usec()
	var one: Array[Vector2i] = [Vector2i.ZERO]
	var open_count := 0
	for z in range(size.y):
		for x in range(size.x):
			one[0] = Vector2i(x,z)
			var ok: bool = rails.ground_clear(one)
			open[z*size.x+x] = 1 if ok else 0
			if ok: open_count += 1
	print("open mask: %d of %d tiles open, read in %.0f ms (one ground_clear call per tile)" % [open_count,size.x*size.y,(Time.get_ticks_usec()-t0)/1000.0])
	# Targets: the Depot and every mine, as {position (tile units), reach}.
	var targets := []
	var depot: Node3D = game.depot
	targets.append({position = to_tiles(ground,depot.global_position),reach = rails.target_reach(depot)})
	for mine in get_nodes_in_group("mines"):
		targets.append({position = to_tiles(ground,mine.global_position),reach = rails.target_reach(mine)})
	var pairs := []
	for i in range(1,targets.size()): pairs.append([0,i])
	for i in range(1,targets.size()):
		var near := -1
		var best := INF
		for j in range(1,targets.size()):
			var d: float = (targets[i].position-targets[j].position).length()
			if j != i and d < best and d > 20.0: best = d; near = j
		if near >= 0: pairs.append([i,near])
	print("%d targets, %d pairs" % [targets.size(),pairs.size()])
	var shapes := []
	var quick := OS.get_cmdline_user_args().has("quick")
	for length in ([4.8] if quick else [3.6,4.8,6.0,7.2]):
		for k in ([5] if quick else [3,4,5,6,8]):
			for width in ([3.0] if quick else [2.4,3.0,3.6]):
				shapes.append({straight = length,radius_steps = k,width = width})
	print("%-34s %6s %7s %8s %9s %8s %7s" % ["shape (straight, radius, width)","found","stretch","expanded","ms/path","tiles/m","period"])
	var rows := []
	for shape in shapes:
		var row := study(shape,targets,pairs)
		rows.append(row)
		print("%-34s %5d%% %7.3f %8.0f %9.1f %8.2f %7d" % [row.label,row.found*100.0/pairs.size(),row.stretch,row.expanded,row.ms,row.tiles_per_metre,row.period])
	var good := rows.filter(func(r): return r.found == pairs.size() or r.found >= rows.map(func(q): return q.found).max())
	good.sort_custom(func(a,b): return a.score < b.score)
	print("best by (stretch x expanded), among those finding the most paths:")
	for i in range(mini(5,good.size())): print("  %s  stretch %.3f  expanded %.0f  %.1f ms" % [good[i].label,good[i].stretch,good[i].expanded,good[i].ms])
	quit(0)
func to_tiles(ground, world: Vector3) -> Vector2:
	var local: Vector3 = ground.to_local(world)
	return Vector2(local.x/ground.tile_size+size.x*0.5,local.z/ground.tile_size+size.y*0.5)
## Sets up a shape's moves, then searches every pair.
func study(shape: Dictionary, targets: Array, pairs: Array) -> Dictionary:
	var length: float = shape.straight
	step = length*0.5
	radius_steps = shape.radius_steps
	half_width = shape.width*0.5
	var radius := radius_steps*step
	dim = Vector2i(ceili(size.x/step)+2,ceili(size.y/step)+2)
	var states := dim.x*dim.y*4
	g_cost.resize(states); came.resize(states); closed.resize(states); stamp.resize(states)
	stamp.fill(0); epoch = 0
	cache.clear()
	moves.clear()
	for h in range(4):
		var forward: Vector2 = HEADINGS[h]
		var left := Vector2(-forward.y,forward.x)   # turning toward +heading+1
		# straight: two lattice steps ahead
		moves.append(make_move(h,forward*length,h,length,func(d: float) -> Vector2: return forward*d,length))
		# curves: quarter circles of `radius`, to either side; they end `radius` ahead and `radius` aside
		var arc := radius*PI*0.5
		moves.append(make_move(h,forward*radius+left*radius,(h+1)%4,arc,func(d: float) -> Vector2:
			var a := d/radius
			return forward*(radius*sin(a))+left*(radius-radius*cos(a)),arc))
		moves.append(make_move(h,forward*radius-left*radius,(h+3)%4,arc,func(d: float) -> Vector2:
			var a := d/radius
			return forward*(radius*sin(a))-left*(radius-radius*cos(a)),arc))
	var found := 0
	var stretch := 0.0
	var expanded_total := 0.0
	var usec := 0
	for pair in pairs:
		var a: Dictionary = targets[pair[0]]
		var b: Dictionary = targets[pair[1]]
		var t := Time.get_ticks_usec()
		var path_length := search(a,b)
		usec += Time.get_ticks_usec()-t
		expanded_total += expanded
		if path_length > 0.0:
			found += 1
			stretch += path_length/maxf(1.0,(a.position-b.position).length()-a.reach-b.reach)
	var period := 1
	for p in range(1,51):
		var span := p*step
		if absf(span-roundf(span)) < 0.001: period = p; break
	var tiles := 0.0
	var run_tiles: Array = cache.values().filter(func(c): return c.size() > 0).map(func(c): return c.size())
	if not run_tiles.is_empty(): tiles = float(run_tiles.reduce(func(s,v): return s+v,0))/run_tiles.size()
	var mean_stretch: float = stretch/maxi(1,found)
	var mean_expanded: float = expanded_total/pairs.size()
	return {label = "L%.1f R%.1f W%.1f" % [length,radius,shape.width],found = found,stretch = mean_stretch,expanded = mean_expanded,ms = usec/1000.0/pairs.size(),tiles_per_metre = tiles/length,period = period,score = mean_stretch*mean_expanded+(pairs.size()-found)*1.0e9}
func make_move(heading: int, offset: Vector2, out_heading: int, length: float, point: Callable, arc_length: float) -> Dictionary:
	var samples := PackedVector2Array()
	var count := maxi(4,int(ceil(arc_length)))
	for i in range(count+1): samples.append(point.call(minf(arc_length,arc_length*i/count)))
	return {delta = Vector2i(roundi(offset.x/step),roundi(offset.y/step)),heading = out_heading,length = arc_length,samples = samples,offset = offset}
## The tiles a move covers from lattice point `point`, as offsets from the start tile and the box they span.
func footprint(point: Vector2i, key: int) -> Array:
	var origin := Vector2(point)*step+Vector2(size)*0.0
	var base := Vector2i(floori(origin.x),floori(origin.y))
	var frac := origin-Vector2(base)
	var id := Vector3i(roundi(frac.x*1000.0),roundi(frac.y*1000.0),key)
	if cache.has(id): return cache[id]
	var move: Dictionary = moves[key]
	var found := {}
	var samples: PackedVector2Array = move.samples
	for i in range(samples.size()-1):
		for cell in Grid.segment_cells(frac+samples[i],frac+samples[i+1],half_width):
			found[cell] = true
	var offsets: Array[Vector2i] = []
	for cell in found: offsets.append(cell)
	var low := Vector2i(1000000,1000000)
	var high := -low
	var indices := PackedInt32Array()
	for offset in offsets:
		low = low.min(offset); high = high.max(offset)
		indices.append(offset.y*size.x+offset.x)
	var entry := [indices,low,high]
	cache[id] = entry
	return entry
func footprint_open(point: Vector2i, key: int) -> bool:
	var entry: Array = footprint(point,key)
	var origin := Vector2(point)*step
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
	return ((point.y+1)*dim.x+(point.x+1))*4+heading
## The shortest path length from `a`'s ring to `b`'s, or 0 when none is found.
func search(a: Dictionary, b: Dictionary) -> float:
	epoch += 1
	heap_f.clear(); heap_k.clear()
	expanded = 0
	var goal: Vector2 = b.position
	var reach: float = b.reach
	var span := int(ceil(a.reach/step))
	var centre := Vector2i(roundi(a.position.x/step),roundi(a.position.y/step))
	for dz in range(-span,span+1):
		for dx in range(-span,span+1):
			var point := centre+Vector2i(dx,dz)
			if (Vector2(point)*step-a.position).length() > a.reach: continue
			for h in range(4):
				var s := state_of(point,h)
				if s < 0 or s >= g_cost.size(): continue
				stamp[s] = epoch; g_cost[s] = 0.0; closed[s] = 0; came[s] = -1
				push((Vector2(point)*step-goal).length()-reach,s)
	while heap_k.size() > 0:
		var s := pop()
		if closed[s] == 1: continue
		closed[s] = 1
		expanded += 1
		if expanded > 120000: return 0.0
		var heading := s%4
		var cell := s/4
		var point := Vector2i(cell%dim.x-1,cell/dim.x-1)
		var g := g_cost[s]
		for m in range(3):
			var key := heading*3+m
			if not footprint_open(point,key): continue
			var move: Dictionary = moves[key]
			var next: Vector2i = point+move.delta
			if next.x < 0 or next.y < 0 or next.x >= dim.x-2 or next.y >= dim.y-2: continue
			var ns := state_of(next,move.heading)
			var ng: float = g+move.length
			var at := Vector2(next)*step
			if (at-goal).length() <= reach:
				return ng
			if stamp[ns] == epoch and (closed[ns] == 1 or g_cost[ns] <= ng): continue
			stamp[ns] = epoch; g_cost[ns] = ng; closed[ns] = 0; came[ns] = s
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
