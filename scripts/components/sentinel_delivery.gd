extends Node3D
## The field already exists. These transforms time the visual journey and its arrival ripple.
@export var release_delay := 0.2
@export var travel_time := 0.35
@export var arc_height_per_metre := 0.26
@export var target_lift := 0.08
@export var impact_radius := 1.35
@onready var ribbon: MeshInstance3D = $Ribbon
@onready var impact: MeshInstance3D = $Impact
@onready var prism: Node3D = get_node_or_null("Prism")
var socket: Node3D
var pour: MeshInstance3D
var destination: Vector3
var age := 0.0

func launch(instrument: Node3D, point: Vector3, vapor: MeshInstance3D = null) -> void:
	socket = instrument
	pour = vapor
	destination = point + Vector3.UP * target_lift
	top_level = true
	global_transform = Transform3D(Basis.IDENTITY, instrument.global_position)
	impact.global_position = destination
	_update_path(0.0)

func _process(delta: float) -> void:
	age += delta
	var progress := maxf(0.0, (age - release_delay) / travel_time)
	if progress < 1.65:
		if progress < 1.0 and is_instance_valid(socket):
			global_position = socket.global_position
		_update_path(progress)
	else:
		ribbon.hide()
	if progress >= 1.0:
		var arrival := clampf((age - release_delay - travel_time) / 0.32, 0.0, 1.0)
		impact.visible = true
		impact.global_position = destination
		impact.scale = Vector3.ONE * lerpf(0.22, impact_radius, ease(arrival, 0.55))
		impact.transparency = smoothstep(0.22, 1.0, arrival)
		if arrival >= 1.0: queue_free()

func _update_path(progress: float) -> void:
	var end := destination - global_position
	var crest := Vector3.UP * minf(4.2, end.length() * arc_height_per_metre)
	# The ribbon leaves the raised cup along the tangent of the same arc as the long trail.
	if is_instance_valid(pour):
		var local_basis := pour.global_basis.orthonormalized().inverse()
		var heading := (end + 4.0 * crest).normalized()
		pour.set_instance_shader_parameter(&"end_offset", local_basis * heading * 0.74)
		pour.set_instance_shader_parameter(&"bow", local_basis * Vector3.UP * 0.085)
	ribbon.visible = progress > 0.0
	ribbon.set_instance_shader_parameter(&"end_offset", end)
	ribbon.set_instance_shader_parameter(&"bow", crest)
	ribbon.set_instance_shader_parameter(&"flight", progress)
	ribbon.custom_aabb = AABB(Vector3.ZERO, Vector3.ZERO).expand(end).expand(crest).expand(end + crest).grow(0.8)
	if prism:
		prism.visible = progress > 0.0 and progress < 1.0
		prism.position = end * minf(progress, 1.0)
		if end.length_squared() > 0.00001:
			var up := Vector3.RIGHT if absf(end.normalized().y) > 0.98 else Vector3.UP
			prism.basis = Basis.looking_at(end, up)
