extends "res://scripts/economy/cargo_vehicle.gd"
## The Knights' Hearth-Wain (docs/ROUND3_HEARTH_WAIN.md) — redesigned as a future-tech levitating
## open-deck transport & supply platform gated with brilliant plated dragon armor:
## - Carries up to 6 foot units visibly standing on its open armored deck (`Slot_1`..`Slot_6`).
## - Boarded units perform 360-degree moving shots over the waist-high dragon-armor walls while the platform glides.
## - Still carries a 100-unit cargo hold (4 crates) and burns no fuel.
## - Pitched (Deploy, 2 s each way) it acts as a 15 m Knights supply hub (Forward Farms + Sentinel mana refill).
const RULES := preload("res://assets/economy/knights_rules.tres")
const MAX_PASSENGERS := 6
const BOARD_REACH := 6.0
const CRASH_DAMAGE_SHARE := 0.25
const CRASH_SLOW_SECONDS := 2.0
const CRASH_SLOW_FACTOR := 0.6

## A production building listens for this as it does on a Depot. A Wain is never captured, so it never fires: a
## building whose Wain packs up or dies picks another payer, keeping its queue.
signal ownership_changed

var passengers: Array[Node3D] = []
var food: int:
	get: return stockpile.amount(&"food")

func _ready() -> void:
	super._ready()
	add_to_group("hearth_wains")
	preload("res://scripts/components/team_paint.gd").apply(get_node_or_null("Visuals/Model"),team)

func _process(delta: float) -> void:
	super._process(delta)
	var rig := $Visuals.get_node_or_null("Model")
	if rig != null and rig.has_method("set_pitched"):
		rig.set_pitched(pitched())
	# Its crates stand on the deck, as its riders do.
	if rig != null and rig.has_method("set_crates"):
		rig.set_crates(crates.map(func(crate): return crate.kind))
	_sync_passengers()

func supply_radius() -> float:
	return RULES.hearth_radius

## Whether it is pitched now: deployed, settled and standing still.
func pitched() -> bool:
	return supplies_available()

## Open-deck levitating transport hooks (up to 6 foot units standing on deck, firing while moving).
func can_disembark_anywhere() -> bool:
	return true

func board_reach() -> float:
	return BOARD_REACH

func free_slots() -> int:
	_prune_passengers()
	return maxi(0, MAX_PASSENGERS - passengers.size())

func board_refusal() -> String:
	if _dead or health <= 0:
		return "This platform is destroyed."
	if free_slots() <= 0:
		return "%s is full (%d/%d aboard)." % [name, passengers.size(), MAX_PASSENGERS]
	return ""

func take_passenger(unit: Node3D) -> bool:
	if not TroopCars.refusal(unit, self).is_empty():
		return false
	if unit in passengers:
		return false
	for cell in unit._claimed.duplicate():
		unit._release(cell)
	unit._stop_route()
	unit.order = "idle"
	unit.order_target = null
	unit.order_queue.clear()
	unit.set_selected(false)
	unit.boarded_transport = self
	unit.boarded_slot = passengers.size()
	unit.state = "Aboard %s" % name
	passengers.append(unit)
	_sync_passengers()
	var rig := $Visuals.get_node_or_null("Model")
	if rig != null and rig.has_method("pulse_gate"):
		rig.pulse_gate(1.5)
	_update_display()
	return true

func disembark() -> int:
	_prune_passengers()
	if passengers.is_empty():
		return 0
	var count := _set_down_riders(false)
	var rig := $Visuals.get_node_or_null("Model")
	if rig != null and rig.has_method("pulse_gate"):
		rig.pulse_gate(1.5)
	if is_instance_valid(game):
		game.notify("%d rider%s disembarked from %s." % [count, "" if count == 1 else "s", name], team)
	return count

func _prune_passengers() -> void:
	for i in range(passengers.size() - 1, -1, -1):
		var u := passengers[i]
		if not is_instance_valid(u) or u.is_queued_for_deletion() or u.health <= 0 or u.boarded_transport != self:
			passengers.remove_at(i)

func _sync_passengers() -> void:
	_prune_passengers()
	if passengers.is_empty():
		return
	var rig := $Visuals.get_node_or_null("Model")
	var my_tile = ground.get_tile_at_position(global_position) if is_instance_valid(ground) else null
	for i in range(passengers.size()):
		var unit := passengers[i]
		unit.boarded_slot = i
		if rig != null and rig.has_method("slot_world_position"):
			unit.global_position = rig.slot_world_position(i)
		else:
			var col := -0.74 if i % 2 == 0 else 0.74
			var row := -1.26 + float(i / 2) * 1.26
			unit.global_position = $Visuals.to_global(Vector3(col, 1.27, row))
		if my_tile != null:
			unit.grid_position = my_tile

func _set_down_riders(crash: bool) -> int:
	var count := 0
	for unit in passengers.duplicate():
		passengers.erase(unit)
		if not is_instance_valid(unit) or unit.is_queued_for_deletion():
			continue
		unit.boarded_transport = null
		unit.boarded_slot = -1
		if is_instance_valid(ground):
			var center = ground.get_tile_at_position(global_position)
			if center != null:
				unit.grid_position = ground.nearest_actor_cell(center, unit.mobility_layer(), unit._owner_key())
				unit.global_position = ground.tile_to_world(unit.grid_position)
				unit._claim(unit.grid_position)
		unit.order = "idle"
		unit.order_target = null
		unit.state = "Thrown from %s" % name if crash else "Disembarked"
		if crash and unit.health > 0:
			unit.health = maxi(1, unit.health - roundi(unit.max_health * CRASH_DAMAGE_SHARE))
			unit.apply_slow(CRASH_SLOW_SECONDS, CRASH_SLOW_FACTOR)
		unit._update_display()
		count += 1
	_update_display()
	return count

func take_damage(amount: int) -> void:
	super.take_damage(amount)
	if _dead and not passengers.is_empty():
		_set_down_riders(true)

## Spends `costs` from its hold while pitched; false, spending nothing, when it is packed or short.
func spend_resources(costs: Dictionary) -> bool:
	if not pitched(): return false
	var due := {}
	for kind in costs:
		if costs[kind] > 0: due[kind] = costs[kind]
	return stockpile.spend(due)

## Food it can feed a Sentinel's reserve with: loose Food, then Food crates aboard.
func food_on_hand() -> int:
	return stockpile.amount(&"food")+crate_units(&"food")

## Takes `amount` Food, loose first, then from Food crates aboard; false, taking nothing, when it has less.
func take_food(amount: int) -> bool:
	if amount <= 0: return true
	if food_on_hand() < amount: return false
	var due := amount-stockpile.withdraw(&"food",mini(amount,stockpile.amount(&"food")))
	for crate in crates.duplicate():
		if due <= 0: break
		if crate.kind != &"food" or crate.amount <= 0: continue
		var used := mini(due,int(crate.amount))
		crate.amount -= used
		due -= used
		if crate.amount <= 0: crates.erase(crate)
	_sync_reserved()
	return true

func _update_display() -> void:
	super._update_display()
	_prune_passengers()
	var aboard := (" · %d/%d aboard" % [passengers.size(), MAX_PASSENGERS]) if not passengers.is_empty() else ""
	$Status.text = "HEARTH-WAIN · %d/%d · %s%s" % [health,max_health,"Hearth pitched" if pitched() else state,aboard]
	$Cargo.text = "F %d / W %d / I %d / C %d" % [food,carried_wood,carried_iron,carried_coal]+(" · %d/%d crates" % [crates.size(),crate_slots()] if not crates.is_empty() else "")
