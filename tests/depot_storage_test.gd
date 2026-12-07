extends SceneTree
# Headless: Expanded Storage (docs/DEPOT_STORAGE.md; asked for on 2026-12-06). A Depot researches it on its own card,
# paid by that Depot when it starts, as a job in its queue. Cancel gives the cost back. Done, that Depot alone stores
# 1,000 more: a second Depot keeps its storage and can still research it. Each Depot researches it once. With two
# Depots selected the order goes to the one that can take it.
var game: Node3D
var hud: CanvasLayer
func _initialize() -> void: call_deferred("run")
func check(ok: bool, message: String) -> bool:
	if ok: return true
	push_error(message); quit(1); return false
func show(building: Node3D) -> void:
	game.selected_building = building
	for unit in get_nodes_in_group("units"): unit.set_selected(false)
	hud._process(0)
func run() -> void:
	game = load("res://scenes/maps/resource_skirmish.tscn").instantiate()
	root.add_child(game)
	for i in range(3): await process_frame
	hud = game.get_node("Interface")
	game.set_process(false)
	hud.set_process(false)
	for group in ["units","depots"]:
		for node in get_nodes_in_group(group): node.set_process(false)
	var depot: Node3D = game.depot
	var second: Node3D = load("res://scenes/gameplay/depot.tscn").instantiate()
	second.name = "SecondDepot"; second.team = "player"
	second.position = depot.global_position+Vector3(60,0,0)
	game.get_node("Entities/Buildings").add_child(second); second.set_process(false)
	await process_frame
	var entry: ResearchStats = depot.rules.storage_research
	if not check(entry != null and entry.research_id == &"depot_storage" and depot.rules.storage_upgrade == 1000,"The Depot rules should carry Expanded Storage: +1000"): return
	var before: int = depot.storage_capacity
	if not check(second.storage_capacity == before,"Both Depots should start with the same storage"): return
	for each in [depot,second]:
		each.energy = 0; each.iron = 0
		each.energy = 600; each.iron = 400
	# The card's tile: on its fixed slot, key S, its own art, priced from this Depot.
	show(depot)
	var tile: Button = hud.card.get_node("DepotStorage")
	if not check(tile.visible and not tile.disabled and hud.SLOTS["DepotStorage"] == 4 and hud.hotkey_text(tile) == "S","The Depot card should show Expanded Storage on slot 4 with key S"): return
	if not check(tile.icon != null and tile.icon.resource_path.ends_with("sl_research_depot_storage.png"),"The tile should have its own card: %s" % (tile.icon.resource_path if tile.icon != null else "none")): return
	if not check(tile.tooltip_text.contains("Expanded Storage") and tile.tooltip_text.contains("from %s" % depot.name),"The tile should say what it is and who pays: %s" % tile.tooltip_text): return
	# Clicked, it queues here and this Depot pays when it starts; the other Depot pays nothing.
	tile.pressed.emit()
	if not check(depot.queue == 1 and depot.pending == [depot.STORAGE_JOB] and depot.head_paid,"Expanded Storage should be queued and paid: queue %d" % depot.queue): return
	if not check(depot.energy == 600-entry.energy_cost and depot.iron == 400-entry.iron_cost and second.energy == 600 and second.iron == 400,"Only this Depot should pay: %d E / %d I here, %d E / %d I there" % [depot.energy,depot.iron,second.energy,second.iron]): return
	if not check(not depot.request_storage_research() and depot.queue == 1,"It should not be queued twice"): return
	show(depot)
	if not check(hud.context.get_node("Production/Head/Label").text == "Producing · Expanded Storage" and hud.queue_strip.slots.size() == 1 and tile.disabled,"The queue should show the research: '%s'" % hud.context.get_node("Production/Head/Label").text): return
	# Cancel gives it back whole; queued again, it runs its time and only this Depot gains the room.
	if not check(depot.cancel_current() and depot.queue == 0 and depot.energy == 600 and depot.iron == 400,"Cancel should refund it: %d E" % depot.energy): return
	if not check(depot.request_storage_research(),"It should queue again"): return
	depot.energy_ceiling = before
	var seconds := 0.0
	while depot.queue > 0 and seconds < entry.seconds+2.0:
		depot._process(1.0/60)
		seconds += 1.0/60
	if not check(depot.queue == 0 and absf(seconds-entry.seconds) < 0.1,"It should take %.0f s: %.2f s, queue %d" % [entry.seconds,seconds,depot.queue]): return
	if not check(depot.storage_researched and depot.storage_capacity == before+1000 and second.storage_capacity == before and not second.storage_researched,"Only the paying Depot should store 1,000 more: %d here, %d there" % [depot.storage_capacity,second.storage_capacity]): return
	if not check(depot.energy_ceiling == depot.storage_capacity,"No energy ceiling should stay none: %d" % depot.energy_ceiling): return
	# The room is real: it takes stock past its old storage.
	depot.stockpile.deposit(&"iron",before+500)
	if not check(depot.stockpile.total() > before,"It should hold more than before: %d" % depot.stockpile.total()): return
	# Once only: greyed out here, still offered at the second Depot.
	show(depot)
	if not check(tile.visible and tile.disabled and tile.tooltip_text.contains("researched") and hud.info.get_node("Details").text.contains("Expanded Storage"),"Researched, the tile should be greyed out: %s" % tile.tooltip_text): return
	if not check(not depot.request_storage_research() and depot.queue == 0,"It should not be researched twice"): return
	show(second)
	if not check(tile.visible and not tile.disabled,"The second Depot should still offer it"): return
	# Both selected, the shown one done: the order goes to the second Depot, which pays.
	game.selected_building = depot
	game.selected_buildings.append(second)
	hud._process(0)
	hud.research_storage()
	if not check(second.queue == 1 and second.pending == [second.STORAGE_JOB] and second.energy == 600-entry.energy_cost and depot.queue == 0,"With both selected it should go to the Depot that can take it"): return
	print("DEPOT_STORAGE_TEST_PASSED")
	quit(0)
