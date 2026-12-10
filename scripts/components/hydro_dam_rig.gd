extends "res://scripts/components/generator_rig.gd"
## Drives the Cyborg Three Gorges Hydro Dam's animated turbine/floodgate/spray clips (`Idle`, `Run`, `Build`,
## `Die`) and updates per-instance water cascade, tailrace turbulence, and spray intensity shaders when active.

var _water_mats: Array[ShaderMaterial] = []
var _last_on := true

func _ready() -> void:
	for child in find_children("*", "MeshInstance3D", true, false):
		var mi := child as MeshInstance3D
		if mi != null and mi.material_override is ShaderMaterial:
			var dup := (mi.material_override as ShaderMaterial).duplicate() as ShaderMaterial
			mi.material_override = dup
			_water_mats.append(dup)
	super._ready()
	_apply_water(false)

func show_running(on: bool) -> void:
	super.show_running(on)
	_apply_water(running())

func _apply_water(on: bool) -> void:
	if on == _last_on and not _water_mats.is_empty():
		return
	_last_on = on
	var intensity := 1.0 if on else 0.16
	for mat in _water_mats:
		if mat.shader == null:
			continue
		var s_path := mat.shader.resource_path
		if s_path.ends_with("hydro_dam_cascade.gdshader"):
			mat.set_shader_parameter(&"flow_intensity", intensity)
		elif s_path.ends_with("hydro_dam_pool.gdshader"):
			var tail: Variant = mat.get_shader_parameter(&"is_tailrace")
			if tail == null or float(tail) > 0.5:
				mat.set_shader_parameter(&"turbulence", intensity)
			else:
				mat.set_shader_parameter(&"turbulence", 0.35 if on else 0.12)
		elif s_path.ends_with("hydro_dam_spray.gdshader"):
			mat.set_shader_parameter(&"spray_intensity", 1.0 if on else 0.0)
