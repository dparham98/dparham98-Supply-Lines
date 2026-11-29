extends SceneTree
## The Round Table Marine's fire (PR #171): a muzzle flash on the rifle and sparks on the target, no flying round. And
## its squad fire (PR #134): Marines given one attack order open fire on their own ticks, hold still with their boots
## planted, aim the rifle at the target, fire only at a new target, and stop firing when ordered to move.

const Flash := "res://scenes/models/round_table_muzzle_fx.tscn"
const Impact := "res://scenes/gameplay/round_table_impact.tscn"
const Bullet := "res://scenes/gameplay/infantry_bullet.tscn"
const STEP := 1.0 / 120.0
var spawned := {}
var game: Node3D

func _initialize() -> void: call_deferred("run")

func collect(node: Node) -> void:
	if node.scene_file_path in [Flash, Impact, Bullet]:
		spawned[node.scene_file_path] = node

func check(ok: bool, description: String) -> bool:
	if not ok:
		push_error(description)
		quit(1)
	return ok

func spawn(path: String, point: Vector3) -> Node3D:
	var unit: Node3D = load(path).instantiate()
	unit.position = point
	game.get_node("Entities/Units").add_child(unit)
	unit.set_process(false)
	return unit

func run() -> void:
	game = load("res://scenes/maps/arthurian_skirmish.tscn").instantiate()
	root.add_child(game)
	await process_frame
	for unit in get_nodes_in_group("units"): unit.set_process(false)
	var marine = game.get_node("Entities/Units/RoundTableMarine")
	var target = game.get_node("Entities/Units/HostileInfantry1")
	var tank = game.get_node("Entities/Units/EnemyTank")
	var questing = game.get_node("Entities/Units/QuestingMarine")
	node_added.connect(collect)
	target.global_position = marine.global_position + Vector3(11, 0, 0)
	var hp: int = target.health
	marine.command_attack(target)
	marine._shoot(target)
	if not check(target.health == hp - 6 and is_equal_approx(marine._cooldown, 0.5), "Expected immediate infantry damage and one reload"): return
	if not check(spawned.has(Impact) and spawned.has(Flash) and not spawned.has(Bullet), "Expected two local effects and no flying round"): return
	var flash: Node3D = spawned[Flash]
	var impact: Node3D = spawned[Impact]
	var model = marine.get_node("Visuals/Model")
	if not check(flash.global_position.distance_to(model.muzzle_position()) < 0.02, "Flash missed the rifle on the release frame"): return
	var contact: Vector3 = impact.global_position
	if not check(contact.distance_to(target.global_position) < 3.0, "Impact missed the target"): return
	target.global_position.x += 1.0
	await process_frame
	await process_frame
	if not check(impact.global_position.distance_to(contact + Vector3.RIGHT) < 0.05, "Impact did not follow the moving target"): return
	await create_timer(0.4).timeout
	if not check(target.health == hp - 6 and not is_instance_valid(impact) and not is_instance_valid(flash), "Burst must expire after a single damage event"): return
	spawned.clear()
	tank.global_position = questing.global_position + Vector3(11, 0, 0)
	hp = tank.health
	questing.command_attack(tank)
	questing._shoot(tank)
	if not check(tank.health == hp - 38 and spawned.has(Bullet) and not spawned.has(Impact), "Questing Marine lost its ordinary shot"): return
	marine.order = "idle"
	questing.order = "idle"
	if not await squad_fire(marine.global_position + Vector3(0, 0, 30)): return
	print("ROUND_TABLE_FIRE_TEST_PASSED")
	game.queue_free()
	await process_frame
	quit(0)

## Three Marines ordered onto one target together, stepped on a fixed clock.
func squad_fire(center: Vector3) -> bool:
	var target := spawn("res://scenes/gameplay/hostile.tscn", center + Vector3(0, 0, -8))
	target.health = 1000
	var squad: Array[Node3D] = []
	var positions: Array[Vector3] = []
	var times := [[], [], []]
	for i in times.size():
		var unit := spawn("res://scenes/gameplay/round_table_marine.tscn", center + Vector3((i - 1) * 2.0, 0, 0))
		unit.team = "player"
		squad.append(unit)
		positions.append(unit.global_position)
	for unit in squad:
		unit.command_attack(target)
		if not check(unit.order == "attack" and unit.in_attack_range(target), "Fixture could not order a shot from this cell"): return false
	for tick in range(240):
		for i in squad.size():
			var unit := squad[i]
			var before: int = target.health
			unit._process(STEP)
			if not check(positions[i].distance_to(unit.global_position) < .001, "A Marine moved while shooting at a target in range"): return false
			if target.health == before: continue
			if not check(before - target.health == 6, "Each shot should apply one rifle hit"): return false
			var model := unit.get_node("Visuals/Model")
			var travel: Vector3 = target.global_position - unit.global_position
			var bore: Vector3 = model.gun_direction()
			var yaw_error := absf(Vector2(bore.x, bore.z).angle_to(Vector2(travel.x, travel.z)))
			if not check(rad_to_deg(yaw_error) < 5.0, "Rifle points %.1f degrees away from its target" % rad_to_deg(yaw_error)): return false
			times[i].append(tick * STEP)
	var first_shots := []
	for actor_times: Array in times:
		if not check(actor_times.size() == 4, "Expected four half-second shots in two seconds, got %s" % [actor_times]): return false
		first_shots.append(actor_times[0])
		for j in range(1, actor_times.size()):
			if not check(absf(actor_times[j] - actor_times[j - 1] - 0.5) < STEP + .001, "The rifle's half-second cadence changed"): return false
	first_shots.sort()
	for i in range(1, first_shots.size()):
		if not check(first_shots[i] - first_shots[i - 1] >= STEP - .00001, "Marines given the same order fired on the same tick: %s" % [first_shots]): return false
	if not check(first_shots[-1] <= 0.3 + STEP, "A Marine waited too long to open fire: %s" % [first_shots]): return false
	return await planted_and_orders(squad[0], target, first_shots)

## The boots stay planted through the Shoot clip. Then, on real frames, a new target takes the fire, and a move order
## brings the Marine back to running without another shot.
func planted_and_orders(knight: Node3D, old_target: Node3D, first_shots: Array) -> bool:
	var model := knight.get_node("Visuals/Model")
	var skeleton: Skeleton3D = model.skeleton
	var player: AnimationPlayer = model.player
	var clip := player.get_animation(&"Shoot")
	var planted := {}
	player.play(&"Shoot")
	for i in range(41):
		player.seek(clip.length * i / 40.0, true)
		skeleton.force_update_all_bone_transforms()
		for name in [&"foot.L", &"foot.R"]:
			var bone := skeleton.find_bone(name)
			if not check(bone >= 0, "Missing boot joint"): return false
			var at := skeleton.get_bone_global_pose(bone).origin
			if not planted.has(name): planted[name] = at
			if not check(at.distance_to(planted[name]) < .002, "The firing clip moved a planted boot"): return false
	Engine.max_fps = 60
	var new_target := spawn("res://scenes/gameplay/hostile.tscn", knight.global_position + Vector3(5, 0, -6))
	var previous_hp: int = old_target.health
	var full_hp: int = new_target.health
	knight.command_attack(new_target)
	knight.set_process(true)
	for frame in range(90):
		await process_frame
		if new_target.health < full_hp: break
	if not check(old_target.health == previous_hp and new_target.health < full_hp, "Retargeting must fire at the new target only"): return false
	if not check(player.assigned_animation == &"Shoot", "The Marine lost its firing pose on the new target"): return false
	var hits_taken: int = full_hp - new_target.health
	var start := knight.global_position
	knight.command_move(start + Vector3(0, 0, 6))
	for frame in range(90):
		await process_frame
		if knight.global_position.distance_to(start) > .6: break
	if not check(knight.global_position.distance_to(start) > .6 and model.current_clip() == &"Run", "A move order failed to return the Marine to running"): return false
	if not check(full_hp - new_target.health == hits_taken, "A Marine fired during a move order"): return false
	print("squad first shots (s): ", first_shots)
	return true
