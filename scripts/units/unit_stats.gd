class_name UnitStats
extends Resource
## Shared design data. Negative combat values mean unresolved, never zero damage.
@export var unit_id: StringName
@export var display_name: String
@export_range(1, 100000, 1) var max_health: int = 1
@export_range(0, 1000, 0.1) var movement_speed: float = 0.0
## Metres a second on its side's King's Roads (docs/KINGS_ROADS.md); 0 is its movement speed times the roads' scale
## (KnightsRules.road_speed_scale).
@export_range(0, 1000, 0.1) var road_speed: float = 0.0
@export_range(0, 1000, 0.1) var vision: float = 0.0
## Degrees a second the body turns while travelling (docs/PATHING.md).
@export_range(1, 3600, 1) var turn_rate: float = 360.0
## -1 means unspecified (Drone).
@export var attack_range: float = -1.0
## The main weapon cannot fire at anything nearer than this; 0 is no minimum (the Tank, docs/BASTION_TANK.md).
@export_range(0, 1000, 0.1) var min_attack_range: float = 0.0
## Set both only after interpreting/confirming the original notation.
@export var damage: int = -1
@export var attack_interval: float = -1.0
@export var combat_notation: String = ""
## Combat abilities. Splash radius is provisional balance, measured in map units.
@export var fire_while_moving := false
## Melee pursuit (docs/MELEE_PURSUIT.md): a unit that fires on the move with an attack range up to `melee_range`
## keeps closing on an attack order's target until it is within `pursuit_stop_distance` m, striking as it goes, and
## re-plans its way every `pursuit_replan_seconds` while within `pursuit_replan_within` m of a moving target.
@export_range(0, 20, 0.1) var melee_range: float = 4.0
@export_range(0, 10, 0.1) var pursuit_stop_distance: float = 1.6
@export_range(0.05, 2, 0.05) var pursuit_replan_seconds: float = 0.15
@export_range(0, 100, 0.5) var pursuit_replan_within: float = 12.0
@export_range(0, 100, 0.1) var splash_radius: float = 0.0
## -1 uses the base attack. Heavy targets are armoured units and buildings (CombatResolver.is_heavy).
@export var heavy_target_damage: int = -1
@export var heavy_target_interval: float = -1.0
## Share of the damage that units caught in the splash take, other than the one aimed at (docs/SEE_TO_SHOOT.md).
@export_range(0, 1, 0.05) var splash_share: float = 1.0
## Armour class (item 8 of the balance handoff): every unit is light or armoured; buildings are their own class.
## Armoured: Tank, Ubermech, Azure Dragon, and trains and trucks (set on their scenes, which have no UnitStats).
@export var armoured := false
## A giant (the Azure Dragon): a light target, so heavy damage doesn't apply, but big enough that Sundering Lances
## mark it and it can't ride a troop train (Round 3 handoff, docs/ROUND3_UNIT_STATS.md).
@export var giant := false
## Cells a big unit keeps clear round its own while it stands (docs/ROUND3_PLAYTEST_FIXES.md): other units stop that
## far off, so its model doesn't sink into theirs, and a group of them sent to one point is spread that far apart. 0
## holds just its own cell, as most units do. The Azure Dragon keeps 2.
@export_range(0, 4, 1) var body_cells: int = 0
## What the main weapon fires at (CombatResolver target classes). All four by default.
@export_flags("Light", "Armoured", "Flyer", "Building") var targets: int = 15
## A second weapon (the Ubermech's missile pods), fired at the targets it suits instead of the main weapon, between
## its minimum range and its range. -1 damage is none. It shares the main weapon's reload.
@export var second_damage: int = -1
@export var second_interval: float = -1.0
@export_range(0, 1000, 0.1) var second_range: float = 0.0
@export_range(0, 1000, 0.1) var second_min_range: float = 0.0
@export_flags("Light", "Armoured", "Flyer", "Building") var second_targets: int = 0
## The arc, centred on the hull's heading, inside which a unit on the move may fire; 360 lets it fire any way.
## Held in reserve against kiting (docs/SEE_TO_SHOOT.md); every unit has it at 360 for now.
@export_range(0, 360, 5) var moving_fire_arc: float = 360.0
@export_range(0, 100000, 1) var energy_cost: int = 0
@export_range(0, 100000, 1) var iron_cost: int = 0
@export_range(0, 100000, 1) var food_cost: int = 0
@export_range(0, 100000, 1) var wood_cost: int = 0
## Coal a unit costs (the Azure Dragon, once Knights coal costs land; docs/ROUND3_UNIT_STATS.md). 0 for none.
@export_range(0, 100000, 1) var coal_cost: int = 0
## What each level of the side's attack upgrades adds to a hit (docs/UPGRADES.md): to the main weapon's damage, its
## heavy damage (against armoured units and buildings) and the second weapon's.
@export_range(0, 100, 1) var attack_upgrade_bonus: int = 1
@export_range(0, 100, 1) var heavy_upgrade_bonus: int = 1
@export_range(0, 100, 1) var second_upgrade_bonus: int = 1
## Defensive only (the Forester Maiden): it never picks a target by itself, and attacks only when ordered to. Hit by a
## hostile on any other order, it runs (docs/ROUND3_PLAYTEST_FIXES.md): to the Keep or pitched Hearth-Wain whose
## range it stands in, else `flee_distance` straight away from what hit it. Once nothing has hit it for `flee_seconds`
## it goes back to what it was doing.
@export var defensive_only := false
@export_range(0, 30, 0.5) var flee_seconds: float = 5.0
@export_range(0, 60, 0.5) var flee_distance: float = 16.0
## Aggro (docs/AGGRO.md): how far from where it stood a unit chases a hostile that hit it before it gives up, and how
## near idle allies must stand to join in when it is hit.
@export_range(0, 200, 1) var aggro_leash: float = 24.0
@export_range(0, 100, 0.5) var aggro_help_radius: float = 12.0
## The only units it attacks, by unit id; empty for anything (docs/ROUND3_PLAYTEST_FIXES.md). The Warhound hunts
## Forester Maidens and nothing else: no other unit, and no building.
@export var prey: Array[StringName] = []
## Seconds a production building takes to print this unit at its base energy cost (1x power;
## docs/PRODUCTION_POWER.md). More power divides it.
@export_range(0.5, 600, 0.5) var build_seconds: float = 10.0
## Identifiers only; no ability behavior is inferred from this list.
@export var abilities: Array[StringName] = []
@export var mobility: MobilityRules
## Detects hidden things (armed mines) within this many metres for its side (Detection, docs/MINES.md). 0 for
## none: only the Drone (20) and the Warhound (15) detect, besides Depots and Keeps at their range.
@export_range(0, 200, 0.5) var detect_range: float = 0.0

func has_resolved_attack() -> bool:
	return attack_range >= 0.0 and damage >= 0 and attack_interval > 0.0

func validation_errors() -> PackedStringArray:
	var errors := PackedStringArray()
	if unit_id == &"": errors.append("Unit ID is required")
	if max_health <= 0 or movement_speed < 0 or vision < 0: errors.append("Invalid health, movement or vision")
	if energy_cost < 0 or iron_cost < 0 or food_cost < 0 or wood_cost < 0: errors.append("Costs cannot be negative")
	if build_seconds <= 0: errors.append("Build time must be positive")
	if attack_range < 0 and attack_range != -1: errors.append("Unknown range must be -1")
	if damage < 0 and damage != -1: errors.append("Unknown damage must be -1")
	if attack_interval <= 0 and attack_interval != -1: errors.append("Interval must be positive or -1")
	if (damage == -1) != (attack_interval == -1): errors.append("Resolve damage and interval together")
	if splash_radius < 0: errors.append("Splash radius cannot be negative")
	if min_attack_range < 0 or (min_attack_range > 0 and min_attack_range >= attack_range): errors.append("Minimum range must be below the range")
	if (heavy_target_damage == -1) != (heavy_target_interval == -1): errors.append("Resolve heavy damage and interval together")
	if second_damage >= 0 and (second_interval <= 0 or second_range <= 0 or second_min_range >= second_range or second_targets == 0): errors.append("Invalid second weapon")
	if heavy_target_damage < -1 or (heavy_target_interval <= 0 and heavy_target_interval != -1): errors.append("Invalid heavy attack")
	if mobility != null and mobility.clears_forest and mobility.layer != MobilityRules.Layer.FOREST: errors.append("Forest clearing requires forest mobility")
	return errors
