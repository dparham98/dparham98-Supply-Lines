extends SceneTree
# Headless: your own Farm is a field to walk onto (docs/KNIGHTS_ECONOMY.md; asked for on 2026-12-06, for Grail
# Sentinels refilling their mana there).
# - Right-click on your Farm moves a Grail Sentinel and a Round Table Marine onto the field; they get there.
# - Move onto the Farm does the same.
# - A Forester Maiden right-clicked onto it still goes to work it.
var game: Node3D
var rig: Node
func _initialize() -> void: call_deferred("run")
func check(ok: bool, message: String) -> bool:
	if ok: return true
	push_error(message); quit(1); return false
func spawn(id: String, point: Vector3) -> Node3D:
	var unit = load("res://scenes/gameplay/%s.tscn" % id).instantiate()
	unit.team = "player"
	game.get_node("Entities/Units").add_child(unit,true)
	unit.set_process(false)
	unit.global_position = point
	return unit
func select_only(unit: Node3D) -> void:
	for each in get_nodes_in_group("units"): each.is_selected = false
	unit.is_selected = true
func run() -> void:
	root.size = Vector2i(1280,900)
	game = load("res://scenes/maps/arthurian_skirmish.tscn").instantiate()
	root.add_child(game)
	for i in range(3): await process_frame
	for name in ["EnemyPlayer","KnightsPlayer"]:
		var ai = game.get_node_or_null(name)
		if ai != null: ai.set_process(false)
	for node in get_nodes_in_group("units"): node.set_process(false)
	var keep: Node3D
	for node in get_nodes_in_group("keeps"):
		if node.team == "player": keep = node
	keep.stockpile.deposit(&"wood",500)
	for offset in [Vector3(0,0,14),Vector3(0,0,-14),Vector3(14,0,0),Vector3(-14,0,0)]:
		var plan = game.get_node("DepotNetwork").queue_plan(keep.global_position+offset,&"farm",null,false,false)
		if plan != null:
			plan.finish()
			break
	await process_frame
	var farm: Node3D
	for node in get_nodes_in_group("farms"):
		if node.team == "player": farm = node
	if not check(farm != null,"A Farm should stand by the Keep"): return
	var beside := farm.global_position+Vector3(14,0,0)
	var sentinel := spawn("grail_sentinel",beside)
	var marine := spawn("round_table_marine",beside+Vector3(2,0,0))
	var maiden := spawn("forester_maiden",beside+Vector3(0,0,2))
	rig = game.get_node("CameraRig")
	rig.set_process(false)
	rig.focus_position(farm.global_position,24)
	for frame in range(150): rig.advance_camera(1.0/60)
	await process_frame
	var at: Vector2 = rig.camera.unproject_position(farm.global_position)
	for unit in [sentinel,marine]:
		for way in ["right-click","Move"]:
			unit._stop_route(); unit.order = "idle"; unit.order_target = null
			select_only(unit)
			if way == "Move":
				game.pending_unit_command = "move"
				game.issue_card_order(at)
			else: game.issue_order(at)
			if not check(unit.order == "move" and farm.on_field(unit.move_goal),"A %s on your Farm should move %s onto the field (order %s, goal on field %s)" % [way,unit.name,unit.order,farm.on_field(unit.move_goal)]): return
		for step in range(60*20):
			unit._process(1.0/60)
			if unit.order == "idle": break
		if not check(farm.on_field(unit.global_position),"%s should end on the field (%.1f m off it, state %s)" % [unit.name,farm.distance_to_field(unit.global_position),unit.state]): return
	# A Forester Maiden still goes to work it.
	select_only(maiden)
	game.issue_order(at)
	if not check(maiden.order == "gather" and maiden.source == farm,"A Forester Maiden right-clicked onto the Farm should work it (order %s)" % maiden.order): return
	print("FARM_FIELD_MOVE_TEST_PASSED")
	quit(0)
