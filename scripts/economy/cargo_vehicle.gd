extends "res://scripts/gameplay/unit_agent.gd"
@export var supply_rules: SupplyRules
@export var mobile_rules: MobileSupplyRules
var deployed := false
var supply_transition := ""
var supply_timer := 0.0
var storage_capacity: int:
	get: return stockpile.capacity
# Loose stock, spendable when deployed as a supply source. Energy also counts the coal the vehicle can burn
# for it, as a Generator does (pay_energy, docs/MOBILE_SUPPLY.md).
var energy: int:
	get: return stockpile.amount(&"energy")+energy_credit+coal_on_hand()*BURN.coal_output
var iron: int:
	get: return stockpile.amount(&"iron")
var wood: int:
	get: return stockpile.amount(&"wood")
var coal: int:
	get: return stockpile.amount(&"coal")
## How near a stop this vehicle must be to load or unload there. Trains use a Depot's rail ring instead.
func stop_reach(target: Node3D) -> float: return target.dropoff_range
var dropoff_range: float:
	get: return mobile_rules.dropoff_radius()
## Trains override this with their track position.
func on_friendly_track() -> bool: return true
## A vehicle deployed, packing or unpacking, or on a supply route keeps to its work when hit (docs/AGGRO.md); idle, it
## runs.
func reacts_to_aggro() -> bool:
	return super() and not deployed and supply_transition.is_empty() and not route_active
## How far its supplies reach while deployed: half a Depot's range (the Hearth-Wain overrides it).
func supply_radius() -> float: return mobile_rules.supply_radius()
func supplies_available() -> bool:
	if is_in_group("rail_trains") and not on_friendly_track(): return false
	return deployed and supply_transition.is_empty() and health > 0 and not _dead and (not route_active or route_paused) and _route.is_empty() and _moving_to.x < 0
func spend_local(energy_cost: int, iron_cost: int) -> bool:
	if not supplies_available() or energy < energy_cost or stockpile.amount(&"iron") < iron_cost: return false
	stockpile.withdraw(&"iron",iron_cost)
	pay_energy(energy_cost)
	return true
## A deployed Cargo vehicle pays energy by burning coal at the Generator's coal rate
## (assets/economy/generator_rules.tres): loose energy first, then energy left from the last coal burnt, then
## more coal (take_coal). The caller has checked `energy` covers it.
const BURN: GeneratorRules = preload("res://assets/economy/generator_rules.tres")
var energy_credit := 0
func pay_energy(amount: int) -> void:
	var due := amount-stockpile.withdraw(&"energy",mini(amount,stockpile.amount(&"energy")))
	while due > 0:
		if energy_credit <= 0:
			if not take_coal(): return
			energy_credit += BURN.coal_output
		var used := mini(due,energy_credit)
		energy_credit -= used
		due -= used
## Coal it can burn or hand to another vehicle's tank: loose coal, coal crates aboard, then its own fuel tank,
## which it may empty.
func coal_on_hand() -> int:
	return stockpile.amount(&"coal")+crate_units(&"coal")+(floori(fuel) if fuel_rules != null else 0)
## Takes one coal, in the order coal_on_hand lists; false when there is none.
func take_coal() -> bool:
	if stockpile.withdraw(&"coal",1) == 1: return true
	for crate in crates:
		if crate.kind != &"coal" or crate.amount <= 0: continue
		crate.amount -= 1
		if crate.amount <= 0:
			crates.erase(crate)
			_sync_reserved()
		return true
	if fuel_rules != null and fuel >= 1:
		fuel -= 1
		return true
	return false
func deploy_supplies() -> bool:
	if _dead or health <= 0 or deployed or not supply_transition.is_empty(): return false
	if is_in_group("rail_trains") and not on_friendly_track(): return false
	if route_active: pause_supply_route()
	else: _stop_route()
	order = "idle"
	supply_transition = "deploying"; supply_timer = 0
	return true
func pack_supplies() -> void:
	if not deployed and supply_transition != "deploying": return
	deployed = false # Withdraw availability before a movement order can be processed.
	supply_transition = "packing"; supply_timer = 0
func advance_supplies(delta: float) -> bool:
	if supply_transition.is_empty(): return false
	supply_timer += delta
	var duration: float = mobile_rules.deploy_seconds if supply_transition == "deploying" else mobile_rules.pack_seconds
	state = "%s supplies · %.1fs" % [supply_transition.capitalize(),maxf(0,duration-supply_timer)]
	if supply_timer >= duration:
		deployed = supply_transition == "deploying"
		supply_transition = ""; supply_timer = 0
		state = "Supplies deployed" if deployed else "Supplies packed"
	_update_display()
	return true

@export var initial_energy := 0
@export var initial_iron := 0
@export var initial_wood := 0
@export var initial_coal := 0
var origin_depot: Node3D
var destination_depot: Node3D
var stockpile := ResourceStockpile.new(100)
var carried_energy: int:
	get: return stockpile.amount(&"energy")
	set(value): stockpile.set_amount(&"energy",value)
var carried_iron: int:
	get: return stockpile.amount(&"iron")
	set(value): stockpile.set_amount(&"iron",value)
var carried_wood: int:
	get: return stockpile.amount(&"wood")
	set(value): stockpile.set_amount(&"wood",value)
var carried_coal: int:
	get: return stockpile.amount(&"coal")
	set(value): stockpile.set_amount(&"coal",value)
var requested_coal := 0
var requested_energy := 0
var requested_iron := 0
var requested_wood := 0
var repeating := false
var route_error := ""
var route_active := false
var route_paused := false
var stage := "loading"
var transfer_timer := 0.0
func _ready() -> void:
	stockpile.resize(supply_rules.cargo_capacity)
	stockpile.deposit(&"energy",initial_energy); stockpile.deposit(&"iron",initial_iron)
	stockpile.deposit(&"wood",initial_wood); stockpile.deposit(&"coal",initial_coal)
	is_cargo_vehicle = true
	can_gather = false; can_capture_depots = false
	add_to_group("mobile_supplies")
	max_health = supply_rules.cargo_health
	move_speed = supply_rules.cargo_speed
	super._ready()
func friendly_route_depot(node) -> bool:
	return is_instance_valid(node) and node.is_inside_tree() and not node.is_queued_for_deletion() and node.is_in_group("depots") and node.team == team and node.health > 0
func endpoints_friendly() -> bool:
	return friendly_route_depot(origin_depot) and friendly_route_depot(destination_depot)
func route_request_valid(origin, destination, energy: int, iron: int, wood: int, coal: int) -> bool:
	route_error = ""
	if _dead or health <= 0 or is_queued_for_deletion(): route_error = "Vehicle is unavailable."
	elif not friendly_route_depot(origin) or not friendly_route_depot(destination): route_error = "Choose two living friendly Depots."
	elif origin == destination: route_error = "Choose different loading and unloading Depots."
	elif energy < 0 or iron < 0 or wood < 0 or coal < 0: route_error = "Cargo amounts cannot be negative."
	elif energy+iron+wood+coal <= 0: route_error = "Choose at least one cargo unit to load."
	elif energy+iron+wood+coal > stockpile.capacity: route_error = "Combined cargo exceeds this vehicle's %d-unit capacity." % stockpile.capacity
	return route_error.is_empty()
func start_supply_route(origin: Node3D, destination: Node3D, energy: int, iron: int, repeat_route: bool, wood: int = 0, coal: int = 0) -> bool:
	# Assignment has no distance, coverage, current stock or current-path prerequisite.
	if not route_request_valid(origin,destination,energy,iron,wood,coal): return false
	order_queue.clear()
	pack_supplies()
	_disconnect_endpoints()
	_stop_route()
	origin_depot = origin
	destination_depot = destination
	origin_depot.ownership_changed.connect(_endpoint_changed)
	destination_depot.ownership_changed.connect(_endpoint_changed)
	origin_depot.tree_exiting.connect(_endpoint_changed)
	destination_depot.tree_exiting.connect(_endpoint_changed)
	requested_energy = energy
	requested_iron = iron
	requested_wood = wood
	requested_coal = coal
	repeating = repeat_route
	route_active = true
	route_paused = false
	stage = "unloading" if stockpile.total() > 0 else "loading"
	transfer_timer = 0
	order = "supply"
	state = "Route assigned · to %s" % (destination.name if stage == "unloading" else origin.name)
	return true
func _disconnect_endpoints() -> void:
	for depot in [origin_depot,destination_depot]:
		if not is_instance_valid(depot): continue
		if depot.ownership_changed.is_connected(_endpoint_changed): depot.ownership_changed.disconnect(_endpoint_changed)
		if depot.tree_exiting.is_connected(_endpoint_changed): depot.tree_exiting.disconnect(_endpoint_changed)
func _endpoint_changed() -> void:
	if route_active: pause_supply_route()
func pause_supply_route() -> void:
	_stop_route()
	route_paused = true
	transfer_timer = 0
	state = "Route paused · cargo retained"
func resume_supply_route() -> bool:
	if _dead or health <= 0: route_error = "Vehicle is unavailable."; return false
	if not route_active: route_error = "No delivery route is assigned."; return false
	if not endpoints_friendly(): route_error = "Both route endpoints must be living friendly Depots."; return false
	route_error = ""
	pack_supplies()
	route_paused = false
	state = "Route resumed"
	return true
func cancel_supply_route() -> void:
	_stop_route()
	_disconnect_endpoints()
	route_active = false
	route_paused = false
	transfer_timer = 0
	order = "idle"
	state = "Route cancelled · cargo retained"
func command_move(point: Vector3) -> void:
	_clear_fetch()
	pack_supplies()
	cancel_supply_route()
	super.command_move(point)

## Crate containers (docs/CRATE_CONTAINERS.md): Load picks up crates from the map (a clicked crate
## and those next to it, or the crates beside a Depot); Unload unpacks them into a Depot or deployed
## vehicle, or sets them down on open ground. Trips repeats the last Load/Unload pair.
const TRIP_MODES := ["once","all","repeat"]
var trips := "once"
## Carried crates, oldest first: {kind, amount}. Each fills one 25-unit slot of cargo space.
var crates: Array[Dictionary] = []
## The current stop: a crate, Depot or deployed vehicle (job_target), or a ground point.
var job_target: Node3D
var _job_requires_target := false
var job_point := Vector3.ZERO
var _trip_pickup := {}
## Crates of each resource to carry, {kind: count} (docs/CRATE_MANIFESTS.md). It stays on the vehicle,
## so every repeat trip loads the same mix.
var manifest := {}
func crate_slots() -> int: return stockpile.capacity/ResourceStockpile.CRATE
func manifest_total() -> int:
	var total := 0
	for kind in manifest: total += manifest[kind]
	return total
func manifest_add(kind: StringName) -> bool:
	if not ResourceStockpile.CRATED.has(kind) or manifest_total() >= crate_slots(): return false
	manifest[kind] = manifest.get(kind,0)+1
	return true
## Takes one crate of this resource off the manifest (all of them with `every`); false when it had none.
func manifest_remove(kind: StringName, every := false) -> bool:
	if manifest.get(kind,0) <= 0: return false
	manifest[kind] = 0 if every else manifest[kind]-1
	if manifest[kind] <= 0: manifest.erase(kind)
	return true
## Gives every free slot to this resource; false when there are none.
func manifest_fill(kind: StringName) -> bool:
	var free := crate_slots()-manifest_total()
	if free <= 0 or not ResourceStockpile.CRATED.has(kind): return false
	manifest[kind] = manifest.get(kind,0)+free
	return true
func manifest_text() -> String:
	var parts: Array[String] = []
	for kind in ResourceStockpile.KINDS:
		if manifest.get(kind,0) > 0: parts.append("%d %s" % [manifest[kind],kind])
	return " · ".join(parts)
## Crates still to load, {kind: count}. Crates already aboard count, so a partly unloaded crate is not doubled.
func manifest_missing() -> Dictionary:
	var missing := manifest.duplicate()
	for crate in crates:
		if missing.get(crate.kind,0) > 0: missing[crate.kind] -= 1
	return missing
func _has_crate_slot() -> bool:
	return crates.size() < crate_slots() and stockpile.space() >= ResourceStockpile.CRATE
func crate_units(kind: StringName = &"") -> int:
	var total := 0
	for crate in crates:
		if kind.is_empty() or crate.kind == kind: total += crate.amount
	return total
func _sync_reserved() -> void:
	stockpile.reserved = crates.size()*ResourceStockpile.CRATE
## A Depot or deployed Cargo vehicle that crates can be unpacked into (and loaded from beside).
func shipment_endpoint(node) -> bool:
	if not is_instance_valid(node) or node == self or not node.is_inside_tree() or node.is_queued_for_deletion() or node.get("team") != team: return false
	if node.is_in_group("depots"): return node.health > 0
	# A train also stops at a Forward Railhead (docs/ROUND3_TROOP_TRAINS.md).
	if node.is_in_group("railheads"): return is_in_group("rail_trains") and node.health > 0
	# Trains only use Depots with friendly track nearby; trucks also use deployed trucks.
	return not is_in_group("rail_trains") and node.is_in_group("mobile_supplies") and node.get("deployed") == true and node.health > 0
func _crate_stop(node) -> bool:
	return is_instance_valid(node) and node.is_in_group("supply_crates") and not node.is_queued_for_deletion() and node.team == team
## A queued build site (docs/SITE_CONSTRUCTION.md) that trucks can unload materials onto.
func _site_stop(node) -> bool:
	return is_instance_valid(node) and node.is_in_group("construction_plans") and not node.is_queued_for_deletion() and not node.finished and node.kind != &"rail" and node.team == team
## Whether this vehicle can stop there: trains need a Depot; trucks also take crates, open ground
## and, for unloading, build sites.
func stop_valid(kind: String, node, point) -> bool:
	if shipment_endpoint(node): return true
	if is_in_group("rail_trains"): return false
	if kind == "unload" and _site_stop(node): return true
	if kind == "load": return _crate_stop(node) or (node == null and point != null)
	# Ground drops need open land at or right next to the point.
	return node == null and point != null and CrateYard.free_cell(get_tree(),point,0,2) != null
func command_load(node: Node3D = null, point = null) -> void:
	_start_job("load",node,point)
func command_unload(node: Node3D = null, point = null) -> void:
	_start_job("unload",node,point)
func _start_job(kind: String, node: Node3D, point = null) -> void:
	if _crate_stop(node) and kind == "unload": point = node.global_position; node = null
	if not stop_valid(kind,node,point):
		# Named as this side has them: the Knights have Keeps, Railheads and pitched Hearth-Wains (play-test of 2026-12-10).
		var store := SupplySource.store_name(get_tree(),team)
		var vehicle := "a pitched Hearth-Wain" if store == "Keep" else "a deployed Cargo vehicle"
		game.notify(("Trains load and unload at friendly Keeps and Railheads." if store == "Keep" else "Trains load and unload at friendly Depots.") if is_in_group("rail_trains") else ("Choose a crate or a %s." % store if kind == "load" else "Choose a %s, %s, or open ground." % [store,vehicle]))
		return
	pack_supplies()
	cancel_supply_route()
	_stop_route()
	job_target = node
	_job_requires_target = shipment_endpoint(node) or _site_stop(node)
	job_point = node.global_position if is_instance_valid(node) else point
	order_target = node
	order = kind
	transfer_timer = 0
	state = "To %s %s" % [kind,stop_name({target = node, point = job_point})]
func stop_name(stop: Dictionary) -> String:
	var node = stop.get("target")
	if _crate_stop(node): return "crates"
	if _site_stop(node): return "at the %s site" % node.spec.title
	if is_instance_valid(node): return "at "+str(node.name)
	return "on ground"
## A short title for the HUD: the Depot's name, or a crate pickup or ground drop.
func stop_title(stop: Dictionary, pickup: bool) -> String:
	var node = stop.get("target")
	if _site_stop(node): return "%s site" % node.spec.title
	if is_instance_valid(node) and not _crate_stop(node): return str(node.name)
	return "Crate pickup" if pickup else "Ground drop"
## Pickup and delivery stops of the current crate trip ({target, point}), from the current order,
## the queue or the last pickup. Empty when there is no pair.
func shipment_stops() -> Array:
	var pickup := {target = job_target, point = job_point} if order == "load" else {}
	var delivery := {target = job_target, point = job_point} if order == "unload" else {}
	for entry in order_queue:
		if entry.kind == "load" and pickup.is_empty(): pickup = _entry_stop(entry)
		if entry.kind == "unload" and delivery.is_empty(): delivery = _entry_stop(entry)
	if pickup.is_empty(): pickup = _trip_pickup
	return [] if pickup.is_empty() or delivery.is_empty() else [pickup,delivery]
func _entry_stop(entry: Dictionary) -> Dictionary:
	var node = entry.get("target")
	return {target = node if is_instance_valid(node) else null, point = node.global_position if is_instance_valid(node) else entry.get("point",Vector3.ZERO)}
## The pickup and delivery Depots when both trip stops are Depots or deployed vehicles.
func shipment_pair() -> Array:
	var stops := shipment_stops()
	if stops.is_empty() or not shipment_endpoint(stops[0].target) or not shipment_endpoint(stops[1].target) or stops[0].target == stops[1].target: return []
	return [stops[0].target,stops[1].target]
func cycle_trips() -> String:
	trips = TRIP_MODES[(TRIP_MODES.find(trips)+1)%TRIP_MODES.size()]
	return trips
## Crates a Load at this stop would pick up: the clicked crate first (even when empty), then other
## filled crates next to it; or the filled crates beside a Depot or deployed vehicle.
func pickup_crates(node: Node3D, point: Vector3) -> Array[Node3D]:
	var result: Array[Node3D] = []
	if shipment_endpoint(node):
		for crate in CrateYard.beside(node):
			if crate.amount > 0: result.append(crate)
		return result
	if _crate_stop(node): result.append(node)
	for crate in CrateYard.crates_near(get_tree(),point,CrateYard.CLUSTER_RADIUS,team):
		if crate != node and crate.amount > 0: result.append(crate)
	return result
## Tops up to the manifest at a Depot or deployed vehicle. Crates set down beside it go first, then
## full crates are made from its stock. A shortage leaves the slot empty rather than changing the mix.
func _load_manifest(node: Node3D) -> int:
	var count := 0
	var missing := manifest_missing()
	for kind in ResourceStockpile.KINDS:
		var need: int = missing.get(kind,0)
		for crate in CrateYard.beside(node):
			if need <= 0 or not _has_crate_slot(): break
			if crate.resource_kind != kind or crate.amount <= 0: continue
			crates.append({kind = kind, amount = crate.amount})
			_sync_reserved()
			crate.queue_free()
			need -= 1; count += 1
		while need > 0 and _has_crate_slot() and node.stockpile.amount(kind) >= ResourceStockpile.CRATE:
			node.stockpile.withdraw(kind,ResourceStockpile.CRATE)
			crates.append({kind = kind, amount = ResourceStockpile.CRATE})
			_sync_reserved()
			need -= 1; count += 1
	return count
## Fetch (docs/TRUCK_WORKSITES.md): exact amounts for a build site. Crates set down beside the stop
## that fit inside the amount go first, then crates of up to 25 units are made from loose stock.
func _load_exact(node: Node3D) -> int:
	var count := 0
	for kind in ResourceStockpile.KINDS:
		var want: int = fetch_load.get(kind,0)
		for crate in CrateYard.beside(node):
			if want <= 0 or not _has_crate_slot(): break
			if crate.resource_kind != kind or crate.amount <= 0 or crate.amount > want: continue
			crates.append({kind = kind, amount = crate.amount})
			_sync_reserved()
			want -= crate.amount; count += 1
			crate.queue_free()
		while want > 0 and _has_crate_slot() and node.stockpile.amount(kind) > 0:
			var chunk := mini(mini(want,ResourceStockpile.CRATE),node.stockpile.amount(kind))
			node.stockpile.withdraw(kind,chunk)
			crates.append({kind = kind, amount = chunk})
			_sync_reserved()
			want -= chunk; count += 1
	return count
## Whether a Load at this stop would find anything to take.
func pickup_possible(node: Node3D, point: Vector3) -> bool:
	if not shipment_endpoint(node) or manifest.is_empty() or node.get("stockpile") == null: return not pickup_crates(node,point).is_empty()
	var missing := manifest_missing()
	for kind in missing:
		if missing[kind] <= 0: continue
		if node.stockpile.amount(kind) >= ResourceStockpile.CRATE or CrateYard.count_beside(node,kind) > 0: return true
	return false
func load_crates(node: Node3D, point: Vector3) -> int:
	# A Railhead stores nothing: a train there takes the crates set down round it.
	var stocked: bool = shipment_endpoint(node) and node.get("stockpile") != null
	if stocked and not fetch_load.is_empty(): return _load_exact(node)
	if stocked and not manifest.is_empty(): return _load_manifest(node)
	var count := 0
	for crate in pickup_crates(node,point):
		if crates.size() >= crate_slots() or stockpile.space() < ResourceStockpile.CRATE: break
		crates.append({kind = crate.resource_kind, amount = crate.amount})
		_sync_reserved()
		crate.queue_free()
		count += 1
	return count
## Loose units moved by the last Unload at a Depot or deployed vehicle, for the state line.
var loose_unloaded := 0
## Whether the last Unload offered the loose cargo too (only a Depot takes it).
var loose_offered := false
## Unpacks into a Depot or deployed vehicle (crates that don't fit stay aboard, partly emptied), or
## sets crates down on free tiles around a ground point. At a Depot or deployed vehicle the loose cargo
## goes in too: what workers delivered while this vehicle stood deployed beside a mine, a wood or coal.
func unload_crates(node: Node3D, point: Vector3) -> int:
	var count := 0
	loose_unloaded = 0
	loose_offered = false
	if _site_stop(node):
		# Loose cargo first, then crates; the site takes only what the build still lacks.
		for kind in ResourceStockpile.KINDS:
			var loose: int = stockpile.amount(kind)
			if loose > 0: stockpile.withdraw(kind,node.receive(kind,loose))
		for crate in crates.duplicate():
			var accepted: int = node.receive(crate.kind,crate.amount) if crate.amount > 0 else 0
			crate.amount -= accepted
			if crate.amount == 0: crates.erase(crate); count += 1
		_sync_reserved()
		return count
	# At a Railhead the crates go down round the platform, as on open ground.
	if is_instance_valid(node) and node.is_in_group("railheads"): point = node.global_position
	if shipment_endpoint(node) and node.get("stockpile") != null:
		var moved := {}
		for crate in crates.duplicate():
			var accepted: int = node.stockpile.deposit(crate.kind,crate.amount) if crate.amount > 0 else 0
			crate.amount -= accepted
			if accepted > 0: moved[crate.kind] = moved.get(crate.kind,0)+accepted
			if crate.amount == 0: crates.erase(crate); count += 1
		# Loose cargo into a Depot as far as it fits; the rest stays aboard. A deployed vehicle's small shared
		# space is left for what its own workers deliver.
		loose_offered = node.is_in_group("depots")
		for kind in (ResourceStockpile.KINDS if loose_offered else []):
			var loose: int = ResourceStockpile.transfer(stockpile,node.stockpile,kind,stockpile.amount(kind))
			if loose > 0:
				moved[kind] = moved.get(kind,0)+loose
				loose_unloaded += loose
		for kind in moved: game.delivered(node,kind,moved[kind])
	else:
		while not crates.is_empty():
			var cell = CrateYard.free_cell(get_tree(),point)
			if cell == null: break
			var crate: Dictionary = crates.pop_front()
			# An empty crate is not set down: emptied crates leave the map.
			if crate.amount <= 0: continue
			CrateYard.spawn(get_tree(),cell,crate.kind,crate.amount,team,CrateYard.faction_for(self))
			count += 1
	_sync_reserved()
	return count
func _crate_job(delta: float) -> void:
	# A picked-up or emptied crate stop becomes its ground point; a lost Depot ends the job.
	if not is_instance_valid(job_target): job_target = null
	if not _job_requires_target and is_instance_valid(job_target) and job_target.is_queued_for_deletion(): job_target = null
	if (_job_requires_target and not (shipment_endpoint(job_target) or _site_stop(job_target))) or (job_target != null and not stop_valid(order,job_target,job_point)):
		_stop_route()
		order = "idle"; job_target = null; order_target = null; transfer_timer = 0
		state = "Shipment stop lost · crates retained"; _update_display(); return
	_retry = maxf(0,_retry-delta)
	if not _route.is_empty() or _moving_to.x >= 0:
		_walk(delta); _update_display(); return
	var reach: float = stop_reach(job_target) if is_instance_valid(job_target) else 3.0
	if global_position.distance_to(job_point) > reach:
		transfer_timer = 0
		if _retry <= 0:
			state = "To %s %s" % [order,stop_name({target = job_target, point = job_point})]
			var routed: bool = _route_to_interaction(job_target,reach) if is_instance_valid(job_target) else _route_to_point(job_point)
			if not routed: state = "Shipment route blocked · retrying"
		_update_display(); return
	transfer_timer += delta
	state = "%s · %.1fs" % ["Loading" if order == "load" else "Unloading",maxf(0,supply_rules.transfer_seconds-transfer_timer)]
	if transfer_timer < supply_rules.transfer_seconds: _update_display(); return
	transfer_timer = 0
	var stop := {target = job_target if shipment_endpoint(job_target) or _site_stop(job_target) else null, point = job_point, requires_target = _job_requires_target}
	var label := stop_name({target = job_target, point = job_point})
	if order == "load":
		var exact := not fetch_load.is_empty()
		var loaded := load_crates(job_target,job_point)
		fetch_load = {}
		if loaded == 0 and crates.is_empty():
			if trips == "repeat" and not exact: state = "Waiting for %s %s" % ["stock" if not manifest.is_empty() and shipment_endpoint(job_target) else "crates",label]; _update_display(); return
			order = "idle"; job_target = null; state = "No crates %s" % label; _update_display(); return
		_trip_pickup = stop
		order = "idle"; job_target = null
		state = "Loaded %d crate%s %s" % [loaded,"" if loaded == 1 else "s",label]
	else:
		var site := _site_stop(job_target)
		var unloaded := unload_crates(job_target,job_point)
		order = "idle"; job_target = null
		if site: state = "Materials delivered to the build site"+(" · %d crate%s retained" % [crates.size(),"" if crates.size() == 1 else "s"] if not crates.is_empty() else "")
		else:
			state = "Unloaded %d crate%s" % [unloaded,"" if unloaded == 1 else "s"]
			if loose_unloaded > 0: state += " and %d loose" % loose_unloaded
			if not crates.is_empty(): state += " · %d retained, no space" % crates.size()
			if stockpile.total() > 0 and loose_offered: state += " · %d loose retained, no space" % stockpile.total()
		# Trips: return to the last pickup while it has crates (all) or forever (repeat).
		if trips != "once" and order_queue.is_empty() and not _trip_pickup.is_empty() and (not _trip_pickup.get("requires_target",false) or shipment_endpoint(_trip_pickup.target)):
			var pickup_target: Node3D = _trip_pickup.target if is_instance_valid(_trip_pickup.target) else null
			if trips == "repeat" or pickup_possible(pickup_target,_trip_pickup.point):
				order_queue.append({kind = "load", target = pickup_target, point = _trip_pickup.point, requires_target = _trip_pickup.get("requires_target",false)})
				order_queue.append({kind = "unload", target = stop.target, point = stop.point, requires_target = stop.requires_target})
	_update_display()
func command_return(target: Node3D = null) -> void:
	# Right-click: Load a crate; at a Depot or deployed vehicle, unload when carrying crates or loose cargo, else load.
	if _crate_stop(target) and not is_in_group("rail_trains"): _start_job("load",target)
	elif shipment_endpoint(target):
		var loose_to_depot := stockpile.total() > 0 and target.is_in_group("depots")
		_start_job("unload" if not crates.is_empty() or loose_to_depot else "load",target)
		# Only loose cargo aboard and crates on the manifest: unload it, then load the crates.
		if crates.is_empty() and loose_to_depot and not manifest.is_empty() and order == "unload": order_queue.push_front({kind = "load", target = target, point = null, requires_target = true})
	elif _site_stop(target) and not is_in_group("rail_trains"): command_fetch(target)
	else: game.notify("Load a crate, or unload at a friendly %s, a build site or on open ground." % SupplySource.store_name(get_tree(),team))

## Fetch (docs/TRUCK_WORKSITES.md): brings a build site exactly what it still lacks. Materials aboard
## go first; the rest is loaded at the nearest Depot or deployed vehicle holding it. Trucks fetching
## for the same site split the work, and the truck goes back until the site is covered.
var fetch_plan: Node3D
## Exact amounts to take at the next Load, {kind: units}.
var fetch_load := {}
## What this truck is bringing to fetch_plan, {kind: units}, so other trucks fetch only the rest.
var fetch_claim := {}
var _fetch_retry := 0.0
const FETCH_RETRY_SECONDS := 1.0
func run_order(entry: Dictionary) -> void:
	# Any order except the fetch's own steps ends the fetch.
	if entry.kind != "fetch" and not entry.get("fetch",false): _clear_fetch()
	if entry.kind == "fetch": command_fetch(entry.get("target"))
	else: super.run_order(entry)
func _clear_fetch() -> void:
	fetch_plan = null; fetch_claim = {}; fetch_load = {}
	if order == "fetch": order = "idle"; order_target = null
## True while this truck is working on a fetch for the plan.
func fetching(plan: Node3D) -> bool:
	return is_instance_valid(plan) and fetch_plan == plan and order in ["fetch","load","unload"]
## Materials and amounts this site still needs that no other truck is bringing.
func site_need(plan: Node3D) -> Dictionary:
	var need := {}
	for kind in plan.materials():
		var amount: int = plan.shortfall(kind)
		for unit in get_tree().get_nodes_in_group("mobile_supplies"):
			if unit != self and unit.has_method("fetching") and unit.fetching(plan): amount -= unit.fetch_claim.get(kind,0)
		if amount > 0: need[kind] = amount
	return need
## Units of a resource aboard, loose and in crates.
func cargo_units(kind: StringName) -> int:
	return stockpile.amount(kind)+crate_units(kind)
## New crates that still fit aboard.
func free_crate_slots() -> int:
	return maxi(0,mini(crate_slots()-crates.size(),stockpile.space()/ResourceStockpile.CRATE))
## The nearest stop holding any of these materials, preferring one that holds all of them.
func fetch_source(want: Dictionary) -> Node3D:
	var any: Node3D
	var candidates: Array[Node3D] = []
	for group in ["depots","mobile_supplies"]:
		for node in get_tree().get_nodes_in_group(group):
			if shipment_endpoint(node): candidates.append(node)
	candidates.sort_custom(func(a,b): return a.global_position.distance_squared_to(global_position) < b.global_position.distance_squared_to(global_position))
	for node in candidates:
		var held := 0
		var full := true
		for kind in want:
			var available := _available_at(node,kind)
			held += mini(available,want[kind])
			if available < want[kind]: full = false
		if full: return node
		if held > 0 and any == null: any = node
	return any
func _available_at(node: Node3D, kind: StringName) -> int:
	var total: int = node.stockpile.amount(kind)
	for crate in CrateYard.beside(node):
		if crate.resource_kind == kind: total += crate.amount
	return total
func command_fetch(plan: Node3D) -> void:
	if is_in_group("rail_trains") or not _site_stop(plan):
		_clear_fetch()
		if order == "idle": state = "Fetch needs a build site"
		return
	pack_supplies()
	cancel_supply_route()
	_stop_route()
	fetch_plan = plan
	order_target = plan
	var title: String = plan.spec.title
	var need := site_need(plan)
	if need.is_empty():
		_clear_fetch(); order = "idle"; order_target = null
		state = "The %s site has its materials" % title
		_update_display(); return
	# Materials already aboard count first; the rest fills free crate slots.
	var aboard := {}
	var want := {}
	var slots := free_crate_slots()
	for kind in ResourceStockpile.KINDS:
		if not need.has(kind): continue
		var carried := mini(need[kind],cargo_units(kind))
		if carried > 0: aboard[kind] = carried
		var more: int = need[kind]-carried
		var fits := mini(more,slots*ResourceStockpile.CRATE)
		if fits > 0:
			want[kind] = fits
			slots -= ceili(float(fits)/ResourceStockpile.CRATE)
	var source := fetch_source(want) if not want.is_empty() else null
	var steps: Array[Dictionary] = []
	fetch_claim = aboard.duplicate()
	if source != null:
		fetch_load = {}
		for kind in want:
			var take := mini(want[kind],_available_at(source,kind))
			if take > 0:
				fetch_load[kind] = take
				fetch_claim[kind] = fetch_claim.get(kind,0)+take
		steps.append({kind = "unload", target = plan, point = plan.global_position, requires_target = true, fetch = true})
		steps.append({kind = "fetch", target = plan})
		for i in steps.size(): order_queue.insert(i,steps[i])
		_start_job("load",source)
		state = "Fetching %s for the %s site from %s" % [_amounts_text(fetch_load),title,source.name]
		return
	if not aboard.is_empty():
		steps.append({kind = "fetch", target = plan})
		for i in steps.size(): order_queue.insert(i,steps[i])
		_start_job("unload",plan)
		state = "Delivering %s to the %s site" % [_amounts_text(aboard),title]
		return
	# Nothing aboard and no stop holds what the site needs: wait and look again.
	fetch_claim = {}
	order = "fetch"
	_fetch_retry = FETCH_RETRY_SECONDS
	state = "Waiting for %s for the %s site" % [" and ".join(PackedStringArray(need.keys().map(func(k): return str(k)))),title]
	_update_display()
func _amounts_text(amounts: Dictionary) -> String:
	var parts: Array[String] = []
	for kind in ResourceStockpile.KINDS:
		if amounts.get(kind,0) > 0: parts.append("%d %s" % [amounts[kind],kind])
	return ", ".join(parts)
func _fetch_wait(delta: float) -> void:
	if not _site_stop(fetch_plan):
		_clear_fetch(); order = "idle"; state = "Build site gone"; _update_display(); return
	_fetch_retry -= delta
	if _fetch_retry <= 0: command_fetch(fetch_plan)
	_update_display()
func _process(delta: float) -> void:
	if _dead: return
	_vehicle_process(delta)
	_animate(delta)
## The lid and ramp stand open while supplies are deployed or deploying, and during a transfer at a stop.
func _hatches_open() -> bool:
	return deployed or supply_transition == "deploying" or ((order in ["load","unload"] or route_active) and transfer_timer > 0.0)
func _load_fraction() -> float:
	return float(stockpile.total()+stockpile.reserved)/maxi(1,stockpile.capacity)
func _vehicle_process(delta: float) -> void:
	fuel_tick(delta)
	if advance_supplies(delta): return
	$SupplyRadius.visible = supplies_available() and (is_selected or game.get_node("DepotNetwork").selected == self)
	$SupplyRadius.scale = Vector3.ONE*supply_radius()
	if supplies_available():
		state = "Supplies deployed"
		_update_display()
		return
	if not route_active:
		if order in ["load","unload"]: _crate_job(delta)
		elif order == "fetch": _fetch_wait(delta)
		else: _order_process(delta)
		return
	if not endpoints_friendly():
		if not route_paused: pause_supply_route()
	if route_paused:
		_update_display()
		return
	_retry = maxf(0,_retry-delta)
	var target = origin_depot if stage == "loading" else destination_depot
	if not _route.is_empty() or _moving_to.x >= 0:
		_walk(delta)
		_update_display()
		return
	if global_position.distance_to(target.global_position) > stop_reach(target):
		transfer_timer = 0
		if _retry <= 0:
			state = "To %s · %s" % [target.name,stage]
			if not _route_to_interaction(target,stop_reach(target)): state = "Route blocked · retrying"
	else:
		if stage == "unloading" and destination_depot.stockpile.space() <= 0:
			transfer_timer = 0
			state = "Destination full · cargo retained"
			_update_display()
			return
		state = "%s · %.1fs" % [stage,supply_rules.transfer_seconds-transfer_timer]
		transfer_timer += delta
		if transfer_timer >= supply_rules.transfer_seconds:
			transfer_timer = 0
			if stage == "loading":
				var maxima := {&"energy": requested_energy, &"iron": requested_iron, &"wood": requested_wood, &"coal": requested_coal}
				for kind in ResourceStockpile.KINDS:
					ResourceStockpile.transfer(origin_depot.stockpile,stockpile,kind,maxima.get(kind,0))
				if stockpile.total() > 0: stage = "unloading"
				else: state = "Waiting for source stock"
			else:
				for kind in ResourceStockpile.KINDS:
					var moved: int = ResourceStockpile.transfer(stockpile,destination_depot.stockpile,kind,stockpile.amount(kind))
					if moved > 0: game.delivered(destination_depot,kind,moved)
				if stockpile.total() > 0: state = "Destination full · cargo retained"
				elif repeating: stage = "loading"
				else:
					cancel_supply_route()
					state = "Delivery complete"
	_update_display()
func _update_display() -> void:
	$SupplyRadius.visible = supplies_available() and (is_selected or game.get_node("DepotNetwork").selected == self)
	$SupplyRadius.scale = Vector3.ONE*supply_radius()
	$Status.text = "CARGO · %d/%d · %s" % [health,max_health,state]
	$Cargo.visible = stockpile.total() > 0
	$Cargo.text = "E %d / I %d / W %d / C %d" % [carried_energy,carried_iron,carried_wood,carried_coal]+(" · %d/%d crates" % [crates.size(),crate_slots()] if not crates.is_empty() else "")
func _exit_tree() -> void:
	_disconnect_endpoints()
	super._exit_tree()
