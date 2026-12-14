extends SceneTree
# Not pass/fail: Depot to each mine, 4 headings vs 8 headings (and 8 with 90-degree curves), best of 3 runs.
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
	for mode in [[false,false],[true,false],[true,true]]:
		rails.eight_curves = mode[1]; rails._router = null; rails._side_routers.clear(); rails.eight_headings = mode[0]
		var best := INF
		var pieces := 0; var states := 0; var iron := 0; var reached := 0
		for run in range(3):
			var total := 0.0
			pieces = 0; states = 0; iron = 0; reached = 0
			for mine in mines:
				var t := Time.get_ticks_usec()
				var n: int = rails.suggest_route(depot,mine)
				total += (Time.get_ticks_usec()-t)/1000.0
				if n > 0:
					reached += 1; pieces += n; iron += rails.plan_cost(); states += rails._router.last_expanded
				rails._set_plan([])
			best = minf(best,total)
		print("BENCH eight=%s curves=%s reached %d pieces %d iron %d states %d  best total %.0f ms" % [mode[0],mode[1],reached,pieces,iron,states,best])
	quit(0)
