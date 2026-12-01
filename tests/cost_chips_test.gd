extends SceneTree
## Cost chips (docs/COST_CHIPS.md): a priced tile on the command card shows one chip for each part of its price, in
## the order the price is worded, housing last; a part the payer is short of is red, the rest are not. Tiles with no
## price have none, the chips fit the tile, they hide with the card, and they are not redrawn while nothing changes.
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
func chips(tile: String) -> Array:
	return hud.cost_chips.chips_of(tile)
func run() -> void:
	root.size = Vector2i(1280,900)
	if not await knights(): return
	if not await cyborgs(): return
	if not shapes(): return
	print("COST_CHIPS_TEST_PASSED")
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
		if pair[1] > 0: expected.append([pair[0],false])
	expected.append([&"housing",true])
	if not check(chips("TrainForester") == expected,"The Forester tile should show its price, housing red: %s, wanted %s" % [chips("TrainForester"),expected]): return false
	# The card's own tiles with no price have no chips.
	for tile in ["Move","Stop","StokeBrazier"]:
		if not check(chips(tile).is_empty(),"%s has no price, so no chips: %s" % [tile,chips(tile)]): return false
	# Short of Food too: the Food chip turns red as well, nothing else.
	keep.stockpile.set_amount(&"food",0)
	hud._process(0)
	for chip in chips("TrainForester"):
		if not check(chip[1] == (chip[0] in [&"food",&"housing"]),"Only Food and housing should be red: %s" % [chips("TrainForester")]): return false
	# A Marine at the Academy: Food, Iron and 2 housing, worded in that order, the Keep paying.
	game.selected_building = academy
	hud._process(0)
	var marine := str(hud.production_button_id(&"round_table_marine"))
	if not check(chips(marine) == [[&"food",true],[&"iron",false],[&"housing",true]],"The Marine tile: Food red, Iron held, housing red: %s" % [chips(marine)]): return false
	keep.stockpile.set_amount(&"food",500)
	hud._process(0)
	if not check(chips(marine) == [[&"food",false],[&"iron",false],[&"housing",true]],"With Food back, only housing is red: %s" % [chips(marine)]): return false
	# What is drawn: the shown tiles' chips at their places on the card.
	var drawn := false
	for entry in hud.cost_chips.shown:
		if entry[0] == Rect2(hud.card.get_node(marine).position,hud.card.get_node(marine).size): drawn = entry[1] == chips(marine)
	if not check(drawn,"The Marine tile's chips should be drawn over it: %s" % [hud.cost_chips.shown]): return false
	# Nothing changes, nothing is redrawn (docs/HUD_PERFORMANCE.md).
	await process_frame
	var draws := [0]
	hud.cost_chips.draw.connect(func(): draws[0] += 1)
	for frame in range(4):
		hud._process(0)
		await process_frame
	if not check(draws[0] == 0,"The chips should not be redrawn while nothing changes: %d draws" % draws[0]): return false
	keep.stockpile.set_amount(&"iron",0)
	hud._process(0)
	await process_frame
	if not check(draws[0] == 1 and chips(marine)[1] == [&"iron",true],"Running out of Iron should redraw once, with Iron red: %d draws, %s" % [draws[0],chips(marine)]): return false
	# The Build page hides the card, and its chips with it.
	hud.open_global_build()
	hud._process(0)
	if not check(not hud.cost_chips.is_visible_in_tree(),"The chips should hide with the card"): return false
	hud.close_build()
	return true

func cyborgs() -> bool:
	await fixture("res://scenes/maps/resource_skirmish.tscn")
	var depot = game.depot
	depot.energy = 0; depot.iron = 1000
	game.selected_building = depot
	hud._process(0)
	if not check(chips("PrintTruck") == [[&"energy",true],[&"iron",false]],"The Depot truck: Energy red, Iron held: %s" % [chips("PrintTruck")]): return false
	depot.energy = 1000
	hud._process(0)
	if not check(chips("PrintTruck") == [[&"energy",false],[&"iron",false]],"Paid for, no chip is red: %s" % [chips("PrintTruck")]): return false
	# Another selection: the Depot's chips go.
	game.selected_building = null
	for unit in get_nodes_in_group("units"): unit.set_selected(unit == game.get_node("Entities/Units/Infantry"))
	hud._process(0)
	if not check(chips("PrintTruck").is_empty() and hud.cost_chips.shown.is_empty(),"With the Depot unselected its chips should go: %s" % [hud.cost_chips.shown]): return false
	return true

## The chips fit a tile: four at full size, more made smaller, all inside it.
func shapes() -> bool:
	var CostChips = load("res://scripts/ui/cost_chips.gd")
	var tile := Rect2(100,50,46,46)
	for count in range(1,7):
		var rects: Array[Rect2] = CostChips.chip_rects(tile,count)
		if not check(rects.size() == count,"%d chips wanted" % count): return false
		for rect in rects:
			if not check(tile.encloses(rect),"%d chips: %s should be inside the tile %s" % [count,rect,tile]): return false
		if count <= 4 and not check(is_equal_approx(rects[0].size.x,CostChips.CHIP),"Up to four chips are full size"): return false
	for kind in CostChips.ICONS:
		if not check(CostChips.ICONS[kind] != null and CostChips.color_of(kind) != Color.WHITE,"%s needs an icon and a colour" % kind): return false
	return true
