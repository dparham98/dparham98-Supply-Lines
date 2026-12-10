extends SceneTree
# Headless: the gameplay preferences and the main menu's remembered choices (docs/SETTINGS.md, Gameplay).
# - GameSettings: each preference starts on its default, takes only its own levels, is saved under [gameplay] and read
#   back, and junk in the file is ignored.
# - The Gameplay panel in the main menu: its controls show and set the preferences, Reset puts them back, Esc closes it,
#   and the Options summary follows.
# - A match: the camera's speed, edge scrolling, cursor and zoom, the health bars and the hint delay follow the
#   preferences, and a change made while it runs (the pause menu's panel) reaches it at once.
# - The menu's last choices are kept for the next run, unless a test runs on the player's own file.
# It uses a settings file of its own, so the player's is never touched.
const TEST_SETTINGS := "user://preferences_test.cfg"
var settings: Node
func _initialize() -> void: call_deferred("run")
func finish(code: int) -> void:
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
func saved(key: String):
	var file := ConfigFile.new()
	file.load(TEST_SETTINGS)
	return file.get_value("gameplay",key,"")

func run() -> void:
	settings = root.get_node_or_null("GameSettings")
	if not check(settings != null,"GameSettings should be an autoload"): return
	settings.path = TEST_SETTINGS
	DirAccess.remove_absolute(ProjectSettings.globalize_path(TEST_SETTINGS))
	settings.load_settings()

	# Defaults, levels, saving and reading back.
	for key in settings.PREFERENCES:
		if not check(settings.preference(key) == settings.PREFERENCES[key][0],"%s should start on %s" % [key,settings.PREFERENCES[key][0]]): return
	if not check(settings.preference("save_replays") == "on" and settings.preference("scroll_speed") == "100","Replays are saved and the camera at its own speed by default"): return
	for refused in [["scroll_speed","300"],["edge_scroll","maybe"],["no_such_thing","on"],["health_bars","damaged"]]:
		if not check(not settings.set_preference(refused[0],refused[1]),"%s = %s should be refused" % refused): return
	if not check(settings.set_preference("scroll_speed","150") and settings.set_preference("edge_scroll","off") and settings.set_preference("health_bars","always"),"Good levels should be taken"): return
	if not check(saved("scroll_speed") == "150" and saved("edge_scroll") == "off" and saved("health_bars") == "always" and saved("zoom_to_cursor") == "","Only the changed ones are saved: %s" % [settings.preferences]): return
	settings.preferences = {}
	settings.load_settings()
	if not check(settings.preferences == {"scroll_speed": "150", "edge_scroll": "off", "health_bars": "always"},"They should be read back: %s" % [settings.preferences]): return
	if not check(settings.set_preference("edge_scroll","on") and saved("edge_scroll") == "","Back on its default, a preference leaves the file"): return
	var file := ConfigFile.new()
	file.load(TEST_SETTINGS)
	file.set_value("gameplay","scroll_speed","9000")
	file.set_value("gameplay","tooltip_delay","off")
	file.set_value("gameplay","bogus","on")
	file.save(TEST_SETTINGS)
	settings.load_settings()
	if not check(settings.preferences == {"tooltip_delay": "off", "health_bars": "always"},"Only good lines should be read: %s" % [settings.preferences]): return
	settings.reset_preferences()
	file = ConfigFile.new()
	file.load(TEST_SETTINGS)
	if not check(settings.preferences.is_empty() and not file.has_section("gameplay"),"Reset puts every preference back, and none is left in the file"): return

	# The main menu's Gameplay panel.
	var menu = load("res://scenes/ui/main_menu.tscn").instantiate()
	root.add_child(menu)
	await process_frame
	var panel = menu.get_node_or_null("%PreferencesPanel")
	if not check(panel != null and not panel.visible and menu.get_node("%GameplayOpen").visible,"The Options screen should have a Gameplay button and a hidden panel"): return
	if not check(menu.get_node("%GameplaySummary").text == "Scrolling normal, health bars when damaged, replays saved.","The summary should read the defaults: %s" % menu.get_node("%GameplaySummary").text): return
	menu.get_node("%GameplayOpen").pressed.emit()
	if not check(panel.visible and not menu.get_node("Center").visible,"Gameplay… should show the panel in the menu's place"): return
	if not check(panel.get_node("%EdgeScroll").button_pressed and panel.get_node("%SaveReplays").button_pressed and panel.get_node("%ScrollValue").text == "100%" and panel.get_node("%Reset").disabled,"The panel should show the defaults"): return
	panel.get_node("%EdgeScroll").button_pressed = false
	panel.get_node("%SaveReplays").button_pressed = false
	panel.get_node("%ScrollSpeed").value = panel.SPEEDS.find("200")
	panel.get_node("%HealthBars").select(1)
	panel.get_node("%HealthBars").item_selected.emit(1)
	panel.get_node("%TooltipDelay").select(2)
	panel.get_node("%TooltipDelay").item_selected.emit(2)
	if not check(settings.preferences == {"edge_scroll": "off", "save_replays": "off", "scroll_speed": "200", "health_bars": "always", "tooltip_delay": "long"},"The panel's controls should set the preferences: %s" % [settings.preferences]): return
	if not check(panel.get_node("%ScrollValue").text == "200%" and not panel.get_node("%Reset").disabled and panel.get_node("%Status").text.begins_with("5 preferences"),"The panel should show what changed: %s" % panel.get_node("%Status").text): return
	press(KEY_ESCAPE)
	if not check(not panel.visible and menu.get_node("Center").visible,"Esc should close the panel"): return
	if not check(menu.get_node("%GameplaySummary").text == "Scrolling fastest, no edge scrolling, health bars always, replays not saved.","The summary should follow: %s" % menu.get_node("%GameplaySummary").text): return
	menu.queue_free()
	await process_frame

	# A match takes them as it loads, and a change made while it runs.
	root.size = Vector2i(1280,900)
	var game = load("res://scenes/maps/resource_skirmish.tscn").instantiate()
	root.add_child(game)
	await process_frame
	game.set_process(false)
	var rig: Node3D = game.get_node("CameraRig")
	var hud = game.get_node("Interface")
	var own_speed: float = rig.pan_speed
	settings.apply_preferences(game)
	var overlays: Array = game.find_children("*","Control",true,false).filter(func(node): return "always_health" in node)
	if not check(not overlays.is_empty(),"The map should have its health bar overlay"): return
	if not check(is_equal_approx(rig.pan_speed,own_speed*2.0) and not rig.edge_pan_enabled and rig.zoom_to_cursor and overlays.all(func(node): return node.always_health) and is_equal_approx(hud.tip_delay,settings.TOOLTIP_DELAYS.long),"The map should take the preferences: speed %.1f of %.1f" % [rig.pan_speed,own_speed]): return
	settings.set_preference("scroll_speed","50")
	settings.set_preference("zoom_to_cursor","off")
	settings.set_preference("health_bars","damaged")
	if not check(is_equal_approx(rig.pan_speed,own_speed*0.5) and not rig.zoom_to_cursor and not overlays.any(func(node): return node.always_health),"A change made in the match reaches it at once: speed %.1f" % rig.pan_speed): return
	settings.reset_preferences()
	if not check(is_equal_approx(rig.pan_speed,own_speed) and rig.edge_pan_enabled and is_equal_approx(hud.tip_delay,settings.TOOLTIP_DELAYS.normal),"Reset puts the map's own camera back"): return
	# The pause menu has the same panel.
	var pause = hud.get_node("PauseMenu")
	pause.open()
	pause.get_node("%Gameplay").pressed.emit()
	var in_game = pause.get_node("%PreferencesPanel")
	in_game.get_node("%EdgeScroll").button_pressed = false
	if not check(not rig.edge_pan_enabled and settings.preference("edge_scroll") == "off","Edge scrolling switched off in the pause menu stops at once"): return
	press(KEY_ESCAPE)
	press(KEY_ESCAPE)
	if not check(not pause.is_open(),"Esc twice closes the panel and the pause menu"): return
	settings.reset_preferences()
	game.queue_free()
	await process_frame
	await process_frame
	# A rig the scene (or a test) has switched off stays off: a preference only ever turns a camera feature off.
	var still = load("res://scenes/maps/resource_skirmish.tscn").instantiate()
	still.get_node("CameraRig").edge_pan_enabled = false
	root.add_child(still)
	await process_frame
	still.set_process(false)
	settings.apply_preferences(still)
	var still_rig = still.get_node("CameraRig")
	if not check(settings.preference("edge_scroll") == "on" and not still_rig.edge_pan_enabled and still_rig.zoom_to_cursor,"Edge scrolling on in the preferences should not switch on a rig its scene has off"): return
	still.queue_free()
	await process_frame
	await process_frame
	await process_frame

	# The menu's choices: kept for the next run, read back by a new menu, and never written to the player's own file
	# by a test.
	settings.remember("mode","spectate")
	settings.remember("player_faction","arthurian_knights")
	settings.remember("game_name","Kept between runs")
	file = ConfigFile.new()
	file.load(TEST_SETTINGS)
	if not check(file.get_value("menu","mode","") == "spectate" and file.get_value("menu","game_name","") == "Kept between runs","The menu's choices should be saved under [menu]"): return
	settings.remembered = {}
	settings.load_settings()
	menu = load("res://scenes/ui/main_menu.tscn").instantiate()
	root.add_child(menu)
	await process_frame
	if not check(menu.mode == "spectate" and menu.get_node("%GameName").text == "Kept between runs" and menu.faction(menu.get_node("%PlayerFaction")) == &"arthurian_knights","A new menu should open on the kept choices: %s" % menu.mode): return
	menu.queue_free()
	await process_frame
	settings.path = settings.PATH
	if not check(not settings.keeps_memory(),"A test on the player's own file keeps no menu memory"): return
	settings.path = TEST_SETTINGS
	print("PREFERENCES_TEST_PASSED: %d preferences" % settings.PREFERENCES.size())
	finish(0)
