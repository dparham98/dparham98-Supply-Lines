extends "res://scripts/components/character_animator.gd"
## Drives the Azure Dragon's live runtime dynamic wing physics on top of Rest, Walk, and FireBreath:
## - Turn banking: outer wing lifts and flares while inner wing tucks smoothly into turns
## - Braking air-brake flare: decelerating from movement flares both wings upward/outward before settling
## - Organic idle breeze & occasional restless mantle staggered per dragon instance
## - Cascaded spring-damped distal lag from wing_arm -> wing_forearm -> wing_finger_1..4

@export var dynamic_wings_enabled := true
@export_range(0.0, 2.0, 0.05) var dynamic_wing_strength := 1.0

var _arm_idx := [-1, -1]
var _fore_idx := [-1, -1]
var _finger_idx: Array = [[], []]
var _last_add := {}
var _last_written := {}

var _has_prev := false
var _prev_pos := Vector3.ZERO
var _prev_yaw := 0.0
var _prev_speed := 0.0
var _time := 0.0
var _phase_seed := 0.0
var _mantle_timer := 4.5
var _mantle_env := 0.0

# Cascaded spring states per side [L=0, R=1]: [lift_deg, spread_deg, tip_deg]
var _arm_lift: Array[float] = [0.0, 0.0]
var _arm_spread: Array[float] = [0.0, 0.0]
var _fore_open: Array[float] = [0.0, 0.0]
var _tip_lag: Array[float] = [0.0, 0.0]
var _brake_flare := 0.0

func _ready() -> void:
	super._ready()
	process_priority = 10
	_phase_seed = float(absi(get_instance_id()) % 997) * 0.0628
	_mantle_timer = 3.5 + fmod(_phase_seed * 1.7, 5.5)
	_cache_wing_bones()

func _cache_wing_bones() -> void:
	if skeleton == null: return
	for s_i in range(2):
		var tag := "L" if s_i == 0 else "R"
		_arm_idx[s_i] = skeleton.find_bone("wing_arm." + tag)
		_fore_idx[s_i] = skeleton.find_bone("wing_forearm." + tag)
		var flist: Array[int] = []
		for k in range(1, 5):
			flist.append(skeleton.find_bone("wing_finger_%d.%s" % [k, tag]))
		_finger_idx[s_i] = flist

## Returns current dynamic wing state for inspection/tests.
func dynamic_wing_angles() -> Dictionary:
	return {
		"lift_l": _arm_lift[0], "lift_r": _arm_lift[1],
		"spread_l": _arm_spread[0], "spread_r": _arm_spread[1],
		"brake_flare": _brake_flare,
	}

func _process(delta: float) -> void:
	super._process(delta)
	if not dynamic_wings_enabled or _dying or skeleton == null or delta <= 0.0001:
		return
	if _arm_idx[0] < 0:
		_cache_wing_bones()
		if _arm_idx[0] < 0: return
	_update_dynamic_wings(clampf(delta, 0.001, 0.1))

func _update_dynamic_wings(dt: float) -> void:
	_time += dt
	var pos := global_position
	var fwd := -global_transform.basis.z
	var yaw := atan2(fwd.x, fwd.z)

	var speed := 0.0
	var turn_rate := 0.0
	var decel := 0.0
	if _has_prev:
		var flat_delta := Vector3(pos.x - _prev_pos.x, 0.0, pos.z - _prev_pos.z)
		speed = flat_delta.length() / dt
		turn_rate = wrapf(yaw - _prev_yaw, -PI, PI) / dt
		decel = maxf(0.0, (_prev_speed - speed) / dt)
	_prev_pos = pos
	_prev_yaw = yaw
	_prev_speed = speed
	_has_prev = true

	# Air-brake flare triggers on deceleration from movement, then decays organically
	var target_brake := clampf((decel - 2.0) * 0.14, 0.0, 1.0)
	if target_brake > _brake_flare:
		_brake_flare = lerpf(_brake_flare, target_brake, minf(1.0, dt * 14.0))
	else:
		_brake_flare = lerpf(_brake_flare, 0.0, minf(1.0, dt * 1.5))

	# Subtle independent idle breeze & occasional restless mantle (paused during FireBreath)
	var is_idle := motion() == &"idle" and not acting()
	if is_idle:
		_mantle_timer -= dt
		if _mantle_timer <= 0.0:
			_mantle_env = 1.0
			_mantle_timer = 6.0 + fmod(_phase_seed + _time * 1.37, 5.5)
	_mantle_env = maxf(0.0, _mantle_env - dt * 0.72)
	var mantle_curve := sin(_mantle_env * PI)

	var bank := clampf(turn_rate * 0.45, -1.0, 1.0)
	var speed_tuck := clampf(speed / maxf(1.0, run_reference_speed), 0.0, 1.2)
	var strength := dynamic_wing_strength * (0.45 if acting() else 1.0)

	for s_i in range(2):
		var side := 1.0 if s_i == 0 else -1.0
		var ph := _time * 1.65 + _phase_seed + (0.42 if s_i == 1 else 0.0)
		var breeze := sin(ph) * 2.1 + cos(ph * 1.83) * 0.9
		# Turning left (bank > 0): right wing (side=-1) is outside and lifts/flares; left wing tucks slightly
		var bank_lift := -side * bank * 11.5
		var bank_spread := -side * bank * 13.0
		var target_lift := (breeze + bank_lift + _brake_flare * 18.0 + mantle_curve * 11.0 - speed_tuck * 2.0) * strength
		var target_spread := (breeze * 0.8 + bank_spread + _brake_flare * 22.0 + mantle_curve * 14.0) * strength

		# Cascaded spring-damped lag: shoulder responds fast -> forearm follows -> wingtips trail smoothly
		_arm_lift[s_i] = lerpf(_arm_lift[s_i], target_lift, minf(1.0, dt * 7.5))
		_arm_spread[s_i] = lerpf(_arm_spread[s_i], target_spread, minf(1.0, dt * 6.8))
		_fore_open[s_i] = lerpf(_fore_open[s_i], _arm_spread[s_i] * 0.95 + _brake_flare * 12.0 * strength, minf(1.0, dt * 5.2))
		var vel_whip := (_arm_lift[s_i] - target_lift) * 0.65
		_tip_lag[s_i] = lerpf(_tip_lag[s_i], vel_whip + breeze * 1.3 * strength, minf(1.0, dt * 4.2))

		# Apply exact Skeleton3D-space additive rotations (+X Left, +Y Up, +Z Forward)
		_apply_arm_additive(
			_arm_idx[s_i],
			Basis(Vector3.UP, deg_to_rad(-side * _arm_spread[s_i]))
			* Basis(Vector3.BACK, deg_to_rad(side * _arm_lift[s_i]))
		)
		_apply_arm_additive(
			_fore_idx[s_i],
			Basis(Vector3.UP, deg_to_rad(-side * _fore_open[s_i] * 0.65))
			* Basis(Vector3.BACK, deg_to_rad(side * _arm_lift[s_i] * 0.25))
		)
		var fingers: Array = _finger_idx[s_i]
		for k in range(fingers.size()):
			var frac := float(k) / 3.0
			var f_mult := lerpf(1.10, 0.55, frac)
			var tip_mult := lerpf(0.60, 1.35, frac)
			_apply_arm_additive(
				fingers[k],
				Basis(Vector3.UP, deg_to_rad(-side * _fore_open[s_i] * 0.72 * f_mult))
				* Basis(Vector3.RIGHT, deg_to_rad(_tip_lag[s_i] * tip_mult))
			)

func _apply_arm_additive(bone_idx: int, arm_basis: Basis) -> void:
	if bone_idx < 0: return
	var cur := skeleton.get_bone_pose_rotation(bone_idx)
	var base := cur
	if _last_written.has(bone_idx) and cur.is_equal_approx(_last_written[bone_idx]):
		base = (_last_add[bone_idx].inverse() * cur).normalized()
	var parent_idx := skeleton.get_bone_parent(bone_idx)
	var parent_basis := skeleton.get_bone_global_pose(parent_idx).basis if parent_idx >= 0 else Basis.IDENTITY
	var local_add := (parent_basis.inverse() * arm_basis * parent_basis).get_rotation_quaternion()
	var next := (local_add * base).normalized()
	skeleton.set_bone_pose_rotation(bone_idx, next)
	_last_add[bone_idx] = local_add
	_last_written[bone_idx] = next
