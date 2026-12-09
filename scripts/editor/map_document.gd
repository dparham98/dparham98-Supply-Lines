extends RefCounted
## One map open in the map editor (docs/MAP_EDITOR.md): its cells (the layout the game's map files are built from)
## and its texture paint layer, the brushes that change them, undo and redo, the problems a bake would refuse or the
## game would trip on, and saving. Cells are the map's 1 m terrain categories (MapLayout); the paint layer holds four
## bytes for each pixel of the Terrain3D ground (Terrain3DBaker.paint).
const MapLayout := preload("res://scripts/tools/map_layout.gd")
const Baker := preload("res://scripts/tools/terrain3d_baker.gd")
const SIZE := 500
const PIXELS := Baker.PIXELS
enum Kind { GRASS, WATER, DESERT, FOREST, MOUNTAIN, ORE, COAL, MINE_SITE }
## Brushes copy what they do to the other side of the map: left to right (as Two Lakes is drawn) or turned about
## its middle.
enum Mirror { NONE, LEFT_RIGHT, TURNED }
## The maps the editor opens: a folder of map data with a Terrain3D ground, the terrain scene that draws it, the
## playable scene that holds its starts and mines, its light, and the Crossing setting of its bake (docs/TERRAIN3D.md).
const MAPS: Array[Dictionary] = [{
	"name": "Two Lakes", "folder": "res://assets/maps/lakes", "terrain": "res://scenes/maps/lakes_terrain.tscn",
	"skirmish": "res://scenes/maps/lakes_skirmish.tscn", "lighting": "res://scenes/maps/lakes_lighting.tscn",
	"crossing": 70}]
## Strokes kept for undo.
const HISTORY := 100

signal cells_changed(area: Rect2i)
## `area` is in pixels of the ground.
signal paint_changed(area: Rect2i)
signal history_changed

var map: Dictionary = {}
var cells := PackedByteArray()
var paint := PackedByteArray()
var mirror := Mirror.NONE
## Changed since it was opened or saved.
var modified := false
var undo_stack: Array[Dictionary] = []
var redo_stack: Array[Dictionary] = []
## From the playable scene: {name, cell} for each start and each mine, and the terrain scene's dam channels.
var starts: Array[Dictionary] = []
var mines: Array[Dictionary] = []
var dam_channels: Array[Rect2i] = []
var _stroke := ""
var _stroke_before := PackedByteArray()
var _stroke_area := Rect2i()
# Every state the history can reach has a number: `modified` is whether the current one is not the saved one.
var _state := 0
var _saved_state := 0
var _states := 0

## Opens a map from MAPS. Returns what went wrong, or "".
func open(entry: Dictionary) -> String:
	var folder: String = entry.folder
	var loaded := PackedByteArray()
	if FileAccess.file_exists(folder+"/layout.png"):
		var layout: Dictionary = MapLayout.read(folder+"/layout.png")
		if not layout.errors.is_empty(): return "%s/layout.png: %s" % [folder,layout.errors[0]]
		loaded = layout.cells
	else:
		loaded = FileAccess.get_file_as_bytes(folder+"/terrain_cells.bin")
	if loaded.size() != SIZE*SIZE: return "%s has no layout to edit" % folder
	map = entry
	cells = loaded
	paint = Baker.load_paint(folder)
	if paint.is_empty():
		paint.resize(PIXELS*PIXELS*4)
	undo_stack.clear()
	redo_stack.clear()
	_state = 0
	_saved_state = 0
	_states = 0
	modified = false
	_read_scenes()
	history_changed.emit()
	return ""

## Whether the layout differs from the cells the game plays on and the ground was baked from: saved but not baked.
func ground_stale() -> bool:
	return cells != FileAccess.get_file_as_bytes(map.folder+"/terrain_cells.bin")

func kind_at(cell: Vector2i) -> int:
	return int(cells[cell.y*SIZE+cell.x]) if Rect2i(0,0,SIZE,SIZE).has_point(cell) else -1

## The paint at a pixel: [first texture, second texture, share of the second, paint in all], or [] for none.
func paint_at(pixel: Vector2i) -> Array:
	if not Rect2i(0,0,PIXELS,PIXELS).has_point(pixel): return []
	var i := (pixel.y*PIXELS+pixel.x)*4
	if paint[i+3] == 0: return []
	return [paint[i],paint[i+1],paint[i+2]/255.0,paint[i+3]/255.0]

## Whether any paint lies on the ground.
func has_paint() -> bool:
	return paint.count(0) != paint.size()

# --- Strokes and history ------------------------------------------------------------------------------------------

## A stroke is one press of the mouse: everything it changes is undone together. `layer` is "cells" or "paint".
func begin_stroke(layer: String) -> void:
	if not _stroke.is_empty(): end_stroke()
	_stroke = layer
	_stroke_before = (cells if layer == "cells" else paint).duplicate()
	_stroke_area = Rect2i()

func end_stroke() -> void:
	if _stroke.is_empty(): return
	if _stroke_area.has_area():
		var current := cells if _stroke == "cells" else paint
		_states += 1
		undo_stack.append({"layer": _stroke, "area": _stroke_area, "from": _state, "to": _states,
			"before": _cut(_stroke,_stroke_before,_stroke_area), "after": _cut(_stroke,current,_stroke_area)})
		if undo_stack.size() > HISTORY: undo_stack.pop_front()
		redo_stack.clear()
		_state = _states
		modified = _state != _saved_state
	_stroke = ""
	_stroke_before = PackedByteArray()
	history_changed.emit()

func can_undo() -> bool: return not undo_stack.is_empty() and _stroke.is_empty()
func can_redo() -> bool: return not redo_stack.is_empty() and _stroke.is_empty()

func undo() -> void:
	if not can_undo(): return
	var step: Dictionary = undo_stack.pop_back()
	_put(step.layer,step.area,step.before)
	redo_stack.append(step)
	_state = step.from
	modified = _state != _saved_state
	history_changed.emit()

func redo() -> void:
	if not can_redo(): return
	var step: Dictionary = redo_stack.pop_back()
	_put(step.layer,step.area,step.after)
	undo_stack.append(step)
	_state = step.to
	modified = _state != _saved_state
	history_changed.emit()

func _image(layer: String, data: PackedByteArray) -> Image:
	return Image.create_from_data(SIZE,SIZE,false,Image.FORMAT_L8,data) if layer == "cells" else Image.create_from_data(PIXELS,PIXELS,false,Image.FORMAT_RGBA8,data)

func _cut(layer: String, data: PackedByteArray, area: Rect2i) -> PackedByteArray:
	return _image(layer,data).get_region(area).get_data()

func _put(layer: String, area: Rect2i, data: PackedByteArray) -> void:
	var whole := _image(layer,cells if layer == "cells" else paint)
	whole.blit_rect(Image.create_from_data(area.size.x,area.size.y,false,whole.get_format(),data),Rect2i(Vector2i.ZERO,area.size),area.position)
	if layer == "cells":
		cells = whole.get_data()
		cells_changed.emit(area)
	else:
		paint = whole.get_data()
		paint_changed.emit(area)

func _touched(area: Rect2i) -> void:
	if not area.has_area(): return
	_stroke_area = _stroke_area.merge(area) if _stroke_area.has_area() else area

# --- Tiles --------------------------------------------------------------------------------------------------------

## Where the mirror copies a point, in metres from the map's north-west corner, the point itself first.
func mirrored(point: Vector2) -> Array[Vector2]:
	var points: Array[Vector2] = [point]
	if mirror == Mirror.LEFT_RIGHT: points.append(Vector2(SIZE-point.x,point.y))
	elif mirror == Mirror.TURNED: points.append(Vector2(SIZE-point.x,SIZE-point.y))
	return points

## Sets every cell under a brush `radius` metres across from its middle at `centre` (metres from the north-west
## corner) to `kind`. Mine sites are left alone: the Mine site tool places and removes them whole. Returns the
## cells changed.
func brush_tiles(centre: Vector2, radius: float, square: bool, kind: int) -> Rect2i:
	var changed := Rect2i()
	radius = maxf(radius,0.5)
	for at in mirrored(centre):
		var low := Vector2i((at-Vector2(radius,radius)).floor()).maxi(0)
		var high := Vector2i((at+Vector2(radius,radius)).ceil()).mini(SIZE)
		for z in range(low.y,high.y):
			for x in range(low.x,high.x):
				var offset := Vector2(x+0.5,z+0.5)-at
				if (maxf(absf(offset.x),absf(offset.y)) if square else offset.length()) > radius: continue
				var i := z*SIZE+x
				if cells[i] == kind or cells[i] == Kind.MINE_SITE: continue
				cells[i] = kind
				var cell := Rect2i(x,z,1,1)
				changed = changed.merge(cell) if changed.has_area() else cell
	_touched(changed)
	if changed.has_area(): cells_changed.emit(changed)
	return changed

## Fills a connected patch of one kind of ground with another, like a paint bucket, from `cell`. Mine sites are
## never filled. Returns the cells changed.
func fill_tiles(cell: Vector2i, kind: int) -> Rect2i:
	var changed := Rect2i()
	for at in mirrored(Vector2(cell)+Vector2(0.5,0.5)):
		var start := Vector2i(at.floor())
		var from := kind_at(start)
		if from < 0 or from == kind or from == Kind.MINE_SITE: continue
		var queue: Array[int] = [start.y*SIZE+start.x]
		cells[queue[0]] = kind
		var low := start
		var high := start
		var head := 0
		while head < queue.size():
			var i := queue[head]; head += 1
			var x := i%SIZE
			var z := i/SIZE
			low = Vector2i(mini(low.x,x),mini(low.y,z))
			high = Vector2i(maxi(high.x,x),maxi(high.y,z))
			for next in [i-1 if x > 0 else -1,i+1 if x < SIZE-1 else -1,i-SIZE,i+SIZE]:
				if next < 0 or next >= SIZE*SIZE or cells[next] != from: continue
				cells[next] = kind
				queue.append(next)
		var area := Rect2i(low,high-low+Vector2i.ONE)
		changed = changed.merge(area) if changed.has_area() else area
	_touched(changed)
	if changed.has_area(): cells_changed.emit(changed)
	return changed

## The block a mine site takes when it is set down with its middle at `cell`, looking out `facing`.
static func site_block(cell: Vector2i, facing: Vector2i) -> Rect2i:
	var size := MapLayout.MINE_SITE_SIZE if facing.x == 0 else Vector2i(MapLayout.MINE_SITE_SIZE.y,MapLayout.MINE_SITE_SIZE.x)
	return Rect2i(cell-size/2,size)

## Cuts a mine site into the ground with its middle at `cell`, looking out `facing` (one step north, south, east or
## west): the 4 x 3 site, rock two cells thick round its back and sides, and two rows of open ground across its
## mouth (docs/MINE_SITES.md), so it is sound wherever it goes. Refused if it would leave the map, overlap a site or
## spoil one. Returns why it was refused, or "".
func place_site(cell: Vector2i, facing: Vector2i) -> String:
	var block := site_block(cell,facing)
	var blocks: Array = [[block,facing]]
	if mirror != Mirror.NONE:
		var other := Rect2i(SIZE-block.end.x,block.position.y,block.size.x,block.size.y)
		var other_facing := Vector2i(-facing.x,facing.y)
		if mirror == Mirror.TURNED:
			other = Rect2i(SIZE-block.end.x,SIZE-block.end.y,block.size.x,block.size.y)
			other_facing = -facing
		if not other.grow(3).intersects(block.grow(3)): blocks.append([other,other_facing])
	var before := cells.duplicate()
	var errors_before := MapLayout.mine_site_errors(cells).size()
	var changed := Rect2i()
	for placing in blocks:
		var refused := _cut_site(placing[0],placing[1])
		if not refused.is_empty():
			cells = before
			return refused
		var area: Rect2i = placing[0].grow(3).intersection(Rect2i(0,0,SIZE,SIZE))
		changed = changed.merge(area) if changed.has_area() else area
	if MapLayout.mine_site_errors(cells).size() > errors_before:
		cells = before
		return "That would spoil a mine site beside it"
	_touched(changed)
	cells_changed.emit(changed)
	return ""

func _cut_site(block: Rect2i, facing: Vector2i) -> String:
	# Cells along the site's width (u) and depth (v), from its back corner; v = 0 is the back row.
	var across := Vector2i(absi(facing.y),absi(facing.x))
	var width := block.size.x if facing.x == 0 else block.size.y
	var depth := block.size.y if facing.x == 0 else block.size.x
	var back := block.position
	if facing.y < 0: back.y = block.end.y-1
	if facing.x < 0: back.x = block.end.x-1
	var plan := {}
	for v in range(-2,depth+MapLayout.MINE_FRONT_DEPTH):
		for u in range(-2,width+2):
			var cell := back+across*u+facing*v
			if v >= 0 and v < depth and u >= 0 and u < width: plan[cell] = Kind.MINE_SITE
			elif v < depth: plan[cell] = Kind.MOUNTAIN
			elif u >= 0 and u < width: plan[cell] = -1
	for cell: Vector2i in plan:
		var kind := kind_at(cell)
		if kind < 0: return "Too near the edge of the map"
		if kind == Kind.MINE_SITE: return "Another mine site is in the way"
	var open_kind := _open_kind_near(block.get_center())
	for cell: Vector2i in plan:
		var kind: int = plan[cell]
		if kind < 0:
			if kind_at(cell) != Kind.GRASS and kind_at(cell) != Kind.DESERT: cells[cell.y*SIZE+cell.x] = open_kind
		else: cells[cell.y*SIZE+cell.x] = kind
	return ""

# Grass or desert, whichever there is more of round a point.
func _open_kind_near(point: Vector2i) -> int:
	var grass := 0
	var desert := 0
	for z in range(maxi(point.y-6,0),mini(point.y+7,SIZE)):
		for x in range(maxi(point.x-6,0),mini(point.x+7,SIZE)):
			if cells[z*SIZE+x] == Kind.GRASS: grass += 1
			elif cells[z*SIZE+x] == Kind.DESERT: desert += 1
	return Kind.DESERT if desert > grass else Kind.GRASS

## The whole mine site a cell belongs to, or an empty rectangle.
func site_rect(cell: Vector2i) -> Rect2i:
	if kind_at(cell) != Kind.MINE_SITE: return Rect2i()
	var seen := {cell: true}
	var queue: Array[Vector2i] = [cell]
	var low := cell
	var high := cell
	while not queue.is_empty():
		var at: Vector2i = queue.pop_back()
		low = low.min(at)
		high = high.max(at)
		for step in [Vector2i.LEFT,Vector2i.RIGHT,Vector2i.UP,Vector2i.DOWN]:
			var next: Vector2i = at+step
			if kind_at(next) == Kind.MINE_SITE and not seen.has(next):
				seen[next] = true
				queue.append(next)
	return Rect2i(low,high-low+Vector2i.ONE)

## Fills the mine site under `cell` (and its mirror) back in with rock. Returns the cells changed.
func remove_site(cell: Vector2i) -> Rect2i:
	var changed := Rect2i()
	for at in mirrored(Vector2(cell)+Vector2(0.5,0.5)):
		var site := site_rect(Vector2i(at.floor()))
		if not site.has_area(): continue
		for z in range(site.position.y,site.end.y):
			for x in range(site.position.x,site.end.x):
				if cells[z*SIZE+x] == Kind.MINE_SITE: cells[z*SIZE+x] = Kind.MOUNTAIN
		changed = changed.merge(site) if changed.has_area() else site
	_touched(changed)
	if changed.has_area(): cells_changed.emit(changed)
	return changed

## Every mine site, as the rectangle it takes.
func site_rects() -> Array[Rect2i]:
	var found: Array[Rect2i] = []
	var seen := {}
	var at := cells.find(Kind.MINE_SITE)
	while at >= 0:
		var cell := Vector2i(at%SIZE,at/SIZE)
		if not seen.has(cell):
			var site := site_rect(cell)
			found.append(site)
			for z in range(site.position.y,site.end.y):
				for x in range(site.position.x,site.end.x): seen[Vector2i(x,z)] = true
		at = cells.find(Kind.MINE_SITE,at+1)
	return found

## The way a mine site looks out: its open side, with rock behind and beside it. Zero for a site that is not sound.
func site_facing(site: Rect2i) -> Vector2i:
	for way in [Vector2i(0,1),Vector2i(-1,0),Vector2i(1,0),Vector2i(0,-1)]:
		if MapLayout.site_walled(cells,site.position,site.size,way): return way
	return Vector2i.ZERO

# --- Texture paint ------------------------------------------------------------------------------------------------

## The pixel of the ground at a point, in metres from the map's north-west corner, as a fraction.
static func pixel_at(point: Vector2) -> Vector2:
	return point*2.0+Vector2(Baker.MAP_PIXEL,Baker.MAP_PIXEL)

## Brushes texture `texture` (a Terrain3DBaker.Tex) onto the ground, or wipes the paint off with -1, under a brush
## `radius` metres across from its middle at `centre`. `amount` is how much one dab lays down at the middle, and the
## brush is full strength out to `hardness` of its radius, fading to nothing at its edge. Returns the pixels changed.
func brush_paint(centre: Vector2, radius: float, square: bool, texture: int, amount: float, hardness: float) -> Rect2i:
	var changed := Rect2i()
	var reach := maxf(radius,0.5)*2.0
	var first := pixel_at(centre)
	for at in mirrored(centre):
		var middle := pixel_at(at)
		var low := Vector2i((middle-Vector2(reach,reach)).floor()).maxi(0)
		var high := Vector2i((middle+Vector2(reach,reach)).ceil()+Vector2.ONE).mini(PIXELS)
		var touched := false
		for pz in range(low.y,high.y):
			for px in range(low.x,high.x):
				var offset := (Vector2(px,pz)-middle)/reach
				var away := maxf(absf(offset.x),absf(offset.y)) if square else offset.length()
				if away > 1.0: continue
				# Where the mirrored brush overlaps the brush itself (on the mirror's line), the paint goes on once.
				if middle != first:
					var own := (Vector2(px,pz)-first)/reach
					if (maxf(absf(own.x),absf(own.y)) if square else own.length()) <= 1.0: continue
				var strength := amount*(1.0-smoothstep(hardness,1.0,away) if hardness < 1.0 else 1.0)
				if strength <= 0.0: continue
				if _mix((pz*PIXELS+px)*4,texture,strength): touched = true
		if touched:
			var area := Rect2i(low,high-low)
			changed = changed.merge(area) if changed.has_area() else area
	_touched(changed)
	if changed.has_area(): paint_changed.emit(changed)
	return changed

# Lays `strength` of a texture over the paint at byte `i`, or wipes that much off with -1. The paint holds two
# textures: a third pushes out the weaker. Returns whether anything changed.
func _mix(i: int, texture: int, strength: float) -> bool:
	var cover := paint[i+3]/255.0
	var a := int(paint[i])
	var b := int(paint[i+1])
	var share := paint[i+2]/255.0
	var wa := cover*(1.0-share)*(1.0-strength)
	var wb := cover*share*(1.0-strength)
	if cover == 0.0 or wb == 0.0:
		b = a
		wb = 0.0
	if cover == 0.0: wa = 0.0
	if texture >= 0:
		if cover > 0.0 and texture == a: wa += strength
		elif wb > 0.0 and texture == b: wb += strength
		elif wa == 0.0:
			a = texture
			wa = strength
		elif wb == 0.0:
			b = texture
			wb = strength
		elif strength > minf(wa,wb):
			if wa < wb:
				a = b
				wa = wb
			b = texture
			wb = strength
	if wb > wa:
		var swap := a; a = b; b = swap
		var weight := wa; wa = wb; wb = weight
	var total := minf(wa+wb,1.0)
	var bytes := PackedByteArray([0,0,0,0])
	var covered := roundi(total*255.0)
	if covered > 0:
		bytes = PackedByteArray([a,b if wb > 0.0 else a,roundi(wb/(wa+wb)*255.0),covered])
	if bytes[0] == paint[i] and bytes[1] == paint[i+1] and bytes[2] == paint[i+2] and bytes[3] == paint[i+3]: return false
	for k in 4: paint[i+k] = bytes[k]
	return true

# --- Problems -----------------------------------------------------------------------------------------------------

# Starts and mines from the playable scene, and dam channels from the terrain scene, as saved there.
func _read_scenes() -> void:
	starts.clear()
	mines.clear()
	dam_channels.clear()
	var scene := FileAccess.get_file_as_string(map.get("skirmish",""))
	var node := RegEx.new()
	node.compile("\\[node name=\"([^\"]+)\" (type=\"Marker3D\" parent=\"Sites\"|parent=\"Entities/Buildings\" instance=ExtResource\\(\"site_mine\"\\))\\][^\\[]*?position = Vector3\\(([-0-9.]+), *[-0-9.]+, *([-0-9.]+)\\)")
	for found in node.search_all(scene):
		var cell := Vector2i(floori(float(found.get_string(3))+SIZE*0.5),floori(float(found.get_string(4))+SIZE*0.5))
		var entry := {"name": found.get_string(1), "cell": cell}
		if found.get_string(2).begins_with("type"): starts.append(entry)
		else: mines.append(entry)
	var terrain := FileAccess.get_file_as_string(map.get("terrain",""))
	var channels := RegEx.new()
	channels.compile("dam_channels = Array\\[Rect2i\\]\\(\\[([^\\]]*)\\]\\)")
	var list := channels.search(terrain)
	if list != null:
		var rect := RegEx.new()
		rect.compile("Rect2i\\((\\d+), *(\\d+), *(\\d+), *(\\d+)\\)")
		for found in rect.search_all(list.get_string(1)):
			dam_channels.append(Rect2i(int(found.get_string(1)),int(found.get_string(2)),int(found.get_string(3)),int(found.get_string(4))))

## What would stop the map baking, or trip the game: [{text, cell}], the cell to look at.
func problems() -> Array[Dictionary]:
	var found: Array[Dictionary] = []
	var at := RegEx.new()
	at.compile("at (\\d+),(\\d+)")
	for line in MapLayout.mine_site_errors(cells):
		var where := at.search(line)
		found.append({"text": line+". The map can't be baked until it is.", "cell": Vector2i(int(where.get_string(1)),int(where.get_string(2))) if where != null else Vector2i(-1,-1)})
	for mine in mines:
		if kind_at(mine.cell) != Kind.MINE_SITE:
			found.append({"text": "%s in the playable scene no longer stands on a mine site: the game would drop it. Put a site back, or move the mine." % mine.name, "cell": mine.cell})
	for site in site_rects():
		var held := false
		for mine in mines: held = held or site.has_point(mine.cell)
		if not held: found.append({"text": "Mine site at %d,%d has no mine in the playable scene. Mines can't be built, so add one there." % [site.position.x,site.position.y], "cell": site.get_center()})
		if site_facing(site) == Vector2i(0,-1):
			found.append({"text": "Mine site at %d,%d opens to the north. The game looks north, so its door would be hidden behind its rock." % [site.position.x,site.position.y], "cell": site.get_center()})
	for channel in dam_channels:
		for z in range(channel.position.y,channel.end.y):
			var dry := -1
			for x in range(channel.position.x,channel.end.x):
				if kind_at(Vector2i(x,z)) != Kind.WATER: dry = x
			if dry >= 0:
				found.append({"text": "The dam channel at %d,%d is no longer all water: no dam can be built across it." % [channel.position.x,channel.position.y], "cell": channel.get_center()})
				break
	for start in starts:
		var kind := kind_at(start.cell)
		if kind != Kind.GRASS and kind != Kind.DESERT:
			found.append({"text": "The start %s stands on %s, not open ground." % [start.name,MapLayout.NAMES[kind] if kind >= 0 else "nothing"], "cell": start.cell})
	return found

## Each kind's share of the map, as text.
func summary() -> String:
	var counts := MapLayout.counts(cells)
	var parts := PackedStringArray()
	for kind in [Kind.GRASS,Kind.FOREST,Kind.DESERT,Kind.MOUNTAIN,Kind.WATER]:
		parts.append("%s %d%%" % [MapLayout.NAMES[kind],roundi(counts[kind]*100.0/(SIZE*SIZE))])
	parts.append("%d mine sites" % (counts[Kind.MINE_SITE]/(MapLayout.MINE_SITE_SIZE.x*MapLayout.MINE_SITE_SIZE.y)))
	return ", ".join(parts)

# --- Saving -------------------------------------------------------------------------------------------------------

## Writes the layout, and the paint layer when there is paint (removing it when there is none). The game's own map
## files come from these through a bake (MapBake). Returns what went wrong, or "".
func save() -> String:
	var folder: String = map.folder
	if MapLayout.save_indexed_png(cells,folder+"/layout.png") != OK: return "Could not write %s/layout.png" % folder
	var paint_path := ProjectSettings.globalize_path(folder+"/paint.png")
	if has_paint():
		if Image.create_from_data(PIXELS,PIXELS,false,Image.FORMAT_RGBA8,paint).save_png(paint_path) != OK:
			return "Could not write %s/paint.png" % folder
		# The paint is read by the bake as it is; Godot is told not to import it as a texture.
		if not FileAccess.file_exists(folder+"/paint.png.import"):
			var settings := FileAccess.open(folder+"/paint.png.import",FileAccess.WRITE)
			if settings != null: settings.store_string("[remap]\n\nimporter=\"skip\"\n")
	elif FileAccess.file_exists(folder+"/paint.png"):
		DirAccess.remove_absolute(paint_path)
		DirAccess.remove_absolute(paint_path+".import")
	_saved_state = _state
	modified = false
	history_changed.emit()
	return ""
