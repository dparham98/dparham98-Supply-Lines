extends Node3D
## The map editor (docs/MAP_EDITOR.md): Two Lakes as the game draws it, with brushes for its tiles (the kinds of
## ground the game plays on) and its textures (how the ground looks), undo, a mirror for the map's two sides, a
## list of problems, and Save and bake, which builds everything the game reads. Open it from the main menu (in a run
## from the Godot editor) or press F6 on scenes/editor/map_editor.tscn.
const MapDocument := preload("res://scripts/editor/map_document.gd")
const MapLayout := preload("res://scripts/tools/map_layout.gd")
const MapBake := preload("res://scripts/editor/map_bake.gd")
const MENU := "res://scenes/ui/main_menu.tscn"
const Kind := MapDocument.Kind
## The tiles in the palette, in order; keys 1 to 7 pick them.
const TILES: Array[int] = [Kind.GRASS, Kind.DESERT, Kind.FOREST, Kind.WATER, Kind.MOUNTAIN, Kind.COAL, Kind.MINE_SITE]
const TILE_NAMES := {Kind.GRASS: "Grass", Kind.DESERT: "Desert", Kind.FOREST: "Forest", Kind.WATER: "Water",
	Kind.MOUNTAIN: "Mountain", Kind.COAL: "Coal", Kind.MINE_SITE: "Mine site", Kind.ORE: "Ore"}
## The textures, in the order of Terrain3DBaker.Tex.
const TEXTURE_NAMES: Array[String] = ["Grass", "Flowering grass", "Forest floor", "Sand", "Stony sand",
	"Cracked earth", "Cliff", "Scree", "Dirt", "Snow", "Coal", "Stone"]
const FACINGS: Array[Vector2i] = [Vector2i(0,1), Vector2i(-1,0), Vector2i(0,-1), Vector2i(1,0)]
const FACING_NAMES: Array[String] = ["south", "west", "north", "east"]
const MIN_RADIUS := 0.5
const MAX_RADIUS := 40.0
## A texture brush held still keeps laying paint down, this often.
const SPRAY_SECONDS := 0.06

@onready var terrain: Terrain3D = $Terrain3D
@onready var preview = $Preview
@onready var forest = $Forest
@onready var overlay: Decal = $Overlay
@onready var cursor: Decal = $BrushCursor
@onready var rig = $CameraRig
@onready var baking = $Bake
@onready var markers: Node3D = $Markers
var doc := MapDocument.new()

## "tiles" or "textures".
var layer := "tiles"
var tile_kind: int = Kind.GRASS
## A Terrain3DBaker.Tex, or -1 for the brush that wipes paint off.
var texture := 0
## "brush" or "fill"; the Mine site tile has its own stamp.
var tool := "brush"
var radius := 4.0
var square := false
var strength := 0.6
var hardness := 0.5
var facing := Vector2i(0,1)
var painting := false
## Where the pointer is on the map, in metres from its north-west corner, or INF off it.
var hover := Vector2.INF
var _last_dab := Vector2.INF
var _since_dab := 0.0
var _problems: Array[Dictionary] = []
var _problems_due := true
var _note_left := 0.0
var _rings: Array[ImageTexture] = []

func _ready() -> void:
	_rings = [_ring(false),_ring(true)]
	_connect_ui()
	doc.history_changed.connect(_refresh_title)
	doc.cells_changed.connect(func(_area): _problems_due = true)
	preview.status_changed.connect(func(_text): _refresh_status())
	baking.progressed.connect(_on_bake_progress)
	baking.finished.connect(_on_bake_finished)
	open_map(MapDocument.MAPS[0])
	_select_tile(Kind.GRASS)
	# The game's camera is orthographic and stands far back: Terrain3D keeps its finest mesh where it looks.
	terrain.set_clipmap_target(rig)

## Opens a map from MapDocument.MAPS.
func open_map(entry: Dictionary) -> void:
	preview.finish()
	var error := doc.open(entry)
	if not error.is_empty():
		_message("The map could not be opened", error)
		return
	var directory: String = entry.folder+"/terrain3d"
	if terrain.data_directory != directory:
		terrain.material = load(directory+"/material.tres")
		terrain.assets = load(directory+"/assets.tres")
		terrain.data_directory = directory
	overlay.open(doc)
	forest.open(doc)
	preview.open(doc)
	%Minimap.texture = overlay.solid_picture
	_place_markers()
	_problems_due = true
	_refresh_title()

func _connect_ui() -> void:
	%Save.pressed.connect(save)
	%Bake.pressed.connect(save_and_bake)
	%Play.pressed.connect(play)
	%Undo.pressed.connect(undo)
	%Redo.pressed.connect(redo)
	%MainMenu.pressed.connect(leave)
	%LeaveDialog.confirmed.connect(func(): get_tree().change_scene_to_file(MENU))
	%Mirror.item_selected.connect(_set_mirror)
	%Overlay.toggled.connect(_set_overlay)
	%TilesTab.pressed.connect(_set_layer.bind("tiles"))
	%TexturesTab.pressed.connect(_set_layer.bind("textures"))
	for button in %Tiles.get_children(): button.pressed.connect(_select_tile.bind(int(button.get_meta("kind"))))
	for button in %Textures.get_children(): button.pressed.connect(_select_texture.bind(int(button.get_meta("texture"))))
	%ToolBrush.pressed.connect(_set_tool.bind("brush"))
	%ToolFill.pressed.connect(_set_tool.bind("fill"))
	%ShapeCircle.pressed.connect(_set_square.bind(false))
	%ShapeSquare.pressed.connect(_set_square.bind(true))
	%Size.value_changed.connect(_set_setting.bind("radius"))
	%Strength.value_changed.connect(_set_setting.bind("strength"))
	%Hardness.value_changed.connect(_set_setting.bind("hardness"))
	for i in range(FACINGS.size()): get_node("%Facing"+str(i)).pressed.connect(_set_facing.bind(FACINGS[i]))
	%Problems.item_activated.connect(_go_to_problem)
	%Problems.item_selected.connect(_go_to_problem)
	%ShowLog.pressed.connect(_show_log)
	%Canvas.gui_input.connect(_on_canvas_input)
	%Canvas.mouse_exited.connect(func(): hover = Vector2.INF; _update_cursor())
	%Minimap.gui_input.connect(_on_minimap_input)
	%Minimap.draw.connect(_draw_minimap_view)

# --- Palette ------------------------------------------------------------------------------------------------------

func _set_mirror(index: int) -> void:
	doc.mirror = index
	_sync_ui()

func _set_overlay(on: bool) -> void:
	overlay.visible = on
	_sync_ui()

func _set_tool(new_tool: String) -> void:
	if layer == "tiles" and tool != "site": tool = new_tool
	_sync_ui()

func _set_square(on: bool) -> void:
	square = on
	_sync_ui()

func _set_setting(value: float, setting: String) -> void:
	set(setting,value)
	_sync_ui()

func _set_facing(new_facing: Vector2i) -> void:
	facing = new_facing
	_sync_ui()

func _show_log() -> void:
	%BakeLog.text = baking.output if not baking.output.is_empty() else "Nothing has been baked yet."
	%LogDialog.popup_centered()

func _set_layer(new_layer: String) -> void:
	layer = new_layer
	if layer == "textures" and tool == "site": tool = "brush"
	if layer == "tiles" and tile_kind == Kind.MINE_SITE: tool = "site"
	_sync_ui()

func _select_tile(kind: int) -> void:
	tile_kind = kind
	layer = "tiles"
	if kind == Kind.MINE_SITE: tool = "site"
	elif tool == "site": tool = "brush"
	_sync_ui()

func _select_texture(index: int) -> void:
	texture = index
	layer = "textures"
	if tool != "brush": tool = "brush"
	_sync_ui()

func _sync_ui() -> void:
	var tiles := layer == "tiles"
	%TilesTab.button_pressed = tiles
	%TexturesTab.button_pressed = not tiles
	%Tiles.visible = tiles
	%Textures.visible = not tiles
	for button in %Tiles.get_children(): button.button_pressed = tiles and int(button.get_meta("kind")) == tile_kind
	for button in %Textures.get_children(): button.button_pressed = not tiles and int(button.get_meta("texture")) == texture
	%ToolRow.visible = tiles and tool != "site"
	%ToolBrush.button_pressed = tool == "brush"
	%ToolFill.button_pressed = tool == "fill"
	%BrushBox.visible = tool == "brush"
	%ShapeCircle.button_pressed = not square
	%ShapeSquare.button_pressed = square
	%Size.set_value_no_signal(radius)
	%SizeValue.text = "%s m across" % _metres(radius*2.0)
	%StrengthRow.visible = not tiles
	%HardnessRow.visible = not tiles
	%Strength.set_value_no_signal(strength)
	%StrengthValue.text = "%d%%" % roundi(strength*100.0)
	%Hardness.set_value_no_signal(hardness)
	%HardnessValue.text = "%d%%" % roundi(hardness*100.0)
	%SiteBox.visible = tool == "site"
	for i in range(FACINGS.size()): get_node("%Facing"+str(i)).button_pressed = FACINGS[i] == facing
	%Mirror.select(doc.mirror)
	%Hint.text = _hint()
	markers.get_node("Mines").visible = overlay.visible
	_update_cursor()

func _metres(value: float) -> String:
	return str(int(value)) if is_equal_approx(value,roundf(value)) else "%.1f" % value

func _hint() -> String:
	if tool == "site":
		return "Click to cut a mine site into the rock, looking %s (R turns it). It brings its own rock and clears the ground in front of it. Right-click a site to fill it in." % FACING_NAMES[FACINGS.find(facing)]
	if tool == "fill":
		return "Click to fill a connected patch of one kind of ground with %s. Mine sites are never filled. Right-click picks up the tile under the pointer." % TILE_NAMES[tile_kind]
	if layer == "tiles":
		return "Paint %s with the left button. Tiles are what the game plays on: where units walk, what blocks them and what can be gathered. Mine sites are left alone. Right-click picks up the tile under the pointer." % TILE_NAMES[tile_kind]
	if texture < 0:
		return "Wipe brushed textures off, back to the ground the bake works out from the tiles. Right-click picks up a texture."
	return "Brush %s onto the ground with the left button; hold still to lay on more. Textures only change how the ground looks. Right-click picks up the texture under the pointer." % TEXTURE_NAMES[texture]

# --- Pointer and brushes ------------------------------------------------------------------------------------------

func _on_canvas_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		hover = _pick(event.position)
		_update_cursor()
		if painting and hover != Vector2.INF: _stroke_to(hover)
		_show_cursor_info()
	elif event is InputEventMouseButton:
		if event.pressed and event.ctrl_pressed and event.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
			_resize(1 if event.button_index == MOUSE_BUTTON_WHEEL_UP else -1)
			%Canvas.accept_event()
		elif event.button_index == MOUSE_BUTTON_LEFT:
			if event.pressed: _press()
			else: _release()
			%Canvas.accept_event()
		elif event.button_index == MOUSE_BUTTON_RIGHT and event.pressed:
			if tool == "site": _remove_site()
			else: _pick_up()
			%Canvas.accept_event()

# The point of the ground under a place on the screen, in metres from the map's north-west corner.
func _pick(screen: Vector2) -> Vector2:
	var camera := get_viewport().get_camera_3d()
	if camera == null: return Vector2.INF
	var from := camera.project_ray_origin(screen)
	var direction := camera.project_ray_normal(screen)
	var hit := terrain.get_intersection(from,direction,false)
	if not is_finite(hit.x) or absf(hit.x) > 1e6:
		var flat = Plane(Vector3.UP,0).intersects_ray(from,direction)
		if flat == null: return Vector2.INF
		hit = flat
	return Vector2(hit.x+MapDocument.SIZE*0.5,hit.z+MapDocument.SIZE*0.5)

func _press() -> void:
	if hover == Vector2.INF: return
	var cell := Vector2i(hover.floor())
	if tool == "site":
		doc.begin_stroke("cells")
		var refused := doc.place_site(cell,facing)
		doc.end_stroke()
		if not refused.is_empty(): _note(refused)
		return
	if tool == "fill" and layer == "tiles":
		doc.begin_stroke("cells")
		doc.fill_tiles(cell,tile_kind)
		doc.end_stroke()
		return
	doc.begin_stroke("cells" if layer == "tiles" else "paint")
	painting = true
	_dab(hover)
	_last_dab = hover

func _release() -> void:
	if not painting: return
	painting = false
	doc.end_stroke()

# Dabs along the way from the last dab, a set step apart, so a fast stroke leaves no gaps.
func _stroke_to(point: Vector2) -> void:
	var step := maxf(radius*(0.5 if layer == "tiles" else 0.3),0.35)
	var way := point-_last_dab
	var count := floori(way.length()/step)
	for i in range(1,count+1): _dab(_last_dab+way*(float(i)/count*(count*step/way.length())))
	if count > 0: _last_dab += way.normalized()*count*step

func _dab(point: Vector2) -> void:
	_since_dab = 0.0
	if layer == "tiles":
		doc.brush_tiles(point,radius,square,tile_kind)
		return
	# A stroke across a point lays down about `strength` of the texture: each dab a share of it.
	var dabs := maxf(2.0*radius/maxf(radius*0.3,0.35),1.0)
	var amount := 1.0 if strength >= 0.999 else 1.0-pow(1.0-strength,1.0/dabs)
	doc.brush_paint(point,radius,square,texture,amount,hardness)

func _process(delta: float) -> void:
	_since_dab += delta
	if painting and layer == "textures" and hover != Vector2.INF and _since_dab >= SPRAY_SECONDS: _dab(hover)
	if _problems_due and not painting:
		_problems_due = false
		_refresh_problems()
	if _note_left > 0.0:
		_note_left -= delta
		if _note_left <= 0.0: _refresh_status()
	%Minimap.queue_redraw()

func _resize(direction: int) -> void:
	radius = clampf(radius*(1.25 if direction > 0 else 0.8),MIN_RADIUS,MAX_RADIUS)
	radius = roundf(radius*2.0)*0.5
	_sync_ui()

# Right-click: the tile or the texture under the pointer becomes the brush's.
func _pick_up() -> void:
	if hover == Vector2.INF: return
	if layer == "tiles":
		var kind := doc.kind_at(Vector2i(hover.floor()))
		if kind in TILES: _select_tile(kind)
		return
	var painted: Array = doc.paint_at(Vector2i(MapDocument.pixel_at(hover).round()))
	if not painted.is_empty():
		_select_texture(int(painted[0]))
		return
	var shown: Vector3 = terrain.data.get_texture_id(_world(hover))
	_select_texture(int(shown.x if shown.z < 0.5 else shown.y))

func _remove_site() -> void:
	if hover == Vector2.INF: return
	doc.begin_stroke("cells")
	if not doc.remove_site(Vector2i(hover.floor())).has_area(): _note("No mine site under the pointer")
	doc.end_stroke()

func _world(point: Vector2) -> Vector3:
	return Vector3(point.x-MapDocument.SIZE*0.5,0,point.y-MapDocument.SIZE*0.5)

func _update_cursor() -> void:
	cursor.visible = hover != Vector2.INF and is_inside_tree()
	if not cursor.visible: return
	if tool == "site":
		var block := MapDocument.site_block(Vector2i(hover.floor()),facing)
		var centre := Vector2(block.position)+Vector2(block.size)*0.5
		cursor.position = _world(centre)
		cursor.size = Vector3(block.size.x,cursor.size.y,block.size.y)
		cursor.texture_albedo = _rings[1]
		cursor.modulate = MapLayout.PALETTE[Kind.MINE_SITE]
		return
	cursor.position = _world(hover)
	var across := radius*2.0 if tool == "brush" else 1.0
	cursor.size = Vector3(across,cursor.size.y,across)
	cursor.texture_albedo = _rings[1 if square or tool == "fill" else 0]
	cursor.modulate = MapLayout.PALETTE[tile_kind].lightened(0.25) if layer == "tiles" else Color(1,1,1)

# The brush's outline, cast on the ground: a ring or a square frame, faintly filled.
func _ring(frame: bool) -> ImageTexture:
	const SIDE := 128
	var image := Image.create_empty(SIDE,SIDE,false,Image.FORMAT_RGBA8)
	for y in range(SIDE):
		for x in range(SIDE):
			var offset := (Vector2(x,y)+Vector2(0.5,0.5))/(SIDE*0.5)-Vector2.ONE
			var away := maxf(absf(offset.x),absf(offset.y)) if frame else offset.length()
			var alpha := 0.0
			if away <= 1.0: alpha = 0.95 if away > 0.92 else 0.14
			image.set_pixel(x,y,Color(1,1,1,alpha))
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)

# --- History, saving, baking --------------------------------------------------------------------------------------

func undo() -> void:
	_release()
	doc.undo()

func redo() -> void:
	_release()
	doc.redo()

## Saves the layout and the paint. Returns whether it worked.
func save() -> bool:
	_release()
	var error := doc.save()
	if not error.is_empty():
		_message("The map was not saved",error)
		return false
	_note("Saved. Save and bake to play it.")
	return true

## Saves, then bakes everything the game reads from what was saved.
func save_and_bake() -> void:
	if baking.running:
		_note("A bake is already running")
		return
	if not MapBake.available():
		_message("This run can't bake","Baking runs the map tools in Godot processes of their own. Open the map editor from the Godot editor (F6 on scenes/editor/map_editor.tscn) to bake.")
		return
	_refresh_problems()
	for problem in _problems:
		if problem.text.begins_with("Mine site at") and problem.text.ends_with("until it is."):
			_message("The map can't be baked yet","A mine site is broken: %s Use the Mine site tile to cut it again or fill it in." % problem.text)
			return
	if not save(): return
	baking.start(doc.map)
	_refresh_title()

func _on_bake_progress(step: int, steps: int, text: String) -> void:
	%BakeState.text = "Baking %d/%d: %s…" % [step,steps,text]
	_refresh_title()

func _on_bake_finished(ok: bool, message: String) -> void:
	%BakeState.text = message
	_refresh_title()
	if not ok: _message("The bake stopped",message)

## Plays the map in the sandbox: no opponent. It plays what was last baked.
func play() -> void:
	if doc.modified or baking.running or doc.ground_stale():
		_message("Bake first","The game plays the map as it was last baked. Save and bake, then play it.")
		return
	var setup = get_node_or_null("/root/MatchSetup")
	if setup == null or not setup.start("sandbox"):
		_message("The map could not be started","The match setup is not running.")

func leave() -> void:
	if baking.running:
		_message("A bake is running","Wait for the bake to finish before leaving: the map's files are being written.")
		return
	if doc.modified: %LeaveDialog.popup_centered()
	else: get_tree().change_scene_to_file(MENU)

func _unhandled_key_input(event: InputEvent) -> void:
	if not event.pressed or event.echo: return
	var key: Key = event.keycode
	var handled := true
	if event.ctrl_pressed:
		if key == KEY_Z and event.shift_pressed: redo()
		elif key == KEY_Z: undo()
		elif key == KEY_Y: redo()
		elif key == KEY_S: save()
		elif key == KEY_B: save_and_bake()
		else: handled = false
	elif key >= KEY_1 and key < KEY_1+TILES.size(): _select_tile(TILES[key-KEY_1])
	elif key == KEY_TAB: _set_layer("textures" if layer == "tiles" else "tiles")
	elif key == KEY_B: _set_tool("brush")
	elif key == KEY_F: _set_tool("fill")
	elif key == KEY_BRACKETLEFT: _resize(-1)
	elif key == KEY_BRACKETRIGHT: _resize(1)
	elif key == KEY_G: %Overlay.button_pressed = not %Overlay.button_pressed
	elif key == KEY_M: _set_mirror((doc.mirror+1)%3)
	elif key == KEY_R: _set_facing(FACINGS[(FACINGS.find(facing)+1)%FACINGS.size()])
	else: handled = false
	if handled: get_viewport().set_input_as_handled()

# --- Readouts -----------------------------------------------------------------------------------------------------

func _refresh_title() -> void:
	%MapName.text = str(doc.map.get("name","")) + ("  •  unsaved" if doc.modified else "")
	%Undo.disabled = not doc.can_undo()
	%Redo.disabled = not doc.can_redo()
	%Bake.disabled = baking.running
	%Bake.text = "Baking…" if baking.running else "Save and bake"
	%Play.disabled = baking.running
	_refresh_status()

func _refresh_status() -> void:
	if _note_left > 0.0: return
	var busy: String = preview.status
	if busy.is_empty() and doc.ground_stale(): busy = "Saved but not baked: the game still plays the map as last baked."
	%Status.text = busy if not busy.is_empty() else doc.summary()

func _note(text: String) -> void:
	%Status.text = text
	_note_left = 3.5

func _show_cursor_info() -> void:
	if hover == Vector2.INF:
		%Cursor.text = ""
		return
	var cell := Vector2i(hover.floor())
	var kind := doc.kind_at(cell)
	if kind < 0:
		%Cursor.text = "Off the map"
		return
	var shown: Vector3 = terrain.data.get_texture_id(_world(hover))
	var looks := TEXTURE_NAMES[int(shown.x)] if shown.x >= 0 and shown.x < TEXTURE_NAMES.size() else ""
	if shown.z > 0.15 and shown.y >= 0 and shown.y < TEXTURE_NAMES.size() and int(shown.y) != int(shown.x): looks += " and "+TEXTURE_NAMES[int(shown.y)].to_lower()
	var painted: Array = doc.paint_at(Vector2i(MapDocument.pixel_at(hover).round()))
	%Cursor.text = "%d, %d   %s   looks like %s%s" % [cell.x,cell.y,TILE_NAMES.get(kind,"?"),looks.to_lower(),"  (brushed)" if not painted.is_empty() else ""]

func _refresh_problems() -> void:
	_problems = doc.problems()
	%Problems.clear()
	for problem in _problems: %Problems.add_item(problem.text)
	%ProblemsTitle.text = "PROBLEMS  (%d)" % _problems.size() if not _problems.is_empty() else "PROBLEMS"
	%NoProblems.visible = _problems.is_empty()
	%Problems.visible = not _problems.is_empty()

func _go_to_problem(index: int) -> void:
	if index < 0 or index >= _problems.size(): return
	var cell: Vector2i = _problems[index].cell
	if cell.x >= 0: rig.focus_position(_world(Vector2(cell)+Vector2(0.5,0.5)),70.0)

func _message(title: String, text: String) -> void:
	%Message.title = title
	%Message.dialog_text = text
	%Message.popup_centered()

# Names over the starts, and over the mines (with the overlay), from the playable scene.
func _place_markers() -> void:
	for group in markers.get_children():
		for child in group.get_children(): child.free()
	for start in doc.starts:
		var words: String = start.name.capitalize().replace("Start","").strip_edges()
		_marker(markers.get_node("Starts"),words.capitalize()+" start",start.cell,Color(1.0,0.92,0.7),0.11)
	for mine in doc.mines: _marker(markers.get_node("Mines"),"Mine",mine.cell,Color(1.0,0.75,0.45),0.07)

func _marker(group: Node3D, text: String, cell: Vector2i, colour: Color, size: float) -> void:
	var label := Label3D.new()
	label.text = text
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.no_depth_test = true
	label.fixed_size = true
	label.pixel_size = size*0.01
	label.font_size = 48
	label.outline_size = 12
	label.modulate = colour
	label.position = _world(Vector2(cell)+Vector2(0.5,0.5))+Vector3(0,4,0)
	group.add_child(label)

# --- Minimap ------------------------------------------------------------------------------------------------------

func _on_minimap_input(event: InputEvent) -> void:
	var held: bool = event is InputEventMouseMotion and event.button_mask & MOUSE_BUTTON_MASK_LEFT
	if (event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT) or held:
		var size: Vector2 = %Minimap.size
		var point: Vector2 = (event.position/size).clamp(Vector2.ZERO,Vector2.ONE)*MapDocument.SIZE
		rig.focus_position(_world(point))
		%Minimap.accept_event()

# The camera's view on the minimap: where the corners of the screen meet the ground.
func _draw_minimap_view() -> void:
	var screen := get_viewport().get_visible_rect().size
	var corners := PackedVector2Array()
	for corner in [Vector2.ZERO,Vector2(screen.x,0),screen,Vector2(0,screen.y),Vector2.ZERO]:
		var ground = rig.ground_point(corner)
		if ground == null: return
		corners.append((Vector2(ground.x,ground.z)+Vector2.ONE*MapDocument.SIZE*0.5)/MapDocument.SIZE*%Minimap.size)
	%Minimap.draw_polyline(corners,Color(1,1,1,0.9),1.5)
