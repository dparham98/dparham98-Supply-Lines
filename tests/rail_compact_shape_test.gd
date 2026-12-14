extends SceneTree
# Headless, on Two Lakes: the compact track shape (6 m straight, 15 m curve, 2.4 m bed) behind RailNetwork.compact_shape.
# Routes still reach the same mines, every plan is layable and lays, and switching back restores the standard shape.
var game: Node3D
var rails: Node
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
func run() -> void:
	game = load("res://scenes/maps/lakes_skirmish.tscn").instantiate()
	root.add_child(game)
	for frame in range(3): await process_frame
	game.set_process(false)
	rails = game.get_node("RailNetwork")
	rails.set_process(false)
	var depot: Node3D = game.depot
	depot.set_process(false)
	depot.storage_capacity = 100000; depot.iron = 50000; depot.energy = 50000
	for unit in get_nodes_in_group("units"): unit.set_process(false)
	var mines := get_nodes_in_group("mines")
	var std := {}
	for mine in mines:
		if rails.suggest_route(depot,mine) > 0: std[mine.name] = [rails.plan_cost(),rails._router.last_expanded]
		rails._set_plan([])
	for eight in [false,true]:
		rails.compact_shape = true
		rails.eight_headings = eight
		if not check(is_equal_approx(rails.piece_length("straight"),6.0) and is_equal_approx(rails.piece_length("curve"),15.0*PI*0.5) and is_equal_approx(rails.probe("straight").half_width(),1.2),"compact geometry wrong: %f" % rails.piece_length("straight")): return
		var reached := 0; var iron := 0; var states := 0; var std_iron := 0; var std_states := 0
		for mine in mines:
			var n: int = rails.suggest_route(depot,mine)
			if n == 0:
				if not check(not std.has(mine.name),"%s reachable with the standard shape but not the compact one" % mine.name): return
				rails._set_plan([]); continue
			reached += 1; iron += rails.plan_cost(); states += rails._router.last_expanded
			std_iron += std[mine.name][0]; std_states += std[mine.name][1]
			var unlayable: Array = rails.pending.filter(func(entry): return not rails.ground_clear(rails.cells_for(entry.kind,entry.transform)))
			if not check(unlayable.is_empty(),"%s: %d pieces are not layable" % [mine.name,unlayable.size()]): return
			var planned: int = rails.pending.size()
			var laid: Array = rails.commit_plan()
			if not check(laid.size() == planned,"%s: laid %d of %d: %s" % [mine.name,laid.size(),planned,game.message]): return
			for piece in laid:
				rails.unregister(piece,true)
				piece.queue_free()
			await process_frame
		print("COMPACT eight=%s reached %d of %d; iron %d (standard %d); states %d (standard %d)" % [eight,reached,std.size(),iron,std_iron,states,std_states])
		if not check(reached == std.size(),"compact reached %d, standard %d" % [reached,std.size()]): return
	rails.eight_headings = false
	rails.compact_shape = false
	if not check(is_equal_approx(rails.piece_length("straight"),4.8),"standard shape not restored"): return
	print("RAIL_COMPACT_SHAPE_TEST_PASSED")
	quit(0)
