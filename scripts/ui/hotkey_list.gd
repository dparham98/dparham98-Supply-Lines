extends RefCounted
## The keys the player can rebind (docs/CUSTOM_HOTKEYS.md). The Hotkeys screen shows each faction's command cards
## (scripts/ui/hotkey_cards.gd) under that faction, and the keys no tile carries under General, Camera and Control
## groups (LISTS). NAMES names every action the screen can rebind, and GameSettings keeps a rebound key only for an
## action named here. The defaults are the keys project.godot saves (scripts/tools/setup_command_actions.gd and
## setup_camera_actions.gd).
##
## Many actions share a key on purpose: tiles on different cards or pages, which are never shown together.
const LISTS := [
	{"title": "General", "rows": [&"command_global_build"]},
	{"title": "Camera", "rows": [&"camera_pan_forward",&"camera_pan_back",&"camera_pan_left",&"camera_pan_right",
		&"camera_zoom_in",&"camera_zoom_out",&"camera_overview",&"camera_focus_hq",&"camera_focus_selection",
		&"camera_location_1",&"camera_location_2",&"camera_location_3",&"camera_location_4"]},
	{"title": "Control groups", "rows": [&"control_group_1",&"control_group_2",&"control_group_3",&"control_group_4",
		&"control_group_5",&"control_group_6",&"control_group_7",&"control_group_8",&"control_group_9"]},
]
## Every action the screen can rebind, and its name there.
const NAMES := {
	&"command_global_build": "Open the Build page",
	&"camera_pan_forward": "Pan up", &"camera_pan_back": "Pan down", &"camera_pan_left": "Pan left",
	&"camera_pan_right": "Pan right", &"camera_zoom_in": "Zoom in", &"camera_zoom_out": "Zoom out",
	&"camera_overview": "Overview", &"camera_focus_hq": "Focus HQ", &"camera_focus_selection": "Focus selection",
	&"camera_location_1": "Camera location 1", &"camera_location_2": "Camera location 2",
	&"camera_location_3": "Camera location 3", &"camera_location_4": "Camera location 4",
	&"control_group_1": "Group 1", &"control_group_2": "Group 2", &"control_group_3": "Group 3",
	&"control_group_4": "Group 4", &"control_group_5": "Group 5", &"control_group_6": "Group 6",
	&"control_group_7": "Group 7", &"control_group_8": "Group 8", &"control_group_9": "Group 9",
	&"command_move": "Move", &"command_stop": "Stop", &"command_attack": "Attack", &"command_gather": "Gather",
	&"command_fell": "Fell", &"command_return": "Deliver", &"command_drop": "Drop materials",
	&"command_repair": "Repair", &"command_heal": "Heal", &"command_capture": "Capture",
	&"command_derail": "Derail", &"command_lay_mine": "Lay mine", &"command_buy_mine": "Buy mine",
	&"command_mist": "Mist", &"command_slow": "Slow", &"command_stimulus": "Stimulus",
	&"command_refuel": "Auto-refuel",
	&"command_cancel": "Cancel · Clear the manifest",
	&"command_make_crates": "Make crates", &"command_pause": "Pause or resume a Generator",
	&"command_burn_either": "Burn either", &"command_focus_assigned": "Focus the assigned Depot",
	&"command_stoke_brazier": "Stoke Brazier", &"research_mining_trains": "Research Mining Trains",
	&"research_minelaying": "Research Minelaying", &"research_depot_storage": "Research Expanded Storage",
	&"upgrade_1": "Research tile 1", &"upgrade_2": "Research tile 2", &"upgrade_3": "Research tile 3",
	&"upgrade_4": "Research tile 4", &"upgrade_5": "Research tile 5",
	&"command_deploy": "Deploy · Pack up · Pitch Hearth", &"command_load": "Load", &"command_unload": "Unload",
	&"command_trips": "Trips", &"command_worksite": "Worksite", &"command_disembark": "Disembark",
	&"command_mine_iron": "Mine iron", &"command_found_keep": "Found Keep",
	&"command_launch_balloon": "Launch balloon",
	&"produce_depot_truck": "Depot truck", &"produce_cargo": "Cargo vehicle", &"produce_train": "Train",
	&"produce_infantry": "Deforester", &"produce_scout": "Scout", &"produce_grenadier": "Grenadier",
	&"produce_tank": "Tank", &"produce_motorcycle": "Derailer", &"produce_drone": "Drone",
	&"produce_ubermech": "Ubermech",
	&"produce_forester_maiden": "Forester Maiden", &"produce_warhound": "Warhound",
	&"produce_round_table_marine": "Round Table Marine", &"produce_grail_sentinel": "Grail Sentinel",
	&"produce_questing_marine": "Questing Marine", &"produce_azure_dragon": "Azure Dragon",
	&"produce_hearth_wain": "Hearth-Wain", &"produce_keep_train": "Train (Knights)",
	&"build_depot": "Build Depot", &"build_generator": "Build Generator", &"build_hydro_dam": "Build Hydro Dam",
	&"build_barracks": "Build Barracks", &"build_tank_factory": "Build Tank Factory",
	&"build_temple": "Build Temple of Science", &"build_foundry": "Build Foundry", &"build_coal_mine": "Build Coal Mine",
	&"build_rail": "Lay rail", &"build_railhead": "Build Railhead", &"build_pin": "Pin payer",
	&"build_keep": "Build Keep", &"build_chapterhouse": "Build Academy", &"build_farm": "Build Farm",
	&"build_house": "Build House", &"build_dragon_yard": "Build Dragon Yard", &"build_road": "Lay road",
	&"build_forge": "Build Forge",
	&"resource_iron": "Iron", &"resource_energy": "Energy", &"resource_wood": "Wood · Burn wood",
	&"resource_coal": "Coal · Burn coal", &"resource_food": "Food",
}
## Keys the game reads itself, which no action can take: each with what it does, for the screen to say why.
const RESERVED := {
	KEY_ESCAPE: "cancels a command and opens the menu",
	KEY_TAB: "steps through the types of a selection",
	KEY_SHIFT: "adds to the selection and queues orders",
	KEY_CTRL: "saves groups and selects by type",
	KEY_ALT: "shows every health bar",
	KEY_META: "belongs to the system",
	KEY_CAPSLOCK: "would get stuck on",
	KEY_ENTER: "lays rail",
	KEY_KP_ENTER: "lays rail",
	KEY_BACKSPACE: "takes back a rail pick",
	KEY_F10: "opens the playtest tools",
	KEY_F11: "switches full screen",
}
## The keys and buttons no one can rebind, listed under General: each with what it does.
const FIXED := [
	["Esc", "Cancel a command · Back · Open the menu"],
	["Tab", "Step through the types in a selection"],
	["Shift", "Add to the selection · Queue orders · Pan faster"],
	["Ctrl", "Save a group or camera location · Select by type"],
	["Alt", "Show every health bar and name"],
	["Enter · Backspace", "Lay rail · Take back a rail pick"],
	["F10 · F11", "Playtest tools · Full screen"],
	["Mouse", "Select · Order · Drag the map · Zoom"],
]
## A line under a command's keys on the screen, for the keys that do more with Ctrl.
const NOTES := {
	&"camera_location_1": "Jumps the view there. With Ctrl held, saves the view there.",
	&"camera_location_2": "Jumps the view there. With Ctrl held, saves the view there.",
	&"camera_location_3": "Jumps the view there. With Ctrl held, saves the view there.",
	&"camera_location_4": "Jumps the view there. With Ctrl held, saves the view there.",
	&"command_global_build": "Its header button is off while the Build page shows, so the Build page's tiles can share its key.",
}
const GROUP_NOTE := "Selects the group. With Ctrl held, saves the selection as the group."

## Every listed action with its name.
static func names() -> Dictionary:
	return NAMES

## The actions under General, Camera and Control groups: live wherever the game is, whatever is selected.
static func global_actions() -> Array[StringName]:
	var all: Array[StringName] = []
	for list in LISTS:
		for action in list.rows: all.append(action)
	return all
