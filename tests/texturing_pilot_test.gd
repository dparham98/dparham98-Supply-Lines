extends SceneTree
## Headless regression suite for the painterly texturing pilot (docs/TEXTURING_PILOT.md).
## Verifies imported PBR textures (albedo/ORM/normal), material consolidation,
## Barracks wolf emblem preservation, team_color intactness, shared team_paint
## non-modification, animations/gameplay sockets, and GLB image budgets. The pilot's two
## infantry were returned to flat on 2026-12-03 (infantry are not baked): it checks they stay so.

const TeamPaint = preload("res://scripts/components/team_paint.gd")

const PILOT_SPECS := [
	{
		"scene": "res://scenes/models/barracks_model.tscn",
		"glb": "res://assets/models/buildings/barracks.glb",
		"baked_mat": "barracks_painted_pbr",
		"max_mats": 9,  # hazard paint keeps its own flat material, so its stripes stay crisp at play zoom
		"team_painted": false,
		"clips": [&"Idle", &"Build", &"Print", &"Die"],
	},
	{
		"scene": "res://scenes/models/forge_model.tscn",
		"glb": "res://assets/models/buildings/forge.glb",
		"baked_mat": "forge_painted_pbr",
		"max_mats": 9,
		"team_painted": true,
		"clips": [&"Idle", &"Research", &"Build", &"Die"],
	},
]

## Infantry stay flat: no baked images in the file, no baked material on the model.
const FLAT_UNITS := [
	{"scene": "res://scenes/models/infantry_model.tscn", "glb": "res://assets/models/units/infantry.glb"},
	{"scene": "res://scenes/models/round_table_marine_model.tscn", "glb": "res://assets/models/units/round_table_marine.glb"},
]

const TEAM_PAINT_TRES := [
	"res://assets/materials/units/team_paint_player.tres",
	"res://assets/materials/units/team_paint_player_shadow.tres",
	"res://assets/materials/units/team_paint_enemy.tres",
	"res://assets/materials/units/team_paint_enemy_shadow.tres",
	"res://assets/materials/units/team_paint_neutral.tres",
	"res://assets/materials/units/team_paint_neutral_shadow.tres",
]


func _initialize() -> void:
	call_deferred("run")


func _check(ok: bool, msg: String) -> bool:
	if not ok:
		push_error("TEXTURING_PILOT_TEST_FAILED: " + msg)
		quit(1)
	return ok


func _audit_glb_binary(spec: Dictionary) -> bool:
	var raw := FileAccess.get_file_as_bytes(spec.glb)
	if not _check(raw.size() >= 28 and raw.decode_u32(0) == 0x46546C67, "%s is not a valid GLB" % spec.glb):
		return false
	var json_len := raw.decode_u32(12)
	var parsed: Variant = JSON.parse_string(raw.slice(20, 20 + json_len).get_string_from_utf8())
	if not _check(parsed is Dictionary, "%s JSON chunk invalid" % spec.glb):
		return false
	var g := parsed as Dictionary
	var mats: Array = g.get("materials", [])
	var imgs: Array = g.get("images", [])
	var bvs: Array = g.get("bufferViews", [])

	if not _check(mats.size() <= int(spec.max_mats), "%s material count %d > %d" % [spec.glb, mats.size(), int(spec.max_mats)]):
		return false
	if not _check(imgs.size() == 3, "%s expected 3 embedded images, got %d" % [spec.glb, imgs.size()]):
		return false

	var img_bytes := {}
	for im in imgs:
		var bv_idx := int(im.get("bufferView", -1))
		if not _check(bv_idx >= 0 and bv_idx < bvs.size(), "%s missing image bufferView" % spec.glb):
			return false
		img_bytes[str(im.get("name", ""))] = int(bvs[bv_idx].get("byteLength", 0))

	for required in ["painted_albedo", "painted_orm", "painted_normal"]:
		if not _check(img_bytes.get(required, 0) > 0, "%s missing image %s" % [spec.glb, required]):
			return false
	if not _check(int(img_bytes["painted_orm"]) < int(img_bytes["painted_albedo"]), "%s ORM (%d B) should be smaller than Albedo (%d B)" % [spec.glb, int(img_bytes["painted_orm"]), int(img_bytes["painted_albedo"])]):
		return false
	return true


func run() -> void:
	for tres_path in TEAM_PAINT_TRES:
		var mat := load(tres_path) as StandardMaterial3D
		if not _check(mat != null, "Failed to load " + tres_path):
			return
		if not _check(mat.albedo_texture == null, "%s should remain unmodified (albedo_texture == null) in pilot PR" % tres_path):
			return

	for spec in PILOT_SPECS:
		if not _audit_glb_binary(spec):
			return

		var packed := load(spec.scene) as PackedScene
		if not _check(packed != null, "Failed to load " + spec.scene):
			return
		var model: Node3D = packed.instantiate()
		root.add_child(model)

		var found_baked := false
		for node in model.find_children("*", "MeshInstance3D", true, false):
			var mi := node as MeshInstance3D
			if mi.mesh == null:
				continue
			for s in mi.mesh.get_surface_count():
				var m := mi.mesh.surface_get_material(s)
				if m != null and m.resource_name == spec.baked_mat:
					found_baked = true
					var sm := m as StandardMaterial3D
					if not _check(sm != null, "%s: %s is not StandardMaterial3D" % [spec.scene, spec.baked_mat]):
						model.free()
						return
					if not _check(sm.albedo_texture != null and sm.roughness_texture != null and sm.ao_texture != null, "%s missing albedo/roughness/AO texture" % spec.baked_mat):
						model.free()
						return
					if not _check(sm.normal_enabled and sm.normal_texture != null, "%s missing enabled normal_texture" % spec.baked_mat):
						model.free()
						return
					if not _check(mi.get_surface_override_material(s) == null, "%s baked surface unexpectedly overridden on %s" % [spec.baked_mat, mi.name]):
						model.free()
						return

		if not _check(found_baked, "%s missing material %s" % [spec.scene, spec.baked_mat]):
			model.free()
			return

		if spec.team_painted:
			for team_name in ["player", "enemy"]:
				var count := TeamPaint.apply(model, team_name)
				if not _check(count >= 1, "%s TeamPaint.apply(%s) painted 0 surfaces" % [spec.scene, team_name]):
					model.free()
					return
				for node in model.find_children("*", "MeshInstance3D", true, false):
					var mi := node as MeshInstance3D
					if mi.mesh == null:
						continue
					for s in mi.mesh.get_surface_count():
						var base := mi.mesh.surface_get_material(s)
						if base != null and base.resource_name == spec.baked_mat:
							var ov := mi.get_surface_override_material(s)
							if not _check(ov == null or not ov.resource_name.begins_with("team_paint"), "%s baked material overwritten by team paint" % spec.scene):
								model.free()
								return

		var ap := model.find_child("AnimationPlayer", true, false) as AnimationPlayer
		if not _check(ap != null, "%s missing AnimationPlayer" % spec.scene):
			model.free()
			return
		for clip in spec.clips:
			if not _check(ap.has_animation(clip), "%s missing clip %s" % [spec.scene, String(clip)]):
				model.free()
				return

		if spec.baked_mat == "barracks_painted_pbr":
			var fang := model.find_child("roof_fang", true, false) as MeshInstance3D
			if not _check(fang != null and fang.mesh != null, "Barracks missing roof_fang"):
				model.free()
				return
			var fang_mats := {}
			for s in fang.mesh.get_surface_count():
				var fm := fang.mesh.surface_get_material(s) as StandardMaterial3D
				if fm != null:
					fang_mats[fm.resource_name] = fm
			if not _check(fang_mats.has("bar_black") and fang_mats.has("sensor_red"), "Barracks roof_fang missing bar_black or sensor_red"):
				model.free()
				return
			if not _check(not fang_mats.has("barracks_painted_pbr"), "Barracks roof_fang should stay outside baked atlas"):
				model.free()
				return
			if not _check((fang_mats["sensor_red"] as StandardMaterial3D).emission_enabled, "Barracks roof_fang sensor_red emission disabled"):
				model.free()
				return

		model.free()

	for unit in FLAT_UNITS:
		var raw := FileAccess.get_file_as_bytes(unit.glb)
		if not _check(raw.size() >= 28 and raw.decode_u32(0) == 0x46546C67, "%s is not a valid GLB" % unit.glb):
			return
		var gltf: Variant = JSON.parse_string(raw.slice(20, 20 + raw.decode_u32(12)).get_string_from_utf8())
		if not _check(gltf is Dictionary, "%s JSON chunk invalid" % unit.glb):
			return
		for image in (gltf as Dictionary).get("images", []):
			if not _check(not str(image.get("name", "")).begins_with("painted_"), "%s should stay flat but holds baked image %s" % [unit.glb, image.get("name", "")]):
				return
		var model: Node3D = (load(unit.scene) as PackedScene).instantiate()
		root.add_child(model)
		for node in model.find_children("*", "MeshInstance3D", true, false):
			var mi := node as MeshInstance3D
			if mi.mesh == null:
				continue
			for s in mi.mesh.get_surface_count():
				var m := mi.mesh.surface_get_material(s)
				if not _check(m == null or not m.resource_name.ends_with("_painted_pbr"), "%s should stay flat but has %s" % [unit.scene, m.resource_name if m else ""]):
					model.free()
					return
		model.free()

	print("TEXTURING_PILOT_TEST_PASSED")
	quit(0)
