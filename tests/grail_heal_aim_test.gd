extends SceneTree
## Sample the final skinned pose while the actual Sentinel follows a patient around and above it.
var points: Dictionary = {}

func _initialize() -> void:
	call_deferred("run")

func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message)
	quit(1)
	return false

func sample_pose(rig: Skeleton3D, bones: Dictionary) -> void:
	for name in bones:
		points[name] = rig.to_global(rig.get_bone_global_pose(bones[name]).origin)

func run() -> void:
	var game = load("res://scenes/maps/arthurian_skirmish.tscn").instantiate()
	root.add_child(game)
	await process_frame
	var sentinel = game.get_node("Entities/Units/GrailSentinel")
	var patient = game.get_node("Entities/Units/RoundTableMarine")
	for unit in get_nodes_in_group("units"): unit.set_process(unit == sentinel)
	sentinel.heal_autocast = false
	var model = sentinel.get_node("Visuals/Model")
	var rig: Skeleton3D = model.skeleton
	var light_mesh: MeshInstance3D = rig.get_node("Heal_Light_Stream")
	var bones := {}
	for name in ["GrailLip", "GrailAxis", "HealStream", "HealStreamTip"]:
		bones[name] = rig.find_bone(name)
		if not check(bones[name] >= 0, "Missing cast marker: " + name): return
	rig.skeleton_updated.connect(sample_pose.bind(rig, bones))
	patient.health = 1
	patient.global_position = sentinel.global_position + Vector3(3.0, 0.0, 0.2)
	sentinel.command_heal(patient)
	for offset in [Vector3(3.0, 0.0, 0.2), Vector3(-1.2, 0.9, -2.4), Vector3.ZERO, Vector3(0.4, -0.45, 8.7)]:
		patient.global_position = sentinel.global_position + offset
		points.clear()
		for i in 8: await process_frame
		if not check(model.current_clip() == &"Heal" and points.has("GrailLip"), "The Heal animation must produce a pose"): return
		var lip: Vector3 = points.GrailLip
		var target: Vector3 = patient.get_node("Visuals").global_position + Vector3.UP
		var angle := rad_to_deg(lip.direction_to(points.GrailAxis).angle_to(lip.direction_to(target)))
		if not check(angle < 1.0, "The chalice opening missed the patient by %.2f degrees" % angle): return
		if not check(lip.distance_to(points.HealStream) < 0.02 and target.distance_to(points.HealStreamTip) < 0.03,
			"The healing beam must span the cup rim and patient at %s" % offset): return
		if not check(light_mesh.visible and light_mesh.custom_aabb.has_point(light_mesh.to_local(target)), "The entire beam must remain in its culling bounds"): return
	if not check(not preload("res://scripts/units/selection_bounds.gd").meshes(sentinel).has(light_mesh), "The beam must not extend the unit's clickable area"): return
	var other = game.get_node("Entities/Units/QuestingMarine")
	other.health = 1
	other.global_position = sentinel.global_position + Vector3(2.5, 0, -1)
	other.get_node("Visuals").position.y = 1.5
	sentinel.command_heal(other)
	for i in 3: await process_frame
	var new_chest: Vector3 = other.get_node("Visuals").global_position + Vector3.UP
	if not check(new_chest.distance_to(points.HealStreamTip) < 0.03, "The beam should switch to the new patient's raised body"): return
	other.queue_free()
	for i in 3: await process_frame
	if not check(not light_mesh.visible, "Losing the patient must extinguish the beam"): return
	sentinel.command_heal(patient)
	for i in 3: await process_frame
	sentinel.command_move(sentinel.global_position + Vector3.RIGHT * 5.0)
	for i in 3: await process_frame
	var beam_start: Vector3 = points.HealStream
	if not check(beam_start.distance_to(points.HealStreamTip) < 0.02, "Leaving the patient must extinguish the beam"): return
	sentinel.command_heal(patient)
	for i in 3: await process_frame
	sentinel.command_spell("mist", sentinel.global_position)
	for i in 3: await process_frame
	if not check(model.current_clip() == &"Mist" and not light_mesh.visible, "A manual cast must release the healing aim"): return
	game.queue_free()
	await process_frame
	print("GRAIL_HEAL_AIM_TEST_PASSED")
	quit()
