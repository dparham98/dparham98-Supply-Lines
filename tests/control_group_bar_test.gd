extends SceneTree
# Headless: the control group tabs above the console (docs/CONTROL_GROUP_BAR.md). Nine tabs, dim while empty; a
# right-click makes the selection the group, as Ctrl with its key does, and is not taken as a map order; a click
# selects the group; the tab shows its key, its lead unit's picture and its count, and is outlined while it is the
# selection; a lost member leaves its count; a building can be a group; spectators see no tabs.
var game: Node3D
var hud: CanvasLayer
var manager: Node
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
func tab(index: int) -> Button:
	return hud.group_bar.get_node("Group%d" % index)
func select(units: Array) -> void:
	for unit in get_nodes_in_group("units"): unit.set_selected(units.has(unit))
	game.selected_building = null
	hud._process(0)
## A right-click on a tab, sent through the window as a player's would be (the UI is stretched to the window, 64 x 64
## headless).
func right_click(index: int) -> void:
	for pressed in [true,false]:
		var click := InputEventMouseButton.new()
		click.button_index = MOUSE_BUTTON_RIGHT
		click.pressed = pressed
		click.position = root.get_final_transform()*tab(index).get_global_rect().get_center()
		click.global_position = click.position
		root.push_input(click)
	hud._process(0)
func key(keycode: int, ctrl := false) -> void:
	for pressed in [true,false]:
		var event := InputEventKey.new()
		event.keycode = keycode
		event.physical_keycode = keycode
		event.ctrl_pressed = ctrl
		event.pressed = pressed
		root.push_input(event)
	hud._process(0)
func run() -> void:
	manager = root.get_node("SelectionManager")
	manager.groups.clear()
	root.size = Vector2i(1600,900)
	game = load("res://scenes/maps/resource_skirmish.tscn").instantiate()
	root.add_child(game)
	for frame in range(3): await process_frame
	game.set_process(false)
	hud = game.get_node("Interface")
	hud.set_process(false)
	var ai = game.get_node_or_null("EnemyPlayer")
	if ai != null: ai.set_process(false)
	for node in get_nodes_in_group("units"): node.set_process(false)
	var worker: Node3D = game.get_node("Entities/Units/Infantry")
	var tank: Node3D = load("res://scenes/gameplay/tank.tscn").instantiate()
	tank.team = "player"
	tank.position = game.depot.global_position+Vector3(-12,0,14)
	game.get_node("Entities/Units").add_child(tank)
	tank.set_process(false)
	await process_frame

	# Nine tabs above the console, each on its group key, dim while empty.
	select([])
	if not check(hud.group_bar.visible and hud.group_bar.get_child_count() == 9,"Nine group tabs should show"): return
	for index in range(1,10):
		if not check(tab(index).get_node("Key").text == str(index) and tab(index).modulate.a < 0.6 and tab(index).icon == null and tab(index).get_node("Count").text.is_empty(),"Tab %d should be empty and dim on key %d" % [index,index]): return
	var console: Rect2 = hud.get_node("Bottom").get_global_rect()
	if not check(hud.group_bar.get_global_rect().end.y <= console.position.y and hud.group_bar.get_global_rect().position.x >= hud.get_node("Bottom/Body/Row/Info").get_global_rect().position.x,"The tabs should sit above the console, over the Info column: %s" % hud.group_bar.get_global_rect()): return

	# A right-click makes the selection the group, and gives the units no order.
	select([worker,tank])
	right_click(3)
	if not check(manager.members_of(3).size() == 2 and manager.members_of(3).has(worker) and manager.members_of(3).has(tank),"A right-click should make the selection group 3: %s" % [manager.members_of(3)]): return
	if not check(worker.order != "move" and tank.order != "move","The right-click on the tab should not move the units: %s, %s" % [worker.order,tank.order]): return
	if not check(tab(3).get_node("Count").text == "2" and tab(3).icon != null and tab(3).modulate.a == 1.0 and tab(3).get_node("Current").visible,"Tab 3 should show 2, a picture and the outline: '%s'" % tab(3).get_node("Count").text): return
	if not check(tab(3).tooltip_text.contains("Deforester") and tab(3).tooltip_text.contains("Tank"),"Its hint should list what it holds: %s" % tab(3).tooltip_text): return
	# Another selection: no outline. A click on the tab selects the group again.
	select([worker])
	if not check(not tab(3).get_node("Current").visible,"Tab 3 should lose its outline when the selection changes"): return
	tab(3).pressed.emit()
	hud._process(0)
	if not check(worker.is_selected and tank.is_selected and tab(3).get_node("Current").visible,"A click on tab 3 should select the group"): return
	# With nothing selected a right-click leaves the group alone.
	select([])
	right_click(3)
	if not check(manager.members_of(3).size() == 2,"A right-click with nothing selected should leave the group"): return
	# Ctrl with a group key fills its tab too.
	select([tank])
	key(KEY_1,true)
	if not check(manager.members_of(1) == [tank] and tab(1).get_node("Count").text == "1","Ctrl+1 should fill tab 1"): return
	# A lost member leaves the count.
	tank.free()
	hud._process(0)
	if not check(tab(3).get_node("Count").text == "1" and tab(1).get_node("Count").text.is_empty() and tab(1).modulate.a < 0.6,"A lost Tank should leave tab 3 at 1 and tab 1 empty: '%s', '%s'" % [tab(3).get_node("Count").text,tab(1).get_node("Count").text]): return
	# A building can be a group.
	select([])
	game.selected_building = game.depot
	hud._process(0)
	right_click(7)
	if not check(manager.members_of(7) == [game.depot] and tab(7).icon != null and tab(7).tooltip_text.contains("1 building"),"A right-click with the Depot selected should make it group 7: %s" % tab(7).tooltip_text): return
	# Spectators see no tabs.
	game.spectating = true
	hud._process(0)
	if not check(not hud.group_bar.visible,"Spectators should see no group tabs"): return
	game.spectating = false
	manager.groups.clear()
	print("CONTROL_GROUP_BAR_TEST_PASSED")
	quit(0)
