class_name EngineeringRules
extends Resource
## Prototype rates/costs, not values recovered from the original design.
@export_range(1,1000) var repair_hp := 10
@export_range(0,1000) var repair_energy := 2
@export_range(0,1000) var repair_iron := 1
@export_range(0.1,30) var repair_interval := 1.0
@export_range(5,20) var repair_range := 7.0
@export_range(0,10000) var mine_energy_cost := 0
@export_range(0,10000) var mine_iron_cost := 25
@export var mine_footprint := Vector2i(2,2)
@export_range(1,100000) var mine_health := 1000
## Iron Mines are part of the map (docs/PERMANENT_IRON_MINES.md, 2026-12-03): every iron field has one from the start,
## none can be built and none destroyed. Coal Mines are unchanged. Off brings back building and destroying them.
@export var permanent_iron_mines := true
