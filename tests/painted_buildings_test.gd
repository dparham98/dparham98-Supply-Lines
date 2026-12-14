extends SceneTree
# Headless: the buildings textured after the pilot (docs/TEXTURING_PILOT.md). Each model scene carries the one baked
# material with its colour, shading and relief maps, keeps its team-colour surfaces paintable where it has them, and
# keeps the clips the game plays.
const TeamPaint = preload("res://scripts/components/team_paint.gd")
const MODELS := {
	"chapterhouse": {"team": true, "clips": ["Idle", "Build", "Die", "Print"]},
	"dragon_yard": {"team": true, "clips": ["Idle", "Build", "Die", "Work"]},
	"foundry": {"team": true, "clips": ["Idle", "Build", "Die", "Research"]},
	"generator": {"team": false, "clips": ["Idle", "Build", "Die", "Run"]},
	# The Yangtze dam keeps its three glass finishes as their own glossy materials on four parts (docs/HYDRO_DAM_MODEL.md).
	"hydro_dam": {"team": true, "clips": ["Idle", "Build", "Die", "Run"], "flat": 24},
	"tank_factory": {"team": false, "clips": ["Idle", "Build", "Die", "Produce"]},
	"temple_of_science": {"team": true, "clips": ["Idle", "Build", "Die", "Research"]},
	# Batch 2. The train scene holds the cargo car's model, whose baked material carries the car's name.
	"iron_mine": {"clips": []},
	"portal_mine": {"clips": []},
	"air_balloon": {"clips": []},
	"knights_train": {"clips": [], "material": "knights_train"},
	# Batch 3. The Depot scene also holds its truck; the Drone's team colour is its "Oxide red" material.
	# Gemini's Depot (2026-12-13): the parts folded away at rest keep their own finishes, as before, but there are more of them.
	"depot": {"team": true, "clips": ["deploy", "tractor_exit"], "flat": 32},
	"depot_truck": {"team": true, "clips": ["assemble"]},
	"cargo_truck": {"team": true, "clips": []},
	"drone": {"team": true, "clips": ["Rest", "Run", "Die"]},
	"train": {"team": true, "clips": [], "material": "maglev_train"},
}
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
func run() -> void:
	for model_name in MODELS:
		var spec: Dictionary = MODELS[model_name]
		var model: Node3D = load("res://scenes/models/%s_model.tscn" % model_name).instantiate()
		root.add_child(model)
		await process_frame
		var painted: StandardMaterial3D = null
		var flat := 0
		for node in model.find_children("*","MeshInstance3D",true,false):
			var part := node as MeshInstance3D
			if part.mesh == null: continue
			for surface in range(part.mesh.get_surface_count()):
				var material := part.mesh.surface_get_material(surface) as StandardMaterial3D
				if material == null: continue
				if material.resource_name == str(spec.get("material",model_name))+"_painted_pbr": painted = material
				elif material.albedo_texture == null and not material.emission_enabled and material.transparency == BaseMaterial3D.TRANSPARENCY_DISABLED and not material.resource_name.begins_with("team_color"): flat += 1
		if not check(painted != null,"%s should carry its baked material" % model_name): return
		if not check(painted.albedo_texture != null and painted.normal_enabled and painted.normal_texture != null and painted.ao_enabled and painted.ao_texture != null and painted.roughness_texture != null,"%s's baked material should have its colour, relief and shading maps" % model_name): return
		# A few flat surfaces remain by design: emblems, hazard paint, and parts that only appear during a clip.
		if not check(flat <= spec.get("flat",18),"%s should have few flat surfaces left, found %d" % [model_name,flat]): return
		var count: int = TeamPaint.apply(model,"enemy")
		if spec.has("team") and not check((count > 0) == spec.team,"%s team paint: %d surfaces painted" % [model_name,count]): return
		var player := model.find_child("AnimationPlayer",true,false) as AnimationPlayer
		for clip in spec.clips:
			if not check(player != null and player.has_animation(clip),"%s should keep its %s clip" % [model_name,clip]): return
		model.queue_free()
	print("PAINTED_BUILDINGS_TEST_PASSED")
	quit(0)
