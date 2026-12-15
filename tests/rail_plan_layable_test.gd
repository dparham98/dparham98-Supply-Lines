extends SceneTree
# Headless, on Two Lakes: the player is only suggested track that can all be laid (docs/RAIL_PLANNING.md). The router
# works out a move's cells once per lattice phase, and a tile centre on a piece's edge can round either way, so a
# search could find a piece whose own cells, as the laid piece works them out, touch blocked ground: laying the plan
# then left a gap ("1 could not be laid"). Such pieces are now searched round, as the enemy player's track is.
# The case: two build sites north-east of the West start, whose shortest track ran along z = -60 with a piece whose
# own cells touch the mountain at x -155 to -153.
var game: Node3D
var rails: Node
var network: Node
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
func unlayable() -> Array:
	return rails.pending.filter(func(entry): return not rails.ground_clear(rails.cells_for(entry.kind,entry.transform)))
func pieces_text() -> String:
	return ", ".join(rails.pending.map(func(entry): return "%s@%s" % [entry.kind,entry.transform.origin]))
func run() -> void:
	game = load("res://scenes/maps/lakes_skirmish.tscn").instantiate()
	root.add_child(game)
	for frame in range(3): await process_frame
	game.set_process(false)
	rails = game.get_node("RailNetwork")
	rails.set_process(false)
	network = game.get_node("DepotNetwork")
	var depot: Node3D = game.depot
	depot.set_process(false)
	depot.storage_capacity = 100000; depot.iron = 50000; depot.energy = 50000
	for unit in get_nodes_in_group("units"): unit.set_process(false)
	var one = network.queue_plan(Vector3(-168.5,0,-53.5),&"generator",null,false,false)
	var two = network.queue_plan(Vector3(-113.5,0,-47.5),&"generator",null,false,false)
	if not check(one != null and two != null,"The two build sites could not be planned"): return
	# The piece the search used to take: its own cells touch the mountain.
	# (With the 6 m straight, slide a straight along z = -60 to the first spot whose cells touch the mountain.)
	var old_piece := Transform3D(Basis.from_euler(Vector3(0,PI/2,0)),Vector3(-156,0,-60))
	for z in [-60.0,-59.0,-58.0,-57.0]:
		var candidate := Transform3D(Basis.from_euler(Vector3(0,PI/2,0)),Vector3(-156,0,z))
		if not rails.ground_clear(rails.cells_for("straight",candidate)): old_piece = candidate; break
	if not check(not rails.ground_clear(rails.cells_for("straight",old_piece)),"A straight near z = -60 should touch the mountain"): return
	# Suggested at once: every piece can be laid, and all of them are.
	rails.pick_target(one)
	var said: String = rails.pick_target(two)
	if not check(not rails.pending.is_empty(),"Track between the sites should be suggested: "+said): return
	if not check(unlayable().is_empty(),"Every suggested piece should be layable: %s" % pieces_text()): return
	var planned: int = rails.pending.size()
	var laid: Array[Node3D] = rails.commit_plan()
	if not check(laid.size() == planned and not game.message.contains("could not be laid"),"The whole plan should be laid: %d of %d, %s" % [laid.size(),planned,game.message]): return
	for piece in laid:
		rails.unregister(piece,true)
		piece.queue_free()
	await process_frame
	# Found a slice a frame while the track follows the cursor: the same.
	rails.drop_route()
	rails.pick_target(one)
	rails.pick_target(two)
	var at_once: Array = rails.pending.map(func(entry): return [entry.kind,entry.transform.origin.snapped(Vector3.ONE*0.01)])
	rails.route_via = Vector3(-150,0,-56)
	rails._drag_tried = null
	rails._follow_left = 0.0
	var calls := 0
	# Back over a site's ring the cursor asks for the shortest track again, searched over the next frames.
	while calls < 2000:
		rails.follow_cursor(one.global_position,1.0/60)
		calls += 1
		if rails._follow_search.is_empty() and rails.route_via == null: break
	var followed: Array = rails.pending.map(func(entry): return [entry.kind,entry.transform.origin.snapped(Vector3.ONE*0.01)])
	if not check(unlayable().is_empty(),"Every piece the cursor's search suggests should be layable: %s" % pieces_text()): return
	if not check(followed == at_once,"Following the cursor should end with the same track as at once: %s" % pieces_text()): return
	if not check(rails._router.forbidden.is_empty(),"The forbidden moves should be cleared once a search is done"): return
	print("RAIL_PLAN_LAYABLE_TEST_PASSED")
	quit(0)
