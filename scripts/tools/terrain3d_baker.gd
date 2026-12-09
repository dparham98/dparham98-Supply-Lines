extends RefCounted
## Works out a map's Terrain3D ground from its cells (docs/TERRAIN3D.md): the height map, the painted textures (the
## control map) and the colour map. scripts/tools/build_terrain3d_map.gd bakes a whole map with it and saves the
## regions; the map editor (docs/MAP_EDITOR.md) keeps one and works out again only the ground round what it changed.
## Open ground stays level at height 0, where units and buildings stand; only rock, the beds of the lakes and the
## mountains beyond the map's edge have height. It is art only: gameplay keeps reading terrain_cells.bin.
##
## A map may carry a texture paint layer, `paint.png` beside its layout (docs/MAP_EDITOR.md): textures brushed on in the
## map editor, laid over the textures worked out here. Without one the ground is exactly as before.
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
## The pixel of the map's north-west corner: a cell's two columns of pixels start at 2 x + this.
const MAP_PIXEL := HALF-int(HALF_MAP/SPACING)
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
## The colour a painted texture is given, as where it lies on its own: the colour map tints every texture.
const PAINT_TINT: Array[Vector3] = [
	Vector3(0.82,0.87,0.77), Vector3(0.82,0.87,0.77), Vector3(0.6,0.66,0.56), Vector3(0.91,0.87,0.82),
	Vector3(0.91,0.87,0.82), Vector3(0.91,0.87,0.82), Vector3(0.7,0.66,0.63), Vector3(0.75,0.76,0.72),
	Vector3(0.88,0.86,0.78), Vector3(1.12,1.12,1.12), Vector3(1.0,1.0,1.0), Vector3(0.67,0.65,0.62)]
## How far a painted texture takes on that colour; the rest is the light and shade of the ground beneath.
const PAINT_TINT_SHARE := 0.75
## Snow lies above this on the map's own rock, and far higher on the mountains round it.
const SNOW_LINE := 8.7
## Every colour is multiplied by the colour map, which cannot brighten: plain ground sits this far below white so
## its light patches have room.
const COLOUR_BASE := 0.84
## Past the bank's own fall the bed goes on down by this much, reached this far from the shore, so a lake is
## shallow round its edge and deep in its middle.
const LAKE_DEPTH := 3.0
const LAKE_DEEP_AT := 30.0
## A change to the cells reaches the ground this many metres away (the lakes deepen for 30 m from their shore). The
## fields are worked out this much further out again, which is as far as any of them looks.
const INFLUENCE := 32
const FIELD_PAD := 48
const SHORE_PAD := 24
## Rock is shaded from the heights this many pixels round it.
const ROCK_LOOK := 9

var cells: PackedByteArray
## The starts, as cells (the markers under Sites in the playable scene): each gets a worn track to its nearest mine.
var starts: Array[Vector2] = []
## Metres from the middle of the map at which the Crossing's mouths open; 0 for a map without one.
var crossing := 0.0
## The texture paint layer: four bytes for each pixel (first texture, second texture, how much of the second, how
## much paint in all), or empty for none.
var paint := PackedByteArray()
## Tracks worn by carts, and ground trampled at the Crossing's mouths.
var track: PackedFloat32Array
## Metres into the Water cells from their edge. The shore field only knows the first 8 m.
var water_in: PackedFloat32Array
var trample: PackedFloat32Array
var track_noise := _noise(1.0/18.0,2,131)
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
## Four bytes for each pixel, as Terrain3D keeps them.
var control := PackedByteArray()
var colour := PackedByteArray()
var edge_noise := _noise(1.0/12.0,3,11)
var patch_noise := _noise(1.0/24.0,3,23)
var broad_noise := _noise(1.0/70.0,3,37)
var small_noise := _noise(1.0/6.0,3,51)
var fine_noise := _noise(1.0/2.0,2,67)
var bloom_noise := _noise(1.0/15.0,3,83)
var rim_noise := _noise(1.0/160.0,3,97)

func _init(map_cells: PackedByteArray, map_starts: Array[Vector2] = [], crossing_metres := 0.0, paint_layer := PackedByteArray()) -> void:
	cells = map_cells
	starts = map_starts
	crossing = crossing_metres
	paint = paint_layer

func _noise(frequency: float, octaves: int, seed_: int) -> FastNoiseLite:
	var noise := FastNoiseLite.new()
	noise.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	noise.fractal_type = FastNoiseLite.FRACTAL_FBM
	noise.fractal_octaves = octaves
	noise.frequency = frequency
	noise.seed = seed_
	return noise

## Works out the whole ground. `report` is called with the name of each step as it finishes.
func bake(report := Callable()) -> void:
	prepare()
	if report.is_valid(): report.call("fields")
	_heights(Rect2i(0,0,PIXELS,PIXELS))
	if report.is_valid(): report.call("heights")
	_paint(Rect2i(0,0,PIXELS,PIXELS))
	if report.is_valid(): report.call("paint")

## Works out the fields on the cells, which every height and colour reads, and makes room for the ground. Enough,
## with the ground already baked taken in through adopt(), for update() to work.
func prepare() -> void:
	shape = MountainShape.new(cells,MAP)
	shore = ShoreField.new(cells)
	for field in ["track","trample","water_in","rock_in","rock_out","site_far","desert_side","forest_side","coal_here","site_here","wear"]:
		var values := PackedFloat32Array()
		values.resize(FIELD*FIELD)
		set(field,values)
	_fields(Rect2i(0,0,FIELD,FIELD))
	heights.resize(PIXELS*PIXELS)
	shores.resize(PIXELS*PIXELS)
	control.resize(PIXELS*PIXELS*4)
	colour.resize(PIXELS*PIXELS*4)

## One map (Terrain3DRegion.TYPE_HEIGHT, _CONTROL or _COLOR) of a whole terrain baked here, put together from its
## regions.
static func whole_map(regions: Array, map_type: int) -> Image:
	var whole := Image.create_empty(PIXELS,PIXELS,false,Image.FORMAT_RGBA8 if map_type == Terrain3DRegion.TYPE_COLOR else Image.FORMAT_RF)
	for region: Terrain3DRegion in regions:
		var map: Image = region.get_map(map_type)
		if map.get_format() != whole.get_format():
			map = map.duplicate()
			map.convert(whole.get_format())
		whole.blit_rect(map,Rect2i(Vector2i.ZERO,map.get_size()),(region.location+Vector2i(SPAN/2,SPAN/2))*REGION)
	return whole

## Takes in ground already baked from these cells, as whole-terrain images: what the map's Terrain3D regions hold.
func adopt(height_map: Image, control_map: Image, colour_map: Image) -> void:
	heights = height_map.get_data().to_float32_array()
	control = control_map.get_data()
	colour = colour_map.get_data()

## Works the ground out again after the cells in `changed` (a rectangle of cells) and the paint in `repainted` (a
## rectangle of pixels) changed to `new_cells` and `new_paint`. Needs a bake() first. Returns the pixels it wrote, as
## {heights: Rect2i, paint: Rect2i}: the heights (and the control and colour maps) in the first and the control and
## colour maps in the second. Either may be empty.
func update(new_cells: PackedByteArray, new_paint: PackedByteArray, changed: Rect2i, repainted: Rect2i) -> Dictionary:
	var all := Rect2i(0,0,PIXELS,PIXELS)
	var heights_rect := Rect2i()
	var paint_rect := Rect2i()
	paint = new_paint
	if changed.has_area():
		var old_tracks := _tracks()
		cells = new_cells
		shape = MountainShape.new(cells,MAP)
		var reach := changed.grow(INFLUENCE)
		# A new or lost mine site can move a start's track to another mine: both lines are drawn again.
		var new_tracks := _tracks()
		if new_tracks != old_tracks:
			for line in old_tracks+new_tracks:
				reach = reach.merge(Rect2i(Vector2i(line[0].min(line[1]).floor()),Vector2i((line[1]-line[0]).abs().ceil())).grow(6))
		reach = reach.intersection(Rect2i(-MARGIN,-MARGIN,FIELD,FIELD))
		shore.refresh(cells,reach.grow(SHORE_PAD).intersection(Rect2i(0,0,MAP,MAP)))
		_fields(Rect2i(reach.position+Vector2i(MARGIN,MARGIN),reach.size).grow(FIELD_PAD).intersection(Rect2i(0,0,FIELD,FIELD)))
		paint_rect = pixels_of(reach)
		# Past the fields' edge every pixel reads the fields' outermost cells, so a change that reaches that edge
		# reaches the terrain's edge too.
		var low := paint_rect.position
		var high := paint_rect.end
		if reach.position.x <= -MARGIN: low.x = 0
		if reach.position.y <= -MARGIN: low.y = 0
		if reach.end.x >= MAP+MARGIN: high.x = PIXELS
		if reach.end.y >= MAP+MARGIN: high.y = PIXELS
		paint_rect = Rect2i(low,high-low).intersection(all)
		heights_rect = paint_rect.grow(ROCK_LOOK).intersection(all)
		_heights(heights_rect)
	repainted = repainted.intersection(all)
	if repainted.has_area():
		# The bank's wetness is kept beside the heights: work both out again where only the paint changed.
		if not heights_rect.encloses(repainted): _heights(repainted)
		paint_rect = paint_rect.merge(repainted) if paint_rect.has_area() else repainted
	if paint_rect.has_area(): _paint(paint_rect)
	return {"heights": heights_rect, "paint": paint_rect}

## The pixels that cover a rectangle of cells.
static func pixels_of(area: Rect2i) -> Rect2i:
	return Rect2i(area.position*2+Vector2i(MAP_PIXEL,MAP_PIXEL),area.size*2)

## A pixel's place, in metres from the map's north-west corner.
static func pixel_metres(pixel: Vector2i) -> Vector2:
	return Vector2((pixel.x-HALF)*SPACING+HALF_MAP,(pixel.y-HALF)*SPACING+HALF_MAP)

## The starts saved in a playable scene, as cells: the position of every Marker3D under Sites.
static func starts_in_scene(scene_path: String) -> Array[Vector2]:
	var found_starts: Array[Vector2] = []
	if scene_path.is_empty(): return found_starts
	var text := FileAccess.get_file_as_string(scene_path)
	var marker := RegEx.new()
	marker.compile("\\[node name=\"[^\"]+\" type=\"Marker3D\" parent=\"Sites\"\\][^\\[]*?position = Vector3\\(([-0-9.]+), *([-0-9.]+), *([-0-9.]+)\\)")
	for found in marker.search_all(text):
		found_starts.append(Vector2(float(found.get_string(1))+HALF_MAP,float(found.get_string(3))+HALF_MAP))
	return found_starts

## A map's texture paint layer from its folder, or empty when it has none (or it cannot be read).
static func load_paint(map_dir: String) -> PackedByteArray:
	var path := map_dir+"/paint.png"
	if not FileAccess.file_exists(path): return PackedByteArray()
	var image := Image.load_from_file(ProjectSettings.globalize_path(path))
	if image == null or image.get_size() != Vector2i(PIXELS,PIXELS):
		push_error("%s is not a %d x %d paint layer" % [path,PIXELS,PIXELS])
		return PackedByteArray()
	image.convert(Image.FORMAT_RGBA8)
	return image.get_data()

# --- Fields on the cells, with a margin round the map -------------------------------------------------------------

func _kind(fx: int, fz: int) -> int:
	return cells[clampi(fz-MARGIN,0,MAP-1)*MAP+clampi(fx-MARGIN,0,MAP-1)]

# Two-pass chamfer distance, in cells, to the nearest cell that is set in `mask`, written into `d` inside `area`.
# Cells outside `area` are neither read nor written.
func _distance(d: PackedFloat32Array, mask: PackedByteArray, area: Rect2i) -> void:
	const DIAGONAL := 1.41421356
	var x0 := area.position.x
	var z0 := area.position.y
	var x1 := area.end.x
	var z1 := area.end.y
	for z in range(z0,z1):
		for x in range(x0,x1):
			var i := z*FIELD+x
			d[i] = 0.0 if mask[i] == 1 else 100000.0
	for z in range(z0,z1):
		for x in range(x0,x1):
			var i := z*FIELD+x
			var best := d[i]
			if best == 0.0: continue
			if x > x0: best = minf(best,d[i-1]+1.0)
			if z > z0:
				best = minf(best,d[i-FIELD]+1.0)
				if x > x0: best = minf(best,d[i-FIELD-1]+DIAGONAL)
				if x < x1-1: best = minf(best,d[i-FIELD+1]+DIAGONAL)
			d[i] = best
	for z in range(z1-1,z0-1,-1):
		for x in range(x1-1,x0-1,-1):
			var i := z*FIELD+x
			var best := d[i]
			if best == 0.0: continue
			if x < x1-1: best = minf(best,d[i+1]+1.0)
			if z < z1-1:
				best = minf(best,d[i+FIELD]+1.0)
				if x < x1-1: best = minf(best,d[i+FIELD+1]+DIAGONAL)
				if x > x0: best = minf(best,d[i+FIELD-1]+DIAGONAL)
			d[i] = best

# Blurs `field` in place inside `area`, keeping the area's outer ring (and the field's) as it is.
func _smoothed(field: PackedFloat32Array, passes: int, area: Rect2i) -> void:
	for pass_index in range(passes):
		var source := field.duplicate()
		for z in range(maxi(1,area.position.y+1),mini(FIELD-1,area.end.y-1)):
			for x in range(maxi(1,area.position.x+1),mini(FIELD-1,area.end.x-1)):
				var i := z*FIELD+x
				field[i] = (source[i]*4.0+(source[i-1]+source[i+1]+source[i-FIELD]+source[i+FIELD])*2.0+source[i-FIELD-1]+source[i-FIELD+1]+source[i+FIELD-1]+source[i+FIELD+1])/16.0

# Metres inside (above zero) or outside the cells set in `mask`, rounded off, written into `field` inside `area`.
func _signed(field: PackedFloat32Array, mask: PackedByteArray, passes: int, area: Rect2i) -> void:
	var inverse := PackedByteArray()
	inverse.resize(FIELD*FIELD)
	var outside := PackedFloat32Array()
	outside.resize(FIELD*FIELD)
	for z in range(area.position.y,area.end.y):
		for x in range(area.position.x,area.end.x): inverse[z*FIELD+x] = 1-mask[z*FIELD+x]
	_distance(outside,mask,area)
	_distance(field,inverse,area)
	for z in range(area.position.y,area.end.y):
		for x in range(area.position.x,area.end.x):
			var i := z*FIELD+x
			field[i] = clampf(field[i]-outside[i],-40.0,40.0)
	_smoothed(field,passes,area)

# Works out the fields inside `area`, a rectangle of the fields' own cells (the map's, moved by MARGIN).
func _fields(area: Rect2i) -> void:
	var rock := PackedByteArray(); rock.resize(FIELD*FIELD)
	var open := PackedByteArray(); open.resize(FIELD*FIELD)
	var site := PackedByteArray(); site.resize(FIELD*FIELD)
	var forest := PackedByteArray(); forest.resize(FIELD*FIELD)
	var desert := PackedByteArray(); desert.resize(FIELD*FIELD)
	var dry := PackedByteArray(); dry.resize(FIELD*FIELD)
	var x0 := area.position.x
	var z0 := area.position.y
	var x1 := area.end.x
	var z1 := area.end.y
	# Whether each cell lies on the desert's side: known for open ground, and spread from there over rock, coal and
	# mine sites, so no border is drawn where desert meets a mountain's foot.
	var side := PackedInt32Array(); side.resize(FIELD*FIELD)
	var queue := PackedInt32Array()
	for z in range(z0,z1):
		for x in range(x0,x1):
			var i := z*FIELD+x
			var kind := _kind(x,z)
			var inside := x >= MARGIN and z >= MARGIN and x < MARGIN+MAP and z < MARGIN+MAP
			rock[i] = 1 if kind == Kind.MOUNTAIN or kind == Kind.MINE_SITE else 0
			open[i] = 1-rock[i]
			site[i] = 1 if kind == Kind.MINE_SITE and inside else 0
			forest[i] = 1 if kind == Kind.FOREST else 0
			dry[i] = 0 if kind == Kind.WATER else 1
			coal_here[i] = 1.0 if kind == Kind.COAL and inside else 0.0
			site_here[i] = float(site[i])
			wear[i] = 0.0
			track[i] = 0.0
			trample[i] = 0.0
			side[i] = 1 if kind == Kind.DESERT else (0 if kind == Kind.GRASS or kind == Kind.FOREST or kind == Kind.WATER else -1)
			if side[i] >= 0: queue.append(i)
	var head := 0
	while head < queue.size():
		var i := queue[head]
		head += 1
		var x := i%FIELD
		var z := i/FIELD
		for next in [i-1 if x > x0 else -1,i+1 if x < x1-1 else -1,i-FIELD if z > z0 else -1,i+FIELD if z < z1-1 else -1]:
			if next < 0 or side[next] >= 0: continue
			side[next] = side[i]
			queue.append(next)
	for z in range(z0,z1):
		for x in range(x0,x1): desert[z*FIELD+x] = 1 if side[z*FIELD+x] == 1 else 0
	_distance(rock_in,open,area)
	_distance(water_in,dry,area)
	_smoothed(water_in,2,area)
	_distance(rock_out,rock,area)
	_distance(site_far,site,area)
	_signed(desert_side,desert,3,area)
	_signed(forest_side,forest,2,area)
	# Worn ground in front of each mine's mouth, where the carts and the miners go.
	var cells_area := Rect2i(area.position-Vector2i(MARGIN,MARGIN),area.size).intersection(Rect2i(0,0,MAP,MAP))
	for cut in shape.cuts:
		var rect: Rect2 = cut.rect
		var out: Vector2 = cut.out
		var depth: float = rect.size.y if out.x == 0.0 else rect.size.x
		var mouth: Vector2 = rect.get_center()+out*(depth*0.5+3.0)
		for z in range(maxi(int(mouth.y)-9,cells_area.position.y),mini(int(mouth.y)+10,cells_area.end.y)):
			for x in range(maxi(int(mouth.x)-9,cells_area.position.x),mini(int(mouth.x)+10,cells_area.end.x)):
				var i := (z+MARGIN)*FIELD+x+MARGIN
				wear[i] = maxf(wear[i],1.0-smoothstep(2.5,8.0,Vector2(x+0.5,z+0.5).distance_to(mouth)))
	_worn_ground(cells_area)

# Stamps a soft line into a field: full within `core` metres of it, gone by `edge`. Only cells inside `area`.
func _stamp_line(field: PackedFloat32Array, from: Vector2, to: Vector2, core: float, edge: float, strength: float, area: Rect2i) -> void:
	var low := from.min(to)-Vector2(edge,edge)
	var high := from.max(to)+Vector2(edge,edge)
	var along := to-from
	for z in range(maxi(int(low.y),area.position.y),mini(int(high.y)+1,area.end.y)):
		for x in range(maxi(int(low.x),area.position.x),mini(int(high.x)+1,area.end.x)):
			var point := Vector2(x+0.5,z+0.5)
			var t := clampf((point-from).dot(along)/maxf(along.length_squared(),0.001),0.0,1.0)
			var i := (z+MARGIN)*FIELD+x+MARGIN
			field[i] = maxf(field[i],(1.0-smoothstep(core,edge,point.distance_to(from+along*t)))*strength)

# Each start's track to its nearest mine, as [from, to] in cells: only for a mine within 60 m.
func _tracks() -> Array:
	var lines := []
	if shape == null: return lines
	for start in starts:
		var nearest := Vector2.INF
		for cut in shape.cuts:
			var rect: Rect2 = cut.rect
			var out: Vector2 = cut.out
			var mouth: Vector2 = rect.get_center()+out*((rect.size.y if out.x == 0.0 else rect.size.x)*0.5+1.5)
			if mouth.distance_to(start) < nearest.distance_to(start): nearest = mouth
		if nearest.distance_to(start) < 60.0: lines.append([start,nearest])
	return lines

# The ground that use has worn: a track from each start to its nearest mine, and for the starts on the middle line
# a track towards the Crossing with trampled ground at its mouth. The layout already gives each start a pad of bare
# ground to stand on. Only cells inside `area`, which must be inside the map.
func _worn_ground(area: Rect2i) -> void:
	for line in _tracks(): _stamp_line(track,line[0],line[1],1.2,4.0,1.0,area)
	for start in starts:
		if crossing > 0.0 and absf(start.y-HALF_MAP) < 20.0:
			var side := signf(start.x-HALF_MAP)
			var mouth := Vector2(HALF_MAP+side*crossing,HALF_MAP)
			_stamp_line(track,start,mouth+Vector2(side*10.0,0.0),1.2,4.0,0.85,area)
			_stamp_line(trample,mouth+Vector2(side*9.0,-14.0),mouth+Vector2(side*9.0,14.0),3.0,16.0,1.0,area)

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

func _heights(area: Rect2i) -> void:
	for pz in range(area.position.y,area.end.y):
		var z := (pz-HALF)*SPACING+HALF_MAP
		for px in range(area.position.x,area.end.x):
			var x := (px-HALF)*SPACING+HALF_MAP
			var i := pz*PIXELS+px
			shores[i] = -99.0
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

func _paint(area: Rect2i) -> void:
	var w := PackedFloat32Array()
	w.resize(Tex.size())
	var painted := not paint.is_empty()
	for pz in range(area.position.y,area.end.y):
		var z := (pz-HALF)*SPACING+HALF_MAP
		for px in range(area.position.x,area.end.x):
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
			# Textures brushed on in the map editor lie over what is worked out here.
			if painted and paint[i*4+3] > 0:
				var cover := paint[i*4+3]/255.0
				var second := paint[i*4+2]/255.0
				var first_tex := mini(paint[i*4],Tex.size()-1)
				var second_tex := mini(paint[i*4+1],Tex.size()-1)
				_scale(w,1.0-cover)
				w[first_tex] += cover*(1.0-second)
				w[second_tex] += cover*second
				tint = tint.lerp(PAINT_TINT[first_tex].lerp(PAINT_TINT[second_tex],second),cover*PAINT_TINT_SHARE)
				wet *= 1.0-cover
			# The mountains round the map stand back from the field: dimmer the further out they are.
			if beyond > 0.0:
				var grey := tint.dot(Vector3(0.3,0.5,0.2))
				tint = tint.lerp(Vector3(grey*0.96,grey,grey*1.06),smoothstep(0.0,50.0,beyond)*0.55)
			tint *= lerpf(1.0,0.42,smoothstep(0.0,70.0,beyond))
			_write_control(i,w)
			colour[i*4] = _srgb(tint.x*COLOUR_BASE)
			colour[i*4+1] = _srgb(tint.y*COLOUR_BASE)
			colour[i*4+2] = _srgb(tint.z*COLOUR_BASE)
			# Alpha is roughness: half leaves the texture's own, lower is wetter.
			colour[i*4+3] = int(clampf(0.5-wet*0.22,0.0,1.0)*255.0)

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
func _write_control(i: int, w: PackedFloat32Array) -> void:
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

# --- Pixels out ---------------------------------------------------------------------------------------------------

## The height, control and colour maps of a rectangle of pixels, as Terrain3D's images.
func images_of(area: Rect2i) -> Array[Image]:
	var height_bytes := PackedByteArray()
	var control_bytes := PackedByteArray()
	var colour_bytes := PackedByteArray()
	for pz in range(area.position.y,area.end.y):
		var start := pz*PIXELS+area.position.x
		height_bytes.append_array(heights.slice(start,start+area.size.x).to_byte_array())
		control_bytes.append_array(control.slice(start*4,(start+area.size.x)*4))
		colour_bytes.append_array(colour.slice(start*4,(start+area.size.x)*4))
	return [Image.create_from_data(area.size.x,area.size.y,false,Image.FORMAT_RF,height_bytes),
		Image.create_from_data(area.size.x,area.size.y,false,Image.FORMAT_RF,control_bytes),
		Image.create_from_data(area.size.x,area.size.y,false,Image.FORMAT_RGBA8,colour_bytes)]

## Saves the ground as Terrain3D regions in `directory`, with the texture list and the material beside them.
func save(directory: String) -> bool:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(directory))
	var maps := images_of(Rect2i(0,0,PIXELS,PIXELS))
	for rz in range(SPAN):
		for rx in range(SPAN):
			var area := Rect2i(rx*REGION,rz*REGION,REGION,REGION)
			var region := Terrain3DRegion.new()
			region.region_size = REGION
			region.vertex_spacing = SPACING
			region.location = Vector2i(rx-SPAN/2,rz-SPAN/2)
			region.height_map = maps[0].get_region(area)
			region.control_map = maps[1].get_region(area)
			region.color_map = maps[2].get_region(area)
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
