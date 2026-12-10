extends SceneTree
# Headless: replays (docs/REPLAYS.md).
# - ReplayFile: titles, free names, clocks.
# - Recording: a match from the menu is recorded only with the Save replays preference on; an AI match on Two Lakes is
#   recorded for a game minute and saved when it ends, and the file reads back with its header and frames.
# - The Replays screen lists it with its players and length, renames it, refuses a bad name, and deletes it after a
#   named confirm.
# - The viewer plays it: the stand-ins match the recorded rows, it seeks, skips, changes speed and pauses, shows one
#   side's vision, counts each side for the observer panels, selects and follows a unit, and opens its menu; a file
#   that isn't a replay shows a problem instead.
# It records into a folder of its own and uses a settings file of its own, so the player's replays and settings are
# never touched.
const TEST_SETTINGS := "user://replay_test.cfg"
const TEST_FOLDER := "user://replay_test"
const ReplayFile = preload("res://scripts/replay/replay_file.gd")
const Recorder = preload("res://scripts/replay/replay_recorder.gd")
## Game seconds recorded.
const RECORD_SECONDS := 60.0
var settings: Node
var setup: Node
func _initialize() -> void: call_deferred("run")
func clear_folder() -> void:
	var dir := DirAccess.open(TEST_FOLDER)
	if dir != null:
		for file in dir.get_files(): DirAccess.remove_absolute(TEST_FOLDER.path_join(file))
	DirAccess.remove_absolute(ProjectSettings.globalize_path(TEST_FOLDER))
func finish(code: int) -> void:
	paused = false
	Engine.time_scale = 1.0
	clear_folder()
	ReplayFile.folder = ReplayFile.DIR
	if setup != null:
		setup.configured = false
		setup.record_in_tests = false
		setup.replay_path = ""
	if settings != null:
		settings.path = settings.PATH
		settings.load_settings()
	DirAccess.remove_absolute(ProjectSettings.globalize_path(TEST_SETTINGS))
	quit(code)
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); finish(1); return false
func press(keycode: int) -> void:
	for pressed in [true,false]:
		var event := InputEventKey.new()
		event.physical_keycode = keycode
		event.keycode = keycode
		event.pressed = pressed
		root.push_input(event)
## A Two Lakes match between two AIs, set up as the menu would.
func spectate_match() -> Node:
	setup.configured = true
	setup.mode = "spectate"
	setup.map_id = "two_lakes"
	setup.factions = {"player": &"cyborgs", "enemy": &"arthurian_knights"}
	var game: Node = load(setup.map_path()).instantiate()
	root.add_child(game)
	for frame in range(3): await process_frame
	return game

func run() -> void:
	settings = root.get_node_or_null("GameSettings")
	setup = root.get_node_or_null("MatchSetup")
	if not check(settings != null and setup != null,"GameSettings and MatchSetup should be autoloads"): return
	settings.path = TEST_SETTINGS
	DirAccess.remove_absolute(ProjectSettings.globalize_path(TEST_SETTINGS))
	settings.load_settings()
	ReplayFile.folder = TEST_FOLDER
	clear_folder()
	root.size = Vector2i(1600,900)

	# Titles, names and clocks.
	var header := {map_name = "Two Lakes", date = "2026-12-10T14:03:27"}
	if not check(ReplayFile.default_title(header) == "Two Lakes 2026-12-10 14.03","A replay is named after its map and time: %s" % ReplayFile.default_title(header)): return
	if not check(ReplayFile.clean_title(" a/b:c*d?  ") == "abcd" and ReplayFile.clean_title("x".repeat(80)).length() == ReplayFile.NAME_LENGTH,"A name loses what a file name can't hold"): return
	if not check(ReplayFile.clock(65) == "1:05" and ReplayFile.clock(3725) == "1:02:05" and ReplayFile.clock(-3) == "0:00","The clock reads minutes and seconds"): return
	if not check(ReplayFile.list().is_empty(),"The test folder starts empty"): return

	# Save replays off: nothing records.
	settings.set_preference("save_replays","off")
	setup.record_in_tests = true
	var game: Node = await spectate_match()
	if not check(game.get_node_or_null("ReplayRecorder") == null,"With Save replays off, nothing should record"): return
	game.free()
	await process_frame
	# On (the default): a minute of an AI match, saved as the match ends.
	settings.set_preference("save_replays","on")
	game = await spectate_match()
	var recorder: Node = game.get_node_or_null("ReplayRecorder")
	if not check(recorder != null,"A match from the menu should record"): return
	var started := Time.get_ticks_msec()
	while recorder.time < RECORD_SECONDS and Time.get_ticks_msec()-started < 240000: await process_frame
	if not check(recorder.time >= RECORD_SECONDS,"The match should run a minute: %.1f s" % recorder.time): return
	var kinds: Array = recorder.kinds.map(func(kind): return kind.name)
	var teams := {}
	for frame in recorder.frames:
		var data: PackedFloat32Array = frame.rows
		for i in range(frame.ids.size()): teams[Recorder.TEAMS[(int(data[i*Recorder.ROW+6]) >> Recorder.TEAM_SHIFT) & 3]] = true
	print("Recorded %.1f s: %d frames, %d entities, %d kinds %s, %d stats" % [recorder.time,recorder.frames.size(),recorder.entities.size(),kinds.size(),kinds,recorder.stats.size()])
	if not check(absi(recorder.frames.size()-roundi(recorder.time/Recorder.SAMPLE_SECONDS)) <= 2 and recorder.stats.size() >= int(RECORD_SECONDS)-1,"A frame each quarter second and stats each second"): return
	if not check(teams.has("player") and teams.has("enemy") and recorder.entities.size() >= 10,"Both sides should be recorded: %s" % [teams.keys()]): return
	if not check(recorder.frames.filter(func(frame): return frame.get("key",false)).size() >= int(RECORD_SECONDS/Recorder.KEY_SECONDS),"A key frame every ten seconds"): return
	for kind in recorder.kinds:
		if not check(ResourceLoader.exists(kind.scene) and kind.role in ["worker","army","transport","building","site","prop"],"%s should have a scene and a role" % kind.name): return
	var last_stats: Dictionary = recorder.stats[-1]
	if not check(last_stats.player.stock.size() == 5 and last_stats.enemy.stock.size() == 5,"The stats should hold each side's five stocks: %s" % [last_stats]): return
	var length: float = recorder.time
	game.free()
	await process_frame
	var listed := ReplayFile.list()
	if not check(listed.size() == 1,"Ending the match should save one replay: %d" % listed.size()): return
	var saved: Dictionary = listed[0]
	if not check(saved.map == "two_lakes" and saved.map_name == "Two Lakes" and saved.mode == "spectate" and absf(float(saved.length)-length) < 0.5,"The header should name the map and the length: %s" % [saved]): return
	if not check(saved.players.size() == 2 and saved.players[0].name == "West AI" and saved.players[1].faction == &"arthurian_knights","The header should name both players: %s" % [saved.players]): return
	if not check(saved.title == ReplayFile.default_title(saved),"The replay is named after its map and time: %s" % saved.title): return
	var data := ReplayFile.read(saved.path)
	if not check(not data.is_empty() and data.body.frames.size() > 0 and data.body.kinds.size() == kinds.size(),"The replay should read back"): return
	setup.configured = false

	# The Replays screen.
	var menu = load("res://scenes/ui/main_menu.tscn").instantiate()
	root.add_child(menu)
	await process_frame
	menu.show_screen("Replays",true)
	var list: Tree = menu.get_node("%ReplayList")
	if not check(list.visible and list.get_root().get_child_count() == 1 and not menu.get_node("%ReplaysEmpty").visible,"The Replays screen should list the replay"): return
	var row: TreeItem = list.get_root().get_child(0)
	if not check(row.get_text(0) == saved.title and "West AI" in row.get_text(1) and row.get_text(2) == ReplayFile.clock(length),"The row should name it, its players and its length: %s | %s | %s" % [row.get_text(0),row.get_text(1),row.get_text(2)]): return
	row.select(0)
	if not check(not menu.get_node("%WatchReplay").disabled and menu.get_node("%ReplayDetail").visible and menu.get_node("%ReplayName").text == saved.title and "Two Lakes · AI against AI" in menu.get_node("%ReplayInfo").text and "West AI: Cyborgs, West start" in menu.get_node("%ReplayInfo").text,"Choosing it should show its details and allow Watch: %s" % menu.get_node("%ReplayInfo").text): return
	menu.get_node("%ReplayTitle").text = "  "
	if not check(not menu.rename_replay() and not menu.get_node("%ReplayStatus").text.is_empty(),"An empty name should be refused"): return
	menu.get_node("%ReplayTitle").text = "Knights hold the lake"
	if not check(menu.rename_replay() and ReplayFile.list()[0].title == "Knights hold the lake" and list.get_root().get_child(0).get_text(0) == "Knights hold the lake","Rename should rename the file and the row"): return
	var path: String = ReplayFile.list()[0].path

	# The viewer, opened as Watch opens it.
	setup.replay_path = path
	var viewer: Node = load(replay_scene()).instantiate()
	root.add_child(viewer)
	current_scene = viewer
	for frame in range(3): await process_frame
	var hud: Control = viewer.get_node("Interface/ReplayHud")
	if not check(viewer.problem == "" and absf(viewer.length-length) < 0.5 and viewer.playing and not viewer.actors.is_empty(),"The viewer should open the replay and play it: '%s'" % viewer.problem): return
	if not check(hud.get_node("%WestName").text == "West AI" and hud.get_node("%EastFaction").text.begins_with("Arthurian Knights") and hud.get_node("%MapName").text == "Two Lakes · Knights hold the lake" and hud.get_node("%Total").text == ReplayFile.clock(length),"The bar should name the players and the replay: %s" % hud.get_node("%MapName").text): return
	# The stand-ins stand where the frames put them.
	viewer.pause()
	viewer.seek(30.0)
	hud._process(0.0)
	if not check(is_equal_approx(viewer.time,30.0) and hud.get_node("%Clock").text == "0:30","Seek should go to 0:30"): return
	var placed := 0
	for entity in viewer.actors:
		# Between this frame's row and the next one's, as the viewer runs between samples.
		var actor: Node3D = viewer.actors[entity]
		var recorded: PackedFloat32Array = viewer.rows[entity]
		var start := Vector3(recorded[0],recorded[1],recorded[2])
		var end := start
		if viewer._next.has(entity):
			var later: PackedFloat32Array = viewer.frames[viewer.frame_index+1].rows
			var i: int = viewer._next[entity]*Recorder.ROW
			end = Vector3(later[i],later[i+1],later[i+2])
		var at: Vector3 = actor.position+actor._offset
		if not check(at.distance_to(start)+at.distance_to(end) <= start.distance_to(end)+0.05,"%s should stand where it was recorded: %s, recorded %s to %s" % [actor.name,at,start,end]): return
		placed += 1
	if not check(placed == viewer.alive.size(),"Every entity alive at 0:30 should have a stand-in: %d of %d" % [placed,viewer.alive.size()]): return
	# Skipping, speeds, play and pause, from the keyboard as from the buttons.
	press(KEY_COMMA)
	if not check(is_equal_approx(viewer.time,20.0),"Comma should skip back ten seconds: %.1f" % viewer.time): return
	press(KEY_PERIOD)
	if not check(is_equal_approx(viewer.time,30.0),"Full stop should skip forward ten seconds"): return
	press(KEY_EQUAL)
	press(KEY_EQUAL)
	if not check(viewer.speed_index == viewer.NORMAL_SPEED+2 and hud.get_node("%Speed").text == "2×","+ twice should speed it to 2×: %s" % hud.get_node("%Speed").text): return
	press(KEY_MINUS)
	if not check(viewer.speed_index == viewer.NORMAL_SPEED+1 and hud.get_node("%Speed").text == "1.5×","- should slow it to 1.5×: %s" % hud.get_node("%Speed").text): return
	press(KEY_P)
	if not check(viewer.playing and is_equal_approx(Engine.time_scale,1.5) and not paused,"P should play at 1.5×"): return
	for frame in range(10): await process_frame
	if not check(viewer.time > 30.0,"Playing should move the clock on: %.2f" % viewer.time): return
	press(KEY_P)
	if not check(not viewer.playing and paused and is_equal_approx(Engine.time_scale,1.0),"P again should pause"): return
	viewer.set_speed(viewer.NORMAL_SPEED)
	viewer.seek(viewer.length+50.0)
	if not check(is_equal_approx(viewer.time,viewer.length),"Seeking past the end stops at the end"): return
	viewer.play()
	if not check(viewer.playing and viewer.time < 0.01,"Play at the end starts again from 0:00"): return
	viewer.pause()
	viewer.seek(viewer.length*0.75)
	# The observer panels: each tab from its key, filled from the census.
	var census: Dictionary = viewer.census()
	if not check(census.player.roles.get("worker",0) > 0 and census.enemy.roles.get("building",0) > 0,"The census should count each side: %s" % [census]): return
	for pair in [[KEY_A,"army"],[KEY_U,"units"],[KEY_D,"production"],[KEY_L,"lost"],[KEY_R,"resources"]]:
		press(pair[0])
		if not check(hud.tab == pair[1] and hud.get_node("%Observer").visible and hud.get_node("%ObserverTitle").text == hud.TAB_TITLES[pair[1]],"%s should show the %s panel: %s" % [OS.get_keycode_string(pair[0]),pair[1],hud.get_node("%ObserverTitle").text]): return
	hud.show_tab("units")
	hud._refresh()
	var shown := 0
	for slot in hud.get_node("%WestSlots").get_children(): if slot.visible: shown += 1
	if not check(shown == census.player.kinds.size(),"The Units panel should show a slot per kind of West unit: %d of %d" % [shown,census.player.kinds.size()]): return
	press(KEY_U)
	if not check(not hud.get_node("%Observer").visible,"The same key again hides the panel"): return
	# Vision: one side's fog hides the other's units outside its sight.
	press(KEY_V)
	if not check(viewer.vision == "player" and viewer.fog.viewer == "player" and hud.get_node("%Vision").selected == 1,"V should show West's vision"): return
	var hidden: Array = viewer.actors.values().filter(func(actor): return not actor.visible)
	print("West's vision hides %d of %d stand-ins" % [hidden.size(),viewer.actors.size()])
	if not check(hidden.all(func(actor): return actor.team != "player"),"West's vision never hides West's own"): return
	viewer.set_vision("spectator")
	if not check(viewer.actors.values().all(func(actor): return actor.visible),"Everyone's vision shows everything"): return
	# Selecting a unit shows it, and following keeps the camera on it.
	var unit: Node3D = null
	for actor in viewer.actors.values():
		if actor.kind.role in ["worker","army"]:
			unit = actor
			break
	if not check(unit != null,"There should be a unit to select"): return
	viewer.select(unit)
	if not check(unit.selected and hud.get_node("%Unit").visible and hud.get_node("%InfoName").text == unit.kind.name and hud.get_node("%InfoOwner").text.begins_with("West" if unit.team == "player" else "East"),"Selecting should show the unit: %s, %s" % [hud.get_node("%InfoName").text,hud.get_node("%InfoOwner").text]): return
	viewer.rig.focus_position(Vector3.ZERO)
	press(KEY_F)
	viewer.play()
	for frame in range(5): await process_frame
	var rig: Node3D = viewer.rig
	if not check(viewer.following and Vector2(rig._focus_target.x-unit.global_position.x,rig._focus_target.z-unit.global_position.z).length() < 1.0,"F should follow the unit"): return
	viewer.pause()
	press(KEY_ESCAPE)
	if not check(viewer.selected == null and not viewer.following and not hud.get_node("%Menu").visible,"Esc should let go of the unit first"): return
	press(KEY_ESCAPE)
	if not check(hud.get_node("%Menu").visible,"Esc again should open the menu"): return
	if not check(not viewer.playing,"Nothing plays under the menu but what played before"): return
	hud.get_node("%Resume").pressed.emit()
	if not check(not hud.get_node("%Menu").visible,"Resume should close the menu"): return
	viewer.free()
	await process_frame
	if not check(not paused and is_equal_approx(Engine.time_scale,1.0),"Leaving the viewer puts the speed and pause back"): return

	# A file that isn't a replay shows a problem, with a way back.
	var bad := TEST_FOLDER.path_join("Broken.%s" % ReplayFile.EXTENSION)
	var file := FileAccess.open(bad,FileAccess.WRITE)
	file.store_string("not a replay")
	file.close()
	setup.replay_path = bad
	viewer = load(replay_scene()).instantiate()
	root.add_child(viewer)
	await process_frame
	hud = viewer.get_node("Interface/ReplayHud")
	if not check(viewer.problem != "" and hud.get_node("%Problem").visible and viewer.actors.is_empty(),"A broken file should show a problem"): return
	viewer.free()
	await process_frame
	if not check(not setup.watch_replay(bad) and ReplayFile.list().size() == 1,"Watch refuses a broken file, and the list skips it"): return
	DirAccess.remove_absolute(bad)

	# Delete, after a confirm that names it.
	menu.list_replays()
	list.get_root().get_child(0).select(0)
	menu.get_node("%DeleteReplay").pressed.emit()
	if not check(menu.get_node("%ConfirmDelete").visible and "Knights hold the lake" in menu.get_node("%ConfirmText").text,"Delete should ask, naming the replay"): return
	menu.get_node("%ConfirmDeleteNo").pressed.emit()
	if not check(ReplayFile.list().size() == 1 and not menu.get_node("%ConfirmDelete").visible,"Keep it should keep it"): return
	menu.get_node("%DeleteReplay").pressed.emit()
	menu.get_node("%ConfirmDeleteYes").pressed.emit()
	if not check(ReplayFile.list().is_empty() and menu.get_node("%ReplaysEmpty").visible and menu.get_node("%WatchReplay").disabled,"Delete should remove it, and the screen say there are none"): return
	menu.queue_free()
	await process_frame
	print("REPLAY_TEST_PASSED: %.0f s recorded, %d kinds" % [length,kinds.size()])
	finish(0)

func replay_scene() -> String:
	return setup.MAPS["two_lakes"].replay
