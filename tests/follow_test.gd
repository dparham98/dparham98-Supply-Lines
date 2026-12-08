extends SceneTree
# Headless: Move onto a unit follows it (docs/FOLLOW.md; asked for on 2026-12-06).
# - A follower keeps within reach of a unit as it walks off, and again when it moves on.
# - Right-click on one of your own units and Move onto any unit you can see both give the follow order; right-click
#   on an enemy still attacks, a unit never follows itself, and a minimap Move only moves.
# - Queued orders behind a follow run once the follower has caught up.
# - The follow ends when the followed unit dies.
var game: Node3D
var rig: Node
func _initialize() -> void: call_deferred("run")
func check(ok: bool, message: String) -> bool:
	if ok: return true
	push_error(message); quit(1); return false
## Runs the units in 1/60 s steps until `done`, up to `seconds`; returns the seconds taken, or -1.
func run_until(units: Array, seconds: float, done: Callable) -> float:
	for i in range(ceili(seconds*60)):
		for unit in units:
			if is_instance_valid(unit): unit._process(1.0/60)
		if done.call(): return (i+1)/60.0
	return -1.0
func unit_at(id: String, team: String, point: Vector3) -> Node3D:
	var unit: Node3D = load("res://scenes/gameplay/"+id+".tscn").instantiate()
	unit.team = team
	game.get_node("Entities/Units").add_child(unit)
	unit.global_position = point
	unit.set_process(false)
	return unit
## Open ground `distance` m from `from`, in the first direction that has it.
func open_point(from: Vector3, distance: float) -> Vector3:
	for angle in range(0,360,15):
		var point := from+Vector3(cos(deg_to_rad(angle)),0,sin(deg_to_rad(angle)))*distance
		var cell = game.ground.get_tile_at_position(point)
		if cell != null and game.ground.can_traverse(cell) and game.ground.get_terrain(cell) not in [3,5,6,7]: return game.ground.tile_to_world(cell)
	return Vector3.INF
func flat(a: Node3D, b: Node3D) -> float:
	return Vector2(a.global_position.x-b.global_position.x,a.global_position.z-b.global_position.z).length()
func screen(node: Node3D) -> Vector2:
	return rig.camera.unproject_position(node.global_position+Vector3.UP*1.0)
func run() -> void:
	root.size = Vector2i(1280,900)
	game = load("res://scenes/maps/resource_skirmish.tscn").instantiate()
	root.add_child(game)
	for frame in range(3): await process_frame
	game.set_process(false)
	for group in ["units","depots","mines","selectable_buildings"]:
		for node in get_nodes_in_group(group):
			node.set_process(false)
			if node.get("is_selected") != null: node.is_selected = false
	var start := open_point(game.depot.global_position,16.0)
	if not check(start != Vector3.INF,"No open ground near the Depot"): return
	var leader := unit_at("infantry","player",start)
	var follower := unit_at("infantry","player",open_point(start,6.0))
	await process_frame
	var reach: float = follower.FOLLOW_REACH
	# A unit never follows itself.
	follower.command_follow(follower)
	if not check(follower.order != "follow","A unit should not follow itself"): return
	# It keeps within reach of the unit as it walks off, and as it moves on again.
	follower.command_follow(leader)
	if not check(follower.order == "follow" and follower.order_target == leader,"The follow order should take (order %s)" % follower.order): return
	var walked_from := follower.global_position
	for leg in [28.0,24.0]:
		var goal := open_point(leader.global_position,leg)
		if not check(goal != Vector3.INF,"No open ground for the leader's walk"): return
		leader.command_move(goal)
		var taken := run_until([leader,follower],90.0,func(): return leader.order == "idle" and not follower.is_moving() and flat(follower,leader) <= reach)
		if not check(taken > 0,"The follower should end within %.1f m of the leader (%.1f m, state %s)" % [reach,flat(follower,leader),follower.state]): return
		if not check(follower.order == "follow","The follower should still be following after the leader stops (order %s)" % follower.order): return
	if not check(walked_from.distance_to(follower.global_position) > 20.0,"The follower should have walked with the leader"): return
	print("FOLLOW walked %.1f m behind the leader and stands %.1f m from it" % [walked_from.distance_to(follower.global_position),flat(follower,leader)])
	# The clicks: right-click one of your own units, or Move onto a unit.
	rig = game.get_node("CameraRig")
	rig.set_process(false)
	rig.focus_position(leader.global_position,24)
	for frame in range(150): rig.advance_camera(1.0/60)
	await process_frame
	follower.order = "idle"; follower.order_target = null
	follower.is_selected = true
	game.issue_order(screen(leader))
	if not check(follower.order == "follow" and follower.order_target == leader,"Right-click on a friendly unit should follow it (order %s)" % follower.order): return
	follower.order = "idle"; follower.order_target = null
	game.issue_order(screen(follower))
	if not check(not (follower.order == "follow" and follower.order_target == follower),"Right-click on the selected unit itself should not make it follow itself"): return
	follower.order = "idle"; follower.order_target = null
	game.pending_unit_command = "move"
	game.issue_card_order(screen(leader))
	if not check(follower.order == "follow" and follower.order_target == leader,"Move onto a unit should follow it (order %s)" % follower.order): return
	follower.order = "idle"; follower.order_target = null
	game.pending_unit_command = "move"
	game.issue_map_order(leader.global_position,3.0,true)
	if not check(follower.order == "move","A minimap Move on a unit's marker should only move (order %s)" % follower.order): return
	follower._stop_route(); follower.order = "idle"
	var enemy := unit_at("infantry","enemy",open_point(leader.global_position,7.0))
	enemy.set_process(false)
	await process_frame
	game.pending_unit_command = "move"
	game.issue_card_order(screen(enemy))
	if not check(follower.order == "follow" and follower.order_target == enemy,"Move onto an enemy you can see should follow it (order %s)" % follower.order): return
	follower.order = "idle"; follower.order_target = null
	game.issue_order(screen(enemy))
	if not check(follower.order == "attack","Right-click on an enemy should still attack it (order %s)" % follower.order): return
	follower._stop_route(); follower.order = "idle"; follower.order_target = null
	enemy.queue_free()
	await process_frame
	follower.is_selected = false
	# Queued behind a follow, the next order runs once the follower has caught up.
	var away := open_point(leader.global_position,14.0)
	follower.global_position = open_point(leader.global_position,10.0)
	follower._stop_route()
	var after := open_point(leader.global_position,20.0)
	game.give_order(follower,{kind = "follow", target = leader},false)
	game.give_order(follower,{kind = "move", point = after},true)
	var caught := [false]
	var went := run_until([follower],60.0,func():
		if follower.order == "follow" and flat(follower,leader) <= reach: caught[0] = true
		return follower.order == "move")
	if not check(went > 0 and caught[0],"The queued move should start after catching up (caught %s, order %s)" % [caught[0],follower.order]): return
	if not check(away != Vector3.INF and run_until([follower],60.0,func(): return follower.order == "idle") > 0,"The queued move should finish"): return
	# The follow ends when the followed unit dies.
	follower.command_follow(leader)
	leader.take_damage(leader.health+100)
	await process_frame
	run_until([follower],1.0,func(): return follower.order != "follow")
	if not check(follower.order == "idle" and follower.order_target == null,"The follow should end when its unit dies (order %s)" % follower.order): return
	print("FOLLOW_TEST_PASSED")
	quit(0)
