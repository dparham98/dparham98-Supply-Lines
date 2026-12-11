extends SceneTree
# Headless (item 4 of the Round 3 handoff; docs/ROUND3_CYBORG_ECONOMY.md):
# - Cyborg prices: units and buildings shifted toward iron; the Generator is 0 E / 40 I.
# - Production power goes to 3x; 2x prints in half the time for 135% of the base energy.
# - A Depot has no raw-material ceiling since 2026-12-01: workers' Iron and Wood drop off past 1,400, until its
#   storage is full.
# - Two Lakes' mine sites hold their tier's reserve.
# - The Hydro Dam is planned only across a dam channel (snapped onto it), is refused on land, is built by a Deforester
#   from the bank with the iron on its water footprint, and banks 12 E every 3 s into its covering Depot while it has
#   room. The Build page offers it only on a map with channels.
#   Its Depot's banking rate (and the Depot panel's E/s) counts it with the Depot's Generators while it banks there.
# - The AI plans a dam across a channel one of its Depots covers, and keeps a Drone behind its front Tank.
var game: Node3D
var network: Node
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
func open(path: String) -> void:
	if is_instance_valid(game):
		game.queue_free()
		await process_frame
	game = load(path).instantiate()
	root.add_child(game)
	for frame in range(3): await process_frame
	network = game.get_node("DepotNetwork")
	game.set_process(false)
	game.get_node("Interface").set_process(false)
	var ai = game.get_node_or_null("EnemyPlayer")
	if ai != null: ai.set_process(false)
	for group in ["units","depots","production_buildings","farms","houses","energy_generators","hydro_dams","mines","fog_of_war"]:
		for node in get_nodes_in_group(group): node.set_process(false)
func spawn(id: String, point: Vector3, team := "player") -> Node3D:
	var unit = load("res://scenes/gameplay/"+id+".tscn").instantiate()
	unit.team = team
	game.get_node("Entities/Units").add_child(unit)
	unit.set_process(false)
	unit._stop_route()
	for cell in unit._claimed.duplicate(): unit._release(cell)
	place(unit,game.ground.nearest_actor_cell(game.ground.get_tile_at_position(point),unit.mobility_layer(),unit._owner_key()))
	unit._attack_enabled = false
	return unit
func place(unit: Node3D, cell: Vector2i) -> void:
	for claimed in unit._claimed.duplicate(): unit._release(claimed)
	unit.grid_position = cell
	unit.global_position = game.ground.tile_to_world(cell)
	unit._claim(cell)
func step(nodes: Array, seconds: float, until := Callable()) -> float:
	var frames := ceili(seconds*60)
	for i in range(frames):
		for node in nodes:
			if is_instance_valid(node) and node.is_inside_tree(): node._process(1.0/60)
		if until.is_valid() and until.call(): return (i+1)/60.0
	return seconds
## A plan finished at once from its materials, as the playtest tools do.
func stand(kind: StringName, point: Vector3, team := "player") -> Node3D:
	var plan = network.queue_plan(point,kind,null,false,false,team)
	if plan == null: return null
	var building = network.finish_plan(plan)
	plan.queue_free()
	return building
## A Depot for `team` somewhere within `reach` of `point` on open ground.
func depot_near(point: Vector3, reach: float, team := "player") -> Node3D:
	for r in range(0,int(reach),2):
		for i in range(16):
			var at := point+Vector3(cos(i*TAU/16),0,sin(i*TAU/16))*r
			var depot := stand(&"depot",at,team)
			if depot != null: return depot
	return null
func run() -> void:
	if not await prices(): return
	if not await ceiling(): return
	if not await reserves(): return
	if not await dam(): return
	if not await ai(): return
	print("CYBORG_IRON_AND_DAM_TEST_PASSED")
	quit()
func prices() -> bool:
	var units := {"infantry":[90,25],"scout":[35,10],"grenadier":[75,20],"motorcycle":[60,25],"drone":[50,15],"tank":[140,55],"ubermech":[240,100]}
	for id in units:
		var stats: UnitStats = load("res://assets/units/%s.tres" % id)
		if not check(stats.energy_cost == units[id][0] and stats.iron_cost == units[id][1],"%s costs %d E / %d I, not %d / %d" % [id,stats.energy_cost,stats.iron_cost,units[id][0],units[id][1]]): return false
	var buildings := {"barracks":[0,100],"tank_factory":[0,175],"foundry":[0,150]}
	for id in buildings:
		var stats = load("res://assets/buildings/%s.tres" % id)
		if not check(stats.energy_cost == buildings[id][0] and stats.iron_cost == buildings[id][1],"%s costs %d E / %d I" % [id,stats.energy_cost,stats.iron_cost]): return false
	var supply: SupplyRules = load("res://assets/economy/supply_rules.tres")
	if not check(supply.generator_energy_cost == 0 and supply.generator_iron_cost == 40,"The Generator should cost 0 E / 40 I"): return false
	for id in ["barracks","tank_factory"]:
		var stats: ProductionBuildingStats = load("res://assets/buildings/%s.tres" % id)
		if not check(stats.max_power == 3.0 and is_equal_approx(stats.extra_power_energy_scale,0.35),"%s: power to 3x, +35%% energy a step" % id): return false
	await open("res://scenes/maps/resource_skirmish.tscn")
	var barracks := stand(&"barracks",game.depot.global_position+Vector3(-30,0,-50))
	if not check(barracks != null,"No Barracks"): return false
	var infantry: PackedScene = load("res://scenes/gameplay/infantry.tscn")
	barracks.set_power(2.0)
	if not check(is_equal_approx(barracks.seconds_at_power(infantry),5.0) and barracks.energy_at_power(infantry) == 122,"At 2x Infantry should take 5 s (half) for 122 E (135%% of 90): %.2f s, %d E" % [barracks.seconds_at_power(infantry),barracks.energy_at_power(infantry)]): return false
	barracks.set_power(3.0)
	if not check(barracks.power == 3.0 and barracks.energy_at_power(infantry) == 153,"At 3x Infantry should cost 153 E (170%%)"): return false
	return true
## A Depot has no raw-material ceiling since the play-test of 2026-12-01 (docs/ROUND3_CYBORG_ECONOMY.md): Iron, Wood
## and Coal drop off until its storage is full.
func ceiling() -> bool:
	await open("res://scenes/maps/resource_skirmish.tscn")
	var depot = game.depot
	if not check(not "raw_material_ceiling" in depot.rules and depot.raw_ceiling() == 0,"A Depot should have no raw-material ceiling"): return false
	depot.energy = 0; depot.iron = 1000; depot.wood = 300; depot.coal = 100
	if not check(not depot.raw_ceiling_reached() and not depot.holds_dropoff(&"iron") and not depot.holds_dropoff(&"wood"),"1,400 of Iron, Wood and Coal should hold nothing back"): return false
	var worker := spawn("infantry",depot.global_position+Vector3(0,0,10))
	worker.cargo = 10; worker.cargo_kind = &"iron"
	worker.command_return(depot)
	step([worker],20.0,func(): return worker.cargo == 0)
	if not check(worker.cargo == 0 and depot.iron == 1010,"Iron should drop off past 1,400: %s, %d carried, %d iron" % [worker.state,worker.cargo,depot.iron]): return false
	worker.cargo = 10; worker.cargo_kind = &"wood"
	worker.command_return(depot)
	step([worker],5.0,func(): return worker.cargo == 0)
	if not check(worker.cargo == 0 and depot.wood == 310,"Wood should drop off too (%d wood)" % depot.wood): return false
	# Only a full store stops it: the worker keeps what doesn't fit.
	depot.iron = depot.stockpile.capacity-depot.wood-depot.coal-5
	worker.cargo = 10; worker.cargo_kind = &"iron"
	worker.command_return(depot)
	step([worker],5.0,func(): return worker.cargo < 10)
	if not check(worker.cargo == 5 and depot.stockpile.space() == 0,"A full Depot should take only what fits: %d carried, %d space" % [worker.cargo,depot.stockpile.space()]): return false
	return true
func reserves() -> bool:
	await open("res://scenes/maps/lakes_skirmish.tscn")
	var ground = game.ground
	for case in [["IronMine",2250],["Mine01",3500],["Mine05",5000],["Mine09",5000],["Mine11",8000]]:
		var mine = game.get_node("Entities/Buildings/"+case[0])
		var iron := 0
		for cell in mine.cells: iron += ground.iron_amount(cell)
		if not check(mine.site_reserve == case[1] and iron == case[1],"%s should hold %d iron: %d" % [case[0],case[1],iron]): return false
	return true
func dam() -> bool:
	await open("res://scenes/maps/lakes_skirmish.tscn")
	var ground = game.ground
	var hud = game.get_node("Interface")
	var spec: Dictionary = network.plan_spec(&"hydro_dam")
	if not check(spec.size == Vector2i(4,4) and spec.energy == 0 and spec.iron == 110,"A Shoreline Hydro-Turbine is 4 x 4 for 0 E / 110 I"): return false
	hud.refresh_global_menu()
	if not check(hud.build_menu.get_node("Actions/HydroDam").visible,"The Build page offers the Hydro-Turbine on Two Lakes"): return false
	# Find a valid shoreline cell on South Lake's North Beach (e.g. near 250, 300) and place a Depot covering it.
	var shore_cell := Vector2i(-1,-1)
	for z in range(290,308):
		for x in range(220,280):
			if network.HYDRO_DAM_SCRIPT.shore_valid(ground,Vector2i(x,z),Vector2i(4,4),4.0):
				shore_cell = Vector2i(x,z); break
		if shore_cell.x >= 0: break
	if not check(shore_cell.x >= 0,"Two Lakes V2 should have valid open shoreline for a Hydro-Turbine"): return false
	var centre: Vector3 = ground.tile_to_world(shore_cell+Vector2i(2,2))
	var depot := depot_near(centre+Vector3(0,0,-14),12)
	if not check(depot != null and SupplySource.covers(depot,centre,"player"),"No Depot covers the shoreline"): return false
	# Refused far inland (away from water).
	if not check(network.queue_plan(game.depot.global_position+Vector3(12,0,0),&"hydro_dam",null,false,false) == null,"A Hydro-Turbine should be refused far inland"): return false
	var plan = network.queue_plan(centre,&"hydro_dam",null,false,false)
	if not check(plan != null and plan.spec.size == Vector2i(4,4),"A Shoreline Hydro-Turbine should plan cleanly on open shore"): return false
	# 30 m minimum flow-spacing blocks a second turbine nearby.
	if not check(network.queue_plan(centre+Vector3(10,0,0),&"hydro_dam",null,false,false) == null,"A second turbine within 30 m should be refused"): return false
	var builder := spawn("infantry",centre+Vector3(0,0,-5))
	plan.receive(&"iron",70)
	builder.cargo = 40; builder.cargo_kind = &"iron"
	builder.command_construct(plan)
	var seconds := step([builder,plan],120.0,func(): return not is_instance_valid(plan) or plan.finished)
	var dams := get_nodes_in_group("hydro_dams")
	if not check(dams.size() == 1,"The Deforester should build the turbine (%s after %.0f s)" % [builder.state,seconds]): return false
	var dam = dams[0]
	if not check(dam.team == "player" and dam.cells.size() == 16 and builder.cargo == 0,"The turbine stands on its 16 shore cells"): return false
	if not check(dam.assigned_depot == depot and dam.source_valid(),"The turbine banks into the Depot that covers it"): return false
	# 12 E every 1.0 s.
	dam.set_process(false)
	depot.energy = 0; depot.iron = 0; depot.wood = 0; depot.coal = 0
	dam.beat_elapsed = 0.0
	step([dam],0.9)
	if not check(depot.energy == 0,"Nothing before the beat ends"): return false
	step([dam],0.2)
	if not check(depot.energy == 12 and is_equal_approx(dam.output_rate(),12.0),"12 E at the end of the beat, 12 E/s (%d)" % depot.energy): return false
	# The Depot's banking rate counts the Dam with its Generators (docs/DEPOT_PANELS.md).
	var generators_rate := 0.0
	for generator in depot.assigned_generators(): generators_rate += generator.output_rate()
	if not check(dam in depot.energy_sources() and is_equal_approx(depot.generation_rate(),generators_rate+12.0),"The Depot's rate should count the Dam: %.1f" % depot.generation_rate()): return false
	game.selected_building = depot
	hud._process(0)
	var banking: String = hud.depot_panel.get_node("Body/Banking/Value").text
	if not check(banking == "+%.1f E/s" % depot.generation_rate() and banking != "No Generators","The Depot panel should read the Dam's energy: "+banking): return false
	step([dam],2.0)
	if not check(depot.energy == 36,"Two beats more: 36 E (%d)" % depot.energy): return false
	# No friendly Depot covering it: charges onboard 500 E capacitor instead of pausing.
	depot.team = "enemy"
	var before: int = depot.energy
	step([dam],2.2)
	if not check(depot.energy == before and dam.capacitor >= 24,"Without a friendly Depot it charges its onboard capacitor (%d E)" % dam.capacitor): return false
	if not check(not dam in depot.energy_sources(),"A Dam charging its own capacitor is not banking into the Depot"): return false
	depot.team = "player"
	step([dam],1.2)
	if not check(depot.energy > before + 24 and dam.capacitor == 0,"Once a friendly Depot covers it again, capacitor flushes into the Depot"): return false
	return true
func ai() -> bool:
	await open("res://scenes/maps/lakes_skirmish.tscn")
	var ground = game.ground
	var ai = game.get_node("EnemyPlayer")
	ai.build_step = 0
	if not check(ai.dam_site() == null,"The AI's start Depot covers no cleared shoreline yet"): return false
	var depot := depot_near(ground.tile_to_world(Vector2i(260,288)),12,"enemy")
	if not check(depot != null,"No enemy Depot near South Lake beach"): return false
	var site = ai.dam_site()
	if not check(site != null,"The AI should find an open shoreline site its Depot covers"): return false
	if not check(ai.next_building() == ai.build_order[0],"Before dam_after_step the order comes first"): return false
	ai.build_step = ai.dam_after_step
	if not check(ai.next_building() == &"hydro_dam","Then a turbine comes next"): return false
	if not check(stand(&"hydro_dam",site,"enemy") != null,"AI turbine should stand on the chosen shore site"): return false
	# The Drone escort: behind the front Tank, never ahead of it nor more than 10 m behind.
	var home: Vector3 = game.get_node("Entities/Buildings/EnemyDepot").global_position
	var tank_a := spawn("tank",home+Vector3(-20,0,10),"enemy")
	var tank_b := spawn("tank",home+Vector3(-32,0,10),"enemy")
	var drone := spawn("drone",home+Vector3(0,0,10),"enemy")
	var threat := Node3D.new()
	game.add_child(threat)
	threat.global_position = home+Vector3(-150,0,10)
	ai.army = [tank_a,tank_b,drone] as Array[Node3D]
	ai.wave = [] as Array[Node3D]
	var front: Node3D = ai.tank_front([tank_a,tank_b] as Array[Node3D],threat.global_position)
	var heading: Vector3 = ai.escort_heading([tank_a,tank_b] as Array[Node3D],threat.global_position)
	var further: Node3D = tank_a if tank_a.global_position.dot(heading) > tank_b.global_position.dot(heading) else tank_b
	if not check(front == further,"The front Tank is the one furthest toward the threat"): return false
	ai._escort_drones(null,threat)
	var behind: float = (front.global_position-drone.move_goal).dot(heading)
	if not check(drone.order == "move" and behind >= 0.0 and behind <= ai.drone_behind_front and ai._flat_distance(drone.move_goal,front.global_position) <= ai.drone_behind_front,"A Drone behind the Tanks' rear should come up behind the front Tank (%.1f m behind)" % behind): return false
	# One in place stays put.
	place(drone,ground.get_tile_at_position(drone.move_goal))
	drone.order = "idle"
	ai._escort_drones(null,threat)
	if not check(drone.order == "idle","A Drone already behind the front Tank stays"): return false
	# One ahead of the front drops back.
	place(drone,ground.get_tile_at_position(front.global_position+heading*12.0))
	ai._escort_drones(null,threat)
	behind = (front.global_position-drone.move_goal).dot(heading)
	if not check(drone.order == "move" and behind >= 0.0 and behind <= ai.drone_behind_front,"A Drone ahead of the Tanks should drop back behind the front one"): return false
	threat.queue_free()
	return true
