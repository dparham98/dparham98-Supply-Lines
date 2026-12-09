extends SceneTree
# Headless: deployments queue with Shift (docs/COMMAND_QUEUE.md, asked for on 2026-12-06). Deploy supplies pressed
# with Shift held goes behind a Cargo vehicle's orders, so it deploys where they leave it; orders queued after it
# wait until it packs up. With nothing queued it deploys at once, as without Shift. A Depot truck's Deploy,
# Shift-clicked, goes behind its moves and makes the Depot at the end.
var game: Node3D
var hud: CanvasLayer
var ground: Node3D
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
func shift(down: bool) -> void:
	var event := InputEventKey.new()
	event.keycode = KEY_SHIFT
	event.physical_keycode = KEY_SHIFT
	event.pressed = down
	event.shift_pressed = down
	Input.parse_input_event(event)
	Input.flush_buffered_events()
func spawn(scene: PackedScene, at: Vector3) -> Node3D:
	var unit: Node3D = scene.instantiate()
	unit.team = "player"
	unit.position = at
	game.get_node("Entities/Units").add_child(unit)
	unit.set_process(false)
	return unit
func select(unit: Node3D) -> void:
	for node in get_nodes_in_group("units"): node.set_selected(node == unit)
	game.selected_building = null
	hud._process(0)
## Open ground `cells` east and `rows` south of `unit`'s cell.
func open_near(unit: Node3D, offset: Vector2i) -> Vector3:
	return ground.tile_to_world(ground.nearest_actor_cell(ground.get_tile_at_position(unit.global_position)+offset,unit.mobility_layer()))
func steps(unit: Node3D, seconds: float, done: Callable) -> bool:
	for i in range(ceili(seconds*30)):
		unit._process(1.0/30)
		if done.call(): return true
	return false
func run() -> void:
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
	ground = game.ground
	var depot: Node3D = game.depot
	var net: Node = game.get_node("DepotNetwork")

	# A Cargo vehicle: a move, Deploy supplies with Shift held, then another move.
	var cargo := spawn(net.cargo_scene,depot.global_position+Vector3(-16,0,14))
	await process_frame
	select(cargo)
	var button: Button = hud.card.get_node("DeployCargo")
	if not check(button.visible,"The Cargo vehicle's card should show Deploy supplies"): return
	var a := open_near(cargo,Vector2i(-10,6))
	var b := open_near(cargo,Vector2i(-4,12))
	game.issue_map_order(a,1.0,false,true)
	shift(true)
	button.pressed.emit()
	game.issue_map_order(b,1.0,false,true)
	shift(false)
	if not check(cargo.supply_transition.is_empty() and not cargo.deployed and cargo.order == "move","Deploy supplies with Shift should wait behind the move: '%s', %s" % [cargo.supply_transition,cargo.order]): return
	if not check(cargo.order_queue.map(func(e): return e.kind) == ["deploy_supplies","move"] and "queued" in game.message,"The queue should be the deploy, then the move: %s, '%s'" % [cargo.order_queue.map(func(e): return e.kind),game.message]): return
	if not check(steps(cargo,60.0,func(): return cargo.supplies_available()),"The Cargo vehicle never deployed: %s, '%s'" % [cargo.order,cargo.state]): return
	if not check(cargo.global_position.distance_to(a) < 4.0,"It should deploy where the move left it: %.1f m from it" % cargo.global_position.distance_to(a)): return
	# The move queued after the deploy waits while it stands deployed.
	steps(cargo,5.0,func(): return false)
	if not check(cargo.supplies_available() and cargo.order_queue.size() == 1,"The move after the deploy should wait while it is deployed: %s, %d queued" % [cargo.order,cargo.order_queue.size()]): return
	# Packed up, it goes on with that move.
	select(cargo)
	button.pressed.emit()
	if not check(steps(cargo,60.0,func(): return cargo.global_position.distance_to(b) < 3.0 and cargo.order == "idle"),"Packed up, it should go on to the queued move: %s, '%s', %.1f m away" % [cargo.order,cargo.state,cargo.global_position.distance_to(b)]): return
	if not check(not cargo.deployed and cargo.order_queue.is_empty(),"It should be packed with nothing left queued"): return
	# With nothing queued, Shift-Deploy deploys at once, as without Shift.
	shift(true)
	button.pressed.emit()
	shift(false)
	if not check(cargo.supply_transition == "deploying" and cargo.order_queue.is_empty(),"With nothing queued Shift-Deploy should deploy at once: '%s'" % cargo.supply_transition): return

	# A Depot truck: a move, then Deploy Shift-clicked on a site.
	var truck := spawn(load("res://scenes/gameplay/depot_truck.tscn"),depot.global_position+Vector3(-14,0,-14))
	await process_frame
	select(truck)
	var site := Vector3.INF
	for radius in range(30,120,4):
		for angle in range(0,360,20):
			var point: Vector3 = depot.global_position+Vector3(cos(deg_to_rad(angle))*radius,0,sin(deg_to_rad(angle))*radius)
			if site == Vector3.INF and net.can_deploy_at(truck,point): site = point
	if not check(site != Vector3.INF,"No Depot site to deploy on"): return
	var depots := get_nodes_in_group("depots").size()
	game.issue_map_order(open_near(truck,Vector2i(-6,0)),1.0,false,true)
	game.pending_unit_command = "deploy"
	game.issue_map_order(site,1.0,true,true)
	if not check(truck.order == "move" and truck.order_queue.map(func(e): return e.kind) == ["deploy"] and game.pending_unit_command == "deploy","Deploy Shift-clicked should go behind the move: %s, %s" % [truck.order,truck.order_queue.map(func(e): return e.kind)]): return
	if not check(steps(truck,90.0,func(): return get_nodes_in_group("depots").size() > depots),"The Depot truck never deployed: %s, '%s'" % [truck.order,truck.state]): return
	print("DEPLOY_QUEUE_TEST_PASSED")
	quit(0)
