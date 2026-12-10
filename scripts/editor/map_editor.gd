extends Node3D
## The map editor (docs/MAP_EDITOR.md), laid out after StarCraft II's terrain editor: Two Lakes as the game draws it,
## a menu bar and a toolbar along the top, the Terrain Palette on the left (tools, brush and items), the minimap,
## the map's problems and the bake on the right, and a status bar below. It has four layers: Tiles (the kinds of
## ground the game plays on), Textures (how the ground looks), Mines (the iron in each mine site's mine) and Regions
## (the dam channels), with undo, a mirror for the map's two sides, and Save and Bake, which builds everything the
## game reads. Open it from the main menu (in a run from the Godot editor) or press F6 on
## scenes/editor/map_editor.tscn.
const MapDocument := preload("res://scripts/editor/map_document.gd")
const MapLayout := preload("res://scripts/tools/map_layout.gd")
const MapBake := preload("res://scripts/editor/map_bake.gd")
const MapMarkers := preload("res://scripts/editor/map_markers.gd")
const MENU := "res://scenes/ui/main_menu.tscn"
const EDITOR_SCENE := "res://scenes/editor/map_editor.tscn"
const Kind := MapDocument.Kind
const Shape := MapDocument.Shape
enum Layer { TILES, TEXTURES, MINES, REGIONS }
enum Tool { PAINT, FILL, ERASE, PICK }
const LAYER_NAMES: Array[String] = ["Tiles", "Textures", "Mines", "Regions"]
const SHAPE_NAMES: Array[String] = ["Circle", "Square", "Diamond"]
const MIRROR_NAMES: Array[String] = ["No mirror", "Mirror left to right", "Mirror turned"]
## The tiles in the palette, in order; keys 1 to 7 pick them.
const TILES: Array[int] = [Kind.GRASS, Kind.DESERT, Kind.FOREST, Kind.WATER, Kind.MOUNTAIN, Kind.COAL, Kind.MINE_SITE]
const TILE_NAMES := {Kind.GRASS: "Grass", Kind.DESERT: "Desert", Kind.FOREST: "Forest", Kind.WATER: "Water",
	Kind.MOUNTAIN: "Mountain", Kind.COAL: "Coal", Kind.MINE_SITE: "Mine site", Kind.ORE: "Ore"}
## The textures, in the order of Terrain3DBaker.Tex; the keys along the top row pick them.
const TEXTURE_NAMES: Array[String] = ["Grass", "Flowering grass", "Forest floor", "Sand", "Stony sand",
	"Cracked earth", "Cliff", "Scree", "Dirt", "Snow", "Coal", "Stone"]
const ITEM_KEYS: Array[Key] = [KEY_1, KEY_2, KEY_3, KEY_4, KEY_5, KEY_6, KEY_7, KEY_8, KEY_9, KEY_0, KEY_MINUS, KEY_EQUAL]
const FACINGS: Array[Vector2i] = [Vector2i(0,1), Vector2i(-1,0), Vector2i(0,-1), Vector2i(1,0)]
const FACING_NAMES: Array[String] = ["south", "west", "north", "east"]
const MIN_RADIUS := 0.5
const MAX_RADIUS := 40.0
## A texture brush held still keeps laying paint down, this often.
const SPRAY_SECONDS := 0.06
const CHANNEL_COLOUR := Color(0.35,0.85,1.0)
## Frames a second while the editor's window has the focus, and while it is in the background. The whole map's
## forest is often in view, so an uncapped editor would keep the graphics card and a core busy for nothing.
const FOCUSED_FPS := 60
const BACKGROUND_FPS := 15
const ERASE_COLOUR := Color(1.0,0.45,0.4)

## What the menus do. Each has a menu entry in MENUS, most with a shortcut.
enum Command { SAVE, BAKE, SAVE_VERSION, OPEN_VERSION, TEST, BAKE_LOG, EXIT, UNDO, REDO, MIRROR_NONE,
	MIRROR_LEFT_RIGHT, MIRROR_TURNED, MIRROR_NEXT, DELETE_CHANNEL, SHOW_TILES, SHOW_GRID, SHOW_LABELS, LAYER_TILES,
	LAYER_TEXTURES, LAYER_MINES, LAYER_REGIONS, LAYER_NEXT, TOOL_PAINT, TOOL_FILL, TOOL_ERASE, TOOL_PICK,
	SHAPE_CIRCLE, SHAPE_SQUARE, SHAPE_DIAMOND, SHAPE_NEXT, BIGGER, SMALLER, STRONGER, WEAKER, TURN_SITE, SHORTCUTS,
	ABOUT }
## The menu bar: for each menu, its entries as [command, text, key, "check" or "radio"]; [] is a separator. The
## keys are the editor's shortcuts, and the Keyboard Shortcuts window lists them from here.
const MENUS := {
	"File": [[Command.SAVE, "Save", KEY_MASK_CTRL | KEY_S], [Command.BAKE, "Save and Bake", KEY_MASK_CTRL | KEY_B], [],
		[Command.SAVE_VERSION, "Save Version…", KEY_MASK_CTRL | KEY_MASK_SHIFT | KEY_S],
		[Command.OPEN_VERSION, "Open Version…", KEY_MASK_CTRL | KEY_O], [],
		[Command.TEST, "Test Map", KEY_MASK_CTRL | KEY_F9], [Command.BAKE_LOG, "Bake Log", 0], [],
		[Command.EXIT, "Exit to Main Menu", KEY_MASK_CTRL | KEY_Q]],
	"Edit": [[Command.UNDO, "Undo", KEY_MASK_CTRL | KEY_Z], [Command.REDO, "Redo", KEY_MASK_CTRL | KEY_Y], [],
		[Command.MIRROR_NONE, "No Mirror", 0, "radio"], [Command.MIRROR_LEFT_RIGHT, "Mirror Left to Right", 0, "radio"],
		[Command.MIRROR_TURNED, "Mirror Turned", 0, "radio"], [Command.MIRROR_NEXT, "Next Mirror", KEY_M], [],
		[Command.DELETE_CHANNEL, "Delete Dam Channel", KEY_DELETE]],
	"View": [[Command.SHOW_TILES, "Tile Colours", KEY_P, "check"], [Command.SHOW_GRID, "Grid", KEY_G, "check"],
		[Command.SHOW_LABELS, "Labels", KEY_L, "check"]],
	"Terrain": [[Command.LAYER_TILES, "Tiles Layer", KEY_MASK_CTRL | KEY_1, "radio"],
		[Command.LAYER_TEXTURES, "Textures Layer", KEY_MASK_CTRL | KEY_2, "radio"],
		[Command.LAYER_MINES, "Mines Layer", KEY_MASK_CTRL | KEY_3, "radio"],
		[Command.LAYER_REGIONS, "Regions Layer", KEY_MASK_CTRL | KEY_4, "radio"], [Command.LAYER_NEXT, "Next Layer", KEY_TAB], [],
		[Command.TOOL_PAINT, "Paint", KEY_B, "radio"], [Command.TOOL_FILL, "Fill", KEY_F, "radio"],
		[Command.TOOL_ERASE, "Erase", KEY_E, "radio"], [Command.TOOL_PICK, "Pick", KEY_I, "radio"], [],
		[Command.SHAPE_CIRCLE, "Round Brush", 0, "radio"], [Command.SHAPE_SQUARE, "Square Brush", 0, "radio"],
		[Command.SHAPE_DIAMOND, "Diamond Brush", 0, "radio"], [Command.SHAPE_NEXT, "Next Brush Shape", KEY_S],
		[Command.BIGGER, "Bigger Brush", KEY_BRACKETRIGHT], [Command.SMALLER, "Smaller Brush", KEY_BRACKETLEFT],
		[Command.STRONGER, "More Strength", KEY_MASK_SHIFT | KEY_BRACKETRIGHT],
		[Command.WEAKER, "Less Strength", KEY_MASK_SHIFT | KEY_BRACKETLEFT], [],
		[Command.TURN_SITE, "Turn Mine Site", KEY_R]],
	"Help": [[Command.SHORTCUTS, "Keyboard Shortcuts", KEY_F1], [Command.ABOUT, "About the Map Editor", 0]],
}
## Shortcuts with no menu entry, for the Keyboard Shortcuts window.
const OTHER_KEYS: Array = [["Pick up what is under the pointer", "Right-click"],
	["Choose a tile, texture or mine", "1 to 9, 0, - and ="], ["Brush size", "Ctrl+wheel"],
	["Brush strength", "Shift+wheel"], ["Redo", "Ctrl+Shift+Z"], ["Stop drawing a dam channel", "Escape"],
	["Delete a version (in Open Version)", "Delete"],
	["Pan", "Arrow keys (Shift for faster), or drag with the middle button"], ["Zoom", "Wheel"],
	["Whole map", "O"], ["Look somewhere", "Click or drag on the minimap"]]

@onready var terrain: Terrain3D = $Terrain3D
@onready var preview = $Preview
@onready var forest = $Forest
@onready var overlay: Decal = $Overlay
@onready var cursor: Decal = $BrushCursor
@onready var grid = $Grid
@onready var markers = $Markers
@onready var rig = $CameraRig
@onready var baking = $Bake
var doc := MapDocument.new()

var layer: int = Layer.TILES
var tool: int = Tool.PAINT
var tile_kind: int = Kind.GRASS
## A Terrain3DBaker.Tex.
var texture := 0
## The mine tier the Mines layer gives a site's mine, as an index into MapDocument.TIERS.
var tier := 1
var shape: int = Shape.CIRCLE
## The brush's radius, in metres.
var radius := 4.0
## How much of a texture one stroke lays on, from 0 to 1.
var strength := 0.6
## How far in from its edge a texture brush fades, from 0 (evenly to the edge) to 1 (from the middle).
var falloff := 0.5
var facing := Vector2i(0,1)
## The dam channel chosen on the Regions layer, as its index in the document, or -1.
var chosen_channel := -1
var painting := false
## Where the pointer is on the map, in metres from its north-west corner, or INF off it.
var hover := Vector2.INF
var _drag_from := Vector2i(-1,-1)
var _last_dab := Vector2.INF
var _since_dab := 0.0
var _problems: Array[Dictionary] = []
var _problems_due := true
var _note_left := 0.0
var _cursor_textures := {}
## The versions Open Version lists, as MapDocument.versions() gives them, and their tile pictures by folder.
var _versions: Array[Dictionary] = []
var _version_pictures := {}
## Which menu holds each command.
var _menu_of := {}
# The frame cap the editor found, put back when it closes.
var _fps_before := 0

func _ready() -> void:
	_build_menus()
	_connect_ui()
	%HelpText.text = _shortcuts_text()
	doc.history_changed.connect(_refresh_title)
	doc.cells_changed.connect(func(_area): _problems_due = true)
	doc.objects_changed.connect(_on_objects_changed)
	preview.status_changed.connect(func(_text): _refresh_status())
	baking.progressed.connect(_on_bake_progress)
	baking.finished.connect(_on_bake_finished)
	grid.terrain = terrain
	markers.terrain = terrain
	open_map(MapDocument.MAPS[0])
	_select_tile(Kind.GRASS)
	# The game's camera is orthographic and stands far back: Terrain3D keeps its finest mesh where it looks.
	terrain.set_clipmap_target(rig)
	_fps_before = Engine.max_fps
	Engine.max_fps = FOCUSED_FPS if get_window().has_focus() or DisplayServer.get_name() == "headless" else BACKGROUND_FPS

func _notification(what: int) -> void:
	if not is_node_ready(): return
	if what == NOTIFICATION_APPLICATION_FOCUS_IN: Engine.max_fps = FOCUSED_FPS
	elif what == NOTIFICATION_APPLICATION_FOCUS_OUT: Engine.max_fps = BACKGROUND_FPS

func _exit_tree() -> void:
	Engine.max_fps = _fps_before
	get_window().title = str(ProjectSettings.get_setting("application/config/name","Supply Lines"))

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
	markers.open(doc)
	%Minimap.texture = overlay.solid_picture
	chosen_channel = -1
	_problems_due = true
	_on_objects_changed()
	_refresh_title()

func _build_menus() -> void:
	for title in MENUS:
		var popup: PopupMenu = %Menu.get_node(title)
		popup.clear()
		for entry in MENUS[title]:
			if entry.is_empty():
				popup.add_separator()
				continue
			var command: int = entry[0]
			var kind: String = entry[3] if entry.size() > 3 else ""
			if entry[2] != 0:
				var shortcut := _shortcut(entry[2])
				shortcut.resource_name = entry[1]
				# Holding a key that changes the brush repeats it.
				var repeats: bool = command in [Command.BIGGER, Command.SMALLER, Command.STRONGER, Command.WEAKER]
				if kind == "check": popup.add_check_shortcut(shortcut,command)
				elif kind == "radio": popup.add_radio_check_shortcut(shortcut,command)
				else: popup.add_shortcut(shortcut,command,false,repeats)
			elif kind == "check": popup.add_check_item(entry[1],command)
			elif kind == "radio": popup.add_radio_check_item(entry[1],command)
			else: popup.add_item(entry[1],command)
			_menu_of[command] = popup
		popup.id_pressed.connect(run)

static func _shortcut(code: int) -> Shortcut:
	var key := InputEventKey.new()
	key.keycode = (code & KEY_CODE_MASK) as Key
	key.ctrl_pressed = code & KEY_MASK_CTRL != 0
	key.shift_pressed = code & KEY_MASK_SHIFT != 0
	key.alt_pressed = code & KEY_MASK_ALT != 0
	var shortcut := Shortcut.new()
	shortcut.events = [key]
	return shortcut

func _connect_ui() -> void:
	%Save.pressed.connect(run.bind(Command.SAVE))
	%Bake.pressed.connect(run.bind(Command.BAKE))
	%TestMap.pressed.connect(run.bind(Command.TEST))
	%SaveVersion.pressed.connect(run.bind(Command.SAVE_VERSION))
	%OpenVersion.pressed.connect(run.bind(Command.OPEN_VERSION))
	%Undo.pressed.connect(run.bind(Command.UNDO))
	%Redo.pressed.connect(run.bind(Command.REDO))
	%Help.pressed.connect(run.bind(Command.SHORTCUTS))
	%Exit.pressed.connect(run.bind(Command.EXIT))
	%LeaveDialog.confirmed.connect(func(): get_tree().change_scene_to_file(MENU))
	%Mirror.item_selected.connect(_set_mirror)
	%ShowTiles.toggled.connect(_show.bind(Command.SHOW_TILES))
	%ShowGrid.toggled.connect(_show.bind(Command.SHOW_GRID))
	%ShowLabels.toggled.connect(_show.bind(Command.SHOW_LABELS))
	for i in range(LAYER_NAMES.size()): get_node("%Layer"+LAYER_NAMES[i]).pressed.connect(_set_layer.bind(i))
	for i in range(Tool.size()): get_node("%Tool"+Tool.keys()[i].capitalize()).pressed.connect(_set_tool.bind(i))
	for i in range(SHAPE_NAMES.size()): get_node("%Shape"+SHAPE_NAMES[i]).pressed.connect(_set_shape.bind(i))
	for button in %Tiles.get_children(): button.pressed.connect(_select_tile.bind(int(button.get_meta("kind"))))
	for button in %Textures.get_children(): button.pressed.connect(_select_texture.bind(int(button.get_meta("texture"))))
	for i in range(MapDocument.TIERS.size()): %Tiers.get_child(i).pressed.connect(_select_tier.bind(i))
	for setting in ["Size","Strength","Falloff"]:
		get_node("%"+setting).value_changed.connect(_set_setting.bind(setting))
		get_node("%"+setting+"Box").value_changed.connect(_set_setting.bind(setting))
	for i in range(FACINGS.size()): get_node("%Facing"+str(i)).pressed.connect(_set_facing.bind(FACINGS[i]))
	%SiteTier.item_selected.connect(func(index: int): doc.new_mine_iron = MapDocument.TIERS[index]; _sync_ui())
	%Channels.item_selected.connect(_choose_channel.bind(true))
	%DeleteChannel.pressed.connect(run.bind(Command.DELETE_CHANNEL))
	%Problems.item_selected.connect(_go_to_problem)
	%ShowLog.pressed.connect(run.bind(Command.BAKE_LOG))
	%Canvas.gui_input.connect(_on_canvas_input)
	%Canvas.mouse_exited.connect(func(): hover = Vector2.INF; _update_cursor(); _show_cursor_info())
	%Minimap.gui_input.connect(_on_minimap_input)
	%Minimap.draw.connect(_draw_minimap)
	%SaveVersionName.text_changed.connect(_check_version_name)
	%SaveVersionDialog.register_text_enter(%SaveVersionName)
	%SaveVersionDialog.register_text_enter(%SaveVersionNote)
	%SaveVersionDialog.confirmed.connect(func(): save_version(%SaveVersionName.text,%SaveVersionNote.text))
	%VersionList.set_column_title(0,"Name")
	%VersionList.set_column_title(1,"Saved")
	%VersionList.set_column_title_alignment(0,HORIZONTAL_ALIGNMENT_LEFT)
	%VersionList.set_column_title_alignment(1,HORIZONTAL_ALIGNMENT_LEFT)
	%VersionList.set_column_expand(1,false)
	%VersionList.set_column_custom_minimum_width(1,150)
	%VersionList.item_selected.connect(_show_version)
	%VersionList.item_activated.connect(func(): %OpenVersionDialog.hide(); _open_chosen_version())
	%VersionList.gui_input.connect(_on_version_list_input)
	%OpenVersionDialog.confirmed.connect(_open_chosen_version)
	%DeleteVersion.pressed.connect(_ask_delete_version)
	%DeleteVersionDialog.confirmed.connect(func(): delete_version(str(%DeleteVersionDialog.get_meta("folder",""))))

## Carries out a Command, from its menu entry, its shortcut or its toolbar button.
func run(command: int) -> void:
	match command:
		Command.SAVE: save()
		Command.BAKE: save_and_bake()
		Command.SAVE_VERSION: _ask_save_version()
		Command.OPEN_VERSION: _ask_open_version()
		Command.TEST: play()
		Command.BAKE_LOG:
			%BakeLog.text = baking.output if not baking.output.is_empty() else "Nothing has been baked yet."
			%LogDialog.popup_centered()
		Command.EXIT: leave()
		Command.UNDO: undo()
		Command.REDO: redo()
		Command.MIRROR_NONE, Command.MIRROR_LEFT_RIGHT, Command.MIRROR_TURNED: _set_mirror(command-Command.MIRROR_NONE)
		Command.MIRROR_NEXT: _set_mirror((doc.mirror+1)%MIRROR_NAMES.size())
		Command.DELETE_CHANNEL: _delete_channel()
		Command.SHOW_TILES: _show(not overlay.visible,command)
		Command.SHOW_GRID: _show(not grid.visible,command)
		Command.SHOW_LABELS: _show(not markers.labels,command)
		Command.LAYER_TILES, Command.LAYER_TEXTURES, Command.LAYER_MINES, Command.LAYER_REGIONS: _set_layer(command-Command.LAYER_TILES)
		Command.LAYER_NEXT: _set_layer((layer+1)%LAYER_NAMES.size())
		Command.TOOL_PAINT, Command.TOOL_FILL, Command.TOOL_ERASE, Command.TOOL_PICK: _set_tool(command-Command.TOOL_PAINT)
		Command.SHAPE_CIRCLE, Command.SHAPE_SQUARE, Command.SHAPE_DIAMOND: _set_shape(command-Command.SHAPE_CIRCLE)
		Command.SHAPE_NEXT: _set_shape((shape+1)%SHAPE_NAMES.size())
		Command.BIGGER: _resize(1)
		Command.SMALLER: _resize(-1)
		Command.STRONGER: _strengthen(1)
		Command.WEAKER: _strengthen(-1)
		Command.TURN_SITE: _set_facing(FACINGS[(FACINGS.find(facing)+1)%FACINGS.size()])
		Command.SHORTCUTS: %HelpDialog.popup_centered()
		Command.ABOUT:
			_message("About the Map Editor","Brush Two Lakes' tiles (what the game plays on) and textures (how the ground looks), give its mines their iron and draw its dam channels. Save and Bake builds everything the game reads; Test Map plays it. Save Version keeps a copy to come back to with Open Version. docs/MAP_EDITOR.md tells the whole of it.")

# --- Palette ------------------------------------------------------------------------------------------------------

func _set_mirror(index: int) -> void:
	doc.mirror = index
	_note(MIRROR_NAMES[index])
	_sync_ui()

func _show(on: bool, command: int) -> void:
	match command:
		Command.SHOW_TILES: overlay.visible = on
		Command.SHOW_GRID:
			grid.visible = on
			grid.show_at(hover if on else Vector2.INF)
		Command.SHOW_LABELS: markers.labels = on
	_sync_ui()

func _set_layer(new_layer: int) -> void:
	_cancel()
	layer = new_layer
	if not tool_allowed(tool): tool = Tool.PAINT
	if layer != Layer.REGIONS: chosen_channel = -1
	_sync_ui()

## Whether `which` works on the layer: Fill only on Tiles, and the Mines layer only paints and picks.
func tool_allowed(which: int) -> bool:
	if which == Tool.FILL: return layer == Layer.TILES and tile_kind != Kind.MINE_SITE
	if which == Tool.ERASE: return layer != Layer.MINES
	return true

func _set_tool(new_tool: int) -> void:
	if not tool_allowed(new_tool):
		if new_tool == Tool.FILL and layer == Layer.TILES: _note("Mine sites are stamped whole, not filled")
		else: _note("%s doesn't work on the %s layer" % [Tool.keys()[new_tool].capitalize(),LAYER_NAMES[layer]])
		_sync_ui()
		return
	_cancel()
	tool = new_tool
	_sync_ui()

func _set_shape(new_shape: int) -> void:
	shape = new_shape
	_sync_ui()

func _set_setting(value: float, setting: String) -> void:
	match setting:
		"Size": radius = clampf(value,MIN_RADIUS,MAX_RADIUS)
		"Strength": strength = clampf(value/100.0,0.05,1.0)
		"Falloff": falloff = clampf(value/100.0,0.0,1.0)
	_sync_ui()

func _set_facing(new_facing: Vector2i) -> void:
	facing = new_facing
	_sync_ui()

func _resize(direction: int) -> void:
	radius = clampf(radius*(1.25 if direction > 0 else 0.8),MIN_RADIUS,MAX_RADIUS)
	radius = roundf(radius*2.0)*0.5
	_sync_ui()

func _strengthen(direction: int) -> void:
	strength = clampf(snappedf(strength+0.05*direction,0.05),0.05,1.0)
	_sync_ui()

func _select_tile(kind: int) -> void:
	tile_kind = kind
	if layer != Layer.TILES: _set_layer(Layer.TILES)
	if not tool_allowed(tool): tool = Tool.PAINT
	_sync_ui()

func _select_texture(index: int) -> void:
	texture = index
	if layer != Layer.TEXTURES: _set_layer(Layer.TEXTURES)
	if tool == Tool.ERASE: tool = Tool.PAINT
	_sync_ui()

func _select_tier(index: int) -> void:
	tier = index
	if layer != Layer.MINES: _set_layer(Layer.MINES)
	_sync_ui()

func _choose_channel(index: int, look := false) -> void:
	chosen_channel = index if index < doc.dam_channels.size() else -1
	if layer != Layer.REGIONS: _set_layer(Layer.REGIONS)
	if look and chosen_channel >= 0:
		var channel: Rect2i = doc.dam_channels[chosen_channel]
		look_at_ground(_world(Vector2(channel.position)+Vector2(channel.size)*0.5),90.0)
	_sync_ui()

func _delete_channel() -> void:
	if chosen_channel < 0 or chosen_channel >= doc.dam_channels.size():
		_note("Choose a dam channel on the Regions layer first")
		return
	doc.remove_channel(doc.dam_channels[chosen_channel].position)
	chosen_channel = -1
	_sync_ui()

## Brings every control, menu entry and marker into line with the editor's state.
func _sync_ui() -> void:
	for i in range(LAYER_NAMES.size()):
		get_node("%Layer"+LAYER_NAMES[i]).set_pressed_no_signal(layer == i)
		_check(Command.LAYER_TILES+i,layer == i)
	for i in range(Tool.size()):
		var button: Button = get_node("%Tool"+Tool.keys()[i].capitalize())
		button.set_pressed_no_signal(tool == i)
		button.disabled = not tool_allowed(i)
		_check(Command.TOOL_PAINT+i,tool == i)
	var site_stamp := layer == Layer.TILES and tile_kind == Kind.MINE_SITE and tool == Tool.PAINT
	%BrushBox.visible = (layer == Layer.TILES and tool == Tool.PAINT and not site_stamp) or (layer == Layer.TEXTURES and tool != Tool.PICK)
	%StrengthRow.visible = layer == Layer.TEXTURES
	%FalloffRow.visible = layer == Layer.TEXTURES
	for i in range(SHAPE_NAMES.size()):
		get_node("%Shape"+SHAPE_NAMES[i]).set_pressed_no_signal(shape == i)
		_check(Command.SHAPE_CIRCLE+i,shape == i)
	for setting in [["Size",radius],["Strength",strength*100.0],["Falloff",falloff*100.0]]:
		get_node("%"+setting[0]).set_value_no_signal(setting[1])
		get_node("%"+setting[0]+"Box").set_value_no_signal(setting[1])
	%SiteBox.visible = site_stamp
	for i in range(FACINGS.size()): get_node("%Facing"+str(i)).set_pressed_no_signal(FACINGS[i] == facing)
	%SiteTier.select(maxi(MapDocument.TIERS.find(doc.new_mine_iron),0))
	%ItemsTitle.text = ["TILES","TEXTURES","MINE IRON","DAM CHANNELS"][layer]
	%Tiles.visible = layer == Layer.TILES
	%Textures.visible = layer == Layer.TEXTURES
	%Tiers.visible = layer == Layer.MINES
	%ChannelsBox.visible = layer == Layer.REGIONS
	for button in %Tiles.get_children(): button.set_pressed_no_signal(int(button.get_meta("kind")) == tile_kind)
	for button in %Textures.get_children(): button.set_pressed_no_signal(int(button.get_meta("texture")) == texture)
	for i in range(MapDocument.TIERS.size()): %Tiers.get_child(i).set_pressed_no_signal(i == tier)
	if chosen_channel >= 0 and chosen_channel < %Channels.item_count: %Channels.select(chosen_channel)
	else: %Channels.deselect_all()
	%DeleteChannel.disabled = chosen_channel < 0
	%Mirror.select(doc.mirror)
	for i in range(MIRROR_NAMES.size()): _check(Command.MIRROR_NONE+i,doc.mirror == i)
	%ShowTiles.set_pressed_no_signal(overlay.visible)
	%ShowGrid.set_pressed_no_signal(grid.visible)
	%ShowLabels.set_pressed_no_signal(markers.labels)
	_check(Command.SHOW_TILES,overlay.visible)
	_check(Command.SHOW_GRID,grid.visible)
	_check(Command.SHOW_LABELS,markers.labels)
	markers.regions = layer == Layer.REGIONS
	markers.chosen = chosen_channel
	%Hint.text = hint()
	_update_cursor()
	_refresh_brush_info()

func _check(command: int, on: bool) -> void:
	var popup: PopupMenu = _menu_of.get(command)
	if popup != null: popup.set_item_checked(popup.get_item_index(command),on)

## What the pointer does now, for the palette's foot.
func hint() -> String:
	var picks: String = ["the tile","the texture","the mine's iron","the dam channel"][layer]
	if tool == Tool.PICK: return "Click to pick up %s under the pointer. Right-click does the same with any tool." % picks
	match layer:
		Layer.TILES:
			if tool == Tool.ERASE: return "Click a mine site to fill it in with the rock round it. Other tiles are painted over with Paint (B)."
			if tool == Tool.FILL: return "Click to fill a connected patch of one kind of ground with %s. Mine sites are never filled." % TILE_NAMES[tile_kind].to_lower()
			if tile_kind == Kind.MINE_SITE: return "Click to cut a mine site into the rock, opening to the %s (R turns it). It brings its own rock and clears the ground in front of it; saving puts a mine in it. Erase (E) fills a site in." % FACING_NAMES[FACINGS.find(facing)]
			return "Paint %s with the left button. Tiles are what the game plays on: where units walk, what stops them and what can be gathered. Mine sites are left alone. Right-click picks up the tile under the pointer." % TILE_NAMES[tile_kind].to_lower()
		Layer.TEXTURES:
			if tool == Tool.ERASE: return "Wipe brushed textures off, back to the ground the bake works out from the tiles."
			return "Brush %s onto the ground; hold still to lay on more. Textures only change how the ground looks. Right-click picks up the texture under the pointer." % TEXTURE_NAMES[texture].to_lower()
		Layer.MINES:
			return "Click a mine site to give its mine %s iron (%s). Saving puts a mine on every site and takes away the mines whose site is gone. Right-click picks up a mine's iron." % [_thousands(MapDocument.TIERS[tier]),MapDocument.TIER_NAMES[tier].to_lower()]
	if tool == Tool.ERASE: return "Click a dam channel to delete it, and its mirror."
	return "Drag across water to draw a dam channel, where a Hydro Dam can be built. Channels need to be all water and can't overlap. Click a channel to choose it."

# --- Pointer and brushes ------------------------------------------------------------------------------------------

func _on_canvas_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		hover = _pick(event.position)
		if painting and hover != Vector2.INF: _stroke_to(hover)
		_update_cursor()
		_show_cursor_info()
		if grid.visible: grid.show_at(hover)
	elif event is InputEventMouseButton:
		var wheel: bool = event.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]
		if wheel and event.pressed and (event.ctrl_pressed or event.shift_pressed):
			var direction := 1 if event.button_index == MOUSE_BUTTON_WHEEL_UP else -1
			if event.ctrl_pressed: _resize(direction)
			else: _strengthen(direction)
			%Canvas.accept_event()
		elif event.button_index == MOUSE_BUTTON_LEFT:
			if event.pressed:
				get_viewport().gui_release_focus()
				%Tip.dismiss()
				_press()
			else: _release()
			%Canvas.accept_event()
		elif event.button_index == MOUSE_BUTTON_RIGHT and event.pressed:
			_pick_up()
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
	if tool == Tool.PICK:
		_pick_up()
		return
	match layer:
		Layer.TILES:
			if tool == Tool.ERASE: _remove_site(cell)
			elif tool == Tool.FILL:
				doc.begin_stroke("cells")
				doc.fill_tiles(cell,tile_kind)
				doc.end_stroke()
			elif tile_kind == Kind.MINE_SITE:
				doc.begin_stroke("cells")
				var refused := doc.place_site(cell,facing)
				doc.end_stroke()
				if not refused.is_empty(): _note(refused)
			else: _begin_painting("cells")
		Layer.TEXTURES: _begin_painting("paint")
		Layer.MINES:
			if not doc.set_mine_iron(cell,MapDocument.TIERS[tier]): _note("Click a mine site to give its mine this much iron")
		Layer.REGIONS:
			var at := doc.channel_at(cell)
			if tool == Tool.ERASE:
				if at < 0: _note("No dam channel under the pointer")
				else:
					doc.remove_channel(cell)
					chosen_channel = -1
					_sync_ui()
			elif at >= 0: _choose_channel(at)
			else:
				_drag_from = cell
				_update_cursor()

func _begin_painting(what: String) -> void:
	doc.begin_stroke(what)
	painting = true
	_dab(hover)
	_last_dab = hover

func _release() -> void:
	if painting:
		painting = false
		doc.end_stroke()
	if _drag_from.x >= 0:
		var rect := _drag_rect()
		_drag_from = Vector2i(-1,-1)
		var count := doc.dam_channels.size()
		var refused := doc.add_channel(rect)
		if not refused.is_empty(): _note(refused)
		else: _choose_channel(count)
		_update_cursor()

# Stops a stroke or a dam channel being drawn, as before an undo.
func _cancel() -> void:
	if painting:
		painting = false
		doc.end_stroke()
	_drag_from = Vector2i(-1,-1)

# The cells between where a dam channel's drawing started and the pointer, both included.
func _drag_rect() -> Rect2i:
	var to := Vector2i(hover.floor()) if hover != Vector2.INF else _drag_from
	var low := Vector2i(mini(_drag_from.x,to.x),mini(_drag_from.y,to.y))
	var high := Vector2i(maxi(_drag_from.x,to.x),maxi(_drag_from.y,to.y))
	return Rect2i(low,high-low+Vector2i.ONE)

# Dabs along the way from the last dab, a set step apart, so a fast stroke leaves no gaps.
func _stroke_to(point: Vector2) -> void:
	var step := maxf(radius*(0.5 if layer == Layer.TILES else 0.3),0.35)
	var way := point-_last_dab
	var count := floori(way.length()/step)
	for i in range(1,count+1): _dab(_last_dab+way.normalized()*step*i)
	if count > 0: _last_dab += way.normalized()*count*step

func _dab(point: Vector2) -> void:
	_since_dab = 0.0
	if layer == Layer.TILES:
		doc.brush_tiles(point,radius,shape,tile_kind)
		return
	# A stroke across a point lays down about `strength` of the texture: each dab a share of it.
	var dabs := maxf(2.0*radius/maxf(radius*0.3,0.35),1.0)
	var amount := 1.0 if strength >= 0.999 else 1.0-pow(1.0-strength,1.0/dabs)
	doc.brush_paint(point,radius,shape,-1 if tool == Tool.ERASE else texture,amount,1.0-falloff)

func _process(delta: float) -> void:
	_since_dab += delta
	if painting and layer == Layer.TEXTURES and hover != Vector2.INF and _since_dab >= SPRAY_SECONDS: _dab(hover)
	if _problems_due and not painting:
		_problems_due = false
		_refresh_problems()
	if _note_left > 0.0:
		_note_left -= delta
		if _note_left <= 0.0: _refresh_status()
	%Minimap.queue_redraw()
	_fit_camera()

# The docks, menus, toolbar and status bar cover the window round the view: the camera keeps the map's edges out
# from under them, so every cell can be brought into the view and brushed.
func _fit_camera() -> void:
	var view: Rect2 = %View.get_global_rect()
	var window := get_viewport().get_visible_rect().size
	var insets := [view.position.x, view.position.y, window.x-view.end.x, window.y-view.end.y]
	for i in range(4):
		var key: String = ["screen_left_inset","screen_top_inset","screen_right_inset","screen_bottom_inset"][i]
		if not is_equal_approx(rig.get(key),insets[i]): rig.set(key,insets[i])

## Brings `point` to the middle of the view, between the docks, at `zoom` (the current zoom if not given).
func look_at_ground(point: Vector3, zoom := -1.0) -> void:
	rig.focus_position(point-rig.uncovered_offset(zoom if zoom > 0 else rig._zoom_target),zoom)

# Right-click, or the Pick tool: what is under the pointer becomes the brush's.
func _pick_up() -> void:
	if hover == Vector2.INF: return
	var cell := Vector2i(hover.floor())
	match layer:
		Layer.TILES:
			var kind := doc.kind_at(cell)
			if kind in TILES: _select_tile(kind)
		Layer.TEXTURES:
			var painted: Array = doc.paint_at(Vector2i(MapDocument.pixel_at(hover).round()))
			if not painted.is_empty():
				_select_texture(int(painted[0]))
				return
			var shown: Vector3 = terrain.data.get_texture_id(_world(hover))
			_select_texture(int(shown.x if shown.z < 0.5 else shown.y))
		Layer.MINES:
			var iron := doc.mine_iron_at(cell)
			if iron == -2: _note("No mine site under the pointer")
			elif MapDocument.TIERS.has(iron): _select_tier(MapDocument.TIERS.find(iron))
			else: _note("This mine holds its site's own 7,500 iron, none of the tiers")
		Layer.REGIONS:
			var at := doc.channel_at(cell)
			if at >= 0: _choose_channel(at)
			else: _note("No dam channel under the pointer")

func _remove_site(cell: Vector2i) -> void:
	doc.begin_stroke("cells")
	if not doc.remove_site(cell).has_area(): _note("No mine site under the pointer")
	doc.end_stroke()

func _world(point: Vector2) -> Vector3:
	return Vector3(point.x-MapDocument.SIZE*0.5,0,point.y-MapDocument.SIZE*0.5)

func _update_cursor() -> void:
	cursor.visible = hover != Vector2.INF and is_inside_tree()
	if not cursor.visible: return
	var cell := Vector2i(hover.floor())
	var one := Rect2i(cell,Vector2i.ONE)
	if layer == Layer.REGIONS:
		if _drag_from.x >= 0: _cursor_rect(_drag_rect(),CHANNEL_COLOUR)
		else:
			var at := doc.channel_at(cell)
			_cursor_rect(doc.dam_channels[at] if at >= 0 else one,ERASE_COLOUR if tool == Tool.ERASE and at >= 0 else CHANNEL_COLOUR)
		return
	if layer == Layer.MINES or (layer == Layer.TILES and tool == Tool.ERASE):
		var site := doc.site_rect(cell)
		var colour: Color = MapMarkers.TIER_COLOURS[tier] if layer == Layer.MINES else ERASE_COLOUR
		# A cell round the site, so its frame shows outside the site's own colour.
		_cursor_rect(site.grow(1) if site.has_area() else one,colour if site.has_area() else Color(1,1,1,0.6))
		return
	if tool == Tool.FILL or tool == Tool.PICK:
		_cursor_rect(one,MapLayout.PALETTE[tile_kind].lightened(0.3) if layer == Layer.TILES and tool == Tool.FILL else Color.WHITE)
		return
	if layer == Layer.TILES and tile_kind == Kind.MINE_SITE:
		_cursor_rect(MapDocument.site_block(cell,facing),MapLayout.PALETTE[Kind.MINE_SITE].lightened(0.2))
		return
	cursor.position = _world(hover)
	cursor.size = Vector3(radius*2.0,cursor.size.y,radius*2.0)
	cursor.texture_albedo = _cursor_texture(shape,1.0-falloff if layer == Layer.TEXTURES else -1.0)
	if layer == Layer.TILES: cursor.modulate = MapLayout.PALETTE[tile_kind].lightened(0.3)
	else: cursor.modulate = ERASE_COLOUR if tool == Tool.ERASE else Color.WHITE

func _cursor_rect(rect: Rect2i, colour: Color) -> void:
	cursor.position = _world(Vector2(rect.position)+Vector2(rect.size)*0.5)
	cursor.size = Vector3(rect.size.x,cursor.size.y,rect.size.y)
	cursor.texture_albedo = _cursor_texture(Shape.SQUARE,-1.0)
	cursor.modulate = colour

# The brush's outline in its shape, faintly filled, with a fainter line where a texture brush starts to fade.
func _cursor_texture(which: int, inner: float) -> ImageTexture:
	var key := "%d/%d" % [which,roundi(inner*20.0)]
	if _cursor_textures.has(key): return _cursor_textures[key]
	const SIDE := 128
	var image := Image.create_empty(SIDE,SIDE,false,Image.FORMAT_RGBA8)
	var line := 2.5/(SIDE*0.5)
	for y in range(SIDE):
		for x in range(SIDE):
			var away := MapDocument.reach((Vector2(x,y)+Vector2(0.5,0.5))/(SIDE*0.5)-Vector2.ONE,which)
			var alpha := 0.0
			if away <= 1.0:
				alpha = 0.95 if away > 1.0-line else 0.13
				if inner > 0.0 and inner < 0.97 and absf(away-inner) < line*0.6: alpha = 0.55
			image.set_pixel(x,y,Color(1,1,1,alpha))
	image.generate_mipmaps()
	var made := ImageTexture.create_from_image(image)
	_cursor_textures[key] = made
	return made

# --- History, saving, baking --------------------------------------------------------------------------------------

func undo() -> void:
	_cancel()
	doc.undo()

func redo() -> void:
	_cancel()
	doc.redo()

## Saves the layout, the paint, the mines and the dam channels. Returns whether it worked.
func save() -> bool:
	_cancel()
	if baking.running:
		_note("Wait for the bake to finish before saving: it is reading the map's files")
		return false
	var changes := doc.mine_changes()
	var error := doc.save()
	if not error.is_empty():
		_message("The map was not saved",error)
		return false
	_note("Saved, with the mines' changes. Save and Bake to play it." if not changes.is_empty() else "Saved. Save and Bake to play it.")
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
			_message("The map can't be baked yet","A mine site is broken: %s Use the Mine site tile to cut it again, or Erase to fill it in." % problem.text)
			return
	if not save(): return
	baking.start(doc.map)
	%BakeProgress.value = 0
	%BakeProgress.visible = true
	_refresh_title()

func _on_bake_progress(step: int, steps: int, text: String) -> void:
	%BakeState.text = "Step %d of %d: %s…" % [step,steps,text]
	%BakeProgress.max_value = steps
	%BakeProgress.value = step-1
	%BakeProgress.visible = true
	_refresh_title()

func _on_bake_finished(ok: bool, message: String) -> void:
	%BakeState.text = message
	%BakeProgress.visible = false
	_refresh_title()
	if not ok: _message("The bake stopped",message)

## Plays the map in the sandbox: no opponent. It plays what was last baked, and leaving the match comes back here
## (MatchSetup.test_map).
func play() -> void:
	if doc.modified or baking.running or doc.ground_stale():
		_message("Bake first","The game plays the map as it was last baked. Save and Bake, then test it.")
		return
	var setup = get_node_or_null("/root/MatchSetup")
	if setup == null or not setup.test_map(scene_file_path if scene_file_path != "" else EDITOR_SCENE):
		_message("The map could not be started","The match setup is not running.")

func leave() -> void:
	if baking.running:
		_message("A bake is running","Wait for the bake to finish before leaving: the map's files are being written.")
		return
	if doc.modified: %LeaveDialog.popup_centered()
	else: get_tree().change_scene_to_file(MENU)

# --- Versions -----------------------------------------------------------------------------------------------------

func _ask_save_version() -> void:
	_cancel()
	var number := 1
	while not doc.version_named("Version %d" % number).is_empty(): number += 1
	%SaveVersionName.text = "Version %d" % number
	%SaveVersionNote.text = ""
	_check_version_name(%SaveVersionName.text)
	%SaveVersionDialog.popup_centered()
	%SaveVersionName.grab_focus()
	%SaveVersionName.select_all()

# Says when the name is taken, and that saving replaces that version; a version needs a name.
func _check_version_name(text: String) -> void:
	var dialog: ConfirmationDialog = %SaveVersionDialog
	var existing := doc.version_named(text)
	%SaveVersionWarning.visible = not existing.is_empty()
	%SaveVersionWarning.text = "A version called “%s” is kept already. Saving replaces it with the map as it is now." % existing.get("name","")
	dialog.ok_button_text = "Replace Version" if not existing.is_empty() else "Save Version"
	dialog.get_ok_button().disabled = text.strip_edges().is_empty()
	dialog.reset_size()

## Keeps a copy of the map as it is in the editor as the version called `title`. Returns whether it worked.
func save_version(title: String, note := "") -> bool:
	var error := doc.save_version(title,note)
	if not error.is_empty():
		_message("The version was not saved",error)
		return false
	var version := doc.version_named(title)
	_note("Saved the version “%s” in %s" % [version.get("name",title.strip_edges()),str(version.get("folder","")).trim_prefix("res://")])
	return true

func _ask_open_version() -> void:
	_cancel()
	_list_versions(0)
	%VersionsFolder.text = "Kept in "+doc.versions_folder().trim_prefix("res://")
	%OpenVersionDialog.popup_centered()
	%VersionList.grab_focus()

# Fills the list, the newest first, and chooses the version at `index` (or the nearest).
func _list_versions(index: int) -> void:
	_versions = doc.versions()
	var list: Tree = %VersionList
	list.clear()
	var root := list.create_item()
	for i in range(_versions.size()):
		var item := list.create_item(root)
		item.set_text(0,_versions[i].name)
		item.set_text(1,_when(_versions[i].saved))
		item.set_metadata(0,i)
		if not _versions[i].note.is_empty(): item.set_tooltip_text(0,"%s\n%s" % [_versions[i].name,_versions[i].note])
	list.visible = not _versions.is_empty()
	%NoVersions.visible = _versions.is_empty()
	if not _versions.is_empty():
		var chosen := root.get_child(clampi(index,0,_versions.size()-1))
		chosen.select(0)
		list.scroll_to_item(chosen)
	_show_version()

func _chosen_version() -> Dictionary:
	var item: TreeItem = %VersionList.get_selected()
	return _versions[int(item.get_metadata(0))] if item != null and int(item.get_metadata(0)) < _versions.size() else {}

# The chosen version's picture and details beside the list.
func _show_version() -> void:
	var version := _chosen_version()
	%OpenVersionDialog.get_ok_button().disabled = version.is_empty()
	%DeleteVersion.disabled = version.is_empty()
	%VersionTitle.text = version.get("name","")
	%VersionSaved.text = "Saved "+_when(version.saved) if version.get("saved",0) > 0 else ""
	%VersionNote.text = version.get("note","")
	%VersionNote.visible = not %VersionNote.text.is_empty()
	%VersionSummary.text = version.get("summary","")
	%VersionPicture.texture = _version_picture(version.folder) if not version.is_empty() else null

# A version's tiles in their colours: its layout.png is drawn in them.
func _version_picture(folder: String) -> Texture2D:
	var path := folder+"/layout.png"
	var key := "%s@%d" % [folder,FileAccess.get_modified_time(path)]
	if not _version_pictures.has(key):
		var image := Image.load_from_file(ProjectSettings.globalize_path(path))
		_version_pictures[key] = ImageTexture.create_from_image(image) if image != null else null
	return _version_pictures[key]

func _open_chosen_version() -> void:
	var version := _chosen_version()
	if not version.is_empty(): open_version(version.folder)

## Brings the version in `folder` into the editor, as one change Undo takes back. Returns whether it worked.
func open_version(folder: String) -> bool:
	_cancel()
	var error := doc.open_version(folder)
	if not error.is_empty():
		_message("The version could not be opened",error)
		return false
	chosen_channel = -1
	var title: String = MapDocument.read_version(folder).get("name","")
	_note("Opened the version “%s”. Save to make it %s; Undo takes it back." % [title,doc.map.get("name","the map")])
	_note_left = 6.0
	return true

func _on_version_list_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_DELETE:
		_ask_delete_version()
		%VersionList.accept_event()

func _ask_delete_version() -> void:
	var version := _chosen_version()
	if version.is_empty(): return
	var dialog: ConfirmationDialog = %DeleteVersionDialog
	dialog.set_meta("folder",version.folder)
	dialog.dialog_text = "Delete the version “%s”? Its folder, %s, is deleted. The map, in the editor and in its files, stays as it is." % [version.name,str(version.folder).trim_prefix("res://")]
	dialog.popup_centered()

## Deletes the version in `folder`. Returns whether it worked.
func delete_version(folder: String) -> bool:
	var index := -1
	for i in range(_versions.size()): if _versions[i].folder == folder: index = i
	var title: String = MapDocument.read_version(folder).get("name","")
	var error := doc.delete_version(folder)
	if not error.is_empty():
		%OpenVersionDialog.hide()
		_message("The version was not deleted",error)
		return false
	_list_versions(index)
	_note("Deleted the version “%s”" % title)
	return true

# When a version was saved, in the computer's own time: 9 Dec 2026, 14:05.
static func _when(saved: int) -> String:
	if saved <= 0: return ""
	const MONTHS: Array[String] = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
	var local := Time.get_datetime_dict_from_unix_time(saved+int(Time.get_time_zone_from_system().get("bias",0))*60)
	return "%d %s %d, %02d:%02d" % [local.day,MONTHS[local.month-1],local.year,local.hour,local.minute]

# Keys with no menu entry: the palette's items by number, Ctrl+Shift+Z, and Escape.
func _unhandled_key_input(event: InputEvent) -> void:
	if not event.pressed or event.echo: return
	var key: Key = event.keycode
	var handled := true
	if event.ctrl_pressed and event.shift_pressed and key == KEY_Z: redo()
	elif event.ctrl_pressed or event.alt_pressed or event.shift_pressed or event.meta_pressed: handled = false
	elif key == KEY_ESCAPE and _drag_from.x >= 0:
		_drag_from = Vector2i(-1,-1)
		_update_cursor()
	elif ITEM_KEYS.has(key):
		var index := ITEM_KEYS.find(key)
		match layer:
			Layer.TILES: handled = index < TILES.size()
			Layer.TEXTURES: handled = index < TEXTURE_NAMES.size()
			Layer.MINES: handled = index < MapDocument.TIERS.size()
			_: handled = false
		if handled:
			match layer:
				Layer.TILES: _select_tile(TILES[index])
				Layer.TEXTURES: _select_texture(index)
				Layer.MINES: _select_tier(index)
	else: handled = false
	if handled: get_viewport().set_input_as_handled()

# --- Readouts -----------------------------------------------------------------------------------------------------

func _refresh_title() -> void:
	var title := str(doc.map.get("name",""))
	%DocumentName.text = "%s  ·  %s%s" % [title,str(doc.map.get("skirmish","")).get_file(),"  ·  unsaved changes" if doc.modified else ""]
	get_window().title = "%s%s - Map Editor - %s" % [title,"*" if doc.modified else "",str(ProjectSettings.get_setting("application/config/name","Supply Lines"))]
	%Undo.disabled = not doc.can_undo()
	%Redo.disabled = not doc.can_redo()
	for command in [Command.UNDO,Command.REDO]:
		var popup: PopupMenu = _menu_of[command]
		popup.set_item_disabled(popup.get_item_index(command),not (doc.can_undo() if command == Command.UNDO else doc.can_redo()))
	%Save.disabled = baking.running
	%Bake.disabled = baking.running
	%TestMap.disabled = baking.running
	var file: PopupMenu = _menu_of[Command.BAKE]
	file.set_item_disabled(file.get_item_index(Command.SAVE),baking.running)
	file.set_item_disabled(file.get_item_index(Command.BAKE),baking.running)
	file.set_item_disabled(file.get_item_index(Command.TEST),baking.running)
	_refresh_status()

func _refresh_status() -> void:
	if _note_left > 0.0: return
	var busy: String = preview.status
	if busy.is_empty() and baking.running: busy = "Baking: the map's files are being written."
	if busy.is_empty() and not doc.modified and doc.ground_stale(): busy = "Saved but not baked: the game still plays the map as it was last baked."
	%Status.text = busy if not busy.is_empty() else doc.summary()

func _refresh_brush_info() -> void:
	var parts := PackedStringArray()
	if %BrushBox.visible:
		parts.append("%s, %s m across" % [SHAPE_NAMES[shape],_metres(radius*2.0)])
		if layer == Layer.TEXTURES: parts.append("%d%% strength" % roundi(strength*100.0))
	parts.append(MIRROR_NAMES[doc.mirror])
	%BrushInfo.text = "   ·   ".join(parts)

func _note(text: String) -> void:
	%Status.text = text
	_note_left = 3.5

func _show_cursor_info() -> void:
	if hover == Vector2.INF:
		%Coords.text = ""
		%TileInfo.text = ""
		%TextureInfo.text = ""
		return
	var cell := Vector2i(hover.floor())
	var kind := doc.kind_at(cell)
	var height: float = terrain.data.get_height(_world(hover)) if terrain.data != null else 0.0
	height = snappedf(height,0.1) if is_finite(height) else 0.0
	%Coords.text = "X %.1f   Y %.1f   Z %.1f" % [hover.x,hover.y,height if not is_zero_approx(height) else 0.0]
	if kind < 0:
		%TileInfo.text = "Off the map"
		%TextureInfo.text = ""
		return
	%TileInfo.text = TILE_NAMES.get(kind,"?")
	if layer == Layer.MINES:
		var iron := doc.mine_iron_at(cell)
		%TextureInfo.text = "" if iron == -2 else "Its mine: %s iron" % _thousands(iron if iron >= 0 else 7500)
		return
	if layer == Layer.REGIONS:
		var at := doc.channel_at(cell)
		%TextureInfo.text = "" if at < 0 else "Dam channel at %d, %d: %d × %d cells" % [doc.dam_channels[at].position.x,doc.dam_channels[at].position.y,doc.dam_channels[at].size.x,doc.dam_channels[at].size.y]
		return
	var shown: Vector3 = terrain.data.get_texture_id(_world(hover))
	var looks := TEXTURE_NAMES[int(shown.x)] if shown.x >= 0 and shown.x < TEXTURE_NAMES.size() else ""
	if shown.z > 0.15 and shown.y >= 0 and shown.y < TEXTURE_NAMES.size() and int(shown.y) != int(shown.x): looks += " and "+TEXTURE_NAMES[int(shown.y)].to_lower()
	var painted: Array = doc.paint_at(Vector2i(MapDocument.pixel_at(hover).round()))
	%TextureInfo.text = "Looks like %s%s" % [looks.to_lower(),", brushed" if not painted.is_empty() else ""]

func _on_objects_changed() -> void:
	if chosen_channel >= doc.dam_channels.size(): chosen_channel = -1
	%Channels.clear()
	for channel in doc.dam_channels:
		%Channels.add_item("%d × %d cells at %d, %d" % [channel.size.x,channel.size.y,channel.position.x,channel.position.y])
	%Changes.text = doc.mine_changes()
	_problems_due = true
	_sync_ui()

func _refresh_problems() -> void:
	_problems = doc.problems()
	%Problems.clear()
	for problem in _problems:
		var index: int = %Problems.add_item(problem.text)
		%Problems.set_item_tooltip(index,"Problem\n"+problem.text)
	%ProblemsTitle.text = "Map Problems (%d)" % _problems.size() if not _problems.is_empty() else "Map Problems"
	%NoProblems.visible = _problems.is_empty()
	%Problems.visible = not _problems.is_empty()
	%Changes.text = doc.mine_changes()

func _go_to_problem(index: int) -> void:
	if index < 0 or index >= _problems.size(): return
	var cell: Vector2i = _problems[index].cell
	if cell.x >= 0: look_at_ground(_world(Vector2(cell)+Vector2(0.5,0.5)),70.0)

func _message(title: String, text: String) -> void:
	%Message.title = title
	%Message.dialog_text = text
	%Message.popup_centered()

## The Keyboard Shortcuts window's text, from the menus and OTHER_KEYS.
func _shortcuts_text() -> String:
	var text := "[table=2]"
	for title in MENUS:
		text += "[cell][b]%s[/b][/cell][cell] [/cell]" % title
		for entry in MENUS[title]:
			if entry.size() > 2 and entry[2] != 0: text += "[cell]%s      [/cell][cell][color=#9ba2aa]%s[/color][/cell]" % [entry[1],_shortcut(entry[2]).get_as_text().replace("BracketLeft","[lb]").replace("BracketRight","[rb]")]
		text += "[cell] [/cell][cell] [/cell]"
	text += "[cell][b]Pointer and camera[/b][/cell][cell] [/cell]"
	for entry in OTHER_KEYS: text += "[cell]%s      [/cell][cell][color=#9ba2aa]%s[/color][/cell]" % entry
	return text+"[/table]"

static func _metres(value: float) -> String:
	return str(int(value)) if is_equal_approx(value,roundf(value)) else "%.1f" % value

static func _thousands(value: int) -> String:
	var text := str(value)
	return text.substr(0,text.length()-3)+","+text.substr(text.length()-3) if text.length() > 3 else text

# --- Minimap ------------------------------------------------------------------------------------------------------

func _on_minimap_input(event: InputEvent) -> void:
	var held: bool = event is InputEventMouseMotion and event.button_mask & MOUSE_BUTTON_MASK_LEFT
	if (event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT) or held:
		var point: Vector2 = (event.position/%Minimap.size).clamp(Vector2.ZERO,Vector2.ONE)*MapDocument.SIZE
		look_at_ground(_world(point))
		%Minimap.accept_event()

# Over the tile colours: the dam channels, the starts, and the camera's view, where the corners of the part of the
# window between the docks meet the ground, cut to the minimap.
func _draw_minimap() -> void:
	var minimap: TextureRect = %Minimap
	var per_cell := minimap.size/float(MapDocument.SIZE)
	for i in range(doc.dam_channels.size()):
		var channel: Rect2i = doc.dam_channels[i]
		minimap.draw_rect(Rect2(Vector2(channel.position)*per_cell,Vector2(channel.size)*per_cell),CHANNEL_COLOUR.lightened(0.5) if i == chosen_channel else CHANNEL_COLOUR,false,1.0)
	for start in doc.starts:
		var at := (Vector2(start.cell)+Vector2(0.5,0.5))*per_cell
		minimap.draw_rect(Rect2(at-Vector2(3,3),Vector2(6,6)),Color.BLACK)
		minimap.draw_rect(Rect2(at-Vector2(2,2),Vector2(4,4)),Color.WHITE)
	var view: Rect2 = %View.get_global_rect()
	var corners := PackedVector2Array()
	for corner in [view.position,Vector2(view.end.x,view.position.y),view.end,Vector2(view.position.x,view.end.y)]:
		var ground = rig.ground_point(corner)
		if ground == null: return
		corners.append((Vector2(ground.x,ground.z)+Vector2.ONE*MapDocument.SIZE*0.5)*per_cell)
	var bounds := PackedVector2Array([Vector2.ZERO,Vector2(minimap.size.x,0),minimap.size,Vector2(0,minimap.size.y)])
	for part in Geometry2D.intersect_polygons(corners,bounds):
		var outline := part.duplicate()
		outline.append(part[0])
		minimap.draw_polyline(outline,Color(1,1,1,0.95),1.5)
