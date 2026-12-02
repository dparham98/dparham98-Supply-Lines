extends SceneTree
# Bakes a map's ground for Terrain3D (docs/TERRAIN3D.md) from its cells: the height map, the painted textures (the
# control map) and the colour map, saved as Terrain3D regions, with the texture list and the material beside them.
# Open ground stays level at height 0, where units and buildings stand; only rock, the beds of the lakes and the
# mountains beyond the map's edge have height. It is art only: gameplay keeps reading terrain_cells.bin.
# Run after the map's cells change (and after build_terrain3d_textures.gd and an import, the first time):
#   godot --headless --path . --script res://scripts/tools/build_terrain3d_map.gd -- --map=res://assets/maps/lakes --scene=res://scenes/maps/lakes_skirmish.tscn --crossing=70
# With --scene, the map's playable scene is read for its starts (the markers under Sites): each gets a worn track
# to its nearest mine. With --crossing=<metres>, the starts on the middle line also get a
# track towards the middle that stops that far from it, with trampled ground where it ends, and the bare ground
# round the middle is stained with iron.
const ToolArgs := preload("res://scripts/tools/tool_args.gd")
const ShoreField := preload("res://scripts/tools/shore_field.gd")
const MountainShape := preload("res://scripts/tools/mountain_shape.gd")
const TEXTURES := "res://assets/textures/terrain3d/"
const MAP := 500
const HALF_MAP := 250.0
## Metres between the terrain's vertices, and the pixels of one region and regions along a side. Four regions of
## 512 px at half a metre reach 512 m from the middle each way: the map and 262 m of mountains round it.
const SPACING := 0.5
const REGION := 512
const SPAN := 4
const PIXELS := REGION*SPAN
const HALF := PIXELS/2
## The cell fields carry on this many metres past the map's edge; beyond that they hold their last value.
const MARGIN := 48
const FIELD := MAP+MARGIN*2
enum Kind { GRASS, WATER, DESERT, FOREST, MOUNTAIN, ORE, COAL, MINE_SITE }
## Texture slots, in the order of the texture list.
enum Tex { GRASS, FLOWERS, FOREST_FLOOR, SAND, SAND_STONES, CRACKED, CLIFF, SCREE, DIRT, SNOW, COAL, STONE }
# name, metres one repeat covers, how far each repeat is turned to hide the repeat, normal depth.
const TEXTURE_LIST := [
	["grass", 4.0, 0.12, 1.0], ["grass_flowers", 4.0, 0.12, 1.0], ["forest_floor", 7.0, 0.2, 1.2],
	["sand", 4.0, 0.1, 1.0], ["sand_stones", 4.0, 0.1, 1.1], ["cracked_earth", 5.0, 0.08, 1.1],
	["cliff", 9.0, 0.04, 1.6], ["scree", 3.0, 0.2, 1.3], ["dirt", 4.0, 0.15, 1.0], ["snow", 8.0, 0.2, 0.4],
	["coal", 3.0, 0.2, 1.6], ["stone", 6.0, 0.35, 0.9]]
## Snow lies above this on the map's own rock, and far higher on the mountains round it.
const SNOW_LINE := 8.7
## Every colour is multiplied by the colour map, which cannot brighten: plain ground sits this far below white so
## its light patches have room.
const COLOUR_BASE := 0.84

var map_dir := ToolArgs.value("map","res://assets/maps/lakes")
var scene_path := ToolArgs.value("scene","")
## Metres from the middle of the map at which the Crossing's mouths open; 0 for a map without one.
var crossing := float(ToolArgs.value("crossing","0"))
## Tracks worn by carts, and ground trampled at the Crossing's mouths.
var track: PackedFloat32Array
## Metres into the Water cells from their edge. The shore field only knows the first 8 m.
var water_in: PackedFloat32Array
## Past the bank's own fall the bed goes on down by this much, reached this far from the shore, so a lake is
## shallow round its edge and deep in its middle.
const LAKE_DEPTH := 3.0
const LAKE_DEEP_AT := 30.0
var trample: PackedFloat32Array
var track_noise := _noise(1.0/18.0,2,131)
var cells: PackedByteArray
var shape
var shore
var rock_in: PackedFloat32Array
var rock_out: PackedFloat32Array
var site_far: PackedFloat32Array
var desert_side: PackedFloat32Array
var forest_side: PackedFloat32Array
var coal_here: PackedFloat32Array
var site_here: PackedFloat32Array
var wear: PackedFloat32Array
var heights := PackedFloat32Array()
var shores := PackedFloat32Array()
var edge_noise := _noise(1.0/12.0,3,11)
var patch_noise := _noise(1.0/24.0,3,23)
var broad_noise := _noise(1.0/70.0,3,37)
var small_noise := _noise(1.0/6.0,3,51)
var fine_noise := _noise(1.0/2.0,2,67)
var bloom_noise := _noise(1.0/15.0,3,83)
var rim_noise := _noise(1.0/160.0,3,97)

func _noise(frequency: float, octaves: int, seed_: int) -> FastNoiseLite:
	var noise := FastNoiseLite.new()
	noise.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	noise.fractal_type = FastNoiseLite.FRACTAL_FBM
	noise.fractal_octaves = octaves
	noise.frequency = frequency
	noise.seed = seed_
	return noise

func _initialize() -> void:
	cells = FileAccess.get_file_as_bytes(map_dir+"/terrain_cells.bin")
	if cells.size() != MAP*MAP:
		push_error("Unexpected size for "+map_dir+"/terrain_cells.bin"); quit(1); return
	var began := Time.get_ticks_msec()
	shape = MountainShape.new(cells,MAP)
	shore = ShoreField.new(cells)
	_fields()
	print("fields ",Time.get_ticks_msec()-began," ms")
	_heights()
	print("heights ",Time.get_ticks_msec()-began," ms")
	var maps := _paint()
	print("paint ",Time.get_ticks_msec()-began," ms")
	if not _save(maps[0],maps[1]): quit(1); return
	print("TERRAIN3D_MAP_BUILT ",map_dir,"/terrain3d")
	quit()

# --- Fields on the cells, with a margin round the map -------------------------------------------------------------

func _kind(fx: int, fz: int) -> int:
	return cells[clampi(fz-MARGIN,0,MAP-1)*MAP+clampi(fx-MARGIN,0,MAP-1)]

# Two-pass chamfer distance, in cells, to the nearest cell that is set in `mask`.
func _distance(mask: PackedByteArray) -> PackedFloat32Array:
	const DIAGONAL := 1.41421356
	var d := PackedFloat32Array()
	d.resize(FIELD*FIELD)
	for i in range(FIELD*FIELD): d[i] = 0.0 if mask[i] == 1 else 100000.0
	for z in range(FIELD):
		for x in range(FIELD):
			var i := z*FIELD+x
			var best := d[i]
			if best == 0.0: continue
			if x > 0: best = minf(best,d[i-1]+1.0)
			if z > 0:
				best = minf(best,d[i-FIELD]+1.0)
				if x > 0: best = minf(best,d[i-FIELD-1]+DIAGONAL)
				if x < FIELD-1: best = minf(best,d[i-FIELD+1]+DIAGONAL)
			d[i] = best
	for z in range(FIELD-1,-1,-1):
		for x in range(FIELD-1,-1,-1):
			var i := z*FIELD+x
			var best := d[i]
			if best == 0.0: continue
			if x < FIELD-1: best = minf(best,d[i+1]+1.0)
			if z < FIELD-1:
				best = minf(best,d[i+FIELD]+1.0)
				if x < FIELD-1: best = minf(best,d[i+FIELD+1]+DIAGONAL)
				if x > 0: best = minf(best,d[i+FIELD-1]+DIAGONAL)
			d[i] = best
	return d

func _smoothed(field: PackedFloat32Array, passes: int) -> PackedFloat32Array:
	for pass_index in range(passes):
		var out := field.duplicate()
		for z in range(1,FIELD-1):
			for x in range(1,FIELD-1):
				var i := z*FIELD+x
				out[i] = (field[i]*4.0+(field[i-1]+field[i+1]+field[i-FIELD]+field[i+FIELD])*2.0+field[i-FIELD-1]+field[i-FIELD+1]+field[i+FIELD-1]+field[i+FIELD+1])/16.0
		field = out
	return field

# Metres inside (above zero) or outside the cells set in `mask`, rounded off.
func _signed(mask: PackedByteArray, passes: int) -> PackedFloat32Array:
	var inverse := PackedByteArray()
	inverse.resize(FIELD*FIELD)
	for i in range(FIELD*FIELD): inverse[i] = 1-mask[i]
	var outside := _distance(mask)
	var inside := _distance(inverse)
	for i in range(FIELD*FIELD): inside[i] = clampf(inside[i]-outside[i],-40.0,40.0)
	return _smoothed(inside,passes)

func _fields() -> void:
	var rock := PackedByteArray(); rock.resize(FIELD*FIELD)
	var open := PackedByteArray(); open.resize(FIELD*FIELD)
	var site := PackedByteArray(); site.resize(FIELD*FIELD)
	var forest := PackedByteArray(); forest.resize(FIELD*FIELD)
	var desert := PackedByteArray(); desert.resize(FIELD*FIELD)
	coal_here.resize(FIELD*FIELD)
	track.resize(FIELD*FIELD)
	trample.resize(FIELD*FIELD)
	site_here.resize(FIELD*FIELD)
	wear.resize(FIELD*FIELD)
	# Whether each cell lies on the desert's side: known for open ground, and spread from there over rock, coal and
	# mine sites, so no border is drawn where desert meets a mountain's foot.
	var side := PackedInt32Array(); side.resize(FIELD*FIELD)
	var queue := PackedInt32Array()
	for z in range(FIELD):
		for x in range(FIELD):
			var i := z*FIELD+x
			var kind := _kind(x,z)
			var inside := x >= MARGIN and z >= MARGIN and x < MARGIN+MAP and z < MARGIN+MAP
			rock[i] = 1 if kind == Kind.MOUNTAIN or kind == Kind.MINE_SITE else 0
			open[i] = 1-rock[i]
			site[i] = 1 if kind == Kind.MINE_SITE and inside else 0
			forest[i] = 1 if kind == Kind.FOREST else 0
			coal_here[i] = 1.0 if kind == Kind.COAL and inside else 0.0
			site_here[i] = float(site[i])
			side[i] = 1 if kind == Kind.DESERT else (0 if kind == Kind.GRASS or kind == Kind.FOREST or kind == Kind.WATER else -1)
			if side[i] >= 0: queue.append(i)
	var head := 0
	while head < queue.size():
		var i := queue[head]
		head += 1
		var x := i%FIELD
		for next in [i-1 if x > 0 else -1,i+1 if x < FIELD-1 else -1,i-FIELD,i+FIELD]:
			if next < 0 or next >= FIELD*FIELD or side[next] >= 0: continue
			side[next] = side[i]
			queue.append(next)
	for i in range(FIELD*FIELD): desert[i] = 1 if side[i] == 1 else 0
	rock_in = _distance(open)
	var dry := PackedByteArray(); dry.resize(FIELD*FIELD)
	for i in range(FIELD*FIELD): dry[i] = 0 if _kind(i%FIELD,i/FIELD) == Kind.WATER else 1
	water_in = _smoothed(_distance(dry),2)
	rock_out = _distance(rock)
	site_far = _distance(site)
	desert_side = _signed(desert,3)
	forest_side = _signed(forest,2)
	# Worn ground in front of each mine's mouth, where the carts and the miners go.
	for cut in shape.cuts:
		var rect: Rect2 = cut.rect
		var out: Vector2 = cut.out
		var depth: float = rect.size.y if out.x == 0.0 else rect.size.x
		var mouth: Vector2 = rect.get_center()+out*(depth*0.5+3.0)
		for z in range(int(mouth.y)-9,int(mouth.y)+10):
			for x in range(int(mouth.x)-9,int(mouth.x)+10):
				if x < 0 or z < 0 or x >= MAP or z >= MAP: continue
				var i := (z+MARGIN)*FIELD+x+MARGIN
				wear[i] = maxf(wear[i],1.0-smoothstep(2.5,8.0,Vector2(x+0.5,z+0.5).distance_to(mouth)))
	_worn_ground()

# The starts saved in the playable scene, as cells: the position of every Marker3D under Sites.
func _starts() -> Array[Vector2]:
	var starts: Array[Vector2] = []
	if scene_path.is_empty(): return starts
	var text := FileAccess.get_file_as_string(scene_path)
	var marker := RegEx.new()
	marker.compile("\\[node name=\"[^\"]+\" type=\"Marker3D\" parent=\"Sites\"\\][^\\[]*?position = Vector3\\(([-0-9.]+), *([-0-9.]+), *([-0-9.]+)\\)")
	for found in marker.search_all(text):
		starts.append(Vector2(float(found.get_string(1))+HALF_MAP,float(found.get_string(3))+HALF_MAP))
	return starts

# Stamps a soft line into a field: full within `core` metres of it, gone by `edge`.
func _stamp_line(field: PackedFloat32Array, from: Vector2, to: Vector2, core: float, edge: float, strength: float) -> void:
	var low := from.min(to)-Vector2(edge,edge)
	var high := from.max(to)+Vector2(edge,edge)
	var along := to-from
	for z in range(maxi(int(low.y),0),mini(int(high.y)+1,MAP)):
		for x in range(maxi(int(low.x),0),mini(int(high.x)+1,MAP)):
			var point := Vector2(x+0.5,z+0.5)
			var t := clampf((point-from).dot(along)/maxf(along.length_squared(),0.001),0.0,1.0)
			var i := (z+MARGIN)*FIELD+x+MARGIN
			field[i] = maxf(field[i],(1.0-smoothstep(core,edge,point.distance_to(from+along*t)))*strength)

# The ground that use has worn: a track from each start to its nearest mine, and for the starts on the middle line
# a track towards the Crossing with trampled ground at its mouth. The layout already gives each start a pad of bare
# ground to stand on.
func _worn_ground() -> void:
	var starts := _starts()
	print("starts ",starts.size())
	for start in starts:
		var nearest := Vector2.INF
		for cut in shape.cuts:
			var rect: Rect2 = cut.rect
			var out: Vector2 = cut.out
			var mouth: Vector2 = rect.get_center()+out*((rect.size.y if out.x == 0.0 else rect.size.x)*0.5+1.5)
			if mouth.distance_to(start) < nearest.distance_to(start): nearest = mouth
		if nearest.distance_to(start) < 60.0: _stamp_line(track,start,nearest,1.2,4.0,1.0)
		if crossing > 0.0 and absf(start.y-HALF_MAP) < 20.0:
			var side := signf(start.x-HALF_MAP)
			var mouth := Vector2(HALF_MAP+side*crossing,HALF_MAP)
			_stamp_line(track,start,mouth+Vector2(side*10.0,0.0),1.2,4.0,0.85)
			_stamp_line(trample,mouth+Vector2(side*9.0,-14.0),mouth+Vector2(side*9.0,14.0),3.0,16.0,1.0)

# A field read between cell centres. x and z are metres from the map's north-west corner.
func _at(field: PackedFloat32Array, x: float, z: float) -> float:
	var fx := clampf(x+MARGIN-0.5,0.0,FIELD-1.001)
	var fz := clampf(z+MARGIN-0.5,0.0,FIELD-1.001)
	var ix := int(fx)
	var iz := int(fz)
	var tx := fx-ix
	var tz := fz-iz
	var i := iz*FIELD+ix
	return lerpf(lerpf(field[i],field[i+1],tx),lerpf(field[i+FIELD],field[i+FIELD+1],tx),tz)

# Metres outside the map's square, 0 on the map.
func _beyond(x: float, z: float) -> float:
	return Vector2(maxf(maxf(-x,x-MAP),0.0),maxf(maxf(-z,z-MAP),0.0)).length()

# --- Heights ------------------------------------------------------------------------------------------------------

func _heights() -> void:
	heights.resize(PIXELS*PIXELS)
	shores.resize(PIXELS*PIXELS)
	shores.fill(-99.0)
	for pz in range(PIXELS):
		var z := (pz-HALF)*SPACING+HALF_MAP
		for px in range(PIXELS):
			var x := (px-HALF)*SPACING+HALF_MAP
			var i := pz*PIXELS+px
			var depth := _at(rock_in,x,z)
			var h := 0.0
			if depth > 0.0:
				var near_site := _at(site_far,x,z)-0.5
				# A vertex on the edge of a mine site is the cut's floor: the wall stands inside the rock.
				if near_site < 0.75 and _touches_site(x,z):
					heights[i] = 0.0
					continue
				var beyond := _beyond(x,z)
				var wander: Vector2 = shape.wander(x,z,near_site)
				var at_x := x-wander.x
				var at_z := z-wander.y
				var peak: float = MountainShape.PEAK+34.0*smoothstep(6.0,170.0,beyond)*(0.75+0.5*rim_noise.get_noise_2d(x,z))
				h = shape.height(at_x,at_z,_at(rock_in,at_x,at_z),peak,near_site)
				# The wandering outline may lean out over walkable ground, but only by a little.
				h = minf(h,maxf(0.0,(depth-_at(rock_out,x,z)+0.7)*2.2))
			elif x > 0.0 and z > 0.0 and x < MAP and z < MAP and ShoreField.sample(shore.smooth,x,z) > -1.6:
				var into: float = shore.shore(x,z)
				shores[i] = into
				h = ShoreField.bed(into)
				if into > 3.0: h -= LAKE_DEPTH*smoothstep(4.0,LAKE_DEEP_AT,_at(water_in,x,z))
			heights[i] = h

func _touches_site(x: float, z: float) -> bool:
	for cz in [floori(z-0.01),floori(z+0.01)]:
		for cx in [floori(x-0.01),floori(x+0.01)]:
			if shape.is_site(cx,cz): return true
	return false

# --- Textures and colour ------------------------------------------------------------------------------------------

func _paint() -> Array:
	var control := PackedByteArray()
	control.resize(PIXELS*PIXELS*4)
	var colour := PackedByteArray()
	colour.resize(PIXELS*PIXELS*4)
	var w := PackedFloat32Array()
	w.resize(Tex.size())
	for pz in range(PIXELS):
		var z := (pz-HALF)*SPACING+HALF_MAP
		for px in range(PIXELS):
			var x := (px-HALF)*SPACING+HALF_MAP
			var i := pz*PIXELS+px
			var h := heights[i]
			var beyond := _beyond(x,z)
			w.fill(0.0)
			var tint := Vector3.ONE
			var wet := 0.0
			var small := small_noise.get_noise_2d(x,z)
			var broad := broad_noise.get_noise_2d(x,z)
			var depth := _at(rock_in,x,z)
			var rockness := smoothstep(0.08,0.7,h) if depth > 0.0 else 0.0
			var desert := 0.0
			if beyond < MARGIN:
				desert = smoothstep(-1.2,1.2,_at(desert_side,x,z)+edge_noise.get_noise_2d(x,z)*2.4)
			if rockness < 1.0:
				tint = _paint_ground(w,x,z,i,desert,small,broad)
				wet = _wetness
			if rockness > 0.0:
				var rock_tint := _paint_rock(w,px,pz,x,z,h,beyond,desert,rockness,small,broad)
				tint = tint.lerp(rock_tint,rockness)
				wet *= 1.0-rockness
			# The mountains round the map stand back from the field: dimmer the further out they are.
			if beyond > 0.0:
				var grey := tint.dot(Vector3(0.3,0.5,0.2))
				tint = tint.lerp(Vector3(grey*0.96,grey,grey*1.06),smoothstep(0.0,50.0,beyond)*0.55)
			tint *= lerpf(1.0,0.42,smoothstep(0.0,70.0,beyond))
			_write_control(control,i,w)
			colour[i*4] = _srgb(tint.x*COLOUR_BASE)
			colour[i*4+1] = _srgb(tint.y*COLOUR_BASE)
			colour[i*4+2] = _srgb(tint.z*COLOUR_BASE)
			# Alpha is roughness: half leaves the texture's own, lower is wetter.
			colour[i*4+3] = int(clampf(0.5-wet*0.22,0.0,1.0)*255.0)
	return [control,colour]

var _wetness := 0.0

# Open ground at a point: fills the texture weights and returns its colour, with how wet it is in _wetness.
func _paint_ground(w: PackedFloat32Array, x: float, z: float, i: int, desert: float, small: float, broad: float) -> Vector3:
	var patch := patch_noise.get_noise_2d(x,z)
	var fine := fine_noise.get_noise_2d(x,z)
	# Grass: clover and flowers in drifts, with small bare places.
	var flowers := smoothstep(0.1,0.3,bloom_noise.get_noise_2d(x,z))*0.9
	var bare := smoothstep(0.32,0.7,patch_noise.get_noise_2d(x+91.0,z-37.0)+small*0.35)*0.34
	w[Tex.GRASS] = (1.0-desert)*(1.0-flowers)*(1.0-bare)
	w[Tex.FLOWERS] = (1.0-desert)*flowers*(1.0-bare)
	w[Tex.DIRT] = (1.0-desert)*bare
	# Desert: plain sand, stony stretches and plates of cracked earth.
	var cracked := smoothstep(-0.05,0.45,patch_noise.get_noise_2d(x-140.0,z+60.0)+small*0.3)*0.85
	var stones := smoothstep(0.0,0.3,small)
	w[Tex.CRACKED] = desert*cracked
	w[Tex.SAND_STONES] = desert*(1.0-cracked)*stones
	w[Tex.SAND] = desert*(1.0-cracked)*(1.0-stones)
	# Where they meet the grass thins to dry earth.
	var meeting := 4.0*desert*(1.0-desert)*0.35
	_scale(w,1.0-meeting)
	w[Tex.SAND_STONES] += meeting
	# Colour: light and dark patches on the grass, straw beside the desert and in dry drifts, pale and warm sand.
	var grass_tint := Vector3(0.7,0.8,0.74).lerp(Vector3(1.0,1.0,0.84),smoothstep(-0.2,0.2,patch))*lerpf(0.9,1.0,smoothstep(-0.3,0.3,broad))
	var dry := maxf((1.0-smoothstep(0.0,9.0,-_at(desert_side,x,z)+small*3.0))*0.7,smoothstep(0.15,0.4,broad_noise.get_noise_2d(x+300.0,z+170.0))*0.4)
	grass_tint = grass_tint.lerp(grass_tint*Vector3(1.12,0.96,0.62),dry)
	var sand_tint := Vector3(0.82,0.77,0.72).lerp(Vector3(1.0,0.97,0.92),smoothstep(-0.3,0.3,broad))
	# Iron country: round the middle of a map with a Crossing the bare ground is stained red and breaks into plates.
	if crossing > 0.0:
		var iron := (1.0-smoothstep(crossing*0.75,crossing*1.25,Vector2(x-HALF_MAP,z-HALF_MAP).length()+small*8.0))*desert
		sand_tint = sand_tint.lerp(sand_tint*Vector3(0.96,0.74,0.54),iron*0.8)
		var plates := w[Tex.SAND]*iron*0.7
		w[Tex.SAND] -= plates
		w[Tex.CRACKED] += plates
	var tint := grass_tint.lerp(sand_tint,desert)
	# Under the trees and a little way out: moss and litter, in shade.
	var woods := smoothstep(-2.6,0.8,_at(forest_side,x,z)+edge_noise.get_noise_2d(x+50.0,z)*1.6+small)
	if woods > 0.0:
		_scale(w,1.0-woods)
		var litter := smoothstep(0.1,0.4,fine*0.5+small)*0.45
		w[Tex.FOREST_FLOOR] += woods*(1.0-litter)
		w[Tex.DIRT] += woods*litter
		tint = tint.lerp(Vector3(0.6,0.66,0.56),woods)
	# Worn earth at a mine's mouth, and tracks that wander a little on their way.
	var sway := track_noise.get_noise_2d(x,z)*2.2
	var rut := _at(track,x+sway,z-sway)
	# A track is thin grass over pale earth, barest along its middle; trampled ground is thinner still at its heart.
	var path := maxf(smoothstep(0.15,0.95,rut+fine*0.12)*0.62,smoothstep(0.1,0.9,_at(trample,x,z)+small*0.25)*0.45)
	var worn := maxf(_at(wear,x,z)*smoothstep(-0.35,0.25,small+fine*0.3)*0.8,path)
	if worn > 0.0:
		_scale(w,1.0-worn)
		w[Tex.DIRT] += worn*(1.0-desert)
		w[Tex.CRACKED] += worn*desert
		# Worn ground is paler and drier than what grows round it.
		tint = tint.lerp(Vector3(0.94,0.94,0.84).lerp(Vector3(0.92,0.88,0.84),desert),worn*0.85)
	# Scree: broken stone in clumps along the foot of the rock, with shade where the rock stands over the ground.
	var from_rock := _at(rock_out,x,z)-0.5
	if from_rock < 7.0:
		var reach := 1.0-smoothstep(0.0,4.5,from_rock+small*5.0)
		var stone := smoothstep(0.3,0.8,reach*0.75+fine*0.45+0.05)
		_scale(w,1.0-stone)
		# Grey stone on grass; in the desert the stones are the sand's own.
		w[Tex.SCREE] += stone*(1.0-desert)
		w[Tex.SAND_STONES] += stone*desert
		tint = tint.lerp(tint*Vector3(0.86,0.86,0.84),reach*0.6*(1.0-desert))
		tint *= 1.0-0.2*(1.0-smoothstep(0.0,1.6,from_rock))
	# A mine site's floor: stone and earth, stained with rust.
	var site := smoothstep(0.3,0.7,_at(site_here,x,z))
	if site > 0.0:
		_scale(w,1.0-site)
		w[Tex.SCREE] += site*0.6
		w[Tex.DIRT] += site*0.4
		tint = tint.lerp(Vector3(0.95,0.66,0.5),site*0.7)
	# Coal lies in the ground as black broken rock, with pale spoil thrown out beside it.
	var seam := _at(coal_here,x,z)
	if seam > 0.01:
		var coal := smoothstep(0.38,0.62,seam+fine*0.12)
		var spoil := smoothstep(0.0,0.25,seam+small*0.1)*(1.0-coal)*0.85
		_scale(w,1.0-coal-spoil)
		w[Tex.COAL] += coal
		w[Tex.SCREE] += spoil
		tint = tint.lerp(Vector3.ONE,coal)
	# The bank and the bed: wet sand or mud at the waterline, silt further down.
	var wet := 0.0
	var into := shores[i]
	if into > -1.6:
		wet = smoothstep(-1.5,-0.15,into)
		_scale(w,1.0-wet)
		w[Tex.SAND] += wet*desert
		w[Tex.DIRT] += wet*(1.0-desert)*0.7
		w[Tex.SAND_STONES] += wet*(1.0-desert)*0.3
		tint = tint.lerp(Vector3(0.74,0.7,0.62)*lerpf(1.0,0.72,smoothstep(-0.6,0.0,into)),wet)
		tint = tint.lerp(tint*Vector3(0.5,0.62,0.5),smoothstep(0.4,4.0,into))
	_wetness = wet
	return tint

# Rock at a point, mixed into the weights by `rockness`. Returns its colour.
func _paint_rock(w: PackedFloat32Array, px: int, pz: int, x: float, z: float, h: float, beyond: float, desert: float, rockness: float, small: float, broad: float) -> Vector3:
	var left := heights[pz*PIXELS+maxi(px-1,0)]
	var right := heights[pz*PIXELS+mini(px+1,PIXELS-1)]
	var up := heights[maxi(pz-1,0)*PIXELS+px]
	var down := heights[mini(pz+1,PIXELS-1)*PIXELS+px]
	var slope := Vector2(right-left,down-up).length()/(2.0*SPACING)
	# A face or a shelf, with little between: the rock reads as cut blocks, not as one swell.
	var steep := smoothstep(0.7,1.0,slope)
	var snow_line := SNOW_LINE+smoothstep(6.0,110.0,beyond)*24.0
	var snow := smoothstep(snow_line-0.8,snow_line+1.0,h+small*1.0)*(1.0-steep*0.85)
	# Rough grass (or blown sand) on the low shelves.
	var shelf := (1.0-steep)*smoothstep(0.0,0.3,patch_noise.get_noise_2d(x+7.0,z+400.0)+small*0.5)*(1.0-smoothstep(4.5,7.5,h))*0.75*(1.0-snow)
	var cliff := steep*(1.0-snow)*(1.0-shelf)
	# Tops and shelves are pale weathered stone, with broken stone lying on them in places.
	var top := (1.0-steep)*(1.0-snow)*(1.0-shelf)
	var rubble := smoothstep(0.1,0.5,small_noise.get_noise_2d(x-60.0,z+25.0))*0.3
	_scale(w,1.0-rockness)
	w[Tex.CLIFF] += cliff*rockness
	w[Tex.STONE] += top*(1.0-rubble)*rockness
	w[Tex.SCREE] += top*rubble*rockness
	w[Tex.SNOW] += snow*rockness
	w[Tex.GRASS] += shelf*(1.0-desert)*rockness
	w[Tex.SAND] += shelf*desert*rockness
	# Crevices sit below the ground around them and lie in shade; strata run in bands; the stone warms and cools.
	var far := 3
	var around := (heights[pz*PIXELS+maxi(px-far,0)]+heights[pz*PIXELS+mini(px+far,PIXELS-1)]+heights[maxi(pz-far,0)*PIXELS+px]+heights[mini(pz+far,PIXELS-1)*PIXELS+px])*0.25
	var wide := 9
	var about := (heights[pz*PIXELS+maxi(px-wide,0)]+heights[pz*PIXELS+mini(px+wide,PIXELS-1)]+heights[maxi(pz-wide,0)*PIXELS+px]+heights[mini(pz+wide,PIXELS-1)*PIXELS+px])*0.25
	var hollow := clampf(0.5+(h-around)*0.9,0.0,1.0)
	# Crests and the lips of shelves stand above what is round them and catch the light; hollows and gullies do not.
	var standing := clampf(0.5+(h-around)*0.7+(h-about)*0.16,0.0,1.0)
	var strata := 0.88+0.12*sin(h*2.7+small*2.5)
	var warmth := smoothstep(-0.3,0.3,broad)
	var face := Vector3(0.78,0.7,0.62).lerp(Vector3(0.68,0.68,0.7),warmth)*strata*lerpf(0.7,1.0,hollow)
	var crown := Vector3(0.7,0.65,0.57).lerp(Vector3(0.63,0.64,0.66),warmth)*lerpf(0.8,1.14,standing)
	var stone := crown.lerp(face,steep)
	# The foot of the rock stands in its own shade.
	stone *= lerpf(0.7,1.0,smoothstep(0.2,2.6,h))
	stone = stone.lerp(stone*Vector3(1.08,0.98,0.84),desert*0.6)
	stone = stone.lerp(Vector3(0.8,0.88,0.72)*lerpf(0.8,1.0,hollow),shelf*(1.0-desert))
	# Snow is the one thing drawn at full white.
	return stone.lerp(Vector3.ONE*lerpf(0.86,1.0,hollow)/COLOUR_BASE,snow)

func _scale(w: PackedFloat32Array, by: float) -> void:
	for t in range(w.size()): w[t] *= by

# Terrain3D paints two textures at a point: the strongest as the base, the next as the overlay, and a blend.
func _write_control(control: PackedByteArray, i: int, w: PackedFloat32Array) -> void:
	var first := 0
	var second := -1
	for t in range(1,w.size()):
		if w[t] > w[first]: first = t
	for t in range(w.size()):
		if t != first and w[t] > 0.0 and (second < 0 or w[t] > w[second]): second = t
	var blend := 0
	if second < 0: second = first
	else: blend = clampi(roundi(w[second]/(w[first]+w[second])*255.0),0,255)
	control.encode_u32(i*4,(first << 27) | (second << 22) | (blend << 14))

func _srgb(value: float) -> int:
	value = clampf(value,0.0,1.0)
	return int((value*12.92 if value < 0.0031308 else 1.055*pow(value,1.0/2.4)-0.055)*255.0+0.5)

# --- Saving -------------------------------------------------------------------------------------------------------

func _save(control: PackedByteArray, colour: PackedByteArray) -> bool:
	var directory := map_dir+"/terrain3d"
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(directory))
	var height_image := Image.create_from_data(PIXELS,PIXELS,false,Image.FORMAT_RF,heights.to_byte_array())
	var control_image := Image.create_from_data(PIXELS,PIXELS,false,Image.FORMAT_RF,control)
	var colour_image := Image.create_from_data(PIXELS,PIXELS,false,Image.FORMAT_RGBA8,colour)
	for rz in range(SPAN):
		for rx in range(SPAN):
			var area := Rect2i(rx*REGION,rz*REGION,REGION,REGION)
			var region := Terrain3DRegion.new()
			region.region_size = REGION
			region.vertex_spacing = SPACING
			region.location = Vector2i(rx-SPAN/2,rz-SPAN/2)
			region.height_map = height_image.get_region(area)
			region.control_map = control_image.get_region(area)
			region.color_map = colour_image.get_region(area)
			region.calc_height_range()
			region.modified = true
			var path: String = directory+"/"+Terrain3DUtil.location_to_filename(region.location)
			if region.save(path,false,Terrain3D.COMPRESS_NONE) != OK:
				push_error("Could not save "+path); return false
	# The texture list and the material, saved beside the regions for the map's terrain scene to hold.
	var assets := Terrain3DAssets.new()
	var list: Array[Terrain3DTextureAsset] = []
	for id in range(TEXTURE_LIST.size()):
		var entry: Array = TEXTURE_LIST[id]
		var texture := Terrain3DTextureAsset.new()
		texture.name = str(entry[0]).capitalize()
		texture.id = id
		texture.albedo_texture = load(TEXTURES+entry[0]+"_alb_ht.png")
		texture.normal_texture = load(TEXTURES+entry[0]+"_nrm_rgh.png")
		if texture.albedo_texture == null or texture.normal_texture == null:
			push_error("Texture %s is not imported: run build_terrain3d_textures.gd and an import first" % entry[0]); return false
		# Terrain3D repeats a texture every 1 / uv_scale metres.
		texture.uv_scale = 1.0/entry[1]
		texture.detiling_rotation = entry[2]
		texture.normal_depth = entry[3]
		list.append(texture)
	assets.texture_list = list
	if ResourceSaver.save(assets,directory+"/assets.tres") != OK:
		push_error("Could not save the texture list"); return false
	# The material is only written once: after that its settings are tuned in the Inspector and kept.
	if not FileAccess.file_exists(directory+"/material.tres"):
		var material := Terrain3DMaterial.new()
		material.world_background = Terrain3DMaterial.NONE
		material.auto_shader_enabled = false
		material.dual_scaling_enabled = false
		material.macro_variation_enabled = false
		material.projection_enabled = true
		# Terrain3D's own shader with the match's cleared cells drawn on top.
		material.shader_override = load("res://assets/shaders/terrain3d_ground.gdshader")
		material.shader_override_enabled = true
		material.set_shader_param("blend_sharpness",0.72)
		if ResourceSaver.save(material,directory+"/material.tres") != OK:
			push_error("Could not save the material"); return false
	return true
