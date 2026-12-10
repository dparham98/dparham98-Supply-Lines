extends SceneTree
# Headless (docs/KNIGHTS_ECONOMY.md): the Knights' economy. A Farm with one Forester yields 80 to 90 Food a minute
# into the Keep, and refuses a second worker; a Farm is a 10 x 10 field any unit walks over and nothing is built on,
# and yields nothing while an enemy ground unit stands on it; its Forester is its Farmer for good, and takes only an
# empty Farm when hers is lost; a House is 4 x 4; a Farm must stand in a Keep's range; a House adds housing only inside
# a Keep's range; training waits when housing is full; a Knights plan in a Keep's range builds from the Keep's
# stock with nothing carried; the Keep trains for the enemy side too; the start and the training times.
var game: Node3D
var network: Node
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
func place(node: Node3D, point: Vector3) -> void:
	for cell in node._claimed.duplicate(): node._release(cell)
	node._stop_route()
	node.grid_position = game.ground.nearest_actor_cell(game.ground.get_tile_at_position(point),node.mobility_layer(),node._owner_key())
	node.global_position = game.ground.tile_to_world(node.grid_position)
	node._claim(node.grid_position)
func step(nodes: Array, seconds: float) -> void:
	for i in range(ceili(seconds*30)):
		for node in nodes:
			if is_instance_valid(node): node._process(1.0/30)
## A plan finished at once from its materials, as the playtest tools do, standing on open ground at `point`.
func stand(kind: StringName, point: Vector3, team := "player") -> Node3D:
	var plan = network.queue_plan(point,kind,null,false,false,team)
	if plan == null: return null
	var building = network.finish_plan(plan)
	plan.queue_free()
	return building
func building_art(hud: CanvasLayer, id: String) -> bool:
	var card := hud.build_menu.get_node("Actions/" + id.capitalize()) as Button
	var icon := hud.info.get_node("Head/Icon") as TextureRect
	var portrait := hud.get_node("Bottom/Body/Row/Ornament/Portrait") as TextureRect
	if not check(card.icon != null and card.icon.resource_path == hud.card_folder + "sl_build_%s.png" % id, id + " should have its own Build card: %s" % card.icon.resource_path): return false
	if not check(icon.texture != null and icon.texture.resource_path == "res://assets/ui/renders/%s.png" % id, id + " should have its own selection icon"): return false
	return check(portrait.visible and portrait.texture != null and portrait.texture.resource_path == "res://assets/ui/portraits/%s.png" % id,
			id + " should have its own selection portrait")

## Check the visible outfit on this instance; touching the shared imported scene would change both workers (PR #136).
func wears(model: Node3D, visible_parts: Array) -> bool:
	for part in ["Kerchief", "Sunhat", "WoodcuttingAxe", "FarmingTool", "MaterialLoad", "FoodBasket", "BuildingHammer"]:
		var item := model.find_child(part, true, false) as MeshInstance3D
		if not check(item != null and item.is_visible_in_tree() == visible_parts.has(part),
				"Unexpected %s visibility on %s; expected %s" % [part, model.get_path(), visible_parts]): return false
	return true

## A Forester's hands at other work (PR #136): the axe for a tree or wood stand, bare hands for a loose pile, her
## load in her arms once she stops gathering, and the axe again once she drops it.
func check_material_jobs(worker: Node3D) -> bool:
	var model = worker.get_node("Visuals/Model")
	var tree: Node3D = game.ground.forest_source(Vector2i(345,275))
	if not check(tree != null, "The test needs a standing forest cell"): return false
	var resources := game.get_node("Entities/Resources")
	for source: Node3D in [tree, resources.get_node("WoodStand"), resources.get_node("StarterWoodPile"), resources.get_node("StarterIronPile")]:
		place(worker, source.global_position + Vector3(1, 0, 0))
		worker.command_gather(source)
		step([worker, model], worker.harvest_interval + 0.2)
		var partial_load: int = worker.cargo
		if not check(partial_load > 0 and partial_load < worker.carry_capacity and worker.order == "gather",
				"The Forester should be partway through gathering from %s" % source.name): return false
		var loose := source.is_in_group("material_piles")
		if not check(model.current_clip() == (&"Gather" if loose else &"Chop"),
				"The work clip should match %s, got %s" % [source.name, model.current_clip()]): return false
		if not wears(model, ["Kerchief"] if loose else ["Kerchief", "WoodcuttingAxe"]): return false
		if source == tree:
			var before_felling: int = tree.remaining
			worker.command_fell(tree.cell, Rect2i(tree.cell, Vector2i.ONE))
			step([worker, model], worker.harvest_interval + 0.2)
			if not check(model.current_clip() == &"Chop" and tree.remaining < before_felling and worker.cargo == partial_load,
					"Felling with a retained load should cut the tree and leave the carried wood alone"): return false
			if not wears(model, ["Kerchief", "WoodcuttingAxe"]): return false
		worker.command_move(worker.global_position)
		step([worker, model], 0.1)
		if not check(worker.cargo == partial_load and model.current_clip() == &"Carry",
				"Interrupting %s should put the retained load in her hands" % source.name): return false
		if source.resource_kind == &"wood" and not wears(model, ["Kerchief", "MaterialLoad"]): return false
		var dropped = game.drop_material(worker)
		if not check(dropped != null and dropped.remaining == partial_load and dropped.resource_kind == source.resource_kind,
				"Dropping the interrupted load should preserve its kind and amount"): return false
		step([worker, model], 0.1)
		if not wears(model, ["Kerchief", "WoodcuttingAxe"]): return false
	return true
func run() -> void:
	var rules: KnightsRules = load("res://assets/economy/knights_rules.tres")
	# The start and training times.
	var start = load("res://scenes/maps/starts/knights_start.tscn").instantiate()
	var keep_probe = start.get_node("Keep")
	if not check(keep_probe.initial_food == 120 and keep_probe.initial_wood == 70 and keep_probe.initial_iron == 50 and keep_probe.initial_energy == 0,"A Knights start Keep holds 120 F, 70 W, 50 I and no energy (Phase 2: the pre-built Farm is taken off its stock)"): return
	if not check(start.get_children().filter(func(n): return n.name.begins_with("ForesterMaiden")).size() == 2 and start.get_children().filter(func(n): return n.is_in_group("supply_crates") or n.name.contains("Crate")).is_empty(),"A Knights start has two Foresters and no Food crate"): return
	start.free()
	for pair in [["forester_maiden",12.0],["warhound",7.0],["round_table_marine",15.0],["grail_sentinel",15.0],["questing_marine",17.0],["azure_dragon",40.0]]:
		if not check(load("res://assets/units/%s.tres" % pair[0]).build_seconds == pair[1],"%s should train in %s s" % pair): return
	game = load("res://scenes/maps/arthurian_skirmish.tscn").instantiate()
	root.add_child(game)
	for frame in range(3): await process_frame
	network = game.get_node("DepotNetwork")
	game.set_process(false)
	game.get_node("Interface").set_process(false)
	for group in ["units","depots","production_buildings","farms","houses"]:
		for node in get_nodes_in_group(group): node.set_process(false)
	var keep = game.get_node("Entities/Buildings/Keep")
	if not check(keep.energy == 0,"The Knights hold no energy"): return
	# A Farm outside every Keep's range is refused.
	if not check(network.queue_plan(keep.global_position+Vector3(80,0,0),&"farm",null,false,false) == null,"A Farm outside every Keep's range should be refused"): return
	# Inside the range, a Farm plan builds from the Keep's wood, with nothing carried.
	keep.stockpile.deposit(&"wood",200)
	var wood_before: int = keep.stockpile.amount(&"wood")
	# Measure at the same 14 m Farm-to-Keep distance as the economy baseline.
	var plan: Node3D = null
	var spot: Vector3
	for offset in [Vector3(0,0,10),Vector3(0,0,-10),Vector3(10,0,0),Vector3(-10,0,0)]:
		spot = keep.global_position+offset*1.4
		plan = network.queue_plan(spot,&"farm",null,false,false)
		if plan != null: break
	if not check(plan != null,"A Farm inside the Keep's range should be placed"): return
	if not check(plan.materials_covered(),"The Keep's stock should cover a Farm plan in its range"): return
	var builder = game.get_node("Entities/Units/ForesterMaiden1")
	place(builder,spot+Vector3(0,0,4))
	builder.command_construct(plan)
	var builder_model = builder.get_node("Visuals/Model")
	step([builder,plan,builder_model],1.0)
	# Developing a Farm she tills with the broad field hoe, in her sun hat (art/forester-maiden-animations, 2026-12-06).
	if not check(builder_model.current_clip() == &"Till", "The Forester should till the Farm plan with her hoe"): return
	if not wears(builder_model, ["Sunhat", "FarmingTool"]): return
	step([builder,plan],40.0)
	var farms := get_nodes_in_group("farms")
	if not check(farms.size() == 1,"The Farm should be built from the Keep's stock: '%s', state '%s'" % [builder.state,plan.state if is_instance_valid(plan) else "done"]): return
	if not check(wood_before-keep.stockpile.amount(&"wood") == rules.farm_wood_cost,"The Farm should take %d wood from the Keep, took %d" % [rules.farm_wood_cost,wood_before-keep.stockpile.amount(&"wood")]): return
	var farm = farms[0]
	# A friendly gatherer other than a Forester Maiden is refused, saying why (PR #136).
	var cyborg = load("res://scenes/gameplay/infantry.tscn").instantiate()
	cyborg.position = farm.global_position + Vector3(4,0,2)
	game.get_node("Entities/Units").add_child(cyborg)
	cyborg.command_gather(farm)
	if not check(cyborg.can_gather and cyborg.team == farm.team and cyborg.order != "gather" and farm.worker == null and cyborg.state == "A Farm requires a Forester Maiden",
			"A friendly Cyborg gatherer must leave the Farm open for a Forester Maiden: '%s'" % cyborg.state): return
	cyborg.free()
	# One Forester tills it and carries the Food home: 80 to 90 a minute.
	var farmer = builder
	place(farmer,farm.global_position+Vector3(0,0,4))
	farmer.command_gather(farm)
	if not check(farmer.order == "gather","The Forester should take the Farm"): return
	step([farmer],10.0)
	var food_before: int = keep.stockpile.amount(&"food")
	var picked_cells := {}
	var saw_basket := false
	var saw_pick := false
	var saw_empty_basket := false
	var model = farmer.get_node("Visuals/Model")
	for frame in range(120 * 30):
		var before: int = farmer.cargo
		farmer._process(1.0 / 30.0)
		model._process(1.0 / 30.0)
		if model.current_clip() == &"PickFruit":
			saw_pick = true
		if farmer.cargo == 0 and model._kit_meshes[&"FoodBasket"].visible and not model._kit_meshes[&"HarvestGrapes"].visible:
			saw_empty_basket = true
		if farmer.cargo > before:
			if not check(farm.on_field(farmer.global_position),"Fruit must be picked inside the vineyard"): return
			picked_cells[farmer.grid_position] = true
		if farmer.order == "return" and model.current_clip() == &"CarryFood":
			saw_basket = saw_basket or (model._kit_meshes[&"FoodBasket"].visible and model._kit_meshes[&"HarvestGrapes"].visible)
	if not check(picked_cells.size() >= 7 and saw_pick and saw_basket and saw_empty_basket,"Farmer should harvest different vines and carry her basket to the Keep"): return
	var per_minute: int = roundi((keep.stockpile.amount(&"food")-food_before)/2.0)
	var soil := "lakeside" if farm.lakeside else ("desert" if farm.desert else "grass")
	print("Farm %.1f m from the Keep's centre, on %s: %d Food a beat, %d Food a minute" % [farm.global_position.distance_to(keep.global_position),soil,farm.food_per_beat(),per_minute])
	# Phase 2 Farm yields (docs/KNIGHTS_ECONOMY.md): one Forester on inland grass about 65 to 70 Food a minute, on dry
	# desert about 45 to 50, by a lake about 130 to 140 (2, 1 and 4 Food a 0.7 s beat).
	var expected: Vector2i = {"grass": Vector2i(60,75), "desert": Vector2i(40,55), "lakeside": Vector2i(120,145)}[soil]
	if not check(per_minute >= expected.x and per_minute <= expected.y,"A Farm with one Forester on %s should yield %d to %d Food a minute, gave %d" % [soil,expected.x,expected.y,per_minute]): return
	if not check(farmer.state in ["Picking fruit","Returning","Returning cargo"] or farmer.state.begins_with("Delivering to") or farmer.order == "gather","The Forester should be farming: '%s'" % farmer.state): return
	# A second worker is refused.
	var second = game.get_node("Entities/Units/ForesterMaiden2")
	place(second,farm.global_position+Vector3(3,0,4))
	second.command_gather(farm)
	if not check(second.order != "gather" and second.state == "Farm already has a worker","A second Forester should be refused: %s '%s'" % [second.order,second.state]): return
	# The field: 10 x 10, walkable, nothing built on it, no track across it.
	var ground = game.ground
	if not check(farm.cells.size() == rules.farm_footprint.x*rules.farm_footprint.y and rules.farm_footprint == Vector2i(10,10),"A Farm should cover 10 x 10 cells, covers %d" % farm.cells.size()): return
	var mid: Vector2i = farm.field_rect().position+farm.field_rect().size/2
	if not check(ground.is_field(mid) and ground.can_traverse(mid) and not ground.is_footprint_valid(mid,Vector2i.ONE),"A Farm's field should be walkable and unbuildable"): return
	var mid_cells: Array[Vector2i] = [mid]
	if not check(not game.get_node("RailNetwork").ground_clear(mid_cells),"Track should not be laid across a Farm"): return
	if not check(network.queue_plan(farm.global_position,&"house",null,false,false) == null,"A House should not be planned on a Farm"): return
	# An enemy ground unit standing on the field stops its Food; the Farmer shelters by the Keep (Round 3) and goes back.
	var raider = load("res://scenes/gameplay/scout.tscn").instantiate()
	raider.team = "enemy"
	game.get_node("Entities/Units").add_child(raider)
	await process_frame
	raider.set_process(false)
	place(raider,ground.tile_to_world(mid))
	if not check(farm.on_field(raider.global_position),"The raider should stand on the field"): return
	step([farmer,farm],8.0)
	var raid_before: int = keep.stockpile.amount(&"food")
	step([farmer,farm],30.0)
	if not check(farm.raided and keep.stockpile.amount(&"food")-raid_before <= farmer.carry_capacity,"A raided Farm should yield nothing: raided %s, +%d Food" % [farm.raided,keep.stockpile.amount(&"food")-raid_before]): return
	if not check(farmer.order in ["gather","return"] and farmer.source == farm,"A Farmer should wait out a raid: %s '%s'" % [farmer.order,farmer.state]): return
	if not check(farmer.global_position.distance_to(keep.global_position) <= rules.farm_raid_shelter_distance+0.5 and farmer.state.begins_with("Farm raided"),"A raided Farm's Farmer should shelter within %.0f m of the Keep: %.1f m, '%s'" % [rules.farm_raid_shelter_distance,farmer.global_position.distance_to(keep.global_position),farmer.state]): return
	raider.queue_free()
	await process_frame
	var after_raid: int = keep.stockpile.amount(&"food")
	step([farmer,farm],30.0)
	# A quarter of a minute's yield in the 30 s, which leaves the Farmer time to walk back from shelter.
	if not check(not farm.raided and keep.stockpile.amount(&"food") > after_raid+per_minute/4,"A Farm should yield again once the raider leaves: +%d in 30 s at %d a minute" % [keep.stockpile.amount(&"food")-after_raid,per_minute]): return
	# The Farmer stays a Farmer: no moving, felling or building.
	if not check(farmer.farmer and farmer.farm == farm and game.get_node("Interface").object_name(farmer) == "Farmer","A Forester sent to a Farm should become its Farmer"): return
	farmer.command_move(keep.global_position+Vector3(-6,0,-6))
	farmer.command_fell(mid)
	var probe_plan = network.queue_plan(keep.global_position+Vector3(-14,0,12),&"house",null,false,false)
	if probe_plan != null: farmer.command_construct(probe_plan)
	if not check(farmer.order in ["gather","return"] and farmer.source == farm and farmer.state == "A Farmer works only a Farm","A Farmer should refuse other orders: %s '%s'" % [farmer.order,farmer.state]): return
	if probe_plan != null: probe_plan.queue_free()
	farmer.set_fell_autocast(true)
	if not check(not farmer.fell_autocast,"A Farmer should not fell on autocast"): return
	# Its Farm lost, a Farmer takes an empty Farm and not one that has a Farmer.
	var empty_farm: Node3D = null
	var busy_farm: Node3D = null
	for offset in [Vector3(-13,0,0),Vector3(13,0,0),Vector3(0,0,-13),Vector3(0,0,13),Vector3(-13,0,-13),Vector3(13,0,13)]:
		var made = stand(&"farm",keep.global_position+offset)
		if made == null: continue
		made.set_process(false)
		if empty_farm == null: empty_farm = made
		elif busy_farm == null: busy_farm = made; break
	if not check(empty_farm != null and busy_farm != null,"Two more Farms should fit in the Keep's range"): return
	place(second,busy_farm.global_position)
	second.command_gather(busy_farm)
	if not check(second.farmer and busy_farm.worker_busy(),"The second Forester should become the other Farm's Farmer"): return
	farm.take_damage(100000)
	await process_frame
	farmer.command_gather(busy_farm)
	if not check(farmer.farm != busy_farm and farmer.state == "Farm already has a worker","A Farmer should not take a Farm that has a Farmer: '%s'" % farmer.state): return
	farmer.command_gather(empty_farm)
	if not check(farmer.farm == empty_farm and farmer.order == "gather","A Farmer whose Farm was lost should take an empty Farm: '%s'" % farmer.state): return
	farm = empty_farm
	# Housing: 10 from the Keep; a House inside the range adds 8, one outside adds nothing.
	var cap: int = KnightHousing.cap(self,"player")
	if not check(cap == rules.keep_room,"One Keep should give %d housing, gave %d" % [rules.keep_room,cap]): return
	var house: Node3D = null
	for offset in [Vector3(14,0,-12),Vector3(-14,0,12),Vector3(-12,0,-14),Vector3(12,0,14),Vector3(18,0,0),Vector3(-18,0,0)]:
		house = stand(&"house",keep.global_position+offset)
		if house != null: break
	if not check(house != null and KnightHousing.cap(self,"player") == cap+rules.house_room,"A House in the Keep's range should add %d housing" % rules.house_room): return
	if not check(house.cells.size() == 16,"A House should cover 4 x 4 cells, covers %d" % house.cells.size()): return
	var outside = load("res://scenes/gameplay/house.tscn").instantiate()
	outside.position = keep.global_position+Vector3(90,0,0)
	game.get_node("Entities/Buildings").add_child(outside)
	if not check(KnightHousing.cap(self,"player") == cap+rules.house_room and not outside.housed(),"A House outside every Keep's range should add nothing"): return
	# Training waits when housing is full.
	var room: int = KnightHousing.cap(self,"player")-KnightHousing.used(self,"player")
	keep.stockpile.deposit(&"food",2000)
	for i in range(room): keep.pending.append("forester_maiden")
	keep.queue += room
	if not check(not KnightHousing.room(self,"player",&"forester_maiden"),"Housing should be full"): return
	keep.queue_limit = 999
	if not check(not keep.request_forester() and game.message.contains("more housing"),"A full side should not train, saying why: '%s'" % game.message): return
	var chapterhouse = game.get_node("Entities/Buildings/Academy")
	if not check(not chapterhouse.request_unit(&"round_table_marine") and game.message.contains("more housing"),"A Chapterhouse should not train without housing: '%s'" % game.message): return
	keep.pending.clear(); keep.queue = 0
	# The HUD: Farm and House on the Knights' Build page; a Farm, a House and the Keep show their panels.
	var hud = game.get_node("Interface")
	hud.refresh_global_menu()
	if not check(hud.build_menu.get_node("Actions/Farm").visible and hud.build_menu.get_node("Actions/House").visible,"The Knights' Build page should show Farm and House"): return
	for unit in get_nodes_in_group("units"): unit.is_selected = false
	for node in [farm,house,keep]:
		game.selected_building = node
		hud.update_contents()
		if not check(not hud.state_label.text.is_empty(),"%s should show a panel" % node.name): return
		if not building_art(hud, node.scene_file_path.get_file().get_basename()): return
	if not check(hud.state_label.text.contains("housing"),"The Keep panel should show housing: '%s'" % hud.state_label.text): return
	# The Chapterhouse and every Knights unit show their own model (docs/HUD_RENDERS.md), not a Cyborg one.
	game.selected_building = chapterhouse
	hud.update_contents()
	if not building_art(hud, "chapterhouse"): return
	game.selected_building = null
	for id in ["forester_maiden","warhound","round_table_marine","grail_sentinel","questing_marine","azure_dragon","air_balloon"]:
		var knight = load("res://scenes/gameplay/%s.tscn" % id).instantiate()
		var shown: String = hud.icon_name(knight)
		knight.free()
		if not check(shown == id and hud.has_render(id) and ResourceLoader.exists(hud.PORTRAIT_PATH % id),"%s should have its own render and portrait, shows '%s'" % [id,shown]): return
	# A Keep trains for the enemy side too (away from the player's units, which would capture it).
	var enemy_keep = load("res://scenes/gameplay/keep.tscn").instantiate()
	enemy_keep.team = "enemy"
	enemy_keep.position = keep.global_position+Vector3(-120,0,0)
	game.get_node("Entities/Buildings").add_child(enemy_keep)
	enemy_keep.set_process(false)
	var enemy_units := func(): return get_nodes_in_group("units").filter(func(u): return u.team == "enemy" and u.unit_stats != null and u.unit_stats.unit_id == &"forester_maiden").size()
	var before: int = enemy_units.call()
	if not check(enemy_keep.request_forester(),"An enemy Keep should accept training: '%s'" % game.message): return
	for i in range(30): enemy_keep._process(1.0)
	if not check(enemy_units.call() == before+1,"An enemy Keep should train its Forester: '%s', queue %d" % [enemy_keep.get_node("Progress").text,enemy_keep.queue]): return
	# A Forester who is not a Farmer, at other work.
	var worker = load("res://scenes/gameplay/forester_maiden.tscn").instantiate()
	worker.team = "player"
	game.get_node("Entities/Units").add_child(worker)
	worker.set_process(false)
	worker.get_node("Visuals/Model").set_process(false)
	if not check_material_jobs(worker): return
	print("KNIGHTS_ECONOMY_TEST_PASSED")
	quit(0)
