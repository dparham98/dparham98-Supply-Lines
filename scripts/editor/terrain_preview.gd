extends Node
## The map editor's live ground (docs/MAP_EDITOR.md). It keeps a Terrain3DBaker beside the open map, works the ground
## out again round each change on a worker thread, and writes the result into the Terrain3D node: rock rises, lakes
## sink and textures change as they will after a bake, a second or so after the brush lifts. Only the editor runs
## this; the game's ground is always the baked one (docs/TERRAIN3D.md).
const Baker := preload("res://scripts/tools/terrain3d_baker.gd")

## The text to show while the ground is being worked out, or "" when it is up to date.
signal status_changed(text: String)

@export var terrain: Terrain3D
var doc
var baker
var status := ""
## True once the fields are worked out, so changes can be followed.
var ready_for_changes := false
var _task := -1
var _result := {}
var _cells_dirty := Rect2i()
var _paint_dirty := Rect2i()

## Starts following a newly opened map. The Terrain3D node must already show that map's baked ground.
func open(document) -> void:
	finish()
	doc = document
	ready_for_changes = false
	_cells_dirty = Rect2i()
	_paint_dirty = Rect2i()
	if not doc.cells_changed.is_connected(_on_cells_changed):
		doc.cells_changed.connect(_on_cells_changed)
		doc.paint_changed.connect(_on_paint_changed)
	var regions: Array = terrain.data.get_regions_active()
	var maps := [Baker.whole_map(regions,Terrain3DRegion.TYPE_HEIGHT),Baker.whole_map(regions,Terrain3DRegion.TYPE_CONTROL),Baker.whole_map(regions,Terrain3DRegion.TYPE_COLOR)]
	baker = Baker.new(doc.cells.duplicate(),Baker.starts_in_scene(doc.map.skirmish),float(doc.map.crossing),doc.paint.duplicate())
	# The saved ground may be older than the saved layout or paint: saved, but not baked since.
	if doc.ground_stale(): _cells_dirty = Rect2i(0,0,doc.SIZE,doc.SIZE)
	elif _paint_newer(): _paint_dirty = _painted_rows()
	var work := func() -> void:
		baker.prepare()
		baker.adopt(maps[0],maps[1],maps[2])
		_result = {"kind": "prepare"}
	_start(work,"Reading the map…")

## Waits for any work in hand. Call before the map or the scene goes.
func finish() -> void:
	if _task >= 0:
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = -1

func _exit_tree() -> void:
	finish()

func busy() -> bool:
	return _task >= 0 or _cells_dirty.has_area() or _paint_dirty.has_area()

func _on_cells_changed(area: Rect2i) -> void:
	_cells_dirty = _cells_dirty.merge(area) if _cells_dirty.has_area() else area

func _on_paint_changed(area: Rect2i) -> void:
	_paint_dirty = _paint_dirty.merge(area) if _paint_dirty.has_area() else area

func _start(work: Callable, text: String) -> void:
	_result = {}
	_task = WorkerThreadPool.add_task(work,false,"Map editor ground")
	_set_status(text)

func _set_status(text: String) -> void:
	if text == status: return
	status = text
	status_changed.emit(text)

func _process(_delta: float) -> void:
	if _task >= 0:
		if not WorkerThreadPool.is_task_completed(_task): return
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = -1
		if _result.get("kind","") == "prepare": ready_for_changes = true
		elif _result.has("area"): _apply(_result.area,_result.maps)
	if not ready_for_changes or doc == null: return
	if not _cells_dirty.has_area() and not _paint_dirty.has_area():
		_set_status("")
		return
	# Hand the worker its own copies: the brushes keep changing the map meanwhile.
	var cells: PackedByteArray = doc.cells.duplicate()
	var paint: PackedByteArray = doc.paint.duplicate()
	var changed := _cells_dirty
	var repainted := _paint_dirty
	_cells_dirty = Rect2i()
	_paint_dirty = Rect2i()
	var large := changed.get_area() > 40000 or repainted.get_area() > 400000
	var work := func() -> void:
		var done: Dictionary = baker.update(cells,paint,changed,repainted)
		var area: Rect2i = done.heights
		if done.paint.has_area(): area = area.merge(done.paint) if area.has_area() else done.paint
		_result = {"area": area, "maps": baker.images_of(area)} if area.has_area() else {}
	_start(work,"Bringing a large part of the ground up to date…" if large else "Updating the ground…")

# Writes worked-out pixels into the regions they fall in and has Terrain3D show them.
func _apply(area: Rect2i, maps: Array) -> void:
	var data: Terrain3DData = terrain.data
	var edited: Array[Terrain3DRegion] = []
	for region: Terrain3DRegion in data.get_regions_active():
		var origin := (region.location+Vector2i(Baker.SPAN/2,Baker.SPAN/2))*Baker.REGION
		var overlap := Rect2i(origin,Vector2i(Baker.REGION,Baker.REGION)).intersection(area)
		if not overlap.has_area(): continue
		for map_type in [Terrain3DRegion.TYPE_HEIGHT,Terrain3DRegion.TYPE_CONTROL,Terrain3DRegion.TYPE_COLOR]:
			var map: Image = region.get_map(map_type)
			map.blit_rect(maps[map_type],Rect2i(overlap.position-area.position,overlap.size),overlap.position-origin)
		region.calc_height_range()
		region.set_edited(true)
		edited.append(region)
	if edited.is_empty(): return
	data.update_maps(Terrain3DRegion.TYPE_HEIGHT,false,false)
	data.update_maps(Terrain3DRegion.TYPE_CONTROL,false,false)
	# The colour maps keep mipmaps, for the ground seen from far off.
	data.update_maps(Terrain3DRegion.TYPE_COLOR,false,true)
	for region in edited: region.set_edited(false)
	data.calc_height_range(false)

# Whether the paint layer was saved after the ground was last baked.
func _paint_newer() -> bool:
	var paint_path: String = doc.map.folder+"/paint.png"
	if not FileAccess.file_exists(paint_path): return false
	var baked: int = 0
	for file in DirAccess.get_files_at(doc.map.folder+"/terrain3d"):
		if file.ends_with(".res"): baked = maxi(baked,FileAccess.get_modified_time(doc.map.folder+"/terrain3d/"+file))
	return FileAccess.get_modified_time(paint_path) > baked

# The rows of the ground that hold paint, as a rectangle of pixels the width of the ground.
func _painted_rows() -> Rect2i:
	var width: int = Baker.PIXELS*4
	var first := -1
	var last := -1
	for row in range(Baker.PIXELS):
		if doc.paint.slice(row*width,(row+1)*width).count(0) != width:
			if first < 0: first = row
			last = row
	return Rect2i() if first < 0 else Rect2i(0,first,Baker.PIXELS,last-first+1)
