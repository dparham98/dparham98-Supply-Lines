extends SceneTree
# Headless: rebindable hotkeys in profiles (docs/CUSTOM_HOTKEYS.md).
# - GameSettings: a rebound key is set in the Input Map, saved in its profile and read back; reserved keys, unlisted
#   actions and junk in the file are refused; alternates add a second key; the first key changed on Standard starts
#   the profile Custom; profiles are made, renamed, switched and deleted; keys saved before profiles become Custom.
# - The Hotkeys screen in the main menu: its categories (General, Camera with the camera locations, Control groups and
#   each faction's cards), a key and an alternate set by listening, a reserved key refused, clashes in red on a card
#   and among the keys that work everywhere, a default put back, profiles named, renamed and deleted, Reset and Esc.
# - A match: the new key works its tile and its alternate too, the badges and the Build header follow, two tiles shown
#   together on one key get red badges, and the pause menu opens the Hotkeys screen and the Gameplay preferences and
#   comes back on Esc, with the wheel never zooming the map behind them.
# It uses a settings file of its own, so the player's is never touched.
const TEST_SETTINGS := "user://hotkey_settings_test.cfg"
const HotkeyList = preload("res://scripts/ui/hotkey_list.gd")
const HotkeyCards = preload("res://scripts/ui/hotkey_cards.gd")
## Tile actions the screen lists as fixed keys: Esc's Back and Cancel, and the Iron Mine tile, gone while Iron Mines
## are permanent (docs/PERMANENT_IRON_MINES.md).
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
## The saved profiles as the file has them.
func saved_profiles() -> Dictionary:
	var file := ConfigFile.new()
	if file.load(TEST_SETTINGS) != OK: return {}
	return file.get_value("hotkeys","profiles",{})
func saved_profile() -> String:
	var file := ConfigFile.new()
	if file.load(TEST_SETTINGS) != OK: return ""
	return file.get_value("hotkeys","profile","")
## The index of a faction's card by name.
func card_index(faction: StringName, name: String) -> int:
	var cards: Array = HotkeyCards.CARDS[faction]
	for index in range(cards.size()):
		if cards[index].name == name: return index
	return -1
## The tile on the screen's card for `action`.
func tile_for(panel: Control, action: StringName) -> Button:
	for button in panel.tiles:
		if button.visible and button.get_meta("action",&"") == action: return button
	return null

func run() -> void:
	settings = root.get_node_or_null("GameSettings")
	if not check(settings != null,"GameSettings should be an autoload"): return
	settings.path = TEST_SETTINGS
	DirAccess.remove_absolute(ProjectSettings.globalize_path(TEST_SETTINGS))
	settings.load_settings()
	settings.apply_hotkeys()
	var names: Dictionary = HotkeyList.names()

	# The list: each action in the Input Map with a default key, and either working everywhere (listed once) or on a
	# faction's card.
	var global := HotkeyList.global_actions()
	var on_cards := {}
	for faction in HotkeyCards.CARDS:
		for card in HotkeyCards.CARDS[faction]:
			for tile in card.tiles: on_cards[tile[1]] = true
	for action in names:
		if not check(InputMap.has_action(action) and settings.default_key(action) != 0,"%s should be an Input Map action with a key" % action): return
		if not check(global.count(action) == 1 or (action not in global and on_cards.has(action)),"%s should be listed once, or be on a card" % action): return
	if not check(settings.profile == settings.STANDARD and settings.hotkeys.is_empty() and settings.hotkey(&"command_move") == KEY_M and settings.hotkey(&"build_foundry") == KEY_F,"Every key should start on its default, in Standard"): return
	for pair in [[&"camera_location_1",KEY_F5],[&"camera_location_4",KEY_F8],[&"camera_zoom_in",KEY_PAGEUP],[&"camera_zoom_out",KEY_PAGEDOWN]]:
		if not check(settings.hotkey(pair[0]) == pair[1] and on_key(pair[0],pair[1]),"%s should start on %s" % [pair[0],OS.get_keycode_string(pair[1])]): return

	# The first key changed on Standard starts the profile Custom: set, saved, read back.
	if not check(settings.set_hotkey(&"command_stop",KEY_K),"Stop should move to K"): return
	if not check(settings.profile == "Custom" and settings.profile_names() == ["Standard","Custom"],"The change should start the profile Custom: %s" % [settings.profile_names()]): return
	if not check(on_key(&"command_stop",KEY_K) and not on_key(&"command_stop",KEY_S),"The Input Map should put Stop on K, not S"): return
	if not check(saved_profile() == "Custom" and saved_profiles().get("Custom",{}).get("command_stop",[]) == ["K",""],"The new key should be saved by name in Custom: %s" % [saved_profiles()]): return
	settings.hotkeys = {}
	settings.load_settings()
	if not check(settings.profile == "Custom" and settings.hotkey(&"command_stop") == KEY_K and settings.hotkeys.size() == 1,"The key should be read back on the next run"): return
	for refused in [[&"command_move",KEY_TAB],[&"command_move",KEY_ESCAPE],[&"command_move",KEY_SHIFT],[&"command_move",KEY_F10],[&"playtest_tools",KEY_J],[&"command_stop",KEY_K],[&"no_such_action",KEY_J]]:
		if not check(not settings.set_hotkey(refused[0],refused[1]),"%s on %s should be refused" % refused): return
	if not check(settings.set_hotkey(&"command_stop",KEY_S) and settings.hotkeys.is_empty() and on_key(&"command_stop",KEY_S),"Back on its default, Stop is no longer kept"): return
	if not check(settings.profile == "Custom" and saved_profiles().get("Custom",{"x": 1}).is_empty(),"Custom stays, with nothing in it: %s" % [saved_profiles()]): return

	# Alternates: a second key for the same command, refused on the command's own key or a reserved one.
	if not check(settings.set_alternate(&"command_stop",KEY_L) and on_key(&"command_stop",KEY_L) and on_key(&"command_stop",KEY_S),"Stop should take L as well as S"): return
	if not check(saved_profiles()["Custom"].get("command_stop",[]) == ["","L"],"The alternate should be saved: %s" % [saved_profiles()]): return
	for refused in [KEY_S,KEY_TAB,KEY_L]:
		if not check(not settings.set_alternate(&"command_stop",refused),"Stop's alternate on %s should be refused" % OS.get_keycode_string(refused)): return
	if not check(settings.set_hotkey(&"command_stop",KEY_L) and settings.alternate(&"command_stop") == KEY_NONE and settings.keys_of(&"command_stop") == [KEY_L],"Its alternate taken as its key, the alternate goes"): return
	settings.set_alternate(&"command_stop",KEY_K)
	if not check(settings.reset_hotkey(&"command_stop") and not settings.changed(&"command_stop") and on_key(&"command_stop",KEY_S) and not on_key(&"command_stop",KEY_K),"Reset puts the key back and takes the alternate"): return

	# Profiles: a new one starts with the keys in use; Standard can't change, so a key set there starts Custom 2.
	settings.set_hotkey(&"command_move",KEY_Q)
	for bad in ["","Standard","standard","Custom","a[b]","quote\"d","x".repeat(settings.PROFILE_NAME_LENGTH+1)]:
		if not check(not settings.new_profile(bad),"'%s' should be refused as a profile name" % bad): return
	if not check(settings.new_profile("Ladder") and settings.profile == "Ladder" and settings.hotkey(&"command_move") == KEY_Q,"A new profile starts with the keys in use"): return
	settings.set_hotkey(&"command_move",KEY_W)
	if not check(settings.use_profile("Custom") and settings.hotkey(&"command_move") == KEY_Q and on_key(&"command_move",KEY_Q),"Each profile keeps its own keys"): return
	if not check(settings.use_profile("Standard") and settings.hotkeys.is_empty() and on_key(&"command_move",KEY_M),"Standard is every default"): return
	if not check(not settings.use_profile("Standard") and not settings.use_profile("Nobody"),"Switching to the one in use, or one there isn't, is refused"): return
	if not check(settings.set_hotkey(&"command_attack",KEY_Z) and settings.profile == "Custom 2","A key set on Standard starts Custom 2: %s" % settings.profile): return
	if not check(not settings.rename_profile("Standard","Mine") and not settings.rename_profile("Custom 2","ladder") and settings.rename_profile("Custom 2","Mine") and settings.profile == "Mine","Renaming: Standard and a taken name refused"): return
	if not check(settings.delete_profile("Mine") and settings.profile == "Standard" and on_key(&"command_attack",KEY_A) and not settings.delete_profile("Standard"),"Deleting the one in use goes back to Standard"): return
	if not check(settings.profile_names() == ["Standard","Custom","Ladder"] and saved_profiles().keys().size() == 2,"Two profiles of the player's own are left: %s" % [settings.profile_names()]): return
	settings.load_settings()
	settings.apply_hotkeys()
	if not check(settings.profile == "Standard" and settings.profiles["Ladder"].keys.get(&"command_move") == KEY_W,"The profiles are read back"): return
	settings.use_profile("Ladder")
	if not check(settings.hotkey(&"command_move") == KEY_W and on_key(&"command_move",KEY_W),"Ladder's keys are set when it is chosen"): return

	# Junk in the file is ignored: a reserved key, an unknown action, a name that isn't a key, a key at its default, an
	# alternate on the key itself, and a profile with a name that isn't valid.
	var file := ConfigFile.new()
	file.set_value("hotkeys","profile","Junk")
	file.set_value("hotkeys","profiles",{"Junk": {"command_move": ["Tab",""], "no_such_action": ["Q",""], "command_attack": ["Bogus",""], "command_gather": ["G",""], "command_fell": [KEY_J,""], "command_stop": ["K","K"], "command_repair": "U"}, "Bad [name]": {"command_move": ["Q",""]}})
	file.save(TEST_SETTINGS)
	settings.load_settings()
	if not check(settings.profile == "Junk" and settings.profile_names() == ["Standard","Junk"],"Only the valid profile should be read: %s" % [settings.profile_names()]): return
	if not check(settings.hotkeys == {&"command_fell": KEY_J, &"command_stop": KEY_K, &"command_repair": KEY_U} and settings.alternates.is_empty(),"Only the good keys should be read: %s, %s" % [settings.hotkeys,settings.alternates]): return
	# Keys saved before profiles, one line each under [input], become Custom, and the old lines go on the next save.
	file = ConfigFile.new()
	file.set_value("input","command_stop","K")
	file.set_value("input","command_move","Tab")
	file.save(TEST_SETTINGS)
	settings.load_settings()
	settings.apply_hotkeys()
	if not check(settings.profile == "Custom" and settings.hotkeys == {&"command_stop": KEY_K} and on_key(&"command_stop",KEY_K),"Keys saved before profiles should become Custom: %s %s" % [settings.profile,settings.hotkeys]): return
	settings.set_hotkey(&"command_attack",KEY_Z)
	file = ConfigFile.new()
	file.load(TEST_SETTINGS)
	if not check(not file.has_section("input") and saved_profiles()["Custom"].has("command_stop"),"The old [input] lines should move into the profile"): return
	settings.reset_hotkeys()
	settings.use_profile("Standard")
	settings.delete_profile("Custom")
	if not check(settings.profile_names() == ["Standard"] and on_key(&"command_stop",KEY_S),"Back to Standard alone"): return

	# The main menu's Hotkeys screen.
	var menu = load("res://scenes/ui/main_menu.tscn").instantiate()
	root.add_child(menu)
	await process_frame
	var panel = menu.get_node_or_null("%HotkeySettings")
	if not check(panel != null and not panel.visible and menu.get_node("%HotkeysOpen").visible,"The main menu should have a Hotkeys button and a hidden screen"): return
	if not check(menu.get_node("%HotkeysSummary").text.begins_with("Standard"),"The Options summary should name Standard: %s" % menu.get_node("%HotkeysSummary").text): return
	menu.get_node("%HotkeysOpen").pressed.emit()
	if not check(panel.visible and not menu.get_node("Center").visible,"Hotkeys… should show the screen in the menu's place"): return
	await process_frame
	# Categories: General, Camera, Control groups, then both factions with every saved card.
	var categories: Tree = panel.get_node("%Categories")
	var tops: Array[String] = []
	for item in categories.get_root().get_children(): tops.append(item.get_text(0))
	if not check(tops == ["General","Camera","Control groups","CYBORGS","ARTHURIAN KNIGHTS"],"The categories should be General, Camera, Control groups and the factions: %s" % [tops]): return
	var card_count := 0
	for faction in HotkeyCards.CARDS: card_count += HotkeyCards.CARDS[faction].size()
	if not check(panel._category_items.size() == 3+card_count,"Each card should have a category: %d of %d" % [panel._category_items.size(),3+card_count]): return
	if not check(panel.category.kind == "list" and panel.category.index == 1 and panel.get_node("%ListTitle").text == "CAMERA","The screen opens on Camera"): return
	# Camera: the locations on F5 to F8 and the zoom on Page Up and Page Down.
	var rows: Dictionary = panel._rows
	if not check(rows.size() == HotkeyList.LISTS[1].rows.size() and rows[&"camera_location_1"].get_text(1) == "F5" and rows[&"camera_location_4"].get_text(1) == "F8" and rows[&"camera_zoom_in"].get_text(1) == "PageUp","Camera should list its keys: %d rows" % rows.size()): return
	if not check(not panel.get_node("%CardBox").visible and panel.get_node("%NoCard").visible,"Camera has no command card"): return
	panel.choose(&"camera_location_1")
	if not check("Ctrl" in panel.get_node("%Default").text and panel.get_node("%PrimaryKey").text == "F5" and panel.get_node("%AlternateKey").text == "None","The details should show F5, no alternate and the Ctrl note"): return
	panel.get_node("%PrimaryKey").pressed.emit()
	if not check(panel.listening == &"camera_location_1" and rows[&"camera_location_1"].get_text(1) == "Press a key…","The key button should listen for the new key"): return
	press(KEY_TAB)
	if not check(panel.listening == &"camera_location_1" and settings.hotkey(&"camera_location_1") == KEY_F5 and "Tab" in panel.get_node("%Status").text,"Tab should be refused, and the screen go on listening"): return
	press(KEY_F9)
	if not check(panel.listening == &"" and settings.hotkey(&"camera_location_1") == KEY_F9 and rows[&"camera_location_1"].get_text(1) == "F9","F9 should become camera location 1's key"): return
	if not check(settings.profile == "Custom" and panel.get_node("%Profile").get_item_text(panel.get_node("%Profile").selected) == "Custom" and "profile of your own" in panel.get_node("%Status").text,"A key changed on Standard starts Custom, and the screen says so: %s" % panel.get_node("%Status").text): return
	if not check(rows[&"camera_location_1"].get_custom_color(1) == panel.changed_colour and not panel.get_node("%ResetCommand").disabled,"A changed key is marked"): return
	# An alternate: the second key works too.
	panel.get_node("%AlternateKey").pressed.emit()
	press(KEY_KP_1)
	if not check(settings.alternate(&"camera_location_1") == KEY_KP_1 and on_key(&"camera_location_1",KEY_KP_1) and on_key(&"camera_location_1",KEY_F9) and rows[&"camera_location_1"].get_text(2) == "Kp 1","The alternate should be Kp 1: '%s'" % rows[&"camera_location_1"].get_text(2)): return
	panel.get_node("%ClearAlternate").pressed.emit()
	if not check(settings.alternate(&"camera_location_1") == KEY_NONE and rows[&"camera_location_1"].get_text(2) == "","Clear takes the alternate away"): return
	# Two keys that work everywhere on one key clash: red rows, and a mark on their category.
	panel.choose(&"camera_overview")
	panel.listen(&"camera_overview")
	press(KEY_F9)
	if not check(panel.global_clashes.has(&"camera_overview") and panel.global_clashes[&"camera_location_1"] == [&"camera_overview"],"Overview on F9 should clash with camera location 1: %s" % [panel.global_clashes]): return
	if not check(rows[&"camera_overview"].get_custom_color(1) == panel.CONFLICT and panel.get_node("%Conflict").visible and "clashes" in panel.get_node("%Status").text,"The clash should show in red and be named"): return
	if not check(panel._category_items["list/1"].get_suffix(0).strip_edges() == "!","The Camera category should be marked"): return
	panel.reset_command(&"camera_overview")
	if not check(panel.global_clashes.is_empty() and settings.hotkey(&"camera_overview") == KEY_O and panel._category_items["list/1"].get_suffix(0) == "","Putting Overview back clears the clash"): return
	# Esc while listening stops listening and leaves the key.
	panel.listen(&"camera_pan_left")
	press(KEY_ESCAPE)
	if not check(panel.visible and panel.listening == &"" and settings.hotkey(&"camera_pan_left") == KEY_LEFT,"Esc should stop listening and leave the key"): return
	# General lists the keys no one can change, greyed.
	panel.show_category({kind = "list", index = 0})
	var fixed_rows := 0
	for item in panel.get_node("%Commands").get_root().get_children():
		if item.get_metadata(0) == &"": fixed_rows += 1
	if not check(fixed_rows == HotkeyList.FIXED.size() and panel._rows.size() == 1,"General should list its key and the fixed ones: %d fixed" % fixed_rows): return

	# A Cyborg card: the Deforester's tiles as the HUD lays them out, a tile clicked and rebound, and a clash with a
	# tile on the same card.
	var deforester := card_index(&"cyborgs","Deforester")
	if not check(deforester >= 0,"The Cyborgs should have a Deforester card"): return
	panel.show_category({kind = "card", faction = &"cyborgs", index = deforester})
	if not check(panel.get_node("%CardBox").visible and panel.get_node("%ListTitle").text == "DEFORESTER · CYBORGS","The Deforester card should show"): return
	var stop := tile_for(panel,&"command_stop")
	var move := tile_for(panel,&"command_move")
	if not check(stop != null and move != null and stop == panel.tiles[1] and stop.get_node("Key").text == "S" and move.get_node("Key").text == "M","Move and Stop should be in the first row with their keys"): return
	if not check(panel.chosen == &"command_move" and move.get_node("Chosen").visible,"The card's first command is chosen"): return
	stop.pressed.emit()
	if not check(panel.chosen == &"command_stop" and panel.listening == &"command_stop" and stop.get_node("Key").text == "…","Clicking a tile should listen for its key"): return
	press(KEY_M)
	var card_key := "card/cyborgs/%d" % deforester
	if not check(settings.hotkey(&"command_stop") == KEY_M and panel.card_clashes.get(card_key,{}).has(&"command_stop"),"Stop on M should clash with Move on the card: %s" % [panel.card_clashes.get(card_key)]): return
	if not check(stop.get_node("Key").get_theme_color("font_color") == panel.CONFLICT and move.get_node("Key").get_theme_color("font_color") == panel.CONFLICT,"Both clashing badges should be red"): return
	if not check(tile_for(panel,&"command_attack").get_node("Key").get_theme_color("font_color") == panel.pale_colour,"Other tiles stay as they are"): return
	if not check(panel._category_items[card_key].get_suffix(0).strip_edges() == "!" and panel._category_items["card/arthurian_knights/0"].get_suffix(0).strip_edges() == "!","Every card with Move and Stop is marked, the Knights' too"): return
	# Right-click on a tile puts its default back.
	var right := InputEventMouseButton.new()
	right.button_index = MOUSE_BUTTON_RIGHT
	right.pressed = true
	stop.gui_input.emit(right)
	if not check(settings.hotkey(&"command_stop") == KEY_S and not panel.card_clashes.has(card_key) and stop.get_node("Key").text == "S","Right-click should put Stop back on S"): return
	# Keys set elsewhere show at once.
	settings.set_hotkey(&"command_fell",KEY_J)
	if not check(tile_for(panel,&"command_fell").get_node("Key").text == "J" and panel.get_node("%ListNote").text.ends_with("1 changed"),"The screen should follow a key set elsewhere: %s" % panel.get_node("%ListNote").text): return
	# A Knights card has its own slot look.
	panel.show_category({kind = "card", faction = &"arthurian_knights", index = 0})
	if not check(panel.slots[0].get_theme_stylebox("panel") == panel.KNIGHTS_SLOT,"A Knights card should use the Knights' slots"): return

	# Profiles on the screen: New, a name refused, Rename and Delete.
	panel.get_node("%NewProfile").pressed.emit()
	if not check(panel.get_node("%NameRow").visible and panel.naming == "new" and panel.get_node("%ProfileName").text == "My keys","New… should offer a name"): return
	panel.get_node("%ProfileName").text = "Standard"
	panel.get_node("%NameSave").pressed.emit()
	if not check(panel.get_node("%NameRow").visible and not panel.get_node("%NameNote").text.is_empty() and settings.profile == "Custom","Standard should be refused as a name"): return
	panel.get_node("%ProfileName").text = "Tournament"
	panel.get_node("%NameSave").pressed.emit()
	if not check(not panel.get_node("%NameRow").visible and settings.profile == "Tournament" and settings.hotkey(&"command_fell") == KEY_J,"The new profile should be in use, with the keys there were"): return
	var picker: OptionButton = panel.get_node("%Profile")
	if not check(picker.item_count == 3 and picker.get_item_text(picker.selected) == "Tournament" and not panel.get_node("%RenameProfile").disabled,"The picker lists the profiles"): return
	panel.start_naming("rename")
	panel.get_node("%ProfileName").text = "Cup"
	panel.finish_naming()
	if not check(settings.profile == "Cup" and settings.profile_names() == ["Standard","Cup","Custom"],"Rename… should rename it: %s" % [settings.profile_names()]): return
	panel.start_naming("delete")
	press(KEY_ESCAPE)
	if not check(panel.visible and not panel.get_node("%NameRow").visible and settings.profile == "Cup","Esc closes the name row first"): return
	panel.start_naming("delete")
	panel.get_node("%NameSave").pressed.emit()
	if not check(settings.profile == "Standard" and picker.get_item_text(picker.selected) == "Standard" and panel.get_node("%RenameProfile").disabled and panel.get_node("%DeleteProfile").disabled,"Delete should go back to Standard, which can't be renamed or deleted"): return
	picker.select(1)
	picker.item_selected.emit(1)
	if not check(settings.profile == "Custom" and settings.hotkey(&"command_fell") == KEY_J,"Choosing Custom in the picker uses its keys"): return
	panel.get_node("%ResetProfile").pressed.emit()
	if not check(settings.hotkeys.is_empty() and settings.alternates.is_empty() and panel.get_node("%ResetProfile").disabled,"Reset all should put every key in Custom back"): return
	settings.set_hotkey(&"command_stop",KEY_K)
	press(KEY_ESCAPE)
	if not check(not panel.visible and menu.get_node("Center").visible,"Esc should close the screen back to the menu"): return
	if not check(menu.get_node("%HotkeysSummary").text == "Custom: 1 key changed from the defaults.","The summary should count the changed key: %s" % menu.get_node("%HotkeysSummary").text): return
	menu.queue_free()
	await process_frame

	# A match: the badges and header follow, the new key and its alternate work the tile, clashes are marked, and the
	# pause menu opens the Hotkeys screen and the Gameplay preferences.
	settings.reset_hotkeys()
	root.size = Vector2i(1280,900)
	var game = load("res://scenes/maps/resource_skirmish.tscn").instantiate()
	root.add_child(game)
	await process_frame
	game.set_process(false)
	var hud = game.get_node("Interface")
	hud.set_process(false)
	for node in get_nodes_in_group("units"): node.set_process(false)
	# Every tile with a key is listed, or one of the few the screen shows as fixed.
	for panel_node in hud.key_panels():
		for button in panel_node.find_children("*","Button",true,false):
			if button.shortcut == null or button.shortcut.events.is_empty(): continue
			var action: StringName = button.shortcut.events[0].action
			if not check(names.has(action) or action in UNLISTED,"%s's action %s should be on the Hotkeys screen" % [button.name,action]): return
	for id in ["GlobalBuild","Focus"]:
		var action: StringName = hud.get_node("Bottom/Body/Header/"+id).shortcut.events[0].action
		if not check(names.has(action),"The %s header's action should be listed" % id): return
	var worker = game.get_node("Entities/Units/Infantry")
	for other in get_nodes_in_group("units"): other.set_selected(other == worker)
	hud._process(0)
	var build_text: String = hud.get_node("Bottom/Body/Header/GlobalBuild").text
	if not check(hud.card.get_node("Stop/Key").text == "S" and build_text.ends_with(" · B"),"The badges and the Build header start on the defaults: %s" % build_text): return
	settings.set_hotkey(&"command_stop",KEY_K)
	settings.set_alternate(&"command_stop",KEY_L)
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
	worker.command_move(worker.global_position+Vector3(6,0,0))
	press(KEY_L)
	hud._process(0)
	if not check(worker.order == "idle","L, the alternate, should stop the unit too"): return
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
	# Switching to Standard puts the defaults in force in the match too.
	settings.use_profile("Standard")
	hud._process(0)
	if not check(hud.card.get_node("Stop/Key").text == "S" and on_key(&"command_stop",KEY_S),"Standard's keys work in the match"): return
	# The pause menu: Hotkeys… and Gameplay… open in its place, and Esc comes back to the menu, still paused.
	var pause = hud.get_node("PauseMenu")
	pause.open()
	var in_game = pause.get_node("%HotkeySettings")
	var preferences = pause.get_node("%PreferencesPanel")
	if not check(pause.get_node("%Hotkeys").visible and pause.get_node("%Gameplay").visible and not in_game.visible and not preferences.visible,"The pause menu should have Hotkeys and Gameplay buttons"): return
	# The wheel over the open menu never reaches the map's camera, which goes on taking input while paused.
	var rig: Node3D = game.get_node("CameraRig")
	var zoom: float = rig._zoom_target
	wheel_at(pause.get_node("Center/Panel").get_global_rect().get_center(),MOUSE_BUTTON_WHEEL_UP)
	# Up both times, as an up and a down zoom would cancel out.
	wheel_at(Vector2(20,20),MOUSE_BUTTON_WHEEL_UP)
	if not check(is_equal_approx(rig._zoom_target,zoom),"The wheel over the pause menu should not zoom the map: %.1f → %.1f" % [zoom,rig._zoom_target]): return
	pause.get_node("%Hotkeys").pressed.emit()
	if not check(in_game.visible and not pause.get_node("Center").visible,"Hotkeys… should show the screen in the pause menu's place"): return
	await process_frame
	wheel_at(in_game.get_node("%Commands").get_global_rect().get_center(),MOUSE_BUTTON_WHEEL_UP)
	wheel_at(in_game.get_node("%ResetProfile").get_global_rect().get_center(),MOUSE_BUTTON_WHEEL_UP)
	if not check(is_equal_approx(rig._zoom_target,zoom),"The wheel over the Hotkeys screen should not zoom the map: %.1f → %.1f" % [zoom,rig._zoom_target]): return
	in_game.show_category({kind = "card", faction = &"cyborgs", index = deforester})
	tile_for(in_game,&"command_stop").pressed.emit()
	press(KEY_J)
	if not check(settings.hotkey(&"command_stop") == KEY_J and pause.is_open(),"A key set in the pause menu should be kept, and the menu stay open"): return
	hud._process(0)
	if not check(hud.card.get_node("Stop/Key").text == "J","The HUD should follow a key set in the pause menu"): return
	press(KEY_ESCAPE)
	if not check(not in_game.visible and pause.get_node("Center").visible and pause.is_open() and paused,"Esc should close the screen back to the pause menu"): return
	pause.get_node("%Gameplay").pressed.emit()
	if not check(preferences.visible and not pause.get_node("Center").visible,"Gameplay… should show the preferences in the pause menu's place"): return
	wheel_at(preferences.get_global_rect().get_center(),MOUSE_BUTTON_WHEEL_UP)
	if not check(is_equal_approx(rig._zoom_target,zoom),"The wheel over the preferences should not zoom the map"): return
	press(KEY_ESCAPE)
	if not check(not preferences.visible and pause.get_node("Center").visible and pause.is_open(),"Esc should close the preferences back to the pause menu"): return
	press(KEY_ESCAPE)
	if not check(not pause.is_open(),"Esc again closes the pause menu"): return
	settings.reset_hotkeys()
	game.queue_free()
	await process_frame
	print("HOTKEY_SETTINGS_TEST_PASSED: %d actions, %d cards" % [names.size(),card_count])
	finish(0)
