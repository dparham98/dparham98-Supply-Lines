extends SceneTree
# Headless: the map editor from the main menu (docs/MAIN_MENU.md, docs/MAP_EDITOR.md). In a run from the Godot editor
# the front screen has a Map editor tile, beside Options, whose key is E. It opens the editor on Two Lakes, and the
# editor's Exit comes back to the front screen with the tile focused. Test Map starts the sandbox, whose pause menu
# offers Back to editor; the test records no replay, and leaving it opens the editor again. Nothing in the project is
# written: the map is opened, tested and left unchanged, and the test keeps a settings file and a replay folder of its
# own.
const MAP_EDITOR := "res://scenes/editor/map_editor.tscn"
const ReplayFile := preload("res://scripts/replay/replay_file.gd")
const TEST_FOLDER := "user://map_editor_menu_test"
const TEST_SETTINGS := "user://map_editor_menu_test.cfg"
var setup: Node
var settings: Node
func _initialize() -> void: call_deferred("run")
func clear_folder() -> void:
	var dir := DirAccess.open(TEST_FOLDER)
	if dir != null:
		for file in dir.get_files(): DirAccess.remove_absolute(TEST_FOLDER.path_join(file))
	DirAccess.remove_absolute(ProjectSettings.globalize_path(TEST_FOLDER))
func finish(code: int) -> void:
	paused = false
	clear_folder()
	ReplayFile.folder = ReplayFile.DIR
	if setup != null:
		setup.configured = false
		setup.record_in_tests = false
		setup.return_scene = ""
	if settings != null:
		settings.path = settings.PATH
		settings.load_settings()
	DirAccess.remove_absolute(ProjectSettings.globalize_path(TEST_SETTINGS))
	quit(code)
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); finish(1); return false
## Waits up to `frames` frames for `condition`, and says whether it came true.
func wait_for(condition: Callable, frames := 1200) -> bool:
	for frame in range(frames):
		if condition.call(): return true
		await process_frame
	return condition.call()
func menu_open() -> bool:
	return current_scene != null and current_scene.name == "MainMenu" and current_scene.is_node_ready()
func editor_open() -> bool:
	return current_scene != null and current_scene.scene_file_path == MAP_EDITOR and current_scene.is_node_ready()
## Waits for the editor's ground to come up, as a player would before testing.
func editor_ready() -> bool:
	if not await wait_for(editor_open): return false
	var preview = current_scene.preview
	return await wait_for(func(): return preview.ready_for_changes and not preview.busy(),3000)

func run() -> void:
	setup = root.get_node("MatchSetup")
	settings = root.get_node("GameSettings")
	settings.path = TEST_SETTINGS
	DirAccess.remove_absolute(ProjectSettings.globalize_path(TEST_SETTINGS))
	settings.load_settings()
	# A test of a map must not be recorded even where tests may record: replays go to a folder of the test's own.
	ReplayFile.folder = TEST_FOLDER
	clear_folder()
	if not check(settings.preference("save_replays") == "on","Replays are saved by default"): return
	setup.record_in_tests = true
	change_scene_to_file(ProjectSettings.get_setting("application/run/main_scene"))
	if not check(await wait_for(menu_open),"The main menu never opened"): return
	var menu: Control = current_scene
	var tile: Button = menu.get_node("%MapEditorTile")
	if not check(OS.has_feature("editor") and tile.is_visible_in_tree() and tile.get_parent() == menu.get_node("%OptionsTile").get_parent(),"A run from the Godot editor should show the Map editor tile beside Options"): return
	if not check(tile.get_node("Title").text == "MAP EDITOR" and tile.get_node("Key").text == "E" and tile.get_node("Art").texture != null,"The tile should have its title, key and art"): return
	var events: Array = tile.shortcut.events if tile.shortcut != null else []
	if not check(events.size() == 1 and events[0].keycode == KEY_E,"The tile's key should be E"): return
	# The tile opens the editor on Two Lakes; Exit comes back to the front screen with the tile focused.
	tile.pressed.emit()
	if not check(await editor_ready(),"The Map editor tile should open the editor, and its ground come up"): return
	var editor: Node = current_scene
	if not check(editor.get_node("%DocumentName").text.begins_with("Two Lakes") and not editor.doc.modified,"The editor should open Two Lakes unchanged"): return
	editor.leave()
	if not check(await wait_for(menu_open),"The editor's Exit should go back to the main menu"): return
	menu = current_scene
	if not check(menu.screen == "Front" and menu.get_node("%MapEditorTile").has_focus(),"Back from the editor, the front screen shows with the Map editor tile focused"): return
	# Test Map: the sandbox, with Back to editor, and no replay.
	menu.get_node("%MapEditorTile").pressed.emit()
	if not check(await editor_ready(),"The editor should open again"): return
	editor = current_scene
	editor.play()
	if not check(setup.configured and setup.mode == "sandbox" and setup.return_scene == MAP_EDITOR,"Test Map should start the sandbox and come back to the editor: %s, %s" % [setup.mode,setup.return_scene]): return
	if not check(await wait_for(func(): return not setup.loading and current_scene != null and current_scene.is_in_group("skirmish") and current_scene.is_node_ready()),"The test match never loaded"): return
	var game: Node = current_scene
	for frame in range(4): await process_frame
	if not check(game.get_node_or_null("ReplayRecorder") == null,"A test of a map should not be recorded"): return
	var pause: Control = game.get_node("Interface/PauseMenu")
	if not check(pause.get_node("%MainMenu").text == "Back to editor","In a test the pause menu should offer Back to editor, not %s" % pause.get_node("%MainMenu").text): return
	pause.open()
	pause.get_node("%MainMenu").pressed.emit()
	if not check(await editor_ready(),"Leaving the test should open the editor again"): return
	if not check(not setup.configured and setup.return_scene == "" and not paused,"Leaving the test ends it, unpaused"): return
	if not check(ReplayFile.list().is_empty(),"No replay should be saved of a test"): return
	current_scene.leave()
	if not check(await wait_for(menu_open),"The editor's Exit should go back to the main menu"): return
	if not check(current_scene.screen == "Front" and current_scene.get_node("%MapEditorTile").has_focus(),"After a test, the editor's Exit still comes back to the front screen"): return
	print("MAP_EDITOR_MENU_TEST_PASSED")
	finish(0)
