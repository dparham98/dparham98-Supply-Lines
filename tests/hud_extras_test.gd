extends SceneTree
# Headless: the HUD extras (docs/HUD_EXTRAS.md), the parts of the round 3 HUD report built after the console, each
# checked in its own function:
# - the side plaque: net energy (Cyborgs) or housing (Knights), and the side's upgrade levels;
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
	await load_map("res://scenes/maps/arthurian_skirmish.tscn")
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
