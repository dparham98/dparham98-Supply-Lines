class_name Narrator
extends AudioStreamPlayer
## The narrator (docs/NARRATOR.md): spoken warnings for the player, in the voice of the player's faction. The node is
## saved in the HUD scene (scenes/ui/skirmish_hud.tscn) with each faction's NarratorVoice; nothing here builds audio
## at runtime. Only the player hears it: not the AI's doings, not a spectated match.
##
## - base_attacked / units_attacked: a building or unit of yours hit by the other side where the camera isn't
##   looking (CombatResolver, rounds and mines report every hit through `hit`);
## - storage_full: a Depot (Cyborgs) or Keep (Knights) of yours that fills up;
## - generator_stopped: a Generator of yours that was burning and has stopped: out of fuel, or at its Depot's Energy
##   cap (the Depot panel's ceiling);
## - housing_needed: a unit refused for want of housing (Shortfall.feed);
## - research_complete: research or an upgrade finished (temple_of_science.gd, which the Foundry and Forge use too).
## Each line said is also `warned` with where it happened, and the minimap pings that spot (minimap_view.gd).

const BASE_ATTACKED := &"base_attacked"
const UNITS_ATTACKED := &"units_attacked"
const STORAGE_FULL := &"storage_full"
const GENERATOR_STOPPED := &"generator_stopped"
const HOUSING_NEEDED := &"housing_needed"
const RESEARCH_COMPLETE := &"research_complete"
const LINES: Array[StringName] = [BASE_ATTACKED,UNITS_ATTACKED,STORAGE_FULL,GENERATOR_STOPPED,HOUSING_NEEDED,RESEARCH_COMPLETE]
## Seconds before the same line is said again. Each research finished is news, so it has none.
const COOLDOWN := {
	&"base_attacked": 30.0,
	&"units_attacked": 30.0,
	&"storage_full": 60.0,
	&"generator_stopped": 30.0,
	&"housing_needed": 8.0,
	&"research_complete": 0.0,
}
## A full store is told again only after it has dropped below this share of its capacity and filled up again; a
## Generator stopped at its Depot's Energy cap, only after the Depot's Energy has dropped below this share of the cap.
const REFILL_SHARE := 0.9
## How often stores and Generators are looked at.
const POLL_SECONDS := 0.5
## Lines waiting while another plays; more are dropped.
const QUEUE_LIMIT := 2

## A line said, and where it happened, for the minimap's ping.
signal warned(line: StringName, at: Vector3)

## Each faction's lines (NarratorVoice), by the faction ids of MatchSetup: &"cyborgs", &"arthurian_knights".
@export var voices: Dictionary = {}
## Attack warnings only for fights the camera isn't showing, as other RTS narrators do: a fight you are watching
## needs no announcing.
@export var attacks_off_screen_only := true

## The lines said, newest last (the last 32), for tests.
var said: Array[StringName] = []
var _last_said := {}
var _queue: Array[AudioStream] = []
## Stores told full, and Generators seen burning, by instance id; null until the first look.
var _full = null
var _burning = null
## Generators told stopped at their Depot's Energy cap, by instance id, until the Depot's Energy drops back.
var _capped := {}
var _poll_left := 0.0
var _game: Node

func _ready() -> void:
	add_to_group("narrator")

## The skirmish this narrator speaks for.
func game() -> Node:
	if not is_instance_valid(_game) and is_inside_tree(): _game = get_tree().get_first_node_in_group("skirmish")
	return _game

## The player's faction.
func faction() -> StringName:
	var match_game := game()
	return match_game.factions.get("player",&"cyborgs") if match_game != null else &""

## The stream the player's faction has for `line`, or null.
func stream_for(line: StringName) -> AudioStream:
	var voice := voices.get(faction()) as NarratorVoice
	return voice.line(line) if voice != null else null

## Says `line` about something at `at` unless it was said less than its cooldown ago, the player's faction has no such
## line, or the match is spectated. A line arriving while another plays waits for it. True when it is said or waiting.
func say(line: StringName, at: Vector3) -> bool:
	var match_game := game()
	if match_game == null or match_game.get("spectating") == true: return false
	var stream := stream_for(line)
	if stream == null: return false
	var now := Time.get_ticks_msec()/1000.0
	if now-float(_last_said.get(line,-INF)) < float(COOLDOWN.get(line,0.0)): return false
	_last_said[line] = now
	said.append(line)
	if said.size() > 32: said.remove_at(0)
	if playing:
		if _queue.size() < QUEUE_LIMIT and not _queue.has(stream): _queue.append(stream)
	else: _play(stream)
	warned.emit(line,at)
	return true

## Forgets every cooldown, for tests and the play-test panel.
func forget() -> void:
	_last_said.clear()

## Says `line` through the map's narrator, if it has one, about `from`, any node in the map.
static func tell(from: Node, line: StringName) -> void:
	if from == null or not from.is_inside_tree(): return
	# Untyped: naming its own class here would tie the script to itself and leak it at exit.
	var narrator = from.get_tree().get_first_node_in_group("narrator")
	if narrator != null: narrator.say(line,from.global_position if from is Node3D else Vector3.ZERO)

## Every hit on a building or unit reports here with the hitting side. One of the player's, hit by another side,
## is a warning when the camera isn't on it.
static func hit(victim: Node, attacker_team) -> void:
	if not is_instance_valid(victim) or victim.get("team") != "player" or attacker_team == "player" or not victim.is_inside_tree(): return
	var narrator = victim.get_tree().get_first_node_in_group("narrator")
	if narrator != null: narrator.heard_hit(victim)

func heard_hit(victim: Node3D) -> void:
	var line: StringName = BASE_ATTACKED if victim.is_in_group("selectable_buildings") else (UNITS_ATTACKED if victim.is_in_group("units") else &"")
	if line.is_empty(): return
	if attacks_off_screen_only and on_screen(victim.global_position): return
	say(line,victim.global_position)

## Whether `point` is in the camera's view.
func on_screen(point: Vector3) -> bool:
	var camera := get_viewport().get_camera_3d() if is_inside_tree() else null
	return camera != null and camera.is_position_in_frustum(point)

## Whether `store` takes no more: its storage (with crate slots spoken for) at `share` of its capacity.
static func store_full(store: Node, share := 1.0) -> bool:
	var stock = store.get("stockpile")
	if not stock is ResourceStockpile: return false
	return stock.total()+stock.reserved >= stock.capacity*share

func _process(delta: float) -> void:
	if not playing and not _queue.is_empty(): _play(_queue.pop_front())
	_poll_left -= delta
	if _poll_left > 0.0: return
	_poll_left = POLL_SECONDS
	look()

## Looks at the player's stores and Generators for a store that has filled up or a Generator that has run out of
## fuel since the last look. The first look only notes how they stand.
func look() -> void:
	var match_game := game()
	if match_game == null: return
	var knights := faction() == &"arthurian_knights"
	var first: bool = _full == null
	var full := {}
	for store in get_tree().get_nodes_in_group("depots"):
		if store.get("team") != "player" or store.is_in_group("keeps") != knights: continue
		var id: int = store.get_instance_id()
		var was_full: bool = not first and _full.has(id)
		if store_full(store) and not was_full and not first: say(STORAGE_FULL,store.global_position)
		if store_full(store) or (was_full and store_full(store,REFILL_SHARE)): full[id] = true
	_full = full
	var burning := {}
	for generator in get_tree().get_nodes_in_group("energy_generators"):
		if generator.get("team") != "player" or generator.health <= 0: continue
		var id: int = generator.get_instance_id()
		if _capped.has(id) and not at_cap(generator,REFILL_SHARE): _capped.erase(id)
		if generator.active(): burning[id] = true
		elif _burning != null and _burning.has(id):
			if out_of_fuel(generator): say(GENERATOR_STOPPED,generator.global_position)
			elif at_cap(generator) and not _capped.has(id):
				_capped[id] = true
				say(GENERATOR_STOPPED,generator.global_position)
	_burning = burning
	for id in _capped.keys():
		if not is_instance_id_valid(id): _capped.erase(id)

## Whether `generator` has stopped for want of fuel: switched on, with its Depot, between cycles and nothing to burn.
## Paused by the player, or stopped by a full Depot (which has its own line), it is not told.
static func out_of_fuel(generator: Node) -> bool:
	return generator.enabled and generator.source_valid() and generator.cycle_kind.is_empty() and generator.choose_fuel().is_empty()

## Whether `generator`'s Depot holds `share` of its Energy cap (the Depot panel's ceiling) or more, with the Generator
## switched on.
static func at_cap(generator: Node, share := 1.0) -> bool:
	if not generator.enabled or not generator.source_valid(): return false
	var depot: Node = generator.assigned_depot
	return depot.energy >= depot.energy_ceiling*share

func _play(clip: AudioStream) -> void:
	stream = clip
	play()
