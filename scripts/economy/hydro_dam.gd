extends Node3D
## A Cyborg Hydro Dam (Round 3, docs/ROUND3_CYBORG_ECONOMY.md). It stands across one of the map's dam channels
## (TerrainGrid.dam_channels) and burns nothing: every `stats.beat_seconds` it banks `stats.energy_per_beat`
## energy into the friendly Depot whose range covers it, while that Depot has the room. Nothing is pooled: the
## energy goes into that one Depot. A beat that finds the Depot full waits at its end, so blocked time banks
## nothing.
@export var stats: HydroDamStats
@export var team := "player"
var health := 600
var max_health: int:
	get: return stats.max_health
var assigned_depot: Node3D
var cells: Array[Vector2i] = []
var state := "Charging"
## Onboard capacitor (for turbines built outside Depot range; Cargo Trucks / Trains can haul it off).
var capacitor := 0
var energy: int:
	get: return capacitor
## Seconds into the current beat.
var beat_elapsed := 0.0
var _search_left := 0.0
@onready var ground = get_tree().get_first_node_in_group("terrain_grid")
## Whether `start..start+size` is valid open land within `reach` metres of water.
static func shore_valid(grid: Node, start: Vector2i, size: Vector2i, reach := 4.0) -> bool:
	if grid == null or not grid.is_footprint_valid(start,size): return false
	var tile: float = grid.tile_size
	var margin := ceili(reach/tile)
	for z in range(start.y-margin,start.y+size.y+margin):
		for x in range(start.x-margin,start.x+size.x+margin):
			var cell := Vector2i(x,z)
			if not grid.is_tile_in_bounds(cell) or grid.get_terrain(cell) != grid.Terrain.WATER: continue
			var dx := maxi(0,maxi(start.x-x,x-(start.x+size.x-1)))
			var dz := maxi(0,maxi(start.y-z,z-(start.y+size.y-1)))
			if Vector2(dx,dz).length()*tile <= reach: return true
	return false
func _ready() -> void:
	health = stats.max_health
	add_to_group("selectable_buildings")
	add_to_group("hydro_dams")
	var start: Vector2i = ground.get_tile_at_position(global_position)-stats.footprint/2
	if not shore_valid(ground,start,stats.footprint,stats.shore_distance):
		push_error("A Shoreline Hydro-Turbine must stand on open land within %.0f m of water" % stats.shore_distance)
		queue_free()
		return
	global_position = ground.tile_to_world(start)+Vector3(stats.footprint.x*0.5-0.5,0,stats.footprint.y*0.5-0.5)
	for z in range(start.y,start.y+stats.footprint.y):
		for x in range(start.x,start.x+stats.footprint.x):
			var cell := Vector2i(x,z)
			cells.append(cell)
			ground.set_tile_feature(cell,"occupied_by",_key())
	# Face the spillway & tailrace (+Z local) toward the nearest shoreline water tile.
	_face_nearest_water(start)
	# Its team_color surfaces take its side's paint (docs/TEAM_MARKERS.md).
	preload("res://scripts/components/team_paint.gd").apply(get_node_or_null("Visuals/Model"),team)
	if not source_valid(): find_source()
	_update_display()
## Rotates Visuals to face the nearest cardinal water direction beside the shoreline footprint.
func _face_nearest_water(start: Vector2i) -> void:
	var visuals := get_node_or_null("Visuals") as Node3D
	if visuals == null or ground == null: return
	var margin := ceili((stats.shore_distance + 2.0) / ground.tile_size)
	var best_dist := INF
	var best_dir := Vector3.ZERO
	for z in range(start.y - margin, start.y + stats.footprint.y + margin):
		for x in range(start.x - margin, start.x + stats.footprint.x + margin):
			var cell := Vector2i(x, z)
			if not ground.is_tile_in_bounds(cell) or ground.get_terrain(cell) != ground.Terrain.WATER: continue
			var w: Vector3 = ground.tile_to_world(cell)
			var d := Vector3(w.x - global_position.x, 0.0, w.z - global_position.z)
			var len_sq := d.length_squared()
			if len_sq > 0.01 and len_sq < best_dist:
				best_dist = len_sq
				best_dir = d
	if best_dir.length_squared() > 0.01:
		var yaw := atan2(best_dir.x, best_dir.z)
		visuals.rotation.y = roundf(yaw / (PI * 0.5)) * (PI * 0.5)
## Takes the nearest friendly Depot whose range covers it, as a Generator does (docs/DEPOT_RANGE.md).
func find_source() -> bool:
	var best: Node3D = null
	for depot in get_tree().get_nodes_in_group("depots"):
		if depot.is_queued_for_deletion() or depot.health <= 0 or not SupplySource.covers(depot,global_position,team): continue
		if best == null or depot.global_position.distance_to(global_position) < best.global_position.distance_to(global_position): best = depot
	assigned_depot = best
	return best != null
func source_valid() -> bool:
	return is_instance_valid(assigned_depot) and not assigned_depot.is_queued_for_deletion() and assigned_depot.team == team and assigned_depot.health > 0 and SupplySource.covers(assigned_depot,global_position,team)
func active() -> bool:
	if health <= 0: return false
	if source_valid(): return assigned_depot.stockpile.space() >= stats.energy_per_beat
	return capacitor + stats.energy_per_beat <= stats.capacitor_capacity
## Withdraws up to `amount` energy from the onboard capacitor (for Cargo Trucks / Trains).
func withdraw_energy(amount: int) -> int:
	var take := mini(maxi(0,amount),capacitor)
	capacitor -= take
	_update_display()
	return take
## Energy a second while it banks, for the HUD.
func output_rate() -> float:
	return float(stats.energy_per_beat)/stats.beat_seconds if active() else 0.0
func _process(delta: float) -> void:
	if health <= 0: return
	if not source_valid():
		_search_left -= delta
		if _search_left <= 0.0:
			_search_left = 0.5
			find_source()
	# If a covering Depot has room, drain any buffered capacitor energy into it first.
	if source_valid() and capacitor > 0 and assigned_depot.stockpile.space() > 0:
		var flush := mini(capacitor,assigned_depot.stockpile.space())
		assigned_depot.stockpile.deposit(&"energy",flush)
		capacitor -= flush
	beat_elapsed = minf(stats.beat_seconds,beat_elapsed+maxf(0.0,delta))
	if beat_elapsed >= stats.beat_seconds:
		if source_valid() and assigned_depot.stockpile.space() >= stats.energy_per_beat:
			assigned_depot.stockpile.deposit(&"energy",stats.energy_per_beat)
			beat_elapsed = 0.0
		elif not source_valid() and capacitor + stats.energy_per_beat <= stats.capacitor_capacity:
			capacitor += stats.energy_per_beat
			beat_elapsed = 0.0
	_update_display()
func describe_state() -> String:
	if health <= 0: return "Destroyed"
	if source_valid():
		if assigned_depot.stockpile.space() < stats.energy_per_beat: return "Paused · %s has no room" % assigned_depot.name
		return "Banking %d E every %s s into %s" % [stats.energy_per_beat,str(stats.beat_seconds),assigned_depot.name]
	if capacitor + stats.energy_per_beat > stats.capacitor_capacity:
		return "Capacitor full (%d/%d E) · send Depot or Cargo Truck" % [capacitor,stats.capacitor_capacity]
	return "Charging capacitor (%d/%d E · %d E/s)" % [capacitor,stats.capacitor_capacity,roundi(float(stats.energy_per_beat)/stats.beat_seconds)]
func _update_display() -> void:
	state = describe_state()
	$Status.text = "HYDRO-TURBINE · %s" % state
	var model := get_node_or_null("Visuals/Model")
	if model != null and model.has_method("show_running"): model.show_running(active())
func _key() -> String:
	return "hydro_dam_%s" % get_instance_id()
func _exit_tree() -> void:
	if not is_instance_valid(ground): return
	for cell in cells:
		if ground.tiles[cell.y*ground.grid_size.x+cell.x].occupied_by == _key(): ground.set_tile_feature(cell,"occupied_by",null)
func _leave_wreck() -> void:
	var model := get_node_or_null("Visuals/Model")
	if model == null or not model.has_method("has_death_clip") or not model.has_death_clip() or get_parent() == null: return
	model.reparent(get_parent())
	model.play_death()
func take_damage(amount: int) -> void:
	health = maxi(0,health-maxi(0,amount))
	if health <= 0:
		set_process(false)
		for group in get_groups(): remove_from_group(group)
		_leave_wreck()
		queue_free()
