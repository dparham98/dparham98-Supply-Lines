extends Node3D
## The look of a Grail Sentinel spell (docs/MIST_AND_SLOW.md), on the Visuals node of mist_cloud.tscn and
## slow_field.tscn. It only reads its gameplay parent: `seconds` (counting down to the end) and, when the parent has
## one, `radius`. From those it grows the authored meshes in over `in_seconds`, scales them to the radius, and sets
## the `draw_in` and `fade` instance uniforms their shaders use (assets/shaders/holy_mist.gdshader,
## assets/shaders/slow_sigil.gdshader), so the look always ends exactly when the spell does.
@export_range(0.05,3.0,0.05) var in_seconds := 0.5
@export_range(0.05,3.0,0.05) var out_seconds := 1.0
## Radius the meshes are authored at; the parent's `radius` scales them from it.
@export var authored_radius := 1.0
## Size the spread starts from, as a fraction, and how much of that growth applies to the height.
@export_range(0.0,1.0,0.05) var grow_from := 0.6
@export_range(0.0,1.0,0.05) var grow_height := 1.0
## A boundary stays at the gameplay radius while the cloud inside it grows.
@export var perimeter: MeshInstance3D
## The Slow projection rises from the sigil and dissolves well before the field times out.
@export var projection: Node3D
@onready var _projection_height := projection.position.y if projection != null else 0.0
var _total := -1.0
var _meshes: Array[GeometryInstance3D] = []
var _last_progress := Vector2(-1, -1)
var _last_spread := -1.0
var _last_impact_time := -1.0
func _ready() -> void:
	for node in find_children("*","GeometryInstance3D",true,false):
		_meshes.append(node)
	_show()
func _process(_delta: float) -> void:
	_show()
## How far in (0..1) and how much is left of the fade-out (1 until the last `out_seconds`).
func progress() -> Vector2:
	var spell := get_parent()
	var left: float = spell.get("seconds") if spell != null and spell.get("seconds") != null else 0.0
	if _total < 0.0: _total = maxf(left,0.01)
	return Vector2(clampf((_total-left)/in_seconds,0.0,1.0),clampf(left/out_seconds,0.0,1.0))
func _show() -> void:
	var p := progress()
	var radius = get_parent().get("radius") if get_parent() != null else null
	var spread: float = (radius if radius != null else authored_radius)/authored_radius
	# The GPU rolls the fog and turns the runes. Once a field settles, its instance data stays constant.
	var impact_time := clampf(_total - float(get_parent().get("seconds")), 0.0, 1.8) if projection != null else 0.0
	if p == _last_progress and spread == _last_spread and impact_time == _last_impact_time: return
	_last_progress = p
	_last_spread = spread
	_last_impact_time = impact_time
	var grow := maxf(0.001, lerpf(grow_from,1.0,1.0-pow(1.0-p.x,3.0)))
	scale = Vector3(spread*grow,lerpf(1.0,grow,grow_height),spread*grow)
	if perimeter != null:
		perimeter.scale = Vector3(1.0 / grow, 1.0, 1.0 / grow)
	if projection != null:
		projection.position.y = _projection_height + lerpf(-0.34, 0.25, smoothstep(0.06, 1.45, impact_time))
		projection.visible = impact_time < 1.65
	var fade := minf(smoothstep(0.0,1.0,p.x),p.y)
	for mesh in _meshes:
		mesh.set_instance_shader_parameter(&"draw_in",p.x)
		mesh.set_instance_shader_parameter(&"fade",fade)
		if projection != null:
			mesh.set_instance_shader_parameter(&"spell_age",impact_time)
