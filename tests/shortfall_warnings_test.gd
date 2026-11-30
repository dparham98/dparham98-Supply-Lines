extends SceneTree
## Shortfall warnings (docs/SHORTFALL_WARNINGS.md): a refused unit says what is missing for either faction, a tile's
## cost includes its housing, builders that stop for want of resources warn once, and a Knights start on Two Lakes
## has a Keep that blocks its footprint with the camera starting on it.
func _initialize() -> void: call_deferred("run")
func check(ok: bool, message: String) -> bool:
	if not ok:
		push_error(message)
		quit(1)
	return ok
func run() -> void:
	if not await knights(): return
	if not await cyborgs(): return
	if not await knights_start(): return
	print("SHORTFALL_WARNINGS_TEST_PASSED")
	quit(0)

func knights() -> bool:
	var game = load("res://scenes/maps/arthurian_skirmish.tscn").instantiate()
	root.add_child(game)
	for frame in range(3): await process_frame
	for name in ["EnemyPlayer","KnightsPlayer","PlayerAI"]:
		var ai = game.get_node_or_null(name)
		if ai != null: ai.process_mode = Node.PROCESS_MODE_DISABLED
	game.set_process(false)
	var hud = game.get_node("Interface")
	hud.set_process(false)
	var keep = game.get_node("Entities/Buildings/Keep")
	var academy = game.get_node("Entities/Buildings/Academy")
	# The Arthurian start is over its housing (13 / 10), so a Forester is refused for housing alone, and the HUD
	# no longer covers that warning with one of its own.
	keep.stockpile.set_amount(&"food",500); keep.stockpile.set_amount(&"iron",500)
	game.selected_building = keep
	hud._process(0)
	hud.card.get_node("TrainForester").pressed.emit()
	if not check(game.message.begins_with("Can't train a Forester Maiden: ") and "more housing" in game.message and "build a House" in game.message and not "Keep needs" in game.message,"A Forester refused for housing should say so: %s" % game.message): return false
	if not check("· 1 housing" in hud.card.get_node("TrainForester").tooltip_text and "needs 4 more housing (13 / 10 used)" in hud.card.get_node("TrainForester").tooltip_text,"The Forester tile's cost should include its housing: %s" % hud.card.get_node("TrainForester").tooltip_text.replace("
"," | ")): return false
	# Short of Food as well: both are told.
	keep.stockpile.set_amount(&"food",0)
	hud.card.get_node("TrainWarhound").pressed.emit()
	if not check(game.message.begins_with("Can't train a Warhound: Keep needs ") and "more food" in game.message and "more housing" in game.message,"Both shortfalls should be told: %s" % game.message): return false
	# A unit at the Academy, short of Food: the paying Keep and the amount.
	game.selected_building = academy
	hud._process(0)
	var marine_tile: Button = hud.card.get_node(hud.production_button_id(&"round_table_marine"))
	if not check("· 2 housing" in marine_tile.tooltip_text,"The Marine tile's cost should include 2 housing: %s" % marine_tile.tooltip_text.replace("
"," | ")): return false
	marine_tile.pressed.emit()
	if not check(game.message.begins_with("Can't train a Round Table Marine: Keep needs ") and "more food" in game.message,"A Marine refused for Food should name the Keep and the Food: %s" % game.message): return false
	# A full queue.
	keep.stockpile.set_amount(&"food",500)
	var held: int = keep.queue
	keep.queue = keep.queue_limit
	keep.request_forester()
	if not check("queue is full" in game.message,"A full queue should be told: %s" % game.message): return false
	keep.queue = held

	# Builders stop on a House site with no Wood in the Keep: one warning in the line and the feed, not one a tick.
	var network = game.get_node("DepotNetwork")
	var plan: Node3D = null
	for r in range(14,40,3):
		for offset in [Vector3(r,0,0),Vector3(-r,0,0),Vector3(0,0,r),Vector3(0,0,-r)]:
			plan = network.queue_plan(keep.global_position+offset,&"house")
			if plan != null: break
		if plan != null: break
	if not check(plan != null,"No House site found near the Keep"): return false
	plan.set_process(false)
	keep.stockpile.set_amount(&"wood",0)
	var forester = game.get_node("Entities/Units").get_children().filter(func(u): return u.get("unit_stats") != null and u.unit_stats.unit_id == &"forester_maiden" and u.team == "player")[0]
	var alerts: int = game.alerts.size()
	var waited: String = plan.work(forester,5)
	if not check(waited.begins_with("Waiting for wood"),"The House should wait for Wood: %s" % waited): return false
	if not check(game.alerts.size() == alerts+1 and game.alerts[0].kind == "short" and "House site: builders stopped, needs " in game.alerts[0].text and "more wood" in game.alerts[0].text,"The stall should be one alert: %s" % str(game.alerts.slice(0,1))): return false
	if not check(game.message == game.alerts[0].text,"The stall should be in the message line too"): return false
	plan.work(forester,5)
	plan.work(forester,5)
	if not check(game.alerts.size() == alerts+1,"A stall is told once, not every tick"): return false
	# It goes on with Wood, then stops again when it runs out: a new stall, a new warning.
	keep.stockpile.set_amount(&"wood",5)
	if not check(plan.work(forester,5).is_empty() and not plan.stall_told,"The House should go on with Wood"): return false
	plan.work(forester,5)
	if not check(game.alerts.size() == alerts+2,"A second stall should be told again"): return false
	game.queue_free()
	await process_frame
	await process_frame
	return true

func cyborgs() -> bool:
	var game = load("res://scenes/maps/resource_skirmish.tscn").instantiate()
	root.add_child(game)
	for frame in range(3): await process_frame
	var ai = game.get_node_or_null("EnemyPlayer")
	if ai != null: ai.process_mode = Node.PROCESS_MODE_DISABLED
	game.set_process(false)
	var depot = game.depot
	depot.energy = 0
	if not check(not depot.request_truck() and game.message.begins_with("Can't print a Depot truck: %s needs " % depot.name) and "more energy" in game.message,"A Depot truck refused should say what is short: %s" % game.message): return false
	if not check(not depot.request_cargo() and game.message.begins_with("Can't print a Cargo vehicle: ") and "more energy" in game.message,"A Cargo vehicle refused should say what is short: %s" % game.message): return false
	game.queue_free()
	await process_frame
	await process_frame
	return true

func knights_start() -> bool:
	var setup = root.get_node("MatchSetup")
	# The headless window is tiny and its pointer rests on an edge: edge panning is off, so the start view stays put.
	node_added.connect(func(node: Node):
		if node.name == "CameraRig" and node.get("edge_pan_enabled") != null:
			node.edge_pan_enabled = false
			node.confine_cursor = false)
	setup.start("ai",&"arthurian_knights",&"cyborgs")
	# The match loads behind the loading screen (docs/LOADING_SCREEN.md).
	for frame in range(1200):
		if not setup.loading: break
		await process_frame
	for frame in range(4): await process_frame
	var game = current_scene
	var keep: Node3D = game.depot
	if not check(keep != null and keep.is_in_group("keeps") and keep.cells.size() == 100,"The West start should hold the player's Keep"): return false
	var ground = keep.ground
	var held := 0
	for cell in keep.cells:
		if ground.tiles[cell.y*ground.grid_size.x+cell.x].occupied_by == keep._key() and not ground.can_traverse(cell) and ground.navigation_grid.is_point_solid(cell): held += 1
	if not check(held == 100,"Every cell under the Keep should block units: %d of 100" % held): return false
	var centre = ground.get_tile_at_position(keep.global_position)
	if not check(keep.cells.has(centre),"The Keep's footprint should lie under the Keep"): return false
	for unit in get_nodes_in_group("units"):
		if unit.team == "player" and not check(unit.global_position.distance_to(keep.global_position) < 20.0,"%s should start beside the Keep" % unit.name): return false
	var rig = game.get_node("CameraRig")
	var focus: Vector3 = rig._focus_target+rig.uncovered_offset(rig.default_zoom)
	if not check(focus.distance_to(keep.global_position) < 0.5,"The camera should start on the player's Keep, not %s" % focus): return false
	setup.configured = false
	return true
