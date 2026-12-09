extends Node3D
signal ownership_changed
@export var infantry_scene: PackedScene
@export var infantry_cost := 20 # Legacy test/readout alias for iron; payment uses UnitStats.
@export var rules: DepotRules
@export var team := "player"
@export var max_health := 1000 # Provisional building durability; no new enemy targeting.
var health := 1000
@export var initial_energy := -1
@export var initial_iron := -1
var stockpile := ResourceStockpile.new()
@export var storage_capacity_override := -1
var storage_capacity: int:
	get: return stockpile.capacity
	set(value): stockpile.resize(value)
var energy: int:
	get: return stockpile.amount(&"energy")
	set(value): stockpile.set_amount(&"energy",value)
@export var initial_wood := 0
@export var initial_coal := 0
## Generators assigned here stop once the Depot holds this much energy. The player sets it with the
## Depot panel's slider (docs/DEPOT_PANELS.md); at the Depot's storage capacity there is no ceiling.
@export_range(0,10000) var energy_ceiling := 600
## Generators assigned here leave this much coal for vehicle fuel. The player sets it on the Depot panel.
@export_range(0,10000) var coal_reserve := 60
const ENERGY_CEILING_STEP := 50
const COAL_RESERVE_STEP := 10
const COAL_RESERVE_MAX := 300
## The sliders' values, snapped to their steps and kept in range.
func set_energy_ceiling(value: float) -> void:
	energy_ceiling = clampi(snappedi(roundi(value),ENERGY_CEILING_STEP),0,storage_capacity)
func set_coal_reserve(value: float) -> void:
	coal_reserve = clampi(snappedi(roundi(value),COAL_RESERVE_STEP),0,COAL_RESERVE_MAX)
var wood: int:
	get: return stockpile.amount(&"wood")
	set(value): stockpile.set_amount(&"wood",value)
var iron: int:
	get: return stockpile.amount(&"iron")
	set(value): stockpile.set_amount(&"iron",value)
var coal: int:
	get: return stockpile.amount(&"coal")
	set(value): stockpile.set_amount(&"coal",value)
@export var initial_food := 0
var food: int:
	get: return stockpile.amount(&"food")
	set(value): stockpile.set_amount(&"food",value)
var capture_team := ""
var capture_progress := 0.0
const Rally = preload("res://scripts/production/rally.gd")
var pending: Array[String] = []
## Pay when it starts (docs/PRODUCTION_QUEUE.md): only the job at the head of the queue is paid for, once it starts.
## The ones behind it cost nothing until their turn, so cancelling one needs no refund.
var head_paid := false
## What the head job waits for while this stockpile is short, as the warning words it; "" while it isn't waiting.
var waiting_for := ""
## Where new units go (docs/RALLY_POINTS.md): right-click with this building selected; Shift adds stops.
var rally_points: Array[Dictionary] = []
## The chosen line for each queued train, in queue order: a piece of it, or null for any line.
var train_lines: Array = []
## Expanded Storage (docs/DEPOT_STORAGE.md): a job in this Depot's queue, paid by this Depot when it starts. Done, it
## adds DepotRules.storage_upgrade to this Depot's storage alone, once. The room stays with the Depot if it changes hands.
const STORAGE_JOB := "storage"
var storage_researched := false
## Enabled for newly constructed/deployed Depots, not prebuilt map fixtures.
@export var grant_construction_infantry := false
var construction_infantry_pending := false
var construction_infantry_spawned := false
func infantry_stats() -> UnitStats:
	var preview = infantry_scene.instantiate()
	var stats: UnitStats = preview.unit_stats
	preview.free()
	return stats

@export var print_seconds := 3.0
@export var dropoff_range := 8.5
@export var footprint := Vector2i(10,10)
@export var queue_limit := 3
## How much faster a cancelled truck's animation runs backwards.
@export_range(0.5,8,0.5) var cancel_speed := 2.0
var queue := 0
var cancelling := false
## Tiles reserved beside the Depot while a truck is being built there.
var truck_cells: Array[Vector2i] = []
## The same strip, kept free of buildings for as long as the Depot stands, so a truck build never stalls
## behind one (docs/DEPOT_MODEL.md). Units still cross it. Stored on each tile as "apron".
var apron_cells: Array[Vector2i] = []
var progress := 0.0
var cells: Array[Vector2i] = []
@onready var game = get_tree().get_first_node_in_group("skirmish")
@onready var ground = get_tree().get_first_node_in_group("terrain_grid")
func _ready() -> void:
	# The model's team_color surfaces (the Depot and its parked truck) take the side's paint, and change with it
	# when the Depot is captured (docs/TEAM_MARKERS.md).
	paint_team()
	ownership_changed.connect(paint_team)
	construction_infantry_pending = grant_construction_infantry and SupplySource.plays(team)
	if construction_infantry_pending: call_deferred("try_construction_infantry")
	stockpile = ResourceStockpile.new(storage_capacity_override if storage_capacity_override > 0 else default_storage_capacity())
	health = max_health
	add_to_group("selectable_buildings")
	# Startup priority reserves the enabled testing iron grant before other authored stock.
	iron = rules.testing_starting_iron if testing_iron_granted() else (rules.initial_iron if initial_iron < 0 else initial_iron)
	wood = initial_wood
	coal = initial_coal
	food = initial_food
	energy = rules.initial_energy if initial_energy < 0 else initial_energy
	$Territory.scale = Vector3.ONE * rules.construction_radius
	add_to_group("depots")
	add_to_group("capturable_buildings")
	add_to_group("headquarters")
	var center = ground.get_tile_at_position(global_position)
	var start: Vector2i = ground.find_buildable_footprint(center-footprint/2,footprint)
	if start.x < 0:
		push_error("No valid footprint for authored Depot")
		queue_free()
		return
	global_position = ground.tile_to_world(start)+Vector3(footprint.x*0.5-0.5,0,footprint.y*0.5-0.5)
	for z in range(start.y,start.y+footprint.y):
		for x in range(start.x,start.x+footprint.x):
			var cell := Vector2i(x,z)
			cells.append(cell)
			ground.set_tile_feature(cell,"occupied_by",_key())
	_reserve_apron()
## The value this Depot leaves on the tiles it holds.
func _key() -> String:
	return "depot_%s" % get_instance_id()
## Marks the truck strip as unbuildable. The model's heading is set before the Depot enters the tree.
func _reserve_apron() -> void:
	for cell in truck_side_cells():
		var tile: Dictionary = ground.tiles[cell.y*ground.grid_size.x+cell.x]
		if tile.has("apron"): continue
		tile["apron"] = _key()
		apron_cells.append(cell)
## The DepotRules testing iron grant applies unless this map's skirmish switches it off (testing_iron_grant).
func testing_iron_granted() -> bool:
	return rules.testing_starting_iron >= 0 and (not is_instance_valid(game) or game.get("testing_iron_grant") != false)
## Whether this Depot (or Keep) may queue a job costing `price`, by resource (a Keep's is in Food); when it can't,
## the player is told what is missing (docs/SHORTFALL_WARNINGS.md).
func _can_queue(action: String, price: Dictionary) -> bool:
	if not SupplySource.plays(team): return false
	var refused := PackedStringArray(["%s's queue is full (%d)" % [name,queue_limit]]) if queue >= queue_limit else Shortfall.reasons(get_tree(),team,self,price)
	if refused.is_empty(): return true
	game.notify(Shortfall.warning(action,refused),team)
	Shortfall.feed(game,self,team,self,price)
	return false
func request_infantry() -> bool:
	# Compatibility rejection: repeatable infantry production belongs to Barracks.
	game.notify("Depots grant one Deforester on establishment. Produce more at Barracks.",team)
	return false
func _process(delta: float) -> void:
	update_capture(delta)
	try_construction_infantry()
	if queue <= 0: progress = 0; head_paid = false; waiting_for = ""; $Progress.text = "%s DEPOT · E %d / I %d · capture %d%%" % [team,energy,iron,roundi(capture_progress/rules.capture_seconds*100)]; return
	if not SupplySource.plays(team): return
	if cancelling: _step_cancel(delta); return
	if not _pay_head(): $Progress.text = "Waiting for %s" % waiting_for; return
	var truck: bool = pending[0] == "truck"
	var seconds := current_seconds()
	if truck and truck_cells.is_empty():
		if $Visuals/Model.deploying(): $Progress.text = "Depot unfolding · truck waiting"; return
		if not _begin_truck(): _clear_idle_units(); $Progress.text = "Exit blocked · waiting"; return
	progress = minf(seconds,progress+delta)
	if truck: $Visuals/Model.show_truck(progress)
	$Progress.text = "%s %s · %d%%" % ["Researching" if pending[0] == STORAGE_JOB else "Printing",storage_entry().display_name if pending[0] == STORAGE_JOB else pending[0],roundi(progress/seconds*100)]
	if progress >= seconds:
		if truck: _complete_truck(); return
		if pending[0] == STORAGE_JOB: _complete_storage(); return
		# A cargo vehicle leaves by the side facing the Depot's rally point, if it has one (docs/RALLY_POINTS.md).
		var center = ground.get_tile_at_position(global_position)
		var spawn := Vector2i(-1,-1)
		if center != null: spawn = ProductionExit.first_free(ground,center,6,func(cell: Vector2i) -> bool: return ground.is_tile_valid(cell) and not ground.is_apron(cell),Rally.first_point(self))
		if pending[0] != "train" and spawn.x < 0: $Progress.text = "Exit blocked · waiting"; return
		var train_stop := {}
		if pending[0] == "train":
			train_stop = game.get_node("RailNetwork").spawn_stop(self,train_lines.front() if not train_lines.is_empty() else null)
			if train_stop.is_empty(): $Progress.text = "Train needs friendly track in the Depot loading area"; return
		var kind: String = pending.pop_front()
		head_paid = false
		if kind == "train" and not train_lines.is_empty(): train_lines.pop_front()
		var scene: PackedScene = infantry_scene
		if kind == "cargo": scene = game.get_node("DepotNetwork").cargo_scene
		elif kind == "train": scene = game.get_node("RailNetwork").train_scene
		var unit = scene.instantiate()
		# A vehicle starts full: its tank was free on this map, or paid for with it (job_cost).
		if "start_fuelled" in unit: unit.start_fuelled = true
		unit.position = train_stop.position if not train_stop.is_empty() else ground.tile_to_world(spawn)
		unit.team = team
		game.get_node("Entities/Units").add_child(unit,true)
		Rally.send(self,unit)
		queue -= 1
		progress = 0
		if kind == "infantry" and team == "player": game.units_printed += 1
		game.notify("%s ready at %s." % [kind,name],team)
## Seconds the job at the head of the queue takes.
func current_seconds() -> float:
	if not pending.is_empty() and pending[0] == STORAGE_JOB: return storage_entry().seconds
	return $Visuals/Model.truck_seconds() if not pending.is_empty() and pending[0] == "truck" else print_seconds
## The tiles a new truck stands on beside this Depot, or none if that ground is off the map.
func truck_side_cells() -> Array[Vector2i]:
	var side: AABB = $Visuals/Model.truck_side
	var result: Array[Vector2i] = []
	var a = ground.get_tile_at_position($Visuals/Model.to_global(side.position))
	var b = ground.get_tile_at_position($Visuals/Model.to_global(side.end))
	if a == null or b == null: return result
	for z in range(mini(a.y,b.y),maxi(a.y,b.y)+1):
		for x in range(mini(a.x,b.x),maxi(a.x,b.x)+1): result.append(Vector2i(x,z))
	return result
func _begin_truck() -> bool:
	var side := truck_side_cells()
	if side.is_empty(): return false
	for cell in side:
		if not ground.is_tile_valid(cell): return false
	for cell in side: ground.set_tile_feature(cell,"occupied_by",_key())
	truck_cells = side
	return true
## A truck waiting on idle units of this side standing on its strip sends them to the nearest open ground.
func _clear_idle_units() -> void:
	for cell in truck_side_cells():
		if not ground.is_tile_in_bounds(cell): continue
		var owner = ground.tiles[cell.y*ground.grid_size.x+cell.x].occupied_by
		if owner == null or not str(owner).begins_with("agent_"): continue
		var unit = instance_from_id(int(str(owner).trim_prefix("agent_")))
		if not is_instance_valid(unit) or unit.get("team") != team or unit.get("order") != "idle": continue
		var free_cell: Vector2i = ground.find_nearest_open_tile(cell)
		if free_cell.x >= 0: unit.command_move(ground.tile_to_world(free_cell))
func _release_truck_side() -> void:
	for cell in truck_cells:
		if ground.tiles[cell.y*ground.grid_size.x+cell.x].occupied_by == _key(): ground.set_tile_feature(cell,"occupied_by",null)
	truck_cells.clear()
## The chassis and trailer on the side become the real truck, on the same spot.
func _complete_truck() -> void:
	var where: Vector3 = $Visuals/Model.assembly.global_position
	pending.pop_front()
	head_paid = false
	queue -= 1
	progress = 0
	_release_truck_side()
	$Visuals/Model.finish_truck()
	var unit = game.get_node("DepotNetwork").truck_scene.instantiate()
	unit.start_fuelled = true
	unit.position = where
	# Printed units are the Depot's side's, whichever side plays it (docs/ENEMY_AI.md).
	unit.team = team
	game.get_node("Entities/Units").add_child(unit,true)
	unit.global_position = where
	unit.get_node("Visuals").rotation.y = $Visuals.rotation.y
	Rally.send(self,unit)
	game.notify("truck ready at %s." % name,team)
func can_cancel() -> bool:
	return SupplySource.plays(team) and queue > 0 and not pending.is_empty() and not cancelling
## Cancels the job in progress for a full refund. A truck first backs its animation out.
func cancel_current() -> bool:
	if not can_cancel(): return false
	if truck_cells.is_empty(): _drop_current()
	else: cancelling = true
	return true
func _step_cancel(delta: float) -> void:
	progress = maxf(0.0,progress-delta*cancel_speed)
	$Visuals/Model.show_truck(progress)
	$Progress.text = "Cancelling truck · %d%%" % roundi(progress/current_seconds()*100)
	if progress <= 0.0:
		_release_truck_side()
		_drop_current()
func _drop_current() -> void:
	var kind: String = pending.pop_front()
	if kind == "train" and not train_lines.is_empty(): train_lines.pop_front()
	var cost := job_cost(kind)
	queue -= 1
	progress = 0
	cancelling = false
	# Only a job that started was paid for (docs/PRODUCTION_QUEUE.md).
	var paid := head_paid
	head_paid = false
	waiting_for = ""
	if not paid: return
	for resource in cost: stockpile.deposit(resource,cost[resource])
func _job_cost(kind: String) -> Vector2i:
	match kind:
		"truck": return Vector2i(rules.truck_energy_cost,rules.truck_iron_cost)
		"cargo":
			var config = game.get_node("DepotNetwork").supply_rules
			return Vector2i(config.cargo_energy_cost,config.cargo_iron_cost)
		"train":
			var config = game.get_node("RailNetwork").rules
			return Vector2i(config.cargo_energy_cost,config.cargo_iron_cost)
		STORAGE_JOB: return Vector2i(storage_entry().energy_cost,storage_entry().iron_cost)
	return Vector2i.ZERO
func spend_local(energy_cost: int, iron_cost: int) -> bool:
	return stockpile.spend({&"energy":energy_cost,&"iron":iron_cost})
## The ceiling its stockpile stops taking workers' drop-offs at, 0 for none. A Depot has none short of its storage: its
## 1,400 ceiling on Iron, Wood and Coal was dropped after the play-test of 2026-12-01 (docs/ROUND3_CYBORG_ECONOMY.md).
## A Keep's is its whole store (keep.gd).
func raw_ceiling() -> int:
	return 0
## What counts toward the ceiling, and its name in a worker's state.
func raw_material_total() -> int:
	return stockpile.total()
func raw_ceiling_label() -> String:
	return "all resources"
func raw_ceiling_reached() -> bool:
	return raw_ceiling() > 0 and raw_material_total() >= raw_ceiling()
## Whether a worker's drop-off waits here: only at a ceiling, so never at a Depot.
func holds_dropoff(_kind: StringName) -> bool:
	return raw_ceiling_reached()
## Its storage when the scene sets none (DepotRules).
func default_storage_capacity() -> int:
	return rules.storage_capacity
func spend_resources(costs: Dictionary) -> bool:
	return stockpile.spend(costs)
func request_truck() -> bool:
	if not _can_queue("print a Depot truck",job_cost("truck")): return false
	return _queue_job("truck")
func request_cargo() -> bool:
	if not _can_queue("print a Cargo vehicle",job_cost("cargo")): return false
	return _queue_job("cargo")
## What a job costs, by resource: its energy and iron, and on a map where new vehicles get no free full tank, the coal
## for the vehicle's full tank (FuelRules.tank_coal, docs/FUEL_BATCH.md).
func job_cost(kind: String) -> Dictionary:
	var cost := _job_cost(kind)
	return Shortfall.price(cost.x,cost.y,0,0,FuelRules.tank_coal(game,_job_scene(kind)))
## The vehicle a job makes, or null for one that makes none.
func _job_scene(kind: String) -> PackedScene:
	match kind:
		"truck": return game.get_node("DepotNetwork").truck_scene
		"cargo": return game.get_node("DepotNetwork").cargo_scene
		"train": return game.get_node("RailNetwork").train_scene
	return null
## Puts `kind` in the queue (docs/PRODUCTION_QUEUE.md): paid at once when it is the only job, else when its turn
## comes. False, and nothing queued, if a lone job can't be paid.
func _queue_job(kind: String) -> bool:
	pending.append(kind)
	queue += 1
	if pending.size() == 1 and not _pay_head():
		pending.pop_back()
		queue -= 1
		waiting_for = ""
		return false
	return true
## Pays for the head job as it starts. While this stockpile is short it waits: the status says for what, and the
## alert feed tells the player once.
func _pay_head() -> bool:
	if head_paid: return true
	var cost := job_cost(pending[0])
	if spend_resources(cost):
		head_paid = true
		waiting_for = ""
		return true
	var short := Shortfall.missing(self,cost)
	if waiting_for.is_empty(): Shortfall.feed(game,self,team,self,cost)
	waiting_for = ", ".join(short) if not short.is_empty() else "its stock"
	return false
## What the queued jobs not yet paid for will cost as they start (docs/PRODUCTION_QUEUE.md).
func unpaid_cost() -> Dictionary:
	var out := {}
	for i in range(1 if head_paid else 0,pending.size()):
		var cost := job_cost(pending[i])
		for kind in cost: out[kind] = out.get(kind,0)+cost[kind]
	return out
## Takes queued job `index` out of the queue. Only a job not yet paid for goes: one behind the head, or the head
## while it waits to be paid. Nothing was spent on it, so nothing is refunded (docs/PRODUCTION_QUEUE.md). The job in
## progress is cancelled with `cancel_current`.
func can_cancel_queued(index: int) -> bool:
	return SupplySource.plays(team) and not cancelling and index >= 0 and index < pending.size() and (index > 0 or not head_paid)
func cancel_queued(index: int) -> bool:
	if not can_cancel_queued(index): return false
	_forget_job(index)
	pending.remove_at(index)
	queue -= 1
	if index == 0:
		progress = 0
		waiting_for = ""
	return true
## Drops what a queued job keeps in a list beside the queue: a train's chosen line.
func _forget_job(index: int) -> void:
	if pending[index] == "train":
		var nth := pending.slice(0,index).count("train")
		if nth < train_lines.size(): train_lines.remove_at(nth)
func generation_rate() -> float:
	var total := 0.0
	for generator in assigned_generators(): total += generator.output_rate()
	return total
func assigned_generators() -> Array[Node3D]:
	var found: Array[Node3D] = []
	for generator in get_tree().get_nodes_in_group("energy_generators"):
		if generator.assigned_depot == self and generator.health > 0: found.append(generator)
	return found
## The most its Generators could bank at once, each burning its faster fuel: the Depot panel's bar is
## measured against it.
func peak_generation_rate() -> float:
	var total := 0.0
	for generator in assigned_generators():
		var rules = generator.fuel_rules
		total += maxf(float(rules.wood_output)/rules.wood_seconds,float(rules.coal_output)/rules.coal_seconds)
	return total
func update_capture(delta: float) -> void:
	var teams: Array[String] = []
	for unit in get_tree().get_nodes_in_group("units"):
		if unit.health <= 0 or unit.is_depot_truck or unit.is_cargo_vehicle or not unit.can_capture_depots: continue
		if unit.global_position.distance_to(global_position) <= rules.capture_radius and not teams.has(unit.team): teams.append(unit.team)
	if teams.size() != 1 or teams[0] == team:
		capture_progress = 0
		capture_team = ""
		return
	if capture_team != teams[0]: capture_team = teams[0]; capture_progress = 0
	capture_progress += delta
	if capture_progress >= rules.capture_seconds:
		construction_infantry_pending = false
		team = capture_team
		ownership_changed.emit()
		capture_progress = 0
		capture_team = ""
		# Inventory changes hands intact; paid production is cancelled without refund.
		if not truck_cells.is_empty():
			_release_truck_side()
			$Visuals/Model.show_truck(0.0)
		cancelling = false
		pending.clear()
		train_lines.clear()
		queue = 0
		progress = 0
		head_paid = false
		waiting_for = ""
		game.get_node("DepotNetwork").select_depot(game.get_node("DepotNetwork").selected)
		game.notify("Depot captured by %s; local inventory retained, queue cancelled." % team)
func _exit_tree() -> void:
	if not is_instance_valid(ground): return
	_release_truck_side()
	for cell in cells:
		if ground.tiles[cell.y*500+cell.x].occupied_by == _key(): ground.set_tile_feature(cell,"occupied_by",null)
	for cell in apron_cells:
		var tile: Dictionary = ground.tiles[cell.y*ground.grid_size.x+cell.x]
		if tile.get("apron") == _key(): tile.erase("apron")
	apron_cells.clear()

func take_damage(amount: int) -> void:
	health = maxi(0,health-maxi(0,amount))
	if health <= 0:
		set_process(false)
		for group in get_groups(): remove_from_group(group)
		_leave_wreck()
		queue_free()
## The model stays behind to play its collapse, as units leave their corpses. The Depot itself is gone at
## once, so the wreck cannot be selected or targeted.
func _leave_wreck() -> void:
	var model := get_node_or_null("Visuals/Model")
	if model == null or not model.has_method("has_death_clip") or not model.has_death_clip(): return
	model.reparent(game if is_instance_valid(game) else get_parent())
	model.play_death()

func try_construction_infantry() -> bool:
	if not construction_infantry_pending or construction_infantry_spawned or not SupplySource.plays(team) or health <= 0: return false
	var spawn := ProductionExit.find_cell(ground,global_position,footprint,0,Rally.first_point(self))
	if spawn.x < 0: return false
	var unit = infantry_scene.instantiate()
	unit.team = team
	unit.position = ground.tile_to_world(spawn)
	game.get_node("Entities/Units").add_child(unit,true)
	Rally.send(self,unit)
	construction_infantry_pending = false
	construction_infantry_spawned = true
	game.notify("Deforester ready at %s." % name,team)
	return true

## Expanded Storage as this building researches it: a Depot's, paid in Energy and Iron (a Keep's is in keep.gd).
func storage_entry() -> ResearchStats:
	return rules.storage_research
## Why Expanded Storage can't be queued here now, or "" when it can. Each Depot or Keep researches it once.
func storage_research_blocker() -> String:
	var entry := storage_entry()
	if entry == null: return "%s does not research storage." % name
	if storage_researched: return "%s already has %s." % [name,entry.display_name]
	if pending.has(STORAGE_JOB): return "%s is already researching %s." % [name,entry.display_name]
	return ""
## Queues Expanded Storage here, paid by this Depot (or Keep) when it starts, as a truck is. False, with the reason
## told, when it can't be queued.
func request_storage_research() -> bool:
	if not SupplySource.plays(team) or health <= 0: return false
	var blocker := storage_research_blocker()
	if not blocker.is_empty(): game.notify(blocker,team); return false
	var entry := storage_entry()
	if not _can_queue("research %s" % entry.display_name,job_cost(STORAGE_JOB)): return false
	if not _queue_job(STORAGE_JOB): return false
	game.notify("%s queued at %s: %d more storage here when done." % [entry.display_name,name,rules.storage_upgrade],team)
	return true
## The research is done: this Depot (or Keep) gains the room. An energy ceiling at the old storage (no ceiling) stays at none.
func _complete_storage() -> void:
	pending.pop_front()
	head_paid = false
	queue -= 1
	progress = 0
	var before := storage_capacity
	storage_researched = true
	storage_capacity = before+rules.storage_upgrade
	if energy_ceiling >= before: energy_ceiling = storage_capacity
	if team == "player": Narrator.tell(self,Narrator.RESEARCH_COMPLETE)
	game.notify("%s researched at %s: it now stores %d." % [storage_entry().display_name,name,storage_capacity],team)
## `line`: a piece of the line the train starts on, when the Depot has more than one (docs/RAIL_PLANNING.md).
func request_train(line: Node3D = null) -> bool:
	if health <= 0 or not _can_queue("print a train",job_cost("train")): return false
	train_lines.append(line)
	if not _queue_job("train"):
		train_lines.pop_back()
		return false
	game.notify("Train queued%s; needs friendly track in this Depot loading area." % (" on the chosen line" if line != null else ""),team)
	return true
func paint_team() -> void:
	preload("res://scripts/components/team_paint.gd").apply(get_node_or_null("Visuals/Model"),team)
