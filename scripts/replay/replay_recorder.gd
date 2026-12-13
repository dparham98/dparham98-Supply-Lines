extends Node
## Records the match it is added to, for a replay (docs/REPLAYS.md). MatchSetup adds one to each match started from
## the menu while "Save replays" is on (GameSettings). It only reads the match; nothing in it changes.
## - Every SAMPLE_SECONDS of game time, a frame: where each unit, building, construction site, crate and track piece
##   stands and faces, its health and what it is doing, and the shots fired since the last frame. A frame lists only
##   what changed, except a key frame every KEY_SECONDS, which lists everything, so the viewer can jump.
## - Every STATS_SECONDS, each side's stock and what it is making.
## - Each forest cell felled, with its time.
## When the match is decided it records AFTER_OUTCOME seconds more and saves; a match left earlier is saved as it is
## left. Matches shorter than MIN_SECONDS are not kept.
const ReplayFile = preload("res://scripts/replay/replay_file.gd")
const SAMPLE_SECONDS := 0.25
const STATS_SECONDS := 1.0
const KEY_SECONDS := 10.0
const AFTER_OUTCOME := 4.0
const MIN_SECONDS := 5.0
const GROUPS := ["units","selectable_buildings","construction_plans","material_piles","supply_crates","rails","rail_trains","air_balloons","land_mines"]
## Groups a stand-in in the viewer joins, so the fog of war sees and hides it as it did the real one.
const SHARED_GROUPS := ["units","selectable_buildings","construction_plans","depots","keeps","headquarters","supply_crates","land_mines","mines"]
## Floats per entity in a frame: its Visuals' position (3), yaw, health, max health, flags, extra.
const ROW := 8
## Floats per shot: shooter, from (3), to (3), shots in the frame.
const SHOT := 8
const MOTIONS: Array[StringName] = [&"idle",&"run",&"work",&"aim",&"heal",&"pick"]
const TEAMS := ["player","enemy","neutral"]
## Flag bits: the motion (MOTIONS index, bits 0-2), carrying cargo, the cargo's or crate's material (KINDS index + 1,
## bits 4-6), hatches open, hidden, and the team (TEAMS index, bits 9-10).
const CARRYING := 8
const KIND_SHIFT := 4
const HATCHES := 128
const HIDDEN := 256
const TEAM_SHIFT := 9

var game: Node
## Game seconds recorded so far.
var time := 0.0
var recording := true
var saved_path := ""
## Kind table: what the viewer builds a stand-in from (scene, name, portrait, role, groups...). `entities[id]` is
## an entity's kind.
var kinds: Array[Dictionary] = []
var entities := PackedInt32Array()
var frames: Array[Dictionary] = []
var stats: Array[Dictionary] = []
## [seconds, cell x, cell y] for each forest cell felled.
var felled: Array = []
var outcome := ""
var winner := ""
var _kind_ids := {}
var _entity_of := {}
## Entities in the match now: entity id -> instance id.
var _alive := {}
var _last := {}
var _shots := {}
## Nodes whose leaving is watched (once each: a unit that boards a train leaves and comes back).
var _watched := {}
## Entities that left since the last frame: entity id -> [died, last row].
var _left := {}
var _sample_left := 0.0
var _stats_left := 0.0
var _key_left := 0.0
var _outcome_left := INF
var _scene_info := {}
var _view := {}

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_PAUSABLE
	process_priority = 100
	if game == null: game = get_parent()
	var ground := get_tree().get_first_node_in_group("terrain_grid")
	if ground != null and ground.has_signal("forest_cleared"): ground.forest_cleared.connect(_on_forest_cleared)
	var rig = game.get_node_or_null("CameraRig")
	if rig != null and rig.has_method("current_view"): _view = rig.current_view()

func _process(delta: float) -> void:
	if not recording: return
	if _outcome_left == INF and str(game.get("outcome")) != "":
		outcome = str(game.outcome)
		winner = winner_of(outcome)
		_outcome_left = AFTER_OUTCOME
	_sample_left -= delta
	_stats_left -= delta
	_key_left -= delta
	if _sample_left <= 0.0:
		_sample_left += SAMPLE_SECONDS
		sample()
	if _stats_left <= 0.0:
		_stats_left += STATS_SECONDS
		record_stats()
	time += delta
	_outcome_left -= delta
	if _outcome_left <= 0.0:
		recording = false
		save()

func _exit_tree() -> void:
	if saved_path == "": save()

## Which side a skirmish's outcome line names as the winner: "player", "enemy" or "".
static func winner_of(line: String) -> String:
	if line.begins_with("VICTORY") or line.begins_with("WEST"): return "player"
	if line.begins_with("DEFEAT") or line.begins_with("EAST"): return "enemy"
	return ""

## One frame now.
func sample() -> void:
	var key := _key_left <= 0.0
	if key: _key_left += KEY_SECONDS
	var frame := {t = time, ids = PackedInt32Array(), rows = PackedFloat32Array(), new = PackedInt32Array(), gone = PackedInt32Array(), died = PackedInt32Array(), shots = PackedFloat32Array()}
	if key: frame.key = true
	# What left since the last frame goes first, where it was last seen.
	for entity in _left:
		var left: Array = _left[entity]
		_write(frame,entity,left[1])
		if left[0]: frame.died.append(entity)
		else: frame.gone.append(entity)
		_alive.erase(entity)
	_left.clear()
	var seen := {}
	for group in GROUPS:
		for node in get_tree().get_nodes_in_group(group):
			var id: int = node.get_instance_id()
			if seen.has(id) or node.is_queued_for_deletion(): continue
			seen[id] = true
			var entity: int = _entity_of.get(id,-1)
			if entity == -1:
				var kind := _kind_of(node)
				if kind < 0:
					_entity_of[id] = -2
					continue
				entity = entities.size()
				entities.append(kind)
				_entity_of[id] = entity
			if entity < 0: continue
			var row := row_of(node)
			if not _alive.has(entity):
				_alive[entity] = id
				frame.new.append(entity)
				if not _watched.has(id):
					_watched[id] = true
					node.tree_exiting.connect(_on_left.bind(entity,node))
				_write(frame,entity,row)
			elif key or _changed(_last[entity],row): _write(frame,entity,row)
			_note_shots(frame,entity,node)
	# Something no longer in any group (a crate emptied, a unit boarded a train) has gone as well.
	for entity in _alive.keys():
		if seen.has(_alive[entity]): continue
		frame.gone.append(entity)
		_alive.erase(entity)
	frames.append(frame)

func _write(frame: Dictionary, entity: int, row: PackedFloat32Array) -> void:
	frame.ids.append(entity)
	frame.rows.append_array(row)
	_last[entity] = row

func _changed(before: PackedFloat32Array, now: PackedFloat32Array) -> bool:
	for i in range(3):
		if absf(before[i]-now[i]) > 0.01: return true
	if absf(angle_difference(before[3],now[3])) > 0.01: return true
	for i in range(4,ROW):
		if before[i] != now[i]: return true
	return false

func _on_left(entity: int, node: Node) -> void:
	if _alive.get(entity) != node.get_instance_id() or not recording or _left.has(entity): return
	var health = node.get("health")
	_left[entity] = [health is int and health <= 0 or health is float and health <= 0.0,row_of(node)]

## The shots `node` fired since the last frame, if any.
func _note_shots(frame: Dictionary, entity: int, node: Node) -> void:
	var fired = node.get("shots_fired")
	if not fired is int: return
	var before: int = _shots.get(entity,fired)
	_shots[entity] = fired
	var line: PackedVector3Array = node.get("last_shot")
	if fired <= before or line.size() < 2: return
	frame.shots.append_array(PackedFloat32Array([entity,line[0].x,line[0].y,line[0].z,line[1].x,line[1].y,line[1].z,fired-before]))

## An entity as a frame holds it (ROW floats).
func row_of(node: Node) -> PackedFloat32Array:
	var visuals := node.get_node_or_null("Visuals") as Node3D
	var body: Node3D = visuals if visuals != null else node
	var at: Vector3 = body.global_position if body.is_inside_tree() else body.position
	var facing: Vector3 = body.global_basis.z if body.is_inside_tree() else body.basis.z
	var health = node.get("health")
	var most = node.get("max_health")
	var flags := 0
	var extra := 0.0
	var model := visuals.get_node_or_null("Model") if visuals != null else null
	if model != null and model.has_method("motion"):
		flags |= maxi(0,MOTIONS.find(model.motion()))
		var value = model.get("_value")
		if value is float: extra = value
	var cargo = node.get("cargo")
	if cargo is int and cargo > 0:
		flags |= CARRYING
		flags |= (ResourceStockpile.KINDS.find(StringName(str(node.get("cargo_kind"))))+1) << KIND_SHIFT
	if node.is_in_group("supply_crates") or node.is_in_group("material_piles"):
		flags |= (ResourceStockpile.KINDS.find(StringName(str(node.get("material_kind"))))+1) << KIND_SHIFT
		extra = float(node.get("amount") if node.is_in_group("supply_crates") else node.get("remaining"))
	elif node.is_in_group("construction_plans"): extra = node.progress_fraction()
	elif node.has_method("_load_fraction"): extra = node._load_fraction()
	if node.has_method("_hatches_open") and node._hatches_open(): flags |= HATCHES
	if visuals != null and not visuals.visible: flags |= HIDDEN
	var team := TEAMS.find(str(team_of(node)))
	flags |= (team if team >= 0 else 2) << TEAM_SHIFT
	return PackedFloat32Array([at.x,at.y,at.z,atan2(facing.x,facing.z),float(health) if health != null else 0.0,float(most) if most != null else 0.0,flags,extra])

static func team_of(node: Node):
	if node.is_in_group("rails"):
		var depot = node.get("assigned_depot")
		return depot.team if is_instance_valid(depot) else "neutral"
	var team = node.get("team")
	return team if team != null else "neutral"

## The kind table's entry for `node`, added the first time one is seen; -1 for something a replay cannot show.
func _kind_of(node: Node) -> int:
	var path: String = node.scene_file_path
	if path == "" or node.get_node_or_null("Visuals") == null: return -1
	var plan: bool = node.is_in_group("construction_plans")
	var key := path+("|"+str(node.kind) if plan else "")
	if _kind_ids.has(key): return _kind_ids[key]
	var kind := {scene = path, name = name_of(node), icon = icon_of(node), role = role_of(node), groups = PackedStringArray()}
	for group in SHARED_GROUPS:
		if node.is_in_group(group): kind.groups.append(group)
	var vision = node.get("vision")
	if vision is float and vision > 0.0: kind.vision = vision
	if node.get("projectile_scene") is PackedScene: kind.projectile = node.projectile_scene.resource_path
	if node.get("instant_impact") is PackedScene: kind.instant_impact = node.instant_impact.resource_path
	# Crates and piles show their material and how much they hold, so the viewer builds the whole thing.
	if node.is_in_group("supply_crates") or node.is_in_group("material_piles"): kind.whole = true
	if plan:
		var size: Vector2i = node.spec.size
		kind.size = size
		var model = node.spec.get("model")
		if model is PackedScene: kind.model = model.resource_path
		var sites = node.get("site_scenes")
		if sites is Dictionary and size.x == size.y and sites.has(size.x): kind.site = sites[size.x].resource_path
	_kind_ids[key] = kinds.size()
	kinds.append(kind)
	return kinds.size()-1

func _hud() -> Node:
	var hud = game.get("hud") if game != null else null
	return hud if is_instance_valid(hud) and hud.has_method("icon_name") else null

## Things the HUD names and draws; crates, piles, track and mines are named here.
const HUD_GROUPS := ["units","selectable_buildings","construction_plans","rail_trains"]
const PROP_NAMES := {"supply_crates": "Crate", "material_piles": "Pile", "rails": "Track", "land_mines": "Land Mine", "air_balloons": "Air Balloon"}
func _hud_knows(node: Node) -> bool:
	if _hud() == null or not node is Node3D: return false
	for group in HUD_GROUPS:
		if node.is_in_group(group): return true
	return false
## "Barracks", "Deforester", "Depot site": the HUD's name without a building's own name in front.
func name_of(node: Node) -> String:
	for group in PROP_NAMES:
		if node.is_in_group(group): return PROP_NAMES[group]
	var text: String = _hud().object_name(node) if _hud_knows(node) else str(node.name)
	return text.get_slice(" · ",text.get_slice_count(" · ")-1)
## The portrait's render name (skirmish_hud.gd icon_name), or "" for a prop.
func icon_of(node: Node) -> String:
	for group in PROP_NAMES:
		if node.is_in_group(group): return ""
	return _hud().icon_name(node) if _hud_knows(node) else ""
## What the observer panels count it as: worker, army, transport, building, site or prop.
static func role_of(node: Node) -> String:
	if node.is_in_group("construction_plans"): return "site"
	if node.is_in_group("selectable_buildings"): return "building"
	if not node.is_in_group("units"): return "prop"
	if node.get("is_cargo_vehicle") == true or node.get("is_depot_truck") == true or node.is_in_group("hearth_wains") or node.is_in_group("rail_trains"): return "transport"
	if node.get("can_gather") == true: return "worker"
	return "army"

## Each side's stock, summed over its Depots and Keeps, and the head of each production queue.
func record_stats() -> void:
	var entry := {t = time}
	for team in ["player","enemy"]:
		var stock := PackedInt32Array()
		stock.resize(ResourceStockpile.KINDS.size())
		var making: Array = []
		for depot in get_tree().get_nodes_in_group("depots"):
			if depot.get("team") != team or depot.is_queued_for_deletion(): continue
			var pile = depot.get("stockpile")
			if pile != null:
				for i in range(ResourceStockpile.KINDS.size()): stock[i] += pile.amount(ResourceStockpile.KINDS[i])
			var pending = depot.get("pending")
			if pending is Array and not pending.is_empty() and pending[0] is String:
				var seconds: float = depot.current_seconds() if depot.has_method("current_seconds") else 0.0
				var done: float = clampf(float(depot.get("progress"))/seconds,0.0,1.0) if seconds > 0.0 else 0.0
				making.append(_job(_scene_for(depot,pending[0]),pending[0],done,pending.size()))
		for building in get_tree().get_nodes_in_group("production_buildings"):
			if building.get("team") != team or building.is_queued_for_deletion(): continue
			var pending = building.get("pending")
			if pending is Array and not pending.is_empty() and pending[0] is PackedScene:
				making.append(_job(pending[0],"",building.fraction(),pending.size()))
		entry[team] = {stock = stock, making = making}
	stats.append(entry)

## The scene a Depot or Keep job makes: its `<job>_scene`, if it has one (infantry_scene, forester_scene...).
static func _scene_for(depot: Node, job: String) -> PackedScene:
	var scene = depot.get(job+"_scene")
	return scene if scene is PackedScene else null

## [portrait, name, share done, jobs queued].
func _job(scene: PackedScene, job: String, done: float, queued: int) -> Array:
	var info := _info_of(scene)
	if info.is_empty(): info = {icon = job, name = job.capitalize()}
	return [info.icon,info.name,done,queued]

## The name and portrait of what a scene makes, read once from an instance that never enters the tree.
func _info_of(scene: PackedScene) -> Dictionary:
	if scene == null: return {}
	if _scene_info.has(scene.resource_path): return _scene_info[scene.resource_path]
	var node := scene.instantiate()
	var stats_res = node.get("unit_stats")
	var info := {}
	if stats_res != null: info = {icon = str(stats_res.unit_id), name = str(stats_res.display_name)}
	var hud := _hud()
	if hud != null and stats_res != null: info.icon = hud.icon_name(node)
	node.free()
	_scene_info[scene.resource_path] = info
	return info

func _on_forest_cleared(cell: Vector2i) -> void:
	if recording: felled.append([time,cell.x,cell.y])

## Who played, for the header.
func players() -> Array:
	var setup := get_node_or_null("/root/MatchSetup")
	var mode: String = setup.mode if setup != null else "ai"
	var factions: Dictionary = game.get("factions") if game.get("factions") is Dictionary else {}
	var west := "West AI" if mode == "spectate" else "You"
	var list := [{team = "player", name = west, faction = factions.get("player",&"cyborgs")}]
	if mode != "sandbox": list.append({team = "enemy", name = "East AI" if mode == "spectate" else "AI", faction = factions.get("enemy",&"cyborgs")})
	for player in list:
		player.faction_name = setup.FACTIONS.get(player.faction,{name = "Cyborgs"}).name if setup != null else str(player.faction).capitalize()
	return list

func header() -> Dictionary:
	var setup := get_node_or_null("/root/MatchSetup")
	var map_id: String = setup.map_id if setup != null else ""
	var map_name: String = setup.MAPS[map_id].name if setup != null and setup.MAPS.has(map_id) else str(game.name)
	return {
		version = ReplayFile.VERSION,
		map = map_id,
		map_name = map_name,
		scene = game.scene_file_path,
		mode = setup.mode if setup != null else "",
		players = players(),
		date = Time.get_datetime_string_from_system(false,true),
		unix = Time.get_unix_time_from_system(),
		length = time,
		outcome = outcome,
		winner = winner,
	}

func body() -> Dictionary:
	return {sample = SAMPLE_SECONDS, kinds = kinds, entities = entities, frames = frames, stats = stats, felled = felled, view = _view}

## Writes the replay once; returns its path ("" for a match too short to keep or a file that could not be written).
func save() -> String:
	if saved_path != "" or time < MIN_SECONDS or frames.is_empty(): return saved_path
	recording = false
	saved_path = ReplayFile.save(header(),body())
	return saved_path
