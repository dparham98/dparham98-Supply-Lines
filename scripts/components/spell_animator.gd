extends "res://scripts/components/character_animator.gd"
## Cast bursts stay on their instrument as the pose changes.
@export var mist_fx: PackedScene
@export var slow_fx: PackedScene
@export var heal_fx: PackedScene
@onready var grail: BoneAttachment3D = $GrailLip
@onready var hourglass: BoneAttachment3D = $ShieldGlass
@onready var heal_aim := $Rig/Marine_Rig/Skeleton3D/HealAim

func set_heal_target(patient: Node3D) -> void:
	heal_aim.patient_body = patient.get_node("Visuals") if is_instance_valid(patient) and not _dying and not acting() else null

func _clip_for(kind: StringName) -> StringName:
	if kind == &"heal": return &"Heal"
	return super._clip_for(kind)

func play_cast(kind: StringName) -> void:
	if _dying: return
	if kind == &"mist":
		play_action(&"Mist")
		grail.add_child(mist_fx.instantiate())
	elif kind == &"slow":
		play_action(&"Slow")
		hourglass.add_child(slow_fx.instantiate())
	elif kind == &"stimulus":
		# Round 3's Stimulus (docs/ROUND3_SPELLS_AND_RESEARCH.md) lifts the grail like Mist, with Mist's burst.
		play_action(&"Mist")
		grail.add_child(mist_fx.instantiate())

func pulse_heal(patient: Node3D) -> void:
	var pulse: Node3D = heal_fx.instantiate()
	add_child(pulse)
	pulse.top_level = true
	pulse.global_position = grail.global_position
	var origin := pulse.global_position
	var body: Node3D = patient.get_node("Visuals")
	var tween := pulse.create_tween()
	tween.tween_method(func(progress: float) -> void:
		if not is_instance_valid(body) or not body.is_inside_tree():
			pulse.queue_free()
			return
		var mouth := grail.global_position if heal_aim.patient_body == body else origin
		pulse.global_position = mouth.lerp(body.global_position + Vector3.UP, progress)
	, 0.0, 1.0, 0.32)
	tween.tween_property(pulse,"scale",Vector3.ONE * 0.01,0.12)
	tween.tween_callback(pulse.queue_free)
