extends Node
## The player's settings, kept between runs in `user://settings.cfg` (docs/SETTINGS.md), as the `GameSettings`
## autoload. The main menu's Graphics settings panel sets the graphics ones, and MatchSetup applies them to each map it
## loads from the menu. A map run straight from the editor or a test keeps the picture it was saved with. The volumes
## are set from the main menu and the pause menu, and take effect at once, everywhere. So are the hotkeys
## (docs/CUSTOM_HOTKEYS.md): a key the player rebinds replaces its action's key in the Input Map, so every tile and
## camera control reading that action follows. The keys are kept in named profiles, as in StarCraft II: Standard is
## the defaults and can't change, so the first key rebound on it starts a profile of the player's own. The gameplay
## preferences (camera speed, edge scrolling, health bars, replays: docs/SETTINGS.md, Gameplay) and the choices the
## main menu last made are kept here too, and the colour of the menu's look (docs/MENU_LOOK.md).
const PATH := "user://settings.cfg"
const HotkeyList = preload("res://scripts/ui/hotkey_list.gd")
## Sent when a key is rebound or put back, or another profile is chosen, for the HUD's key badges and the Hotkeys
## screen.
signal hotkeys_changed
## Sent when a gameplay preference changes.
signal preferences_changed
## The menu's colour changed (menu_colour).
signal menu_colour_changed
## The profile of default keys, which can't be changed or deleted.
const STANDARD := "Standard"
## The name a profile started by rebinding a key on Standard takes (then "Custom 2" and so on).
const CUSTOM := "Custom"
const PROFILE_NAME_LENGTH := 24
## Gameplay preferences (docs/SETTINGS.md, Gameplay), each with its levels in the order the panel lists them, the first
## the default:
## - scroll_speed: per cent of the map's own camera speed, for the arrow keys and the window's edge alike.
## - edge_scroll: the cursor at the window's edge pans the camera.
## - confine_cursor: the cursor can't leave the window while it has focus.
## - zoom_to_cursor: the wheel zooms toward the cursor, else toward the middle of the view.
## - health_bars: shown on damaged, selected and hovered things, or always on every unit and building.
## - tooltip_delay: how long the pointer rests on a tile before its hint shows.
## - save_replays: each match played from the menu is saved for the Replays screen (docs/REPLAYS.md).
const PREFERENCES := {
	"scroll_speed": ["100","50","75","125","150","200"],
	"edge_scroll": ["on","off"],
	"confine_cursor": ["on","off"],
	"zoom_to_cursor": ["on","off"],
	"health_bars": ["damaged","always"],
	"tooltip_delay": ["normal","short","long","off"],
	"save_replays": ["on","off"],
}
## Seconds a hint waits for each tooltip_delay level (the HUD's own is 0.25 s).
const TOOLTIP_DELAYS := {"short": 0.08, "normal": 0.25, "long": 0.7, "off": INF}
## The camera rig's switches each on/off preference sets: rig property → preference.
const CAMERA_TOGGLES := {"edge_pan_enabled": "edge_scroll", "zoom_to_cursor": "zoom_to_cursor", "confine_cursor": "confine_cursor"}
## Shadow quality, best first. Only the Sun casts shadows (scenes/maps/lighting.tscn). Each level sets:
## - **High:** the Sun as saved: four cascades, a 4096 px shadow map, soft edges.
## - **Medium:** two cascades, the same map and edges.
## - **Low:** two cascades on a 2048 px map (a quarter of the memory), with hard edges. On an RTX 5070 Ti it costs
##   about what Medium does; the smaller map and plainer edges are for weaker cards (docs/SETTINGS.md). One cascade
##   was tried: its coarse map lost the mountains' shadows to the Sun's normal bias, and cost no less.
## - **Off:** no sun shadows.
const SHADOW_LEVELS: Array[String] = ["high","medium","low","off"]
const SHADOW_NAMES := {"high": "High", "medium": "Medium", "low": "Low", "off": "Off"}
const LOW_SHADOW_MAP := 2048
## Every graphics choice: its levels in the order the menu lists them, the first being the default, which is the
## picture the maps were saved with. The menu's lists are saved in the scene in the same order.
## - antialiasing: smoothing of the edges of models. MSAA is the cleanest and costs the most; FXAA is nearly free
##   and softens the whole picture a little.
## - render_scale: per cent of the window's pixels the 3D scene is drawn at, then stretched. The HUD stays sharp.
## - ambient_occlusion: the soft shade where units and buildings meet the ground.
## - glow: the bloom on muzzle flashes, lamps and other bright lights.
## - scenery_motion: the wind in the trees and the drifting cloud shadows (Two Lakes).
## - ground_marks: scorch, tread lines and packed earth left by play (docs/GROUND_MARKS.md).
## - vsync: frames kept in step with the monitor.
## - model_detail: how far off a model drops to Godot's simpler versions of it (meshes/generate_lods). Ultra keeps every
##   model whole at any distance; Low simplifies soonest. See MODEL_LOD_THRESHOLD and docs/SETTINGS.md.
const CHOICES := {
	"shadow_quality": ["high","medium","low","off"],
	"antialiasing": ["off","fxaa","msaa2","msaa4"],
	"render_scale": ["100","85","70","50"],
	"ambient_occlusion": ["on","off"],
	"glow": ["on","off"],
	"scenery_motion": ["on","off"],
	"ground_marks": ["on","off"],
	"vsync": ["on","off"],
	"model_detail": ["ultra","high","medium","low"],
}
## A choice whose default isn't its first level: the menu lists Model detail best first, and High is the default.
const DEFAULT_CHOICES := {"model_detail": "high"}
## The viewport's mesh_lod_threshold for each Model detail level: how many pixels of error a simpler version may show
## before the full one is drawn. Godot's own default is 1; 0 never simplifies.
const MODEL_LOD_THRESHOLD := {"ultra": 0.0, "high": 1.0, "medium": 2.0, "low": 4.0}
## Presets, best first. High is every default. A set of choices that matches none of them is shown as Custom.
const PRESETS: Array[String] = ["best","high","medium","low"]
const PRESET_CHOICES := {
	"best": {"antialiasing": "msaa4", "model_detail": "ultra"},
	"high": {},
	"medium": {"shadow_quality": "medium", "render_scale": "85", "model_detail": "medium"},
	"low": {"shadow_quality": "low", "render_scale": "70", "ambient_occlusion": "off", "glow": "off", "scenery_motion": "off",
		"model_detail": "low"},
}
## Volumes (docs/SETTINGS.md, Audio): per cent of full volume for each audio bus (default_bus_layout.tres), 0 to 100 in
## steps of VOLUME_STEP, all 100 by default. Music is the faction themes, Voice the narrator. A bus takes the square of
## its share, so the slider's middle sounds about half as loud rather than barely quieter (50% is -12 dB); 0 mutes it.
const VOLUME_BUSES: Array[String] = ["Master","Music","Voice"]
## The colours the menu's look comes in (docs/MENU_LOOK.md), the default first: each is a folder of
## assets/ui/menu_look/ with the look's styles in that colour.
const MENU_COLOURS: Array[String] = ["teal","red","gold"]
const MENU_COLOUR_NAMES := {"teal": "Teal", "red": "Cyborg red", "gold": "Gold"}
const VOLUME_STEP := 5
var values := {}
var volumes := {}
## The profile in use, and the player's own profiles by name: {keys, alternates} each, as `hotkeys` and `alternates`.
var profile := STANDARD
var profiles := {}
## The keys rebound in the profile in use: Input Map action → physical keycode. An action on its default isn't kept.
## Standard's is always empty.
var hotkeys := {}
## Each action's second key in the profile in use, as StarCraft II's Alternate: action → physical keycode. None by
## default.
var alternates := {}
## The gameplay preferences set off their default: name → level.
var preferences := {}
## The main menu's last choices (its faction, opponent and mode, the ladder's faction, the lobby), kept between runs.
var remembered := {}
## The menu's colour (MENU_COLOURS), kept in settings.cfg's [interface] section.
var menu_colour := MENU_COLOURS[0]
## The map preferences were last set on, so a change made in its pause menu reaches it at once.
var _preference_scene: WeakRef = null
## The shadow level, kept as its own variable for the code that reads it by name.
var shadow_quality: String:
	get: return choice("shadow_quality")
	set(level): if level in SHADOW_LEVELS: values["shadow_quality"] = level
## Where the settings are kept. The tests point it at a file of their own, so they never change the player's.
var path := PATH

func _ready() -> void:
	load_settings()
	apply_volumes()
	# A test runs as a script of its own (`-s`) and keeps the project's keys, whatever the player has rebound.
	if Engine.get_main_loop().get_script() == null: apply_hotkeys()

func choice(key: String) -> String:
	return values.get(key,default_choice(key))

## The level a choice has until the player changes it: its first, unless DEFAULT_CHOICES says otherwise.
func default_choice(key: String) -> String:
	return DEFAULT_CHOICES.get(key,CHOICES[key][0])

func load_settings() -> void:
	values = {}
	volumes = {}
	profiles = {}
	preferences = {}
	remembered = {}
	menu_colour = MENU_COLOURS[0]
	var file := ConfigFile.new()
	if file.load(path) != OK:
		_use(STANDARD)
		return
	for key in CHOICES:
		var value := str(file.get_value("graphics",key,default_choice(key)))
		if value in CHOICES[key]: values[key] = value
	for bus in VOLUME_BUSES:
		var level = file.get_value("audio",bus.to_lower(),100)
		if level is int or level is float: volumes[bus] = snap_volume(level)
	var saved = file.get_value("hotkeys","profiles",{})
	if saved is Dictionary:
		for name in saved:
			if not valid_profile_name(str(name)) or not saved[name] is Dictionary: continue
			profiles[str(name)] = _read_profile(saved[name])
	# Keys saved before there were profiles, one line each under [input], become the profile Custom.
	if file.has_section("input") and not file.has_section("hotkeys"):
		var keys := {}
		for action in file.get_section_keys("input"): keys[action] = file.get_value("input",action)
		profiles[CUSTOM] = _read_profile(keys)
		_use(CUSTOM)
	else: _use(str(file.get_value("hotkeys","profile",STANDARD)))
	for key in PREFERENCES:
		var level := str(file.get_value("gameplay",key,PREFERENCES[key][0]))
		if level in PREFERENCES[key] and level != PREFERENCES[key][0]: preferences[key] = level
	if file.has_section("menu") and keeps_memory():
		for key in file.get_section_keys("menu"): remembered[key] = file.get_value("menu",key)
	var colour := str(file.get_value("interface","menu_colour",MENU_COLOURS[0]))
	if colour in MENU_COLOURS: menu_colour = colour

## One profile as saved: action → [key, alternate], each a key's name, its number, or empty for the default key and no
## alternate. A plain name or number is the key alone (the [input] lines of older settings). Unlisted actions, keys the
## game keeps, names that aren't keys and a key on its default are left out.
func _read_profile(saved: Dictionary) -> Dictionary:
	var keys := {}
	var seconds := {}
	for name in saved:
		var action := StringName(name)
		if not HotkeyList.NAMES.has(action) or default_key(action) == 0: continue
		var pair = saved[name]
		if not pair is Array: pair = [pair,""]
		if pair.size() < 2: pair = [pair[0] if pair.size() > 0 else "",""]
		var key := _read_key(pair[0])
		var second := _read_key(pair[1])
		if bindable(key) and key != default_key(action): keys[action] = key
		var first: int = keys.get(action,default_key(action))
		if bindable(second) and second != first: seconds[action] = second
	return {keys = keys, alternates = seconds}

static func _read_key(saved) -> int:
	if saved is String: return OS.find_keycode_from_string(saved) if not saved.is_empty() else KEY_NONE
	if saved is int: return saved
	return KEY_NONE

## A key as saved: by name ("F", "Space"), or by number for a key whose name doesn't read back.
static func _saved_key(key: int):
	if key == KEY_NONE: return ""
	return key_name(key) if OS.find_keycode_from_string(key_name(key)) == key else key

func save_settings() -> void:
	var file := ConfigFile.new()
	file.load(path)
	for key in CHOICES: file.set_value("graphics",key,choice(key))
	for bus in VOLUME_BUSES: file.set_value("audio",bus.to_lower(),volume(bus))
	# The keys before profiles, now kept in the profile Custom.
	if file.has_section("input"): file.erase_section("input")
	var saved := {}
	for name in profiles:
		var entry := {}
		var own: Dictionary = profiles[name]
		for action in own.keys: entry[str(action)] = [_saved_key(own.keys[action]),""]
		for action in own.alternates:
			if not entry.has(str(action)): entry[str(action)] = ["",""]
			entry[str(action)][1] = _saved_key(own.alternates[action])
		saved[name] = entry
	file.set_value("hotkeys","profile",profile)
	file.set_value("hotkeys","profiles",saved)
	if file.has_section("gameplay"): file.erase_section("gameplay")
	for key in preferences: file.set_value("gameplay",key,preferences[key])
	file.set_value("interface","menu_colour",menu_colour)
	# A test on the player's own file leaves their menu choices as they were (keeps_memory).
	if keeps_memory():
		if file.has_section("menu"): file.erase_section("menu")
		for key in remembered: file.set_value("menu",key,remembered[key])
	file.save(path)

## The key project.godot gives `action`: the physical keycode of its first key, 0 for an action without one.
static func default_key(action: StringName) -> int:
	var saved = ProjectSettings.get_setting("input/"+str(action))
	if saved is Dictionary:
		for event in saved.get("events",[]):
			if event is InputEventKey: return event.physical_keycode if event.physical_keycode != 0 else event.keycode
	return 0

## Whether a key can be given to an action: any key but the ones the game reads itself (HotkeyList.RESERVED).
static func bindable(key: int) -> bool:
	return key != KEY_NONE and key != KEY_UNKNOWN and not HotkeyList.RESERVED.has(key)

## A key's name as the HUD's badges show it.
static func key_name(key: int) -> String:
	return OS.get_keycode_string(key)

## The key `action` is on: the player's, else its default.
func hotkey(action: StringName) -> int:
	return hotkeys.get(action,default_key(action))

## The second key `action` is on in this profile, or KEY_NONE.
func alternate(action: StringName) -> int:
	return alternates.get(action,KEY_NONE)

## The keys `action` is on: its key, then its alternate if it has one.
func keys_of(action: StringName) -> Array[int]:
	var keys: Array[int] = [hotkey(action)]
	if alternate(action) != KEY_NONE: keys.append(alternate(action))
	return keys

## Whether `action` is on any key other than its default: rebound, or given an alternate.
func changed(action: StringName) -> bool:
	return hotkeys.has(action) or alternates.has(action)

## Puts `action` on `key` (a physical keycode), sets it in the Input Map and saves it. On Standard, a profile of the
## player's own is started first (`editable_profile`). False for an action the Hotkeys screen doesn't list, a key the
## game keeps (HotkeyList.RESERVED), or the key it is on already. Its alternate, if it was `key`, goes.
func set_hotkey(action: StringName, key: int) -> bool:
	if not HotkeyList.NAMES.has(action) or default_key(action) == 0 or not bindable(key) or key == hotkey(action): return false
	editable_profile()
	if key == default_key(action): hotkeys.erase(action)
	else: hotkeys[action] = key
	if alternate(action) == key: alternates.erase(action)
	_changed_keys(action)
	return true

## Gives `action` a second key, or none (KEY_NONE). False for an action not listed, a key the game keeps, the action's
## own key, or the alternate it has already.
func set_alternate(action: StringName, key: int) -> bool:
	if not HotkeyList.NAMES.has(action) or default_key(action) == 0 or key == alternate(action): return false
	if key != KEY_NONE and (not bindable(key) or key == hotkey(action)): return false
	editable_profile()
	if key == KEY_NONE: alternates.erase(action)
	else: alternates[action] = key
	_changed_keys(action)
	return true

func _changed_keys(action: StringName) -> void:
	_apply_hotkey(action)
	save_settings()
	hotkeys_changed.emit()

## Puts `action` back on its default key, with no alternate. False when it is there already.
func reset_hotkey(action: StringName) -> bool:
	if not changed(action): return false
	hotkeys.erase(action)
	alternates.erase(action)
	_changed_keys(action)
	return true

## Puts every key of the profile in use back on its default, with no alternates, and saves.
func reset_hotkeys() -> void:
	if hotkeys.is_empty() and alternates.is_empty(): return
	hotkeys.clear()
	alternates.clear()
	apply_hotkeys()
	save_settings()
	hotkeys_changed.emit()

## The profiles to choose from: Standard, then the player's own by name.
func profile_names() -> Array[String]:
	var names: Array[String] = []
	for name in profiles: names.append(name)
	names.sort_custom(func(a,b): return a.naturalnocasecmp_to(b) < 0)
	names.push_front(STANDARD)
	return names

## Whether `name` can name a new profile: 1 to PROFILE_NAME_LENGTH characters with no brackets, quotes or line breaks,
## and not Standard.
static func valid_profile_name(name: String) -> bool:
	if name != name.strip_edges() or name.is_empty() or name.length() > PROFILE_NAME_LENGTH: return false
	if name.to_lower() == STANDARD.to_lower(): return false
	for bad in ["[","]","\"","\n","\r","\t","=","\\"]:
		if bad in name: return false
	return true

## Whether a profile is already called `name`, letter case aside.
func has_profile(name: String) -> bool:
	for own in profile_names():
		if own.to_lower() == name.to_lower(): return true
	return false

## A free name from `base`: `base` itself, else `base` 2, `base` 3 and on.
func free_profile_name(base := CUSTOM) -> String:
	if not has_profile(base): return base
	var number := 2
	while has_profile("%s %d" % [base,number]): number += 1
	return "%s %d" % [base,number]

## Switches to the profile `name`, sets its keys and saves. False for a profile there isn't, or the one in use.
func use_profile(name: String) -> bool:
	if name == profile or not (name == STANDARD or profiles.has(name)): return false
	_use(name)
	apply_hotkeys()
	save_settings()
	hotkeys_changed.emit()
	return true

func _use(name: String) -> void:
	if name != STANDARD and not profiles.has(name): name = STANDARD
	profile = name
	# Standard's are fresh and empty each time, so nothing can change it.
	var own: Dictionary = profiles.get(name,{keys = {}, alternates = {}})
	hotkeys = own.keys
	alternates = own.alternates

## Starts a profile called `name` with the keys of the one in use, and switches to it. False for a name that isn't
## valid or is taken.
func new_profile(name: String) -> bool:
	name = name.strip_edges()
	if not valid_profile_name(name) or has_profile(name): return false
	profiles[name] = {keys = hotkeys.duplicate(), alternates = alternates.duplicate()}
	_use(name)
	save_settings()
	hotkeys_changed.emit()
	return true

## Renames the player's profile `old`. False for Standard, a profile there isn't, or a name not valid or taken by
## another.
func rename_profile(old: String, name: String) -> bool:
	name = name.strip_edges()
	if not profiles.has(old) or not valid_profile_name(name): return false
	if name == old: return false
	if has_profile(name) and name.to_lower() != old.to_lower(): return false
	profiles[name] = profiles[old]
	profiles.erase(old)
	if profile == old: profile = name
	save_settings()
	hotkeys_changed.emit()
	return true

## Deletes the player's profile `name`; in use, Standard takes its place. False for Standard or one there isn't.
func delete_profile(name: String) -> bool:
	if not profiles.has(name): return false
	profiles.erase(name)
	if profile == name:
		_use(STANDARD)
		apply_hotkeys()
	save_settings()
	hotkeys_changed.emit()
	return true

## The profile keys can be changed in: the one in use, or on Standard a new one (CUSTOM, numbered if taken) with the
## default keys, switched to and returned.
func editable_profile() -> String:
	if profile != STANDARD: return profile
	var name := free_profile_name()
	profiles[name] = {keys = {}, alternates = {}}
	_use(name)
	return name

## Sets every listed action's keys in the Input Map: the player's, else the default.
func apply_hotkeys() -> void:
	for action in HotkeyList.NAMES: _apply_hotkey(action)

## Puts the action's key events on its keys: the first key event stays as the pattern for the others (its device), and
## mouse events are left as they are.
func _apply_hotkey(action: StringName) -> void:
	if not InputMap.has_action(action): return
	var wanted := keys_of(action)
	var pattern: InputEventKey = null
	var now: Array[int] = []
	for event in InputMap.action_get_events(action):
		if not event is InputEventKey: continue
		if pattern == null: pattern = event
		now.append(event.physical_keycode if event.physical_keycode != KEY_NONE else event.keycode)
	if pattern == null or now == wanted: return
	pattern = pattern.duplicate()
	for event in InputMap.action_get_events(action):
		if event is InputEventKey: InputMap.action_erase_event(action,event)
	for key in wanted:
		var moved: InputEventKey = pattern.duplicate()
		moved.physical_keycode = key
		moved.keycode = KEY_NONE
		moved.key_label = KEY_NONE
		moved.unicode = 0
		InputMap.action_add_event(action,moved)

## A gameplay preference's level (PREFERENCES).
func preference(key: String) -> String:
	return preferences.get(key,PREFERENCES[key][0])

## Sets a gameplay preference and saves it; the map it was last set on takes it at once. False for a level it doesn't
## have, or the one set already.
func set_preference(key: String, level: String) -> bool:
	if not PREFERENCES.has(key) or not level in PREFERENCES[key] or level == preference(key): return false
	if level == PREFERENCES[key][0]: preferences.erase(key)
	else: preferences[key] = level
	save_settings()
	var scene: Node = _preference_scene.get_ref() if _preference_scene != null else null
	if is_instance_valid(scene) and scene.is_inside_tree(): apply_preferences(scene)
	preferences_changed.emit()
	return true

## Puts every gameplay preference back on its default.
func reset_preferences() -> void:
	if preferences.is_empty(): return
	for key in preferences.keys(): set_preference(key,PREFERENCES[key][0])

## Sets the gameplay preferences on a map that has just loaded from the menu: the camera rig's speed, edge scrolling,
## cursor and zoom, the map's health bars and the HUD's hint delay. A map's own speed is kept as `saved_pan_speed`
## meta, so the percentage is always of it.
func apply_preferences(scene: Node) -> void:
	_preference_scene = weakref(scene)
	var rig := scene.get_node_or_null("CameraRig")
	if rig != null and "pan_speed" in rig:
		if not rig.has_meta("saved_pan_speed"): rig.set_meta("saved_pan_speed",rig.pan_speed)
		rig.pan_speed = float(rig.get_meta("saved_pan_speed"))*float(preference("scroll_speed"))/100.0
		# A preference can turn a camera feature off, never on where the rig itself has it off (a scene or a test).
		for flag in CAMERA_TOGGLES:
			if not rig.has_meta("saved_"+flag): rig.set_meta("saved_"+flag,rig.get(flag))
			rig.set(flag,bool(rig.get_meta("saved_"+flag)) and preference(CAMERA_TOGGLES[flag]) == "on")
		if rig.has_method("update_cursor_confinement"): rig.update_cursor_confinement()
	var hud := scene.get_node_or_null("Interface")
	if hud != null and "tip_delay" in hud: hud.tip_delay = TOOLTIP_DELAYS[preference("tooltip_delay")]
	for overlay in scene.find_children("*","Control",true,false):
		if "always_health" in overlay: overlay.always_health = preference("health_bars") == "always"

## Sets the menu's colour (MENU_COLOURS) and saves it. The menu and the loading screen take it at once
## (MenuLook.recolour). False for a colour there isn't, or the one set already.
func set_menu_colour(colour: String) -> bool:
	if not colour in MENU_COLOURS or colour == menu_colour: return false
	menu_colour = colour
	save_settings()
	menu_colour_changed.emit()
	return true

## Keeps one of the main menu's choices for the next run, and saves.
func remember(key: String, value) -> void:
	if remembered.get(key) == value: return
	remembered[key] = value
	if keeps_memory(): save_settings()
## Whether the menu's choices are read from and kept in the file. A test runs as a script of its own (`-s`): unless it
## points `path` at a file of its own, it starts from the defaults and leaves the player's choices alone.
func keeps_memory() -> bool:
	return Engine.get_main_loop().get_script() == null or path != PATH

## The volume of `bus`, per cent.
func volume(bus: String) -> int:
	return volumes.get(bus,100)

static func snap_volume(level: float) -> int:
	return clampi(snappedi(roundi(level),VOLUME_STEP),0,100)

## Sets the volume of `bus` (per cent, snapped to the step), hears it at once and saves it. False for a bus it doesn't
## have or the volume it has already.
func set_volume(bus: String, level: float) -> bool:
	if not bus in VOLUME_BUSES or snap_volume(level) == volume(bus): return false
	volumes[bus] = snap_volume(level)
	apply_volumes()
	save_settings()
	return true

## The decibels a bus is set to for `level` per cent.
static func volume_db(level: int) -> float:
	return linear_to_db(pow(level/100.0,2.0)) if level > 0 else -80.0

## Sets every volume on its audio bus.
func apply_volumes() -> void:
	for bus in VOLUME_BUSES:
		var index := AudioServer.get_bus_index(bus)
		if index < 0: continue
		AudioServer.set_bus_volume_db(index,volume_db(volume(bus)))
		AudioServer.set_bus_mute(index,volume(bus) <= 0)

## Sets one choice and saves it. False when it isn't a level of that choice, or is the level already set.
func set_choice(key: String, value: String) -> bool:
	if not CHOICES.has(key) or not value in CHOICES[key] or value == choice(key): return false
	values[key] = value
	save_settings()
	return true

func set_shadow_quality(level: String) -> void:
	set_choice("shadow_quality",level)

## The preset the present choices match, or "custom".
func preset() -> String:
	for name in PRESETS:
		var matches := true
		for key in CHOICES:
			# Vertical sync and the marks are the player's taste, not quality: no preset changes them.
			if key == "vsync" or key == "ground_marks": continue
			if choice(key) != PRESET_CHOICES[name].get(key,default_choice(key)): matches = false
		if matches: return name
	return "custom"

## Sets every choice a preset covers, and saves. Vertical sync and ground marks are left as the player has them.
func set_preset(name: String) -> void:
	if not PRESET_CHOICES.has(name): return
	for key in CHOICES:
		if key == "vsync" or key == "ground_marks": continue
		values[key] = PRESET_CHOICES[name].get(key,default_choice(key))
	save_settings()

## Sets every graphics choice and gameplay preference on a map that has just been loaded.
func apply(scene: Node) -> void:
	apply_preferences(scene)
	apply_shadows(scene)
	apply_view(scene.get_viewport())
	apply_environment(scene)
	apply_scenery(scene)
	if DisplayServer.get_name() != "headless":
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_ENABLED if choice("vsync") == "on" else DisplayServer.VSYNC_DISABLED)

## Edge smoothing, render scale and model detail, on the viewport the map is drawn in.
func apply_view(view: Viewport) -> void:
	if view == null: return
	var smoothing := choice("antialiasing")
	view.msaa_3d = Viewport.MSAA_4X if smoothing == "msaa4" else Viewport.MSAA_2X if smoothing == "msaa2" else Viewport.MSAA_DISABLED
	view.screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA if smoothing == "fxaa" else Viewport.SCREEN_SPACE_AA_DISABLED
	view.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
	view.scaling_3d_scale = float(choice("render_scale"))/100.0
	view.mesh_lod_threshold = MODEL_LOD_THRESHOLD[choice("model_detail")]

## Ambient occlusion and glow, on the map's sky. On puts back what the map saved, kept on the environment as
## `saved_effects` meta, so a map lit without one never gains it.
func apply_environment(scene: Node) -> void:
	for node in scene.find_children("*","WorldEnvironment",true,false):
		var sky := (node as WorldEnvironment).environment
		if sky == null: continue
		if not sky.has_meta("saved_effects"): sky.set_meta("saved_effects",{"ssao": sky.ssao_enabled, "glow": sky.glow_enabled})
		var saved: Dictionary = sky.get_meta("saved_effects")
		sky.ssao_enabled = saved.ssao and choice("ambient_occlusion") == "on"
		sky.glow_enabled = saved.glow and choice("glow") == "on"

## The scenery's motion and the marks play leaves, on the maps that have them.
func apply_scenery(scene: Node) -> void:
	var moving := choice("scenery_motion") == "on"
	var clouds := scene.find_child("CloudShadows",true,false) as Node3D
	if clouds != null: clouds.visible = moving
	var terrain := scene.get_node_or_null("Terrain")
	if terrain != null and terrain.has_method("set_wind"): terrain.set_wind(moving)
	var marks := get_tree().get_first_node_in_group("ground_marks")
	if marks != null and marks.has_method("set_enabled"): marks.set_enabled(choice("ground_marks") == "on")

## Sets the shadow quality on a map's Sun and on the renderer's sun shadow map. High restores the Sun as the map
## saved it.
func apply_shadows(scene: Node, level := shadow_quality) -> void:
	var sun := scene.get_node_or_null("Lighting/Sun") as DirectionalLight3D
	if sun == null: sun = scene.find_child("Sun",true,false) as DirectionalLight3D
	if sun == null: return
	if not sun.has_meta("saved_shadow"):
		sun.set_meta("saved_shadow",{"enabled": sun.shadow_enabled, "mode": sun.directional_shadow_mode})
	var saved: Dictionary = sun.get_meta("saved_shadow")
	var size: int = ProjectSettings.get_setting("rendering/lights_and_shadows/directional_shadow/size",4096)
	var bits16: bool = ProjectSettings.get_setting("rendering/lights_and_shadows/directional_shadow/16_bits",true)
	var filter: int = ProjectSettings.get_setting("rendering/lights_and_shadows/directional_shadow/soft_shadow_filter_quality",RenderingServer.SHADOW_QUALITY_SOFT_LOW)
	sun.shadow_enabled = saved.enabled and level != "off"
	match level:
		"high": sun.directional_shadow_mode = saved.mode
		"medium": sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
		"low":
			sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
			size = mini(size,LOW_SHADOW_MAP)
			filter = RenderingServer.SHADOW_QUALITY_HARD
	RenderingServer.directional_shadow_atlas_set_size(size,bits16)
	RenderingServer.directional_soft_shadow_filter_set_quality(filter)
