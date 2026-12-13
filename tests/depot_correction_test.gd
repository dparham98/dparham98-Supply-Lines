extends SceneTree
func _initialize() -> void: call_deferred("run")
func run() -> void:
	var game = load("res://scenes/maps/resource_skirmish.tscn").instantiate()
	root.add_child(game)
	await process_frame
	game.set_process(false)
	for group in ["units","depots"]:
		for node in get_nodes_in_group(group): node.set_process(false)
	var depot = game.depot
	depot.energy = 1000; depot.iron = 1000
	assert(not depot.request_infantry() and depot.energy == 1000 and depot.iron == 1000 and depot.queue == 0)
	game.get_node("Interface")._process(0)
	assert(not game.get_node("Interface").card.get_node("PrintInfantry").visible)
	# The official rule (docs/END_SCREEN.md): a side stays in while it has a building, even with no units or funds,
	# and loses when its last building goes.
	for unit in get_nodes_in_group("units"):
		if unit.team == "player": unit.free()
	depot.energy = 0; depot.iron = 0
	game._process(0)
	if not game.outcome.is_empty():
		fail("A standing Depot should keep the side in: %s" % game.outcome)
		return
	for node in get_nodes_in_group("selectable_buildings")+get_nodes_in_group("construction_plans"):
		if node.get("team") == "player": node.free()
	game._process(0)
	if game.outcome != "DEFEAT — you have no buildings left.":
		fail("Losing the last building: '%s'" % game.outcome)
		return
	print("DEPOT_CORRECTION_CHECKS_PASSED")
	quit()
func fail(message: String) -> void:
	push_error(message)
	quit(1)
