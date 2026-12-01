extends "res://scripts/components/character_animator.gd"
## The instruments follow their bones while the delivery ribbon joins the release socket to the map point.
@export var mist_fx: PackedScene
@export var slow_fx: PackedScene
@export var heal_fx: PackedScene
@export var mist_arc: PackedScene
@export var slow_bolt: PackedScene
@onready var grail: BoneAttachment3D = $GrailLip
@onready var hourglass: BoneAttachment3D = $ShieldGlass
@onready var heal_aim := $Rig/Marine_Rig/Skeleton3D/HealAim

func set_heal_target(patient: Node3D) -> void:
	heal_aim.patient_body = patient.get_node("Visuals") if is_instance_valid(patient) and not _dying and not acting() else null

func _clip_for(kind: StringName) -> StringName:
	if kind == &"heal": return &"Heal"
	return super._clip_for(kind)

func play_cast(kind: StringName, target_point := Vector3.INF) -> void:
	if _dying: return
	if kind == &"slow":
		play_action(&"Slow")
		hourglass.add_child(slow_fx.instantiate())
		_deliver(slow_bolt, hourglass, target_point)
	elif kind == &"mist" or kind == &"stimulus":
		play_action(&"Mist")
		var burst := mist_fx.instantiate()
		grail.add_child(burst)
		if kind == &"mist":
			_deliver(mist_arc, grail, target_point, burst.get_node("Model/Plume"))

func _deliver(scene: PackedScene, socket: Node3D, target_point: Vector3, vapor: MeshInstance3D = null) -> void:
	if not target_point.is_finite(): return
	var delivery = scene.instantiate()
	add_child(delivery)
	delivery.launch(socket, target_point, vapor)

func pulse_heal(patient: Node3D) -> void:
	if not is_instance_valid(patient) or patient.is_queued_for_deletion(): return
	var pulse: Node3D = heal_fx.instantiate()
	pulse.position = Vector3.UP
	patient.get_node("Visuals").add_child(pulse)
