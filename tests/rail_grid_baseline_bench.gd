extends SceneTree
# Baseline timings of the lattice router on Two Lakes (not a pass/fail test): Depot to each mine, at once.
func _initialize() -> void: call_deferred("run")
func run() -> void:
	var game: Node3D = load("res://scenes/maps/lakes_skirmish.tscn").instantiate()
	root.add_child(game)
	for frame in range(3): await process_frame
	game.set_process(false)
	var rails = game.get_node("RailNetwork")
	rails.set_process(false)
	var depot: Node3D = game.depot
	var mines := get_nodes_in_group("mines")
	mines.sort_custom(func(a,b): return a.global_position.distance_to(depot.global_position) < b.global_position.distance_to(depot.global_position))
	var total := 0.0
	for mine in mines:
		var t := Time.get_ticks_usec()
		var pieces: int = rails.suggest_route(depot,mine)
		var ms := (Time.get_ticks_usec()-t)/1000.0
		total += ms
		print("mine %-14s dist %6.1f pieces %3d expanded %6d  %8.1f ms" % [mine.name,mine.global_position.distance_to(depot.global_position),pieces,rails._router.last_expanded,ms])
		rails._set_plan([])
	print("TOTAL %.1f ms" % total)
	quit(0)
