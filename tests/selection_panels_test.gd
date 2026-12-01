extends SceneTree
# UI phase B: structured selection panels for units, vehicles, Depots, production, generators and mines.
var game: Node3D
var hud: CanvasLayer
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
func fixture(path: String) -> void:
	if is_instance_valid(game): game.free()
	game = load(path).instantiate()
	root.add_child(game); await process_frame
	game.set_process(false)
	hud = game.get_node("Interface"); hud.set_process(false)
	for group in ["units","depots"]:
		for node in get_nodes_in_group(group): node.set_process(false)
func select(unit: Node3D, building: Node3D = null) -> void:
	game.selected_building = building
	for node in get_nodes_in_group("units"): node.set_selected(node == unit)
	hud._process(0)
func spawn(path: String, offset: Vector3) -> Node3D:
	var unit = load(path).instantiate()
	unit.position = game.depot.global_position+offset
	game.get_node("Entities/Units").add_child(unit)
	unit.set_process(false)
	return unit
func shown(path: String) -> bool:
	return (hud.context.get_node(path) if hud.context.has_node(path) else hud.info.get_node(path)).visible
func stat(key: String) -> String:
	var grid = hud.context.get_node("Stats")
	for i in range(1,7):
		if grid.get_node("K%d" % i).visible and grid.get_node("K%d" % i).text == key: return grid.get_node("V%d" % i).text
	return ""
func run() -> void:
	root.size = Vector2i(1280,900)
	await fixture("res://scenes/maps/resource_skirmish.tscn")
	var depot = game.depot
	var info = hud.info
	# Depot: icon, state line, storage split by resource, production only while queued.
	depot.stockpile.set_amount(&"coal",100)
	select(null,depot)
	if not check(info.get_node("Head/Icon").texture != null and "territory" in info.get_node("Head/Text/State").text,"Depot header wrong"): return
	# Your Depot's storage shows in the top-right panel (docs/DEPOT_PANELS.md).
	var storage = hud.storage_panel.get_node("Storage")
	if not check(not shown("Storage") and hud.storage_panel.visible and storage.get_node("Head/Label").text == "%s storage" % depot.name and storage.get_node("Head/Value").text == "%s / %s" % [hud.grouped(depot.stockpile.total()),hud.grouped(depot.stockpile.capacity)],"Depot storage header wrong"): return
	var segments = storage.get_node("Track/Segments")
	if not check(segments.get_node("Coal").visible and is_equal_approx(segments.get_node("Coal").size_flags_stretch_ratio,100) and not segments.get_node("Wood").visible and storage.get_node("Legend/Coal/Amount").text == "100","Storage segments or legend wrong"): return
	if not check(not shown("Production"),"Production shown with an empty queue"): return
	depot.energy = 1000; depot.iron = 1000
	if not check(depot.request_cargo() and depot.request_cargo(),"Cargo production refused"): return
	depot.progress = depot.print_seconds*0.5
	hud._process(0)
	if not check(shown("Production") and hud.context.get_node("Production/Head/Label").text == "Producing · Cargo vehicle" and "s left" in hud.context.get_node("Production/Head/Value").text and hud.queue_strip.slots.size() == 2 and is_equal_approx(hud.context.get_node("Production/Bar").value,0.5),"Depot production section wrong"): return
	depot.queue = 0; depot.pending.clear(); depot.progress = 0
	# Infantry: cargo bar with value, plain stats, notes keep the nearest Depot.
	var worker = game.get_node("Entities/Units/Infantry")
	worker.cargo = 4; worker.cargo_kind = &"iron"
	select(worker)
	if not check(hud.bars.get_node("CargoValue").text == "4 / 10 iron" and stat("Range") == "15.0" and stat("Cost") != "" and "Nearest Depot" in info.get_node("Details").text,"Infantry panel wrong"): return
	if not check(not shown("Storage") and hud.context.get_node("Stats").visible,"Infantry shows storage or lacks stats"): return
	worker.cargo = 0
	# Tank: fuel value, stats incl. heavy-target pairs, abilities line, unboxed.
	var tank = spawn("res://scenes/gameplay/tank.tscn",Vector3(14,0,14))
	tank.fuel = 10
	select(tank)
	if not check(hud.bars.get_node("FuelValue").text == "10 / 60" and hud.bars.get_node("FuelLabel").text == "Fuel" and stat("Damage") == "36 / 3.0s" and stat("Vs armour") == "50 / 3.0s","Tank bars or stats wrong"): return
	if not check(shown("Abilities") and "Fires while moving" in hud.context.get_node("Abilities").text and "LOW FUEL" in info.get_node("Details").text,"Tank abilities or fuel note wrong"): return
	for i in range(1,7):
		var value: Label = hud.context.get_node("Stats/V%d" % i)
		if not check(not value.has_theme_stylebox_override("normal"),"Stat values must not be boxed"): return
	# The splash is on the abilities line, so a Tank's six rows keep its Cost (it used to be cut off).
	var tank_line: String = hud.context.get_node("Abilities").text
	if not check(stat("Splash") == "" and "3 m splash at half damage" in tank_line and stat("Cost") == "%d E · %d I" % [tank.energy_cost,tank.iron_cost],"The Tank's card should show its splash on the abilities line and keep its Cost: %s / %s" % [tank_line,stat("Cost")]): return
	# Upgrades (docs/UPGRADES.md): the card shows the damage as it hits now, and names the lines researched.
	Research.complete(game,"player",&"vehicle_weapons_1")
	for n in [1,2]: Research.complete(game,"player",Upgrades.research_id(Upgrades.VEHICLE_ARMOUR,n))
	select(tank)
	tank_line = hud.context.get_node("Abilities").text
	if not check(stat("Damage") == "38 / 3.0s" and stat("Vs armour") == "55 / 3.0s","Vehicle Weapons I should show on the Tank's damage: %s, %s" % [stat("Damage"),stat("Vs armour")]): return
	if not check("Vehicle Weapons I" in tank_line and "Vehicle Armour II (−2 a hit)" in tank_line and "Roof gun 3 /" in tank_line,"The Tank's card should name its upgrades: %s" % tank_line): return
	# Knights units: Coal and housing are part of the price, worded as the Build tile words it.
	var dragon = spawn("res://scenes/gameplay/azure_dragon.tscn",Vector3(20,0,-14))
	select(dragon)
	if not check(stat("Cost") == "160 F · 60 I · 25 C · 4 housing","The Azure Dragon's Cost should show its Coal and housing: %s" % stat("Cost")): return
	var marine = spawn("res://scenes/gameplay/round_table_marine.tscn",Vector3(24,0,-14))
	select(marine)
	if not check(stat("Cost") == "65 F · 25 I · 2 housing" and stat("Vs armour") == "3 / 0.5s" and not "splash" in hud.context.get_node("Abilities").text,"A Marine's card should show its Cost and no splash: %s" % stat("Cost")): return
	if not check(hud.price_text(100,50) == "100 E · 50 I" and hud.price_text(0,25,65,0,0,&"round_table_marine") == stat("Cost"),"The card and the Build tiles should word a price alike"): return
	for unit in [dragon,marine]: unit.free()
	# Cargo vehicle: storage titled Cargo, separate tank fuel, route line while routed.
	var truck = spawn("res://scenes/gameplay/cargo_vehicle.tscn",Vector3(-14,0,10))
	truck.carried_coal = 30; truck.carried_energy = 10
	select(truck)
	if not check(shown("Storage") and hud.info.get_node("Storage/Head/Label").text == "Cargo · 0/4 crates" and hud.info.get_node("Storage/Head/Value").text == "40 / 100" and not hud.bars.get_node("Cargo").visible,"Cargo vehicle storage wrong"): return
	if not check(hud.bars.get_node("FuelLabel").text == "Tank fuel" and hud.bars.get_node("Fuel").visible,"Cargo vehicle tank fuel not separate"): return
	var outpost = load("res://scenes/gameplay/depot.tscn").instantiate()
	outpost.name = "PanelOutpost"; outpost.team = "player"
	outpost.position = depot.global_position+Vector3(60,0,0)
	game.get_node("Entities/Buildings").add_child(outpost); outpost.set_process(false)
	if not check(truck.start_supply_route(depot,outpost,10,0,true),"Route assignment failed"): return
	hud._process(0)
	if not check(shown("Route") and hud.context.get_node("Route/From").text == "Depot" and hud.context.get_node("Route/To").text == "PanelOutpost" and "repeating" in info.get_node("Head/Text/State").text,"Cargo route line wrong"): return
	truck.cancel_supply_route()
	# Generator, mine and production building get their own sections.
	var generator = get_first_node_in_group("energy_generators")
	if generator != null:
		select(null,generator)
		if not check(stat("Output") != "" and stat("Mode") != "","Generator stats missing"): return
	var mine = get_first_node_in_group("mines")
	if mine != null:
		select(null,mine)
		if not check(shown("Production") and hud.context.get_node("Production/Head/Label").text == "Iron reserves","Mine reserves missing"): return
	var factory = load("res://scenes/gameplay/tank_factory.tscn").instantiate()
	factory.team = "player"
	factory.position = depot.global_position+Vector3(-30,0,-30)
	game.get_node("Entities/Buildings").add_child(factory); factory.set_process(false)
	select(null,factory)
	if not check("Production pays from" in hud.hint_text and not "unspecified" in hud.hint_text,"A production building's hint should say who pays, with no leftover note: %s" % hud.hint_text): return
	# Train: no fuel bar, it runs on Depot energy.
	await fixture("res://scenes/maps/rail_exercise.tscn")
	game.vehicle_fuel_required = true
	var train = game.get_node("Entities/Units/Train")
	select(train)
	if not check(not hud.bars.get_node("Fuel").visible and not hud.info.get_node("Warning").visible,"Train should show no fuel bar or fuel warning"): return
	print("SELECTION_PANELS_TEST_PASSED")
	quit(0)
