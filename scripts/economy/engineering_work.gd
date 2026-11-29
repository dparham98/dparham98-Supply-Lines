class_name EngineeringWork
extends RefCounted
## A vehicle: a unit that runs on fuel (Tank, Derailer, Drone, Ubermech, trucks and trains). Infantry and other
## people have no fuel rules.
static func is_vehicle(node: Node) -> bool:
	return is_instance_valid(node) and node.is_in_group("units") and node.get("fuel_rules") != null
## What `team` may repair: its own buildings and units, and any mine. The Cyborgs' Deforesters repair every unit of
## theirs, people as well as vehicles; the Knights don't repair (docs/VEHICLE_REPAIR.md).
static func repairable(target: Node, team: String) -> bool:
	if not is_instance_valid(target) or target.health <= 0: return false
	if target.is_in_group("selectable_buildings"): return target.team == team or target.is_in_group("mines")
	return target.is_in_group("units") and target.team == team
## Whether `node` pays for repairs: a Depot or deployed Cargo truck, in Energy and Iron. A Keep or pitched
## Hearth-Wain holds no Energy, and the Knights don't repair.
static func pays_for_repair(node: Node) -> bool:
	return is_instance_valid(node) and not node.is_in_group("keeps") and not node.is_in_group("hearth_wains")
## The nearest stockpile of `team`'s that pays for repairs and whose range covers `point`.
static func nearest_payer(tree: SceneTree, point: Vector3, team: String) -> Node3D:
	for node in SupplySource.candidates(tree,point,team):
		if pays_for_repair(node): return node
	return null
static func payer_for(target: Node3D, team: String) -> Node3D:
	# A unit, or a Railhead, has no Depot of its own: the nearest stockpile whose range covers it.
	if target.is_in_group("units") or target.is_in_group("railheads"): return nearest_payer(target.get_tree(),target.global_position,team)
	if target.is_in_group("depots"): return target if target.team == team and pays_for_repair(target) else null
	if target.is_in_group("production_buildings") or target.is_in_group("energy_generators"):
		return target.assigned_depot if pays_for_repair(target.assigned_depot) and target.assigned_depot.team == team else null
	# Farms and Houses are the Knights', who don't repair.
	if target.is_in_group("farms") or target.is_in_group("houses"): return null
	# Mines have no fixed production wallet: latch the nearest covering friendly Depot once.
	var nearest: Node3D
	var distance := INF
	for depot in target.get_tree().get_nodes_in_group("depots"):
		var d: float = depot.global_position.distance_to(target.global_position)
		if depot.team == team and depot.health > 0 and d <= depot.rules.construction_radius and d < distance: nearest = depot; distance = d
	return nearest
static func tick(unit: Node3D, target: Node3D, payer: Node3D) -> bool:
	if target == unit or not repairable(target,unit.team) or target.health >= target.max_health: return false
	if not SupplySource.available(payer,unit.team) or not pays_for_repair(payer): return false
	# A unit is paid for by a stockpile whose range covers both the repairer and the unit.
	if payer.is_in_group("mobile_supplies") or target.is_in_group("units"):
		if not SupplySource.covers(payer,unit.global_position,unit.team) or not SupplySource.covers(payer,target.global_position,unit.team): return false
	else:
		if target.is_in_group("depots") and payer != target: return false
		if (target.is_in_group("production_buildings") or target.is_in_group("energy_generators")) and payer != target.assigned_depot: return false
		if target.is_in_group("mines") and payer.global_position.distance_to(target.global_position) > payer.rules.construction_radius: return false
	if unit.global_position.distance_to(target.global_position) > unit.engineering_rules.repair_range: return false
	var amount: int = mini(unit.engineering_rules.repair_hp,target.max_health-target.health)
	if amount <= 0: return false
	var rules: EngineeringRules = unit.engineering_rules
	if not payer.spend_local(rules.repair_energy,rules.repair_iron): return false
	target.health += amount
	return true
