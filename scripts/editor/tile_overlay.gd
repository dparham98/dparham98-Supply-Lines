extends Decal
## The map editor's tile overlay (docs/MAP_EDITOR.md): every cell in the colour of its kind of ground, as
## assets/maps/<map>/layout.png draws it, cast over the ground so what the game plays on shows under what it looks
## like. Mine sites are drawn solid. It follows every change at once, ahead of the ground.
const MapLayout := preload("res://scripts/tools/map_layout.gd")
const SIZE := 500
const MINE_SITE := 7

## How strongly the colours cover the ground.
@export_range(0.0, 1.0, 0.05) var opacity := 0.55
var doc
var image: Image
var picture: ImageTexture
## The same cells, solid, for the minimap.
var solid: Image
var solid_picture: ImageTexture
var _colours: Array[PackedByteArray] = []

func open(document) -> void:
	doc = document
	if not doc.cells_changed.is_connected(_on_cells_changed): doc.cells_changed.connect(_on_cells_changed)
	_colours.clear()
	for kind in range(MapLayout.PALETTE.size()):
		var colour: Color = MapLayout.PALETTE[kind]
		_colours.append(PackedByteArray([colour.r8,colour.g8,colour.b8,255 if kind == MINE_SITE else roundi(opacity*255.0)]))
	var bytes := PackedByteArray()
	bytes.resize(SIZE*SIZE*4)
	var solid_bytes := PackedByteArray()
	solid_bytes.resize(SIZE*SIZE*3)
	for i in range(SIZE*SIZE):
		var colour := _colours[doc.cells[i]]
		bytes[i*4] = colour[0]; bytes[i*4+1] = colour[1]; bytes[i*4+2] = colour[2]; bytes[i*4+3] = colour[3]
		solid_bytes[i*3] = colour[0]; solid_bytes[i*3+1] = colour[1]; solid_bytes[i*3+2] = colour[2]
	image = Image.create_from_data(SIZE,SIZE,false,Image.FORMAT_RGBA8,bytes)
	solid = Image.create_from_data(SIZE,SIZE,false,Image.FORMAT_RGB8,solid_bytes)
	picture = ImageTexture.create_from_image(image)
	solid_picture = ImageTexture.create_from_image(solid)
	texture_albedo = picture

func _on_cells_changed(area: Rect2i) -> void:
	for z in range(area.position.y,area.end.y):
		for x in range(area.position.x,area.end.x):
			var colour := _colours[doc.cells[z*SIZE+x]]
			image.set_pixel(x,z,Color8(colour[0],colour[1],colour[2],colour[3]))
			solid.set_pixel(x,z,Color8(colour[0],colour[1],colour[2]))
	picture.update(image)
	solid_picture.update(solid)
