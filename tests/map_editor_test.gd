extends SceneTree
# The map editor (docs/MAP_EDITOR.md): brushes, the mirror, mine sites, undo and saving on a copy of Two Lakes; the
# windowed bake the live view uses gives the shipped ground exactly; and the editor scene opens, brushes and
# brings the ground up to date. Nothing in the project is written: saving goes to user://.
const MapDocument := preload("res://scripts/editor/map_document.gd")
const MapLayout := preload("res://scripts/tools/map_layout.gd")
const Baker := preload("res://scripts/tools/terrain3d_baker.gd")
const MapBake := preload("res://scripts/editor/map_bake.gd")
const Kind := MapDocument.Kind
const SIZE := 500
const COPY := "user://map_editor_test"
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false

func run() -> void:
	if not await document_checks(): return
	if not await saving_checks(): return
	if not await baker_checks(): return
	if not await editor_checks(): return
	print("MAP_EDITOR_PASSED")
	quit(0)

func document_checks() -> bool:
	var doc := MapDocument.new()
	if not check(doc.open(MapDocument.MAPS[0]).is_empty(),"Two Lakes does not open"): return false
	var shipped := doc.cells.duplicate()
	if not check(shipped == FileAccess.get_file_as_bytes("res://assets/maps/lakes/terrain_cells.bin"),"The editor does not open the layout the game plays"): return false
	if not check(doc.problems().is_empty(),"The shipped map has problems: %s" % [doc.problems()]): return false
	if not check(not doc.ground_stale() and not doc.modified,"The shipped map reads as changed"): return false
	if not check(doc.starts.size() >= 2 and doc.mines.size() == 20,"The starts and mines are not read from the playable scene"): return false
	# A round tile brush changes cells within its radius only, and never a mine site.
	var changed := []
	doc.cells_changed.connect(func(area: Rect2i): changed.append(area))
	doc.begin_stroke("cells")
	doc.brush_tiles(Vector2(60.5,250.5),3.0,false,Kind.DESERT)
	doc.end_stroke()
	for z in range(240,262):
		for x in range(50,72):
			var inside := Vector2(x+0.5,z+0.5).distance_to(Vector2(60.5,250.5)) <= 3.0
			var was: int = shipped[z*SIZE+x]
			var want := Kind.DESERT if inside and was != Kind.MINE_SITE else was
			if not check(doc.kind_at(Vector2i(x,z)) == want,"The brush got cell %d,%d wrong" % [x,z]): return false
	if not check(not changed.is_empty() and doc.modified and doc.can_undo(),"A stroke is not recorded"): return false
	doc.undo()
	if not check(doc.cells == shipped and not doc.modified,"Undo does not give the map back"): return false
	doc.redo()
	if not check(doc.kind_at(Vector2i(60,250)) == Kind.DESERT and doc.modified,"Redo does not brush again"): return false
	doc.undo()
	# The mirror brushes the other side too, and the map stays mirrored.
	doc.mirror = MapDocument.Mirror.LEFT_RIGHT
	doc.begin_stroke("cells")
	doc.brush_tiles(Vector2(150.2,120.7),5.0,true,Kind.WATER)
	doc.end_stroke()
	for z in range(SIZE):
		for x in range(SIZE/2):
			if not check(doc.cells[z*SIZE+x] == doc.cells[z*SIZE+SIZE-1-x],"The mirror left the map unmirrored at %d,%d" % [x,z]): return false
	if not check(doc.kind_at(Vector2i(150,120)) == Kind.WATER and doc.kind_at(Vector2i(349,120)) == Kind.WATER,"The mirrored brush missed"): return false
	doc.undo()
	if not check(doc.cells == shipped,"Undoing a mirrored stroke leaves a side changed"): return false
	# A mine site is cut whole, sound, with its mirror; it then lacks a mine in the scene. Filling it in undoes it.
	doc.begin_stroke("cells")
	var refused := doc.place_site(Vector2i(100,200),Vector2i(0,1))
	doc.end_stroke()
	if not check(refused.is_empty(),"A mine site was refused: %s" % refused): return false
	if not check(MapLayout.mine_site_errors(doc.cells).is_empty(),"A placed mine site is not sound: %s" % [MapLayout.mine_site_errors(doc.cells)]): return false
	if not check(doc.site_rects().size() == 22,"The site and its mirror were not both cut"): return false
	var site := doc.site_rect(Vector2i(100,200))
	if not check(site.size == MapLayout.MINE_SITE_SIZE and doc.site_facing(site) == Vector2i(0,1),"The site is the wrong shape or faces the wrong way"): return false
	var missing := 0
	for problem in doc.problems(): if problem.text.contains("has no mine"): missing += 1
	if not check(missing == 2,"New sites are not reported as lacking mines"): return false
	doc.begin_stroke("cells")
	doc.remove_site(Vector2i(100,200))
	doc.end_stroke()
	if not check(doc.site_rects().size() == 20,"Filling a site in did not take its mirror too"): return false
	doc.undo()
	doc.undo()
	if not check(doc.cells == shipped,"Undoing the sites leaves rock behind"): return false
	# A site that opens north is reported: the game looks north.
	doc.mirror = MapDocument.Mirror.NONE
	doc.begin_stroke("cells")
	doc.place_site(Vector2i(100,200),Vector2i(0,-1))
	doc.end_stroke()
	var north := false
	for problem in doc.problems(): north = north or problem.text.contains("opens to the north")
	if not check(north,"A north-facing site is not reported"): return false
	doc.undo()
	# Fill reaches a connected patch of one kind and stops at its edge.
	var lake := Vector2i(-1,-1)
	for i in range(SIZE*SIZE):
		if shipped[i] == Kind.WATER:
			lake = Vector2i(i%SIZE,i/SIZE)
			break
	doc.begin_stroke("cells")
	doc.fill_tiles(lake,Kind.GRASS)
	doc.end_stroke()
	if not check(doc.kind_at(lake) == Kind.GRASS and doc.cells.count(Kind.WATER) < shipped.count(Kind.WATER) and doc.cells.count(Kind.WATER) > 0,"Fill did not fill one lake only"): return false
	doc.undo()
	# Paint: a texture goes on where it is brushed, mixes, and the wipe takes it off.
	if not check(not doc.has_paint(),"Two Lakes has paint before any was brushed"): return false
	var spot := Vector2(250.0,120.0)
	var pixel := Vector2i(MapDocument.pixel_at(spot).round())
	doc.begin_stroke("paint")
	doc.brush_paint(spot,4.0,false,9,1.0,1.0)
	doc.end_stroke()
	var painted := doc.paint_at(pixel)
	if not check(painted.size() == 4 and painted[0] == 9 and painted[3] > 0.99,"The texture was not brushed on: %s" % [painted]): return false
	doc.begin_stroke("paint")
	doc.brush_paint(spot,4.0,false,3,0.5,1.0)
	doc.end_stroke()
	painted = doc.paint_at(pixel)
	if not check(painted[0] == 9 and painted[1] == 3 and absf(painted[2]-0.5) < 0.02,"Two textures do not mix: %s" % [painted]): return false
	doc.begin_stroke("paint")
	doc.brush_paint(spot,6.0,false,-1,1.0,1.0)
	doc.end_stroke()
	if not check(not doc.has_paint(),"The wipe left paint"): return false
	doc.undo()
	doc.undo()
	doc.undo()
	if not check(not doc.has_paint() and doc.cells == shipped and not doc.modified,"The history did not unwind to the map as opened"): return false
	return true

func saving_checks() -> bool:
	# Saving goes to a copy of the map's folder, so the project is left as it is.
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(COPY))
	for file in ["layout.png","terrain_cells.bin"]:
		var bytes := FileAccess.get_file_as_bytes("res://assets/maps/lakes/"+file)
		var out := FileAccess.open(COPY+"/"+file,FileAccess.WRITE)
		out.store_buffer(bytes)
		out.close()
	var entry: Dictionary = MapDocument.MAPS[0].duplicate()
	entry.folder = COPY
	var doc := MapDocument.new()
	if not check(doc.open(entry).is_empty(),"The copy does not open"): return false
	doc.mirror = MapDocument.Mirror.LEFT_RIGHT
	doc.begin_stroke("cells")
	doc.brush_tiles(Vector2(70.5,300.5),4.0,false,Kind.FOREST)
	doc.end_stroke()
	doc.begin_stroke("paint")
	doc.brush_paint(Vector2(70.0,300.0),5.0,false,1,0.8,0.5)
	doc.end_stroke()
	if not check(doc.save().is_empty() and not doc.modified,"Saving failed"): return false
	if not check(FileAccess.file_exists(COPY+"/paint.png") and FileAccess.file_exists(COPY+"/paint.png.import"),"The paint was not saved"): return false
	if not check(doc.ground_stale(),"A saved, unbaked map does not read as stale"): return false
	var again := MapDocument.new()
	again.open(entry)
	if not check(again.cells == doc.cells and again.paint == doc.paint,"What was saved does not open the same"): return false
	if not check(MapLayout.read(COPY+"/layout.png").errors.is_empty(),"The saved layout does not read back"): return false
	# Undoing to the saved state counts as saved; wiping all the paint off removes the file.
	doc.begin_stroke("paint")
	doc.brush_paint(Vector2(70.0,300.0),12.0,false,-1,1.0,1.0)
	doc.end_stroke()
	doc.undo()
	if not check(not doc.modified,"Undoing back to what was saved reads as unsaved"): return false
	doc.redo()
	if not check(doc.save().is_empty() and not FileAccess.file_exists(COPY+"/paint.png"),"Saving with no paint left a paint file"): return false
	# The bake's steps are the map tools, in order, each with its marker.
	var steps: Array[Dictionary] = MapBake.steps_for(MapDocument.MAPS[0])
	var markers := []
	for step in steps: markers.append(step.marker)
	if not check(markers == ["MAP_DATA_BUILT","GROUND_BLEND_MAP_BUILT","TERRAIN3D_MAP_BUILT","WATER_BASIN_BUILT","","TERRAIN_SCENERY_REBUILT","MINIMAP_RENDERED",""],"The bake's steps are wrong: %s" % [markers]): return false
	for step in steps:
		var script := ""
		for arg in step.args: if str(arg).ends_with(".gd"): script = str(arg)
		if not check(script.is_empty() or FileAccess.file_exists(script),"The bake runs a script that is not there: %s" % script): return false
	for file in DirAccess.get_files_at(COPY): DirAccess.remove_absolute(ProjectSettings.globalize_path(COPY+"/"+file))
	return true

func baker_checks() -> bool:
	# With the shipped cells, updating a window of the shipped ground gives it back exactly: the live view and the
	# bake agree.
	var cells := FileAccess.get_file_as_bytes("res://assets/maps/lakes/terrain_cells.bin")
	var regions := []
	for file in DirAccess.get_files_at("res://assets/maps/lakes/terrain3d"):
		if file.ends_with(".res"): regions.append(ResourceLoader.load("res://assets/maps/lakes/terrain3d/"+file,"",ResourceLoader.CACHE_MODE_IGNORE))
	if not check(regions.size() == 16,"Two Lakes' Terrain3D regions are missing"): return false
	var baker := Baker.new(cells,Baker.starts_in_scene(MapDocument.MAPS[0].skirmish),MapDocument.MAPS[0].crossing)
	baker.prepare()
	baker.adopt(Baker.whole_map(regions,Terrain3DRegion.TYPE_HEIGHT),Baker.whole_map(regions,Terrain3DRegion.TYPE_CONTROL),Baker.whole_map(regions,Terrain3DRegion.TYPE_COLOR))
	var heights := baker.heights.duplicate()
	var control := baker.control.duplicate()
	var colour := baker.colour.duplicate()
	var done: Dictionary = baker.update(cells,PackedByteArray(),Rect2i(60,200,20,20),Rect2i())
	if not check(done.heights.has_area() and done.paint.has_area(),"A windowed update did nothing"): return false
	if not check(baker.heights == heights and baker.control == control and baker.colour == colour,"A windowed update does not give the shipped ground back"): return false
	# Water brushed onto grass sinks the ground there; paint changes the texture where it lies.
	var wet := cells.duplicate()
	for z in range(246,256):
		for x in range(126,136): wet[z*SIZE+x] = Kind.WATER
	done = baker.update(wet,PackedByteArray(),Rect2i(126,246,10,10),Rect2i())
	var middle := (Baker.MAP_PIXEL+251*2)*Baker.PIXELS+Baker.MAP_PIXEL+131*2
	if not check(baker.heights[middle] < heights[middle]-0.3,"Water brushed on does not sink the ground"): return false
	var paint := PackedByteArray()
	paint.resize(Baker.PIXELS*Baker.PIXELS*4)
	var pixel := Vector2i(1024,700)
	for z in range(pixel.y-4,pixel.y+5):
		for x in range(pixel.x-4,pixel.x+5):
			var i := (z*Baker.PIXELS+x)*4
			paint[i] = 9; paint[i+1] = 9; paint[i+2] = 0; paint[i+3] = 255
	done = baker.update(wet,paint,Rect2i(),Rect2i(pixel-Vector2i(4,4),Vector2i(9,9)))
	var base: int = baker.control.decode_u32((pixel.y*Baker.PIXELS+pixel.x)*4) >> 27
	if not check(base == 9,"Brushed snow is not the ground's texture there: %d" % base): return false
	return true

func editor_checks() -> bool:
	var editor: Node3D = load("res://scenes/editor/map_editor.tscn").instantiate()
	root.add_child(editor)
	var preview = editor.preview
	var waited := 0
	while not (preview.ready_for_changes and not preview.busy()) and waited < 3000:
		await process_frame
		waited += 1
	if not check(preview.ready_for_changes,"The editor's ground never came up"): return false
	if not check(editor.get_node("%MapName").text == "Two Lakes" and editor.get_node("%NoProblems").visible,"The editor does not open Two Lakes cleanly"): return false
	if not check(editor.get_node("%Tiles").get_child_count() == 7 and editor.get_node("%Textures").get_child_count() == 13,"The palette lacks tiles or textures"): return false
	if not check(editor.get_node("%Minimap").texture != null and editor.overlay.texture_albedo != null,"The minimap or the tile overlay has no picture"): return false
	# Keys pick tiles and switch to textures.
	press(editor,KEY_5)
	if not check(editor.tile_kind == Kind.MOUNTAIN and editor.layer == "tiles","Key 5 does not pick Mountain"): return false
	press(editor,KEY_7)
	if not check(editor.tool == "site" and editor.get_node("%SiteBox").visible,"Key 7 does not take up the mine site stamp"): return false
	press(editor,KEY_TAB)
	if not check(editor.layer == "textures" and editor.get_node("%Textures").visible and not editor.get_node("%Tiles").visible,"Tab does not switch to textures"): return false
	# A water stroke reaches the ground through the preview; undo puts it back.
	var before: float = editor.terrain.data.get_height(editor._world(Vector2(131,251)))
	press(editor,KEY_4)
	editor.hover = Vector2(126,251)
	editor._press()
	editor._stroke_to(Vector2(136,251))
	editor._release()
	if not check(editor.doc.kind_at(Vector2i(131,251)) == Kind.WATER and editor.get_node("%MapName").text.contains("unsaved"),"The stroke did not reach the map"): return false
	if not await settle(preview): return false
	var after: float = editor.terrain.data.get_height(editor._world(Vector2(131,251)))
	if not check(after < before-0.3,"The ground did not sink under the water (%.2f to %.2f)" % [before,after]): return false
	editor.undo()
	if not await settle(preview): return false
	var back: float = editor.terrain.data.get_height(editor._world(Vector2(131,251)))
	if not check(is_equal_approx(back,before) and not editor.doc.modified,"Undo did not bring the ground back"): return false
	editor.queue_free()
	await process_frame
	return true

func press(editor: Node, key: Key) -> void:
	var event := InputEventKey.new()
	event.keycode = key
	event.pressed = true
	editor._unhandled_key_input(event)

func settle(preview) -> bool:
	var waited := 0
	await process_frame
	while (preview.busy() or not preview.status.is_empty()) and waited < 3000:
		await process_frame
		waited += 1
	return check(waited < 3000,"The preview never caught up")
