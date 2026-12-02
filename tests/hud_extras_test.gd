extends SceneTree
# Headless: the HUD extras (docs/HUD_EXTRAS.md), the parts of the round 3 HUD report built after the console, each
# checked in its own function:
# - the side plaque: net energy (Cyborgs) or housing (Knights), and the side's upgrade levels;
# - hub pills: a coal lump on a hub whose Generators wait for coal, and a pill for a deployed Cargo truck;
# - badges: the Detected eye over a camouflaged unit seen through, and a building's Stoked and Overclocked marks;
# - the queue: status pills after a production queue, and a line per building when several are selected;
# - the portrait's caption: the outlined unit's name, how many of its type are selected, and its levels;
# - text that fits: the Knights' two-material plans and the Farm show their Details whole.
var game: Node3D
var hud: CanvasLayer
var network: Node
var overlay: Node
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
func frames(count := 4) -> void:
	for i in count: await process_frame
func load_map(path: String) -> void:
	if is_instance_valid(game):
		game.queue_free()
		await frames(2)
	game = load(path).instantiate()
	root.add_child(game)
	await frames(6)
	hud = game.get_node("Interface")
	network = game.get_node("DepotNetwork")
	overlay = hud.get_node("MapOverlay")
	for name in ["EnemyPlayer","KnightsPlayer","PlayerAI"]:
		var ai = game.get_node_or_null(name)
		if ai != null: ai.process_mode = Node.PROCESS_MODE_DISABLED
func select(units: Array, building: Node3D = null) -> void:
	for unit in get_nodes_in_group("units"): unit.set_selected(units.has(unit))
	game.selected_building = building
	await frames()
## A building of `kind` finished near `near`, paid by `payer` (or as the Build page would), or null.
func make(kind: StringName, near: Node3D, payer: Node3D = null) -> Node3D:
	for radius in range(14,90,4):
		for offset in [Vector3(radius,0,0),Vector3(-radius,0,0),Vector3(0,0,radius),Vector3(0,0,-radius)]:
			var plan = network.queue_plan(near.global_position+offset,kind,payer,true,false) if payer != null else network.queue_plan(near.global_position+offset,kind)
			if plan != null: return plan.complete_from_stock()
	return null
func run() -> void:
	root.size = Vector2i(1600,900)
	await load_map("res://scenes/maps/resource_skirmish.tscn")
	if not await cyborg_plaque(): return
	if not await hub_pills(): return
	if not await badges(): return
	if not await queue_status(): return
	if not await portrait_caption(): return
	await load_map("res://scenes/maps/arthurian_skirmish.tscn")
	if not await plain_caption(): return
	if not await details_fit(): return
	if not await knights_plaque(): return
	print("HUD_EXTRAS_TEST_PASSED")
	quit(0)

## The side plaque for the Cyborgs: net energy, no housing, and Infantry and Vehicle levels after their pictures.
func cyborg_plaque() -> bool:
	var plaque: Control = hud.get_node("HousingPanel")
	hud.update_housing(1.0)
	var row: Control = plaque.get_node("Row")
	if not check(plaque.visible and row.get_node("Energy").visible and not row.get_node("Text").visible and not row.get_node("Icon").visible,"The Cyborgs' plaque should show net energy, not housing"): return false
	if not check(row.get_node("Infantry/Kind").visible and row.get_node("Vehicles").visible and row.get_node("Vehicles/Kind").visible,"The Cyborgs' plaque should show infantry and vehicle levels"): return false
	if not check(row.get_node("Energy/Text").text == "0 E/s","With nothing burning the side banks 0 E/s: '%s'" % row.get_node("Energy/Text").text): return false
	# A Generator burning: its rate is the side's.
	var depot = game.depot
	depot.wood = 300
	depot.coal = 500
	depot.coal_reserve = 0
	var generator := make(&"generator",depot,depot)
	if not check(generator != null,"A Generator should fit near the Depot"): return false
	await frames(10)
	hud.update_housing(1.0)
	var rate := 0.0
	for node in get_nodes_in_group("energy_generators"):
		if node.team == "player": rate += node.output_rate()
	if not check(rate > 0 and row.get_node("Energy/Text").text == "+%.1f E/s" % rate,"The plaque should show the side's %.1f E/s: '%s'" % [rate,row.get_node("Energy/Text").text]): return false
	# Levels: none shows a dash; Infantry Weapons II and Vehicle Armour I.
	if not check(row.get_node("Infantry/WeaponsText").text == "–" and row.get_node("Vehicles/ArmourText").text == "–","No upgrades should read –"): return false
	for id in [&"infantry_weapons_1",&"infantry_weapons_2",&"vehicle_armour_1"]: Research.complete(game,"player",id)
	hud.update_housing(1.0)
	var levels := [row.get_node("Infantry/WeaponsText").text,row.get_node("Infantry/ArmourText").text,row.get_node("Vehicles/WeaponsText").text,row.get_node("Vehicles/ArmourText").text]
	if not check(levels == ["II","–","–","I"],"The levels should read II, –, –, I: %s" % [levels]): return false
	if not check(plaque.tooltip_text.contains("Foundry") and plaque.tooltip_text.contains("Infantry Weapons 2/3") and plaque.tooltip_text.contains("E/s"),"The hint should name the Foundry, each line's level and the energy: '%s'" % plaque.tooltip_text): return false
	game.spectating = true
	hud.update_housing(1.0)
	if not check(not plaque.visible,"A spectator sees no side plaque"): return false
	game.spectating = false
	return true
## Hub pills: a red coal lump and a hint while a hub's Generator waits for coal; a deployed truck gets a pill.
func hub_pills() -> bool:
	var ribbon = hud.get_node("HubRibbon")
	var depot = game.depot
	var generator: Node3D
	for node in get_nodes_in_group("energy_generators"):
		if node.team == "player" and node.assigned_depot == depot: generator = node
	if not check(generator != null,"The plaque test's Generator should still stand"): return false
	hud.update_hubs(1.0)
	var at: int = hud.hub_nodes.find(depot)
	if not check(at >= 0 and ribbon.pills[at].get("badge") == null,"A Depot with coal to spare has no coal lump"): return false
	generator.set_fuel_preference("coal")
	generator.cycle_kind = &""
	depot.coal = 0
	depot.coal_reserve = 0
	if not check(generator.describe_state().begins_with("Waiting"),"The Generator should wait for coal: '%s'" % generator.describe_state()): return false
	hud.update_hubs(1.0)
	var pill: Dictionary = ribbon.pills[hud.hub_nodes.find(depot)]
	if not check(pill.get("badge") != null and pill.tip.contains("Short of Coal: 1 Generator waiting for coal"),"The Depot's pill should carry a coal lump and say why: '%s'" % pill.tip): return false
	if not check(ribbon.pill_width(pill) > ribbon.pill_width({picture = pill.picture, text = pill.text}),"The lump makes the pill wider"): return false
	depot.coal = 200
	hud.update_hubs(1.0)
	if not check(ribbon.pills[hud.hub_nodes.find(depot)].get("badge") == null,"With coal back the lump goes"): return false
	# A deployed Cargo truck is a hub too, after the Depots; packed, it isn't.
	var truck: Node3D
	for unit in get_nodes_in_group("mobile_supplies"):
		if unit.team == "player" and not unit.is_in_group("rail_trains") and not unit.is_in_group("hearth_wains"): truck = unit; break
	if not check(truck != null,"The map should have a player Cargo truck"): return false
	truck.deployed = false
	hud.update_hubs(1.0)
	if not check(not hud.hub_nodes.has(truck),"A packed truck is no hub"): return false
	truck.deployed = true
	hud.update_hubs(1.0)
	if not check(hud.hub_nodes[-1] == truck and ribbon.pills[-1].tip.contains("deployed") and ribbon.pills[-1].text.ends_with("%"),"A deployed truck should be the last hub, with its storage: %s" % [ribbon.pills[-1]]): return false
	hud.select_hub(hud.hub_nodes.size()-1,false)
	await frames()
	if not check(truck.is_selected,"Clicking the truck's pill selects it"): return false
	truck.deployed = false
	return true
## The Detected eye: red over your camouflaged unit within another side's detector, teal over theirs within yours.
## A production building's flame while stoked (red with no Coal) and chevrons while above 1x power (red if starved).
func badges() -> bool:
	var own: Node3D
	var theirs: Node3D
	for unit in get_nodes_in_group("units"):
		if unit.is_cargo_vehicle or unit.get("is_depot_truck") == true or unit.health <= 0: continue
		if own == null and unit.team == "player": own = unit
		if theirs == null and unit.team == "enemy": theirs = unit
	if not check(own != null and theirs != null,"The map should have a unit of each side"): return false
	var eye := func(node: Node3D) -> Array:
		for badge in overlay.status_for(node).badges:
			if badge[0] == "eye": return badge
		return []
	own.set("_camo_left",100.0)
	if not check(Detection.is_camouflaged(own) and eye.call(own).is_empty(),"Camouflaged out of the enemy's reach: no eye"): return false
	# An enemy Drone, a detector (20 m), beside it.
	var drone = load("res://scenes/gameplay/drone.tscn").instantiate()
	drone.team = "enemy"
	game.get_node("Entities/Units").add_child(drone)
	drone.set_process(false)
	drone.global_position = own.global_position+Vector3(4,0,0)
	await frames()
	var mark: Array = eye.call(own)
	if not check(not mark.is_empty() and mark[1] == overlay.DETECTED_OWN,"Within an enemy Drone's range your camouflaged unit gets a red eye: %s" % [mark]): return false
	drone.queue_free()
	await frames()
	if not check(eye.call(own).is_empty(),"With the Drone gone, no eye"): return false
	own.set("_camo_left",0.0)
	if not check(eye.call(own).is_empty(),"Not camouflaged: no eye"): return false
	theirs.set("_camo_left",100.0)
	theirs.global_position = game.depot.global_position+Vector3(6,0,6)
	await frames(8)
	mark = eye.call(theirs)
	if not check(not mark.is_empty() and mark[1] == overlay.DETECTED_THEIRS,"Their camouflaged unit within your Depot's range gets a teal eye: %s" % [mark]): return false
	theirs.set("_camo_left",0.0)
	# Work marks.
	var depot = game.depot
	depot.wood = 600; depot.iron = 600
	var barracks := make(&"barracks",depot,depot)
	if not check(barracks != null,"A Barracks should fit near the Depot"): return false
	var icons := func() -> Array: return overlay.status_for(barracks).icons.map(func(icon): return [icon[0],icon[1]])
	if not check(not icons.call().any(func(icon): return icon[0] in ["flame","speed"]),"An idle Barracks has no work marks"): return false
	barracks.brazier_lit = true
	barracks.power = 2.0
	barracks.pending.append(barracks.stats.unit_scenes[0])
	var shown: Array = icons.call()
	if not check(shown.has(["flame",overlay.STOKED]) and shown.has(["speed",overlay.OVERCLOCKED]),"Stoked and at 2x it shows a flame and chevrons: %s" % [shown]): return false
	barracks.brazier_lit = false; barracks.brazier_starved = true; barracks.power_starved = true
	shown = icons.call()
	if not check(shown.has(["flame",overlay.RED]) and shown.has(["speed",overlay.RED]),"With no Coal and no energy both marks turn red: %s" % [shown]): return false
	if not check(overlay.icons.has("flame") and overlay.icons.has("speed") and overlay.icons.has("eye"),"The overlay should have the flame, chevron and eye icons"): return false
	barracks.pending.clear(); barracks.brazier_starved = false; barracks.power_starved = false; barracks.power = 1.0
	return true
## Status pills after the queue (No Coal before 2x power); with two Barracks selected, a line each in place of the
## queue, the shown one edged gold; a click on a line selects that Barracks alone.
func queue_status() -> bool:
	var depot = game.depot
	var barracks: Array[Node3D] = []
	for node in get_nodes_in_group("production_buildings"):
		if node.team == "player" and node.stats.building_id == &"barracks": barracks.append(node)
	while barracks.size() < 2:
		depot.wood = 600; depot.iron = 600
		var made := make(&"barracks",depot,depot)
		if not check(made != null,"A second Barracks should fit"): return false
		barracks.append(made)
	var first: Node3D = barracks[0]
	var second: Node3D = barracks[1]
	for node in barracks: node.set_process(false)
	first.pending.append(first.stats.unit_scenes[0])
	first.head_paid = true
	first.progress = first.base_seconds()*0.4
	first.power = 2.0
	var manager = root.get_node("SelectionManager")
	await select([])
	var one: Array[Node3D] = [first]
	manager.selection_changed(first,one)
	await frames()
	var strip = hud.queue_strip
	var texts: Array = strip.status.map(func(pill): return pill.text)
	if not check(texts == ["2× power"] and strip.status[0].color == overlay.OVERCLOCKED,"At 2x power the queue should show one cyan pill: %s" % [texts]): return false
	if not check(strip.get_combined_minimum_size().x <= 262.0,"The queue and its pills should fit the Context bay: %.0f" % strip.get_combined_minimum_size().x): return false
	first.brazier_starved = true
	await frames()
	texts = strip.status.map(func(pill): return pill.text)
	if not check(texts == ["No Coal","2× power"] and strip.status[0].tip.contains("Coal"),"No Coal first, then the power: %s" % [texts]): return false
	if not check(not hud.queue_rows.visible,"One Barracks shows no lines"): return false
	# Both selected: a line each, the shown one first.
	var both: Array[Node3D] = [first,second]
	manager.selection_changed(first,both)
	await frames()
	var rows: Array = hud.queue_rows.rows
	if not check(hud.queue_rows.visible and not hud.context.get_node("Production").visible,"Two Barracks: lines in place of the queue"): return false
	if not check(rows.size() == 2 and rows[0].shown and not rows[1].shown,"A line each, the shown one first: %d" % rows.size()): return false
	if not check(rows[0].text.ends_with(" s") and rows[0].picture != null and rows[0].progress > 0.3 and rows[1].text == "Idle" and rows[1].picture == null,"The first line counts down, the second is idle: %s / %s" % [rows[0].text,rows[1].text]): return false
	if not check(rows[0].marks.map(func(mark): return mark[0]) == ["No Coal","2× power"] and rows[0].tip.contains("Click: select it alone"),"The first line carries its marks: %s" % [rows[0].marks]): return false
	if not check(is_equal_approx(hud.get_node("Bottom").size.y,272.0),"The console should stay 272 tall: %.0f" % hud.get_node("Bottom").size.y): return false
	hud.select_row(1,false)
	await frames()
	if not check(game.selected_building == second and game.building_selection() == [second],"Clicking the second line selects that Barracks alone"): return false
	if not check(not hud.queue_rows.visible,"Alone again: no lines"): return false
	first.pending.clear(); first.head_paid = false; first.progress = 0.0; first.power = 1.0; first.brazier_starved = false
	for node in barracks: node.set_process(true)
	return true
## The caption across the portrait's foot, with the Cyborgs' Infantry Weapons II and Vehicle Armour I researched (by
## cyborg_plaque): one upgraded unit shows its name and II, –; two of its type show "×2"; a building shows none.
func portrait_caption() -> bool:
	var caption: Control = hud.get_node("Bottom/Body/Row/Ornament/Caption")
	var row: Control = caption.get_node("Row")
	var unit: Node3D
	for node in get_nodes_in_group("units"):
		if node.team == "player" and not node.is_cargo_vehicle and node.get("is_depot_truck") != true and node.get("unit_stats") != null and not EngineeringWork.is_vehicle(node): unit = node; break
	if not check(unit != null,"The map should have a player infantry unit"): return false
	await select([unit])
	if not check(hud.get_node("Bottom/Body/Row/Ornament/Portrait").visible,"The unit should have a portrait"): return false
	var name: String = hud.object_name(unit)
	if not check(caption.visible and row.get_node("Name").text == name,"One upgraded unit shows its name: '%s'" % row.get_node("Name").text): return false
	if not check(row.get_node("Weapons").visible and row.get_node("WeaponsText").text == "II" and row.get_node("ArmourText").text == "–","Its levels read II and –: %s, %s" % [row.get_node("WeaponsText").text,row.get_node("ArmourText").text]): return false
	if not check(caption.tooltip_text.contains("Upgrades:") and caption.tooltip_text.contains("Infantry Weapons"),"The hint names the upgrades: '%s'" % caption.tooltip_text): return false
	var twin: Node3D = load(unit.scene_file_path).instantiate()
	twin.team = "player"
	game.get_node("Entities/Units").add_child(twin)
	twin.global_position = unit.global_position+Vector3(2,0,0)
	await select([unit,twin])
	if not check(caption.visible and row.get_node("Name").text == "%s ×2" % name and caption.tooltip_text.contains("2 of this type"),"Two of its type: '%s'" % row.get_node("Name").text): return false
	if not check(is_equal_approx(hud.get_node("Bottom").size.y,272.0),"The console should stay 272 tall: %.0f" % hud.get_node("Bottom").size.y): return false
	await select([],game.depot)
	if not check(not caption.visible,"A building shows no caption"): return false
	twin.queue_free()
	await select([])
	return true
## Before any research, one Knights unit shows no caption; two of its type show the count and no levels.
func plain_caption() -> bool:
	var caption: Control = hud.get_node("Bottom/Body/Row/Ornament/Caption")
	var row: Control = caption.get_node("Row")
	var unit: Node3D
	for node in get_nodes_in_group("units"):
		if node.team == "player" and node.get("unit_stats") != null and not node.is_cargo_vehicle and ResourceLoader.exists(hud.PORTRAIT_PATH % node.unit_stats.unit_id): unit = node; break
	if not check(unit != null,"The Knights should have a unit with a portrait"): return false
	await select([unit])
	if not check(hud.get_node("Bottom/Body/Row/Ornament/Portrait").visible and not caption.visible,"One unit with no upgrades shows no caption"): return false
	var twin: Node3D = load(unit.scene_file_path).instantiate()
	twin.team = "player"
	game.get_node("Entities/Units").add_child(twin)
	twin.global_position = unit.global_position+Vector3(2,0,0)
	await select([unit,twin])
	if not check(caption.visible and row.get_node("Name").text.ends_with(" ×2") and not row.get_node("Weapons").visible and not row.get_node("WeaponsText").visible,"Two with no upgrades: the count and no levels: '%s'" % row.get_node("Name").text): return false
	twin.queue_free()
	await select([])
	return true
## The Knights' plans that take Wood and Iron, and a finished Farm, show their Details whole: no ellipsis, no hint.
func details_fit() -> bool:
	var keep: Node3D = get_first_node_in_group("keeps")
	var details: Label = hud.info.get_node("Details")
	for kind in [&"keep",&"chapterhouse",&"forge",&"farm"]:
		var plan: Node3D = null
		for radius in range(14,120,4):
			for offset in [Vector3(radius,0,0),Vector3(-radius,0,0),Vector3(0,0,radius),Vector3(0,0,-radius)]:
				if plan == null: plan = network.queue_plan(keep.global_position+offset,kind)
		if not check(plan != null,"A %s plan should fit near the Keep" % kind): return false
		var shown: Node3D = plan
		if kind == &"farm":
			keep.wood = 500; keep.iron = 500
			shown = plan.complete_from_stock()
		await select([],shown)
		if not check(details.visible and details.get_visible_line_count() == details.get_line_count() and details.tooltip_text.is_empty(),"The %s's Details should fit whole: %d of %d lines: %s" % [kind,details.get_visible_line_count(),details.get_line_count(),details.text]): return false
		if kind != &"farm":
			if not check(not details.text.contains("Energy 0/0") and details.text.contains("Wood on site") and details.text.contains(" · built "),"A %s plan: a line a material, no energy line: %s" % [kind,details.text]): return false
			plan.cancel()
	await select([])
	return true
## The side plaque for the Knights: housing, then Arms and Mail; no energy and no vehicle line.
func knights_plaque() -> bool:
	var plaque: Control = hud.get_node("HousingPanel")
	for id in [&"arms_1",&"mail_1",&"mail_2",&"mail_3"]: Research.complete(game,"player",id)
	hud.update_housing(1.0)
	var row: Control = plaque.get_node("Row")
	if not check(plaque.visible and row.get_node("Text").visible and not row.get_node("Energy").visible and not row.get_node("Vehicles").visible and not row.get_node("Infantry/Kind").visible,"The Knights' plaque should show housing and one pair of levels"): return false
	if not check(row.get_node("Infantry/WeaponsText").text == "I" and row.get_node("Infantry/ArmourText").text == "III","Arms I and Mail III: %s, %s" % [row.get_node("Infantry/WeaponsText").text,row.get_node("Infantry/ArmourText").text]): return false
	if not check(plaque.tooltip_text.contains("Housing") and plaque.tooltip_text.contains("Forge") and plaque.tooltip_text.contains("Mail 3/3"),"The hint should name housing and the Forge's lines: '%s'" % plaque.tooltip_text): return false
	return true
