extends SceneTree
# Production queue (docs/PRODUCTION_QUEUE.md): a job is paid for when it starts, not when it is queued, so a queued job
# cancels with nothing to refund.
# - Cyborg Barracks: three queued Infantry cost only the first; the others cancel for free; a head short of energy
#   waits, says what for and tells the alert feed once; it starts when the energy comes.
# - The HUD's queue strip: a slot per job and a dashed one per free place; a click takes out a job not paid for.
# - Depot: Cancel production refunds a job that started, and nothing for one that waits unpaid.
# - Keep: a queued Warhound holds its housing until it is taken out; trains and Sky-Pavilions keep their chosen line
#   and site in step with the queue.
# - What queued jobs still owe: the AI counts it as spent before it queues more, and the defeat check counts a job
#   as a unit to come only once it is paid for.
var game: Node3D
var network: Node
var hud: CanvasLayer
func _initialize() -> void: call_deferred("run")
func check(ok: bool, message: String) -> bool:
	if ok: return true
	push_error(message); quit(1); return false
func open(path: String) -> void:
	if is_instance_valid(game): game.free()
	game = load(path).instantiate()
	root.add_child(game)
	for i in range(3): await process_frame
	network = game.get_node("DepotNetwork")
	hud = game.get_node("Interface")
	game.set_process(false)
	hud.set_process(false)
	for group in ["units","depots"]:
		for node in get_nodes_in_group(group): node.set_process(false)
func site(kind: StringName, near: Vector3) -> Vector3:
	var spec: Dictionary = network.plan_spec(kind)
	for radius in range(10,100,4):
		for offset in [Vector3(radius,0,0),Vector3(-radius,0,0),Vector3(0,0,radius),Vector3(0,0,-radius)]:
			var point: Vector3 = near+offset
			var start: Vector2i = network.footprint_start(point,spec.size)
			if network.plan_terrain_valid(start,spec.size,kind) and not network.plan_overlaps(start,spec.size) and network.can_place_size(point,game.depot,spec.size): return point
	return Vector3.INF
func build(kind: StringName) -> Node3D:
	var point := site(kind,game.depot.global_position)
	if point == Vector3.INF: return null
	var plan = network.queue_plan(point,kind)
	if plan == null: return null
	plan.set_process(false)
	var building: Node3D = plan.complete_from_stock()
	if building != null: building.set_process(false)
	return building
## Runs `building` in 1/60 s steps until its queue shrinks.
func run_until_produced(building: Node3D, limit: float) -> bool:
	var start: int = building.queue
	var seconds := 0.0
	while building.queue == start and seconds < limit:
		building._process(1.0/60)
		seconds += 1.0/60
	return building.queue < start
func show(building: Node3D) -> void:
	game.selected_building = building
	for unit in get_nodes_in_group("units"): unit.set_selected(false)
	hud._process(0)
func click_slot(index: int) -> void:
	var event := InputEventMouseButton.new()
	event.button_index = MOUSE_BUTTON_LEFT
	event.pressed = true
	event.position = hud.queue_strip.slot_rect(index).get_center()
	hud.queue_strip._gui_input(event)
func short_alerts() -> int:
	var count := 0
	for alert in game.alerts:
		if alert.kind == "short": count += 1
	return count
func run() -> void:
	if not await barracks_queue(): return
	if not await depot_cancel(): return
	if not await keep_queue(): return
	if not await owed_and_defeat(): return
	print("PRODUCTION_QUEUE_CHECKS_PASSED")
	quit()

func barracks_queue() -> bool:
	await open("res://scenes/maps/resource_skirmish.tscn")
	var depot = game.depot
	depot.storage_capacity = 100000
	depot.energy = 1000; depot.iron = 1000
	var barracks := build(&"barracks")
	if not check(barracks != null,"No Barracks"): return false
	depot.energy = 1000; depot.iron = 1000
	var infantry: UnitStats = load("res://assets/units/infantry.tres")
	# Three queue; only the first is paid for.
	for i in range(3):
		if not check(barracks.request_unit(&"infantry"),"Infantry %d not queued" % (i+1)): return false
	if not check(depot.energy == 1000-infantry.energy_cost and depot.iron == 1000-infantry.iron_cost,"Only the first Infantry should be paid for: %d E, %d I" % [depot.energy,depot.iron]): return false
	if not check(barracks.head_paid and "paid when it starts" in game.message,"The others should be told they're paid when they start: %s" % game.message): return false
	if not check(not barracks.can_cancel_queued(0) and barracks.can_cancel_queued(1) and barracks.can_cancel_queued(2),"Only jobs not paid for can be taken out"): return false
	# The strip: three jobs, two dashed places, the paid head not clickable.
	show(barracks)
	var strip = hud.queue_strip
	if not check(strip.visible and strip.slots.size() == 3 and strip.limit == 5 and not strip.waiting,"The strip should show three jobs of five: %d/%d" % [strip.slots.size(),strip.limit]): return false
	if not check(not strip.slots[0].cancel and strip.slots[1].cancel and "paid for" in strip.slots[0].tip and "not paid for until it starts" in strip.slots[1].tip,"Slot tips wrong: %s / %s" % [strip.slots[0].tip,strip.slots[1].tip]): return false
	if not check(strip.get_combined_minimum_size().x >= 5*strip.SLOT,"The strip should be wide enough for five slots"): return false
	# A click on the paid head does nothing; on the third, takes it out with nothing to refund.
	click_slot(0)
	if not check(barracks.queue == 3,"The paid head shouldn't be taken out by a click"): return false
	click_slot(2)
	hud._process(0)
	if not check(barracks.queue == 2 and depot.energy == 1000-infantry.energy_cost and strip.slots.size() == 2,"A click should take out the third, for free: queue %d, %d E" % [barracks.queue,depot.energy]): return false
	# The second starts when the first is done; with no energy left it waits.
	depot.energy = 0
	var alerts := short_alerts()
	if not check(run_until_produced(barracks,20),"The first Infantry should finish"): return false
	barracks._process(0.1)
	barracks._process(0.1)
	if not check(not barracks.head_paid and "more energy" in barracks.waiting_for and "waiting for" in barracks.get_node("Status").text,"The second should wait for energy: '%s' / %s" % [barracks.waiting_for,barracks.get_node("Status").text]): return false
	if not check(short_alerts() == alerts+1 and game.alerts[0].text == "Not enough Energy","A waiting job should be told in the alert feed once: %s" % str(game.alerts.slice(0,2))): return false
	if not check(is_zero_approx(barracks.progress),"A waiting job shouldn't progress"): return false
	show(barracks)
	if not check(hud.context.get_node("Production/Head/Label").text.begins_with("Waiting · ") and hud.context.get_node("Production/Head/Value").text.ends_with(" energy") and strip.waiting and strip.slots[0].cancel and "waiting for" in strip.slots[0].tip,"The panel should say what the head waits for: %s" % hud.context.get_node("Production/Head/Value").text): return false
	# Energy comes: it pays and starts.
	depot.energy = 500
	barracks._process(0.1)
	if not check(barracks.head_paid and barracks.waiting_for.is_empty() and depot.energy == 500-infantry.energy_cost and barracks.progress > 0,"The waiting Infantry should pay and start: %d E" % depot.energy): return false
	show(barracks)
	if not check(" s left" in hud.context.get_node("Production/Head/Value").text and not strip.waiting,"The panel should give the time left: %s" % hud.context.get_node("Production/Head/Value").text): return false
	# A waiting head can be taken out with a click, for free; the queue empties and forgets the payment.
	if not check(run_until_produced(barracks,20) and barracks.queue == 0,"The second Infantry should finish"): return false
	# The click gate still asks that the payer could pay now.
	depot.energy = 2*infantry.energy_cost
	if not check(barracks.request_unit(&"infantry") and barracks.request_unit(&"infantry") and depot.energy == infantry.energy_cost,"Two more should queue, the first paid"): return false
	depot.energy = 0
	run_until_produced(barracks,20)
	barracks._process(0.1)
	show(barracks)
	if not check(not barracks.waiting_for.is_empty() and strip.slots.size() == 1 and strip.slots[0].cancel,"The waiting head should be clickable"): return false
	click_slot(0)
	if not check(barracks.queue == 0 and barracks.waiting_for.is_empty() and depot.energy == 0,"The waiting head should go for free"): return false
	# Another side's queue shows but doesn't cancel.
	barracks.team = "enemy"
	depot.energy = 1000
	barracks.pending.append(barracks.stats.unit_scenes[0]); barracks.pending.append(barracks.stats.unit_scenes[0])
	game.selected_building = barracks
	hud._process(0)
	if not check(strip.slots.size() == 2 and not strip.slots[1].cancel,"An enemy queue shouldn't be clickable"): return false
	click_slot(1)
	if not check(barracks.queue == 2,"An enemy job shouldn't be taken out"): return false
	return true

func depot_cancel() -> bool:
	await open("res://scenes/maps/resource_skirmish.tscn")
	var depot = game.depot
	depot.storage_capacity = 100000
	depot.energy = 1000; depot.iron = 1000
	var cost: Dictionary = depot.job_cost("cargo")
	if not check(depot.request_cargo() and depot.request_cargo(),"Cargo refused"): return false
	if not check(depot.energy == 1000-int(cost.energy) and depot.iron == 1000-int(cost.iron),"Only the first Cargo vehicle should be paid for: %d E" % depot.energy): return false
	# Taking the second out refunds nothing; cancelling the first refunds it whole.
	if not check(depot.cancel_queued(1) and depot.queue == 1 and depot.energy == 1000-int(cost.energy),"The queued one should go for free"): return false
	if not check(depot.cancel_current() and depot.queue == 0 and depot.energy == 1000 and depot.iron == 1000,"Cancel production should refund a job that started: %d E" % depot.energy): return false
	# A job waiting for its pay cancels with nothing back.
	depot.energy = 2*int(cost.energy)
	if not check(depot.request_cargo() and depot.request_cargo() and depot.energy == int(cost.energy),"Two more should queue"): return false
	depot.energy = 0
	depot.progress = depot.current_seconds()+1
	depot._process(0.1)
	depot._process(0.1)
	if not check(depot.queue == 1 and not depot.head_paid and "more energy" in depot.waiting_for and depot.get_node("Progress").text.begins_with("Waiting for"),"The second should wait: '%s'" % depot.waiting_for): return false
	show(depot)
	if not check(hud.context.get_node("Production/Head/Label").text == "Waiting · Cargo vehicle" and hud.context.get_node("Production/Head/Value").text.ends_with(" energy") and hud.queue_strip.slots.size() == 1 and hud.queue_strip.slots[0].cancel,"The Depot panel should show the waiting job"): return false
	depot.energy = 7
	if not check(depot.cancel_current() and depot.queue == 0 and depot.energy == 7 and depot.waiting_for.is_empty(),"An unpaid job cancels with no refund: %d E" % depot.energy): return false
	return true

func keep_queue() -> bool:
	await open("res://scenes/maps/arthurian_skirmish.tscn")
	var keep: Node3D = game.get_node("Entities/Buildings/Keep")
	keep.food = 600; keep.iron = 400
	for offset in [Vector3(16,0,-14),Vector3(-16,0,-14),Vector3(16,0,14)]:
		var house: Node3D = load("res://scenes/gameplay/house.tscn").instantiate()
		house.position = keep.global_position+offset
		game.get_node("Entities/Buildings").add_child(house)
		house.set_process(false)
	var warhound: UnitStats = keep.unit_stats_for_kind("warhound")
	var used := KnightHousing.used(self,"player")
	if not check(keep.request_warhound() and keep.request_warhound() and keep.request_warhound(),"Warhounds refused"): return false
	if not check(keep.food == 600-warhound.food_cost and keep.iron == 400-warhound.iron_cost,"Only the first Warhound should be paid for: F=%d I=%d" % [keep.food,keep.iron]): return false
	# Queued units hold their housing; taking one out frees it.
	if not check(KnightHousing.used(self,"player") == used+3*KnightHousing.cost(&"warhound"),"Queued Warhounds should hold housing"): return false
	show(keep)
	if not check(hud.queue_strip.slots.size() == 3 and hud.queue_strip.limit == keep.queue_limit and hud.queue_strip.slots[2].cancel,"The Keep's strip should show three Warhounds"): return false
	click_slot(2)
	if not check(keep.queue == 2 and keep.food == 600-warhound.food_cost and KnightHousing.used(self,"player") == used+2*KnightHousing.cost(&"warhound"),"Taking one out should free its housing and refund nothing"): return false
	# Waiting: the second waits for food, in the Keep's line and the panel.
	keep.food = 0
	for i in range(40):
		keep._process(0.5)
		if keep.queue == 1: break
	keep._process(0.1)
	if not check(keep.queue == 1 and "more food" in keep.waiting_for and keep.get_node("Progress").text.begins_with("Waiting for"),"The second Warhound should wait for food: '%s'" % keep.waiting_for): return false
	show(keep)
	if not check(hud.context.get_node("Production/Head/Label").text == "Waiting · Warhound" and hud.context.get_node("Production/Head/Value").text.ends_with(" food") and hud.queue_strip.waiting,"The Keep panel should show the wait"): return false
	keep.food = 600
	keep._process(0.1)
	if not check(keep.head_paid and keep.food == 600-warhound.food_cost,"The Warhound should pay when food comes"): return false
	# Lines and sites stay in step with the queue: taking out a queued train or Sky-Pavilion drops its own.
	keep.pending.clear(); keep.queue = 0; keep.progress = 0
	keep.head_paid = true
	keep.pending.append("train"); keep.pending.append("sky_pavilion"); keep.pending.append("train"); keep.pending.append("sky_pavilion")
	keep.queue = 4
	keep.train_lines.clear(); keep.train_lines.append(null); keep.train_lines.append(keep)
	keep.pavilion_sites.clear(); keep.pavilion_sites.append(Vector3(1,0,0)); keep.pavilion_sites.append(Vector3(2,0,0))
	if not check(keep.cancel_queued(2) and keep.train_lines.size() == 1 and keep.train_lines[0] == null,"Taking out the second train should drop its line"): return false
	if not check(keep.cancel_queued(1) and keep.pavilion_sites.size() == 1 and keep.pavilion_sites[0] == Vector3(2,0,0),"Taking out the first Sky-Pavilion should drop its site"): return false
	if not check(not keep.cancel_queued(0) and keep.queue == 2,"The paid head stays"): return false
	keep.pending.clear(); keep.queue = 0; keep.train_lines.clear(); keep.pavilion_sites.clear()
	return true

func owed_and_defeat() -> bool:
	await open("res://scenes/maps/resource_skirmish.tscn")
	var depot = game.depot
	depot.storage_capacity = 100000
	var barracks := build(&"barracks")
	if not check(barracks != null,"No Barracks"): return false
	depot.energy = 1000; depot.iron = 1000
	var infantry: UnitStats = load("res://assets/units/infantry.tres")
	var cargo: Dictionary = depot.job_cost("cargo")
	for i in range(3): barracks.request_unit(&"infantry")
	depot.request_cargo(); depot.request_cargo()
	var owed: Dictionary = barracks.unpaid_cost()
	if not check(owed.get(&"energy",0) == 2*infantry.energy_cost and owed.get(&"iron",0) == 2*infantry.iron_cost,"Two queued Infantry should owe their price: %s" % str(owed)): return false
	if not check(depot.unpaid_cost().get(&"energy",0) == cargo.energy,"The queued Cargo vehicle should owe its price: %s" % str(depot.unpaid_cost())): return false
	# The AI counts both as spent.
	var ai: Node = load("res://scripts/ai/enemy_player.gd").new()
	ai.team = "player"
	ai.process_mode = Node.PROCESS_MODE_DISABLED
	game.add_child(ai)
	var energy: int = depot.energy-2*infantry.energy_cost-int(cargo.energy)
	var iron: int = depot.iron-2*infantry.iron_cost-int(cargo.iron)
	if not check(ai.spare(depot,&"energy") == energy and ai.spare(depot,&"iron") == iron,"The AI should count queued jobs as spent: %d E, %d I, not %d, %d" % [ai.spare(depot,&"energy"),ai.spare(depot,&"iron"),energy,iron]): return false
	ai.free()
	# Defeat is losing every building (docs/END_SCREEN.md): with no units, funds or paid jobs, standing buildings
	# still keep the side in the game.
	for unit in get_nodes_in_group("units"):
		if unit.team == "player": unit.team = "test_inactive"
	for local in get_nodes_in_group("depots"):
		local.construction_infantry_pending = false
		local.energy = 0
		local.iron = 0
	game.outcome = ""
	game._process(0)
	if not check(game.outcome.is_empty(),"Paid jobs and buildings should keep the side in the game: %s" % game.outcome): return false
	barracks.head_paid = false
	depot.head_paid = false
	game._process(0)
	if not check(game.outcome.is_empty(),"Standing buildings should keep the side in the game: '%s'" % game.outcome): return false
	return true
