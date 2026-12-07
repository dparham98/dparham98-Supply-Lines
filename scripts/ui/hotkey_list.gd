extends RefCounted
## The keys the player can rebind (docs/CUSTOM_HOTKEYS.md): each Input Map action the Hotkeys panel lists, its name
## there and the heading it sits under. scripts/tools/build_hotkey_settings.gd saves the panel's rows from this list
## (scenes/ui/hotkey_settings.tscn), and GameSettings keeps a rebound key only for an action listed here. The defaults
## are the keys project.godot saves (scripts/tools/setup_command_actions.gd and setup_camera_actions.gd).
##
## Several actions share a key on purpose: tiles on different cards or pages, which are never shown together. The
## panel's two columns are LEFT and RIGHT, each a list of sections in order.
const LEFT := [
	{"title": "Camera", "rows": [
		["camera_pan_forward", "Pan up"], ["camera_pan_back", "Pan down"], ["camera_pan_left", "Pan left"],
		["camera_pan_right", "Pan right"], ["camera_overview", "Overview"], ["camera_focus_hq", "Focus HQ"],
		["camera_focus_selection", "Focus selection"]]},
	{"title": "Control groups (Ctrl saves)", "rows": [
		["control_group_1", "Group 1"], ["control_group_2", "Group 2"], ["control_group_3", "Group 3"],
		["control_group_4", "Group 4"], ["control_group_5", "Group 5"], ["control_group_6", "Group 6"],
		["control_group_7", "Group 7"], ["control_group_8", "Group 8"], ["control_group_9", "Group 9"]]},
	{"title": "Unit commands", "rows": [
		["command_move", "Move"], ["command_stop", "Stop"], ["command_attack", "Attack"], ["command_gather", "Gather"],
		["command_fell", "Fell"], ["command_return", "Deliver"], ["command_drop", "Drop materials"],
		["command_repair", "Repair"], ["command_heal", "Heal"], ["command_capture", "Capture"],
		["command_derail", "Derail"], ["command_lay_mine", "Lay mine"], ["command_buy_mine", "Buy mine"],
		["command_mist", "Mist"], ["command_slow", "Slow"], ["command_stimulus", "Stimulus"],
		["command_refuel", "Auto-refuel"]]},
	{"title": "Buildings", "rows": [
		["command_global_build", "Open the Build page"], ["command_cancel", "Cancel · Clear the manifest"],
		["command_make_crates", "Make crates"], ["command_pause", "Pause or resume a Generator"],
		["command_burn_either", "Burn either"], ["command_focus_assigned", "Focus the assigned Depot"],
		["command_stoke_brazier", "Stoke Brazier"], ["research_mining_trains", "Research Mining Trains"],
		["research_minelaying", "Research Minelaying"], ["research_depot_storage", "Research Expanded Storage"],
		["upgrade_1", "Research tile 1"],
		["upgrade_2", "Research tile 2"], ["upgrade_3", "Research tile 3"], ["upgrade_4", "Research tile 4"],
		["upgrade_5", "Research tile 5"]]},
]
const RIGHT := [
	{"title": "Vehicles and trains", "rows": [
		["command_deploy", "Deploy · Pack up · Pitch Hearth"], ["command_load", "Load"], ["command_unload", "Unload"],
		["command_trips", "Trips"], ["command_worksite", "Worksite"], ["command_disembark", "Disembark"],
		["command_mine_iron", "Mine iron"], ["command_found_keep", "Found Keep"],
		["command_launch_balloon", "Launch balloon"]]},
	{"title": "Production: Cyborgs", "rows": [
		["produce_depot_truck", "Depot truck"], ["produce_cargo", "Cargo vehicle"], ["produce_train", "Train"],
		["produce_infantry", "Deforester"], ["produce_scout", "Scout"], ["produce_grenadier", "Grenadier"],
		["produce_tank", "Tank"], ["produce_motorcycle", "Derailer"], ["produce_drone", "Drone"],
		["produce_ubermech", "Ubermech"]]},
	{"title": "Production: Knights", "rows": [
		["produce_forester_maiden", "Forester Maiden"], ["produce_warhound", "Warhound"],
		["produce_round_table_marine", "Round Table Marine"], ["produce_grail_sentinel", "Grail Sentinel"],
		["produce_questing_marine", "Questing Marine"], ["produce_azure_dragon", "Azure Dragon"],
		["produce_hearth_wain", "Hearth-Wain"], ["produce_keep_train", "Train (Knights)"]]},
	{"title": "Build page: Cyborgs", "rows": [
		["build_depot", "Depot"], ["build_generator", "Generator"], ["build_hydro_dam", "Hydro Dam"],
		["build_barracks", "Barracks"], ["build_tank_factory", "Tank Factory"], ["build_temple", "Temple of Science"],
		["build_foundry", "Foundry"], ["build_coal_mine", "Coal Mine"], ["build_rail", "Rail"],
		["build_railhead", "Railhead"], ["build_pin", "Pin payer"]]},
	{"title": "Build page: Knights", "rows": [
		["build_keep", "Keep"], ["build_chapterhouse", "Academy"], ["build_farm", "Farm"], ["build_house", "House"],
		["build_dragon_yard", "Dragon Yard"], ["build_road", "Road"], ["build_forge", "Forge"]]},
	{"title": "Load and crate pages · Generator fuel", "rows": [
		["resource_iron", "Iron"], ["resource_energy", "Energy"], ["resource_wood", "Wood · Burn wood"],
		["resource_coal", "Coal · Burn coal"], ["resource_food", "Food"]]},
]
## Keys the game reads itself, which no action can take: each with what it does, for the panel to say why.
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

## Every listed action with its name, in panel order.
static func names() -> Dictionary:
	var all := {}
	for column in [LEFT,RIGHT]:
		for section in column:
			for row in section.rows: all[StringName(row[0])] = row[1]
	return all
