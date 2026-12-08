extends SceneTree
# Headless: aggro (docs/AGGRO.md; asked for on 2026-12-06: "If they are shot by a unit they can't see, then they run
# away. If they can see the unit, then they try to engage. We can make aggro work approximately like starcraft").
# First Contact (no fog):
# - an idle unit hit by a hostile it can hit fights back, and a real shot does the same;
# - idle allies near it join in; one far off, and one on a move order, don't;
# - a chase it began by itself gives up 24 m from where it stood, with the target out of range;
# - on attack-move it turns on the attacker and then goes on;
# - an unarmed Depot truck runs; a deployed Cargo vehicle stays put.
# Two Lakes (fog):
# - hit by a Tank beyond its side's sight (only the shot's flash shows), a Deforester runs, and an idle ally doesn't
#   go after it; once a Scout sees the Tank, the hit Deforester turns and fights.
var game: Node3D
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
func load_map(path: String) -> void:
	if is_instance_valid(game): game.free()
	game = load(path).instantiate()
	root.add_child(game)
	for frame in range(3): await process_frame
	game.set_process(false)
	game.get_node("Interface").set_process(false)
	for name in ["EnemyPlayer","KnightsPlayer"]:
		var ai = game.get_node_or_null(name)
		if ai != null: ai.set_process(false)
	for group in ["units","depots","mines","energy_generators","production_buildings","fog_of_war"]:
		for node in get_nodes_in_group(group): node.set_process(false)
func spawn(id: String, point: Vector3, team: String) -> Node3D:
	var unit = load("res://scenes/gameplay/"+id+".tscn").instantiate()
	unit.team = team
	game.get_node("Entities/Units").add_child(unit)
	unit.set_process(false)
	unit._stop_route()
	for cell in unit._claimed.duplicate(): unit._release(cell)
	unit.grid_position = game.ground.nearest_actor_cell(game.ground.get_tile_at_position(point),unit.mobility_layer(),unit._owner_key())
	unit.global_position = game.ground.tile_to_world(unit.grid_position)
	unit._claim(unit.grid_position)
	return unit
func flat(a: Vector3, b: Vector3) -> float:
	return Vector2(a.x-b.x,a.z-b.z).length()
func run() -> void:
	await load_map("res://scenes/maps/resource_skirmish.tscn")
	var here: Vector3 = game.depot.global_position+Vector3(0,0,40)
	# Seen and in reach: it fights back, and the idle ally beside it joins in.
	var victim = spawn("infantry",here,"player")
	var foe = spawn("grenadier",here+Vector3(18,0,0),"enemy")
	var helper = spawn("infantry",here+Vector3(0,0,-6),"player")
	var far = spawn("infantry",here+Vector3(-30,0,-20),"player")
	var mover = spawn("scout",here+Vector3(-5,0,5),"player")
	mover.command_move(here+Vector3(-40,0,5))
	if not check(victim.sees_attacker(foe) and victim.order == "idle","Test setup: the Deforester should stand idle and see the Grenadier"): return
	victim.provoked_by(foe)
	if not check(victim.order == "attack" and victim.order_target == foe and victim.state == "Fighting back" and victim._aggro_target == foe,"An idle unit hit by a hostile it sees should fight back: %s '%s'" % [victim.order,victim.state]): return
	if not check(helper.order == "attack" and helper.order_target == foe,"An idle ally 6 m away should join in: %s" % helper.order): return
	if not check(far.order == "idle","An ally 36 m away should not: %s" % far.order): return
	mover.provoked_by(foe)
	if not check(mover.order == "move","A unit on a move order should keep to it when hit: %s" % mover.order): return
	# A real shot does the same: CombatResolver tells the victim who hit it.
	var shot = spawn("infantry",here+Vector3(0,0,-40),"player")
	var shooter = spawn("infantry",here+Vector3(12,0,-40),"enemy")
	CombatResolver.strike(shooter,shot)
	if not check(shot.order == "attack" and shot.order_target == shooter,"A unit hit by a real shot should fight back: %s" % shot.order): return
	# The leash: a chase it began by itself ends 24 m from where it stood, with the target still out of range.
	var leashed = spawn("infantry",here+Vector3(0,0,-80),"player")
	var runner = spawn("grenadier",here+Vector3(45,0,-80),"enemy")
	leashed.provoked_by(runner)
	if not check(leashed.order == "attack" and leashed._aggro_target == runner,"It should go after a hostile it sees out of range"): return
	var spot: Vector3 = leashed.global_position
	var seconds := 0.0
	while leashed.order == "attack" and seconds < 20.0:
		leashed._process(1.0/60)
		seconds += 1.0/60
	var gone := flat(leashed.global_position,spot)
	if not check(leashed.order == "idle" and leashed.state == "Gave up the chase","The chase should end at the leash: %s '%s' after %.1f s" % [leashed.order,leashed.state,seconds]): return
	if not check(gone >= 23.0 and gone <= 27.0 and not leashed.in_attack_range(runner),"It should give up about 24 m from where it stood: %.1f m" % gone): return
	# A player's attack order has no leash.
	leashed.command_attack(runner)
	if not check(leashed._aggro_target == null,"An ordered attack should carry no leash"): return
	# Attack-move: it turns on the attacker and then goes on to where it was sent.
	var marching = spawn("infantry",here+Vector3(-20,0,-120),"player")
	var goal: Vector3 = marching.global_position+Vector3(0,0,-30)
	marching.command_attack_move(goal)
	var ambusher = spawn("grenadier",marching.global_position+Vector3(18,0,0),"enemy")
	marching.provoked_by(ambusher)
	if not check(marching.order == "attack" and marching.order_target == ambusher and not marching.order_queue.is_empty() and marching.order_queue[0].kind == "attack_move" and flat(marching.order_queue[0].point,goal) < 0.01,"On attack-move it should fight back, then go on: %s %s" % [marching.order,marching.order_queue]): return
	# Unarmed, it runs; a deployed Cargo vehicle keeps to its work.
	var truck = spawn("depot_truck",here+Vector3(-40,0,40),"player")
	truck.provoked_by(foe)
	if not check(truck.order == "flee" and truck.state == "Fleeing","An idle Depot truck hit should run: %s" % truck.order): return
	var cargo = spawn("cargo_vehicle",here+Vector3(-60,0,40),"player")
	if not check(cargo.reacts_to_aggro(),"An idle Cargo vehicle should react"): return
	cargo.deployed = true
	cargo.provoked_by(foe)
	if not check(not cargo.reacts_to_aggro() and cargo.order == "idle","A deployed Cargo vehicle should stay put: %s" % cargo.order): return
	# Two Lakes has fog. A Tank fires from beyond the Deforester's sight: the flash of its shot shows it, but the side
	# doesn't see it, so the Deforester runs, and its idle neighbour doesn't go after the Tank.
	await load_map("res://scenes/maps/lakes_skirmish.tscn")
	var fog = game.fog_of_war()
	here = game.depot.global_position+Vector3(0,0,40)
	var hit = spawn("infantry",here,"player")
	var neighbour = spawn("infantry",here+Vector3(0,0,-5),"player")
	var tank = spawn("tank",here+Vector3(26,0,0),"enemy")
	fog.update_now()
	fog.reveal_shot(tank)
	var d: float = flat(hit.global_position,tank.global_position)
	if not check(hit.team_sees(tank) and not hit.sees_attacker(tank) and d <= tank.attack_range and not hit.in_attack_range(tank),"Test setup: the Tank should show only by its flash, in its range, out of the Deforester's (%.1f m)" % d): return
	hit.provoked_by(tank)
	if not check(hit.order == "flee" and hit.state == "Fleeing","Hit from out of sight, it should run: %s '%s'" % [hit.order,hit.state]): return
	if not check(neighbour.order == "idle","Its neighbour should not go after a Tank it can't see: %s" % neighbour.order): return
	var start := flat(hit.global_position,tank.global_position)
	for i in range(60): hit._process(1.0/60)
	if not check(flat(hit.global_position,tank.global_position) > start+1.0,"It should run away from the Tank: %.1f m to %.1f m" % [start,flat(hit.global_position,tank.global_position)]): return
	# A Scout sees the Tank: hit again, the Deforester turns and fights.
	spawn("scout",tank.global_position+Vector3(-10,0,6),"player")
	fog.update_now()
	if not check(hit.sees_attacker(tank),"With a Scout beside it, the side should see the Tank"): return
	hit.provoked_by(tank)
	if not check(hit.order == "attack" and hit.order_target == tank and hit.state == "Fighting back","Once it sees the Tank it should fight: %s '%s'" % [hit.order,hit.state]): return
	print("AGGRO_TEST_PASSED")
	quit(0)
