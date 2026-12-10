extends SceneTree
# The map editor (docs/MAP_EDITOR.md): brushes and their shapes, the mirror, mine sites and their mines' iron, dam
# channels, undo, saving and versions on a copy of Two Lakes; the windowed bake the live view uses gives the shipped
# ground exactly; and the editor scene opens, answers its menus' shortcuts, brushes, sets a mine's iron, draws a dam
# channel, saves, opens and deletes a version, and brings the ground up to date. Nothing in the project is written:
# saving goes to user://.
const MapDocument := preload("res://scripts/editor/map_document.gd")
const MapLayout := preload("res://scripts/tools/map_layout.gd")
const Baker := preload("res://scripts/tools/terrain3d_baker.gd")
const MapBake := preload("res://scripts/editor/map_bake.gd")
const Kind := MapDocument.Kind
const Shape := MapDocument.Shape
const SIZE := 500
const COPY := "user://map_editor_test"
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false

func run() -> void:
	if not await document_checks(): return
	if not await saving_checks(): return
	if not await object_checks(): return
	if not await version_checks(): return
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
	doc.brush_tiles(Vector2(60.5,250.5),3.0,Shape.CIRCLE,Kind.DESERT)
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
	# A diamond brush reaches as far along the axes, and not across the corners.
	doc.begin_stroke("cells")
	doc.brush_tiles(Vector2(60.5,250.5),3.0,Shape.DIAMOND,Kind.DESERT)
	doc.end_stroke()
	for z in range(240,262):
		for x in range(50,72):
			var inside := absf(x-60)+absf(z-250) <= 3.0
			var was: int = shipped[z*SIZE+x]
			var want := Kind.DESERT if inside and was != Kind.MINE_SITE else was
			if not check(doc.kind_at(Vector2i(x,z)) == want,"The diamond brush got cell %d,%d wrong" % [x,z]): return false
	doc.undo()
	# The mirror brushes the other side too, and the map stays mirrored.
	doc.mirror = MapDocument.Mirror.LEFT_RIGHT
	doc.begin_stroke("cells")
	doc.brush_tiles(Vector2(150.2,120.7),5.0,Shape.SQUARE,Kind.WATER)
	doc.end_stroke()
	for z in range(SIZE):
		for x in range(SIZE/2):
			if not check(doc.cells[z*SIZE+x] == doc.cells[z*SIZE+SIZE-1-x],"The mirror left the map unmirrored at %d,%d" % [x,z]): return false
	if not check(doc.kind_at(Vector2i(150,120)) == Kind.WATER and doc.kind_at(Vector2i(349,120)) == Kind.WATER,"The mirrored brush missed"): return false
	doc.undo()
	if not check(doc.cells == shipped,"Undoing a mirrored stroke leaves a side changed"): return false
	# A mine site is cut whole, sound, with its mirror, and each gets a mine of the stamp's iron when saved. Filling
	# it in undoes it.
	doc.begin_stroke("cells")
	var refused := doc.place_site(Vector2i(100,200),Vector2i(0,1))
	doc.end_stroke()
	if not check(refused.is_empty(),"A mine site was refused: %s" % refused): return false
	if not check(MapLayout.mine_site_errors(doc.cells).is_empty(),"A placed mine site is not sound: %s" % [MapLayout.mine_site_errors(doc.cells)]): return false
	if not check(doc.site_rects().size() == 22,"The site and its mirror were not both cut"): return false
	var site := doc.site_rect(Vector2i(100,200))
	if not check(site.size == MapLayout.MINE_SITE_SIZE and doc.site_facing(site) == Vector2i(0,1),"The site is the wrong shape or faces the wrong way"): return false
	var plan := doc.mine_plan()
	var added := 0
	for mine in plan.mines: if mine.name.is_empty() and mine.iron == doc.new_mine_iron: added += 1
	if not check(plan.mines.size() == 22 and added == 2 and plan.drop.is_empty(),"Saving would not put a mine on each new site: %s" % [plan]): return false
	if not check(doc.mine_changes() == "Saving adds 2 mines.","The mines' changes read wrong: %s" % doc.mine_changes()): return false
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
	doc.brush_paint(spot,4.0,Shape.CIRCLE,9,1.0,1.0)
	doc.end_stroke()
	var painted := doc.paint_at(pixel)
	if not check(painted.size() == 4 and painted[0] == 9 and painted[3] > 0.99,"The texture was not brushed on: %s" % [painted]): return false
	doc.begin_stroke("paint")
	doc.brush_paint(spot,4.0,Shape.CIRCLE,3,0.5,1.0)
	doc.end_stroke()
	painted = doc.paint_at(pixel)
	if not check(painted[0] == 9 and painted[1] == 3 and absf(painted[2]-0.5) < 0.02,"Two textures do not mix: %s" % [painted]): return false
	doc.begin_stroke("paint")
	doc.brush_paint(spot,6.0,Shape.SQUARE,-1,1.0,1.0)
	doc.end_stroke()
	if not check(not doc.has_paint(),"The wipe left paint"): return false
	doc.undo()
	doc.undo()
	doc.undo()
	if not check(not doc.has_paint() and doc.cells == shipped and not doc.modified,"The history did not unwind to the map as opened"): return false
	return true

func saving_checks() -> bool:
	# Saving goes to a copy of the map's folder and scenes, so the project is left as it is.
	var entry := _copy_map()
	var doc := MapDocument.new()
	if not check(doc.open(entry).is_empty(),"The copy does not open"): return false
	doc.mirror = MapDocument.Mirror.LEFT_RIGHT
	doc.begin_stroke("cells")
	doc.brush_tiles(Vector2(70.5,300.5),4.0,Shape.CIRCLE,Kind.FOREST)
	doc.end_stroke()
	doc.begin_stroke("paint")
	doc.brush_paint(Vector2(70.0,300.0),5.0,Shape.CIRCLE,1,0.8,0.5)
	doc.end_stroke()
	var skirmish_before := FileAccess.get_file_as_string(entry.skirmish)
	var terrain_before := FileAccess.get_file_as_string(entry.terrain)
	if not check(doc.save().is_empty() and not doc.modified,"Saving failed"): return false
	if not check(FileAccess.get_file_as_string(entry.skirmish) == skirmish_before and FileAccess.get_file_as_string(entry.terrain) == terrain_before,"Saving with no change to the mines or the dam channels rewrote a scene"): return false
	if not check(FileAccess.file_exists(COPY+"/paint.png") and FileAccess.file_exists(COPY+"/paint.png.import"),"The paint was not saved"): return false
	if not check(doc.ground_stale(),"A saved, unbaked map does not read as stale"): return false
	var again := MapDocument.new()
	again.open(entry)
	if not check(again.cells == doc.cells and again.paint == doc.paint,"What was saved does not open the same"): return false
	if not check(MapLayout.read(COPY+"/layout.png").errors.is_empty(),"The saved layout does not read back"): return false
	# Undoing to the saved state counts as saved; wiping all the paint off removes the file.
	doc.begin_stroke("paint")
	doc.brush_paint(Vector2(70.0,300.0),12.0,Shape.CIRCLE,-1,1.0,1.0)
	doc.end_stroke()
	doc.undo()
	if not check(not doc.modified,"Undoing back to what was saved reads as unsaved"): return false
	doc.redo()
	if not check(doc.save().is_empty() and not FileAccess.file_exists(COPY+"/paint.png"),"Saving with no paint left a paint file"): return false
	# A new site and its mirror get mines in the playable scene, with their iron; a site filled in loses its mine;
	# a new dam channel and its mirror go into the terrain scene. The copy then opens with them.
	doc.new_mine_iron = MapDocument.TIERS[3]
	doc.begin_stroke("cells")
	if not check(doc.place_site(Vector2i(100,200),Vector2i(0,1)).is_empty(),"The site to save was refused"): return false
	doc.end_stroke()
	var home := Vector2i(-1,-1)
	for mine in doc.mines:
		if mine.name == "IronMine": home = mine.cell
	doc.begin_stroke("cells")
	if not check(doc.remove_site(home).has_area(),"The home site was not filled in"): return false
	doc.end_stroke()
	if not check(doc.add_channel(Rect2i(60,60,6,4)).is_empty(),"The channel to save was refused"): return false
	if not check(doc.save().is_empty(),"Saving the mines and channels failed"): return false
	var scene := FileAccess.get_file_as_string(entry.skirmish)
	if not check(not scene.contains("[node name=\"IronMine\"") and not scene.contains("[node name=\"IronMineB\"") and scene.contains("[node name=\"Mine19\"") and scene.contains("[node name=\"Mine20\""),"The scene's mines were not brought into line with the sites"): return false
	var mine19 := scene.substr(scene.find("[node name=\"Mine19\""),300)
	if not check(mine19.contains("site_reserve = 8000") and mine19.contains("-149.5") and mine19.contains("-49.5"),"A new mine is not where its site is, or lacks its iron: %s" % mine19): return false
	if not check(FileAccess.get_file_as_string(entry.terrain).contains("Rect2i(60, 60, 6, 4), Rect2i(434, 60, 6, 4)"),"The new dam channels were not saved"): return false
	var reopened := MapDocument.new()
	reopened.open(entry)
	if not check(reopened.mines.size() == 20 and reopened.dam_channels.size() == 13 and reopened.mine_iron_at(Vector2i(100,200)) == 8000 and reopened.mine_changes().is_empty(),"The saved mines and channels do not open the same"): return false
	# The bake's steps are the map tools, in order, each with its marker.
	var steps: Array[Dictionary] = MapBake.steps_for(MapDocument.MAPS[0])
	var markers := []
	for step in steps: markers.append(step.marker)
	if not check(markers == ["MAP_DATA_BUILT","GROUND_BLEND_MAP_BUILT","TERRAIN3D_MAP_BUILT","WATER_BASIN_BUILT","","TERRAIN_SCENERY_REBUILT","MINIMAP_RENDERED",""],"The bake's steps are wrong: %s" % [markers]): return false
	for step in steps:
		var script := ""
		for arg in step.args: if str(arg).ends_with(".gd"): script = str(arg)
		if not check(script.is_empty() or FileAccess.file_exists(script),"The bake runs a script that is not there: %s" % script): return false
	_remove_tree(COPY)
	return true

# Copies Two Lakes' layout, cells and scenes into user://, and returns a map entry for the copy, with its versions
# kept beside it.
func _copy_map() -> Dictionary:
	_remove_tree(COPY)
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(COPY))
	var entry: Dictionary = MapDocument.MAPS[0].duplicate()
	for file in [["res://assets/maps/lakes/layout.png","layout.png"],["res://assets/maps/lakes/terrain_cells.bin","terrain_cells.bin"],[entry.skirmish,"skirmish.tscn"],[entry.terrain,"terrain.tscn"]]:
		var bytes := FileAccess.get_file_as_bytes(file[0])
		var out := FileAccess.open(COPY+"/"+file[1],FileAccess.WRITE)
		out.store_buffer(bytes)
		out.close()
	entry.folder = COPY
	entry.skirmish = COPY+"/skirmish.tscn"
	entry.terrain = COPY+"/terrain.tscn"
	entry.versions = COPY+"/versions"
	return entry

func object_checks() -> bool:
	var doc := MapDocument.new()
	doc.open(MapDocument.MAPS[0])
	# The playable scene's mines and the terrain scene's dam channels read back as they are written.
	var scene := FileAccess.get_file_as_string(MapDocument.MAPS[0].skirmish)
	var terrain := FileAccess.get_file_as_string(MapDocument.MAPS[0].terrain)
	if not check(MapDocument.with_mines(scene,doc.mine_plan()) == scene,"Writing the shipped mines back changes the playable scene"): return false
	if not check(MapDocument.with_channels(terrain,doc.dam_channels) == terrain,"Writing the shipped dam channels back changes the terrain scene"): return false
	var tiers := {}
	for site in doc.site_rects():
		var iron := doc.mine_iron_at(site.position)
		tiers[iron] = tiers.get(iron,0)+1
	if not check(tiers == {2250: 6, 3500: 6, 5000: 6, 8000: 2},"The mines' iron is not read from the playable scene: %s" % [tiers]): return false
	if not check(doc.mine_iron_at(Vector2i(250,250)) == -2,"A mine's iron is read where there is no site"): return false
	# Setting a mine's iron sets its mirror's too, as one step of the history.
	doc.mirror = MapDocument.Mirror.LEFT_RIGHT
	var site := doc.site_rects()[0]
	var other := Vector2i(SIZE-site.end.x,site.position.y)
	var was := doc.mine_iron_at(site.position)
	var want := 2250 if was != 2250 else 8000
	if not check(doc.set_mine_iron(site.position,want) and doc.mine_iron_at(site.position) == want and doc.mine_iron_at(other) == want,"Setting a mine's iron missed it or its mirror"): return false
	if not check(doc.modified and doc.mine_plan().mines.any(func(mine): return mine.site == site and mine.iron == want),"Saving would not write the new iron"): return false
	doc.undo()
	if not check(doc.mine_iron_at(site.position) == was and not doc.modified,"Undo does not give the mine's iron back"): return false
	if not check(not doc.set_mine_iron(Vector2i(250,250),2250),"A mine's iron was set where there is no site"): return false
	# Dam channels: drawn with their mirror, never over one another, at least 2 cells each way; one not all water
	# is a problem; deleting takes the mirror too, and undo brings them back.
	var count := doc.dam_channels.size()
	if not check(not doc.add_channel(Rect2i(60,60,1,4)).is_empty(),"A dam channel 1 cell wide was taken"): return false
	if not check(doc.add_channel(Rect2i(60,60,6,4)).is_empty() and doc.dam_channels.size() == count+2,"A dam channel and its mirror were not added"): return false
	if not check(doc.dam_channels.has(Rect2i(434,60,6,4)),"The dam channel's mirror is in the wrong place"): return false
	if not check(not doc.add_channel(Rect2i(62,62,6,4)).is_empty(),"Dam channels were let overlap"): return false
	var dry := 0
	for problem in doc.problems(): if problem.text.contains("not all water"): dry += 1
	var wet := true
	for z in range(60,64):
		for x in range(60,66): wet = wet and doc.kind_at(Vector2i(x,z)) == Kind.WATER
	if not check(dry == (0 if wet else 2),"A dam channel off the water is not reported"): return false
	if not check(doc.channel_at(Vector2i(63,61)) == count and doc.remove_channel(Vector2i(63,61)) and doc.dam_channels.size() == count,"Deleting a dam channel did not take its mirror too"): return false
	doc.undo()
	if not check(doc.dam_channels.size() == count+2,"Undo did not bring the dam channels back"): return false
	doc.undo()
	if not check(doc.dam_channels.size() == count and not doc.modified,"Undo did not take the new dam channels away"): return false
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
	if not check(editor.get_node("%DocumentName").text.begins_with("Two Lakes") and editor.get_node("%NoProblems").visible and not editor.get_window().title.contains("*"),"The editor does not open Two Lakes cleanly"): return false
	if not check(editor.get_node("%Tiles").get_child_count() == 7 and editor.get_node("%Textures").get_child_count() == 12 and editor.get_node("%Tiers").get_child_count() == 4,"The palette lacks tiles, textures or mine tiers"): return false
	if not check(editor.get_node("%Minimap").texture != null and editor.overlay.texture_albedo != null,"The minimap or the tile overlay has no picture"): return false
	if not check(editor.get_node("%Channels").item_count == editor.doc.dam_channels.size(),"The Regions layer does not list the dam channels"): return false
	# The docks round the view count as covered: the camera brings the map's west edge up to the palette, not behind it.
	var view: Rect2 = editor.get_node("%View").get_global_rect()
	if not check(view.position.x > 0 and is_equal_approx(editor.rig.screen_left_inset,view.position.x) and is_equal_approx(editor.rig.screen_right_inset,editor.get_viewport().get_visible_rect().size.x-view.end.x),"The camera does not know where the docks are"): return false
	var rig = editor.rig
	editor.look_at_ground(Vector3(-250,0,0),rig.min_zoom)
	for i in range(600): rig.advance_camera(1.0/60)
	var west: Vector3 = rig.ground_point(Vector2(view.position.x+0.5,view.get_center().y))
	if not check(west.x <= -250.0,"The map's west edge stays behind the palette: %.2f" % west.x): return false
	# Zoomed in, the trees cast shadows; zoomed out, where the whole forest is in view, they do not.
	var forest = editor.forest
	forest._process(0.0)
	var batch: MultiMeshInstance3D = forest.get_child(0)
	if not check(forest.shadows and batch.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF,"Zoomed in, the trees cast no shadows"): return false
	rig.show_overview()
	for i in range(600): rig.advance_camera(1.0/60)
	forest._process(0.0)
	if not check(not forest.shadows and batch.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF,"Zoomed out, the trees still cast shadows"): return false
	# The menus carry the editor's commands with their shortcuts.
	var file: PopupMenu = editor.get_node("%Menu/File")
	var save_index := file.get_item_index(editor.Command.SAVE)
	if not check(save_index >= 0 and file.get_item_shortcut(save_index) != null and file.get_item_shortcut(save_index).get_as_text() == "Ctrl+S","File > Save has no Ctrl+S"): return false
	for title in ["File","Edit","View","Terrain","Help"]:
		if not check(editor.get_node("%Menu/"+title).item_count > 1,"The %s menu is empty" % title): return false
	if not check(editor.get_node("%HelpText").text.contains("Save and Bake") and editor.get_node("%HelpText").text.contains("Ctrl+B"),"The keyboard shortcuts are not listed"): return false
	# Keys pick tiles; the menus' shortcuts switch layers, tools and brushes, and show and hide what is drawn.
	press(KEY_5)
	if not check(editor.tile_kind == Kind.MOUNTAIN and editor.layer == editor.Layer.TILES,"Key 5 does not pick Mountain"): return false
	press(KEY_7)
	if not check(editor.tile_kind == Kind.MINE_SITE and editor.get_node("%SiteBox").visible and not editor.get_node("%BrushBox").visible,"Key 7 does not take up the mine site stamp"): return false
	press(KEY_R)
	if not check(editor.facing == Vector2i(-1,0) and editor.get_node("%Facing1").button_pressed,"R does not turn the mine site"): return false
	press(KEY_1)
	press(KEY_TAB)
	if not check(editor.layer == editor.Layer.TEXTURES and editor.get_node("%Textures").visible and not editor.get_node("%Tiles").visible,"Tab does not go on to the Textures layer"): return false
	if not check(editor.get_node("%LayerTextures").button_pressed and _checked(editor,"Terrain",editor.Command.LAYER_TEXTURES),"The toolbar and the menu do not show the Textures layer"): return false
	press(KEY_9)
	if not check(editor.texture == 8 and editor.get_node("%Textures").get_child(8).button_pressed,"Key 9 does not pick the ninth texture"): return false
	press(KEY_F)
	if not check(editor.tool == editor.Tool.PAINT and editor.get_node("%ToolFill").disabled,"Fill is taken up on the Textures layer"): return false
	press(KEY_E)
	if not check(editor.tool == editor.Tool.ERASE and editor.get_node("%StrengthRow").visible,"E does not take up Erase"): return false
	var radius: float = editor.radius
	press(KEY_BRACKETRIGHT)
	if not check(editor.radius > radius and is_equal_approx(editor.get_node("%Size").value,editor.radius) and is_equal_approx(editor.get_node("%SizeBox").value,editor.radius),"] does not make the brush bigger"): return false
	var strength: float = editor.strength
	press(KEY_BRACKETLEFT,false,true)
	if not check(editor.strength < strength and editor.radius > radius,"Shift+[ does not take strength off, or changed the size"): return false
	press(KEY_S)
	if not check(editor.shape == Shape.SQUARE and editor.get_node("%ShapeSquare").button_pressed,"S does not go on to the square brush"): return false
	press(KEY_P)
	if not check(not editor.overlay.visible and not editor.get_node("%ShowTiles").button_pressed and not _checked(editor,"View",editor.Command.SHOW_TILES),"P does not hide the tile colours"): return false
	press(KEY_P)
	press(KEY_G)
	if not check(editor.grid.visible and editor.get_node("%ShowGrid").button_pressed,"G does not show the grid"): return false
	press(KEY_M)
	if not check(editor.doc.mirror == MapDocument.Mirror.LEFT_RIGHT and editor.get_node("%Mirror").selected == 1,"M does not turn the mirror on"): return false
	press(KEY_M)
	press(KEY_M)
	press(KEY_F1)
	if not check(editor.get_node("%HelpDialog").visible,"F1 does not show the keyboard shortcuts"): return false
	editor.get_node("%HelpDialog").hide()
	# A water stroke reaches the ground through the preview; Ctrl+Z puts it back.
	press(KEY_1,true)
	press(KEY_B)
	press(KEY_4)
	press(KEY_S)
	press(KEY_S)
	if not check(editor.layer == editor.Layer.TILES and editor.tile_kind == Kind.WATER and editor.tool == editor.Tool.PAINT and editor.shape == Shape.CIRCLE,"Ctrl+1, B and 4 do not take up a water brush"): return false
	var before: float = editor.terrain.data.get_height(editor._world(Vector2(131,251)))
	editor.hover = Vector2(126,251)
	editor._press()
	editor._stroke_to(Vector2(136,251))
	editor._release()
	if not check(editor.doc.kind_at(Vector2i(131,251)) == Kind.WATER and editor.get_node("%DocumentName").text.contains("unsaved") and editor.get_window().title.contains("*"),"The stroke did not reach the map"): return false
	if not await settle(preview): return false
	var after: float = editor.terrain.data.get_height(editor._world(Vector2(131,251)))
	if not check(after < before-0.3,"The ground did not sink under the water (%.2f to %.2f)" % [before,after]): return false
	press(KEY_Z,true)
	if not await settle(preview): return false
	var back: float = editor.terrain.data.get_height(editor._world(Vector2(131,251)))
	if not check(is_equal_approx(back,before) and not editor.doc.modified,"Ctrl+Z did not bring the ground back"): return false
	# The Mines layer gives the site under the pointer the chosen iron; right-click picks it up again.
	press(KEY_3,true)
	press(KEY_4)
	if not check(editor.layer == editor.Layer.MINES and editor.tier == 3 and editor.get_node("%Tiers").visible,"Ctrl+3 and 4 do not take up the Crag tier"): return false
	var site: Rect2i = editor.doc.site_rects()[0]
	var was: int = editor.doc.mine_iron_at(site.position)
	press(KEY_1)
	editor.hover = Vector2(site.get_center())+Vector2(0.5,0.5)
	editor._press()
	editor._release()
	if not check(editor.doc.mine_iron_at(site.position) == 2250 and editor.doc.modified,"Clicking a site on the Mines layer did not set its iron"): return false
	press(KEY_3)
	editor._pick_up()
	if not check(editor.tier == 0,"Right-click does not pick up a mine's iron"): return false
	press(KEY_Z,true)
	if not check(editor.doc.mine_iron_at(site.position) == was and not editor.doc.modified,"Undo does not give a mine's iron back"): return false
	# The Regions layer draws a dam channel by dragging, lists it, and Delete takes it away.
	press(KEY_4,true)
	var count: int = editor.doc.dam_channels.size()
	editor.hover = Vector2(60.5,60.5)
	editor._press()
	editor.hover = Vector2(65.5,63.5)
	editor._release()
	if not check(editor.doc.dam_channels.size() == count+1 and editor.doc.dam_channels[count] == Rect2i(60,60,6,4) and editor.chosen_channel == count,"Dragging on the Regions layer did not draw a dam channel"): return false
	if not check(editor.get_node("%Channels").item_count == count+1 and editor.get_node("%Channels").is_selected(count) and not editor.get_node("%DeleteChannel").disabled,"The new dam channel is not listed and chosen"): return false
	press(KEY_DELETE)
	if not check(editor.doc.dam_channels.size() == count and editor.chosen_channel == -1 and editor.get_node("%Channels").item_count == count,"Delete did not take the dam channel away"): return false
	press(KEY_Z,true)
	press(KEY_Z,true)
	if not check(editor.doc.dam_channels.size() == count and not editor.doc.modified,"Undo did not unwind the dam channel"): return false
	# Save Version (Ctrl+Shift+S) and Open Version (Ctrl+O), on versions kept in user://.
	var map: Dictionary = editor.doc.map.duplicate()
	map.versions = COPY+"/versions"
	editor.doc.map = map
	_remove_tree(COPY)
	var save_version := file.get_item_index(editor.Command.SAVE_VERSION)
	var open_version := file.get_item_index(editor.Command.OPEN_VERSION)
	if not check(file.get_item_shortcut(save_version).get_as_text() == "Ctrl+Shift+S" and file.get_item_shortcut(open_version).get_as_text() == "Ctrl+O","File > Save Version and Open Version lack their shortcuts"): return false
	press(KEY_O,true)
	var opening: ConfirmationDialog = editor.get_node("%OpenVersionDialog")
	if not check(opening.visible and editor.get_node("%NoVersions").visible and opening.get_ok_button().disabled,"Ctrl+O does not show Open Version, empty"): return false
	opening.hide()
	press(KEY_S,true,true)
	var saving: ConfirmationDialog = editor.get_node("%SaveVersionDialog")
	var name_field: LineEdit = editor.get_node("%SaveVersionName")
	if not check(saving.visible and name_field.text == "Version 1" and saving.ok_button_text == "Save Version" and not saving.get_ok_button().disabled,"Ctrl+Shift+S does not offer Save Version"): return false
	name_field.text = " "
	name_field.text_changed.emit(name_field.text)
	if not check(saving.get_ok_button().disabled,"Save Version takes a version with no name"): return false
	name_field.text = "Before the stroke"
	name_field.text_changed.emit(name_field.text)
	name_field.text_submitted.emit(name_field.text)
	if not check(not saving.visible and editor.doc.versions().size() == 1 and editor.get_node("%Status").text.contains("Before the stroke"),"Enter in Save Version did not keep the version"): return false
	press(KEY_S,true,true)
	name_field.text = "before the STROKE"
	name_field.text_changed.emit(name_field.text)
	if not check(editor.get_node("%SaveVersionWarning").visible and saving.ok_button_text == "Replace Version","Save Version does not say a name is in use"): return false
	saving.hide()
	# A stroke, then the version: the stroke goes, and Undo brings it back.
	press(KEY_1,true)
	var kept: int = editor.doc.kind_at(Vector2i(131,251))
	editor.hover = Vector2(126,251)
	editor._press()
	editor._stroke_to(Vector2(136,251))
	editor._release()
	press(KEY_O,true)
	var list: Tree = editor.get_node("%VersionList")
	if not check(opening.visible and list.visible and list.get_selected() != null and list.get_selected().get_text(0) == "Before the stroke" and editor.get_node("%VersionPicture").texture != null and editor.get_node("%VersionTitle").text == "Before the stroke","Open Version does not list and show the version"): return false
	opening.get_ok_button().pressed.emit()
	if not check(not opening.visible and editor.doc.kind_at(Vector2i(131,251)) == kept and editor.get_node("%Status").text.contains("Opened the version"),"Open Version did not bring the version back"): return false
	if not await settle(preview): return false
	press(KEY_Z,true)
	if not check(editor.doc.kind_at(Vector2i(131,251)) == Kind.WATER,"Ctrl+Z does not take the opened version back"): return false
	press(KEY_Z,true)
	if not check(editor.doc.kind_at(Vector2i(131,251)) == kept and not editor.doc.modified,"Ctrl+Z does not take the stroke back"): return false
	# Delete Version asks first, then deletes the version and leaves the map alone.
	press(KEY_O,true)
	editor.get_node("%DeleteVersion").pressed.emit()
	var deleting: ConfirmationDialog = editor.get_node("%DeleteVersionDialog")
	if not check(deleting.visible and deleting.dialog_text.contains("Before the stroke"),"Delete Version does not ask first"): return false
	deleting.get_ok_button().pressed.emit()
	if not check(editor.doc.versions().is_empty() and editor.get_node("%NoVersions").visible and opening.visible and not editor.doc.modified,"Delete Version did not delete the version"): return false
	opening.hide()
	_remove_tree(COPY)
	# While a bake reads the map's files, saving waits.
	editor.baking.running = true
	if not check(not editor.save(),"The map was saved while a bake was running"): return false
	editor.baking.running = false
	# The tooltip shows a control's tip, its first line as a title.
	var tip = editor.get_node("%Tip")
	tip._show("Save (Ctrl+S)\nSaves the tiles, the paint, the mines and the dam channels, and a good deal more besides.")
	if not check(tip.visible and tip.title.text == "Save (Ctrl+S)" and tip.body.visible and tip.body.autowrap_mode != TextServer.AUTOWRAP_OFF,"The tooltip does not lay out its title and text"): return false
	tip.dismiss()
	# The editor caps its frame rate, lower in the background, and puts the game's own back when it closes.
	if not check(Engine.max_fps == editor.FOCUSED_FPS,"The editor does not cap its frame rate: %d" % Engine.max_fps): return false
	editor.notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	if not check(Engine.max_fps == editor.BACKGROUND_FPS,"The editor does not slow down in the background"): return false
	editor.notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN)
	editor.queue_free()
	await process_frame
	if not check(Engine.max_fps == 0,"The editor leaves its frame cap behind: %d" % Engine.max_fps): return false
	return true

func version_checks() -> bool:
	# On a copy of the map, which keeps its versions in a folder of its own.
	var entry := _copy_map()
	var doc := MapDocument.new()
	if not check(doc.open(entry).is_empty() and doc.versions().is_empty(),"The copy has versions before any was saved"): return false
	if not check(not doc.save_version("  ").is_empty(),"A version was saved with no name"): return false
	var original := [doc.cells.duplicate(),doc.paint.duplicate(),doc.dam_channels.duplicate()]
	var layout_before := FileAccess.get_file_as_bytes(COPY+"/layout.png")
	# A version keeps the tiles, the paint, the mines' iron and the dam channels as they are, saved or not.
	doc.begin_stroke("cells")
	doc.brush_tiles(Vector2(150.5,120.5),5.0,Shape.CIRCLE,Kind.WATER)
	doc.end_stroke()
	doc.begin_stroke("paint")
	doc.brush_paint(Vector2(150.0,120.0),6.0,Shape.CIRCLE,3,0.9,0.5)
	doc.end_stroke()
	var site: Rect2i = doc.site_rects()[0]
	doc.set_mine_iron(site.position,8000)
	if not check(doc.add_channel(Rect2i(140,112,5,4)).is_empty(),"The dam channel for the version was refused"): return false
	var edited := [doc.cells.duplicate(),doc.paint.duplicate(),doc.dam_channels.duplicate()]
	if not check(doc.save_version("Wider lake","Wetter in the north").is_empty(),"The version was not saved"): return false
	var versions := doc.versions()
	var folder: String = entry.versions+"/wider_lake"
	if not check(versions.size() == 1 and versions[0].folder == folder and versions[0].name == "Wider lake" and versions[0].note == "Wetter in the north" and versions[0].saved > 0 and versions[0].summary.contains("mine sites"),"The version is not listed as it was saved: %s" % [versions]): return false
	for file in [entry.versions+"/.gdignore",folder+"/layout.png",folder+"/paint.png",folder+"/version.cfg"]:
		if not check(FileAccess.file_exists(file),"Saving the version did not write %s" % file): return false
	if not check(versions[0].dam_channels == edited[2] and versions[0].mine_iron.get(site.position) == 8000,"The version does not keep the dam channels and the mines' iron"): return false
	if not check(doc.modified and FileAccess.get_file_as_bytes(COPY+"/layout.png") == layout_before,"Saving a version saved the map"): return false
	if not check(doc.version_named(" WIDER LAKE").get("folder","") == folder,"A version is not found by its name"): return false
	# Opened over the map as it was, it brings everything back as one change, and only where it differs.
	while doc.can_undo(): doc.undo()
	if not check(doc.cells == original[0] and doc.paint == original[1] and doc.dam_channels == original[2] and not doc.modified,"Undo did not unwind the edits"): return false
	var changed := []
	doc.cells_changed.connect(func(area: Rect2i): changed.append(area))
	if not check(doc.open_version(folder).is_empty(),"The version does not open"): return false
	if not check(doc.cells == edited[0] and doc.paint == edited[1] and doc.dam_channels == edited[2] and doc.mine_iron_at(site.position) == 8000,"Opening the version does not bring back what was kept"): return false
	if not check(doc.modified and doc.undo_stack.size() == 1,"Opening a version is not one change"): return false
	if not check(changed.size() == 1 and changed[0].has_point(Vector2i(150,120)) and changed[0].get_area() < 40*40,"Opening a version redraws more than it changes: %s" % [changed]): return false
	doc.undo()
	if not check(doc.cells == original[0] and doc.paint == original[1] and doc.dam_channels == original[2] and doc.mine_iron_at(site.position) != 8000 and not doc.modified,"Undo does not take an opened version back"): return false
	doc.redo()
	if not check(doc.cells == edited[0] and doc.paint == edited[1] and doc.mine_iron_at(site.position) == 8000,"Redo does not open the version again"): return false
	if not check(doc.open_version(folder).is_empty() and doc.undo_stack.size() == 1,"Opening the version the editor shows made a change"): return false
	if not check(not doc.open_version(COPY).is_empty(),"A folder with no version opened"): return false
	# Saving under a name in use replaces that version; a name that makes the same folder name gets a folder of its own.
	doc.undo()
	if not check(doc.save_version("wider LAKE").is_empty() and doc.versions().size() == 1 and not FileAccess.file_exists(folder+"/paint.png"),"Saving under the same name did not replace the version"): return false
	if not check(doc.save_version("Wider lake!").is_empty() and doc.versions().size() == 2 and DirAccess.dir_exists_absolute(folder+"_2"),"A second version with a like name did not get a folder of its own"): return false
	if not check(doc.delete_version(folder+"_2").is_empty() and doc.versions().size() == 1 and not DirAccess.dir_exists_absolute(folder+"_2"),"Deleting a version left it"): return false
	if not check(not doc.delete_version(COPY).is_empty() and FileAccess.file_exists(COPY+"/layout.png"),"A folder that is not a version was deleted"): return false
	if not check(MapDocument._folder_name("Big Lake / North") == "big_lake_north" and MapDocument._folder_name("con") == "version_con" and MapDocument._folder_name("¿?") == "version","Version folder names are wrong"): return false
	# Two Lakes comes with its original as a version, which opens with no problems.
	var shipped := MapDocument.new()
	shipped.open(MapDocument.MAPS[0])
	var first := shipped.version_named("Original Two Lakes")
	if not check(not first.is_empty() and shipped.open_version(first.folder).is_empty() and shipped.problems().is_empty(),"Two Lakes' original version is missing or does not open cleanly"): return false
	_remove_tree(COPY)
	return true

# Deletes a folder in user:// and all that is in it.
func _remove_tree(path: String) -> void:
	var listing := DirAccess.open(path)
	if listing == null: return
	listing.include_hidden = true
	for folder in listing.get_directories(): _remove_tree(path+"/"+folder)
	for file in listing.get_files(): DirAccess.remove_absolute(ProjectSettings.globalize_path(path+"/"+file))
	DirAccess.remove_absolute(ProjectSettings.globalize_path(path))

# Presses a key as the player would, through the window: the menus' shortcuts and the editor's own keys.
func press(key: Key, ctrl := false, shift := false) -> void:
	for down in [true,false]:
		var event := InputEventKey.new()
		event.keycode = key
		event.physical_keycode = key
		event.ctrl_pressed = ctrl
		event.shift_pressed = shift
		event.pressed = down
		root.push_input(event)

func _checked(editor: Node, menu: String, command: int) -> bool:
	var popup: PopupMenu = editor.get_node("%Menu/"+menu)
	return popup.is_item_checked(popup.get_item_index(command))

func settle(preview) -> bool:
	var waited := 0
	await process_frame
	while (preview.busy() or not preview.status.is_empty()) and waited < 3000:
		await process_frame
		waited += 1
	return check(waited < 3000,"The preview never caught up")
