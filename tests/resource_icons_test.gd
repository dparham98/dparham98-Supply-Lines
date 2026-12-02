extends SceneTree
## Resource icons (docs/RESOURCE_ICONS.md) and the refused-purchase alert (docs/SHORTFALL_WARNINGS.md):
## - a priced tile's hint shows its price as icons with amounts, in the order the price is worded, housing last; a part
##   the payer is short of is red; the price's words are taken out of the hint's text, the rest stays;
## - the housing plaque at the top right is the housing icon and "used / cap", amber when full;
## - the command tiles themselves carry no icons;
## - a purchase refused for want of resources or housing also goes in the alert feed, once while it repeats.
var game: Node3D
var hud: CanvasLayer
func _initialize() -> void: call_deferred("run")
func check(ok: bool, message: String) -> bool:
	if not ok:
		push_error(message)
		quit(1)
	return ok
func fixture(path: String) -> void:
	if is_instance_valid(game): game.free()
	game = load(path).instantiate()
	root.add_child(game)
	for frame in range(3): await process_frame
	for name in ["EnemyPlayer","KnightsPlayer","PlayerAI"]:
		var ai = game.get_node_or_null(name)
		if ai != null: ai.process_mode = Node.PROCESS_MODE_DISABLED
	game.set_process(false)
	hud = game.get_node("Interface")
	hud.set_process(false)
func parts(tile: String) -> Array:
	return hud.tile_costs.get(tile,{}).get("parts",[])
## Hovers `tile` (a card tile's name, or any control) and lets the Tip show at once, as compact_grid_test does.
func hover(tile) -> void:
	var control: Control = tile if tile is Control else hud.card.get_node(tile)
	var at: Vector2 = control.get_global_rect().get_center()
	var motion := InputEventMouseMotion.new(); motion.position = at; motion.global_position = at
	root.push_input(motion,true); Input.parse_input_event(motion); Input.flush_buffered_events()
	hud.tip_delay = 0.0
	hud._process(0)
	hud._process(0)
func run() -> void:
	root.size = Vector2i(1600,900)
	if not await knights(): return
	if not await cyborgs(): return
	if not words(): return
	print("RESOURCE_ICONS_TEST_PASSED")
	quit(0)

func knights() -> bool:
	await fixture("res://scenes/maps/arthurian_skirmish.tscn")
	var keep = game.get_node("Entities/Buildings/Keep")
	var academy = game.get_node("Entities/Buildings/Academy")
	# The Arthurian start is over its housing (13 / 10): with Food and Iron to spare, only housing is red.
	for kind in [&"food",&"iron",&"wood",&"coal"]: keep.stockpile.set_amount(kind,500)
	game.selected_building = keep
	hud._process(0)
	var forester: UnitStats = load("res://assets/units/forester_maiden.tres")
	var expected: Array = []
	for pair in [[&"food",forester.food_cost],[&"wood",forester.wood_cost],[&"energy",forester.energy_cost],[&"iron",forester.iron_cost]]:
		if pair[1] > 0: expected.append([pair[0],pair[1],false])
	expected.append([&"housing",1,true])
	if not check(parts("TrainForester") == expected,"The Forester's price should be its icons, housing red: %s, wanted %s" % [parts("TrainForester"),expected]): return false
	# The Keep's storage panel at the top right: each resource's icon, then the amount, its hint naming it.
	var iron: Control = hud.storage_panel.get_node("Storage/Legend/Iron")
	if not check(hud.storage_panel.visible and iron.get_node("Icon").texture != null and iron.get_node("Amount").text == "500" and iron.tooltip_text == "Iron","The storage panel should show Iron as its icon and 500: '%s'" % iron.get_node("Amount").text): return false
	# The Keep's stock plate leaves out Energy, as its storage panel does; a Depot's keeps it (below).
	var plate: Dictionary = hud.get_node("MapOverlay").status_for(keep).get("readout",{})
	if not check(not plate.is_empty() and plate.keep == true,"The Keep's plate should know it is a Keep's: %s" % [plate]): return false
	# Tiles with no price have none.
	for tile in ["Move","Stop","StokeBrazier"]:
		if not check(parts(tile).is_empty(),"%s has no price: %s" % [tile,parts(tile)]): return false
	# The tiles carry no icons of their own: the card has only its tiles.
	if not check(not hud.card.has_node("CostChips"),"The command tiles should carry no cost icons"): return false
	# The housing plaque: its icon and "used / cap", amber with the side over its housing.
	var plaque: Control = hud.get_node("HousingPanel")
	hud.update_housing(1.0)
	var used: int = KnightHousing.used(self,"player")
	var cap: int = KnightHousing.cap(self,"player")
	if not check(plaque.visible and plaque.get_node("Row/Text").text == "%d / %d" % [used,cap] and plaque.get_node("Row/Icon").texture != null,"The plaque should be the housing icon and '%d / %d': '%s'" % [used,cap,plaque.get_node("Row/Text").text]): return false
	if not check(plaque.get_node("Row/Icon").self_modulate == hud.HOUSING_FULL,"Full, the housing icon should be amber"): return false
	# Short of Food too: Food turns red as well, nothing else.
	keep.stockpile.set_amount(&"food",0)
	hud._process(0)
	for part in parts("TrainForester"):
		if not check(part[2] == (part[0] in [&"food",&"housing"]),"Only Food and housing should be red: %s" % [parts("TrainForester")]): return false
	# A Marine at the Academy: Food, Iron and 2 housing, worded in that order, the Keep paying.
	game.selected_building = academy
	hud._process(0)
	var marine := str(hud.production_button_id(&"round_table_marine"))
	if not check(parts(marine) == [[&"food",65,true],[&"iron",25,false],[&"housing",2,true]],"The Marine: Food red, Iron held, housing red: %s" % [parts(marine)]): return false
	# Its hint: the name, the icons, then what is missing, without the price's words.
	var split: Dictionary = hud.tip_parts(hud.card.get_node(marine),hud.card.get_node(marine).tooltip_text)
	if not check(split.head.begins_with("Train ") or split.head.contains("Marine"),"The hint should start with the tile's name: '%s'" % split.head): return false
	if not check(split.cost == parts(marine) and split.rest.begins_with("Needs ") and not split.rest.contains("65 F"),"The hint's rest should say what is missing without the price: '%s'" % split.rest): return false
	# Hovered, the Tip shows the icons between the name and the rest.
	hover(marine)
	var tip: Control = hud.get_node("Tip")
	var line = tip.get_node("Body/Cost")
	if not check(tip.visible and line.visible and line.parts == parts(marine) and tip.get_node("Body/Text").text == split.head and tip.get_node("Body/More").text == split.rest,"The Tip should show the Marine's icons: %s, '%s'" % [line.parts,tip.get_node("Body/Text").text]): return false
	if not check(line.get_combined_minimum_size().x > 3*line.ICON and line.size.y >= line.ICON,"The icons should take room in the Tip: %s" % line.size): return false
	# A hint with no price (the housing plaque's) hides the icons.
	hover(plaque)
	if not check(tip.visible and not line.visible and tip.get_node("Body/Text").text.begins_with("Housing for your whole side") and not tip.get_node("Body/More").visible,"A hint with no price should show no icons: '%s'" % tip.get_node("Body/Text").text): return false
	keep.stockpile.set_amount(&"food",500)
	hud._process(0)
	if not check(parts(marine) == [[&"food",65,false],[&"iron",25,false],[&"housing",2,true]],"With Food back, only housing is red: %s" % [parts(marine)]): return false
	# Refused for Food and housing: the warning in the line and "Not enough Food and housing" in the feed, once.
	keep.stockpile.set_amount(&"food",0)
	game.alerts.clear()
	if not check(not academy.request_unit(&"round_table_marine"),"The Marine should be refused"): return false
	if not check(game.message.begins_with("Can't train a Round Table Marine"),"The message line should still say why: '%s'" % game.message): return false
	if not check(game.alerts.size() == 1 and game.alerts[0].text == "Not enough Food and housing" and game.alerts[0].kind == "short","The feed should say 'Not enough Food and housing': %s" % [game.alerts]): return false
	if not check(game.alerts[0].point.distance_to(academy.global_position) < 0.01,"Clicking the alert should go to the Academy"): return false
	academy.request_unit(&"round_table_marine")
	if not check(game.alerts.size() == 1,"Clicking again shouldn't fill the feed: %d alerts" % game.alerts.size()): return false
	# The Keep's own Forester: housing alone.
	keep.stockpile.set_amount(&"food",500)
	keep.request_forester()
	if not check(game.alerts.size() == 2 and game.alerts[0].text == "Not enough housing","A Forester refused for housing should say so: %s" % [game.alerts]): return false
	# Spectating, nothing goes in the feed.
	game.alerts.clear()
	game.spectating = true
	keep.request_forester()
	game.spectating = false
	if not check(game.alerts.is_empty(),"A spectated side's refusals shouldn't go in the feed"): return false
	return true

func cyborgs() -> bool:
	await fixture("res://scenes/maps/resource_skirmish.tscn")
	var depot = game.depot
	depot.energy = 0; depot.iron = 1000
	game.selected_building = depot
	hud._process(0)
	var truck := [[&"energy",depot.rules.truck_energy_cost,true],[&"iron",depot.rules.truck_iron_cost,false]]
	if not check(parts("PrintTruck") == truck,"The Depot truck: Energy red, Iron held: %s" % [parts("PrintTruck")]): return false
	game.alerts.clear()
	if not check(not depot.request_truck() and game.alerts.size() == 1 and game.alerts[0].text == "Not enough Energy","A truck refused for Energy should say so in the feed: %s" % [game.alerts]): return false
	depot.energy = 1000
	hud._process(0)
	truck[0][2] = false
	if not check(parts("PrintTruck") == truck,"Paid for, nothing is red: %s" % [parts("PrintTruck")]): return false
	# Another selection: the Depot's costs go.
	game.selected_building = null
	for unit in get_nodes_in_group("units"): unit.set_selected(unit == game.get_node("Entities/Units/Infantry"))
	hud._process(0)
	if not check(parts("PrintTruck").is_empty(),"With the Depot unselected its costs should go: %s" % [hud.tile_costs]): return false
	var depot_plate: Dictionary = hud.get_node("MapOverlay").status_for(depot).get("readout",{})
	if not check(not depot_plate.is_empty() and depot_plate.keep == false,"A Depot's plate keeps Energy: %s" % [depot_plate]): return false
	# The stock readout over the Depot draws an icon for each resource.
	var overlay = hud.get_node("MapOverlay") if hud.has_node("MapOverlay") else hud.find_child("MapOverlay",true,false)
	if overlay != null:
		for kind in overlay.READOUT_KINDS+[&"food"]:
			if not check(overlay.RESOURCE_ICONS.get(kind) != null,"%s needs an icon on the readout" % kind): return false
	return true

func words() -> bool:
	var tree: SceneTree = self
	if not check(Shortfall.feed_text(tree,"player",null,{&"food": 10}) == "","No payer, nothing short: '%s'" % Shortfall.feed_text(tree,"player",null,{&"food": 10})): return false
	var CostLine = load("res://scripts/ui/cost_line.gd")
	for kind in [&"food",&"wood",&"energy",&"iron",&"coal",&"housing"]:
		if not check(CostLine.icon_of(kind) != null and CostLine.color_of(kind) != Color.WHITE,"%s needs an icon and a colour" % kind): return false
	return true
