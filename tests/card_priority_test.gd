extends SceneTree
# Headless: in a mixed selection the command card goes to a spell caster first, then a cargo vehicle, then the rest
# (docs/SELECTION_PORTRAITS.md, asked for on 2026-12-06). The portraits and Tab follow the same order, and a type
# picked with Tab or a portrait still keeps the card.
var game: Node3D
var hud: CanvasLayer
var manager: Node
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
func load_map(path: String) -> void:
	if is_instance_valid(game):
		game.free()
		await process_frame
	game = load(path).instantiate()
	root.add_child(game)
	for frame in range(3): await process_frame
	game.set_process(false)
	hud = game.get_node("Interface")
	hud.set_process(false)
	for name in ["EnemyPlayer","KnightsPlayer","PlayerAI"]:
		var ai = game.get_node_or_null(name)
		if ai != null: ai.set_process(false)
	for node in get_nodes_in_group("units"): node.set_process(false)
func spawn(scene: PackedScene, near: Vector3) -> Node3D:
	var unit: Node3D = scene.instantiate()
	unit.team = "player"
	unit.position = near
	game.get_node("Entities/Units").add_child(unit)
	unit.set_process(false)
	return unit
## Selects `units` as a fresh selection would: no type picked yet.
func select(units: Array) -> void:
	for unit in get_nodes_in_group("units"): unit.set_selected(units.has(unit))
	manager.primary_type = ""
	hud._process(0)
func tab() -> void:
	for pressed in [true,false]:
		var event := InputEventKey.new()
		event.keycode = KEY_TAB
		event.physical_keycode = KEY_TAB
		event.pressed = pressed
		root.push_input(event)
	hud._process(0)
func run() -> void:
	manager = root.get_node("SelectionManager")
	root.size = Vector2i(1600,900)

	# The Cyborgs: a Cargo vehicle selected with a Deforester and a Tank takes the card.
	await load_map("res://scenes/maps/resource_skirmish.tscn")
	var depot: Node3D = game.depot
	var worker: Node3D = game.get_node("Entities/Units/Infantry")
	var tank := spawn(load("res://scenes/gameplay/tank.tscn"),depot.global_position+Vector3(-12,0,14))
	var cargo := spawn(game.get_node("DepotNetwork").cargo_scene,depot.global_position+Vector3(-16,0,14))
	select([worker,tank,cargo])
	if not check(hud.selected_object() == cargo and hud.shown == cargo,"A Cargo vehicle should take the card from a Deforester and a Tank: %s" % hud.selected_object().name): return
	var order: Array = manager.types_of(hud.selected_units())
	if not check(order[0] == cargo.scene_file_path and hud.portrait_units[0] == cargo,"The Cargo vehicle's portrait should come first: %s" % [order]): return
	# Tab still steps on to the others, and a picked type keeps the card.
	tab()
	if not check(hud.selected_object() != cargo and hud.selected_object().scene_file_path == order[1],"Tab should step from the Cargo vehicle to the next type"): return
	var picked: Node3D = hud.selected_object()
	hud._process(0)
	if not check(hud.selected_object() == picked,"A type picked with Tab should keep the card"): return
	# Without a caster or cargo vehicle the order is as before: the first selected type.
	select([worker,tank])
	if not check(manager.card_rank(worker) == 2 and manager.card_rank(tank) == 2 and manager.card_rank(cargo) == 1,"Deforesters and Tanks share the lowest rank"): return

	# The Knights: a Grail Sentinel takes the card from Marines and a Hearth-Wain; then the Hearth-Wain.
	await load_map("res://scenes/maps/arthurian_skirmish.tscn")
	var keep: Node3D = game.get_node("Entities/Buildings/Keep")
	var marine: Node3D = game.get_node("Entities/Units/RoundTableMarine")
	var questing: Node3D = game.get_node("Entities/Units/QuestingMarine")
	var sentinel: Node3D = game.get_node("Entities/Units/GrailSentinel")
	var wain := spawn(load("res://scenes/gameplay/hearth_wain.tscn"),keep.global_position+Vector3(-14,0,12))
	select([marine,questing,wain,sentinel])
	if not check(hud.selected_object() == sentinel and hud.card.get_node("Mist").visible,"A Grail Sentinel should take the card, with its spells: %s" % hud.selected_object().name): return
	order = manager.types_of(hud.selected_units())
	if not check(order.slice(0,2) == [sentinel.scene_file_path,wain.scene_file_path],"The Sentinel first, then the Hearth-Wain: %s" % [order]): return
	tab()
	if not check(hud.selected_object() == wain,"Tab from the Sentinel should go to the Hearth-Wain: %s" % hud.selected_object().name): return
	select([marine,wain])
	if not check(hud.selected_object() == wain,"Without a caster the Hearth-Wain should take the card from a Marine"): return
	print("CARD_PRIORITY_TEST_PASSED")
	quit(0)
