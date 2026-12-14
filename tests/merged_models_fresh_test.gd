extends "res://scripts/tools/merge_model_parts.gd"
## Headless: every merged unit model the game uses is up to date with its source (docs/PERFORMANCE.md, Merged models).
## The merged scenes are copies made by scripts/tools/merge_model_parts.gd, and nothing remakes them when a GLB or
## model scene changes. This rebuilds each one in memory, writing nothing, and compares it with the saved scene: its
## pieces, their surfaces, materials and vertices, the skeletons' saved poses and the clips. A difference means the
## source changed since the copy was made: run the tool again for that model.

func _initialize() -> void:
	writing = false
	call_deferred("check_all")

func check_all() -> void:
	var stale: Array[String] = []
	for id in MODELS:
		var entry: Dictionary = MODELS[id]
		var err := merge(id,entry)
		if err != OK or built == null:
			push_error("Could not rebuild %s: %s" % [id,error_string(err)]); quit(1); return
		var saved: Node3D = load(entry.out).instantiate()
		var problem := difference(built,saved)
		built.free(); built = null
		saved.free()
		if not problem.is_empty(): stale.append("%s (%s)" % [id,problem])
	if not stale.is_empty():
		push_error("Merged models out of date with their source; run Godot --headless --path . --script res://scripts/tools/merge_model_parts.gd -- <id>: %s" % ", ".join(stale))
		quit(1); return
	print("MERGED_MODELS_FRESH_TEST_PASSED")
	quit()

## The first way `built` and `saved` differ, or "" when they match.
func difference(fresh: Node3D, saved: Node3D) -> String:
	var fresh_meshes := _meshes(fresh)
	var saved_meshes := _meshes(saved)
	if fresh_meshes.keys() != saved_meshes.keys(): return "pieces %s, saved %s" % [fresh_meshes.keys(),saved_meshes.keys()]
	for path in fresh_meshes:
		var a: Mesh = (fresh_meshes[path] as MeshInstance3D).mesh
		var b: Mesh = (saved_meshes[path] as MeshInstance3D).mesh
		if (a == null) != (b == null): return "%s has a mesh in only one" % path
		if a == null: continue
		if a.get_surface_count() != b.get_surface_count(): return "%s has %d surfaces, saved %d" % [path,a.get_surface_count(),b.get_surface_count()]
		for s in a.get_surface_count():
			var where := "%s surface %d" % [path,s]
			if _material_name(a.surface_get_material(s)) != _material_name(b.surface_get_material(s)):
				return "%s material %s, saved %s" % [where,_material_name(a.surface_get_material(s)),_material_name(b.surface_get_material(s))]
			var problem := _arrays_differ(a.surface_get_arrays(s),b.surface_get_arrays(s))
			if not problem.is_empty(): return "%s %s" % [where,problem]
	var fresh_skeletons := fresh.find_children("*","Skeleton3D",true,false)
	for skeleton: Skeleton3D in fresh_skeletons:
		var other := saved.get_node_or_null(fresh.get_path_to(skeleton)) as Skeleton3D
		if other == null or other.get_bone_count() != skeleton.get_bone_count(): return "skeleton %s" % fresh.get_path_to(skeleton)
		for bone in skeleton.get_bone_count():
			var p: Transform3D = skeleton.get_bone_pose(bone)
			var q: Transform3D = other.get_bone_pose(bone)
			if p.origin.distance_to(q.origin) > 0.0001 or p.basis.get_rotation_quaternion().angle_to(q.basis.get_rotation_quaternion()) > 0.001:
				return "bone %s pose" % skeleton.get_bone_name(bone)
	var fresh_clips := _clips(fresh)
	var saved_clips := _clips(saved)
	if fresh_clips != saved_clips: return "clips %s, saved %s" % [fresh_clips,saved_clips]
	return ""

func _meshes(model: Node3D) -> Dictionary:
	var out := {}
	for node in model.find_children("*","MeshInstance3D",true,false):
		if not _in_effect(model,node): out[String(model.get_path_to(node))] = node
	return out

func _material_name(material: Material) -> String:
	if material is ShaderMaterial and (material as ShaderMaterial).shader != null:
		return "%s(%s)" % [material.resource_name,(material as ShaderMaterial).shader.resource_path.get_file()]
	return "" if material == null else material.resource_name

## Each clip's name, length and track count, so a re-exported GLB with changed clips shows.
func _clips(model: Node3D) -> Array:
	var out := []
	for player: AnimationPlayer in model.find_children("*","AnimationPlayer",true,false):
		if _in_effect(model,player): continue
		var names := Array(player.get_animation_list())
		names.sort()
		for clip in names:
			var animation := player.get_animation(clip)
			out.append("%s %.3f s %d tracks" % [clip,animation.length,animation.get_track_count()])
	return out

## Saving rounds some vertex data, so near enough counts as the same.
func _arrays_differ(a: Array, b: Array) -> String:
	for kind in [Mesh.ARRAY_VERTEX,Mesh.ARRAY_INDEX,Mesh.ARRAY_COLOR,Mesh.ARRAY_TEX_UV,Mesh.ARRAY_TEX_UV2,Mesh.ARRAY_BONES,Mesh.ARRAY_WEIGHTS]:
		var x = a[kind]
		var y = b[kind]
		if (x == null) != (y == null): return "array %d in only one" % kind
		if x == null or x == y: continue
		if x.size() != y.size(): return "array %d size %d, saved %d" % [kind,x.size(),y.size()]
		var tolerance := 0.0
		match kind:
			Mesh.ARRAY_VERTEX: tolerance = 0.001
			Mesh.ARRAY_COLOR: tolerance = 0.01
			Mesh.ARRAY_TEX_UV, Mesh.ARRAY_TEX_UV2, Mesh.ARRAY_WEIGHTS: tolerance = 0.002
		if tolerance == 0.0: return "array %d differs" % kind
		for i in x.size():
			var d: float
			if x[i] is Color: d = maxf(maxf(absf(x[i].r-y[i].r),absf(x[i].g-y[i].g)),maxf(absf(x[i].b-y[i].b),absf(x[i].a-y[i].a)))
			elif x[i] is Vector3: d = (x[i]-y[i]).abs()[(x[i]-y[i]).abs().max_axis_index()]
			elif x[i] is Vector2: d = maxf(absf(x[i].x-y[i].x),absf(x[i].y-y[i].y))
			else: d = absf(x[i]-y[i])
			if d > tolerance: return "array %d item %d off by %.4f" % [kind,i,d]
	return ""
