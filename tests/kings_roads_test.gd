extends SceneTree
# Headless (King's Roads, item 7 of the Round 3 handoff; docs/KINGS_ROADS.md):
# - A road laid between two Keeps follows open land, is 3 cells wide and costs 1 Wood for each 2 m of new road, paid
#   by a Keep covering an end. Road already laid is free; buildings can't stand on a road.
# - A friendly Round Table Marine goes 5.2 m/s on it (4.0 x 1.3); an enemy one stays at 4.0; a Hearth-Wain goes
#   7.5 m/s. Friendly routes beside the road take it; the enemy's don't. The unit card's Speed shows the road speed
#   while the unit stands on its side's road ("5.2 · road"), and its own speed off it (play-test of 2026-12-10).
# - Refusals: no covering Keep, not enough Wood, unexplored land (Two Lakes with fog).
# - The HUD: a Knights-only Road tile on key D arms the tool; two clicks lay a road; the guide shows LAY ROAD.
var game: Node3D
var network: Node
var roads: RoadNetwork
var ground: Node3D
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
func open(path: String, keep_fog := false) -> void:
	if is_instance_valid(game): game.free()
	game = load(path).instantiate()
	root.add_child(game)
	for frame in range(3): await process_frame
	network = game.get_node("DepotNetwork")
	roads = game.get_node("RoadNetwork")
	ground = game.ground
	game.set_process(false)
	game.get_node("Interface").set_process(false)
	roads.set_process(false)
	for name in ["EnemyPlayer","KnightsPlayer","PlayerAI"]:
		var ai = game.get_node_or_null(name)
		if ai != null: ai.set_process(false)
	for group in ["units","depots","production_buildings","farms","houses","energy_generators","mines"]:
		for node in get_nodes_in_group(group): node.set_process(false)
	for fog in get_nodes_in_group("fog_of_war"):
		if keep_fog: fog.set_process(false)
		else: fog.free()
func keep_of(team: String) -> Node3D:
	for node in get_nodes_in_group("keeps"):
		if node.team == team: return node
	return null
func spawn(scene: String, team: String, cell: Vector2i) -> Node3D:
	var unit = load(scene).instantiate()
	unit.team = team
	game.get_node("Entities/Units").add_child(unit)
	unit.set_process(false)
	for claimed in unit._claimed.duplicate(): unit._release(claimed)
	unit._stop_route()
	unit.grid_position = ground.nearest_actor_cell(cell,unit.mobility_layer(),unit._owner_key())
	unit.global_position = ground.tile_to_world(unit.grid_position)
	unit._claim(unit.grid_position)
	return unit
func step(unit: Node3D, seconds: float) -> void:
	var t := 0.0
	while t < seconds:
		unit._process(1.0/30)
		t += 1.0/30
## The unit's speed over `seconds` of walking, once it has had `settle` seconds to set off.
func walked_speed(unit: Node3D, settle: float, seconds: float) -> float:
	step(unit,settle)
	var from: Vector3 = unit.global_position
	step(unit,seconds)
	return Vector2(unit.global_position.x-from.x,unit.global_position.z-from.z).length()/seconds
func centre_open(a: Vector2i, b: Vector2i) -> bool:
	var run := Vector2(b-a)
	for i in range(ceili(run.length()*4.0)+1):
		var at: Vector2 = Vector2(a)+run*i/maxf(1.0,ceilf(run.length()*4.0))
		if not ground.land_open(Vector2i(at.round())): return false
	return true
func road_share(path: Array[Vector2i], team: String) -> float:
	if path.is_empty(): return 0.0
	return float(path.filter(func(cell): return ground.is_road(cell,team)).size())/path.size()
func run() -> void:
	if not await laying(): return
	if not await refusals(): return
	if not await hud_tool(): return
	if not await unexplored(): return
	print("KINGS_ROADS_TEST_PASSED")
	quit(0)
## A second Keep 60 m from the first, a road between them, and units on it.
func laying() -> bool:
	await open("res://scenes/maps/arthurian_skirmish.tscn")
	var rules: KnightsRules = KnightHousing.rules()
	if not check(is_equal_approx(rules.road_wood_per_metre,0.5) and rules.road_width == 3 and is_equal_approx(rules.road_speed_scale,1.3) and is_equal_approx(rules.road_path_weight,0.75),"knights_rules.tres: 0.5 Wood a metre, 3 cells wide, 1.3x speed, 0.75 path weight"): return false
	var home := keep_of("player")
	var far: Node3D = null
	for d in [60.0,55.0,65.0,50.0]:
		for angle in range(0,360,15):
			var point: Vector3 = home.global_position+Vector3.FORWARD.rotated(Vector3.UP,deg_to_rad(angle))*d
			if network.keep_site_refusal(point,"player").is_empty():
				far = network.found_keep(point,"player")
				break
		if far != null: break
	if not check(far != null,"A second Keep should stand 50-65 m from the first"): return false
	far.set_process(false)
	home.stockpile.set_amount(&"wood",500)
	far.stockpile.set_amount(&"wood",0)
	var a := roads.snap(home.global_position)
	var b := roads.snap(far.global_position)
	var line: Array[Vector2i] = roads.route(a,b)
	if not check(line.size() >= 2 and line.front() == a and line.back() == b,"Open land should join the two Keeps"): return false
	if not check(line.size() <= 8,"The road is pulled into a few straight runs, not cell by cell (%d corners: %s)" % [line.size(),str(line)]): return false
	var metres := 0.0
	for i in range(1,line.size()):
		metres += Vector2(line[i]-line[i-1]).length()
		if not check(centre_open(line[i-1],line[i]),"Each straight run's centre lies on open land"): return false
	var cost := roads.cost_of(line,"player")
	if not check(cost == ceili(metres/2.0-0.0001) and cost >= 15,"A road costs 1 Wood for each 2 m: %d Wood for %.1f m" % [cost,metres]): return false
	if not check(roads.refusal(line,"player").is_empty() and roads.payer_for(line,"player") == home,"The Keep holding the Wood, whose range covers the start, pays"): return false
	var built := Time.get_ticks_usec()
	var paid := roads.build(home.global_position,far.global_position,"player")
	print("first road laid (with the team's route grid) in %.1f ms" % ((Time.get_ticks_usec()-built)/1000.0))
	if not check(paid == cost and home.stockpile.amount(&"wood") == 500-cost,"Laying it should take %d Wood from the Keep (paid %d)" % [cost,paid]): return false
	var cells: Array[Vector2i] = roads.cells_of(line)
	if not check(cells.all(func(cell): return ground.is_road(cell,"player")) and cells.size() >= metres*2.0,"The open land within 1.5 m of the road's line is the player's road (%d cells for %.0f m)" % [cells.size(),metres]): return false
	# The longest straight run, for walking and building beside.
	var longest: Array = []
	for run in RoadNetwork.runs(line):
		if longest.is_empty() or Vector2(run[1]-run[0]).length() > Vector2(longest[1]-longest[0]).length(): longest = run
	var along := Vector2(longest[1]-longest[0]).normalized()
	var mid_cell := Vector2i((Vector2(longest[0])+Vector2(longest[1]))*0.5)
	if not check(not ground.has_roads("enemy") and ground.road_team(mid_cell) == "player","The road is the player's alone"): return false
	if not check(roads.get_node("Laid").get_child_count() == RoadNetwork.runs(line).size() and roads.get_node("Laid").get_child_count() > 0,"Each straight run is a copy of the saved road segment"): return false
	var piece: Node3D = roads.get_node("Laid").get_child(0)
	if not check(piece.scene_file_path == "res://scenes/gameplay/road_segment.tscn" and piece.get_node("Strip").visible,"The road segment is the saved scene"): return false
	# Laid road is free; buildings can't stand on it.
	if not check(roads.cost_of(line,"player") == 0 and roads.refusal(line,"player").contains("road already"),"Road already laid costs nothing and isn't laid again"): return false
	if not check(not ground.is_footprint_valid(mid_cell-Vector2i(1,1),Vector2i(3,3)) and not ground.is_footprint_valid(mid_cell,Vector2i.ONE),"Nothing is built on a road"): return false
	# On the road: a friendly Marine goes 5.2 m/s, an enemy one 4.0, a Hearth-Wain 7.5.
	var marine := spawn("res://scenes/gameplay/round_table_marine.tscn","player",mid_cell)
	if not check(is_equal_approx(marine.move_speed,4.0) and is_equal_approx(marine.road_scale(),1.3),"A Round Table Marine walks 4.0 m/s, 1.3x on its road (%.2f)" % marine.road_scale()): return false
	var foe := spawn("res://scenes/gameplay/round_table_marine.tscn","enemy",mid_cell+Vector2i(roundi(along.x*3.0),roundi(along.y*3.0)))
	if not check(is_equal_approx(foe.road_scale(),1.0),"The enemy's Marine gets nothing from the player's road"): return false
	var wain := spawn("res://scenes/gameplay/hearth_wain.tscn","player",mid_cell-Vector2i(roundi(along.x*4.0),roundi(along.y*4.0)))
	if not check(is_equal_approx(wain.move_speed*wain.road_scale(),7.5),"A Hearth-Wain goes 7.5 m/s on its road (%.2f)" % (wain.move_speed*wain.road_scale())): return false
	var hud = game.get_node("Interface")
	var card_speed := func(unit: Node3D) -> String:
		hud.update_unit_sections(unit,unit.team != "player")
		return hud.context.get_node("Stats/V1").text
	for pair in [[marine,"5.2 · road"],[foe,"4.0"],[wain,"7.5 · road"]]:
		if not check(card_speed.call(pair[0]) == pair[1],"The card should show %s's Speed on the road as %s (%s)" % [pair[0].name,pair[1],card_speed.call(pair[0])]): return false
	wain.queue_free(); foe.queue_free()
	await process_frame
	# Walking along the road's longest straight run.
	if not check(Vector2(longest[1]-longest[0]).length() >= 16.0,"The road should have a straight run of 16 m or more to walk"): return false
	for cell in marine._claimed.duplicate(): marine._release(cell)
	marine.grid_position = longest[0]; marine.global_position = ground.tile_to_world(longest[0]); marine._claim(longest[0])
	marine.command_move(ground.tile_to_world(longest[1]))
	var speed := walked_speed(marine,1.0,1.2)
	if not check(absf(speed-5.2) < 0.25,"A friendly Marine should walk the road at 5.2 m/s (%.2f)" % speed): return false
	marine.queue_free()
	await process_frame
	var enemy := spawn("res://scenes/gameplay/round_table_marine.tscn","enemy",longest[0])
	enemy.command_move(ground.tile_to_world(longest[1]))
	speed = walked_speed(enemy,1.0,1.2)
	if not check(absf(speed-4.0) < 0.2,"An enemy Marine should walk the player's road at 4.0 m/s (%.2f)" % speed): return false
	enemy.queue_free()
	await process_frame
	# Routes: from beside the road's start to beside its end, the player's take the road and the enemy's don't.
	var side := Vector2(-along.y,along.x)*5.0
	var near_end := Vector2(longest[0])+along*2.0
	var far_end := Vector2(longest[1])-along*2.0
	var from := Vector2i((near_end+side).round())
	var to := Vector2i((far_end+side).round())
	if not (ground.can_traverse(from) and ground.can_traverse(to)):
		from = Vector2i((near_end-side).round()); to = Vector2i((far_end-side).round())
	if not check(ground.can_traverse(from) and ground.can_traverse(to) and not ground.is_road(from,"player"),"There should be open land beside the road at both ends"): return false
	var timer := Time.get_ticks_usec()
	var ours: Array[Vector2i] = ground.actor_path(from,to,MobilityRules.Layer.GROUND,"","player")
	print("route beside the road planned in %.2f ms" % ((Time.get_ticks_usec()-timer)/1000.0))
	var theirs: Array[Vector2i] = ground.actor_path(from,to,MobilityRules.Layer.GROUND,"","enemy")
	if not check(road_share(ours,"player") > 0.6 and road_share(theirs,"player") < road_share(ours,"player"),"The player's route should take the road (%.0f%% on it), the enemy's less (%.0f%%)" % [road_share(ours,"player")*100,road_share(theirs,"player")*100]): return false
	# And a friendly Marine walking that trip gets there sooner than an enemy one.
	var walkers := {}
	for team in ["player","enemy"]:
		var unit := spawn("res://scenes/gameplay/round_table_marine.tscn",team,from)
		if team == "player" and not check(card_speed.call(unit) == "4.0","Off the road the card should show the Marine's own Speed, 4.0 (%s)" % card_speed.call(unit)): return false
		unit.command_move(ground.tile_to_world(to))
		var t := 0.0
		while t < 40.0 and unit.global_position.distance_to(ground.tile_to_world(to)) > 1.0:
			unit._process(1.0/30); t += 1.0/30
		walkers[team] = t
		unit.queue_free()
		await process_frame
	if not check(walkers.player < walkers.enemy-0.5,"A friendly Marine should get there sooner by the road (%.1f s against %.1f s)" % [walkers.player,walkers.enemy]): return false
	print("beside the road, end to end: friendly %.1f s, enemy %.1f s" % [walkers.player,walkers.enemy])
	return true
## Roads the Keeps can't pay for.
func refusals() -> bool:
	var home := keep_of("player")
	var out: Vector3 = Vector3.ZERO
	# Open land well outside every Keep's range.
	for d in [120.0,140.0,100.0,160.0]:
		for angle in range(0,360,20):
			var point: Vector3 = home.global_position+Vector3.FORWARD.rotated(Vector3.UP,deg_to_rad(angle))*d
			var cell := roads.snap(point)
			if cell == RoadNetwork.NONE: continue
			if get_nodes_in_group("keeps").all(func(keep): return keep.global_position.distance_to(point) > SupplySource.radius(keep)+12.0):
				out = point; break
		if out != Vector3.ZERO: break
	if not check(out != Vector3.ZERO,"There should be open land outside every Keep's range"): return false
	var a := roads.snap(out)
	var b := roads.snap(out+Vector3(10,0,0))
	if b == RoadNetwork.NONE: b = roads.snap(out+Vector3(0,0,10))
	var line: Array[Vector2i] = roads.route(a,b)
	if not check(roads.refusal(line,"player").contains("Keep's range"),"A road with no Keep covering an end is refused: %s" % roads.refusal(line,"player")): return false
	# A road run on from the end of one the Keep paid for is the Keep's to pay for too, beyond its range.
	var chained := false
	for angle in range(0,360,30):
		var dir := Vector3.FORWARD.rotated(Vector3.UP,deg_to_rad(angle))
		var points: Array[Vector3] = [home.global_position+dir*30.0,home.global_position+dir*50.0,home.global_position+dir*70.0]
		if points.any(func(point): return roads.snap(point) == RoadNetwork.NONE): continue
		if get_nodes_in_group("keeps").any(func(keep): return keep != home and points.any(func(point): return keep.global_position.distance_to(point) < SupplySource.radius(keep)+12.0)): continue
		if roads.build(home.global_position,points[0],"player") < 0: continue
		var wood: int = home.stockpile.amount(&"wood")
		var next: Array[Vector2i] = roads.route(roads.snap(points[0]),roads.snap(points[1]))
		var next_from: Vector3 = ground.tile_to_world(next.front())
		var next_to: Vector3 = ground.tile_to_world(next.back())
		if not check(not SupplySource.covers(home,next_from,"player") and not SupplySource.covers(home,next_to,"player"),"The next stretch lies beyond the Keep's range"): return false
		if not check(roads.refusal(next,"player").is_empty() and roads.payer_for(next,"player") == home,"The Keep whose road it joins pays for it: %s" % roads.refusal(next,"player")): return false
		var paid := roads.build(points[0],points[1],"player")
		var paid_more := roads.build(points[1],points[2],"player")
		chained = paid > 0 and paid_more > 0 and home.stockpile.amount(&"wood") == wood-paid-paid_more
		break
	if not check(chained,"A road should run on, bit by bit, 70 m out from the Keep that pays"): return false
	# Short of Wood.
	var near := roads.snap(home.global_position+Vector3(0,0,-16))
	var line2: Array[Vector2i] = roads.route(roads.snap(home.global_position),near)
	home.stockpile.set_amount(&"wood",0)
	if not check(roads.cost_of(line2,"player") > 0 and roads.refusal(line2,"player").begins_with("Needs"),"A Keep without the Wood can't pay: %s" % roads.refusal(line2,"player")): return false
	if not check(roads.build(home.global_position,home.global_position+Vector3(0,0,-16),"player") == -1,"and nothing is laid"): return false
	home.stockpile.set_amount(&"wood",500)
	return true
## Build → Road on the HUD: the Knights' tile on D, arming, two clicks, the guide.
func hud_tool() -> bool:
	var hud = game.get_node("Interface")
	var events: Array = InputMap.action_get_events("build_road")
	if not check(events.size() == 1 and events[0].physical_keycode == KEY_D,"Build → Road is on D"): return false
	hud.open_global_build()
	var tile: Button = hud.build_menu.get_node("Actions/Road")
	if not check(tile.visible and not hud.build_menu.get_node("Actions/Depot").visible,"A Knights player's Build page shows Road (and not the Cyborg Depot, also on D)"): return false
	if not check(tile.shortcut.events[0].action == &"build_road" and tile.icon.resource_path.ends_with("knights/sl_build_road.png"),"The tile's shortcut is build_road and its card the cobalt Road card"): return false
	if not check(tile.tooltip_text.begins_with("King's Road [D]") and tile.tooltip_text.contains("1 W per 2 m") and tile.tooltip_text.contains("30% faster"),"The tile says what a road costs and does: %s" % tile.tooltip_text): return false
	tile.pressed.emit()
	if not check(game.placing_road and game.armed(),"The Road tile arms the road tool"): return false
	hud.update_guide()
	if not check(hud.get_node("Bottom/Body/Row/Guide").visible and hud.get_node("Bottom/Body/Row/Guide/Body/Title").text == "LAY ROAD","The guide shows LAY ROAD"): return false
	var home := keep_of("player")
	var wood: int = home.stockpile.amount(&"wood")
	var from := home.global_position+Vector3(-14,0,6)
	var first: Dictionary = roads.click(from)
	if not check(not first.laid and roads.start != RoadNetwork.NONE and roads.step() >= 1,"The first click sets where the road starts: %s" % first.text): return false
	roads.cursor = from+Vector3(-12,0,0)
	roads.follow(roads.cursor)
	hud.update_guide()
	if not check(roads.status().contains("WOOD") and roads.get_node("Preview").get_child_count() > 0,"The planned road follows the cursor with its cost: %s" % roads.status()): return false
	var second: Dictionary = roads.click(from+Vector3(-12,0,0),true)
	if not check(second.laid and home.stockpile.amount(&"wood") < wood and roads.start != RoadNetwork.NONE,"Shift-click lays the road and goes on from its end: %s" % second.text): return false
	game.cancel_armed()
	if not check(not game.placing_road and roads.start == RoadNetwork.NONE and roads.plan.is_empty(),"Esc stops laying road and drops the start"): return false
	# A Cyborg player has no Road tile.
	return true
## On Two Lakes with fog, a road may not end on land the side hasn't seen.
func unexplored() -> bool:
	var setup = root.get_node("MatchSetup")
	setup.configured = true
	setup.mode = "ai"
	setup.map_id = "two_lakes"
	setup.factions = {"player": &"arthurian_knights", "enemy": &"cyborgs"}
	await open(setup.map_path(),true)
	setup.configured = false
	var keep := keep_of("player")
	var fog: Node = game.fog_of_war()
	if not check(keep != null and fog != null,"Two Lakes should give the Knights a Keep and keep its fog"): return false
	keep.stockpile.set_amount(&"wood",1000)
	var dark = null
	for d in [70.0,90.0,110.0]:
		for angle in range(0,360,20):
			var point: Vector3 = keep.global_position+Vector3.FORWARD.rotated(Vector3.UP,deg_to_rad(angle))*d
			var cell := roads.snap(point)
			if cell != RoadNetwork.NONE and not fog.explored_by("player",ground.tile_to_world(cell)): dark = point; break
		if dark != null: break
	if not check(dark != null,"There should be unexplored open land near the Knights' Keep"): return false
	var line: Array[Vector2i] = roads.route(roads.snap(keep.global_position),roads.snap(dark))
	if not check(line.size() >= 2 and roads.refusal(line,"player").contains("explored"),"A road into unexplored land is refused: %s" % roads.refusal(line,"player")): return false
	if not check(roads.build(keep.global_position,dark,"player") == -1 and not ground.has_roads("player"),"and nothing is laid"): return false
	# The Cyborgs' Build page has no Road tile.
	var hud = game.get_node("Interface")
	if not check(hud.knights_build(),"The Knights play at home here"): return false
	setup.configured = true
	setup.factions = {"player": &"cyborgs", "enemy": &"cyborgs"}
	hud.open_global_build()
	var hidden: bool = not hud.build_menu.get_node("Actions/Road").visible
	setup.configured = false
	if not check(hidden,"A Cyborg player's Build page has no Road tile"): return false
	return true
