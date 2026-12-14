extends SceneTree
## Folds a unit model's static pieces into the moving part each rides on, and saves the result as a model scene of
## its own (docs/PERFORMANCE.md, Merged models). Every MeshInstance3D is a transform the engine updates each frame the
## unit moves and at least one draw call per pass, so a model made of 59 pieces costs far more than one of 15.
##
## For each entry in MODELS:
## - `keep` names the pieces that must stay their own nodes: the ones a script or a death clip moves, hides, recolours
##   or looks up by name. Everything else that is a MeshInstance3D with no children of its own is folded into its
##   nearest kept MeshInstance3D ancestor, one surface per material (so team paint, found by material name, still works).
## - `fold` (default true) folds those pieces. Set it false to keep every piece and only flatten.
## - `flatten` (default false) then turns each piece's plain-colour surfaces into one: a StandardMaterial3D with no
##   textures, glow or transparency, whose only settings are its colour, roughness, metallic, vertex colour and sides.
##   The colour goes into the vertex colour (sRGB, times any vertex colour it used), roughness and metallic into UV2,
##   and one shared flat_finish shader reads them back. Team paint, glowing, see-through and textured surfaces stay
##   their own. Pieces keep their names, so scripts and clips that look them up still find them.
## - Effects scenes inside the model (muzzle flashes) stay instances and are left alone.
## - The merged meshes are saved beside the GLB in `assets/models/units/merged/`, the scene at `out`.
## The source scene, the GLB and the Blender files are not changed. Run it again whenever the model changes:
##   Godot --headless --path . --script res://scripts/tools/merge_model_parts.gd [-- <id> ...]
const MODELS := {
	"tank": {
		"source": "res://scenes/models/tank_model.tscn",
		"out": "res://scenes/models/tank_model_merged.tscn",
		"flatten": true,
		"keep": ["Tank_Hull","Tank_Turret","Barrel_Mount","Tank_Barrel","Turret_Hatch","Aux_Turret","Hull_Driver_Hatch",
			"Drive_Sprocket_L","Drive_Sprocket_R","Idler_Wheel_L","Idler_Wheel_R",
			"Track_Links_L","Track_Links_R","Road_Wheels_L","Road_Wheels_R","Return_Rollers_L","Return_Rollers_R",
			"Neon_Headlamp_L","Neon_Headlamp_R","Neon_Sensor_Lens"],
	},
	"scout": {"source": "res://scenes/models/scout_model.tscn", "out": "res://scenes/models/scout_model_merged.tscn",
		"fold": false, "flatten": true},
	"round_table_marine": {"source": "res://scenes/models/round_table_marine_model.tscn",
		"out": "res://scenes/models/round_table_marine_model_merged.tscn", "fold": false, "flatten": true},
	"forester_maiden": {"source": "res://scenes/models/forester_maiden_model.tscn",
		"out": "res://scenes/models/forester_maiden_model_merged.tscn", "fold": false, "flatten": true},
	"warhound": {"source": "res://scenes/models/warhound_model.tscn", "out": "res://scenes/models/warhound_model_merged.tscn",
		"fold": false, "flatten": true},
}
const FLAT_SHADERS := {
	BaseMaterial3D.CULL_BACK: preload("res://assets/shaders/flat_finish_one_sided.gdshader"),
	BaseMaterial3D.CULL_DISABLED: preload("res://assets/shaders/flat_finish_two_sided.gdshader"),
}
## The settings a flattened material may differ in from a new StandardMaterial3D.
const FLAT_FREE := ["albedo_color","roughness","metallic","vertex_color_use_as_albedo","vertex_color_is_srgb","cull_mode",
	"resource_name","resource_path","resource_local_to_scene","script"]
## False builds the merged model without writing anything and leaves it in `built` for the caller to free:
## tests/merged_models_fresh_test.gd compares that with the saved scene.
var writing := true
var built: Node3D
var _flat_materials := {}
var _plain_signature := {}
const MESH_DIR := "res://assets/models/units/merged/"

func _initialize() -> void: call_deferred("run")

func run() -> void:
	var ids: Array = OS.get_cmdline_user_args()
	if ids.is_empty(): ids = MODELS.keys()
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(MESH_DIR))
	for id in ids:
		if not MODELS.has(id): push_error("No merge entry for %s" % id); quit(1); return
		var err := merge(id,MODELS[id])
		if err != OK: push_error("Merging %s failed: %s" % [id,error_string(err)]); quit(1); return
	print("MERGE_MODEL_PARTS_DONE")
	quit()

## Inside an effects scene (a node instanced from another scene, below the model's own GLB).
func _in_effect(model: Node, node: Node) -> bool:
	var at := node
	while at != model and at != null:
		if not at.scene_file_path.is_empty() and not at.scene_file_path.ends_with(".glb"): return true
		at = at.get_parent()
	return false

func merge(id: String, entry: Dictionary) -> Error:
	var model: Node3D = load(entry.source).instantiate()
	root.add_child(model)
	var keep: Array = entry.get("keep",[])
	var folded := 0
	var groups := {}  # kept MeshInstance3D -> Array of [MeshInstance3D, Transform3D relative to it]
	for node in (model.find_children("*","MeshInstance3D",true,false) if entry.get("fold",true) else []):
		if _in_effect(model,node): continue
		if keep.has(String(node.name)):
			if not groups.has(node): groups[node] = [[node,Transform3D.IDENTITY]]
			continue
		if node.get_child_count() > 0: push_error("%s has children and is not kept" % node.name); return ERR_INVALID_DATA
		var target: Node = node.get_parent()
		while target != model and not (target is MeshInstance3D and keep.has(String(target.name))): target = target.get_parent()
		if target == model: push_error("%s has no kept piece to fold into" % node.name); return ERR_INVALID_DATA
		if not groups.has(target): groups[target] = [[target,Transform3D.IDENTITY]]
		groups[target].append([node,(target as Node3D).global_transform.affine_inverse()*(node as Node3D).global_transform])
	for target in groups:
		var parts: Array = groups[target]
		if parts.size() == 1: continue
		var by_material := {}  # Material -> SurfaceTool
		var order: Array = []
		for part in parts:
			var piece: MeshInstance3D = part[0]
			if piece.mesh == null: continue
			for s in piece.mesh.get_surface_count():
				var material: Material = piece.get_active_material(s)
				if not by_material.has(material):
					var tool := SurfaceTool.new()
					by_material[material] = tool
					order.append(material)
				(by_material[material] as SurfaceTool).append_from(piece.mesh,s,part[1])
		var mesh := ArrayMesh.new()
		for material in order:
			var tool: SurfaceTool = by_material[material]
			tool.set_material(material)
			tool.commit(mesh)
		mesh = _with_lods(mesh)
		if writing:
			var path := MESH_DIR+"%s_%s.res" % [id,String(target.name).to_lower()]
			var err := ResourceSaver.save(mesh,path)
			if err != OK: return err
			mesh.take_over_path(path)
		(target as MeshInstance3D).mesh = mesh
		(target as MeshInstance3D).material_override = null
		for part in parts:
			if part[0] != target:
				part[0].get_parent().remove_child(part[0])
				part[0].free()
				folded += 1
	var flattened := 0
	if entry.get("flatten",false):
		for node in model.find_children("*","MeshInstance3D",true,false):
			if _in_effect(model,node): continue
			flattened += flatten(node as MeshInstance3D)
	# Pieces kept as they were keep their meshes in files too, so the scene stays small text.
	for node in (model.find_children("*","MeshInstance3D",true,false) if writing else []):
		if _in_effect(model,node) or node.mesh == null: continue
		var own: String = node.mesh.resource_path
		if not own.is_empty() and not own.contains("::"): continue
		var path := MESH_DIR+"%s_%s.res" % [id,String(node.name).to_lower()]
		var err := ResourceSaver.save(node.mesh,path)
		if err != OK: return err
		node.mesh.take_over_path(path)
	# Scripts ran when the model entered the tree (the animator samples its Shoot clip), so its skeletons are posed.
	# Save them as the source scene has them, or the animator measures its gun line from the wrong pose.
	var unposed: Node = load(entry.source).instantiate()
	for skeleton in model.find_children("*","Skeleton3D",true,false):
		var clean := unposed.get_node_or_null(model.get_path_to(skeleton)) as Skeleton3D
		if clean == null: push_error("%s: no skeleton at %s in the source" % [id,model.get_path_to(skeleton)]); unposed.free(); return ERR_INVALID_DATA
		for b in skeleton.get_bone_count():
			skeleton.set_bone_pose(b,clean.get_bone_pose(b))
	unposed.free()
	# Everything in the model becomes the new scene's own, except inside the effects scenes.
	for node in model.find_children("*","",true,false):
		if _in_effect(model,node) and not (not node.scene_file_path.is_empty() and not node.scene_file_path.ends_with(".glb")): continue
		node.owner = model
		if node.scene_file_path.ends_with(".glb"): node.scene_file_path = ""
	if not writing:
		model.get_parent().remove_child(model)
		built = model
		return OK
	var packed := PackedScene.new()
	var err := packed.pack(model)
	if err != OK: return err
	err = ResourceSaver.save(packed,entry.out)
	var meshes := model.find_children("*","MeshInstance3D",true,false).filter(func(m): return not _in_effect(model,m))
	var surfaces := 0
	for m in meshes: surfaces += m.mesh.get_surface_count() if m.mesh else 0
	print("%s: folded %d pieces, flattened %d surfaces; %d model pieces, %d surfaces -> %s" % [id,folded,flattened,meshes.size(),surfaces,entry.out])
	model.free()
	return err

## A material flatten() may fold: a StandardMaterial3D set only in the FLAT_FREE settings, with one or two sides.
func _plain(material: Material) -> bool:
	if not (material is StandardMaterial3D) or material.resource_name.begins_with("team_color"): return false
	var b := material as StandardMaterial3D
	if not FLAT_SHADERS.has(b.cull_mode): return false
	var key := b.cull_mode
	if not _plain_signature.has(key):
		var fresh := StandardMaterial3D.new()
		fresh.cull_mode = key
		_plain_signature[key] = _signature(fresh)
	return _signature(b) == _plain_signature[key]

func _signature(material: StandardMaterial3D) -> String:
	var out := []
	for p in material.get_property_list():
		if p.usage & PROPERTY_USAGE_STORAGE and not FLAT_FREE.has(p.name): out.append("%s=%s" % [p.name,material.get(p.name)])
	return ",".join(out)

## Folds the piece's plain-colour surfaces into one per side setting; returns how many surfaces went.
func flatten(piece: MeshInstance3D) -> int:
	var source := piece.mesh as ArrayMesh
	if source == null or piece.material_override != null or source.get_blend_shape_count() > 0: return 0
	var flat := {}  # cull mode -> Array of surface arrays
	var plain_count := 0
	for s in source.get_surface_count():
		if _plain(piece.get_active_material(s)) and source.surface_get_primitive_type(s) == Mesh.PRIMITIVE_TRIANGLES:
			var arrays := source.surface_get_arrays(s)
			if arrays[Mesh.ARRAY_TEX_UV2] != null: return 0
			plain_count += 1
	if plain_count < 2: return 0
	var mesh := ArrayMesh.new()
	var kept := []
	var weights := SurfaceTool.SKIN_4_WEIGHTS
	for s in source.get_surface_count():
		var material := piece.get_active_material(s)
		if source.surface_get_format(s) & Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS: weights = SurfaceTool.SKIN_8_WEIGHTS
		if not (_plain(material) and source.surface_get_primitive_type(s) == Mesh.PRIMITIVE_TRIANGLES):
			kept.append([s,material])
			continue
		var b := material as StandardMaterial3D
		var arrays := source.surface_get_arrays(s)
		var count: int = (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
		var colours := PackedColorArray()
		colours.resize(count)
		var finish := PackedVector2Array()
		finish.resize(count)
		var own = arrays[Mesh.ARRAY_COLOR]
		var base := b.albedo_color.srgb_to_linear()
		for i in count:
			var c := base
			if b.vertex_color_use_as_albedo and own != null:
				var v: Color = own[i]
				c = base*(v.srgb_to_linear() if b.vertex_color_is_srgb else v)
			colours[i] = Color(c.r,c.g,c.b,1.0).linear_to_srgb()
			finish[i] = Vector2(b.roughness,b.metallic)
		arrays[Mesh.ARRAY_COLOR] = colours
		arrays[Mesh.ARRAY_TEX_UV2] = finish
		if not flat.has(b.cull_mode): flat[b.cull_mode] = []
		flat[b.cull_mode].append([arrays,source.surface_get_format(s)])
	for cull in flat:
		var tool := SurfaceTool.new()
		tool.set_skin_weight_count(weights)
		for part in flat[cull]:
			var one := ArrayMesh.new()
			one.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,part[0],[],{},part[1] & ~Mesh.ARRAY_FORMAT_BLEND_SHAPE_MASK | Mesh.ARRAY_FORMAT_COLOR | Mesh.ARRAY_FORMAT_TEX_UV2)
			tool.append_from(one,0,Transform3D.IDENTITY)
		if not _flat_materials.has(cull):
			var material := ShaderMaterial.new()
			material.shader = FLAT_SHADERS[cull]
			material.resource_name = "flat_finish"
			_flat_materials[cull] = material
		tool.set_material(_flat_materials[cull])
		tool.commit(mesh)
	for entry in kept:
		var arrays := source.surface_get_arrays(entry[0])
		mesh.add_surface_from_arrays(source.surface_get_primitive_type(entry[0]),arrays,[],{},source.surface_get_format(entry[0]) & ~Mesh.ARRAY_FORMAT_BLEND_SHAPE_MASK)
		mesh.surface_set_material(mesh.get_surface_count()-1,entry[1])
		mesh.surface_set_name(mesh.get_surface_count()-1,source.surface_get_name(entry[0]))
	mesh = _with_lods(mesh)
	piece.mesh = mesh
	for s in mesh.get_surface_count(): piece.set_surface_override_material(s,null)
	return plain_count - flat.size()

## Gives a rebuilt mesh simpler versions for the distance again, as the import gave the pieces it came from
## (docs/PERFORMANCE.md); without them a merged model draws every triangle at any zoom.
func _with_lods(mesh: ArrayMesh) -> ArrayMesh:
	var importer := ImporterMesh.new()
	for s in mesh.get_surface_count():
		importer.add_surface(mesh.surface_get_primitive_type(s),mesh.surface_get_arrays(s),[],{},mesh.surface_get_material(s),
			mesh.surface_get_name(s),mesh.surface_get_format(s) & ~Mesh.ARRAY_FORMAT_BLEND_SHAPE_MASK)
	importer.generate_lods(25.0,60.0,[])
	return importer.get_mesh()
