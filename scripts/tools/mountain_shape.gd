extends RefCounted
# The shape of sculpted rock for a height map (scripts/tools/build_terrain3d_map.gd). The sums and settings are those
# of scripts/tools/build_mountain_mesh.gd (docs/MOUNTAINS.md, docs/MINE_SITES.md), so a mine stands in its cut here
# exactly as it does in that tool's mesh: change the two together. Coordinates are metres from the map's north-west
# corner, and `depth` is the caller's distance into the rock from its edge.
const PEAK := 11.0
const RISE := 2.9
const LEDGE := 2.2
const LEDGE_STRENGTH := 0.8
const SITE_BACK := 4.7
const SITE_MOUTH := 1.7
const SITE_SLOPE := 1.15
const WARP := 1.4
const MINE_SITE := 7
const MOUNTAIN := 4

var size := 500
var cells: PackedByteArray
## Each whole mine site: {rect: Rect2, out: Vector2}, `out` pointing from its back to its mouth.
var cuts: Array[Dictionary] = []
var ridges := FastNoiseLite.new()
var relief := FastNoiseLite.new()
var spurs := FastNoiseLite.new()
var warp_x := FastNoiseLite.new()
var warp_z := FastNoiseLite.new()

func _init(map_cells: PackedByteArray, map_size: int) -> void:
	cells = map_cells
	size = map_size
	ridges.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	ridges.fractal_type = FastNoiseLite.FRACTAL_RIDGED
	ridges.fractal_octaves = 5
	ridges.fractal_lacunarity = 2.1
	ridges.fractal_gain = 0.5
	ridges.frequency = 0.03
	ridges.seed = 4127
	relief.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	relief.fractal_type = FastNoiseLite.FRACTAL_FBM
	relief.fractal_octaves = 5
	relief.frequency = 0.2
	relief.seed = 911
	spurs.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	spurs.fractal_type = FastNoiseLite.FRACTAL_RIDGED
	spurs.fractal_octaves = 4
	spurs.frequency = 0.085
	spurs.seed = 3301
	for noise in [warp_x,warp_z]:
		noise.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
		noise.fractal_type = FastNoiseLite.FRACTAL_FBM
		noise.fractal_octaves = 3
		noise.frequency = 0.09
	warp_x.seed = 21
	warp_z.seed = 87
	_find_cuts()

func kind(x: int, z: int) -> int:
	return cells[clampi(z,0,size-1)*size+clampi(x,0,size-1)]

func is_site(x: int, z: int) -> bool:
	return x >= 0 and z >= 0 and x < size and z < size and cells[z*size+x] == MINE_SITE

func is_rock(x: int, z: int) -> bool:
	var k := kind(x,z)
	return k == MOUNTAIN or (k == MINE_SITE and x >= 0 and z >= 0 and x < size and z < size)

# Groups the site cells into whole sites and finds which way each opens: the side with no rock along it.
func _find_cuts() -> void:
	var seen := {}
	for i in range(size*size):
		if cells[i] != MINE_SITE: continue
		var cell := Vector2(i%size,i/size)
		if seen.has(cell): continue
		var low := cell
		var high := cell
		var open: Array[Vector2] = [cell]
		seen[cell] = true
		while not open.is_empty():
			var at: Vector2 = open.pop_back()
			low = Vector2(minf(low.x,at.x),minf(low.y,at.y))
			high = Vector2(maxf(high.x,at.x),maxf(high.y,at.y))
			for step in [Vector2(1,0),Vector2(-1,0),Vector2(0,1),Vector2(0,-1)]:
				var next: Vector2 = at+step
				if is_site(int(next.x),int(next.y)) and not seen.has(next):
					seen[next] = true
					open.append(next)
		var rect := Rect2(low,high-low+Vector2.ONE)
		var out := Vector2.ZERO
		for way in [Vector2(0,1),Vector2(0,-1),Vector2(1,0),Vector2(-1,0)]:
			var beyond: Vector2 = rect.get_center()+way*((rect.size.y if way.x == 0.0 else rect.size.x)*0.5+0.5)
			if not is_rock(floori(beyond.x),floori(beyond.y)): out = way
		cuts.append({"rect": rect, "out": out})

# Metres from a point to the nearest mine site, or a large number when none is near.
func site_distance(x: float, z: float) -> float:
	var best := 1000.0
	for cut in cuts:
		var rect: Rect2 = cut.rect
		best = minf(best,Vector2(maxf(maxf(rect.position.x-x,x-rect.end.x),0.0),maxf(maxf(rect.position.y-z,z-rect.end.y),0.0)).length())
	return best

# The most the rock may stand at a point because of the mine sites near it.
func site_ceiling(x: float, z: float) -> float:
	var ceiling := INF
	for cut in cuts:
		var rect: Rect2 = cut.rect
		var away := Vector2(maxf(maxf(rect.position.x-x,x-rect.end.x),0.0),maxf(maxf(rect.position.y-z,z-rect.end.y),0.0)).length()
		if away > 14.0: continue
		var out: Vector2 = cut.out
		var depth: float = rect.size.y if out.x == 0.0 else rect.size.x
		# 0 at the cut's back, 1 at its mouth.
		var along := clampf(((Vector2(x,z)-rect.get_center()).dot(out)+depth*0.5)/depth,0.0,1.0)
		ceiling = minf(ceiling,lerpf(SITE_BACK,SITE_MOUTH,along)+away*SITE_SLOPE)
	return ceiling

# How far the outline wanders at a point, in metres. It stays on the cells around a mine site.
func wander(x: float, z: float, near_site: float) -> Vector2:
	return Vector2(warp_x.get_noise_2d(x,z),warp_z.get_noise_2d(x,z))*WARP*smoothstep(1.0,6.0,near_site)

# Height of the rock at a point `depth` metres inside it. `peak` is the tallest it may stand there.
func height(x: float, z: float, depth: float, peak: float, near_site: float) -> float:
	if depth <= 0.0: return 0.0
	var envelope := 1.0-exp(-depth/RISE)
	# Ridged noise is high along crests and low in the valleys between them.
	var crest := clampf(ridges.get_noise_2d(x,z)*0.5+0.5,0.0,1.0)
	var h := peak*envelope*lerpf(0.3,1.32,pow(crest,1.7))
	# Smaller ridges run down the flanks; fine relief breaks up the surface.
	var flank := clampf(depth/2.5,0.0,1.0)
	h += (spurs.get_noise_2d(x,z)*0.5+0.5)*2.6*flank*envelope-1.0*flank*envelope
	h += relief.get_noise_2d(x,z)*1.5*flank
	# Ledges: the slope climbs in steps whose level wanders, so shelves run round the rock without lining up.
	var level := h/LEDGE+spurs.get_noise_2d(x*0.45+31.0,z*0.45-17.0)*0.55
	var shelf := (floorf(level)+smoothstep(0.42,0.96,level-floorf(level)))*LEDGE
	h = lerpf(h,shelf,LEDGE_STRENGTH*flank)
	# Peaks flatten softly at the ceiling rather than being cut off.
	h = peak*tanh(h/peak*1.15)
	if near_site < 14.0: h = minf(h,site_ceiling(x,z))
	return maxf(0.0,lerpf(-0.4,h,smoothstep(0.0,1.2,depth)))
