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
## A brush's outline: what counts as inside it.
enum Shape { CIRCLE, SQUARE, DIAMOND }
## The iron a site's mine holds (`site_reserve`), by the tiers Two Lakes uses (docs/TWO_LAKES_MAP.md).
const TIERS: Array[int] = [2250,3500,5000,8000]
const TIER_NAMES: Array[String] = ["Home","Expansion","Pass or gate","Crag"]
const SITE_MINE_SCENE := "res://scenes/gameplay/site_mine.tscn"
## The maps the editor opens: a folder of map data with a Terrain3D ground, the terrain scene that draws it, the
## playable scene that holds its starts and mines, its light, the Crossing setting of its bake (docs/TERRAIN3D.md),
## and the folder its versions are kept in.
const MAPS: Array[Dictionary] = [{
	"name": "Two Lakes", "folder": "res://assets/maps/lakes", "terrain": "res://scenes/maps/lakes_terrain.tscn",
	"skirmish": "res://scenes/maps/lakes_skirmish.tscn", "lighting": "res://scenes/maps/lakes_lighting.tscn",
	"crossing": 70, "versions": "res://assets/maps/lakes/versions"}]
## Strokes kept for undo.
const HISTORY := 100

signal cells_changed(area: Rect2i)
## `area` is in pixels of the ground.
signal paint_changed(area: Rect2i)
signal history_changed
## The mines' iron or the dam channels changed.
signal objects_changed

var map: Dictionary = {}
var cells := PackedByteArray()
var paint := PackedByteArray()
var mirror := Mirror.NONE
## Changed since it was opened or saved.
var modified := false
var undo_stack: Array[Dictionary] = []
var redo_stack: Array[Dictionary] = []
## From the playable scene as saved: {name, cell} for each start, {name, cell, iron} for each mine.
var starts: Array[Dictionary] = []
var mines: Array[Dictionary] = []
## Where a Hydro Dam can be built (`dam_channels` on the terrain scene's Ground), in cells. Saved with the map.
var dam_channels: Array[Rect2i] = []
## The iron each site's mine holds, keyed by the site's north-west cell; -1 for the site's own 7,500. Saving puts a
## mine on every site, with this iron, and takes away mines whose site is gone.
var mine_iron := {}
## The iron of the mine a newly cut site gets.
var new_mine_iron := TIERS[1]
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
	mine_iron.clear()
	for site in site_rects():
		mine_iron[site.position] = new_mine_iron
		for mine in mines: if site.has_point(mine.cell): mine_iron[site.position] = mine.iron
	history_changed.emit()
	objects_changed.emit()
	return ""

## Whether what was saved has not been baked: the layout differs from the cells the game plays on, or the paint was
## saved after the ground was last baked.
func ground_stale() -> bool:
	return cells != FileAccess.get_file_as_bytes(map.folder+"/terrain_cells.bin") or paint_newer()

## Whether the saved paint is newer than the baked ground.
func paint_newer() -> bool:
	var paint_path: String = map.folder+"/paint.png"
	if not FileAccess.file_exists(paint_path): return false
	var baked: int = 0
	for file in DirAccess.get_files_at(map.folder+"/terrain3d"):
		if file.ends_with(".res"): baked = maxi(baked,FileAccess.get_modified_time(map.folder+"/terrain3d/"+file))
	return FileAccess.get_modified_time(paint_path) > baked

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
	_apply_step(step,"before")
	redo_stack.append(step)
	_state = step.from
	modified = _state != _saved_state
	history_changed.emit()

func redo() -> void:
	if not can_redo(): return
	var step: Dictionary = redo_stack.pop_back()
	_apply_step(step,"after")
	undo_stack.append(step)
	_state = step.to
	modified = _state != _saved_state
	history_changed.emit()

# Puts back one side of a step from the history: "before" or "after".
func _apply_step(step: Dictionary, side: String) -> void:
	match step.layer:
		"objects": _restore_objects(step[side])
		"version":
			if step.cells_area.has_area(): _put("cells",step.cells_area,step["cells_"+side])
			if step.paint_area.has_area(): _put("paint",step.paint_area,step["paint_"+side])
			_restore_objects(step[side])
		_: _put(step.layer,step.area,step[side])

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

# The mines' iron and the dam channels, as one value for the history.
func _objects() -> Dictionary:
	return {"mine_iron": mine_iron.duplicate(), "dam_channels": dam_channels.duplicate()}

func _restore_objects(value: Dictionary) -> void:
	mine_iron = value.mine_iron.duplicate()
	dam_channels = value.dam_channels.duplicate()
	objects_changed.emit()

# Records a change to the mines' iron or the dam channels, made since `before` was taken, as one step.
func _record_objects(before: Dictionary) -> void:
	var after := _objects()
	if after == before: return
	_states += 1
	undo_stack.append({"layer": "objects", "from": _state, "to": _states, "before": before, "after": after})
	if undo_stack.size() > HISTORY: undo_stack.pop_front()
	redo_stack.clear()
	_state = _states
	modified = _state != _saved_state
	objects_changed.emit()
	history_changed.emit()

func _touched(area: Rect2i) -> void:
	if not area.has_area(): return
	_stroke_area = _stroke_area.merge(area) if _stroke_area.has_area() else area

# --- Tiles --------------------------------------------------------------------------------------------------------

## How far out a point lies in a brush of radius 1: 1 on its outline.
static func reach(offset: Vector2, shape: int) -> float:
	if shape == Shape.SQUARE: return maxf(absf(offset.x),absf(offset.y))
	if shape == Shape.DIAMOND: return absf(offset.x)+absf(offset.y)
	return offset.length()

## Where the mirror copies a point, in metres from the map's north-west corner, the point itself first.
func mirrored(point: Vector2) -> Array[Vector2]:
	var points: Array[Vector2] = [point]
	if mirror == Mirror.LEFT_RIGHT: points.append(Vector2(SIZE-point.x,point.y))
	elif mirror == Mirror.TURNED: points.append(Vector2(SIZE-point.x,SIZE-point.y))
	return points

## Sets every cell under a brush `radius` metres across from its middle at `centre` (metres from the north-west
## corner) to `kind`. Mine sites are left alone: the Mine site tool places and removes them whole. Returns the
## cells changed.
func brush_tiles(centre: Vector2, radius: float, shape: int, kind: int) -> Rect2i:
	var changed := Rect2i()
	radius = maxf(radius,0.5)
	for at in mirrored(centre):
		var low := Vector2i((at-Vector2(radius,radius)).floor()).maxi(0)
		var high := Vector2i((at+Vector2(radius,radius)).ceil()).mini(SIZE)
		for z in range(low.y,high.y):
			for x in range(low.x,high.x):
				var offset := Vector2(x+0.5,z+0.5)-at
				# A hair over 1 still counts: cells on the outline are in the brush, whatever the rounding.
				if reach(offset/radius,shape) > 1.0001: continue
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
	for placing in blocks: mine_iron[placing[0].position] = new_mine_iron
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
func brush_paint(centre: Vector2, radius: float, shape: int, texture: int, amount: float, hardness: float) -> Rect2i:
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
				var away := reach(offset,shape)
				if away > 1.0: continue
				# Where the mirrored brush overlaps the brush itself (on the mirror's line), the paint goes on once.
				if middle != first:
					var own := (Vector2(px,pz)-first)/reach
					if reach(own,shape) <= 1.0: continue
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

# --- Mines --------------------------------------------------------------------------------------------------------

## The iron of the mine on the site under `cell`: -1 for the site's own 7,500, or -2 where there is no site.
func mine_iron_at(cell: Vector2i) -> int:
	var site := site_rect(cell)
	return int(mine_iron.get(site.position,new_mine_iron)) if site.has_area() else -2

## Sets the iron of the mine on the site under `cell`, and on its mirror. Returns false where there is no site.
func set_mine_iron(cell: Vector2i, iron: int) -> bool:
	if not site_rect(cell).has_area(): return false
	var before := _objects()
	for at in mirrored(Vector2(cell)+Vector2(0.5,0.5)):
		var site := site_rect(Vector2i(at.floor()))
		if site.has_area(): mine_iron[site.position] = iron
	_record_objects(before)
	return true

## What saving does to the playable scene's mines: "mines" holds {site, iron, name} for every site, with "" for a
## mine to add, and "drop" the names of the mines whose site is gone.
func mine_plan() -> Dictionary:
	var keep: Array[Dictionary] = []
	var used := {}
	for site in site_rects():
		var name := ""
		for mine in mines:
			if site.has_point(mine.cell) and not used.has(mine.name):
				name = mine.name
				used[name] = true
				break
		keep.append({"site": site, "iron": int(mine_iron.get(site.position,new_mine_iron)), "name": name})
	var drop: Array[String] = []
	for mine in mines: if not used.has(mine.name): drop.append(mine.name)
	return {"mines": keep, "drop": drop}

# Each site mine in a scene's text: {name, from, to, body}, where from and to bound its whole block.
static func _mine_blocks(text: String) -> Array[Dictionary]:
	var found: Array[Dictionary] = []
	var id := _site_mine_id(text)
	if id.is_empty(): return found
	var block := RegEx.new()
	block.compile("(?m)^\\[node name=\"([^\"]+)\" parent=\"Entities/Buildings\" instance=ExtResource\\(\"%s\"\\)\\]\\n(?:(?!\\[)[^\\n]*\\n)*" % id)
	for match in block.search_all(text):
		found.append({"name": match.get_string(1), "from": match.get_start(), "to": match.get_end(), "body": match.get_string()})
	return found

# The id a scene gives the site mine's scene, or "".
static func _site_mine_id(text: String) -> String:
	var line := RegEx.new()
	line.compile("\\[ext_resource [^\\]]*path=\"%s\"[^\\]]*\\]" % SITE_MINE_SCENE)
	var found := line.search(text)
	if found == null: return ""
	var id := RegEx.new()
	id.compile("id=\"([^\"]+)\"")
	var named := id.search(found.get_string())
	return named.get_string(1) if named != null else ""

## A playable scene's text with its mines as `plan` (mine_plan) has them: mines whose site is gone taken out, every
## kept mine's `site_reserve` set, and a new mine in the middle of each site that had none.
static func with_mines(text: String, plan: Dictionary) -> String:
	var id := _site_mine_id(text)
	if id.is_empty(): return text
	var iron := {}
	for mine in plan.mines: if not mine.name.is_empty(): iron[mine.name] = mine.iron
	var reserve := RegEx.new()
	reserve.compile("(?m)^site_reserve = -?\\d+\\n")
	var blocks := _mine_blocks(text)
	var numbers := RegEx.new()
	numbers.compile("^Mine(\\d+)$")
	var highest := 0
	for block in blocks:
		var number := numbers.search(block.name)
		if number != null: highest = maxi(highest,int(number.get_string(1)))
	var insert_at: int = blocks[-1].to if not blocks.is_empty() else -1
	# From the last block back, so the earlier blocks keep their places in the text.
	for i in range(blocks.size()-1,-1,-1):
		var block: Dictionary = blocks[i]
		var body: String = block.body
		if block.name in plan.drop: body = ""
		elif iron.has(block.name):
			body = reserve.sub(body,"",true)
			if iron[block.name] >= 0: body += "site_reserve = %d\n" % iron[block.name]
		if body != block.body:
			text = text.substr(0,block.from)+body+text.substr(block.to)
			if insert_at >= block.to: insert_at += body.length()-(block.to-block.from)
	var added := ""
	for mine in plan.mines:
		if not mine.name.is_empty(): continue
		highest += 1
		var site: Rect2i = mine.site
		var middle := Vector2(site.position+site.size/2)+Vector2(0.5-SIZE*0.5,0.5-SIZE*0.5)
		added += "[node name=\"Mine%02d\" parent=\"Entities/Buildings\" instance=ExtResource(\"%s\")]\nposition = Vector3(%s,0,%s)\n" % [highest,id,_number(middle.x),_number(middle.y)]
		if mine.iron >= 0: added += "site_reserve = %d\n" % mine.iron
	if added.is_empty(): return text
	if insert_at < 0:
		# No mine yet: before the first unit, or at the end.
		insert_at = text.find("parent=\"Entities/Units\"")
		insert_at = text.rfind("\n[node",insert_at)+1 if insert_at >= 0 else text.length()
	return text.substr(0,insert_at)+added+text.substr(insert_at)

static func _number(value: float) -> String:
	return str(int(value)) if is_equal_approx(value,roundf(value)) else "%.1f" % value

# --- Dam channels -------------------------------------------------------------------------------------------------

## Where the mirror copies a rectangle of cells, or an empty rectangle with no mirror.
func mirrored_rect(rect: Rect2i) -> Rect2i:
	if mirror == Mirror.LEFT_RIGHT: return Rect2i(SIZE-rect.end.x,rect.position.y,rect.size.x,rect.size.y)
	if mirror == Mirror.TURNED: return Rect2i(SIZE-rect.end.x,SIZE-rect.end.y,rect.size.x,rect.size.y)
	return Rect2i()

## Adds a dam channel over `rect` (cells), and its mirror. Returns why it was refused, or "".
func add_channel(rect: Rect2i) -> String:
	rect = rect.intersection(Rect2i(0,0,SIZE,SIZE))
	if rect.size.x < 2 or rect.size.y < 2: return "A dam channel needs to be at least 2 cells each way"
	var adding: Array[Rect2i] = [rect]
	var other := mirrored_rect(rect)
	if other.has_area() and not other.intersects(rect): adding.append(other)
	for channel in adding:
		for existing in dam_channels:
			if existing.intersects(channel): return "That overlaps another dam channel"
	var before := _objects()
	dam_channels.append_array(adding)
	_record_objects(before)
	return ""

## The dam channel over `cell`, as its index, or -1.
func channel_at(cell: Vector2i) -> int:
	for i in range(dam_channels.size()):
		if dam_channels[i].has_point(cell): return i
	return -1

## Takes away the dam channel over `cell`, and its mirror. Returns whether there was one.
func remove_channel(cell: Vector2i) -> bool:
	var index := channel_at(cell)
	if index < 0: return false
	var before := _objects()
	var channel := dam_channels[index]
	dam_channels.remove_at(index)
	var other := dam_channels.find(mirrored_rect(channel))
	if other >= 0: dam_channels.remove_at(other)
	_record_objects(before)
	return true

## A terrain scene's text with `dam_channels` set to `channels`.
static func with_channels(text: String, channels: Array[Rect2i]) -> String:
	var line := RegEx.new()
	line.compile("dam_channels = Array\\[Rect2i\\]\\(\\[[^\\]]*\\]\\)")
	if line.search(text) == null: return text
	var parts := PackedStringArray()
	for channel in channels: parts.append("Rect2i(%d, %d, %d, %d)" % [channel.position.x,channel.position.y,channel.size.x,channel.size.y])
	return line.sub(text,"dam_channels = Array[Rect2i]([%s])" % ", ".join(parts))

# --- Problems -----------------------------------------------------------------------------------------------------

# Starts and mines from the playable scene, and dam channels from the terrain scene, as saved there.
func _read_scenes() -> void:
	starts.clear()
	mines.clear()
	dam_channels.clear()
	var scene := FileAccess.get_file_as_string(map.get("skirmish",""))
	var position := RegEx.new()
	position.compile("position = Vector3\\(([-0-9.]+), *[-0-9.]+, *([-0-9.]+)\\)")
	var reserve := RegEx.new()
	reserve.compile("site_reserve = (-?\\d+)")
	var marker := RegEx.new()
	marker.compile("(?m)^\\[node name=\"([^\"]+)\" type=\"Marker3D\" parent=\"Sites\"\\]\\n(?:(?!\\[)[^\\n]*\\n)*")
	for found in marker.search_all(scene):
		var at := position.search(found.get_string())
		if at != null: starts.append({"name": found.get_string(1), "cell": _cell_at(at)})
	for block in _mine_blocks(scene):
		var at := position.search(block.body)
		var iron := reserve.search(block.body)
		if at != null: mines.append({"name": block.name, "cell": _cell_at(at), "iron": int(iron.get_string(1)) if iron != null else -1})
	var terrain := FileAccess.get_file_as_string(map.get("terrain",""))
	var channels := RegEx.new()
	channels.compile("dam_channels = Array\\[Rect2i\\]\\(\\[([^\\]]*)\\]\\)")
	var list := channels.search(terrain)
	if list != null:
		var rect := RegEx.new()
		rect.compile("Rect2i\\((\\d+), *(\\d+), *(\\d+), *(\\d+)\\)")
		for found in rect.search_all(list.get_string(1)):
			dam_channels.append(Rect2i(int(found.get_string(1)),int(found.get_string(2)),int(found.get_string(3)),int(found.get_string(4))))

static func _cell_at(found: RegExMatch) -> Vector2i:
	return Vector2i(floori(float(found.get_string(1))+SIZE*0.5),floori(float(found.get_string(2))+SIZE*0.5))

## What would stop the map baking, or trip the game: [{text, cell}], the cell to look at.
func problems() -> Array[Dictionary]:
	var found: Array[Dictionary] = []
	var at := RegEx.new()
	at.compile("at (\\d+),(\\d+)")
	for line in MapLayout.mine_site_errors(cells):
		var where := at.search(line)
		found.append({"text": line+". The map can't be baked until it is.", "cell": Vector2i(int(where.get_string(1)),int(where.get_string(2))) if where != null else Vector2i(-1,-1)})
	for site in site_rects():
		if site_facing(site) == Vector2i(0,-1):
			found.append({"text": "Mine site at %d,%d opens to the north. The game looks north, so its door would be hidden behind its rock." % [site.position.x,site.position.y], "cell": site.get_center()})
	for channel in dam_channels:
		for z in range(channel.position.y,channel.end.y):
			var dry := -1
			for x in range(channel.position.x,channel.end.x):
				if kind_at(Vector2i(x,z)) != Kind.WATER: dry = x
			if dry >= 0:
				found.append({"text": "The dam channel at %d,%d is not all water: no dam can be built across it." % [channel.position.x,channel.position.y], "cell": channel.get_center()})
				break
	for start in starts:
		var kind := kind_at(start.cell)
		if kind != Kind.GRASS and kind != Kind.DESERT:
			found.append({"text": "The start %s stands on %s, not open ground." % [start.name,MapLayout.NAMES[kind].to_lower() if kind >= 0 else "nothing"], "cell": start.cell})
	return found

## Each kind's share of the map, as text.
func summary() -> String:
	var counts := MapLayout.counts(cells)
	var parts := PackedStringArray()
	for kind in [Kind.GRASS,Kind.FOREST,Kind.DESERT,Kind.MOUNTAIN,Kind.WATER]:
		parts.append("%s %d%%" % [MapLayout.NAMES[kind],roundi(counts[kind]*100.0/(SIZE*SIZE))])
	parts.append("%d mine sites" % (counts[Kind.MINE_SITE]/(MapLayout.MINE_SITE_SIZE.x*MapLayout.MINE_SITE_SIZE.y)))
	parts.append("%d dam channels" % dam_channels.size())
	return ", ".join(parts)

## What saving will do to the playable scene's mines, as text, or "".
func mine_changes() -> String:
	var plan := mine_plan()
	var added := 0
	for mine in plan.mines: if mine.name.is_empty(): added += 1
	var parts := PackedStringArray()
	if added > 0: parts.append("adds %d mine%s" % [added,"" if added == 1 else "s"])
	if not plan.drop.is_empty(): parts.append("takes away %d mine%s" % [plan.drop.size(),"" if plan.drop.size() == 1 else "s"])
	return "Saving "+" and ".join(parts)+"." if not parts.is_empty() else ""

# --- Saving -------------------------------------------------------------------------------------------------------

## Writes the layout and the paint layer (removing it when there is none) into the map's folder, the mines into the
## playable scene and the dam channels into the terrain scene. The game's own map files come from the layout and
## the paint through a bake (MapBake). Returns what went wrong, or "".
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
	var plan := mine_plan()
	var error := _rewrite(map.get("skirmish",""),func(text: String) -> String: return with_mines(text,plan))
	if error.is_empty(): error = _rewrite(map.get("terrain",""),func(text: String) -> String: return with_channels(text,dam_channels))
	if not error.is_empty(): return error
	_read_scenes()
	_saved_state = _state
	modified = false
	history_changed.emit()
	objects_changed.emit()
	return ""

# Rewrites a scene's text through `change`, writing it only when it changed.
func _rewrite(path: String, change: Callable) -> String:
	if path.is_empty() or not FileAccess.file_exists(path): return ""
	var text := FileAccess.get_file_as_string(path)
	var changed: String = change.call(text)
	if changed == text: return ""
	var file := FileAccess.open(path,FileAccess.WRITE)
	if file == null: return "Could not write %s" % path
	file.store_string(changed)
	file.close()
	return ""

# --- Versions -----------------------------------------------------------------------------------------------------

## A version is a copy of the map as it was in the editor at one moment: its tiles (layout.png), its texture paint
## (paint.png, when it has any), and its mines' iron and dam channels (version.cfg, with the version's name, its note
## and when it was kept). Each version has a folder of its own in the map's versions folder, which Godot does not
## import. Saving a version leaves the map's own files alone; opening one brings it into the editor as one change,
## and Save makes it the map.
const VERSION_FILE := "version.cfg"
## Pixels, along a row, that a version's difference from the map is worked out to.
const DIFFERENCE_STEP := 16

## The folder the map's versions are kept in: its own versions folder unless MAPS names another.
func versions_folder() -> String:
	return str(map.get("versions",str(map.get("folder",""))+"/versions"))

## The map's versions, the newest first: {folder, name, note, saved (Unix time), summary, mine_iron, dam_channels}.
func versions() -> Array[Dictionary]:
	var found: Array[Dictionary] = []
	var root := versions_folder()
	if not DirAccess.dir_exists_absolute(root): return found
	for entry in DirAccess.get_directories_at(root):
		var version := read_version(root+"/"+entry)
		if not version.is_empty(): found.append(version)
	found.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		return a.saved > b.saved if a.saved != b.saved else a.name.naturalnocasecmp_to(b.name) < 0)
	return found

## The version in `folder`, as versions() lists it, or {} if the folder holds none.
static func read_version(folder: String) -> Dictionary:
	var config := ConfigFile.new()
	if config.load(folder+"/"+VERSION_FILE) != OK or not FileAccess.file_exists(folder+"/layout.png"): return {}
	var iron := {}
	var saved_iron = config.get_value("map","mine_iron",{})
	if saved_iron is Dictionary:
		for site in saved_iron: if site is Vector2i: iron[site] = int(saved_iron[site])
	var channels: Array[Rect2i] = []
	var saved_channels = config.get_value("map","dam_channels",[])
	if saved_channels is Array:
		for channel in saved_channels: if channel is Rect2i: channels.append(channel)
	return {"folder": folder, "name": str(config.get_value("version","name",folder.get_file())),
		"note": str(config.get_value("version","note","")), "saved": int(config.get_value("version","saved",0)),
		"summary": str(config.get_value("version","summary","")), "mine_iron": iron, "dam_channels": channels}

## The version called `title`, whatever its letters' case, or {}.
func version_named(title: String) -> Dictionary:
	var wanted := title.strip_edges().to_lower()
	for version in versions(): if version.name.strip_edges().to_lower() == wanted: return version
	return {}

## Keeps a copy of the map as it is in the editor now, saved or not, as the version called `title`, in place of the
## version of that name if there is one. Returns what went wrong, or "".
func save_version(title: String, note := "") -> String:
	title = title.strip_edges()
	if title.is_empty(): return "A version needs a name"
	var root := versions_folder()
	var folder: String = version_named(title).get("folder","")
	if folder.is_empty():
		var base := _folder_name(title)
		folder = root+"/"+base
		var n := 2
		while DirAccess.dir_exists_absolute(folder):
			folder = "%s/%s_%d" % [root,base,n]
			n += 1
	if DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(folder)) != OK: return "Could not make %s" % folder
	# Before any picture is written: Godot leaves the versions alone, as files the editor reads, not assets.
	if not FileAccess.file_exists(root+"/.gdignore"):
		var ignore := FileAccess.open(root+"/.gdignore",FileAccess.WRITE)
		if ignore == null: return "Could not write %s/.gdignore" % root
		ignore.close()
	if MapLayout.save_indexed_png(cells,folder+"/layout.png") != OK: return "Could not write %s/layout.png" % folder
	var paint_path := ProjectSettings.globalize_path(folder+"/paint.png")
	if has_paint():
		if Image.create_from_data(PIXELS,PIXELS,false,Image.FORMAT_RGBA8,paint).save_png(paint_path) != OK:
			return "Could not write %s/paint.png" % folder
	elif FileAccess.file_exists(folder+"/paint.png"):
		DirAccess.remove_absolute(paint_path)
	var iron := {}
	for site in site_rects(): iron[site.position] = int(mine_iron.get(site.position,new_mine_iron))
	var config := ConfigFile.new()
	config.set_value("version","name",title)
	config.set_value("version","note",note.strip_edges())
	config.set_value("version","saved",int(Time.get_unix_time_from_system()))
	config.set_value("version","summary",summary())
	config.set_value("map","name",str(map.get("name","")))
	config.set_value("map","mine_iron",iron)
	config.set_value("map","dam_channels",dam_channels.duplicate())
	if config.save(folder+"/"+VERSION_FILE) != OK: return "Could not write %s/%s" % [folder,VERSION_FILE]
	return ""

## Brings the version in `folder` into the editor in place of what is there (its tiles, its paint, its mines' iron
## and its dam channels) as one change, which Undo takes back. The map's own files change only when it is saved.
## Returns what went wrong, or "".
func open_version(folder: String) -> String:
	var version := read_version(folder)
	if version.is_empty(): return "%s holds no version" % folder
	var layout: Dictionary = MapLayout.read(folder+"/layout.png")
	if not layout.errors.is_empty(): return "%s/layout.png: %s" % [folder,layout.errors[0]]
	if layout.cells.size() != SIZE*SIZE: return "%s/layout.png is not a %d x %d layout" % [folder,SIZE,SIZE]
	var new_paint := PackedByteArray()
	if FileAccess.file_exists(folder+"/paint.png"):
		new_paint = Baker.load_paint(folder)
		if new_paint.is_empty(): return "%s/paint.png is not a %d x %d paint layer" % [folder,PIXELS,PIXELS]
	else:
		new_paint.resize(PIXELS*PIXELS*4)
	end_stroke()
	var step := {"layer": "version", "cells_area": _difference(cells,layout.cells,SIZE,1),
		"paint_area": _difference(paint,new_paint,PIXELS,4), "before": _objects(),
		"after": {"mine_iron": version.mine_iron, "dam_channels": version.dam_channels}}
	if not step.cells_area.has_area() and not step.paint_area.has_area() and step.after == step.before: return ""
	if step.cells_area.has_area():
		step.cells_before = _cut("cells",cells,step.cells_area)
		step.cells_after = _cut("cells",layout.cells,step.cells_area)
	if step.paint_area.has_area():
		step.paint_before = _cut("paint",paint,step.paint_area)
		step.paint_after = _cut("paint",new_paint,step.paint_area)
	_states += 1
	step.from = _state
	step.to = _states
	_apply_step(step,"after")
	undo_stack.append(step)
	if undo_stack.size() > HISTORY: undo_stack.pop_front()
	redo_stack.clear()
	_state = _states
	modified = _state != _saved_state
	history_changed.emit()
	return ""

## Deletes the version in `folder`: the files in it, then the folder. Returns what went wrong, or "".
func delete_version(folder: String) -> String:
	if not folder.begins_with(versions_folder()+"/") or read_version(folder).is_empty():
		return "%s is not one of %s's versions" % [folder,map.get("name","the map")]
	var listing := DirAccess.open(folder)
	if listing == null: return "Could not read %s" % folder
	listing.include_hidden = true
	for file in listing.get_files():
		if DirAccess.remove_absolute(ProjectSettings.globalize_path(folder+"/"+file)) != OK: return "Could not delete %s/%s" % [folder,file]
	if DirAccess.remove_absolute(ProjectSettings.globalize_path(folder)) != OK: return "Could not delete %s" % folder
	return ""

# A folder name for a version's title: its letters and digits, with _ for the rest, and never one Windows refuses.
static func _folder_name(title: String) -> String:
	var name := ""
	for letter in title.to_lower():
		name += letter if (letter >= "a" and letter <= "z") or (letter >= "0" and letter <= "9") else "_"
	while name.contains("__"): name = name.replace("__","_")
	name = name.lstrip("_").left(40).rstrip("_")
	if name.is_empty(): return "version"
	var reserved := RegEx.new()
	reserved.compile("^(con|prn|aux|nul|com\\d|lpt\\d)$")
	return "version_"+name if reserved.search(name) != null else name

# The part of the map where two copies of the cells or the paint differ: the rows that differ, from the first to
# the last DIFFERENCE_STEP pixels along them that do. `depth` is the bytes in a pixel.
static func _difference(a: PackedByteArray, b: PackedByteArray, width: int, depth: int) -> Rect2i:
	var row := width*depth
	var steps := ceili(width/float(DIFFERENCE_STEP))
	var found := Rect2i()
	for y in range(a.size()/row):
		var start := y*row
		if a.slice(start,start+row) == b.slice(start,start+row): continue
		var first := 0
		while _same_part(a,b,start,first,width,depth): first += 1
		var last := steps-1
		while _same_part(a,b,start,last,width,depth): last -= 1
		var x := first*DIFFERENCE_STEP
		var part := Rect2i(x,y,mini((last+1)*DIFFERENCE_STEP,width)-x,1)
		found = found.merge(part) if found.has_area() else part
	return found

static func _same_part(a: PackedByteArray, b: PackedByteArray, start: int, step: int, width: int, depth: int) -> bool:
	var from := start+step*DIFFERENCE_STEP*depth
	var to := start+mini((step+1)*DIFFERENCE_STEP,width)*depth
	return a.slice(from,to) == b.slice(from,to)
