extends "res://scripts/gameplay/resource_node.gd"
## A Knights Farm (docs/KNIGHTS_ECONOMY.md). One Forester Maiden harvests grapes and carries the Food to a Keep, as a
## worker mines: each work beat gives `farm_food_per_beat` Food, and it never runs out. A second worker is refused.
## It is a flat field: any unit walks over it and nothing is built on it. While an enemy ground unit stands on it,
## it yields nothing. With `farmers_permanent` its worker is its Farmer for good (unit_agent.gd).
## Round 3 (docs/ROUND3_HEARTH_WAIN.md): it works only while a friendly Keep or pitched Hearth-Wain covers its centre
## (`covered`); otherwise it is dormant. A Grail Sentinel on or beside it while it works refills its reserve there,
## and each one doing so takes `draught_food` Food off the Farm's next payout (the Living Draught).
const RULES := preload("res://assets/economy/knights_rules.tres")
@export var team := "player"
var health := 300
var max_health: int:
	get: return RULES.farm_health
var assigned_depot: Node3D
var cells: Array[Vector2i] = []
## The Forester working it, if any.
var worker: Node3D
var _work_left := 0.0
# Tile centres in the aisles of the six-row model in vineyard_rows.py.
const PICK_AISLES := [1, 3, 6, 8]
const PICK_STOPS := [1, 2, 3, 4, 6, 7, 8]
const VINE_X := [-4.05, -2.43, -0.81, 0.81, 2.43, 4.05]
const VINE_Z := [-4.06, -2.77, -1.48, 0.0, 1.48, 2.77, 4.06]
var _pick_index := 0

func pick_cell() -> Vector2i:
	var stop := _pick_index / 2
	var aisle := stop / PICK_STOPS.size()
	var along := stop % PICK_STOPS.size()
	if aisle % 2 == 1: along = PICK_STOPS.size() - 1 - along
	return _rect.position + Vector2i(PICK_AISLES[aisle], PICK_STOPS[along])

func fruit_position() -> Vector3:
	# Two bunches per vine, on either side of its trunk. Alternate the row
	# visited from an aisle on successive stops.
	var stop := _pick_index / 2
	var along := stop % PICK_STOPS.size()
	var aisle := stop / PICK_STOPS.size()
	var row: int = [0, 1, 3, 4][aisle] + along % 2
	if aisle % 2 == 1: along = PICK_STOPS.size() - 1 - along
	var offset := 0.18 if _pick_index % 2 else -0.18
	return global_position + Vector3(VINE_X[row], 0, VINE_Z[along] + offset)

func next_vine() -> void:
	_pick_index = (_pick_index + 1) % (PICK_AISLES.size() * PICK_STOPS.size() * 2)
## An enemy ground unit stands on the field, so it yields nothing (checked every `farm_raid_check_seconds`).
var raided := false
var _raid_wait := 0.0
var _rect := Rect2i()
## Sentinels that drew on its Living Draught since its last payout, by instance id; each cuts that payout.
var _provisioned := {}
## Seconds since a Sentinel last drew on it, for its status.
var _since_provision := INF
## Whether it was dormant at its last check (no Keep or pitched Hearth-Wain covering it), for its label.
var dormant := false
## Lake water lies within `lakeside_water_distance` of its field: it gives `lakeside_food_per_beat` a beat
## (Round 3, docs/ROUND3_KNIGHTS_COAL.md). Set when it is built.
var lakeside := false
## Dry inland desert soil gives `desert_food_per_beat` when not lakeside.
var desert := false
@onready var ground = get_tree().get_first_node_in_group("terrain_grid")
func _ready() -> void:
	resource_kind = &"food"; resource_name = "Farm"
	amount = 1000000
	health = max_health
	var size: Vector2i = RULES.farm_footprint
	var centre = ground.get_tile_at_position(global_position)
	var start: Vector2i = centre-size/2 if centre != null else Vector2i.ZERO
	global_position = ground.tile_to_world(start)+Vector3(size.x*0.5-0.5,0,size.y*0.5-0.5)
	for z in range(start.y,start.y+size.y):
		for x in range(start.x,start.x+size.x):
			var cell := Vector2i(x,z)
			cells.append(cell)
			ground.set_field(cell,_key(),true)
	_rect = Rect2i(start,size)
	lakeside = lakeside_at(ground,start,size)
	desert = not lakeside and desert_at(ground,start,size)
	add_to_group("farms"); add_to_group("selectable_buildings")
	super._ready()
	remove_from_group("iron_deposits")
	if not is_in_group("resources"): add_to_group("resources")
	preload("res://scripts/components/team_paint.gd").apply(get_node_or_null("Visuals/Model"),team)
func _key() -> String: return "farm_%s" % get_instance_id()
## Whether a field of `size` at `start` has lake water within `lakeside_water_distance` of its edge.
static func lakeside_at(grid: Node, start: Vector2i, size: Vector2i) -> bool:
	var reach: float = RULES.lakeside_water_distance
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
## Whether at least half of the field's tiles sit on dry desert.
static func desert_at(grid: Node, start: Vector2i, size: Vector2i) -> bool:
	var dry := 0
	var total := size.x * size.y
	for z in range(start.y,start.y+size.y):
		for x in range(start.x,start.x+size.x):
			var cell := Vector2i(x,z)
			if grid.is_tile_in_bounds(cell) and grid.get_terrain(cell) == grid.Terrain.DESERT: dry += 1
	return dry * 2 >= total
## Food a work beat gives: 2x on a lakeside Farm, reduced on dry inland desert.
func food_per_beat() -> int:
	if lakeside: return RULES.lakeside_food_per_beat
	if desert: return RULES.desert_food_per_beat
	return RULES.farm_food_per_beat
## Mana granted per Living Draught beat: stronger on a lakeside Farm.
func draught_points() -> int:
	return RULES.lakeside_draught_points if lakeside else RULES.draught_points
## Why `unit` may not work it, or "" when it may: a Forester Maiden of its own side, while no other worker is on it
## (PR #136).
func worker_refusal(unit: Node3D) -> String:
	if health <= 0 or is_queued_for_deletion(): return "Farm unavailable"
	if not is_instance_valid(unit) or unit.get("team") != team: return "Farm belongs to the other side"
	var stats = unit.get("unit_stats")
	if stats == null or stats.unit_id != &"forester_maiden" or unit.get("health") <= 0 or unit.is_queued_for_deletion():
		return "A Farm requires a Forester Maiden"
	if worker_busy() and worker != unit: return "Farm already has a worker"
	return ""
## Whether `unit` may work it.
func accepts(unit: Node3D) -> bool:
	return worker_refusal(unit).is_empty()
func worker_busy() -> bool:
	if not is_instance_valid(worker) or worker.health <= 0 or worker.is_queued_for_deletion(): return false
	# A Farmer stays this Farm's worker on its way to the Keep and back.
	if RULES.farmers_permanent and worker.get("farm") == self: return true
	return worker.get("order") == "gather" and worker.get("source") == self
## Takes `unit` as its worker; false when another worker is on it.
func take_worker(unit: Node3D) -> bool:
	if not accepts(unit): return false
	worker = unit
	return true
func can_extract(asking: String) -> bool:
	return asking == team and health > 0 and not is_queued_for_deletion() and not raided and covered()
## Whether a living friendly Keep or a pitched friendly Hearth-Wain covers its centre (a Forward Farm needs the Wain).
func covered() -> bool:
	for group in ["keeps","hearth_wains"]:
		for node in get_tree().get_nodes_in_group(group):
			if SupplySource.covers(node,global_position,team): return true
	return false
## Whether a Sentinel may draw on it now: tilled, not raided and covered.
func provides_draught() -> bool:
	return health > 0 and not is_queued_for_deletion() and not raided and worker_busy() and covered()
## How far `point` is from the field, flat, in metres: 0 on it.
func distance_to_field(point: Vector3) -> float:
	var tile: float = ground.tile_size
	var low: Vector3 = ground.tile_to_world(_rect.position)-Vector3(tile,0,tile)*0.5
	var high: Vector3 = ground.tile_to_world(_rect.end-Vector2i.ONE)+Vector3(tile,0,tile)*0.5
	var dx := maxf(0.0,maxf(low.x-point.x,point.x-high.x))
	var dz := maxf(0.0,maxf(low.z-point.z,point.z-high.z))
	return Vector2(dx,dz).length()
## A Sentinel drew a beat of its Living Draught: its next payout is `draught_food` less for each one.
func provision(healer: Node3D) -> void:
	_provisioned[healer.get_instance_id()] = true
	_since_provision = 0.0
## The field footprint used for raids and placement.
func field_rect() -> Rect2i:
	return _rect
## Whether `point` lies on the field.
func on_field(point: Vector3) -> bool:
	var cell = ground.get_tile_at_position(point)
	return cell != null and _rect.has_point(cell)
## Whether an enemy ground unit stands on the field now.
func enemy_on_field() -> bool:
	for unit in get_tree().get_nodes_in_group("units"):
		if unit.get("team") == team or unit.get("health") == null or unit.health <= 0 or unit.is_queued_for_deletion(): continue
		if unit.has_method("mobility_layer") and unit.mobility_layer() == MobilityRules.Layer.AIR: continue
		if on_field(unit.global_position): return true
	return false
func extract(requested: int, asking := "") -> int:
	if not can_extract(asking): return 0
	_work_left = 1.5
	var cut: int = _provisioned.size()*RULES.draught_food
	_provisioned.clear()
	return mini(maxi(0,requested),maxi(0,food_per_beat()-cut))
func update_label() -> void:
	if not has_node("Label"): return
	var status := "Dormant · needs Keep or Hearth-Wain in range" if dormant else ("enemy on the field: no Food" if raided else ("harvesting" if worker_busy() else "no worker"))
	if not dormant and not raided and _since_provision < 1.5: status += " · Provisioning Grail"
	$Label.text = "%s · %s · %d/%d HP" % ["LAKESIDE FARM · %d Food/beat" % food_per_beat() if lakeside else "FARM",status,health,max_health]
func _process(delta: float) -> void:
	_work_left = maxf(0.0,_work_left-delta)
	_since_provision += delta
	_raid_wait -= delta
	if _raid_wait <= 0.0:
		_raid_wait = RULES.farm_raid_check_seconds
		raided = enemy_on_field()
		dormant = not covered()
	update_label()
	var model := get_node_or_null("Visuals/Model")
	# The vineyard's irrigation carriages water the rows while its Farmer works it (scenes/models/farm_model.tscn).
	if model != null and model.has_method("show_running"): model.show_running(_work_left > 0.0)
func take_damage(hit: int) -> void:
	health = maxi(0,health-maxi(0,hit))
	update_label()
	if health <= 0 and not is_queued_for_deletion():
		set_process(false)
		for group in get_groups(): remove_from_group(group)
		_leave_wreck()
		queue_free()
## The model stays behind to play its Die clip and death effect, as a Generator's does.
func _leave_wreck() -> void:
	var model := get_node_or_null("Visuals/Model")
	if model == null or not model.has_method("has_death_clip") or not model.has_death_clip() or get_parent() == null: return
	model.reparent(get_parent())
	model.play_death()
func _exit_tree() -> void:
	if not is_instance_valid(ground): return
	for cell in cells: ground.set_field(cell,_key(),false)
