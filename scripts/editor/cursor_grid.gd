extends MeshInstance3D
## The map editor's cell grid (docs/MAP_EDITOR.md): the lines between the cells round the pointer, laid on the
## ground and fading out from the middle, so a brush can be lined up with the cells the game plays on.

## How many cells out from the pointer the grid reaches.
@export_range(4, 64, 1) var reach := 14
@export var colour := Color(1.0, 1.0, 1.0, 0.55)
var terrain: Terrain3D
var _cell := Vector2i(-99999,-99999)
var _lines: ImmediateMesh

func _ready() -> void:
	_lines = ImmediateMesh.new()
	mesh = _lines
	var look := StandardMaterial3D.new()
	look.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	look.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	look.vertex_color_use_as_albedo = true
	look.no_depth_test = true
	look.render_priority = 2
	material_override = look

## Draws the grid round `point`, in metres from the map's north-west corner; INF hides it.
func show_at(point: Vector2) -> void:
	if point == Vector2.INF:
		_cell = Vector2i(-99999,-99999)
		_lines.clear_surfaces()
		return
	var cell := Vector2i(point.floor())
	if cell == _cell: return
	_cell = cell
	_lines.clear_surfaces()
	_lines.surface_begin(Mesh.PRIMITIVE_LINES)
	var low := cell-Vector2i(reach,reach)
	var high := cell+Vector2i(reach+1,reach+1)
	for x in range(low.x,high.x+1):
		for z in range(low.y,high.y):
			_segment(Vector2(x,z),Vector2(x,z+1),point)
	for z in range(low.y,high.y+1):
		for x in range(low.x,high.x):
			_segment(Vector2(x,z),Vector2(x+1,z),point)
	_lines.surface_end()

func _segment(from: Vector2, to: Vector2, middle: Vector2) -> void:
	if from.x < 0 or from.y < 0 or to.x > 500 or to.y > 500: return
	for at in [from,to]:
		var fade := clampf(1.0-at.distance_to(middle)/float(reach),0.0,1.0)
		_lines.surface_set_color(Color(colour,colour.a*fade))
		_lines.surface_add_vertex(_ground(at))

func _ground(at: Vector2) -> Vector3:
	var world := Vector3(at.x-250.0,0.0,at.y-250.0)
	if terrain != null and terrain.data != null:
		var height: float = terrain.data.get_height(world)
		if is_finite(height): world.y = height+0.05
	return world
