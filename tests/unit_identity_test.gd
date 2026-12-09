extends SceneTree
# Headless: the colour blocks that tell the Scout and the Grenadier apart from the game camera
# (docs/SCOUT_MODEL.md and docs/GRENADIER_MODEL.md, "From the game camera") are still in the models. Each is an area
# of the material the game repaints in the team colour, so a model exported from an older working file fails here.
const MODELS := {
	"scout": {"scene": "res://scenes/models/scout_model.tscn", "material": "team_color", "at_least": 1.2},
	"grenadier": {"scene": "res://scenes/models/grenadier_model.tscn", "material": "Oxblood trim", "at_least": 0.85},
}
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
func painted_area(model: Node3D, material_name: String) -> float:
	var total := 0.0
	for node in model.find_children("*","MeshInstance3D",true,false):
		var part := node as MeshInstance3D
		if part.mesh == null: continue
		for surface in range(part.mesh.get_surface_count()):
			var material := part.mesh.surface_get_material(surface)
			if material == null or material.resource_name != material_name: continue
			var arrays := part.mesh.surface_get_arrays(surface)
			var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var corners: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
			for i in range(0,corners.size(),3):
				total += (points[corners[i+1]]-points[corners[i]]).cross(points[corners[i+2]]-points[corners[i]]).length()*0.5
	return total
func run() -> void:
	for unit in MODELS:
		var spec: Dictionary = MODELS[unit]
		var model: Node3D = load(spec.scene).instantiate()
		root.add_child(model)
		await process_frame
		var area := painted_area(model,spec.material)
		if not check(area >= spec.at_least,"%s should carry at least %.2f m2 of %s, found %.2f" % [unit,spec.at_least,spec.material,area]): return
		model.queue_free()
	print("UNIT_IDENTITY_TEST_PASSED")
	quit(0)
