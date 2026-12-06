extends SceneTree
# Headless: rebindable hotkeys (docs/CUSTOM_HOTKEYS.md). The Hotkeys panel lists every key a tile, header button or the
# camera reads; a rebound key is set in the Input Map, saved and read back; reserved keys, unlisted actions and junk in
# the file are refused; the panel in the main menu listens for a key, refuses a reserved one, puts a default back on a
# right-click and resets them all; in a match the new key works its tile, the badges and the Build header follow it,
# two tiles shown together on one key get red badges, and the pause menu opens the panel and comes back on Esc. It uses
# a settings file of its own, so the player's is never touched.
const TEST_SETTINGS := "user://hotkey_settings_test.cfg"
const HotkeyList = preload("res://scripts/ui/hotkey_list.gd")
## Tile actions the panel leaves out: Esc's Back and Cancel, and the Iron Mine tile, gone while Iron Mines are
## permanent (docs/PERMANENT_IRON_MINES.md).
const UNLISTED := [&"build_back",&"build_mine"]
var settings: Node
func _initialize() -> void: call_deferred("run")
func finish(code: int) -> void:
	if settings != null:
		settings.path = settings.PATH
		settings.load_settings()
		settings.apply_hotkeys()
	DirAccess.remove_absolute(ProjectSettings.globalize_path(TEST_SETTINGS))
	quit(code)
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); finish(1); return false
func key_event(keycode: int, pressed := true) -> InputEventKey:
	var event := InputEventKey.new()
	event.physical_keycode = keycode
	event.keycode = keycode
	event.pressed = pressed
	return event
func press(keycode: int) -> void:
	root.push_input(key_event(keycode))
	root.push_input(key_event(keycode,false))
func on_key(action: StringName, keycode: int) -> bool:
	return InputMap.event_is_action(key_event(keycode),action,true)
## One turn of the wheel at a point of the UI, sent in the window's own pixels: the UI is stretched to the window
## (64 x 64 headless).
func wheel_at(point: Vector2, button: MouseButton) -> void:
	for pressed in [true,false]:
		var turn := InputEventMouseButton.new()
		turn.button_index = button
		turn.pressed = pressed
		turn.factor = 1.0
		turn.position = root.get_final_transform()*point
		turn.global_position = turn.position
		root.push_input(turn)
func run() -> void:
	settings = root.get_node_or_null("GameSettings")
	if not check(settings != null,"GameSettings should be an autoload"): return
	settings.path = TEST_SETTINGS
	DirAccess.remove_absolute(ProjectSettings.globalize_path(TEST_SETTINGS))
	settings.load_settings()
	settings.apply_hotkeys()
	var names: Dictionary = HotkeyList.names()

	# The list: each action once, in the Input Map, with a default key.
	var listed := 0
	for column in [HotkeyList.LEFT,HotkeyList.RIGHT]:
		for section in column: listed += section.rows.size()
	if not check(listed == names.size(),"An action is listed twice: %d rows, %d actions" % [listed,names.size()]): return
	for action in names:
		if not check(InputMap.has_action(action) and settings.default_key(action) != 0,"%s should be an Input Map action with a key" % action): return
	if not check(settings.hotkeys.is_empty() and settings.hotkey(&"command_move") == KEY_M and settings.hotkey(&"build_foundry") == KEY_F,"Every key should start on its default"): return

	# Set, saved, read back; refused for a reserved key, an unlisted action or the key it is on.
	if not check(settings.set_hotkey(&"command_stop",KEY_K),"Stop should move to K"): return
	if not check(on_key(&"command_stop",KEY_K) and not on_key(&"command_stop",KEY_S),"The Input Map should put Stop on K, not S"): return
	var file := ConfigFile.new()
	if not check(file.load(TEST_SETTINGS) == OK and file.get_value("input","command_stop","") == "K","The new key should be saved by name: %s" % [file.get_value("input","command_stop","")]): return
	settings.hotkeys = {}
	settings.load_settings()
	if not check(settings.hotkey(&"command_stop") == KEY_K and settings.hotkeys.size() == 1,"The key should be read back on the next run"): return
	for refused in [[&"command_move",KEY_TAB],[&"command_move",KEY_ESCAPE],[&"command_move",KEY_SHIFT],[&"playtest_tools",KEY_J],[&"command_stop",KEY_K],[&"no_such_action",KEY_J]]:
		if not check(not settings.set_hotkey(refused[0],refused[1]),"%s on %s should be refused" % refused): return
	if not check(settings.set_hotkey(&"command_stop",KEY_S) and settings.hotkeys.is_empty() and on_key(&"command_stop",KEY_S),"Back on its default, Stop is no longer kept"): return
	file = ConfigFile.new()
	file.load(TEST_SETTINGS)
	if not check(not file.has_section("input"),"A key back on its default leaves the file"): return
	# Junk in the file is ignored: a reserved key, an unknown action, a name that isn't a key, a key at its default.
	file.set_value("input","command_move","Tab")
	file.set_value("input","no_such_action","Q")
	file.set_value("input","command_attack","Bogus")
	file.set_value("input","command_gather","G")
	file.set_value("input","command_fell",KEY_J)
	file.save(TEST_SETTINGS)
	settings.load_settings()
	if not check(settings.hotkeys == {&"command_fell": KEY_J},"Only the good line should be read: %s" % [settings.hotkeys]): return
	settings.reset_hotkeys()
	if not check(settings.hotkeys.is_empty() and on_key(&"command_fell",KEY_F),"Reset puts every key back"): return

	# The main menu's panel: one row per action, listening for a key, refusing a reserved one, right-click and Reset.
	var menu = load("res://scenes/ui/main_menu.tscn").instantiate()
	root.add_child(menu)
	await process_frame
	var panel = menu.get_node_or_null("%HotkeySettings")
	if not check(panel != null and not panel.visible and menu.get_node("%HotkeysOpen").visible,"The main menu should have a Hotkeys button and a hidden panel"): return
	if not check(menu.get_node("%HotkeysOpen").tooltip_text.ends_with("Every key is on its default."),"The button's hint should say the keys are the defaults"): return
	menu.get_node("%HotkeysOpen").pressed.emit()
	if not check(panel.visible and not menu.get_node("Center").visible,"Hotkeys… should show the panel in the menu's place"): return
	# The scroll bars are the ScrollContainer's own: saved with the scene they clash with them (a Load Errors dialog in
	# the editor, and an engine error in the import check).
	if not check(panel.get_node("Body/Scroll").get_child_count() == 1,"The panel's scroll should hold only its columns: %s" % [panel.get_node("Body/Scroll").get_children()]): return
	if not check(panel.buttons.size() == names.size() and panel.get_node("%Columns").find_children("*","HBoxContainer",true,false).size() == names.size(),"The panel should have a row for each action"): return
	# The list is longer than the panel shows. The wheel over it scrolls down to the last row of each column, and a
	# key reached from the keyboard scrolls into view.
	await process_frame
	var scroll: ScrollContainer = panel.get_node("Body/Scroll")
	var bar := scroll.get_v_scroll_bar()
	var last_rows: Array = [panel.buttons[&"upgrade_5"],panel.buttons[&"resource_food"]]
	var in_view := func(button: Control) -> bool: return scroll.get_global_rect().grow(0.5).encloses(button.get_global_rect())
	if not check(scroll.scroll_vertical == 0 and bar.max_value > bar.page+100 and not last_rows.any(in_view),"The list should run past the panel's foot: %d of %d px shown" % [bar.page,bar.max_value]): return
	var turns := 0
	while scroll.scroll_vertical < bar.max_value-bar.page-1 and turns < 200:
		wheel_at(scroll.get_global_rect().get_center(),MOUSE_BUTTON_WHEEL_DOWN)
		turns += 1
	# The rows move when the list sorts itself, a frame later.
	for frame in range(2): await process_frame
	if not check(last_rows.all(in_view) and scroll.scroll_vertical >= bar.max_value-bar.page-1,"The wheel should scroll the list to its last rows: at %d of %d after %d turns" % [scroll.scroll_vertical,bar.max_value-bar.page,turns]): return
	scroll.scroll_vertical = 0
	for frame in range(2): await process_frame
	if not check(not in_view.call(panel.buttons[&"resource_food"]),"Back at the top, Food's key should be out of view"): return
	panel.buttons[&"resource_food"].grab_focus()
	for frame in range(2): await process_frame
	if not check(in_view.call(panel.buttons[&"resource_food"]),"A focused key should scroll into view: at %d" % scroll.scroll_vertical): return
	panel.buttons[&"resource_food"].release_focus()
	scroll.scroll_vertical = 0
	var move_key: Button = panel.buttons[&"command_move"]
	if not check(move_key.text == "M" and panel.buttons[&"camera_focus_hq"].text == "Space","Rows should show their keys"): return
	move_key.pressed.emit()
	if not check(panel.listening == &"command_move" and move_key.text != "M","Clicking a key should listen for the new one"): return
	var wheel := InputEventMouseButton.new()
	wheel.button_index = MOUSE_BUTTON_WHEEL_DOWN
	wheel.pressed = true
	root.push_input(wheel)
	if not check(panel.listening == &"command_move","Scrolling the list should go on listening"): return
	press(KEY_TAB)
	if not check(panel.listening == &"command_move" and settings.hotkey(&"command_move") == KEY_M and "Tab" in panel.get_node("%Status").text,"Tab should be refused, and the panel go on listening"): return
	press(KEY_Q)
	if not check(panel.listening == &"" and settings.hotkey(&"command_move") == KEY_Q and move_key.text == "Q","Q should become Move's key"): return
	if not check(move_key.has_theme_color_override("font_color") and "So are" in panel.get_node("%Status").text,"A changed key is marked, and the actions sharing it named"): return
	panel.buttons[&"command_attack"].pressed.emit()
	press(KEY_ESCAPE)
	if not check(panel.visible and panel.listening == &"" and settings.hotkey(&"command_attack") == KEY_A,"Esc should stop listening and leave the key"): return
	var right := InputEventMouseButton.new()
	right.button_index = MOUSE_BUTTON_RIGHT
	right.pressed = true
	move_key.gui_input.emit(right)
	if not check(settings.hotkey(&"command_move") == KEY_M and not move_key.has_theme_color_override("font_color"),"Right-click should put the default back"): return
	settings.set_hotkey(&"command_move",KEY_Q)
	settings.set_hotkey(&"command_stop",KEY_K)
	if not check(panel.buttons[&"command_stop"].text == "K" and not panel.get_node("%Reset").disabled,"The panel should follow a key set elsewhere"): return
	panel.get_node("%Reset").pressed.emit()
	if not check(settings.hotkeys.is_empty() and move_key.text == "M" and panel.get_node("%Reset").disabled,"Reset all keys should put every key back"): return
	settings.set_hotkey(&"command_stop",KEY_K)
	press(KEY_ESCAPE)
	if not check(not panel.visible and menu.get_node("Center").visible and menu.get_node("%HotkeysOpen").tooltip_text.ends_with("1 key changed."),"Esc should close the panel back to the menu"): return
	menu.queue_free()
	await process_frame

	# A match: the badges and header follow, the new key works its tile, clashes are marked, and the pause menu opens
	# the panel.
	settings.reset_hotkeys()
	root.size = Vector2i(1280,900)
	var game = load("res://scenes/maps/resource_skirmish.tscn").instantiate()
	root.add_child(game)
	await process_frame
	game.set_process(false)
	var hud = game.get_node("Interface")
	hud.set_process(false)
	for node in get_nodes_in_group("units"): node.set_process(false)
	# Every tile with a key is listed, or one of the few the panel leaves out on purpose.
	for panel_node in hud.key_panels():
		for button in panel_node.find_children("*","Button",true,false):
			if button.shortcut == null or button.shortcut.events.is_empty(): continue
			var action: StringName = button.shortcut.events[0].action
			if not check(names.has(action) or action in UNLISTED,"%s's action %s should be in the Hotkeys panel" % [button.name,action]): return
	for id in ["GlobalBuild","Focus"]:
		var action: StringName = hud.get_node("Bottom/Body/Header/"+id).shortcut.events[0].action
		if not check(names.has(action),"The %s header's action should be listed" % id): return
	var worker = game.get_node("Entities/Units/Infantry")
	for other in get_nodes_in_group("units"): other.set_selected(other == worker)
	hud._process(0)
	var build_text: String = hud.get_node("Bottom/Body/Header/GlobalBuild").text
	if not check(hud.card.get_node("Stop/Key").text == "S" and build_text.ends_with(" · B"),"The badges and the Build header start on the defaults: %s" % build_text): return
	settings.set_hotkey(&"command_stop",KEY_K)
	settings.set_hotkey(&"command_global_build",KEY_N)
	hud._process(0)
	build_text = hud.get_node("Bottom/Body/Header/GlobalBuild").text
	if not check(hud.card.get_node("Stop/Key").text == "K" and build_text.ends_with(" · N") and not " · B" in build_text,"The badge and the Build header should follow the new keys: %s" % build_text): return
	if not check(hud.card.get_node("Stop").tooltip_text.contains("[K]"),"The tooltip should name the new key"): return
	worker.command_move(worker.global_position+Vector3(6,0,0))
	press(KEY_S)
	hud._process(0)
	if not check(worker.order != "idle","S should no longer stop the unit"): return
	press(KEY_K)
	hud._process(0)
	if not check(worker.order == "idle","K should stop the unit"): return
	# Stop on M, Move's key: both badges turn red until the clash goes.
	settings.set_hotkey(&"command_stop",KEY_M)
	hud._process(0)
	if not check(hud.card.get_node("Stop").get_meta("key_clash",false) and hud.card.get_node("Move").get_meta("key_clash",false),"Two tiles shown together on one key should get red badges"): return
	if not check(hud.card.get_node("Stop/Key").get_theme_color("font_color") == hud.KEY_CLASH,"The clash badge should be red"): return
	if not check(not hud.card.get_node("Attack").get_meta("key_clash",false),"Other tiles stay as they are"): return
	settings.reset_hotkeys()
	hud._process(0)
	if not check(not hud.card.get_node("Stop").get_meta("key_clash",false) and hud.card.get_node("Stop/Key").get_theme_color("font_color") != hud.KEY_CLASH and hud.card.get_node("Stop/Key").text == "S","Reset clears the red badges"): return
	if not check(hud.get_node("Bottom/Body/Header/GlobalBuild").text.ends_with(" · B"),"Reset puts the Build header back on B"): return
	# The pause menu: Hotkeys… opens the panel in its place, and Esc comes back to the menu, still paused.
	var pause = hud.get_node("PauseMenu")
	pause.open()
	var in_game = pause.get_node("%HotkeySettings")
	if not check(pause.get_node("%Hotkeys").visible and not in_game.visible,"The pause menu should have a Hotkeys button"): return
	# The wheel over the open menu never reaches the map's camera, which goes on taking input while paused.
	var rig: Node3D = game.get_node("CameraRig")
	var zoom: float = rig._zoom_target
	wheel_at(pause.get_node("Center/Panel").get_global_rect().get_center(),MOUSE_BUTTON_WHEEL_UP)
	# Up both times, as an up and a down zoom would cancel out.
	wheel_at(Vector2(20,20),MOUSE_BUTTON_WHEEL_UP)
	if not check(is_equal_approx(rig._zoom_target,zoom),"The wheel over the pause menu should not zoom the map: %.1f → %.1f" % [zoom,rig._zoom_target]): return
	pause.get_node("%Hotkeys").pressed.emit()
	if not check(in_game.visible and not pause.get_node("Center").visible,"Hotkeys… should show the panel in the pause menu's place"): return
	# The list at its top can't scroll up: the wheel stops at the menu all the same.
	await process_frame
	wheel_at(in_game.get_node("Body/Scroll").get_global_rect().get_center(),MOUSE_BUTTON_WHEEL_UP)
	wheel_at(in_game.get_node("%Reset").get_global_rect().get_center(),MOUSE_BUTTON_WHEEL_UP)
	if not check(is_equal_approx(rig._zoom_target,zoom),"The wheel over the Hotkeys panel should not zoom the map: %.1f → %.1f" % [zoom,rig._zoom_target]): return
	in_game.buttons[&"command_stop"].pressed.emit()
	press(KEY_J)
	if not check(settings.hotkey(&"command_stop") == KEY_J and pause.is_open(),"A key set in the pause menu should be kept, and the menu stay open"): return
	hud._process(0)
	if not check(hud.card.get_node("Stop/Key").text == "J","The HUD should follow a key set in the pause menu"): return
	press(KEY_ESCAPE)
	if not check(not in_game.visible and pause.get_node("Center").visible and pause.is_open() and paused,"Esc should close the panel back to the pause menu"): return
	press(KEY_ESCAPE)
	if not check(not pause.is_open(),"Esc again closes the pause menu"): return
	settings.reset_hotkeys()
	game.queue_free()
	await process_frame
	print("HOTKEY_SETTINGS_TEST_PASSED: %d actions" % names.size())
	finish(0)
