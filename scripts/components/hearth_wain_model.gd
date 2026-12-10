extends Node3D
## Drives the Wyrm-Chariot (Hearth-Wain) levitating transport GLB:
## - Smooth anti-grav hover bob and pitch/roll banking into movement and turns.
## - Hinged rear dragon-armor boarding gate that drops open when boarding/disembarking or loading.
## - Deployable Hearth Core pylon and under-pontoon stabilizer anchors when pitched.
## - Exposes live 6-unit deck anchor transforms (`Slot_1`..`Slot_6`) for standing riders doing moving shots.
## - Shows the crates aboard (`Crate_1`..`Crate_4`, saved in a row along the rear wall), each banded in its resource's
##   colour, as the riders are shown standing on the deck (play-test of 2026-12-10).

## The band colour of a crate of each resource, as a crate on the ground shows it.
@export var crate_materials: Dictionary = {}

var _hull: Node3D
var _rear_gate: Node3D
var _hearth_pylon: Node3D
var _ground_wash: Node3D
var _anchors: Array[Node3D] = []
var _slots: Array[Node3D] = []
var _crates: Array[Node3D] = []
var _crate_kinds: Array = []

var _hull_base_y := 0.66
var _pylon_base_y := 0.60
var _hover_time := 0.0
var _speed := 0.0
var _yaw_rate := 0.0
var _gate_open := 0.0
var _gate_target := 0.0
var _gate_timer := 0.0
var _pitch_blend := 0.0
var _pitched := false
var _hatches := false

func _ready() -> void:
	_hull = find_child("hull", true, false) as Node3D
	_rear_gate = find_child("rear_gate", true, false) as Node3D
	_hearth_pylon = find_child("hearth_pylon", true, false) as Node3D
	_ground_wash = find_child("ground_wash", true, false) as Node3D
	if _hull != null:
		_hull_base_y = _hull.position.y
	if _hearth_pylon != null:
		_pylon_base_y = _hearth_pylon.position.y
	for name in ["anchor_F_L", "anchor_F_R", "anchor_R_L", "anchor_R_R"]:
		var anc := find_child(name, true, false) as Node3D
		if anc != null:
			_anchors.append(anc)
	for i in range(1, 7):
		var slot := find_child("Slot_%d" % i, true, false) as Node3D
		if slot != null:
			_slots.append(slot)

	for i in range(1, 5):
		var crate := find_child("Crate_%d" % i, true, false) as Node3D
		if crate != null:
			_crates.append(crate)

func slot_count() -> int:
	return _slots.size() if not _slots.is_empty() else 6

## Returns the live world position of deck standing slot `index` (0..5), tracking hover bob and banking.
func slot_world_position(index: int) -> Vector3:
	if index >= 0 and index < _slots.size() and is_instance_valid(_slots[index]):
		return _slots[index].global_position
	var col := -0.74 if index % 2 == 0 else 0.74
	var row := -1.26 + float(index / 2) * 1.26
	return to_global(Vector3(col, 1.27, row))

## Briefly drops the rear dragon-armor boarding gate open (e.g. when a unit steps aboard or disembarks).
func pulse_gate(seconds := 1.4) -> void:
	_gate_timer = maxf(_gate_timer, seconds)

func set_pitched(on: bool) -> void:
	_pitched = on

func set_hatches(open: bool) -> void:
	_hatches = open

func set_load(_fraction: float) -> void:
	pass

## Shows one crate on the deck for each crate aboard, `kinds` in loading order; the rest are hidden.
func set_crates(kinds: Array) -> void:
	if kinds == _crate_kinds:
		return
	_crate_kinds = kinds.duplicate()
	for i in range(_crates.size()):
		var crate := _crates[i]
		crate.visible = i < kinds.size()
		if not crate.visible:
			continue
		var band: Material = crate_materials.get(StringName(kinds[i]))
		for node in crate.find_children("*", "MeshInstance3D", true, false):
			var mesh_node := node as MeshInstance3D
			if mesh_node.mesh == null:
				continue
			for s in mesh_node.mesh.get_surface_count():
				var base := mesh_node.mesh.surface_get_material(s)
				if base != null and base.resource_name == "resource_indicator":
					mesh_node.set_surface_override_material(s, band)

## How many crates show on the deck now.
func crates_shown() -> int:
	return _crates.filter(func(crate): return crate.visible).size()

func set_drive(speed: float, yaw_rate: float, delta: float) -> void:
	_speed = speed
	_yaw_rate = yaw_rate
	_step(delta)

func _process(delta: float) -> void:
	# Keep subtle hover alive even if set_drive wasn't ticked (e.g. showcase or paused preview).
	if _speed == 0.0 and _yaw_rate == 0.0:
		_step(delta)

func _step(delta: float) -> void:
	var dt := maxf(delta, 0.0)
	_hover_time += dt
	_gate_timer = maxf(0.0, _gate_timer - dt)
	var pitch_target := 1.0 if _pitched else 0.0
	_pitch_blend = move_toward(_pitch_blend, pitch_target, dt * 1.4)
	_gate_target = 1.0 if (_gate_timer > 0.0 or _hatches or _pitched) else 0.0
	_gate_open = move_toward(_gate_open, _gate_target, dt * 3.2)

	if _hull != null:
		var bob := sin(_hover_time * 2.5) * 0.055 * (1.0 - _pitch_blend * 0.65)
		var settle := -0.14 * _pitch_blend
		_hull.position.y = _hull_base_y + bob + settle
		var bank_roll := clampf(_yaw_rate * 0.075, -0.14, 0.14) * (1.0 - _pitch_blend)
		var drive_pitch := clampf(-_speed * 0.008, -0.06, 0.02) * (1.0 - _pitch_blend)
		_hull.rotation.z = lerpf(_hull.rotation.z, bank_roll, clampf(dt * 8.0, 0.0, 1.0))
		_hull.rotation.x = lerpf(_hull.rotation.x, drive_pitch, clampf(dt * 8.0, 0.0, 1.0))

	if _rear_gate != null:
		# Rotate rear dragon-armor gate outward/downward around local X (+X points right, rear is +Z)
		_rear_gate.rotation.x = lerpf(0.0, deg_to_rad(94.0), _gate_open)

	if _hearth_pylon != null:
		_hearth_pylon.position.y = _pylon_base_y + 0.52 * _pitch_blend

	for anc in _anchors:
		anc.position.y = 0.04 - 0.24 * _pitch_blend

	if _ground_wash != null:
		var pulse := 1.0 + 0.04 * sin(_hover_time * 5.0)
		_ground_wash.scale = Vector3(pulse, 1.0, 1.0)
