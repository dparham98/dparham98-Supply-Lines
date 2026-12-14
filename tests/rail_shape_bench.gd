extends SceneTree
# Study, not a pass/fail test (docs/RAIL_GRID.md): the real lattice router on Two Lakes, Depot to every mine, with
# different track shapes. The probe pieces' straight length, curve radius and bed width are set in memory (no scene
# is changed); fork length follows the straight (three straights, as authored). Reports mines reached, iron (track
# length), states and time.
#   godot --headless --path . -s tests/rail_shape_bench.gd
const SHAPES := [
	{label = "today  L4.8 R12.0 W3.0", straight = 8.0, radius = 20.0, width = 5.0},
	{label = "L4.8 R12.0 W2.4", straight = 8.0, radius = 20.0, width = 4.0},
	{label = "L6.0 R15.0 W2.4", straight = 10.0, radius = 25.0, width = 4.0},
	{label = "L6.0 R15.0 W3.0", straight = 10.0, radius = 25.0, width = 5.0},
	{label = "L3.6 R9.0  W3.0", straight = 6.0, radius = 15.0, width = 5.0},
	{label = "L4.8 R7.2  W3.0", straight = 8.0, radius = 12.0, width = 5.0},
]
func _initialize() -> void: call_deferred("run")
func run() -> void:
	var game: Node3D = load("res://scenes/maps/lakes_skirmish.tscn").instantiate()
	root.add_child(game)
	for frame in range(3): await process_frame
	game.set_process(false)
	var rails = game.get_node("RailNetwork")
	rails.set_process(false)
	var waited := 0
	while not rails.grid.regions_ready() and waited < 600: await process_frame; waited += 1
	var depot: Node3D = game.depot
	var mines := get_nodes_in_group("mines")
	print("%-24s %7s %9s %8s %9s %8s" % ["shape","reached","iron/mine","states","ms/mine","pieces"])
	for shape in SHAPES:
		for kind in ["straight","curve","fork_left","fork_right"]:
			var probe: Node3D = rails.probe(kind)
			probe.straight_length = shape.straight
			probe.curve_radius = shape.radius
			probe.track_width = shape.width
			probe.fork_straight_length = shape.straight*3.0
		rails._footprints.clear()
		rails._router = null
		var reached := 0
		var iron := 0
		var states := 0
		var pieces := 0
		var usec := 0
		for mine in mines:
			var t := Time.get_ticks_usec()
			var count: int = rails.suggest_route(depot,mine)
			usec += Time.get_ticks_usec()-t
			if count > 0:
				reached += 1
				states += rails._router.last_expanded
				pieces += count
				iron += rails.plan_cost()
			rails._set_plan([])
		print("%-24s %4d/%d %9.0f %8.0f %9.1f %8.1f" % [shape.label,reached,mines.size(),float(iron)/maxi(1,reached),float(states)/maxi(1,reached),usec/1000.0/mines.size(),float(pieces)/maxi(1,reached)])
	quit(0)
