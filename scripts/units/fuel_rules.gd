class_name FuelRules
extends Resource
## Editable prototype fuel values from docs/ECONOMY_PLAN.md; not recovered original balance.
## Fuel only applies in scenes whose skirmish root enables vehicle_fuel_required (see docs/FUEL_BATCH.md).
@export_range(0,1000,1) var reserve_capacity: float = 30.0
## Off leaves this vehicle type free to operate (Drone until landing rules are approved).
@export var consumes_fuel := true
@export_range(0,10,0.01) var coal_per_movement_unit := 0.10
## Coal burned every second while the vehicle is in the air, moving or not (the Drone, item 10 of the balance
## handoff). Out of coal, a flyer lands where it is and waits to be refuelled. 0 for ground vehicles.
@export_range(0,10,0.01) var coal_per_second_airborne := 0.0
@export_range(0,100,0.5) var refuel_coal_per_second := 5.0
## Energy a vehicle takes from a friendly Depot per metre moved inside its range, instead of fuel
## (docs/FUEL_BATCH.md). 0 leaves it on its tank everywhere.
@export_range(0,10,0.01) var depot_energy_per_metre := 0.2
@export_range(0,1,0.01) var low_fuel_fraction := 0.25
## Fallback for a vehicle made with no skirmish root (a scene run on its own): start with a full tank.
## A constant, not a static var: nothing sets it, and a static var kept this script alive at exit in a test that
## makes many units outside a map (unit_ground_disc_test), which CI counts as an engine error.
const TESTING_FULL_TANKS := true
## Whether a vehicle made now gets its full tank free. The map's skirmish decides (`testing_full_tanks`, on except on
## Balanced and Two Lakes); the fallback (TESTING_FULL_TANKS) applies only without one. Where it is off, the tank's
## coal is part of the vehicle's price (tank_coal). Every new vehicle starts full either way.
static func full_tanks_for(game: Node) -> bool:
	if is_instance_valid(game) and game.get("testing_full_tanks") is bool: return game.testing_full_tanks
	return TESTING_FULL_TANKS
## Coal for a full tank of a vehicle `scene` makes (asked for on 2026-12-06, docs/FUEL_BATCH.md). Where fuel is on
## (`vehicle_fuel_required`) and new vehicles get no free full tank (`testing_full_tanks` off), a vehicle's price
## takes this much coal on top and it starts full. 0 for a unit with no tank, or where tanks are free.
static func tank_coal(game: Node, scene: PackedScene) -> int:
	if scene == null or not is_instance_valid(game) or game.get("vehicle_fuel_required") != true or full_tanks_for(game): return 0
	return tank_size(scene)
## The coal a vehicle scene's full tank holds, read from the scene without making the unit: 0 with no tank, or one
## that burns nothing. A scene made from another (an inherited one) reads its base's when it sets none itself.
static func tank_size(scene: PackedScene) -> int:
	var state := scene.get_state()
	for i in range(state.get_node_property_count(0)):
		if state.get_node_property_name(0,i) != &"fuel_rules": continue
		var rules = state.get_node_property_value(0,i)
		# Read by name, not `is FuelRules`: a script naming its own class keeps itself alive at exit, which CI
		# counts as an engine error (unit_ground_disc_test).
		return ceili(rules.reserve_capacity) if rules is Resource and rules.get("consumes_fuel") == true else 0
	var base = state.get_node_instance(0)
	return tank_size(base) if base is PackedScene else 0
