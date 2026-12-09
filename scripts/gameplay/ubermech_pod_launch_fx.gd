extends Node3D
## Short-lived rocket launch flare and propellant smoke puff at an Ubermech pod tube.
@onready var _flare: Node3D = $Flare
@onready var _smoke: MeshInstance3D = $Smoke
@onready var _light: OmniLight3D = $Light

func launch(origin: Vector3, axis: Vector3) -> void:
	global_position = origin
	var dir := axis.normalized()
	if dir.length_squared() > 0.001:
		look_at(origin + dir, Vector3.FORWARD if absf(dir.y) > 0.99 else Vector3.UP)
	if _smoke and _smoke.mesh:
		var mat := StandardMaterial3D.new()
		mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		mat.albedo_color = Color(0.82, 0.78, 0.72, 0.78)
		_smoke.material_override = mat
	var tw := create_tween().set_parallel()
	if _flare:
		_flare.scale = Vector3(1.15, 1.15, 1.35)
		tw.tween_property(_flare, "scale", Vector3(0.02, 0.02, 0.02), 0.11).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	if _smoke:
		_smoke.scale = Vector3.ONE * 0.28
		tw.tween_property(_smoke, "scale", Vector3.ONE * 1.45, 0.24).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
		tw.tween_property(_smoke, "position:z", -0.58, 0.24).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
		if _smoke.material_override:
			tw.tween_property(_smoke.material_override, "albedo_color:a", 0.0, 0.24)
	if _light:
		_light.light_energy = 2.6
		tw.tween_property(_light, "light_energy", 0.0, 0.12)
	tw.chain().tween_callback(queue_free)
