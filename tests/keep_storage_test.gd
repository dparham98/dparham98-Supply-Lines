extends SceneTree
# Headless: Expanded Storage at a Keep (docs/DEPOT_STORAGE.md; asked for on 2026-12-06: "the same storage upgrade as
# depot"). A Keep researches it on its own card, paid by that Keep in Food and Iron when it starts, as a job in its
# queue. Cancel gives the cost back. Done, that Keep alone stores 1,000 more, and its ceiling (its whole store) rises
# with it: a second Keep keeps its storage and can still research it. Each Keep researches it once.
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
func stock(keep: Node3D, food: int, iron: int) -> void:
	keep.stockpile.spend({&"food": keep.stockpile.amount(&"food"), &"iron": keep.stockpile.amount(&"iron")})
	keep.stockpile.deposit(&"food",food)
	keep.stockpile.deposit(&"iron",iron)
func run() -> void:
	root.size = Vector2i(1280,900)
	game = load("res://scenes/maps/arthurian_skirmish.tscn").instantiate()
	root.add_child(game)
	for i in range(3): await process_frame
	for name in ["EnemyPlayer","KnightsPlayer"]:
		var ai = game.get_node_or_null(name)
		if ai != null: ai.set_process(false)
	hud = game.get_node("Interface")
	game.set_process(false)
	hud.set_process(false)
	for group in ["units","depots"]:
		for node in get_nodes_in_group(group): node.set_process(false)
	var keep: Node3D
	for node in get_nodes_in_group("keeps"):
		if node.team == "player": keep = node
	if not check(keep != null,"The Knights map should give you a Keep"): return
	var second: Node3D = load("res://scenes/gameplay/keep.tscn").instantiate()
	second.name = "SecondKeep"; second.team = "player"
	second.position = keep.global_position+Vector3(60,0,0)
	game.get_node("Entities/Buildings").add_child(second); second.set_process(false)
	await process_frame
	var entry: ResearchStats = keep.storage_entry()
	if not check(entry != null and entry.research_id == &"keep_storage" and entry.food_cost == 150 and entry.iron_cost == 100 and entry.energy_cost == 0 and keep.rules.storage_upgrade == 1000,"A Keep's Expanded Storage should cost 150 Food and 100 Iron and add 1,000"): return
	if not check(keep.job_cost(keep.STORAGE_JOB) == {&"food": 150, &"iron": 100},"The Keep should price it in Food and Iron: %s" % keep.job_cost(keep.STORAGE_JOB)): return
	var before: int = keep.storage_capacity
	if not check(before == keep.rules.keep_storage_capacity and second.storage_capacity == before and keep.raw_ceiling() == before,"Both Keeps should start with the Keep store: %d" % before): return
	stock(keep,600,400); stock(second,600,400)
	# The card's tile: on its fixed slot, key S, priced in Food and Iron from this Keep.
	show(keep)
	var tile: Button = hud.card.get_node("DepotStorage")
	if not check(tile.visible and not tile.disabled and hud.hotkey_text(tile) == "S","The Keep card should show Expanded Storage with key S"): return
	# The card shows the Keep, in the Knights' cobalt (play-test of 2026-12-10: it showed a Depot).
	if not check(tile.icon != null and tile.icon.resource_path == "res://assets/ui/command_cards/knights/sl_research_keep_storage.png","The tile should have the Keep's card: %s" % (tile.icon.resource_path if tile.icon != null else "none")): return
	if not check(tile.tooltip_text.contains("Expanded Storage") and tile.tooltip_text.contains("from %s" % keep.name),"The tile should say what it is and who pays: %s" % tile.tooltip_text): return
	var parts: Array = hud.tile_costs.get("DepotStorage",{}).get("parts",[])
	if not check(parts.size() == 2 and parts[0][0] == &"food" and parts[0][1] == 150 and parts[1][0] == &"iron" and parts[1][1] == 100,"The tile's price should be 150 Food and 100 Iron: %s" % [parts]): return
	# No two tiles on the Keep card share a slot.
	var slots := {}
	for button in hud.card.get_children():
		if button is Button and button.visible and hud.SLOTS.has(str(button.name)):
			var slot: int = hud.SLOTS[str(button.name)]
			if not check(not slots.has(slot),"%s and %s share slot %d on the Keep card" % [slots.get(slot),button.name,slot]): return
			slots[slot] = button.name
	# Clicked, it queues here and this Keep pays when it starts; the other Keep pays nothing.
	tile.pressed.emit()
	if not check(keep.queue == 1 and keep.pending == [keep.STORAGE_JOB] and keep.head_paid,"Expanded Storage should be queued and paid: queue %d" % keep.queue): return
	if not check(keep.food == 450 and keep.iron == 300 and second.food == 600 and second.iron == 400,"Only this Keep should pay: %d F / %d I here, %d F / %d I there" % [keep.food,keep.iron,second.food,second.iron]): return
	if not check(not keep.request_storage_research() and keep.queue == 1,"It should not be queued twice"): return
	show(keep)
	if not check(hud.context.get_node("Production/Head/Label").text == "Researching · Expanded Storage" and hud.queue_strip.slots.size() == 1 and tile.disabled,"The queue should show the research: '%s'" % hud.context.get_node("Production/Head/Label").text): return
	# Cancel gives it back whole; queued again, it runs its time and only this Keep gains the room.
	if not check(keep.cancel_current() and keep.queue == 0 and keep.food == 600 and keep.iron == 400,"Cancel should refund it: %d F / %d I" % [keep.food,keep.iron]): return
	if not check(keep.request_storage_research(),"It should queue again"): return
	var seconds := 0.0
	while keep.queue > 0 and seconds < entry.seconds+2.0:
		keep._process(1.0/60)
		seconds += 1.0/60
	if not check(keep.queue == 0 and absf(seconds-entry.seconds) < 0.1,"It should take %.0f s: %.2f s, queue %d" % [entry.seconds,seconds,keep.queue]): return
	if not check(keep.storage_researched and keep.storage_capacity == before+1000 and keep.raw_ceiling() == before+1000,"The paying Keep should store 1,000 more, its ceiling with it: %d, ceiling %d" % [keep.storage_capacity,keep.raw_ceiling()]): return
	if not check(second.storage_capacity == before and not second.storage_researched,"The other Keep should keep its store: %d" % second.storage_capacity): return
	# The room is real: it takes stock past its old store, and drop-offs don't wait at the old ceiling.
	keep.stockpile.deposit(&"wood",before)
	if not check(keep.stockpile.total() > before and not keep.holds_dropoff(&"wood"),"It should hold more than before: %d" % keep.stockpile.total()): return
	# Once only: greyed out here, still offered at the second Keep.
	show(keep)
	if not check(tile.visible and tile.disabled and tile.tooltip_text.contains("researched") and hud.info.get_node("Details").text.contains("Expanded Storage"),"Researched, the tile should be greyed out: %s" % tile.tooltip_text): return
	if not check(not keep.request_storage_research() and keep.queue == 0,"It should not be researched twice"): return
	show(second)
	if not check(tile.visible and not tile.disabled,"The second Keep should still offer it"): return
	print("KEEP_STORAGE_TEST_PASSED")
	quit(0)
