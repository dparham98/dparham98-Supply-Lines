extends RefCounted
# Visual picking only; collision and navigation remain independent.
static func meshes(actor: Node3D) -> Array[MeshInstance3D]:
	var result: Array[MeshInstance3D] = []
	var visuals = actor.get_node_or_null("Visuals")
	if visuals != null:
		for node in _candidates(actor,visuals):
			if node.mesh != null and node.is_visible_in_tree() and absf(node.global_basis.determinant()) > 0.000001: result.append(node)
	return result
## How long an actor's list of pickable mesh nodes is kept, in milliseconds. Finding it searches the actor's whole
## model, and the map overlay asks for every actor on screen every frame; with a few hundred units that search
## alone took a large part of each frame. Which of them are shown, and where they are, is still checked each call.
const MESH_CACHE_MS := 1000
## The mesh nodes under `visuals` that may be picked, kept on the actor for a while. Looked for again sooner when
## Visuals gains or loses a child or one of the kept nodes has left the tree.
static func _candidates(actor: Node3D, visuals: Node) -> Array:
	var now := Time.get_ticks_msec()
	var kept = actor.get_meta(&"_pick_meshes") if actor.has_meta(&"_pick_meshes") else null
	if kept != null and now < kept[0] and kept[1] == visuals and kept[2] == visuals.get_child_count():
		var fresh := true
		for node in kept[3]:
			if not is_instance_valid(node) or not node.is_inside_tree(): fresh = false; break
		if fresh: return kept[3]
	var found := []
	for node in visuals.find_children("*", "MeshInstance3D", true, false):
		if selectable(node,visuals): found.append(node)
	# Spread the next searches over a quarter second, so units made together don't all search in one frame.
	actor.set_meta(&"_pick_meshes",[now+MESH_CACHE_MS+actor.get_instance_id()%250,visuals,visuals.get_child_count(),found])
	return found
## Parts tagged not_selectable, and everything under them, take no part in picking or outlines.
static func selectable(node: Node, visuals: Node) -> bool:
	while node != null and node != visuals:
		if node.has_meta(&"not_selectable"): return false
		node = node.get_parent()
	return true
## A quick test before hit_distance: false when `screen` is well clear of the actor, by a sphere round its origin that
## holds its whole model (reach). The map overlay tests every actor under a moving pointer each frame, and the ray
## test against each of their meshes was most of that (docs/HUD_PERFORMANCE.md).
static func near_pointer(actor: Node3D, camera: Camera3D, screen: Vector2) -> bool:
	var radius := reach(actor)
	if radius <= 0.0 or camera.is_position_behind(actor.global_position): return true
	var centre := camera.unproject_position(actor.global_position)
	var edge := camera.unproject_position(actor.global_position+camera.global_basis.x.normalized()*radius)
	return centre.distance_to(screen) <= centre.distance_to(edge)+8.0
## How far an actor's pickable model reaches from its origin, in metres, with room for parts that turn or swing.
## Measured again after REACH_MS, or when Visuals gains or loses a child, so a unit that takes off is still found.
const REACH_MS := 1000
static func reach(actor: Node3D) -> float:
	var visuals = actor.get_node_or_null("Visuals")
	if visuals == null: return -1.0
	var now := Time.get_ticks_msec()
	var kept = actor.get_meta(&"_reach") if actor.has_meta(&"_reach") else null
	if kept != null and now < kept[0] and kept[1] == visuals.get_child_count(): return kept[2]
	var origin := actor.global_position
	var far := 0.0
	for mesh in meshes(actor):
		for i in range(8): far = maxf(far,(mesh.global_transform*mesh.get_aabb().get_endpoint(i)).distance_to(origin))
	if far <= 0.0: return -1.0
	far = far*1.25+0.5
	actor.set_meta(&"_reach",[now+REACH_MS+actor.get_instance_id()%250,visuals.get_child_count(),far])
	return far
static func hit_distance(actor: Node3D, camera: Camera3D, screen: Vector2) -> float:
	var origin := camera.project_ray_origin(screen)
	var direction := camera.project_ray_normal(screen)
	var distance := INF
	for mesh in meshes(actor):
		var inverse := mesh.global_transform.affine_inverse()
		var hit = mesh.get_aabb().intersects_ray(inverse * origin,inverse.basis * direction)
		if hit != null:
			var world: Vector3 = mesh.global_transform * hit
			if (world-origin).dot(direction) >= 0: distance = minf(distance,origin.distance_to(world))
	return distance
## The top of an actor's pickable model, in metres above its origin, or -1 with nothing to measure. Measured once and
## kept on the actor (looked at again when Visuals gains or loses a child), so a mark hung there stays put while the
## model animates, turns or shows a part only in action, such as the Azure Dragon's breath.
static func model_top(actor: Node3D) -> float:
	var visuals = actor.get_node_or_null("Visuals")
	if visuals == null: return -1.0
	var kept = actor.get_meta(&"_model_top") if actor.has_meta(&"_model_top") else null
	if kept != null and kept[0] == visuals.get_child_count(): return kept[1]
	var to_actor := actor.global_transform.affine_inverse()
	var top := -INF
	for mesh in meshes(actor):
		for i in range(8): top = maxf(top,(to_actor * (mesh.global_transform * mesh.get_aabb().get_endpoint(i))).y)
	if top == -INF: return -1.0
	actor.set_meta(&"_model_top",[visuals.get_child_count(),top])
	return top
static func screen_rect(actor: Node3D, camera: Camera3D) -> Rect2:
	var rect := Rect2()
	var initialized := false
	for mesh in meshes(actor):
		for i in range(8):
			var world: Vector3 = mesh.global_transform * mesh.get_aabb().get_endpoint(i)
			if camera.is_position_behind(world): continue
			var point := camera.unproject_position(world)
			if not initialized: rect = Rect2(point,Vector2.ZERO); initialized = true
			else: rect = rect.expand(point)
	return rect
