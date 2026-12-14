extends Node3D
## Timeline-driven volumetric destruction VFX for the Depot and Depot Truck (docs/DEPOT_MODEL.md), and for the
## Academy, Temple of Science, Foundry and Keep, whose Blender deaths hold only the flash, sparks and debris (burst_effect.gd drives it).
## Driven deterministically by `update_time(t)` from driven_death.gd so both live playback and paused
## inspection frames render layered FBM billboard smoke columns, rolling blackbody fireballs,
## flickering vertical flame tongues, drifting embers, and feathered ground scorch/oil marks.

const SMOKE_SHADER := preload("res://assets/shaders/volumetric_smoke.gdshader")
const FIRE_SHADER := preload("res://assets/shaders/volumetric_fire.gdshader")
const SCORCH_SHADER := preload("res://assets/shaders/soft_scorch.gdshader")

@export_enum("depot", "truck", "academy", "temple", "foundry", "keep") var preset := "depot"

var _smoke_mm: MultiMesh
var _fire_mm: MultiMesh
var _ember_mm: MultiMesh
var _scorch_mat: ShaderMaterial
var _scorch_mesh: MeshInstance3D

var _smoke_specs: Array[Dictionary] = []
var _fire_specs: Array[Dictionary] = []
var _ember_specs: Array[Dictionary] = []

var _duration := 6.0
var _blast_t := 0.35
var _sink_t := 4.3
var _sink_depth := 5.7
var _trailer_drive: Node3D
var _model_root: Node3D
## How much wider than 5.7 m the building is (the Keep is 1.6).
var _spread := 1.0
## Height the flames burn at: the Keep's walls stand until it sinks, so its fire burns on the roof.
var _flame_y := 0.0


func _ready() -> void:
	set_meta(&"not_selectable", true)
	var parent := get_parent()
	if parent != null:
		_model_root = parent.get_node_or_null("Model")
		if _model_root != null:
			_trailer_drive = _model_root.find_child("Drive_warehouse_deck", true, false)
	if preset == "truck":
		_duration = 5.0
		_blast_t = 0.30
		_sink_t = 3.6
		_sink_depth = 4.5
		_build_truck_specs()
	elif preset == "academy":
		# Gemini's Academy death: the roof blast 0.02-0.38 s at 2.65 m, the wreck sinks from 1.83 s, the clip ends at 2.67 s.
		_duration = 2.67
		_blast_t = 0.05
		_sink_t = 1.85
		_sink_depth = 4.0
		_build_building_specs(3.94, 2.65, 20261213)
	elif preset == "temple":
		# Gemini's Temple death: the plasma core 0.14-0.56 s at 5.15 m, the wreck sinks from 4.0 s, the clip ends at 5.5 s.
		_duration = 5.5
		_blast_t = 0.2
		_sink_t = 4.0
		_sink_depth = 4.0
		_build_building_specs(6.64, 5.15, 20261214)
	elif preset == "foundry":
		# Gemini's Foundry death: the cauldron blast 0.08-0.5 s at 1.4 m, the wreck sinks from 1.85 s, the clip ends at 2.67 s.
		_duration = 2.67
		_blast_t = 0.08
		_sink_t = 1.85
		_sink_depth = 4.0
		_build_building_specs(4.91, 1.4, 20261215)
	elif preset == "keep":
		# Gemini's Keep death: the cupola blast 0.02-0.42 s at 5.15 m, the wreck sinks from 4.0 s, the clip ends at 5.5 s.
		# The walls hide the blast and anything at ground level, so the fireball bursts from the cupola top and the
		# flames burn on the 6.75 m roof of the wreck, which drops about 9 m from 4.0 s.
		_duration = 5.5
		_blast_t = 0.05
		_sink_t = 4.0
		_sink_depth = 9.0
		_spread = 1.6
		_flame_y = 6.0
		_build_building_specs(7.6, 7.2, 20261216)
	else:
		_duration = 6.0
		_blast_t = 0.35
		_sink_t = 4.3
		_sink_depth = 5.7
		_build_depot_specs()
	_create_layers()
	update_time(0.0)


func _sm(x: float) -> float:
	var c := clampf(x, 0.0, 1.0)
	return c * c * (3.0 - 2.0 * c)


func _ramp(t: float, a: float, b: float) -> float:
	if absf(b - a) < 0.0001:
		return 1.0 if t >= b else 0.0
	return _sm((t - a) / (b - a))


func _sink_offset(t: float) -> float:
	return -_sink_depth * _ramp(t, _sink_t, _duration)


func _fade_global(t: float) -> float:
	return 1.0 - _ramp(t, _sink_t + 0.15, _duration - 0.12)


func _build_depot_specs() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 20261206

	# 1. Initial roof blast fireball erupting ABOVE the 6 m roof ridge so it blows out visibly at t = 0.55 s!
	for i in range(26):
		var ang := rng.randf_range(0.0, TAU)
		var rad := rng.randf_range(0.2, 2.8)
		var dir := Vector3(cos(ang) * rng.randf_range(0.35, 0.95), rng.randf_range(0.85, 1.45), sin(ang) * rng.randf_range(0.35, 0.95)).normalized()
		_fire_specs.append({
			"kind": "ball",
			"src": Vector3(cos(ang) * rad, rng.randf_range(5.2, 7.0), sin(ang) * rad),
			"dir": dir,
			"rise": rng.randf_range(2.6, 5.4),
			"start": _blast_t + rng.randf_range(0.0, 0.14),
			"life": rng.randf_range(0.82, 1.35),
			"size": rng.randf_range(3.0, 5.0),
			"seed": rng.randf_range(0.05, 0.99),
		})

	# 2. Sustained flickering flame tongues across the collapsed warehouse deck.
	var fire_anchors: Array[Vector3] = []
	for i in range(24):
		var pos := Vector3(rng.randf_range(-3.4, 3.4), rng.randf_range(0.65, 1.15), rng.randf_range(-3.2, 3.2))
		fire_anchors.append(pos)
		_fire_specs.append({
			"kind": "flame",
			"src": pos,
			"start": _blast_t + 0.30 + rng.randf_range(0.0, 0.65),
			"width": rng.randf_range(1.25, 2.25),
			"height": rng.randf_range(1.6, 3.1),
			"seed": rng.randf_range(0.05, 0.99),
			"phase": rng.randf_range(0.0, 12.0),
		})

	# 3. Ground dust & blast smoke ring expanding outward on initial blast (20 puffs) + roof blast soot crown (14 puffs).
	for i in range(20):
		var ang := TAU * float(i) / 20.0 + rng.randf_range(-0.12, 0.12)
		var out := Vector3(cos(ang), 0.0, sin(ang))
		_smoke_specs.append({
			"src": out * rng.randf_range(2.6, 4.2) + Vector3(0.0, rng.randf_range(0.5, 1.2), 0.0),
			"drift": out * rng.randf_range(2.5, 4.5) + Vector3(0.0, rng.randf_range(1.6, 3.2), 0.0),
			"start": _blast_t + rng.randf_range(0.05, 0.18),
			"life": rng.randf_range(1.4, 2.1),
			"size0": rng.randf_range(2.0, 2.9),
			"size1": rng.randf_range(4.4, 6.2),
			"heat": 0.25,
			"opacity": rng.randf_range(0.55, 0.72),
			"seed": rng.randf_range(0.05, 0.99),
			"swirl": rng.randf_range(0.25, 0.6),
		})
	for i in range(14):
		var ang := rng.randf_range(0.0, TAU)
		var rad := rng.randf_range(0.4, 2.6)
		_smoke_specs.append({
			"src": Vector3(cos(ang) * rad, rng.randf_range(5.6, 7.2), sin(ang) * rad),
			"drift": Vector3(cos(ang) * 2.2 + 1.2, rng.randf_range(4.2, 6.8), sin(ang) * 2.2 - 0.6),
			"start": _blast_t + rng.randf_range(0.10, 0.24),
			"life": rng.randf_range(1.9, 2.7),
			"size0": rng.randf_range(2.4, 3.6),
			"size1": rng.randf_range(5.4, 7.6),
			"heat": 0.45,
			"opacity": rng.randf_range(0.65, 0.84),
			"seed": rng.randf_range(0.05, 0.99),
			"swirl": rng.randf_range(0.4, 0.95),
		})

	# 4. Dense billowing volumetric smoke column (88 overlapping FBM puffs forming a cohesive rising plume).
	for i in range(88):
		var te := _blast_t + 0.18 + float(i) * (4.1 / 88.0) + rng.randf_range(-0.08, 0.08)
		var anchor: Vector3 = fire_anchors[i % fire_anchors.size()] * 0.72
		var wind := Vector3(rng.randf_range(1.4, 3.0), rng.randf_range(5.8, 10.2), rng.randf_range(-1.8, 0.4))
		_smoke_specs.append({
			"src": anchor + Vector3(rng.randf_range(-0.6, 0.6), rng.randf_range(1.0, 2.0), rng.randf_range(-0.6, 0.6)),
			"drift": wind,
			"start": te,
			"life": rng.randf_range(2.2, 3.1),
			"size0": rng.randf_range(2.1, 3.1),
			"size1": rng.randf_range(4.8, 7.2),
			"heat": rng.randf_range(0.35, 0.65),
			"opacity": rng.randf_range(0.62, 0.80),
			"seed": rng.randf_range(0.05, 0.99),
			"swirl": rng.randf_range(0.4, 1.05),
		})

	# 5. Rising glowing embers spiraling up through the smoke column.
	for i in range(44):
		var anchor: Vector3 = fire_anchors[(i * 7) % fire_anchors.size()]
		_ember_specs.append({
			"src": anchor + Vector3(rng.randf_range(-0.5, 0.5), 0.7, rng.randf_range(-0.5, 0.5)),
			"drift": Vector3(rng.randf_range(0.4, 2.4), rng.randf_range(4.8, 8.2), rng.randf_range(-1.4, 1.0)),
			"start": _blast_t + 0.35 + rng.randf_range(0.0, 3.8),
			"life": rng.randf_range(1.1, 1.9),
			"size": rng.randf_range(0.09, 0.19),
			"seed": rng.randf_range(0.0, TAU),
		})


func _build_truck_specs() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 20261207
	var cab := Vector3(0.0, 1.45, -4.1)

	# 1. Cab fuel tank blast fireball rising above the cab roof (22 overlapping turbulent clouds).
	for i in range(22):
		var ang := rng.randf_range(0.0, TAU)
		var rad := rng.randf_range(0.1, 1.25)
		var dir := Vector3(cos(ang) * rng.randf_range(0.25, 0.8), rng.randf_range(0.95, 1.5), sin(ang) * rng.randf_range(0.25, 0.8)).normalized()
		_fire_specs.append({
			"kind": "ball",
			"src": cab + Vector3(cos(ang) * rad, rng.randf_range(0.8, 1.8), sin(ang) * rad),
			"dir": dir,
			"rise": rng.randf_range(2.2, 4.4),
			"start": _blast_t + rng.randf_range(0.0, 0.12),
			"life": rng.randf_range(0.7, 1.15),
			"size": rng.randf_range(2.3, 3.8),
			"seed": rng.randf_range(0.05, 0.99),
		})

	# 2. Intense cab fire tongues + secondary burning cargo aligned along the jackknifed trailer (-X swing).
	var cab_anchors: Array[Vector3] = []
	for i in range(12):
		var p := cab + Vector3(rng.randf_range(-0.95, 0.95), rng.randf_range(-0.2, 0.45), rng.randf_range(-1.0, 1.0))
		cab_anchors.append(p)
		_fire_specs.append({
			"kind": "flame",
			"src": p,
			"start": _blast_t + 0.22 + rng.randf_range(0.0, 0.35),
			"width": rng.randf_range(0.95, 1.75),
			"height": rng.randf_range(1.4, 2.6),
			"seed": rng.randf_range(0.05, 0.99),
			"phase": rng.randf_range(0.0, 12.0),
		})

	var trailer_anchors: Array[Vector3] = []
	for i in range(8):
		var along := lerpf(-6.2, 5.2, float(i) / 7.0) + rng.randf_range(-0.4, 0.4)
		# Local offsets in Drive_warehouse_deck (Blender Z-up -> Godot Y-up: deck length along Z, top along +Y).
		var deck_local := Vector3(rng.randf_range(-0.7, 0.7), rng.randf_range(0.6, 1.4), along)
		trailer_anchors.append(deck_local)
		_fire_specs.append({
			"kind": "flame",
			"src": deck_local,
			"on_trailer": true,
			"start": _blast_t + 1.25 + rng.randf_range(0.0, 0.65),
			"width": rng.randf_range(1.0, 1.6),
			"height": rng.randf_range(1.25, 2.25),
			"seed": rng.randf_range(0.05, 0.99),
			"phase": rng.randf_range(0.0, 12.0),
		})

	# 3. Blast shockwave dust collar around cab (12 puffs).
	for i in range(12):
		var ang := TAU * float(i) / 12.0 + rng.randf_range(-0.15, 0.15)
		var out := Vector3(cos(ang), 0.0, sin(ang))
		_smoke_specs.append({
			"src": Vector3(cab.x, 0.5, cab.z) + out * rng.randf_range(1.1, 2.0),
			"drift": out * rng.randf_range(1.9, 3.2) + Vector3(0.0, rng.randf_range(1.2, 2.3), 0.0),
			"start": _blast_t + rng.randf_range(0.04, 0.14),
			"life": rng.randf_range(1.1, 1.65),
			"size0": rng.randf_range(1.5, 2.2),
			"size1": rng.randf_range(3.2, 4.6),
			"heat": 0.25,
			"opacity": rng.randf_range(0.50, 0.68),
			"seed": rng.randf_range(0.05, 0.99),
			"swirl": rng.randf_range(0.25, 0.5),
		})

	# 4. Thick diesel-black smoke column from the tractor + secondary smoke off the rolled trailer (68 puffs).
	for i in range(68):
		var on_trailer := (i % 4 == 3)
		var anchor: Vector3 = trailer_anchors[i % trailer_anchors.size()] if on_trailer else cab_anchors[i % cab_anchors.size()]
		var start_base := (_blast_t + 1.25) if on_trailer else (_blast_t + 0.15)
		var span := (2.6 if on_trailer else 3.5)
		var te := start_base + float(i) * (span / 68.0) + rng.randf_range(-0.08, 0.08)
		var wind := Vector3(rng.randf_range(1.0, 2.4), rng.randf_range(4.6, 8.2), rng.randf_range(-1.4, 0.4))
		_smoke_specs.append({
			"src": anchor + Vector3(rng.randf_range(-0.4, 0.4), rng.randf_range(0.75, 1.4), rng.randf_range(-0.4, 0.4)),
			"on_trailer": on_trailer,
			"drift": wind,
			"start": te,
			"life": rng.randf_range(1.9, 2.7),
			"size0": rng.randf_range(1.6, 2.4),
			"size1": rng.randf_range(3.8, 5.8),
			"heat": rng.randf_range(0.30, 0.60),
			"opacity": rng.randf_range(0.64, 0.84),
			"seed": rng.randf_range(0.05, 0.99),
			"swirl": rng.randf_range(0.35, 0.9),
		})

	# 5. Rising glowing embers (32 motes).
	for i in range(32):
		var anchor: Vector3 = cab_anchors[i % cab_anchors.size()]
		_ember_specs.append({
			"src": anchor + Vector3(rng.randf_range(-0.4, 0.4), 0.5, rng.randf_range(-0.4, 0.4)),
			"drift": Vector3(rng.randf_range(0.3, 1.9), rng.randf_range(3.8, 6.8), rng.randf_range(-1.1, 0.8)),
			"start": _blast_t + 0.25 + rng.randf_range(0.0, 3.1),
			"life": rng.randf_range(0.95, 1.65),
			"size": rng.randf_range(0.07, 0.15),
			"seed": rng.randf_range(0.0, TAU),
		})


## The Depot's layers fitted to a building about 5.7 m square (times `_spread`): `roof` is its height, `blast_y` the height of its blast.
func _build_building_specs(roof: float, blast_y: float, seed_value: int) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var burn := _sink_t - _blast_t
	var w := _spread
	var grow := sqrt(_spread)

	# 1. Fireball bursting from the blast point.
	for i in range(16):
		var ang := rng.randf_range(0.0, TAU)
		var rad := rng.randf_range(0.2, 1.6) * w
		var dir := Vector3(cos(ang) * rng.randf_range(0.35, 0.95), rng.randf_range(0.85, 1.45), sin(ang) * rng.randf_range(0.35, 0.95)).normalized()
		_fire_specs.append({
			"kind": "ball",
			"src": Vector3(cos(ang) * rad, blast_y + rng.randf_range(-0.4, 0.6), sin(ang) * rad),
			"dir": dir,
			"rise": rng.randf_range(1.8, 3.6),
			"start": _blast_t + rng.randf_range(0.0, 0.12),
			"life": rng.randf_range(0.7, 1.1),
			"size": rng.randf_range(2.2, 3.6) * grow,
			"seed": rng.randf_range(0.05, 0.99),
		})

	# 2. Flames across the wreck.
	var fire_anchors: Array[Vector3] = []
	for i in range(int(14 * w)):
		var pos := Vector3(rng.randf_range(-2.2, 2.2) * w, _flame_y + rng.randf_range(0.5, 0.9), rng.randf_range(-2.2, 2.2) * w)
		fire_anchors.append(pos)
		_fire_specs.append({
			"kind": "flame",
			"src": pos,
			"start": _blast_t + 0.2 + rng.randf_range(0.0, minf(0.5, burn * 0.3)),
			"width": rng.randf_range(1.0, 1.8) * grow,
			"height": rng.randf_range(1.3, 2.5) * grow,
			"seed": rng.randf_range(0.05, 0.99),
			"phase": rng.randf_range(0.0, 12.0),
		})

	# 3. Dust ring rolling out at the ground, and soot over the roof.
	for i in range(14):
		var ang := TAU * float(i) / 14.0 + rng.randf_range(-0.12, 0.12)
		var out := Vector3(cos(ang), 0.0, sin(ang))
		_smoke_specs.append({
			"src": out * rng.randf_range(1.8, 3.0) * w + Vector3(0.0, rng.randf_range(0.4, 1.0), 0.0),
			"drift": out * rng.randf_range(1.8, 3.2) * w + Vector3(0.0, rng.randf_range(1.2, 2.4), 0.0),
			"start": _blast_t + rng.randf_range(0.05, 0.18),
			"life": rng.randf_range(1.2, 1.8),
			"size0": rng.randf_range(1.6, 2.3) * grow,
			"size1": rng.randf_range(3.4, 4.8) * grow,
			"heat": 0.25,
			"opacity": rng.randf_range(0.55, 0.72),
			"seed": rng.randf_range(0.05, 0.99),
			"swirl": rng.randf_range(0.25, 0.6),
		})
	for i in range(10):
		var ang := rng.randf_range(0.0, TAU)
		var rad := rng.randf_range(0.3, 1.8) * w
		_smoke_specs.append({
			"src": Vector3(cos(ang) * rad, roof + rng.randf_range(-0.3, 0.6), sin(ang) * rad),
			"drift": Vector3(cos(ang) * 1.6 + 0.9, rng.randf_range(3.2, 5.2), sin(ang) * 1.6 - 0.4),
			"start": _blast_t + rng.randf_range(0.10, 0.24),
			"life": rng.randf_range(1.5, 2.2),
			"size0": rng.randf_range(1.9, 2.8) * grow,
			"size1": rng.randf_range(4.2, 5.8) * grow,
			"heat": 0.45,
			"opacity": rng.randf_range(0.65, 0.84),
			"seed": rng.randf_range(0.05, 0.99),
			"swirl": rng.randf_range(0.4, 0.95),
		})

	# 4. Smoke column rising from the flames for as long as the clip runs.
	var span := maxf(_duration - _blast_t - 0.6, 0.8)
	for i in range(48):
		var flame: Vector3 = fire_anchors[i % fire_anchors.size()]
		var anchor := Vector3(flame.x * 0.72, flame.y, flame.z * 0.72)
		_smoke_specs.append({
			"src": anchor + Vector3(rng.randf_range(-0.5, 0.5), rng.randf_range(0.8, 1.6), rng.randf_range(-0.5, 0.5)),
			"drift": Vector3(rng.randf_range(1.0, 2.2), rng.randf_range(4.4, 7.6), rng.randf_range(-1.4, 0.3)),
			"start": _blast_t + 0.15 + float(i) * (span / 48.0) + rng.randf_range(-0.06, 0.06),
			"life": rng.randf_range(1.6, 2.4),
			"size0": rng.randf_range(1.7, 2.5) * grow,
			"size1": rng.randf_range(3.8, 5.6) * grow,
			"heat": rng.randf_range(0.35, 0.65),
			"opacity": rng.randf_range(0.62, 0.80),
			"seed": rng.randf_range(0.05, 0.99),
			"swirl": rng.randf_range(0.4, 1.0),
		})

	# 5. Embers rising through the smoke.
	for i in range(28):
		var anchor: Vector3 = fire_anchors[(i * 5) % fire_anchors.size()]
		_ember_specs.append({
			"src": anchor + Vector3(rng.randf_range(-0.4, 0.4), 0.6, rng.randf_range(-0.4, 0.4)),
			"drift": Vector3(rng.randf_range(0.3, 1.9), rng.randf_range(3.8, 6.6), rng.randf_range(-1.1, 0.8)),
			"start": _blast_t + 0.3 + rng.randf_range(0.0, maxf(burn - 0.5, 0.3)),
			"life": rng.randf_range(0.9, 1.5),
			"size": rng.randf_range(0.07, 0.15),
			"seed": rng.randf_range(0.0, TAU),
		})


func _create_layers() -> void:
	# Feathered ground scorch / oil spill quad.
	var scorch_quad := QuadMesh.new()
	scorch_quad.orientation = PlaneMesh.FACE_Y
	scorch_quad.size = {"depot": Vector2(14.5, 13.5), "truck": Vector2(7.6, 6.4)}.get(preset, Vector2(9.0, 9.0) * _spread)
	_scorch_mat = ShaderMaterial.new()
	_scorch_mat.shader = SCORCH_SHADER
	_scorch_mat.set_shader_parameter("oil_sheen", 1.0 if preset == "truck" else 0.0)
	_scorch_mat.set_shader_parameter("seed", 3.1 if preset == "truck" else 1.7)
	_scorch_mat.set_shader_parameter("progress", 0.0)
	_scorch_mat.set_shader_parameter("fade_alpha", 0.0)
	_scorch_mesh = MeshInstance3D.new()
	_scorch_mesh.name = "SoftScorch"
	_scorch_mesh.mesh = scorch_quad
	_scorch_mesh.material_override = _scorch_mat
	_scorch_mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_scorch_mesh.position = Vector3(0.3, 0.05, -3.9) if preset == "truck" else Vector3(0.0, 0.05, 0.0)
	add_child(_scorch_mesh)

	# Smoke MultiMesh (1 draw call for all volumetric smoke clouds).
	var smoke_quad := QuadMesh.new()
	smoke_quad.size = Vector2(1.0, 1.0)
	var smoke_mat := ShaderMaterial.new()
	smoke_mat.shader = SMOKE_SHADER
	if preset == "truck":
		# Richer greasy diesel soot for Depot Truck fuel fires.
		smoke_mat.set_shader_parameter("smoke_lit_color", Color(0.24, 0.23, 0.22))
		smoke_mat.set_shader_parameter("smoke_shadow_color", Color(0.038, 0.04, 0.048))
	smoke_quad.material = smoke_mat
	_smoke_mm = MultiMesh.new()
	_smoke_mm.transform_format = MultiMesh.TRANSFORM_3D
	_smoke_mm.use_custom_data = true
	_smoke_mm.mesh = smoke_quad
	_smoke_mm.instance_count = _smoke_specs.size()
	var smoke_node := MultiMeshInstance3D.new()
	smoke_node.name = "VolumetricSmoke"
	smoke_node.multimesh = _smoke_mm
	smoke_node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	smoke_node.extra_cull_margin = 16.0
	add_child(smoke_node)

	# Fire & Fireball MultiMesh (1 draw call for all blackbody fireballs + flickering flame tongues).
	var fire_quad := QuadMesh.new()
	fire_quad.size = Vector2(1.0, 1.0)
	var fire_mat := ShaderMaterial.new()
	fire_mat.shader = FIRE_SHADER
	fire_quad.material = fire_mat
	_fire_mm = MultiMesh.new()
	_fire_mm.transform_format = MultiMesh.TRANSFORM_3D
	_fire_mm.use_custom_data = true
	_fire_mm.mesh = fire_quad
	_fire_mm.instance_count = _fire_specs.size()
	var fire_node := MultiMeshInstance3D.new()
	fire_node.name = "VolumetricFire"
	fire_node.multimesh = _fire_mm
	fire_node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	fire_node.extra_cull_margin = 14.0
	add_child(fire_node)

	# Glowing embers MultiMesh (1 draw call for drifting hot embers).
	var ember_mesh := SphereMesh.new()
	ember_mesh.radius = 0.5
	ember_mesh.height = 1.0
	ember_mesh.radial_segments = 6
	ember_mesh.rings = 3
	var ember_mat := StandardMaterial3D.new()
	ember_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	ember_mat.albedo_color = Color(1.0, 0.72, 0.24, 1.0)
	ember_mat.emission_enabled = true
	ember_mat.emission = Color(1.0, 0.45, 0.08, 1.0)
	ember_mat.emission_energy_multiplier = 3.2
	ember_mesh.material = ember_mat
	_ember_mm = MultiMesh.new()
	_ember_mm.transform_format = MultiMesh.TRANSFORM_3D
	_ember_mm.mesh = ember_mesh
	_ember_mm.instance_count = _ember_specs.size()
	var ember_node := MultiMeshInstance3D.new()
	ember_node.name = "Embers"
	ember_node.multimesh = _ember_mm
	ember_node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	ember_node.extra_cull_margin = 14.0
	add_child(ember_node)


func _trailer_to_local(deck_local: Vector3) -> Vector3:
	if is_instance_valid(_trailer_drive) and is_inside_tree() and _trailer_drive.is_inside_tree():
		return to_local(_trailer_drive.to_global(deck_local))
	return deck_local * 0.6


func update_time(t: float) -> void:
	if _smoke_mm == null:
		return
	var g_fade := _fade_global(t)
	var sink_y := _sink_offset(t)
	var hidden_xform := Transform3D(Basis.from_scale(Vector3.ONE * 0.0001), Vector3(0.0, -50.0, 0.0))

	# Update soft ground scorch / oil slick.
	var scorch_t := t - (_blast_t + 0.08)
	if scorch_t <= 0.0:
		_scorch_mat.set_shader_parameter("progress", 0.0)
		_scorch_mat.set_shader_parameter("fade_alpha", 0.0)
	else:
		var prog := 1.0 - pow(1.0 - clampf(scorch_t / 1.8, 0.0, 1.0), 2.4)
		var s_fade := 1.0 - _ramp(t, _duration - 0.85, _duration)
		_scorch_mat.set_shader_parameter("progress", prog)
		_scorch_mat.set_shader_parameter("fade_alpha", s_fade)

	# Update volumetric smoke column & blast dust collar.
	for i in range(_smoke_specs.size()):
		var s: Dictionary = _smoke_specs[i]
		var te: float = s.start
		var life: float = s.life
		if t < te or t > te + life:
			_smoke_mm.set_instance_transform(i, hidden_xform)
			_smoke_mm.set_instance_custom_data(i, Color(1.0, s.seed, 0.0, 0.0))
			continue
		var k := (t - te) / life
		var rise_k := 1.0 - pow(1.0 - k, 1.55)
		var swirl_amt: float = s.swirl * k
		var ang: float = s.seed * TAU + k * 3.8
		var origin: Vector3 = _trailer_to_local(s.src) if s.get("on_trailer", false) else s.src
		if s.get("on_trailer", false):
			origin.y = maxf(origin.y, 0.65)
		var pos: Vector3 = origin + s.drift * rise_k + Vector3(cos(ang) * swirl_amt, 0.0, sin(ang) * swirl_amt)
		var sz := lerpf(s.size0, s.size1, _sm(clampf(k * 1.35, 0.0, 1.0)))
		var alpha: float = s.opacity * _sm(clampf(k * 5.0, 0.0, 1.0)) * (1.0 - _ramp(k, 0.55, 1.0)) * clampf(g_fade + 0.25 * (1.0 - _ramp(t, _duration - 0.6, _duration)), 0.0, 1.0)
		# Stronger orange fire under-lighting close to the burning wreck while flames are active.
		var heat: float = s.heat * (1.0 - _ramp(k, 0.05, 0.58)) * g_fade
		_smoke_mm.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3(sz, sz, 1.0)), pos))
		_smoke_mm.set_instance_custom_data(i, Color(k, s.seed, heat, alpha))

	# Update rolling fireballs & sustained vertical flame tongues.
	for i in range(_fire_specs.size()):
		var f: Dictionary = _fire_specs[i]
		if f.kind == "ball":
			var te: float = f.start
			var life: float = f.life
			if t < te or t > te + life:
				_fire_mm.set_instance_transform(i, hidden_xform)
				_fire_mm.set_instance_custom_data(i, Color(1.0, f.seed, 0.0, 0.0))
				continue
			var k := (t - te) / life
			var travel := 1.0 - (1.0 - k) * (1.0 - k)
			var pos: Vector3 = f.src + f.dir * (f.rise * travel)
			var sz: float = f.size * (0.35 + 0.85 * _sm(clampf(k * 3.8, 0.0, 1.0))) * (1.0 - 0.15 * k)
			var alpha := _sm(clampf(k * 7.0, 0.0, 1.0)) * (1.0 - _ramp(k, 0.48, 1.0))
			_fire_mm.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3(sz, sz, 1.0)), pos))
			_fire_mm.set_instance_custom_data(i, Color(k, f.seed, 0.0, alpha))
		else:
			var te: float = f.start
			var burn := _ramp(t, te, te + 0.55) * g_fade
			if burn <= 0.005:
				_fire_mm.set_instance_transform(i, hidden_xform)
				_fire_mm.set_instance_custom_data(i, Color(0.0, f.seed, 1.0, 0.0))
				continue
			var lick := 0.82 + 0.22 * sin(t * 9.5 + f.phase)
			var w: float = f.width * (0.55 + 0.45 * burn)
			var h: float = f.height * burn * lick
			var pos: Vector3
			if f.get("on_trailer", false):
				var anchor := _trailer_to_local(f.src)
				pos = Vector3(anchor.x, maxf(anchor.y, 0.45) + h * 0.42, anchor.z)
			else:
				pos = f.src + Vector3(0.0, sink_y + h * 0.42, 0.0)
			_fire_mm.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3(w, h, 1.0)), pos))
			_fire_mm.set_instance_custom_data(i, Color(t + f.phase * 0.3, f.seed, 1.0, burn))

	# Update rising glowing embers.
	for i in range(_ember_specs.size()):
		var e: Dictionary = _ember_specs[i]
		var te: float = e.start
		var life: float = e.life
		if t < te or t > te + life:
			_ember_mm.set_instance_transform(i, hidden_xform)
			continue
		var k := (t - te) / life
		var swirl := Vector3(sin(k * 8.5 + e.seed) * 0.45, 0.0, cos(k * 7.2 + e.seed) * 0.45)
		var pos: Vector3 = e.src + e.drift * k + swirl
		var twinkle := 0.65 + 0.35 * sin(t * 22.0 + e.seed * 5.0)
		var sz: float = e.size * (1.0 - _ramp(k, 0.6, 1.0)) * twinkle * g_fade
		if sz < 0.005:
			_ember_mm.set_instance_transform(i, hidden_xform)
		else:
			_ember_mm.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ONE * sz), pos))
