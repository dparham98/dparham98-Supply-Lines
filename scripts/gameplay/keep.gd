extends "res://scripts/gameplay/depot.gd"
## Arthurian Keep: local Food/Wood/Iron storage hub and frontline outpost that trains
## Forester Maidens and Warhounds from the Keep gatehouse (Train animation).

@export var forester_scene: PackedScene = preload("res://scenes/gameplay/forester_maiden.tscn")
@export var warhound_scene: PackedScene = preload("res://scenes/gameplay/warhound.tscn")
@export var balloon_scene: PackedScene = preload("res://scenes/gameplay/air_balloon.tscn")
## Found Keep (docs/ROUND3_SKY_PAVILION.md): the chartered Sky-Pavilion, and where each one queued here is bound.
@export var pavilion_scene: PackedScene = preload("res://scenes/gameplay/sky_pavilion.tscn")
var pavilion_sites: Array[Vector3] = []
## The Knights' coal train (docs/KNIGHTS_RAIL.md): ordered at a Dragon Yard, built here and leaving on this Keep's track.
@export var knights_train_scene: PackedScene = preload("res://scenes/gameplay/knights_train.tscn")

var _unit_stats_cache := {}

func testing_iron_granted() -> bool:
	return false

func _reserve_apron() -> void:
	pass

func _ready() -> void:
	if initial_energy < 0: initial_energy = 0
	super._ready()
	add_to_group("keeps")
	_paint_team()
	if not ownership_changed.is_connected(_paint_team):
		ownership_changed.connect(_paint_team)

func _paint_team() -> void:
	preload("res://scripts/components/team_paint.gd").apply(get_node_or_null("Visuals/Model"), team)

func _scene_for(kind: String) -> PackedScene:
	if kind == "sky_pavilion": return pavilion_scene
	return warhound_scene if kind == "warhound" else forester_scene

func unit_stats_for_kind(kind: String) -> UnitStats:
	if not _unit_stats_cache.has(kind):
		var unit := _scene_for(kind).instantiate()
		_unit_stats_cache[kind] = unit.unit_stats
		unit.free()
	return _unit_stats_cache[kind]

func request_forester() -> bool:
	return _request_keep_unit("forester_maiden")

func request_warhound() -> bool:
	return _request_keep_unit("warhound")

## Queues one `kind` paid from this Keep. Refused, with a warning that says what is missing
## (docs/SHORTFALL_WARNINGS.md), when the queue is full, the Keep is short or the side has no housing for it.
func _request_keep_unit(kind: String, verb := "train") -> bool:
	if not SupplySource.plays(team): return false
	var stats := unit_stats_for_kind(kind)
	var action := "%s %s" % [verb,Shortfall.a(stats.display_name)]
	if queue >= queue_limit:
		game.notify(Shortfall.warning(action,["%s's queue is full (%d)" % [name,queue_limit]]),team)
		return false
	var costs := Shortfall.price(stats.energy_cost,stats.iron_cost,stats.food_cost,stats.wood_cost)
	var refused := Shortfall.reasons(get_tree(),team,self,costs,stats.unit_id)
	if not refused.is_empty():
		game.notify(Shortfall.warning(action,refused),team)
		Shortfall.feed(game,self,team,self,costs,stats.unit_id)
		return false
	if not _queue_job(kind): return false
	game.notify("%s queued at %s%s." % [stats.display_name,name,"; paid when it starts" if pending.size() > 1 else ""],team)
	return true

## Knights rail (docs/KNIGHTS_RAIL.md): why this Keep can't build a train now, or "".
func train_refusal() -> String:
	if health <= 0 or not SupplySource.plays(team): return "This Keep can't build a train."
	if not KnightRail.has_dragon_yard(self,team): return "Build a Dragon Yard first: it builds trains and lets your Keeps lay track."
	if game.get_node("RailNetwork").loading_pieces(self,team).is_empty(): return "Lay friendly track into this Keep's loading area first."
	return ""
## `line`: a piece of the line the train starts on, when the Keep has more than one.
func request_train(line: Node3D = null) -> bool:
	var refusal := train_refusal()
	if not refusal.is_empty(): game.notify(refusal,team); return false
	if queue >= queue_limit:
		game.notify(Shortfall.warning("build a train",["%s's queue is full (%d)" % [name,queue_limit]]),team)
		return false
	var costs := job_cost("train")
	var refused := Shortfall.reasons(get_tree(),team,self,costs)
	if not refused.is_empty():
		game.notify(Shortfall.warning("build a train",refused),team)
		Shortfall.feed(game,self,team,self,costs)
		return false
	train_lines.append(line)
	if not _queue_job("train"):
		train_lines.pop_back()
		return false
	game.notify("Train queued at %s%s." % [name,"; paid when it starts" if pending.size() > 1 else ""],team)
	return true
func request_truck() -> bool:
	game.notify("Keeps train Forester Maidens and Warhounds, not Cyborg Depot trucks.")
	return false

func request_cargo() -> bool:
	game.notify("Keeps use Wood/Food logistics instead of Cyborg Cargo vehicles.")
	return false

## Launch balloon (docs/AIR_BALLOON.md): an Air Balloon takes up to `balloon_crates` crates to `point`, land the
## side has explored with open land near it for the crates. It carries the balloon's manifest, crates of 25 taken
## from this Keep's stock (docs/ROUND3_SKY_PAVILION.md), or, with no manifest set, the full crates packed beside it.
var balloon_manifest := {}
const BALLOON_KINDS: Array[StringName] = [&"food",&"wood",&"iron",&"coal"]
func balloon_manifest_total() -> int:
	var total := 0
	for kind in balloon_manifest: total += balloon_manifest[kind]
	return total
## Adds a crate of `kind` to the manifest; false when it is full or `kind` doesn't fly.
func balloon_manifest_add(kind: StringName) -> bool:
	if kind not in BALLOON_KINDS or balloon_manifest_total() >= KnightHousing.rules().balloon_crates: return false
	balloon_manifest[kind] = balloon_manifest.get(kind,0)+1
	return true
func balloon_manifest_fill(kind: StringName) -> bool:
	var added := false
	while balloon_manifest_add(kind): added = true
	return added
func balloon_manifest_remove(kind: StringName, every := false) -> bool:
	if balloon_manifest.get(kind,0) <= 0: return false
	balloon_manifest[kind] = 0 if every else balloon_manifest[kind]-1
	if balloon_manifest[kind] <= 0: balloon_manifest.erase(kind)
	return true
## What a launch takes from the Keep's stock: the manifest's crates, if set, and the balloon's Wood.
func balloon_stock_cost() -> Dictionary:
	var costs := {}
	for kind in balloon_manifest: costs[kind] = balloon_manifest[kind]*ResourceStockpile.CRATE
	costs[&"wood"] = costs.get(&"wood",0)+KnightHousing.rules().balloon_wood_cost
	return costs
func balloon_crates() -> Array[Node3D]:
	var result: Array[Node3D] = []
	for crate in CrateYard.beside(self):
		if crate.amount > 0 and result.size() < KnightHousing.rules().balloon_crates: result.append(crate)
	return result
## Why this Keep can't send up balloons at all, or "" (the Launch balloon tile, which opens the manifest).
func balloon_keep_refusal() -> String:
	if health <= 0 or not SupplySource.plays(team): return "This Keep can't launch a balloon."
	return ""
## Why a balloon can't be launched to `point` now, or "" when it can. `point` null checks only the Keep.
func balloon_refusal(point = null) -> String:
	var rules := KnightHousing.rules()
	var refusal := balloon_keep_refusal()
	if not refusal.is_empty(): return refusal
	if balloon_manifest.is_empty() and balloon_crates().is_empty(): return "Set the balloon's manifest from the Keep's stock, or pack crates beside the Keep."
	if balloon_manifest.is_empty():
		if stockpile.amount(&"wood") < rules.balloon_wood_cost: return "A balloon costs %d Wood from the Keep." % rules.balloon_wood_cost
	else:
		var costs := balloon_stock_cost()
		for kind in costs:
			if stockpile.amount(kind) < costs[kind]: return "The Keep lacks %d %s for the manifest%s." % [costs[kind]-stockpile.amount(kind),str(kind).capitalize()," and the balloon's %d Wood" % rules.balloon_wood_cost if kind == &"wood" else ""]
	if point == null: return ""
	var fog = game.fog_of_war() if game.has_method("fog_of_war") else null
	if fog != null and not fog.explored_by(team,point): return "Send the balloon to land you have explored."
	var cell = ground.get_tile_at_position(point)
	if cell == null or CrateYard.free_cell(get_tree(),point,0,8) == null: return "The balloon needs open land to set its crates on."
	if not balloon_can_land(cell): return "The balloon can't land on a building, mine, tree or water. Send it to open land or a Farm."
	return ""
## Whether a balloon may come down on `cell`: a Farm's field, or open land (grass or desert, a cleared forest) with
## no building, site or mine on it. Units standing there don't count; they step aside (play-test of 2026-12-10:
## a balloon could land on top of another Keep).
func balloon_can_land(cell: Vector2i) -> bool:
	if ground.is_field(cell): return true
	if not ground.is_tile_in_bounds(cell): return false
	var tile: Dictionary = ground.tiles[cell.y*ground.grid_size.x+cell.x]
	if not bool(tile.terrain_buildable): return false
	return tile.occupied_by == null or str(tile.occupied_by).begins_with("agent_")
## Launches the balloon to `point`; false, with the reason told to the player, if it can't go.
func launch_balloon(point: Vector3) -> bool:
	var refusal := balloon_refusal(point)
	if not refusal.is_empty():
		game.notify(refusal,team)
		return false
	var cargo: Array[Dictionary] = []
	if not balloon_manifest.is_empty():
		if not stockpile.spend(balloon_stock_cost()): return false
		for kind in BALLOON_KINDS:
			for i in range(balloon_manifest.get(kind,0)): cargo.append({kind = kind, amount = ResourceStockpile.CRATE})
	else:
		if not stockpile.spend({&"wood": KnightHousing.rules().balloon_wood_cost}): return false
		for crate in balloon_crates():
			cargo.append({kind = crate.resource_kind, amount = crate.amount})
			crate.extract(crate.amount)
	var balloon: Node3D = balloon_scene.instantiate()
	balloon.team = team
	balloon.position = global_position
	game.get_node("Entities/Units").add_child(balloon,true)
	balloon.launch(point,cargo,KnightHousing.rules().balloon_dock_height)
	launch_balloon_fx()
	game.notify("Air Balloon launched from %s with %s." % [name,balloon.cargo_text()],team)
	return true

## Why this Keep can't send a Sky-Pavilion to `point` now, or "". `point` null checks only the Keep. The site must be
## land the side has explored (not necessarily in sight) where a Keep could stand.
func pavilion_refusal(point = null) -> String:
	if health <= 0 or not SupplySource.plays(team): return "This Keep can't charter a Sky-Pavilion."
	if point == null: return ""
	var fog = game.fog_of_war() if game.has_method("fog_of_war") else null
	if fog != null:
		var spec: Dictionary = game.get_node("DepotNetwork").plan_spec(&"keep")
		var start: Vector2i = game.get_node("DepotNetwork").footprint_start(point,spec.size)
		for z in [start.y,start.y+spec.size.y-1]:
			for x in [start.x,start.x+spec.size.x-1]:
				if not fog.explored_by(team,ground.tile_to_world(Vector2i(x,z))): return "Send the Sky-Pavilion to land you have explored."
	return game.get_node("DepotNetwork").keep_site_refusal(point,team)
## Found Keep: pays 50 W / 50 I / 45 F and a housing for a Sky-Pavilion bound for `point`, which lifts off after
## its 15 s prep. False, with the reason told, when it can't.
func request_pavilion(point: Vector3) -> bool:
	var refusal := pavilion_refusal(point)
	if not refusal.is_empty():
		game.notify(refusal,team)
		return false
	# Each refusal is told there, with what is missing.
	if not _request_keep_unit("sky_pavilion","charter"): return false
	pavilion_sites.append(point)
	return true
func _launch_pavilion() -> void:
	var site: Vector3 = pavilion_sites.pop_front() if not pavilion_sites.is_empty() else global_position
	var pavilion: Node3D = pavilion_scene.instantiate()
	pavilion.team = team
	pavilion.position = global_position
	game.get_node("Entities/Units").add_child(pavilion,true)
	pavilion.launch(site,[] as Array[Dictionary],KnightHousing.rules().balloon_dock_height)
	launch_balloon_fx()
	game.notify("Sky-Pavilion lifted off %s." % name,team)
func launch_balloon_fx() -> void:
	var model := get_node_or_null("Visuals/Model")
	if model != null and model.has_method("play_launch_balloon"):
		model.play_launch_balloon()

## Expanded Storage at a Keep (docs/DEPOT_STORAGE.md, asked for on 2026-12-06): paid by this Keep in Food and Iron.
func storage_entry() -> ResearchStats:
	return rules.keep_storage_research
## What a job costs, by resource: a unit's price, the train's or Expanded Storage's (docs/PRODUCTION_QUEUE.md). The
## train's takes the coal for its full tank on a map where new vehicles get no free one (FuelRules.tank_coal,
## docs/FUEL_BATCH.md).
func job_cost(kind: String) -> Dictionary:
	if kind == STORAGE_JOB:
		var entry := storage_entry()
		return Shortfall.price(entry.energy_cost,entry.iron_cost,entry.food_cost,0,entry.coal_cost) if entry != null else {}
	if kind == "train":
		var r := KnightHousing.rules()
		return Shortfall.price(0,r.train_iron_cost,r.train_food_cost,r.train_wood_cost,FuelRules.tank_coal(game,knights_train_scene))
	var stats := unit_stats_for_kind(kind)
	return Shortfall.price(stats.energy_cost,stats.iron_cost,stats.food_cost,stats.wood_cost)
## A queued Found Keep also drops its chosen site.
func _forget_job(index: int) -> void:
	if pending[index] == "sky_pavilion":
		var nth := pending.slice(0,index).count("sky_pavilion")
		if nth < pavilion_sites.size(): pavilion_sites.remove_at(nth)
	super._forget_job(index)
func current_seconds() -> float:
	if pending.is_empty(): return print_seconds
	if pending[0] == "train": return KnightHousing.rules().train_build_seconds
	if pending[0] == STORAGE_JOB: return storage_entry().seconds
	return unit_stats_for_kind(pending[0]).build_seconds

func _drop_current() -> void:
	if pending.is_empty(): return
	var kind: String = pending.pop_front()
	queue -= 1
	progress = 0.0
	cancelling = false
	if kind == "sky_pavilion" and not pavilion_sites.is_empty(): pavilion_sites.pop_front()
	# Only a job that started was paid for (docs/PRODUCTION_QUEUE.md).
	var paid := head_paid
	head_paid = false
	waiting_for = ""
	if kind == "train" and not train_lines.is_empty(): train_lines.pop_front()
	if paid:
		var cost := job_cost(kind)
		for each in cost: stockpile.deposit(each,cost[each])
	var model := get_node_or_null("Visuals/Model")
	if model != null and model.has_method("show_idle"): model.show_idle()

func _process(delta: float) -> void:
	update_capture(delta)
	var model := get_node_or_null("Visuals/Model")
	if queue <= 0 or pending.is_empty():
		progress = 0.0
		head_paid = false
		waiting_for = ""
		if model != null and model.has_method("show_idle"): model.show_idle()
		$Progress.text = "%s KEEP · F %d / W %d / I %d" % [team, food, wood, iron]
		return
	if not SupplySource.plays(team): return
	if not _pay_head():
		if model != null and model.has_method("show_idle"): model.show_idle()
		$Progress.text = "Waiting for %s" % waiting_for
		return
	var kind: String = pending[0]
	if kind == "train":
		_train_tick(delta,model)
		return
	if kind == STORAGE_JOB:
		_storage_tick(delta)
		return
	var stats := unit_stats_for_kind(kind)
	var seconds := maxf(0.1, stats.build_seconds)
	progress = minf(seconds, progress + delta)
	if model != null and model.has_method("show_print"):
		model.show_print(progress / seconds)
	$Progress.text = "Training %s · %d%%" % [stats.display_name, roundi(progress / seconds * 100)]
	if progress >= seconds and kind == "sky_pavilion":
		pending.pop_front()
		head_paid = false
		queue -= 1
		progress = 0.0
		if model != null and model.has_method("unit_left"): model.unit_left()
		_launch_pavilion()
		return
	if progress >= seconds:
		var layer: int = stats.mobility.layer if stats.mobility != null else MobilityRules.Layer.GROUND
		# On the side facing its rally point, if it has one.
		var spawn := ProductionExit.find_cell(ground, global_position, footprint, layer, Rally.first_point(self))
		if spawn.x < 0:
			$Progress.text = "Keep gate blocked · waiting"
			return
		pending.pop_front()
		head_paid = false
		var unit := _scene_for(kind).instantiate()
		unit.team = team
		unit.position = ground.tile_to_world(spawn)
		game.get_node("Entities/Units").add_child(unit, true)
		Rally.send(self, unit)
		queue -= 1
		progress = 0.0
		if model != null and model.has_method("unit_left"): model.unit_left()
		if kind == "forester_maiden": game.units_printed += 1
		game.notify("%s ready at %s." % [stats.display_name, name], team)
## Researches Expanded Storage, as a Depot does: done, this Keep stores `storage_upgrade` more.
func _storage_tick(delta: float) -> void:
	var seconds := maxf(0.1,current_seconds())
	progress = minf(seconds,progress+delta)
	$Progress.text = "Researching %s · %d%%" % [storage_entry().display_name,roundi(progress/seconds*100)]
	if progress >= seconds: _complete_storage()
## Builds the queued train on friendly track in the loading area, as a Depot does.
func _train_tick(delta: float, model: Node) -> void:
	var seconds := maxf(0.1,KnightHousing.rules().train_build_seconds)
	progress = minf(seconds,progress+delta)
	if model != null and model.has_method("show_print"): model.show_print(progress/seconds)
	$Progress.text = "Building train · %d%%" % roundi(progress/seconds*100)
	if progress < seconds: return
	var stop: Dictionary = game.get_node("RailNetwork").spawn_stop(self,train_lines.front() if not train_lines.is_empty() else null)
	if stop.is_empty():
		$Progress.text = "Train needs friendly track in the Keep's loading area"
		return
	pending.pop_front()
	head_paid = false
	if not train_lines.is_empty(): train_lines.pop_front()
	var unit = knights_train_scene.instantiate()
	# It starts full: its tank was free on this map, or paid for with it (job_cost).
	if "start_fuelled" in unit: unit.start_fuelled = true
	unit.position = stop.position
	unit.team = team
	game.get_node("Entities/Units").add_child(unit,true)
	Rally.send(self,unit)
	queue -= 1
	progress = 0.0
	if model != null and model.has_method("unit_left"): model.unit_left()
	game.notify("Train ready at %s." % name,team)
## A Keep's ceiling is its whole store, every resource counted: 2,000 (DepotRules.keep_storage_capacity), the total
## its storage panel shows (docs/ROUND3_PLAYTEST_FIXES.md). At it, every drop-off waits.
func default_storage_capacity() -> int:
	return rules.keep_storage_capacity
func raw_ceiling() -> int:
	return stockpile.capacity
