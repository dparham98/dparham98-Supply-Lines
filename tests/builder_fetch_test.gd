extends SceneTree
# Headless: builders working together, and fetching what their site lacks (docs/SITE_CONSTRUCTION.md; asked for on
# 2026-12-06).
# - Two Deforesters build a stocked Barracks site in about half the time one takes, for the same energy.
# - A Deforester sent to an empty Generator site fetches its iron: from a crate near the site first, though the Depot
#   holds plenty, then from the Depot once the crate is spent, until the site is built.
# - Two builders on an empty site bring only what it lacks between them, with no stall alert while iron is on its way.
var game: Node3D
var network: Node
var depot: Node3D
func _initialize() -> void: call_deferred("run")
func check(ok: bool, message: String) -> bool:
	if ok: return true
	push_error(message); quit(1); return false
## Runs the workers in 1/60 s steps until `done`, up to `seconds`; returns the seconds taken, or -1.
func run_until(workers: Array, seconds: float, done: Callable, each := Callable()) -> float:
	for i in range(ceili(seconds*60)):
		for worker in workers:
			if is_instance_valid(worker): worker._process(1.0/60)
		if each.is_valid(): each.call()
		if done.call(): return (i+1)/60.0
	return -1.0
## A plan of `kind` on open ground near the Depot, at least `from` m away, with no crate or pile on it.
func plan_near(kind: StringName, from: float) -> Node3D:
	var spec: Dictionary = network.plan_spec(kind)
	for r in range(int(from),int(from)+30,2):
		for angle in range(0,360,20):
			var point: Vector3 = depot.global_position+Vector3(cos(deg_to_rad(angle)),0,sin(deg_to_rad(angle)))*r
			var start: Vector2i = network.footprint_start(point,spec.size)
			if not network.plan_terrain_valid(start,spec.size,kind) or network.plan_overlaps(start,spec.size): continue
			if not network.stores_inside(Rect2i(start,spec.size)).is_empty(): continue
			var plan = network.queue_plan(point,kind)
			if plan != null:
				plan.set_process(false)
				return plan
	return null
func worker_at(point: Vector3) -> Node3D:
	var worker: Node3D = load("res://scenes/gameplay/infantry.tscn").instantiate()
	worker.team = "player"
	game.get_node("Entities/Units").add_child(worker)
	worker.global_position = point
	worker.set_process(false)
	return worker
func beside(plan: Node3D, offset: int) -> Vector3:
	var rect: Rect2i = plan.footprint()
	return game.ground.tile_to_world(Vector2i(rect.end.x+1,rect.position.y+offset))
func run() -> void:
	game = load("res://scenes/maps/resource_skirmish.tscn").instantiate()
	root.add_child(game)
	for frame in range(3): await process_frame
	game.set_process(false)
	network = game.get_node("DepotNetwork")
	depot = game.depot
	depot.set_process(false)
	for unit in get_nodes_in_group("units"): unit.set_process(false)
	depot.storage_capacity = 100000
	depot.energy = 5000; depot.iron = 2000
	# Working together: the same stocked Barracks site, one builder and then two.
	var times: Array[float] = []
	var energies: Array[int] = []
	for count in [1,2]:
		var plan := plan_near(&"barracks",14.0)
		if not check(plan != null,"No Barracks site"): return
		plan.receive(&"iron",plan.needed(&"iron"))
		var workers: Array = []
		for i in range(count): workers.append(worker_at(beside(plan,2+i*3)))
		await process_frame
		for worker in workers: worker.command_construct(plan)
		var energy_before: int = depot.energy
		var taken := run_until(workers,600.0,func(): return plan.finished)
		if not check(taken > 0,"%d builder(s) never finished the Barracks: %s" % [count,plan.state]): return
		times.append(taken)
		energies.append(energy_before-depot.energy)
		for worker in workers: worker.queue_free()
		await process_frame
	print("BUILDER_FETCH Barracks: %.1f s with one builder, %.1f s with two; %d energy each time" % [times[0],times[1],energies[0]])
	if not check(times[1] <= times[0]*0.6,"Two builders should build about twice as fast: %.1f s alone, %.1f s together" % [times[0],times[1]]): return
	# Two builders pay the Barracks' energy price once, as one does (0 since Phase 2's pure-material buildings).
	var price: int = load("res://assets/buildings/barracks.tres").energy_cost
	if not check(energies[0] == price and energies[1] == price,"Building together should cost the Barracks' %d energy, as alone: %d alone, %d together" % [price,energies[0],energies[1]]): return
	# Fetching: an empty Generator site, a crate of iron 8 m off it, and a Depot full of iron.
	var plan := plan_near(&"generator",16.0)
	if not check(plan != null,"No Generator site"): return
	var need: int = plan.needed(&"iron")
	var rect: Rect2i = plan.footprint()
	var crate_cell := Vector2i(rect.position.x-8,rect.position.y+rect.size.y/2)
	var crate: Node3D = CrateYard.spawn(self,crate_cell,&"iron",15,"player")
	if not check(crate.remaining == 15 and need > 15,"The crate should hold less than the site needs: %d" % need): return
	var worker := worker_at(beside(plan,1))
	await process_frame
	var depot_iron: int = depot.iron
	worker.command_construct(plan)
	var to_crate := run_until([worker],5.0,func(): return worker.state.begins_with("Fetching"))
	if not check(to_crate > 0 and worker._fetch_from == crate,"The builder should go to the nearby crate first: '%s'" % worker.state): return
	var spent := run_until([worker],120.0,func(): return not is_instance_valid(crate) or crate.is_queued_for_deletion())
	if not check(spent > 0 and depot.iron == depot_iron,"The crate should be used up before the Depot's iron: crate %s, Depot %d → %d" % [is_instance_valid(crate),depot_iron,depot.iron]): return
	var built := run_until([worker],300.0,func(): return plan.finished)
	if not check(built > 0,"The builder should fetch the rest from the Depot and finish: '%s', %s" % [worker.state,plan.state]): return
	if not check(depot_iron-depot.iron == need-15,"The Depot should give only what the crate didn't: %d of %d" % [depot_iron-depot.iron,need-15]): return
	worker.queue_free()
	# Two builders on an empty site: only what it lacks, and no stall alert on the way.
	plan = plan_near(&"generator",16.0)
	if not check(plan != null,"No second Generator site"): return
	need = plan.needed(&"iron")
	var pair: Array = [worker_at(beside(plan,1)),worker_at(beside(plan,4))]
	await process_frame
	depot_iron = depot.iron
	for each in pair: each.command_construct(plan)
	var stalled := [false]
	built = run_until(pair,300.0,func(): return plan.finished,func(): if plan.stall_told: stalled[0] = true)
	if not check(built > 0,"Two builders should fetch and finish: %s" % plan.state): return
	if not check(depot_iron-depot.iron == need,"Two builders should bring only what the site lacks: %d of %d" % [depot_iron-depot.iron,need]): return
	if not check(not stalled[0],"No stall alert while iron is on its way"): return
	if not check(pair.all(func(each): return each.cargo == 0),"Neither builder should be left carrying iron"): return
	print("BUILDER_FETCH_TEST_PASSED")
	quit(0)
