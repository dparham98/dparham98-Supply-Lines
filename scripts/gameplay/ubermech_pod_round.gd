extends "res://scripts/gameplay/projectile.gd"
## High-angle curved siege rocket for the Ubermech's 6-tube PodVolley.
## Launches out of its angled pod tube with a subtle per-tube lateral fan, climbs along a smooth
## cubic Bezier arc leaving wispy smoke puffs, and dives onto a staggered cluster around the target.

## Reusable tapered cylinder mesh for this rocket's overlapping smoke contrail segments.
var _puff_mesh: CylinderMesh
## Per-port fan angles (deg) and target spread offsets (right, forward) so all 6 rockets fan cleanly
## out of the pod and rain down in a tight siege cluster instead of a single straight line.
const FAN_YAW_DEG := [-7.0, 8.5, -10.5, 5.5, -4.5, 9.5]
const ARC_HEIGHT_MUL := [0.29, 0.34, 0.26, 0.37, 0.31, 0.27]
const TARGET_SPREAD := [
	Vector2(0.0, 0.0),
	Vector2(0.72, 0.42),
	Vector2(-0.80, -0.35),
	Vector2(0.45, -0.78),
	Vector2(-0.52, 0.74),
	Vector2(0.88, -0.22),
]

var _curved := false
var _p0 := Vector3.ZERO
var _p1 := Vector3.ZERO
var _p2 := Vector3.ZERO
var _p3 := Vector3.ZERO
var _curve_len := 0.0
var _flown := 0.0
var _trail_host: Node3D
var _next_puff_dist := 0.55
var _flicker_t := 0.0
var _port_idx := 0

@onready var _exhaust: Node3D = get_node_or_null("Exhaust")
@onready var _exhaust_core: Node3D = get_node_or_null("ExhaustCore")

func configure_barrage(start: Vector3, end: Vector3, launch_axis: Vector3, port_index: int, trail_host: Node3D = null) -> void:
	_port_idx = clampi(port_index, 0, FAN_YAW_DEG.size() - 1)
	_trail_host = trail_host
	var flat := Vector3(end.x - start.x, 0.0, end.z - start.z)
	var span := start.distance_to(end)
	if span < 0.8:
		return
	var forward := flat.normalized() if flat.length_squared() > 0.0001 else -global_transform.basis.z
	var right := forward.cross(Vector3.UP).normalized()
	if right.length_squared() < 0.001:
		right = Vector3.RIGHT
	# Launch tangent follows the angled pod tube, fanned subtly per tube.
	var axis := launch_axis.normalized() if launch_axis.length_squared() > 0.001 else (forward + Vector3.UP * 0.45).normalized()
	var fan_rad := deg_to_rad(FAN_YAW_DEG[_port_idx])
	var init_dir := axis.rotated(Vector3.UP, fan_rad).normalized()
	# Slight target cluster spread scaled down for short shots so rounds never miss a small target.
	var spread_scale := clampf((span - 4.0) / 14.0, 0.0, 1.0)
	var spread_v: Vector2 = TARGET_SPREAD[_port_idx] * spread_scale
	var target_pt := end + right * spread_v.x + forward * spread_v.y
	# Anchor tail cleanly on the pod socket (`to_global(BACK * half_length) == start`).
	_p0 = start + init_dir * half_length
	_p3 = target_pt
	var apex_h := clampf(span * ARC_HEIGHT_MUL[_port_idx], 3.0, 10.8)
	var lead_len := clampf(span * 0.34, 1.8, 10.0)
	var lateral_arc := right * (sin(fan_rad) * clampf(span * 0.22, 0.5, 2.8))
	_p1 = _p0 + init_dir * lead_len
	_p2 = _p3 + Vector3(0.0, apex_h, 0.0) + lateral_arc * 0.45 - forward * clampf(span * 0.20, 1.0, 5.5)
	# Approximate cubic Bezier arc length with 12 chords.
	_curve_len = 0.0
	var prev := _p0
	for i in range(1, 13):
		var cur := _bezier(float(i) / 12.0)
		_curve_len += prev.distance_to(cur)
		prev = cur
	_curve_len = maxf(_curve_len, 0.01)
	_flown = 0.0
	_next_puff_dist = 0.32
	_curved = true
	_end = target_pt
	_left = _curve_len
	global_position = _p0
	look_at(_p0 + init_dir, Vector3.FORWARD if absf(init_dir.y) > 0.99 else Vector3.UP)
	# Leave scorch marks on alternating rockets so 6 blasts read crisply without over-darkening.
	scorch_radius = 0.45 if (_port_idx % 2 == 0) else 0.0

func _bezier(t: float) -> Vector3:
	var u := 1.0 - t
	return (u * u * u) * _p0 + (3.0 * u * u * t) * _p1 + (3.0 * u * t * t) * _p2 + (t * t * t) * _p3

func _bezier_tangent(t: float) -> Vector3:
	var u := 1.0 - t
	return (3.0 * u * u) * (_p1 - _p0) + (6.0 * u * t) * (_p2 - _p1) + (3.0 * t * t) * (_p3 - _p2)

func _process(delta: float) -> void:
	_flicker_t += delta
	_animate_exhaust()
	if not _curved:
		super._process(delta)
		return
	# Slight booster acceleration into the dive (0.88x -> 1.28x).
	var progress := clampf(_flown / _curve_len, 0.0, 1.0)
	var step := minf(speed * (0.88 + 0.40 * progress) * delta, _left)
	_flown += step
	_left = maxf(_curve_len - _flown, 0.0)
	var t := clampf(_flown / _curve_len, 0.0, 1.0)
	var pos := _bezier(t)
	var tan_v := _bezier_tangent(t)
	global_position = pos
	var dir := -global_transform.basis.z
	if tan_v.length_squared() > 0.0001:
		dir = tan_v.normalized()
		look_at(pos + dir, Vector3.FORWARD if absf(dir.y) > 0.99 else Vector3.UP)
	while _flown >= _next_puff_dist and _left > 0.35:
		var seg_t := clampf(_next_puff_dist / _curve_len, 0.0, 1.0)
		var seg_pos := _bezier(seg_t)
		var seg_dir := _bezier_tangent(seg_t)
		if seg_dir.length_squared() > 0.0001:
			seg_dir = seg_dir.normalized()
		else:
			seg_dir = dir
		_spawn_smoke_puff(seg_pos - seg_dir * 0.42, seg_dir)
		_next_puff_dist += 0.44
	if _left > 0.0:
		return
	queue_free()
	_land()
	var impact := on_impact
	on_impact = Callable()
	if impact.is_valid():
		impact.call()

func _animate_exhaust() -> void:
	var pulse := 0.85 + 0.30 * sin(_flicker_t * 58.0 + float(_port_idx) * 1.9)
	if _exhaust:
		_exhaust.scale = Vector3(0.92 + 0.14 * pulse, 0.92 + 0.14 * pulse, pulse)
	if _exhaust_core:
		_exhaust_core.scale = Vector3(0.9 + 0.12 * pulse, 0.9 + 0.12 * pulse, 0.85 + 0.25 * pulse)

func _spawn_smoke_puff(at: Vector3, dir: Vector3) -> void:
	if not is_instance_valid(_trail_host) or not _trail_host.is_inside_tree():
		return
	var parent := get_parent()
	if parent != null and parent.has_method("in_view") and not parent.in_view(at):
		return
	if _puff_mesh == null:
		_puff_mesh = CylinderMesh.new()
		_puff_mesh.top_radius = 0.068
		_puff_mesh.bottom_radius = 0.095
		_puff_mesh.height = 0.68
		_puff_mesh.radial_segments = 8
		_puff_mesh.rings = 0
	var pivot := Node3D.new()
	var puff := MeshInstance3D.new()
	puff.mesh = _puff_mesh
	puff.rotation = Vector3(-PI * 0.5, 0.0, 0.0)
	puff.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var mat := StandardMaterial3D.new()
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color = Color(0.92, 0.87, 0.80, 0.54)
	puff.material_override = mat
	pivot.add_child(puff)
	_trail_host.add_child(pivot)
	pivot.global_position = at
	if dir.length_squared() > 0.0001:
		pivot.look_at(at + dir, Vector3.FORWARD if absf(dir.y) > 0.99 else Vector3.UP)
	pivot.scale = Vector3(0.85, 0.85, 1.0)
	var tw := pivot.create_tween().set_parallel()
	tw.tween_property(pivot, "scale", Vector3(2.45, 2.45, 1.25), 0.50).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tw.tween_property(pivot, "global_position:y", at.y + 0.36, 0.50)
	tw.tween_property(mat, "albedo_color", Color(0.74, 0.74, 0.74, 0.0), 0.50)
	tw.chain().tween_callback(pivot.queue_free)
