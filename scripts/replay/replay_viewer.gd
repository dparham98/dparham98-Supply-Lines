extends Node3D
## Plays a saved replay (docs/REPLAYS.md) on its map's own terrain, lighting, fog and camera, saved in the viewer
## scene. Each unit, building, site and prop is a stand-in (replay_actor.gd) built from its own actor scene and posed
## from the recorded rows, eased between frames. The HUD (replay_hud.gd) shows the players, the observer panels, the
## minimap and the playback controls.
## - Playing runs the recorded frames forward; the speed is Engine.time_scale, so models, shots and falling trees run
##   at the replay's speed while the camera keeps its own.
## - Pausing pauses the tree: everything but the camera and the HUD stops.
## - Seeking rebuilds the state from the key frame before the time asked for, then runs on quietly.
## - Vision shows everything, or only what one side saw, through the map's fog of war.
signal loaded
## The time, speed, play state or vision changed.
signal changed
signal selection_changed

const ReplayFile = preload("res://scripts/replay/replay_file.gd")
const ReplayActor = preload("res://scripts/replay/replay_actor.gd")
const Recorder = preload("res://scripts/replay/replay_recorder.gd")
const TRACER := "res://scenes/gameplay/tracer.tscn"
const SPEEDS := [0.25,0.5,1.0,1.5,2.0,4.0,8.0]
const NORMAL_SPEED := 2
## Seconds the skip buttons move.
const SKIP_SECONDS := 10.0
## Running more frames than this at once (a jump forward) seeks instead.
const STEP_LIMIT := 40
## Vision choices: the fog viewer for each.
const VISIONS := ["spectator","player","enemy"]

@export var replay_path := ""
var header: Dictionary = {}
var frames: Array = []
var kinds: Array = []
var entities := PackedInt32Array()
var stats: Array = []
var felled: Array = []
## Seconds of replay.
var length := 0.0
## The replay's time now.
var time := 0.0
var playing := false
var speed_index := NORMAL_SPEED
var vision := "spectator"
var factions := {}
## The frame the stand-ins are at, its rows and the entities in the match then.
var frame_index := -1
var rows := {}
var alive := {}
## Rows of the next frame by entity, to ease towards.
var _next := {}
var actors := {}
var selected: Node3D = null
var following := false
var problem := ""
## [seconds, entity, team, kind] of each death, for the Lost panel.
var deaths: Array = []
var _felled_done := 0
@onready var stage: Node3D = $Actors
@onready var effects: Node3D = $Effects
@onready var rig = $CameraRig
@onready var fog = $FogOfWar
@onready var hud = get_node_or_null("Interface")

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var setup := get_node_or_null("/root/MatchSetup")
	# Watched from the menu, it takes the player's graphics settings and gameplay preferences, as a match does.
	var settings := get_node_or_null("/root/GameSettings")
	if setup != null and setup.replay_path != "" and settings != null: settings.apply(self)
	if replay_path == "" and setup != null: replay_path = setup.replay_path
	if replay_path == "":
		var newest := ReplayFile.list()
		if not newest.is_empty(): replay_path = newest[0].path
	if not open(replay_path): problem = "This replay could not be opened." if replay_path != "" else "No replay chosen."
	loaded.emit()

## Reads a replay and starts it from the beginning, paused at 0:00 until `play`.
func open(path: String) -> bool:
	var data := ReplayFile.read(path) if path != "" else {}
	if data.is_empty(): return false
	replay_path = path
	header = data.header
	var body: Dictionary = data.body
	frames = body.frames
	kinds = body.kinds
	entities = body.entities
	stats = body.get("stats",[])
	felled = body.get("felled",[])
	length = float(header.get("length",frames[-1].t if not frames.is_empty() else 0.0))
	for player in header.get("players",[]): factions[player.team] = player.faction
	_count_deaths()
	seek(0.0)
	var view: Dictionary = body.get("view",{})
	if not view.is_empty(): rig.set_view(view.focus,view.zoom,view.yaw,view.pitch)
	set_vision("spectator")
	play()
	return true

func _count_deaths() -> void:
	deaths.clear()
	for frame in frames:
		for entity in frame.died:
			var at: int = Array(frame.ids).find(entity)
			var flags := int(frame.rows[at*Recorder.ROW+6]) if at >= 0 else 0
			deaths.append([frame.t,entity,Recorder.TEAMS[clampi((flags >> Recorder.TEAM_SHIFT) & 3,0,2)],entities[entity]])

func _process(delta: float) -> void:
	if frames.is_empty(): return
	# Behind the loading screen the replay waits at 0:00.
	var setup := get_node_or_null("/root/MatchSetup")
	if playing and not (setup != null and setup.loading):
		time = minf(time+delta,length)
		_run_to(time)
		if time >= length: pause()
	_pose(delta if playing else 0.0)
	if following and is_instance_valid(selected): rig.focus_position(selected.global_position)
	elif following: following = false

## Runs the frames up to `seconds`, with their shots, deaths and felled trees.
func _run_to(seconds: float) -> void:
	var steps := 0
	while frame_index+1 < frames.size() and frames[frame_index+1].t <= seconds:
		steps += 1
		if steps > STEP_LIMIT:
			seek(seconds)
			return
		_apply(frame_index+1,true)
	_fell(seconds)

## Applies frame `index` to the rows and stand-ins. `shown` plays its shots and deaths; a quiet seek does not.
func _apply(index: int, shown: bool) -> void:
	var frame: Dictionary = frames[index]
	var ids: PackedInt32Array = frame.ids
	var data: PackedFloat32Array = frame.rows
	if frame.get("key",false): alive.clear()
	for i in range(ids.size()):
		rows[ids[i]] = data.slice(i*Recorder.ROW,(i+1)*Recorder.ROW)
		if frame.get("key",false): alive[ids[i]] = true
	for entity in frame.new: alive[entity] = true
	for entity in frame.gone: alive.erase(entity)
	for entity in frame.died: alive.erase(entity)
	frame_index = index
	_read_next()
	if not shown: return
	for entity in frame.died: _drop(entity,true)
	for entity in frame.gone: _drop(entity,false)
	for entity in frame.new: _stand_in(entity)
	var shots: PackedFloat32Array = frame.shots
	for i in range(0,shots.size(),Recorder.SHOT): _shot(shots.slice(i,i+Recorder.SHOT))

func _read_next() -> void:
	_next.clear()
	if frame_index+1 >= frames.size(): return
	var frame: Dictionary = frames[frame_index+1]
	var ids: PackedInt32Array = frame.ids
	for i in range(ids.size()): _next[ids[i]] = i

## Goes to `seconds`: from the key frame before it, quietly, then the stand-ins are matched to what was there.
func seek(seconds: float) -> void:
	seconds = clampf(seconds,0.0,length)
	var start := 0
	for index in range(frames.size()):
		if frames[index].t > seconds: break
		if frames[index].get("key",false): start = index
	rows.clear()
	alive.clear()
	for index in range(start,frames.size()):
		if index > start and frames[index].t > seconds: break
		_apply(index,false)
	time = seconds
	for child in effects.get_children(): child.queue_free()
	for entity in actors.keys():
		if not alive.has(entity): _drop(entity,false)
	for entity in alive: _stand_in(entity)
	_fell(seconds)
	_pose(0.0)
	if is_instance_valid(fog): fog.update_now()
	changed.emit()

## The stand-in for `entity`, built if there is none.
func _stand_in(entity: int) -> Node3D:
	if actors.has(entity) and is_instance_valid(actors[entity]): return actors[entity]
	if not rows.has(entity) or entity >= entities.size(): return null
	var row: PackedFloat32Array = rows[entity]
	var kind: Dictionary = kinds[entities[entity]]
	var team: String = Recorder.TEAMS[clampi((int(row[6]) >> Recorder.TEAM_SHIFT) & 3,0,2)]
	var actor := ReplayActor.new()
	actor.name = "%s_%d" % [str(kind.name).to_pascal_case() if kind.name != "" else "Entity",entity]
	actor.entity = entity
	actor.build(kind,team,factions.get(team,&"cyborgs"),row)
	stage.add_child(actor)
	actor.place(Vector3(row[0],row[1],row[2]),row[3])
	actors[entity] = actor
	return actor

func _drop(entity: int, died: bool) -> void:
	var actor = actors.get(entity)
	actors.erase(entity)
	if not is_instance_valid(actor): return
	if actor == selected: select(null)
	if died and actor.is_visible_in_tree(): actor.die(effects)
	else: actor.queue_free()

## Puts every stand-in between this frame's row and the next one's.
func _pose(delta: float) -> void:
	if frame_index < 0: return
	var begun: float = frames[frame_index].t
	var span: float = frames[frame_index+1].t-begun if frame_index+1 < frames.size() else 1.0
	var along := clampf((time-begun)/span,0.0,1.0) if span > 0.0 else 0.0
	var later: Dictionary = frames[frame_index+1] if frame_index+1 < frames.size() else {}
	for entity in actors:
		var actor = actors[entity]
		if not is_instance_valid(actor) or not rows.has(entity): continue
		var row: PackedFloat32Array = rows[entity]
		var at := Vector3(row[0],row[1],row[2])
		var yaw := row[3]
		if _next.has(entity):
			var i: int = _next[entity]*Recorder.ROW
			var data: PackedFloat32Array = later.rows
			at = at.lerp(Vector3(data[i],data[i+1],data[i+2]),along)
			yaw = lerp_angle(yaw,data[i+3],along)
		actor.place(at,yaw)
		actor.pose(row,delta)

## A shot, drawn as the unit's own projectile or a tracer, unless the vision chosen saw neither end.
func _shot(shot: PackedFloat32Array) -> void:
	var entity := int(shot[0])
	var actor = actors.get(entity)
	var from := Vector3(shot[1],shot[2],shot[3])
	var to := Vector3(shot[4],shot[5],shot[6])
	var team := str(actor.team) if is_instance_valid(actor) else "neutral"
	if is_instance_valid(actor): actor.shoot()
	if vision != "spectator" and team != vision and is_instance_valid(fog) and not fog.visible_to(vision,from) and not fog.visible_to(vision,to): return
	if entity < entities.size() and kinds[entities[entity]].has("instant_impact"):
		var burst := (load(kinds[entities[entity]].instant_impact) as PackedScene).instantiate() as Node3D
		effects.add_child(burst)
		burst.global_position = to
		if from.distance_squared_to(to) > 0.00001:
			burst.look_at(from,Vector3.RIGHT if absf(to.direction_to(from).y)>0.99 else Vector3.UP)
		return
	var path: String = kinds[entities[entity]].get("projectile",TRACER) if entity < entities.size() else TRACER
	var scene := load(path) as PackedScene
	if scene == null: return
	var drawn := scene.instantiate()
	if not drawn.has_method("configure"):
		drawn.free()
		drawn = (load(TRACER) as PackedScene).instantiate()
	effects.add_child(drawn)
	drawn.configure(from,to,team)

## Fells the forest cells recorded up to `seconds`. Trees felled later stay down if the replay goes back.
func _fell(seconds: float) -> void:
	var ground := get_tree().get_first_node_in_group("terrain_grid")
	while _felled_done < felled.size() and float(felled[_felled_done][0]) <= seconds:
		var cell: Array = felled[_felled_done]
		if ground != null and ground.has_method("clear_forest"): ground.clear_forest(Vector2i(int(cell[1]),int(cell[2])))
		_felled_done += 1

func play() -> void:
	if frames.is_empty(): return
	if time >= length: seek(0.0)
	playing = true
	get_tree().paused = false
	Engine.time_scale = SPEEDS[speed_index]
	changed.emit()
func pause() -> void:
	playing = false
	get_tree().paused = true
	Engine.time_scale = 1.0
	changed.emit()
func toggle_play() -> void:
	if playing: pause()
	else: play()
func set_speed(index: int) -> void:
	speed_index = clampi(index,0,SPEEDS.size()-1)
	if playing: Engine.time_scale = SPEEDS[speed_index]
	changed.emit()
func faster() -> void: set_speed(speed_index+1)
func slower() -> void: set_speed(speed_index-1)
func skip(seconds: float) -> void: seek(time+seconds)
func speed_text() -> String:
	var value: float = SPEEDS[speed_index]
	return ("%d×" % int(value)) if value == floorf(value) else ("%s×" % str(value))

## Everyone's view, or one side's: the fog of war shows what that side saw.
func set_vision(value: String) -> void:
	vision = value if value in VISIONS else "spectator"
	if not is_instance_valid(fog): return
	fog.viewer = vision
	for actor in actors.values():
		if is_instance_valid(actor): actor.visible = true
	for node in get_tree().get_nodes_in_group("supply_crates"): node.visible = true
	fog.update_now()
	changed.emit()
func cycle_vision() -> void:
	set_vision(VISIONS[(VISIONS.find(vision)+1)%VISIONS.size()])

func select(actor: Node3D) -> void:
	if is_instance_valid(selected): selected.selected = false
	selected = actor
	if actor == null: following = false
	else: actor.selected = true
	selection_changed.emit()
func toggle_follow() -> void:
	following = is_instance_valid(selected) and not following
	changed.emit()

## The stand-in under a screen point, if any shows there.
func actor_at(screen: Vector2) -> Node3D:
	var camera := get_viewport().get_camera_3d()
	if camera == null: return null
	var best: Node3D = null
	var nearest := INF
	for actor in actors.values():
		if not is_instance_valid(actor) or not actor.is_visible_in_tree() or camera.is_position_behind(actor.pick_point()): continue
		var middle := camera.unproject_position(actor.pick_point())
		var edge := camera.unproject_position(actor.pick_point()+camera.global_basis.x*actor.pick_radius())
		var reach := maxf(12.0,middle.distance_to(edge))
		var distance := middle.distance_to(screen)
		# Units before the buildings they stand by.
		if actor.kind.role in ["building","site"]: distance += 6.0
		if distance <= reach and distance < nearest:
			best = actor
			nearest = distance
	return best

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		select(actor_at(event.position))
		get_viewport().set_input_as_handled()

## The stats entry for now: each side's stock and what it is making.
func stats_now() -> Dictionary:
	if stats.is_empty(): return {}
	var index := clampi(int(time/Recorder.STATS_SECONDS),0,stats.size()-1)
	while index > 0 and float(stats[index].t) > time: index -= 1
	return stats[index]

## Who is on the map now, for the observer panels: per team, counts by role and by kind, army health, and sites
## going up.
func census() -> Dictionary:
	var result := {}
	for team in ["player","enemy"]: result[team] = {roles = {}, kinds = {}, health = 0.0, sites = []}
	for entity in alive:
		if not rows.has(entity) or entity >= entities.size(): continue
		var row: PackedFloat32Array = rows[entity]
		var team: String = Recorder.TEAMS[clampi((int(row[6]) >> Recorder.TEAM_SHIFT) & 3,0,2)]
		if not result.has(team): continue
		var kind_index := entities[entity]
		var kind: Dictionary = kinds[kind_index]
		var side: Dictionary = result[team]
		side.roles[kind.role] = side.roles.get(kind.role,0)+1
		if kind.role in ["worker","army","transport"]:
			side.kinds[kind_index] = side.kinds.get(kind_index,0)+1
			if kind.role == "army": side.health += row[4]
		elif kind.role == "site": side.sites.append([kind.icon,kind.name,row[7]])
	return result

## Deaths so far: per team, units and buildings lost and counts by kind.
func losses() -> Dictionary:
	var result := {}
	for team in ["player","enemy"]: result[team] = {units = 0, buildings = 0, kinds = {}}
	for death in deaths:
		if float(death[0]) > time: break
		if not result.has(death[2]): continue
		var kind: Dictionary = kinds[death[3]]
		var side: Dictionary = result[death[2]]
		if kind.role in ["building","site"]: side.buildings += 1
		elif kind.role in ["worker","army","transport"]: side.units += 1
		else: continue
		side.kinds[death[3]] = side.kinds.get(death[3],0)+1
	return result

## Leaves for the main menu, with the speed and pause put back.
func leave() -> void:
	Engine.time_scale = 1.0
	get_tree().paused = false
	var setup := get_node_or_null("/root/MatchSetup")
	if setup != null: setup.to_menu()
	else: get_tree().quit()

func _exit_tree() -> void:
	Engine.time_scale = 1.0
	if is_inside_tree(): get_tree().paused = false
