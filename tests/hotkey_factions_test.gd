extends SceneTree
# Headless: every faction's keys can be rebound (docs/CUSTOM_HOTKEYS.md). It shows every command card of both factions
# on a live HUD, as scripts/tools/card_sweep.gd does: in a Cyborg match each unit, the Depot and its crate page, each
# building, the Build page and the Load page; in a Knights match each unit, the Keep and its balloon manifest, each
# building, the Build page and the Load page. For every tile shown with a key it checks the action is on the Hotkeys
# screen and that a new key shows on the tile's badge, then back. It works a rebound key from the keyboard for each
# faction, checks that the cards saved for the Hotkeys screen (scripts/ui/hotkey_cards.gd) are the ones the HUD shows,
# and that every action on the screen was shown on some tile or works everywhere (General, Camera, Control groups).
# It uses a settings file of its own, so the player's is never touched.
const TEST_SETTINGS := "user://hotkey_factions_test.cfg"
const HotkeyList = preload("res://scripts/ui/hotkey_list.gd")
const HotkeyCards = preload("res://scripts/ui/hotkey_cards.gd")
const CardSweep = preload("res://scripts/tools/card_sweep.gd")
## Tile actions the screen shows as fixed keys (docs/CUSTOM_HOTKEYS.md).
const UNLISTED := [&"build_back",&"build_mine"]
## The header buttons, swept on their own.
const HEADER := {&"command_global_build": "GlobalBuild", &"camera_focus_selection": "Focus"}
var settings: Node
var sweep: CardSweep
var names: Dictionary
## Action → where it was shown, for the summary.
var seen := {}
## What failed, if anything: the sweep stops at the first.
var failed := ""
func _initialize() -> void: call_deferred("run")
func finish(code: int) -> void:
	if sweep != null: sweep.finish()
	if settings != null:
		settings.path = settings.PATH
		settings.load_settings()
		settings.apply_hotkeys()
	DirAccess.remove_absolute(ProjectSettings.globalize_path(TEST_SETTINGS))
	quit(code)
func check(value: bool, message: String) -> bool:
	if value: return true
	if failed.is_empty(): failed = message
	return false
func press(keycode: int) -> void:
	for pressed in [true,false]:
		var event := InputEventKey.new()
		event.physical_keycode = keycode
		event.keycode = keycode
		event.pressed = pressed
		root.push_input(event)
	sweep.hud._process(0)

## Each card as it shows: its keyed tiles and the header, and on the last Cyborg card a rebound key worked.
func visit(faction: StringName, label: String) -> bool:
	if not sweep_tiles(label,not (label.ends_with("farm") or label.ends_with("house"))): return false
	if not sweep_header(label): return false
	# The last card on First Contact: a rebound key works a Cyborg tile, Depot truck on J.
	if label == "Cyborgs Build page (First Contact)":
		var depot: Node3D = sweep.game.depot
		sweep.hud.close_build()
		sweep.show([],depot)
		var before: int = depot.queue if "queue" in depot else -1
		settings.set_hotkey(&"produce_depot_truck",KEY_J)
		press(KEY_D)
		var after_d: int = depot.queue if "queue" in depot else -1
		press(KEY_J)
		var after_j: int = depot.queue if "queue" in depot else -1
		settings.reset_hotkeys()
		if not check(before >= 0 and after_d == before and after_j == before+1,"On the Depot, J should queue a Depot truck and D no longer: %d, %d, %d" % [before,after_d,after_j]): return false
	return true

## Every tile shown with a key: its action is listed, and a new key shows on its badge, then the default again.
## A card with no keyed tiles at all (a Farm's, a House's) passes `need` false.
func sweep_tiles(label: String, need := true) -> bool:
	var hud: CanvasLayer = sweep.hud
	hud._process(0)
	var count := 0
	for panel in hud.key_panels():
		if not panel.is_visible_in_tree(): continue
		for button in panel.find_children("*","Button",true,false):
			if not button.is_visible_in_tree() or button.shortcut == null or button.shortcut.events.is_empty(): continue
			var action: StringName = button.shortcut.events[0].action
			if action in UNLISTED: continue
			if not check(names.has(action),"%s: %s's action %s should be on the Hotkeys screen" % [label,button.name,action]): return false
			if not seen.has(action): seen[action] = []
			seen[action].append("%s %s" % [label,button.name])
			count += 1
			var badge: Label = button.get_node_or_null("Key")
			var default_text: String = settings.key_name(settings.hotkey(action))
			if not check(settings.set_hotkey(action,KEY_F2),"%s: %s should take F2" % [label,action]): return false
			if not check(badge == null or badge.text == "F2","%s: %s's badge should show F2: '%s'" % [label,button.name,badge.text if badge != null else ""]): return false
			settings.reset_hotkey(action)
			if not check(badge == null or badge.text == default_text,"%s: %s's badge should be back on %s" % [label,button.name,default_text]): return false
	if not check(count > 0 or not need,"%s should show some keyed tiles" % label): return false
	return true

func sweep_header(label: String) -> bool:
	for action in HEADER:
		var header: Button = sweep.hud.get_node("Bottom/Body/Header/"+HEADER[action])
		if not header.is_visible_in_tree(): continue
		settings.set_hotkey(action,KEY_F2)
		if not check(header.text.ends_with(" · F2"),"%s: the %s header should show F2: %s" % [label,HEADER[action],header.text]): return false
		settings.reset_hotkey(action)
		if not seen.has(action): seen[action] = []
		seen[action].append(label+" header")
	return true

## The cards the HUD showed against the ones saved for the Hotkeys screen.
func compare_cards() -> bool:
	var hint := " (run scripts/tools/build_hotkey_cards.gd to save the cards again)"
	for faction in sweep.cards:
		var live: Array = sweep.cards[faction]
		var saved: Array = HotkeyCards.CARDS.get(faction,[])
		var live_names: Array = live.map(func(card): return card.name)
		var saved_names: Array = saved.map(func(card): return card.name)
		if not check(live_names == saved_names,"%s's cards should be the ones saved: %s, saved %s%s" % [faction,live_names,saved_names,hint]): return false
		for index in range(live.size()):
			for key in ["group","icon","tiles"]:
				if not check(live[index][key] == saved[index][key],"%s %s: its %s should be as saved: %s, saved %s%s" % [faction,live[index].name,key,live[index][key],saved[index][key],hint]): return false
	return true

func run() -> void:
	settings = root.get_node_or_null("GameSettings")
	if not check(settings != null,"GameSettings should be an autoload"):
		push_error(failed)
		quit(1)
		return
	settings.path = TEST_SETTINGS
	DirAccess.remove_absolute(ProjectSettings.globalize_path(TEST_SETTINGS))
	settings.load_settings()
	settings.apply_hotkeys()
	names = HotkeyList.names()
	root.size = Vector2i(1600,900)
	sweep = CardSweep.new(self)
	sweep.visit = visit
	var done: bool = await sweep.run()
	if not done:
		push_error(failed if not failed.is_empty() else "Every card should show: a building found no room")
		finish(1)
		return
	# The Knights map is still up: a rebound key works a Knights tile, Move on J for a Forester Maiden.
	sweep.show([sweep.game.get_node("Entities/Units/ForesterMaiden1")])
	settings.set_hotkey(&"command_move",KEY_J)
	press(KEY_M)
	var after_m: String = sweep.game.pending_unit_command
	press(KEY_J)
	var after_j: String = sweep.game.pending_unit_command
	sweep.game.pending_unit_command = ""
	settings.reset_hotkeys()
	if not check(after_m != "move" and after_j == "move","A Forester Maiden's Move should be on J, not M: '%s', '%s'" % [after_m,after_j]) or not compare_cards():
		push_error(failed)
		finish(1)
		return
	# Between the two factions every listed action was shown on a tile, or works everywhere.
	var global := HotkeyList.global_actions()
	var never: Array = []
	for action in names:
		if not seen.has(action) and not action in global: never.append(action)
	print("Shown: %d of %d listed actions; %d work everywhere; never shown: %s" % [seen.size(),names.size(),global.size(),never])
	if not check(never.is_empty(),"Every listed action should be shown on some tile in one faction's match: %s" % [never]):
		push_error(failed)
		finish(1)
		return
	var count := 0
	for faction in sweep.cards: count += sweep.cards[faction].size()
	print("HOTKEY_FACTIONS_TEST_PASSED: %d cards as saved" % count)
	finish(0)
