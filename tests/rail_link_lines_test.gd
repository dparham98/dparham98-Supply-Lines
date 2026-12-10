extends SceneTree
# Headless: two lines of track can be picked and linked (docs/RAIL_PLANNING.md, Lines in step; asked for on
# 2026-12-06). Track keeps its lattice class (x and z each even or odd, as a straight moves two steps and a curve five
# and five), so lines of different class can never meet. Track between two buildings now keeps to one class: a line from
# the Depot and a line between two build sites 40 m beside it are in step, a click on each suggests the track between
# them, and once laid they are one line. Track of another class is turned down at once, saying why.
var game: Node3D
var rails: Node
var network: Node
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
func site_near(point: Vector3) -> Node3D:
	for r in range(0,24,3):
		for offset in [Vector3(r,0,0),Vector3(-r,0,0),Vector3(0,0,r),Vector3(0,0,-r)]:
			var plan = network.queue_plan(point+offset,&"generator",null,false,false)
			if plan != null: return plan
	return null
## Lays the suggested track from `from` to `to`, or returns [] when none is suggested.
## A suggested piece whose own cells round onto blocked ground is not laid (rail_router.gd, forbidden), which would leave
## a gap in the line. As the enemy player does, such a line is taken up and searched again with that piece's cells
## kept clear of; the player's planner itself does not do this yet.
func lay(from: Node3D, to: Node3D) -> Array[Node3D]:
	var laid: Array[Node3D] = []
	for attempt in range(3):
		rails.drop_route()
		rails.pick_target(from)
		rails.pick_target(to)
		if rails.pending.is_empty() or not rails.plan_blocker().is_empty(): break
		var plan: Array = rails.pending.duplicate()
		laid = rails.commit_plan()
		rails.drop_route()
		if laid.size() == plan.size(): break
		var standing := laid.map(func(piece): return piece.transform.origin)
		for entry in plan:
			if not standing.has(entry.transform.origin):
				for cell in rails.cells_for(entry.kind,entry.transform): rails._router.blocked[cell] = true
		take_up(laid)
		laid = []
	rails.drop_route()
	rails._router.blocked = {}
	return laid
## Takes up a laid line the test turned down, so it stands in no later search's way.
func take_up(line: Array[Node3D]) -> void:
	for piece in line:
		if not is_instance_valid(piece): continue
		rails.unregister(piece,true)
		piece.queue_free()
## The lattice class of a laid line, read at its first piece's end.
func lattice_class(line: Array[Node3D]) -> int:
	var end: Dictionary = line[0].ends()[0]
	var at = rails._router.lattice_point(end.position)
	return rails._router.class_of(at,rails._router.heading_of(end.out)) if at != null else -1
func line_of(piece: Node3D) -> Array:
	return rails.lines()[piece.get_instance_id()].pieces
## A straight in the middle of `line`, for a click on it.
func middle(line: Array[Node3D]) -> Node3D:
	var best: Node3D = null
	for i in range(line.size()):
		if line[i].kind == "straight" and (best == null or absi(i-line.size()/2) < absi(line.find(best)-line.size()/2)): best = line[i]
	return best
## The straights of `line`, from its middle outward.
func from_middle(line: Array[Node3D]) -> Array:
	var mid: int = line.find(middle(line))
	var list: Array = line.filter(func(piece): return piece.kind == "straight")
	list.sort_custom(func(one,two): return absi(line.find(one)-mid) < absi(line.find(two)-mid))
	return list
func run() -> void:
	root.size = Vector2i(1280,900)
	# First Contact, whose open ground round the start stays put: on Two Lakes V2 ridges and woods beside the West start
	# leave no room for two parallel lines in step.
	game = load("res://scenes/maps/resource_skirmish.tscn").instantiate()
	root.add_child(game)
	for frame in range(3): await process_frame
	game.set_process(false)
	rails = game.get_node("RailNetwork")
	network = game.get_node("DepotNetwork")
	var depot: Node3D = game.depot
	depot.set_process(false)
	depot.storage_capacity = 100000; depot.iron = 50000; depot.energy = 50000
	for unit in get_nodes_in_group("units"): unit.set_process(false)
	game.placing_rail = true
	# Line A, from the Depot to a site 65 m off; line B, between two sites 40 m to its side and parallel to it.
	var line_a: Array[Node3D] = []
	var line_b: Array[Node3D] = []
	for heading in [Vector3(1,0,0),Vector3(-1,0,0),Vector3(0,0,1),Vector3(0,0,-1)]:
		var far := site_near(depot.global_position+heading*65.0)
		if far == null: continue
		line_a = lay(depot,far)
		# Track between buildings only prefers the planner's class (rail_router.gd, prefer_class): where the ground
		# forces another, the test looks elsewhere.
		if line_a.size() < 8 or lattice_class(line_a) != rails._router.CLASS: take_up(line_a); line_a = []; far.queue_free(); continue
		for side in [Vector3(-heading.z,0,heading.x),Vector3(heading.z,0,-heading.x)]:
			var one := site_near(depot.global_position+side*40.0+heading*15.0)
			var two := site_near(depot.global_position+side*40.0+heading*70.0) if one != null else null
			if two != null: line_b = lay(one,two)
			if line_b.size() >= 8 and lattice_class(line_b) == rails._router.CLASS: break
			take_up(line_b)
			line_b = []
		if not line_b.is_empty(): break
		take_up(line_a)
		line_a = []
	if not check(not line_a.is_empty() and not line_b.is_empty(),"Could not lay the two lines: %d and %d pieces" % [line_a.size(),line_b.size()]): return
	if not check(not line_of(line_a[0]).has(line_b[0]),"The two lines should start apart"): return
	# Every move keeps the class, and track between buildings keeps to the planner's class.
	var router = rails._router
	for key in router._moves:
		var move: Dictionary = router._moves[key]
		for point in [Vector2i(0,0),Vector2i(1,0),Vector2i(0,1),Vector2i(1,1)]:
			if not check(router.class_of(point+move.delta,move.heading) == router.class_of(point,key/3),"Move %d should keep the lattice class: %s" % [key,move.delta]): return
	if not check(lattice_class(line_a) == router.CLASS and lattice_class(line_b) == router.CLASS,"Both lines should be of class %d: %d and %d" % [router.CLASS,lattice_class(line_a),lattice_class(line_b)]): return
	# A click on each line suggests the track between them; laid, the two are one line.
	# The clicks, kept as points: the forks the link joins by replace the straights under them. They start at the
	# lines' middles and move out along them until a link fits: on Two Lakes V2 a ridge stands 7 m off line A's middle,
	# too close for a fork's curve, so a player there clicks further along.
	var click_a := Vector3.ZERO
	var click_b := Vector3.ZERO
	var ends: Array[Node3D] = [line_a[0],line_a[line_a.size()-1],line_b[0],line_b[line_b.size()-1]]
	var said := ""
	for piece_a in from_middle(line_a):
		for piece_b in from_middle(line_b):
			rails.drop_route()
			var first = rails.pick_at(piece_a.point_at(0.5))
			var second = rails.pick_at(piece_b.point_at(0.5))
			if not check(first is RailAnchor and second is RailAnchor,"Clicks on the lines should pick the track"): return
			rails.pick_target(first)
			said = rails.pick_target(second)
			if not rails.pending.is_empty() and rails.plan_blocker().is_empty():
				click_a = piece_a.point_at(0.5); click_b = piece_b.point_at(0.5)
				break
		if click_a != Vector3.ZERO: break
	if not check(click_a != Vector3.ZERO,"Track between the two lines should be suggested: %s" % said): return
	var planned: int = rails.pending.size()
	var link: Array[Node3D] = rails.commit_plan()
	rails.drop_route()
	await process_frame
	if not check(link.size() == planned,"The link should be laid: %d of %d" % [link.size(),planned]): return
	if not check(ends.all(func(piece): return is_instance_valid(piece)),"The lines' end pieces should still stand"): return
	var whole := line_of(ends[0])
	if not check(ends.all(func(piece): return whole.has(piece)) and whole.has(link[link.size()/2]),"Once laid, the lines and the link should be one line"): return
	# Track of another class (laid here by hand) is turned down at once, saying why.
	var heading: Vector3 = (ends[1].global_position-ends[0].global_position).normalized()
	var side := Vector3(-heading.z,0,heading.x)
	if ends[2].global_position.dot(side) > depot.global_position.dot(side): side = -side
	var three := site_near(depot.global_position+side*40.0+heading*15.0)
	var four := site_near(depot.global_position+side*40.0+heading*70.0) if three != null else null
	if not check(four != null,"No sites for the out-of-step line"): return
	var width: float = rails.probe("straight").half_width()
	var other: Array = router.ring_starts(three.global_position,rails.target_reach(three)+width).filter(func(start): return router.class_of(start[0],start[1]) == 3-router.CLASS)
	var found: Dictionary = router.route(other,{centre = four.global_position, reach = rails.target_reach(four)+width})
	if not check(not found.is_empty(),"No out-of-step line between the sites"): return
	var line_c: Array[Node3D] = rails.lay_link(found.path,depot)
	if not check(line_c.size() >= 3 and lattice_class(line_c) == 3-router.CLASS,"The hand-laid line should be of another class"): return
	rails.drop_route()
	router.last_expanded = -1
	rails.pick_target(rails.pick_at(middle(line_c).point_at(0.5)))
	said = rails.pick_target(rails.pick_at(click_a))
	if not check(rails.pending.is_empty() and rails.route_out_of_step and said.contains("out of step") and router.last_expanded == -1,"Track out of step should be turned down at once: '%s', %d states" % [said,router.last_expanded]): return
	rails.drop_route()
	print("RAIL_LINK_LINES_TEST_PASSED")
	quit(0)
