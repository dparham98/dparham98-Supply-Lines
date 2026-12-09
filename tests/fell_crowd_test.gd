extends SceneTree
# Headless: many workers sent to fell together (docs/FELL.md, play-test of 2026-12-06). Sent to one spot, the few
# that fit in the one-cell lane fell it and the rest wait for room instead of giving the trees up, so every worker
# ends "Felled" with the spot cleared. Sent to a box, they spread over its trees. The order itself picks no trees:
# each worker picks on its turn, a frame apart, so the frame of the order and the next stay light. Workers that find
# no room together look again on different turns, and a box once found empty is not searched again.
const UnitAgent := preload("res://scripts/gameplay/unit_agent.gd")
var game: Node3D
var ground: Node3D
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
func forest_in(box: Rect2i) -> int:
	var count := 0
	for z in range(box.position.y,box.end.y):
		for x in range(box.position.x,box.end.x):
			if ground.forest_amount(Vector2i(x,z)) > 0: count += 1
	return count
## Each worker's state when it stopped felling (it reads "Idle" a frame later).
var ended := {}
## Steps the workers until all have stopped felling or `seconds` pass; calls `each` after every step.
func run_until_done(workers: Array, seconds: float, each: Callable) -> bool:
	ended.clear()
	for i in range(ceili(seconds*30)):
		for worker in workers: worker._process(1.0/30)
		for worker in workers:
			if worker.order != "fell" and not ended.has(worker): ended[worker] = worker.state
		each.call()
		if ended.size() == workers.size(): return true
	return false
func send(workers: Array, cell: Vector2i, area: Rect2i) -> void:
	for unit in get_nodes_in_group("units"): unit.set_selected(workers.has(unit))
	game.order_fell(cell,area,ground.tile_to_world(cell))
func run() -> void:
	root.size = Vector2i(1280,900)
	game = load("res://scenes/maps/lakes_skirmish.tscn").instantiate()
	root.add_child(game)
	for frame in range(3): await process_frame
	game.set_process(false)
	ground = game.ground
	for name in ["EnemyPlayer","KnightsPlayer","PlayerAI"]:
		var ai = game.get_node_or_null(name)
		if ai != null: ai.set_process(false)
	for node in get_nodes_in_group("units"): node.set_process(false)
	var home: Vector2i = ground.get_tile_at_position(game.depot.global_position)
	# The densest 12-cell square of forest near the Depot.
	var forest := Rect2i()
	var most := -1
	for z in range(home.y-40,home.y+40,3):
		for x in range(home.x-40,home.x+40,3):
			var box := Rect2i(x,z,12,12)
			if not ground.is_tile_in_bounds(box.position) or not ground.is_tile_in_bounds(box.end-Vector2i.ONE): continue
			var count := forest_in(box)
			if count > most: most = count; forest = box
	if not check(most >= 100,"No dense forest near the Depot: %d" % most): return
	var workers: Array = []
	var taken := {}
	for i in range(20):
		var worker: Node3D = load("res://scenes/gameplay/infantry.tscn").instantiate()
		worker.team = "player"
		game.get_node("Entities/Units").add_child(worker)
		var cell: Vector2i = ground.nearest_actor_cell(home+Vector2i(8+i%5*2,8+i/5*2),worker.mobility_layer())
		while taken.has(cell): cell = ground.nearest_actor_cell(cell+Vector2i(1,0),worker.mobility_layer())
		taken[cell] = true
		worker.global_position = ground.tile_to_world(cell)
		worker.set_process(false)
		workers.append(worker)
	await process_frame

	# One spot for all twenty: none picks a tree in the frame of the order, and they pick in turns after it.
	var spot: Vector2i = forest.position+forest.size/2
	send(workers,spot,Rect2i())
	if not check(workers.all(func(w): return w.order == "fell" and not is_instance_valid(w.source)),"The order should leave each worker to pick its tree on its turn"): return
	for worker in workers: worker._process(1.0/30)
	var first_turn := workers.filter(func(w): return is_instance_valid(w.source)).size()
	if not check(first_turn > 0 and first_turn <= ceili(20.0/UnitAgent.FELL_TURNS)*2,"Only the first turns should pick in the first frame: %d of 20" % first_turn): return
	# The patch round the spot is felled last, so no worker may stop while it stands.
	var reach: int = ground.harvesting_rules.fell_radius_cells
	var patch := func() -> int:
		var count := 0
		for z in range(spot.y-reach,spot.y+reach+1):
			for x in range(spot.x-reach,spot.x+reach+1):
				if spot.distance_squared_to(Vector2i(x,z)) <= reach*reach and ground.forest_amount(Vector2i(x,z)) > 0: count += 1
		return count
	var early := {}
	var waited := [false]
	# The workers that began to wait in one frame, when there were several: each should look again on a turn of
	# its own.
	var last := {}
	var together := []
	var watch := func():
		var began := []
		for worker in workers:
			if worker.state == "Waiting to fell":
				waited[0] = true
				if last.get(worker,"") != "Waiting to fell": began.append(worker._fell_delay)
			last[worker] = worker.state
			if worker.order != "fell" and patch.call() > 0 and not early.has(worker): early[worker] = worker.state
		if began.size() > 1: together.append(began)
	if not check(run_until_done(workers,240.0,watch),"The workers never finished the spot: %s" % [workers.map(func(w): return w.state)]): return
	if not check(early.is_empty(),"%d workers stopped while the spot still stood: %s" % [early.size(),early.values()]): return
	if not check(waited[0],"In a one-cell lane some workers should have waited for room"): return
	for began in together:
		var turns := {}
		for delay in began: turns[delay] = true
		if not check(turns.size() == mini(began.size(),UnitAgent.FELL_TURNS),"Workers that found no room together should look again on different turns: %s" % [began]): return
	if not check(ended.values().all(func(state): return state == "Felled"),"Every worker should end Felled: %s" % [ended.values()]): return

	# A box: the twenty spread over its trees rather than all making for the nearest, and clear it.
	var box := Rect2i(forest.position,Vector2i(10,10))
	while forest_in(box) < 40 and box.position.x > forest.position.x-40: box.position.x -= 10
	if not check(forest_in(box) >= 40,"No forest left for the box check"): return
	send(workers,box.position+box.size/2,box)
	for step in range(UnitAgent.FELL_TURNS+1):
		for worker in workers: worker._process(1.0/30)
	# Each has picked: it has its tree, or found it crowded and waits for room.
	if not check(workers.all(func(w): return is_instance_valid(w.source) or w.state == "Waiting to fell"),"Every worker should have picked within its turn: %s" % [workers.filter(func(w): return not is_instance_valid(w.source)).map(func(w): return w.state)]): return
	var goals := {}
	for worker in workers: goals[worker._fell_goal] = true
	if not check(goals.size() >= 15,"Workers sent to a box should pick trees of their own: %d different trees for 20" % goals.size()): return
	if not check(run_until_done(workers,300.0,func(): pass),"The workers never finished the box: %d trees left" % forest_in(box)): return
	if not check(forest_in(box) == 0 and ended.values().all(func(state): return state == "Felled"),"The box should be clear and every worker Felled: %d left, %s" % [forest_in(box),ended.values()]): return
	# The first to find it empty kept that on the ground, so the rest stopped without looking through it.
	if not check(ground.get_meta(&"fell_cleared",{}).has(box),"A box found empty should be kept as cleared"): return
	print("FELL_CROWD_TEST_PASSED (%d times several workers began to wait in one frame)" % together.size())
	quit(0)
