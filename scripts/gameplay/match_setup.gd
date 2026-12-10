extends Node
## The match chosen on the main menu (docs/MAIN_MENU.md), kept across scene changes and restarts as the
## `MatchSetup` autoload. A map run straight from the editor or a test is not `configured`, and plays as its scene
## was saved.
const MENU := "res://scenes/ui/main_menu.tscn"
## Maps the menu offers. Only Two Lakes has a start for each side and an enemy player. `replay` is the map's replay
## viewer (docs/REPLAYS.md).
const MAPS := {"two_lakes": {name = "Two Lakes", path = "res://scenes/maps/lakes_skirmish.tscn", replay = "res://scenes/replay/lakes_replay.tscn"}}
## Factions by id. Only a playable one can be chosen; `ai` says whether an AI can play it. The AI only knows the
## Cyborgs, so the Knights are for You alone (against the AI or with no opponent), never an AI's side.
const FACTIONS := {
	&"cyborgs": {name = "Cyborgs", playable = true, ai = true},
	&"arthurian_knights": {name = "Arthurian Knights", playable = true, ai = true},
}
## The Knights' start, put at the West start in place of the Cyborg one (`_knights_start`).
const KNIGHTS_START := "res://scenes/maps/starts/knights_start.tscn"
## The AI that plays a Knights side (docs/KNIGHTS_AI.md).
const KNIGHTS_AI := "res://scripts/ai/knights_player.gd"
## Shown while a match loads, builds and warms up (docs/LOADING_SCREEN.md).
const LOADING_SCREEN := "res://scenes/ui/loading_screen.tscn"
## Records each match started from the menu while "Save replays" is on, and plays replays back (docs/REPLAYS.md).
const REPLAY_RECORDER := "res://scripts/replay/replay_recorder.gd"
## Emitted when a match started from the menu, or restarted, has loaded and begins.
signal match_ready
## True from Start (or Restart) until the match begins: the map is loading, or built and held paused behind the
## loading screen.
var loading := false
var _screen: Node = null
## "ai": you against one AI; "sandbox": you alone, no opponent; "spectate": an AI on each side, you watch.
const MODES := ["ai","sandbox","spectate"]
var configured := false
var mode := "ai"
var map_id := "two_lakes"
## Each side's faction, set on the game and shown in the pause menu.
var factions := {"player": &"cyborgs", "enemy": &"cyborgs"}
## What the main menu showed when the match was started (its screen, the ladder's faction, the lobby's slots), so it
## opens the same way when the match is left. The menu writes and reads it; nothing else does.
var menu_state := {}
## The scene a match goes back to when it is left, in place of the main menu: the map editor's, while it tests its map
## (`test_map`, docs/MAP_EDITOR.md). "" goes to the main menu. A match started any other way clears it.
var return_scene := ""
## The number of AI opponents the menu shows for the mode: 1, 0, or both sides played by AI.
func ai_opponents() -> int:
	return 0 if mode == "sandbox" else 1
func spectating() -> bool:
	return configured and mode == "spectate"
func map_path() -> String:
	return MAPS[map_id].path
## Sets the match and loads its map.
func start(new_mode: String, player_faction: StringName = &"cyborgs", enemy_faction: StringName = &"cyborgs", new_map := "two_lakes") -> bool:
	return _start(new_mode,player_faction,enemy_faction,new_map,"")
## Tests a map from `editor_scene` (the map editor's): Two Lakes as last baked, in the sandbox with no opponent. Leaving
## the match (the pause menu's Back to editor) opens `editor_scene` again, and no replay is kept of it.
func test_map(editor_scene: String) -> bool:
	return _start("sandbox",&"cyborgs",&"cyborgs","two_lakes",editor_scene)
func _start(new_mode: String, player_faction: StringName, enemy_faction: StringName, new_map: String, back: String) -> bool:
	if not new_mode in MODES or not MAPS.has(new_map) or not playable(player_faction) or not ai_playable(enemy_faction): return false
	# Spectating, the West start is an AI's too.
	if new_mode == "spectate" and not ai_playable(player_faction): return false
	mode = new_mode
	map_id = new_map
	factions = {"player": player_faction, "enemy": enemy_faction}
	configured = true
	return_scene = back
	_load_map()
	return true
## Starts the same match again. A match from the menu loads again behind the loading screen; a map run straight from
## the editor or a test reloads as it was saved.
func restart() -> void:
	get_tree().paused = false
	Engine.time_scale = 1.0
	if configured: _load_map()
	else: get_tree().reload_current_scene()
func _load_map() -> void:
	replay_path = ""
	_show_loading(map_path(),summary())
func _show_loading(path: String, line: String) -> void:
	_drop_screen()
	get_tree().paused = false
	Engine.time_scale = 1.0
	loading = true
	_screen = load(LOADING_SCREEN).instantiate()
	get_tree().root.add_child(_screen)
	_screen.finished.connect(_loaded,CONNECT_ONE_SHOT)
	_screen.begin(path,line)
## Tests run as scripts of their own (`-s`) and record replays only when they set this, so a test run never fills the
## player's replay folder.
var record_in_tests := false
## The replay being watched, or "" in a match. The replay viewer reads it when it opens.
var replay_path := ""
## Opens its map's replay viewer on a saved replay (docs/REPLAYS.md), behind the loading screen. Returns false for a
## file that is not a replay this game can play, or one on a map with no viewer.
func watch_replay(path: String) -> bool:
	var header: Dictionary = load("res://scripts/replay/replay_file.gd").read_header(path)
	if header.is_empty() or not MAPS.has(header.get("map","")) or not MAPS[header.map].has("replay"): return false
	replay_path = path
	_show_loading(MAPS[header.map].replay,"Replay · %s · %s" % [header.get("map_name","?"),_players_line(header)])
	return true
static func _players_line(header: Dictionary) -> String:
	var names: Array[String] = []
	for player in header.get("players",[]): names.append("%s (%s)" % [player.name,player.faction_name])
	return " vs ".join(names)
func _loaded() -> void:
	loading = false
	match_ready.emit()
## A loading screen still up (Start pressed again, or back to the menu) goes.
func _drop_screen() -> void:
	if is_instance_valid(_screen):
		_screen.settle()
		_screen.queue_free()
	_screen = null
	loading = false
func playable(faction: StringName) -> bool:
	return FACTIONS.has(faction) and FACTIONS[faction].playable
func ai_playable(faction: StringName) -> bool:
	return playable(faction) and FACTIONS[faction].ai
func faction_name(team: String) -> String:
	return FACTIONS.get(factions.get(team,&"cyborgs"),{name = "Cyborgs"}).name
## One line for the pause menu: the map, who plays and their factions.
func summary() -> String:
	var map_name: String = MAPS[map_id].name
	match mode:
		"sandbox": return "%s · No opponent · You: %s" % [map_name,faction_name("player")]
		"spectate": return "%s · Spectating · West AI (%s) vs East AI (%s)" % [map_name,faction_name("player"),faction_name("enemy")]
	return "%s · You (%s) vs 1 AI (%s)" % [map_name,faction_name("player"),faction_name("enemy")]
## Back to the main menu, unpaused, or to the map editor from a test of its map. A test is over once it is left: the
## menu, opened later from the editor, shows the choices of the last match it started itself.
func to_menu() -> void:
	_drop_screen()
	get_tree().paused = false
	Engine.time_scale = 1.0
	var target := MENU
	if return_scene != "":
		target = return_scene
		return_scene = ""
		configured = false
	get_tree().change_scene_to_file(target)
## Sets up a map that has just loaded (called from the skirmish's `_ready`). Does nothing unless the menu chose
## the match.
## - sandbox: the enemy player is switched off and the other side's start is cleared away;
## - spectate: the West start's AI (`PlayerAI`, saved switched off in the map) is switched on, the fog is lifted for
##   the view, and the HUD only inspects (`game.spectating`);
## - every mode: each side's faction is set on the game, and a Knights player gets the Knights' start, and the graphics
##   settings chosen on the menu are set on the map (GameSettings, docs/SETTINGS.md).
func apply(game: Node) -> void:
	if not configured: return
	var settings: Node = get_node_or_null("/root/GameSettings")
	if settings != null: settings.apply(game)
	game.factions = factions.duplicate()
	if settings != null and settings.preference("save_replays") == "on" and return_scene == "" and (Engine.get_main_loop().get_script() == null or record_in_tests): _record(game)
	if factions.player == &"arthurian_knights": _knights_start(game)
	if factions.enemy == &"arthurian_knights": _knights_start(game,"enemy")
	var east: Node = game.enemy_player()
	var west: Node = game.get_node_or_null("PlayerAI")
	# A Knights side is played by the Knights AI (docs/KNIGHTS_AI.md).
	if factions.enemy == &"arthurian_knights" and east != null: east = _knights_ai(east)
	if factions.player == &"arthurian_knights" and west != null: west = _knights_ai(west)
	match mode:
		"sandbox":
			if east != null:
				east.process_mode = Node.PROCESS_MODE_DISABLED
				east.set_meta("switched_off",true)
			for group in ["units","selectable_buildings","construction_plans","rails"]:
				for node in game.get_tree().get_nodes_in_group(group):
					if _team(node) == "enemy": node.queue_free()
			game.sandbox = true
			game.message = "No opponent: build and test freely."
		"spectate":
			if west != null: west.process_mode = Node.PROCESS_MODE_INHERIT
			game.spectating = true
			var fog = game.fog_of_war()
			if fog != null: fog.viewer = "spectator"
			game.message = "Spectating: the West AI against the East AI. Esc for the menu."
## Adds a replay recorder to the match. It is added once the map has finished setting up, so it starts with the
## sides as they begin.
func _record(game: Node) -> void:
	var recorder := Node.new()
	recorder.name = "ReplayRecorder"
	recorder.set_script(load(REPLAY_RECORDER))
	recorder.game = game
	game.add_child.call_deferred(recorder)
func _team(node: Node):
	if node.is_in_group("rails"):
		var depot = node.get("assigned_depot")
		return depot.team if is_instance_valid(depot) else null
	return node.get("team")
## Replaces the West start's Cyborg Depot, Deforester and Cargo truck with the saved Knights start
## (KNIGHTS_START): a Keep on the same spot, two Forester Maidens and a Food crate. The rest of the map is unchanged.
func _knights_start(game: Node, team := "player") -> void:
	var old: Node3D = game.depot if team == "player" else (game.enemy_player().home() if game.enemy_player() != null else null)
	if not is_instance_valid(old) or old.is_in_group("keeps"): return
	var at: Vector3 = old.global_position
	var gone: Array[Node] = [old]
	for unit in game.get_tree().get_nodes_in_group("units"):
		if unit.get("team") == team: gone.append(unit)
	for node in gone:
		node.get_parent().remove_child(node)
		node.queue_free()
	var start: Node3D = load(KNIGHTS_START).instantiate()
	var entities: Node = game.get_node("Entities")
	var keep: Node3D = null
	for child in start.get_children():
		var offset: Vector3 = child.position
		start.remove_child(child)
		child.owner = null
		var parent := "Buildings" if child.is_in_group("keeps") or child.name in ["Keep","Farm"] else ("Resources" if child.name.begins_with("Starter") else "Units")
		if child.get("team") != null: child.team = team
		if team != "player": child.name = "Enemy"+child.name
		# Placed before it enters the tree: a Keep claims its footprint, and a unit its cell, in _ready, so one
		# moved afterwards would leave its claim at the start scene's origin and stand on open ground.
		var holder: Node3D = entities.get_node(parent)
		child.position = holder.global_transform.affine_inverse()*(at+offset)
		holder.add_child(child)
		if child.name in ["Keep","EnemyKeep"]: keep = child
	start.free()
	if team != "player": return
	game.depot = keep
	game.get_node("DepotNetwork").select_depot(keep)
	game.message = "Your Keep holds the West start. Forester Maidens gather and build; B → Academy trains knights."
## Replaces a Cyborg AI node with the Knights AI (scripts/ai/knights_player.gd), keeping its name, side and whether it
## is switched on. A node is replaced rather than given a new script, so its ready-time lookups run again.
func _knights_ai(old: Node) -> Node:
	var ai := Node.new()
	ai.set_script(load(KNIGHTS_AI))
	ai.name = old.name
	ai.team = old.team
	ai.opponent = old.opponent
	ai.process_mode = old.process_mode
	if old.has_meta("switched_off"): ai.set_meta("switched_off",true)
	var parent := old.get_parent()
	var index := old.get_index()
	parent.remove_child(old)
	old.queue_free()
	parent.add_child(ai)
	parent.move_child(ai,index)
	return ai
