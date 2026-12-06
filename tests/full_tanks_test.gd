extends SceneTree
# Headless: on the balanced map, where new vehicles get no free tank, a vehicle's price takes a full tank of coal and
# it starts full (asked for on 2026-12-06, docs/FUEL_BATCH.md): a Depot truck and a Cargo vehicle printed at the
# Depot, and a Tank from a Tank factory, whose tile shows the coal. Short of that coal the order is refused. The
# authored starter Cargo truck starts full, and so does a vehicle spawned from the playtest panel, for nothing. On
# First Contact, where tanks are free while testing, a vehicle costs no coal.
var game: Node3D
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
func new_units(before: Array) -> Array:
	return get_nodes_in_group("units").filter(func(unit): return not before.has(unit))
func full(unit: Node3D) -> bool:
	return unit.fuel_active() and is_equal_approx(unit.fuel,unit.fuel_rules.reserve_capacity)
func run() -> void:
	game = load("res://scenes/maps/balanced_skirmish.tscn").instantiate()
	root.add_child(game)
	await process_frame
	await process_frame
	game.set_process(false)
	for node in get_nodes_in_group("units"): node.set_process(false)
	var depot: Node3D = game.depot
	var starter: Array = get_nodes_in_group("units").filter(func(unit): return unit.get("is_cargo_vehicle") == true and unit.team == "player")
	if not check(starter.size() == 1 and full(starter[0]),"The authored starter Cargo truck should start full"): return
	# Printed at the Depot: a truck's and a Cargo vehicle's 30-coal tanks are part of their price; a train has none.
	if not check(depot.job_cost("truck").get(&"coal",0) == 30 and depot.job_cost("cargo").get(&"coal",0) == 30 and not depot.job_cost("train").has(&"coal"),"Depot vehicles should cost their tank's coal: %s, %s, %s" % [depot.job_cost("truck"),depot.job_cost("cargo"),depot.job_cost("train")]): return
	# Room in storage for the coal set below.
	depot.coal = 0
	depot.energy = 800
	depot.iron = 500
	if not check(not depot.request_cargo() and depot.queue == 0,"Without coal for its tank a Cargo vehicle should be refused"): return
	depot.coal = 60
	var before: Array = get_nodes_in_group("units")
	if not check(depot.request_truck() and depot.request_cargo() and depot.coal == 30,"The Depot should take a truck and a cargo order, paying the truck's tank at once: coal %d" % depot.coal): return
	for frame in range(60*30):
		depot._process(1.0/60)
		if new_units(before).size() >= 2: break
	var made: Array = new_units(before)
	if not check(made.size() == 2,"The Depot should have printed two vehicles, printed %d" % made.size()): return
	for unit in made:
		if not check(full(unit),"%s should start with a full tank, has %.1f" % [unit.name,unit.fuel]): return
	if not check(depot.coal == 0,"Both tanks should have been paid from the Depot's 60 coal, %d left" % depot.coal): return
	# A paid job taken back returns its tank's coal with the rest.
	depot.coal = 30
	if not check(depot.request_cargo() and depot.coal == 0 and depot.head_paid,"A third Cargo vehicle should be paid at once"): return
	depot._drop_current()
	if not check(depot.coal == 30 and depot.queue == 0,"Dropping the paid job should give its coal back: %d" % depot.coal): return
	# Built at a Tank factory.
	var network = game.get_node("DepotNetwork")
	var spec: Dictionary = network.plan_spec(&"tank_factory")
	var point := Vector3.INF
	for radius in range(12,34,2):
		for offset in [Vector3(radius,0,0),Vector3(-radius,0,0),Vector3(0,0,radius),Vector3(0,0,-radius)]:
			var start: Vector2i = network.footprint_start(depot.global_position+offset,spec.size)
			if point == Vector3.INF and network.plan_terrain_valid(start,spec.size,&"tank_factory") and not network.plan_overlaps(start,spec.size) and network.can_place_size(depot.global_position+offset,depot,spec.size): point = depot.global_position+offset
	if not check(point != Vector3.INF,"No site for a Tank factory"): return
	var plan = network.queue_plan(point,&"tank_factory",depot)
	if not check(plan != null,"The Tank factory plan was refused"): return
	plan.set_process(false)
	depot.iron = 500
	var factory = plan.complete_from_stock()
	if not check(factory != null,"The Tank factory was not built"): return
	await process_frame
	factory.set_process(false)
	var tank_scene: PackedScene = load("res://scenes/gameplay/tank.tscn")
	var stats = factory.unit_stats_for(tank_scene)
	if not check(factory.price_of(tank_scene).get(&"coal",0) == stats.coal_cost+60,"A Tank should cost its 60-coal tank on top: %s" % factory.price_of(tank_scene)): return
	# Its tile shows the coal.
	var hud = game.get_node("Interface")
	hud.set_process(false)
	for unit in get_nodes_in_group("units"): unit.set_selected(false)
	game.selected_building = factory
	depot.iron = 500
	depot.coal = 0
	hud._process(0)
	var tile: Dictionary = hud.tile_costs.get(hud.production_button_id(&"tank"),{})
	var coal_part: Array = tile.get("parts",[]).filter(func(part): return part[0] == &"coal")
	if not check(coal_part.size() == 1 and coal_part[0][1] == stats.coal_cost+60 and coal_part[0][2],"The Tank tile should show 60 coal, short: %s" % [tile]): return
	if not check(not factory.request_unit(&"tank") and factory.queue == 0,"Without coal for its tank a Tank should be refused"): return
	depot.coal = stats.coal_cost+60
	before = get_nodes_in_group("units")
	if not check(factory.request_unit(&"tank") and depot.coal == 0,"The factory should take a Tank order and its tank's coal"): return
	for frame in range(60*60):
		factory._process(1.0/60)
		if not new_units(before).is_empty(): break
	made = new_units(before)
	if not check(made.size() == 1 and full(made[0]),"The factory Tank should start with a full tank"): return
	# Spawned from the playtest panel: full, and free.
	var panel = game.get_node("Interface/PlaytestPanel")
	var index := -1
	for i in range(panel.spawn_scenes.size()):
		if panel.spawn_scenes[i].resource_path.ends_with("tank.tscn"): index = i
	if not check(index >= 0,"The playtest panel should offer a Tank"): return
	panel.get_node("Body/Spawn/Unit").select(index)
	var spawned: Node3D = panel.spawn_at(depot.global_position+Vector3(30,0,30))
	if not check(spawned != null and full(spawned) and depot.coal == 0,"A playtest Tank should start full for nothing"): return
	# First Contact gives free full tanks while testing: no coal on the price.
	game.free()
	await process_frame
	game = load("res://scenes/maps/resource_skirmish.tscn").instantiate()
	root.add_child(game)
	await process_frame
	game.set_process(false)
	if not check(game.vehicle_fuel_required and FuelRules.full_tanks_for(game) and FuelRules.tank_coal(game,tank_scene) == 0 and not game.depot.job_cost("cargo").has(&"coal"),"First Contact should charge no coal for tanks"): return
	print("FULL_TANKS_TEST_PASSED")
	quit()
