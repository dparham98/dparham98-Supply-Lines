extends SceneTree
## Item 5 of the round-3 HUD plan (docs/HUD_READOUTS.md):
## - map extras: status badges over units, the Stimulus mark on a Sentinel's mana bar, the raw-material ceiling mark on
##   storage bars, and the line from a selected construction plan to what pays for it (none from a finished
##   building, since the play-test of 2026-12-01);
## - hub pills at the top left for your Keeps, Depots and pitched Hearth-Wains;
## - a group's mode: a pill per unit type in place of the name line, mana and fuel under the portraits' health, and the
##   group's summary at the top of the Context column.
var game: Node3D
var hud: CanvasLayer
var overlay: Control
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
	overlay = hud.get_node("MapOverlay")
## Selects exactly `units` (the HUD's group follows the units' own selected flags).
func select(units: Array) -> void:
	game.selected_building = null
	for unit in get_nodes_in_group("units"): unit.set_selected(unit in units)
	hud._process(0.3)
func run() -> void:
	root.size = Vector2i(1600,900)
	if not await knights(): return
	if not await cyborgs(): return
	print("HUD_READOUTS_TEST_PASSED")
	quit(0)

func badge_names(node: Node3D) -> Array:
	return overlay.status_for(node).badges.map(func(badge): return badge[0])

func knights() -> bool:
	await fixture("res://scenes/maps/arthurian_skirmish.tscn")
	var keep = game.get_node("Entities/Buildings/Keep")
	var academy = game.get_node("Entities/Buildings/Academy")
	var sentinel = game.get_node("Entities/Units/GrailSentinel")
	var marine = game.get_node("Entities/Units/RoundTableMarine")
	var forester = game.get_node("Entities/Units/ForesterMaiden1")
	var hostile = game.get_node("Entities/Units/HostileInfantry1")
	# Badges: a Stimulus on the Marine, a Slow and Sundering on the enemy, none on the Forester.
	marine.apply_stimulus(5.0,0.25)
	hostile.apply_slow(5.0,0.6)
	if not check(badge_names(marine).has("stimulus") and not badge_names(forester).has("stimulus"),"A stimulated unit should wear the Stimulus badge: %s" % [badge_names(marine)]): return false
	if not check(badge_names(hostile).has("slow"),"A slowed enemy should wear the Slow badge: %s" % [badge_names(hostile)]): return false
	if not check(overlay.icons.has("stimulus") and overlay.icons.has("slow") and overlay.icons.has("sunder") and overlay.icons.has("camouflage"),"The overlay should know the badge icons"): return false
	# An enemy you can't see shows none.
	hostile.visible = false
	if not check(not badge_names(hostile).has("slow"),"An unseen enemy should show no badges"): return false
	hostile.visible = true
	# The Stimulus mark on the Sentinel's mana bar: its cost over its reserve.
	select([sentinel])
	var entry: Dictionary = overlay.status_for(sentinel)
	var wanted: float = float(sentinel.spell_cost("stimulus"))/sentinel.med_reserve_capacity
	if not check(entry.mana >= 0 and is_equal_approx(entry.mana_tick,wanted),"The Sentinel's mana bar should be marked at %.3f: %s" % [wanted,entry.mana_tick]): return false
	# A Keep's ceiling is its whole store: no mark.
	if not check(overlay.ceiling_ratio(keep) < 0,"A Keep's storage bar needs no ceiling mark"): return false
	# The line from a selected plan to the Keep it is pinned to; none from a finished building (docs/HUD_CONSOLE.md).
	var network = game.get_node("DepotNetwork")
	var plan: Node3D = null
	for radius in range(14,60,4):
		for offset in [Vector3(radius,0,0),Vector3(-radius,0,0),Vector3(0,0,radius),Vector3(0,0,-radius)]:
			if plan == null: plan = network.queue_plan(keep.global_position+offset,&"house",keep,true,false)
	if not check(plan != null,"A House plan should fit near the Keep"): return false
	game.selected_building = plan
	var line: Array = overlay.payer_line()
	if not check(line.size() == 2 and line[1].is_equal_approx(keep.global_position),"The plan should show its line to the Keep: %s" % [line]): return false
	plan.cancel()
	academy.source_friendly()
	game.selected_building = academy
	if not check(is_instance_valid(academy.assigned_depot) and overlay.payer_line().is_empty(),"A finished building shows no line to what pays for it"): return false
	game.selected_building = keep
	if not check(overlay.payer_line().is_empty(),"A Keep pays for itself: no line"): return false
	# Hub pills: the Keep, at the top left; the housing plaque is at the top right.
	game.selected_building = null
	hud._process(0.3)
	var ribbon: Control = hud.get_node("HubRibbon")
	var plaque: Control = hud.get_node("HousingPanel")
	if not check(ribbon.visible and hud.hub_nodes.size() >= 1 and hud.hub_nodes[0] == keep,"The ribbon should start with the Keep: %s" % [hud.hub_nodes]): return false
	if not check(ribbon.pills[0].text.ends_with("%") and ribbon.pills[0].picture != null,"The Keep's pill should be its picture and how full it is: %s" % [ribbon.pills[0]]): return false
	if not check(ribbon.position == Vector2(12,12) and (not plaque.visible or plaque.position.x > ribbon.position.x+ribbon.size.x),"The ribbon should take the top left, the housing plaque the top right: %s vs %s" % [ribbon.position,plaque.get_rect()]): return false
	if not check(ribbon.size.y > 0 and ribbon.size.x >= ribbon.pill_width(ribbon.pills[0]),"The ribbon should be as big as its pills: %s" % ribbon.size): return false
	# Clicking the pill selects the Keep; it then shows gold.
	select([marine])
	hud.select_hub(0,false)
	if not check(game.selected_building == keep and not marine.is_selected,"Clicking the Keep's pill should select the Keep alone"): return false
	hud._process(0.3)
	if not check(ribbon.pills[0].edge == hud.HUB_SELECTED,"The selected hub's pill should be gold"): return false
	# Under attack: red.
	game.selected_building = null
	game.mark_attacked(keep)
	hud._process(0.3)
	if not check(ribbon.pills[0].edge == overlay.RED and ribbon.pills[0].tip.contains("under attack"),"A hub under attack should be red: %s" % ribbon.pills[0].edge): return false
	game.attacked_at.clear()
	# Spectating: no ribbon.
	game.spectating = true
	hud._process(0.3)
	if not check(not ribbon.visible,"Spectating, the ribbon should hide"): return false
	game.spectating = false
	# A group: Sentinel, Marine and Forester. Type pills in place of the name line, the summary, the mana bar.
	select([sentinel,marine,forester])
	var types: Control = hud.get_node("Bottom/Body/Row/Info/Types")
	if not check(types.visible and types.pills.size() == 3 and not hud.get_node("Bottom/Body/Row/Info/Head").visible,"Three types: three pills in place of the name line (%d pills)" % types.pills.size()): return false
	if not check(types.pills.all(func(pill): return pill.text == "×1"),"Each type is one unit: %s" % [types.pills.map(func(p): return p.text)]): return false
	var summary: Label = hud.get_node("Bottom/Body/Row/Context/Group")
	var housing: int = KnightHousing.cost(&"grail_sentinel")+KnightHousing.cost(&"round_table_marine")+KnightHousing.cost(&"forester_maiden")
	if not check(summary.visible and summary.text.begins_with("3 units · %d housing" % housing),"The summary should count units and housing: '%s'" % summary.text): return false
	var casts: int = int(sentinel.med_reserve/sentinel.spell_cost("stimulus"))
	if not check(summary.text.contains("Casts ready · Stimulus %d" % casts) and summary.text.contains("Mist"),"The summary should count the Sentinel's casts: '%s'" % summary.text): return false
	var sentinel_slot: int = hud.portrait_units.find(sentinel)
	var under: ColorRect = hud.portraits.get_child(sentinel_slot).get_node("Under")
	if not check(under.visible and under.get_node("Fill").color == overlay.MANA,"The Sentinel's portrait should show its mana under its health"): return false
	var marine_slot: int = hud.portrait_units.find(marine)
	if not check(not hud.portraits.get_child(marine_slot).get_node("Under").visible,"A Marine has no mana or fuel bar"): return false
	# Clicking a type pill moves the card to that type.
	var marine_type: int = hud.group_types.find(marine.scene_file_path)
	hud.pick_type(marine_type,false)
	hud._process(0.3)
	if not check(get_root().get_node("SelectionManager").primary_type == marine.scene_file_path and types.pills[marine_type].edge == hud.HUB_SELECTED,"Clicking the Marine pill should put the Marine on the card"): return false
	# Wounded units are counted.
	marine.health -= 10
	hud._process(0.3)
	if not check(summary.text.contains("1 wounded"),"The summary should count the wounded: '%s'" % summary.text): return false
	# One type: no pills, the name line is back, the summary stays.
	select([forester,game.get_node("Entities/Units/ForesterMaiden2")])
	if not check(not types.visible and hud.get_node("Bottom/Body/Row/Info/Head").visible and summary.visible,"One type: the name line, no pills"): return false
	# One unit: no summary.
	select([forester])
	if not check(not summary.visible and not types.visible,"One unit: no group summary"): return false
	return true

func cyborgs() -> bool:
	await fixture("res://scenes/maps/resource_skirmish.tscn")
	var depot = game.depot
	# A Depot's Iron, Wood and Coal stop at 1,400 of its 2,000: the mark sits after its Energy.
	var ratio: float = overlay.ceiling_ratio(depot)
	if not check(ratio > 0 and is_equal_approx(ratio,float(depot.raw_ceiling())/depot.stockpile.capacity),"The Depot's ceiling should be %d / %d: %.3f" % [depot.raw_ceiling(),depot.stockpile.capacity,ratio]): return false
	var mark: float = overlay.tick_at(depot.stockpile,ratio)
	var expected: float = float(depot.energy)/depot.stockpile.capacity+ratio
	if not check((expected >= 1.0 and mark < 0) or is_equal_approx(mark,expected),"The mark should come after the Energy: %.3f, wanted %.3f" % [mark,expected]): return false
	depot.energy = 0
	game.selected_building = depot
	hud._process(0.3)
	var tick = hud.storage_panel.get_node("Storage/Track/Tick")
	if not check(is_equal_approx(tick.mark,ratio),"The storage panel should mark the ceiling at %.3f: %.3f" % [ratio,tick.mark]): return false
	# The Depot's pill: amber once its raw materials reach the ceiling.
	game.selected_building = null
	depot.stockpile.set_amount(&"iron",depot.raw_ceiling())
	hud._hubs_wait = 0.0
	hud._process(0.3)
	var ribbon: Control = hud.get_node("HubRibbon")
	if not check(hud.hub_nodes.has(depot) and ribbon.pills[hud.hub_nodes.find(depot)].edge == overlay.AMBER,"A Depot at its ceiling should be amber: %s" % [ribbon.pills]): return false
	if not check(ribbon.pills[hud.hub_nodes.find(depot)].tip.contains("ceiling"),"Its hint should say so: '%s'" % ribbon.pills[0].tip): return false
	# The truck's fuel under its portrait in a group, green when full.
	var truck = game.get_node("Entities/Units/StarterTruck")
	var infantry = game.get_node("Entities/Units/Infantry")
	select([truck,infantry])
	var slot: int = hud.portrait_units.find(truck)
	if truck.fuel_active():
		var under: ColorRect = hud.portraits.get_child(slot).get_node("Under")
		if not check(under.visible and under.get_node("Fill").anchor_right > 0,"The truck's fuel should show under its portrait"): return false
	# No Knights: no housing in the summary.
	var summary: Label = hud.get_node("Bottom/Body/Row/Context/Group")
	if not check(summary.text.begins_with("2 units\n") or summary.text == "2 units","A Cyborg group has no housing: '%s'" % summary.text): return false
	return true
