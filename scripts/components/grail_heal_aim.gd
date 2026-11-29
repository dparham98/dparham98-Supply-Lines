extends SkeletonModifier3D
## Align the hand after the Heal animation. Skinning, the grail socket, and its beam then share the same pose.
var patient_body: Node3D
@onready var light_mesh: MeshInstance3D = $"../Heal_Light_Stream"
@onready var wrist := get_skeleton().find_bone("hand.R")
@onready var rim := get_skeleton().find_bone("GrailLip")
@onready var rim_axis := get_skeleton().find_bone("GrailAxis")
@onready var stream := get_skeleton().find_bone("HealStream")
@onready var tip := get_skeleton().find_bone("HealStreamTip")

func _process_modification_with_delta(_delta: float) -> void:
	var rig := get_skeleton()
	if stream < 0: return
	if not is_instance_valid(patient_body) or not patient_body.is_inside_tree() or patient_body.is_queued_for_deletion():
		# Collapse the modeled light immediately, including during the blend back to Rest.
		rig.set_bone_pose_scale(stream, Vector3.ONE * 0.001)
		light_mesh.hide()
		return
	if wrist < 0 or rim < 0 or rim_axis < 0 or tip < 0: return
	var chest := patient_body.global_position + Vector3.UP
	var target := rig.to_local(chest)
	var hand := rig.get_bone_global_pose(wrist)
	var lip := rig.get_bone_global_pose(rim).origin
	var axis := lip.direction_to(rig.get_bone_global_pose(rim_axis).origin)
	var from_hand := lip - hand.origin
	var to_target := target - hand.origin
	if axis.is_zero_approx() or to_target.is_zero_approx(): return
	# Aim around the wrist with the sideways offset of the held stem. The point on the cup axis
	# at the patient's distance from the wrist can be rotated exactly onto the patient.
	var along := from_hand.dot(axis)
	var reach := to_target.length_squared() - (from_hand.length_squared() - along * along)
	var on_ray := from_hand + axis * maxf(0.0, sqrt(maxf(reach, 0.0)) - along)
	if not on_ray.is_zero_approx():
		hand.basis = Basis(Quaternion(on_ray.normalized(), to_target.normalized())) * hand.basis
		rig.set_bone_global_pose(wrist, hand)

	lip = rig.get_bone_global_pose(rim).origin
	var ray := target - lip
	var beam := rig.get_bone_global_pose(stream)
	var filament := rig.get_bone_global_pose(tip).origin - beam.origin
	if ray.is_zero_approx() or filament.is_zero_approx(): return
	var forward := ray.normalized()
	beam.origin = lip
	beam.basis = Basis(Quaternion(filament.normalized(), forward)) * beam.basis
	# Stretch only down the filament. Its animated roll, width, and shimmer still come from the clip.
	var stretch := ray.length() / filament.length()
	for i in 3:
		var column := beam.basis[i]
		beam.basis[i] = column + forward * column.dot(forward) * (stretch - 1.0)
	rig.set_bone_global_pose(stream, beam)
	# Keep the far end visible when the caster is outside the camera. The bind mesh is only 2.45 m.
	light_mesh.custom_aabb = AABB(light_mesh.to_local(rig.to_global(lip)), Vector3.ZERO).expand(light_mesh.to_local(chest)).grow(0.2)
	light_mesh.show()
