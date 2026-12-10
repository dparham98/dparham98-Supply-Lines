extends Node3D
## The map editor's markers (docs/MAP_EDITOR.md): names over the starts, the iron of the mine each mine site will
## hold, and the dam channels drawn on the ground. They follow the document as it changes. The names are the
## screen's own text, kept over their place on the map as the camera moves: text drawn into the 3D view would be
## dimmed by the map's tone mapping.
const SIZE := 500
const TIERS: Array[int] = [2250,3500,5000,8000]
## The labels' colours by the mine's iron, Home to Crag, and for a mine left at its site's own 7,500.
const TIER_COLOURS: Array[Color] = [Color(0.72,0.86,1.0), Color(0.62,0.95,0.62), Color(1.0,0.84,0.45), Color(1.0,0.55,0.45)]
const OWN_COLOUR := Color(0.85,0.85,0.85)
const CHANNEL_COLOUR := Color(0.35,0.85,1.0)

## Whether the labels over the starts and the mines show.
var labels := true:
	set(value):
		labels = value
		_refresh_visibility()
## Whether the dam channels show: always on the Regions layer, otherwise with the labels.
var regions := false:
	set(value):
		regions = value
		_refresh_visibility()
## The dam channel drawn brighter, as its index, or -1.
var chosen := -1:
	set(value):
		chosen = value
		_tint_channels()
## Where the names go: a full-screen Control under the editor's docks.
@export var label_layer: Control
var doc
var terrain: Terrain3D
var _starts: Control
var _mines: Control
var _channels: Node3D
var _frame: ImageTexture
var _sites_due := false

func _ready() -> void:
	_channels = Node3D.new()
	_channels.name = "Channels"
	add_child(_channels)
	for group in ["Starts","Mines"]:
		var node := Control.new()
		node.name = group
		node.mouse_filter = Control.MOUSE_FILTER_IGNORE
		node.set_anchors_preset(Control.PRESET_FULL_RECT)
		label_layer.add_child(node)
	_starts = label_layer.get_node("Starts")
	_mines = label_layer.get_node("Mines")
	_frame = _frame_texture()

func open(document) -> void:
	doc = document
	if not doc.objects_changed.is_connected(refresh): doc.objects_changed.connect(refresh)
	if not doc.cells_changed.is_connected(_on_cells_changed): doc.cells_changed.connect(_on_cells_changed)
	refresh()

## Places every marker afresh.
func refresh() -> void:
	if doc == null: return
	_clear(_starts)
	for start in doc.starts:
		var words: String = start.name.capitalize().replace("Start","").strip_edges()
		_label(_starts,words+" start",Vector2(start.cell)+Vector2(0.5,0.5),Color(1.0,0.93,0.72),15,0)
	_refresh_sites()
	_clear(_channels)
	for i in range(doc.dam_channels.size()):
		var channel: Rect2i = doc.dam_channels[i]
		var mark := Decal.new()
		mark.texture_albedo = _frame
		mark.size = Vector3(channel.size.x,160,channel.size.y)
		mark.position = _world(Vector2(channel.position)+Vector2(channel.size)*0.5)
		mark.upper_fade = 0.0
		mark.lower_fade = 0.0
		mark.cull_mask = 1
		_channels.add_child(mark)
	_tint_channels()
	_refresh_visibility()

func _process(_delta: float) -> void:
	if _sites_due:
		_sites_due = false
		_refresh_sites()
	var camera := get_viewport().get_camera_3d()
	if camera == null: return
	for group in [_starts,_mines]:
		if not group.visible: continue
		for label in group.get_children():
			var world: Vector3 = label.get_meta("world")
			label.visible = not camera.is_position_behind(world)
			label.position = (camera.unproject_position(world)-label.size*Vector2(0.5,0.5)-Vector2(0,label.get_meta("lift"))).round()

func _on_cells_changed(_area: Rect2i) -> void:
	_sites_due = true

func _refresh_sites() -> void:
	_clear(_mines)
	for site in doc.site_rects():
		var iron: int = int(doc.mine_iron.get(site.position,doc.new_mine_iron))
		var tier := TIERS.find(iron)
		var colour := TIER_COLOURS[tier] if tier >= 0 else OWN_COLOUR
		_label(_mines,_thousands(iron if iron >= 0 else 7500),Vector2(site.position)+Vector2(site.size)*0.5,colour,12,11)

func _tint_channels() -> void:
	if _channels == null: return
	for i in range(_channels.get_child_count()):
		var mark: Decal = _channels.get_child(i)
		mark.modulate = CHANNEL_COLOUR.lightened(0.45) if i == chosen else CHANNEL_COLOUR
		mark.albedo_mix = 1.0 if i == chosen else 0.8

func _refresh_visibility() -> void:
	if _starts == null: return
	_starts.visible = labels
	_mines.visible = labels
	_channels.visible = labels or regions

# A name over `point` (metres from the map's north-west corner), `lift` pixels above it.
func _label(group: Control, text: String, point: Vector2, colour: Color, font_size: int, lift: int) -> void:
	var label := Label.new()
	label.text = text
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.add_theme_color_override("font_color",colour)
	label.add_theme_color_override("font_outline_color",Color(0,0,0,0.9))
	label.add_theme_constant_override("outline_size",5)
	label.add_theme_font_size_override("font_size",font_size)
	var world := _world(point)
	if terrain != null and terrain.data != null:
		var height: float = terrain.data.get_height(world)
		if is_finite(height): world.y = height
	label.set_meta("world",world)
	label.set_meta("lift",lift)
	group.add_child(label)
	label.reset_size()

func _clear(group: Node) -> void:
	for child in group.get_children(): child.free()

func _world(point: Vector2) -> Vector3:
	return Vector3(point.x-SIZE*0.5,0,point.y-SIZE*0.5)

# A frame with a faint fill, for the dam channels' outlines.
func _frame_texture() -> ImageTexture:
	const SIDE := 64
	var image := Image.create_empty(SIDE,SIDE,false,Image.FORMAT_RGBA8)
	for y in range(SIDE):
		for x in range(SIDE):
			var edge := mini(mini(x,y),mini(SIDE-1-x,SIDE-1-y))
			image.set_pixel(x,y,Color(1,1,1,0.95 if edge < 3 else 0.22))
	return ImageTexture.create_from_image(image)

static func _thousands(value: int) -> String:
	var text := str(value)
	return text.substr(0,text.length()-3)+","+text.substr(text.length()-3) if text.length() > 3 else text
