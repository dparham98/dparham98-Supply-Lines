extends SceneTree
# Headless (docs/KNIGHTS_RAIL.md): the Dragon Yard's Train tile, shown before any track is laid, is greyed out with
# the reason; once track is laid into the covering Keep's loading area the same tile comes back on and builds a
# train. It used to stay disabled for the rest of the match, though its tooltip already said "Built at Keep"
# (play-test 2026-12-06).
var game: Node3D
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
func frames(count := 3) -> void:
	for i in range(count): await process_frame
func run() -> void:
	var setup = root.get_node("MatchSetup")
	setup.configured = true
	setup.mode = "ai"
	setup.map_id = "two_lakes"
	setup.factions = {"player": &"arthurian_knights", "enemy": &"cyborgs"}
	game = load(setup.map_path()).instantiate()
	root.add_child(game)
	await frames()
	var ai = game.get_node_or_null("EnemyPlayer")
	if ai != null: ai.set_process(false)
	var keep: Node3D = null
	for node in get_nodes_in_group("keeps"):
		if node.team == "player": keep = node
	if not check(keep != null,"The Knights should start with a Keep on Two Lakes"): return
	for kind in [&"wood",&"iron",&"food",&"coal"]: keep.stockpile.deposit(kind,400)
	var network = game.get_node("DepotNetwork")
	var rails = game.get_node("RailNetwork")
	var hud = game.get_node("Interface")
	var plan = null
	for offset in [Vector3(-14,0,8),Vector3(14,0,-12),Vector3(-12,0,-14),Vector3(10,0,14),Vector3(0,0,-18),Vector3(18,0,0),Vector3(-16,0,0),Vector3(0,0,16)]:
		plan = network.queue_plan(keep.global_position+offset,&"dragon_yard",keep,true,false)
		if is_instance_valid(plan): break
	if not check(is_instance_valid(plan),"A Dragon Yard plan could not be queued: "+game.message): return
	var yard = plan.complete_from_stock()
	if not check(is_instance_valid(yard),"The plan should finish as a Dragon Yard"): return
	# The yard selected before there is any track: the Train tile is greyed out with the reason.
	var manager = root.get_node("SelectionManager")
	manager.selection_changed(yard,[yard] as Array[Node3D])
	await frames()
	var tile: Button = hud.card.get_node("KeepTrain")
	if not check(tile.is_visible_in_tree() and tile.disabled and tile.tooltip_text.contains("Lay friendly track"),"With no track the Train tile should be greyed out with the reason: '%s'" % tile.tooltip_text): return
	# Track from the Keep to its iron mine, picked as the Build page's Rail tile picks it, with the yard still shown.
	var mine: Node3D = game.get_node("Entities/Buildings/IronMine")
	rails.pick_target(rails.pick_at(keep.global_position))
	rails.pick_target(rails.pick_at(mine.global_position))
	if not check(not rails.commit_plan(null).is_empty(),"The Keep should lay track to its mine: "+game.message): return
	await frames()
	if not check(hud.selected_object() == yard,"The Dragon Yard should still be shown"): return
	if not check(not tile.disabled and tile.tooltip_text.contains("Built at %s" % keep.name),"With track at the Keep the Train tile should come back on: disabled %s, '%s'" % [tile.disabled,tile.tooltip_text]): return
	var food: int = keep.food
	tile.pressed.emit()
	if not check(keep.pending == ["train"] and keep.food == food-60,"Pressing the Train tile should queue a train at the Keep: %s, %s" % [keep.pending,game.message]): return
	setup.configured = false
	game.free()
	print("KNIGHTS_TRAIN_TILE_TEST_PASSED")
	quit(0)
