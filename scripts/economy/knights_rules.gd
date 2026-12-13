class_name KnightsRules
extends Resource
## The Knights' economy (docs/KNIGHTS_ECONOMY.md): Farms, Houses and housing. Every number is a play-test
## starting point; edit `assets/economy/knights_rules.tres` and restart.
@export_group("Farm")
@export_range(0,10000) var farm_wood_cost := 30
## A Farm is a flat field: any unit walks over it and nothing is built on it (round 2 of the balance research).
@export var farm_footprint := Vector2i(10,10)
## Food gathered at each vine, and the time spent reaching for the bunch.
@export_range(1,100) var farm_food_per_beat := 2
@export_range(1,100) var desert_food_per_beat := 1
@export_range(0.1,3.0,0.05) var farm_pick_seconds := 0.7
## Round 3 (docs/ROUND3_KNIGHTS_COAL.md): a Farm with lake water within this many metres of its field is lakeside,
## and gives `lakeside_food_per_beat` a pick instead.
@export_range(0.0,50.0,0.5) var lakeside_water_distance := 8.0
@export_range(1,100) var lakeside_food_per_beat := 4
@export_range(1,100000) var farm_health := 300
## A Forester sent to a Farm becomes its Farmer for good: it works only a Farm, and builds, fells and goes nowhere
## else. When its Farm is lost it may take over an empty Farm and nothing else.
@export var farmers_permanent := true
## A Farm yields nothing while an enemy ground unit stands on its field. Seconds between checks.
@export_range(0.05,5.0,0.05) var farm_raid_check_seconds := 0.25
## While its Farm is raided, a Farmer shelters within this many metres of the Keep covering the Farm (Round 3 handoff).
@export_range(1.0,30.0,0.5) var farm_raid_shelter_distance := 6.0
@export_group("House")
@export_range(0,10000) var house_wood_cost := 40
@export var house_footprint := Vector2i(4,4)
## Housing a House adds while it stands inside a friendly Keep's range.
@export_range(0,100) var house_room := 8
@export_range(1,100000) var house_health := 300
@export_group("Hearth-Wain")
## Round 3 (docs/ROUND3_HEARTH_WAIN.md): a pitched Hearth-Wain is a Knights supply source of this radius, in metres:
## it pays plans, Chapterhouse and Forge costs and Stoke Braziers from its hold, takes drop-offs, and lets Farms stand
## and work in its range.
@export_range(1.0,60.0,0.5) var hearth_radius := 15.0
## It refills friendly Grail Sentinels within this many metres, `hearth_medic_points` reserve points for each
## `hearth_medic_food` Food from its hold, at `hearth_medic_rate` points a second.
@export_range(1.0,30.0,0.5) var hearth_medic_radius := 9.0
@export_range(0.1,100.0,0.1) var hearth_medic_rate := 12.5
@export_range(1,100) var hearth_medic_points := 10
@export_range(0,100) var hearth_medic_food := 1
@export_group("Living Draught")
## A Grail Sentinel short of reserve on or within `draught_reach` m of a working Farm (tilled, not raided, covered)
## gains `draught_points` a `draught_beat_seconds` beat; each one doing so cuts the Farm's next payout by
## `draught_food` Food.
@export_range(0.0,20.0,0.5) var draught_reach := 3.0
@export_range(1,100) var draught_points := 15
@export_range(1,100) var lakeside_draught_points := 24
@export_range(0.1,10.0,0.1) var draught_beat_seconds := 1.2
@export_range(0,10) var draught_food := 1
@export_group("Housing")
## Housing each standing Keep gives.
@export_range(0,100) var keep_room := 10
## Housing each unit takes, by unit id; units not listed take none. There is no upper limit on housing.
@export var housing := {&"forester_maiden": 1, &"warhound": 1, &"round_table_marine": 2, &"grail_sentinel": 2, &"questing_marine": 2, &"azure_dragon": 4, &"hearth_wain": 1, &"sky_pavilion": 1}
@export_group("Rail")
## Knights rail (docs/KNIGHTS_RAIL.md): a standing Dragon Yard (assets/buildings/dragon_yard.tres) lets the side lay
## maglev track from a Keep's iron, at the same price per metre as the Cyborgs, and builds the train, which leaves
## from a covering Keep with friendly track in its loading area.
@export_range(0,10000) var train_food_cost := 60
@export_range(0,10000) var train_wood_cost := 40
@export_range(0,10000) var train_iron_cost := 30
@export_range(1,600,1) var train_build_seconds := 30.0
@export_group("Air Balloon")
## Launch balloon (docs/AIR_BALLOON.md), a Keep ability: the balloon takes the full crates packed beside the Keep,
## up to `balloon_crates`, flies them to a point the player sees, sets them down and is gone. Each launch costs
## `balloon_wood_cost` Wood from the Keep. Its speed, health and sight are in assets/units/air_balloon.tres.
@export_range(0,10000) var balloon_wood_cost := 20
@export_range(1,8) var balloon_crates := 4
## Height the balloon flies at, and the Keep's rooftop dock it lifts off from, in metres.
@export_range(1.0,40.0,0.5) var balloon_cruise_height := 10.0
@export_range(0.0,20.0,0.5) var balloon_dock_height := 6.0
## How fast it climbs off the dock and comes down to land, in metres a second.
@export_range(0.5,20.0,0.5) var balloon_climb_rate := 2.5
## The chartered Sky-Pavilion (docs/ROUND3_SKY_PAVILION.md) cruises this high; it lifts off the balloon's dock and
## climbs at the balloon's rate. Its price, prep time, health, speed and sight are in assets/units/sky_pavilion.tres.
@export_range(1.0,40.0,0.5) var pavilion_cruise_height := 11.0
## The share of the Keep already built in the site a Sky-Pavilion sets down. The rest of the Keep's Wood and Iron
## comes down with it as piles on the site, for a Forester Maiden to build in.
@export_range(0.0,0.95,0.05) var pavilion_site_built := 0.5
@export_group("Roads")
## King's Roads (docs/KINGS_ROADS.md), Build → Road (D): a road costs this much Wood a metre of its centre line, paid
## by a friendly Keep whose range covers either end. Only new road is paid for, not road the side already has.
@export_range(0.0,20.0,0.05) var road_wood_per_metre := 0.5
## Cells across a road.
@export_range(1,7,2) var road_width := 3
## A friendly ground unit on its side's road goes this many times its speed, unless its own stats give it a road
## speed (UnitStats.road_speed: the Hearth-Wain's 7.5 m/s).
@export_range(1.0,3.0,0.05) var road_speed_scale := 1.3
## A road cell's share of the usual route cost for the side's ground units, so their routes take the road.
@export_range(0.1,1.0,0.05) var road_path_weight := 0.75
