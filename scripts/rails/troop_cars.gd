class_name TroopCars
extends RefCounted
## Troop cars (docs/ROUND3_TROOP_TRAINS.md): foot soldiers and workers of either side ride a friendly train. Each takes
## a crate slot (`RailRules.passenger_space`, 25 of the train's 300), shared with its crates. They board a stopped
## train at a station: inside a friendly Depot's or Keep's loading area, or at a Forward Railhead. They get off there
## (Disembark), or are thrown out when it derails.

## Whether `unit` can ride a train at all: a living ground unit on foot, with no fuel, no armour and not a giant.
## Deforester, Scout, Grenadier, Forester Maiden, Farmer, Warhound, the Marines and the Grail Sentinel can.
static func eligible(unit: Node) -> bool:
	if not is_instance_valid(unit) or not unit.is_in_group("units") or unit.get("health") == null or unit.health <= 0: return false
	if unit.is_in_group("rail_trains") or unit.get("is_cargo_vehicle") == true or unit.get("is_depot_truck") == true: return false
	if EngineeringWork.is_vehicle(unit) or unit.get("armoured") == true: return false
	var stats = unit.get("unit_stats")
	if stats == null or stats.giant: return false
	return unit.mobility_layer() == MobilityRules.Layer.GROUND
## Whether `node` can take foot passengers (a rail train or a levitating Hearth-Wain platform).
static func is_transport(node: Node) -> bool:
	return is_instance_valid(node) and (node.is_in_group("rail_trains") or node.is_in_group("hearth_wains")) and node.has_method("board_refusal") and node.has_method("take_passenger")
## Why `unit` can't board `transport` now, or "".
static func refusal(unit: Node, transport: Node) -> String:
	var train := is_instance_valid(transport) and transport.is_in_group("rail_trains")
	if not eligible(unit):
		return "Only foot soldiers and workers ride a train." if train else "Only foot soldiers and workers can board this platform."
	if not is_transport(transport) or transport.team != unit.team or transport.health <= 0:
		return "Board a friendly train." if train else "Board a friendly transport."
	return transport.board_refusal()
