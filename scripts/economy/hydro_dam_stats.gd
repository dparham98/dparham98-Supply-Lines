class_name HydroDamStats
extends Resource
## A Cyborg Shoreline Hydro-Turbine. Stands on open land within `shore_distance` of water, spaced at least
## `min_spacing` from other friendly turbines. Burns nothing; banks `energy_per_beat` every `beat_seconds` into a
## covering friendly Depot, or into its onboard `capacitor_capacity` buffer for Cargo Trucks/Trains when outside Depot range.
@export var display_name := "Hydro-Turbine"
@export var energy_cost := 0
@export var iron_cost := 110
@export var footprint := Vector2i(4,4)
@export var max_health := 600
## Energy banked every `beat_seconds`: 12 every 1.0 s is 12 E/s.
@export_range(0,1000) var energy_per_beat := 12
@export_range(0.1,60,0.1) var beat_seconds := 1.0
@export_range(1.0,20.0,0.5) var shore_distance := 4.0
@export_range(0.0,100.0,1.0) var min_spacing := 30.0
@export_range(0,5000) var capacitor_capacity := 500
