extends SceneTree
# Headless: every faction's keys can be rebound (docs/CUSTOM_HOTKEYS.md). In a Cyborg match and a Knights match it
# shows the card of each of that faction's units and buildings, the Build page, the Load page, the crate page and
# the balloon manifest. For every tile shown with a key it checks the action is in the Hotkeys panel and that a new
# key shows on the tile's badge, then back. It then works a rebound key from the keyboard for each faction, and checks
# that between the two factions every action in the panel was shown on some tile or is read by the camera or the
# control groups. It uses a settings file of its own, so the player's is never touched.
const TEST_SETTINGS := "user://hotkey_factions_test.cfg"
const HotkeyList = preload("res://scripts/ui/hotkey_list.gd")
## Tile actions the panel leaves out on purpose (docs/CUSTOM_HOTKEYS.md).
const UNLISTED := [&"build_back",&"build_mine"]
## Actions with no tile: read by the camera and the selection, so a sweep of tiles never shows them.
const NO_TILE := [&"camera_pan_forward",&"camera_pan_back",&"camera_pan_left",&"camera_pan_right",&"camera_overview",&"camera_focus_hq",
	&"control_group_1",&"control_group_2",&"control_group_3",&"control_group_4",&"control_group_5",&"control_group_6",&"control_group_7",&"control_group_8",&"control_group_9"]
## The header buttons, swept on their own.
const HEADER := {&"command_global_build": "GlobalBuild", &"camera_focus_selection": "Focus"}
var settings: Node
var game: Node3D
var hud: CanvasLayer
var names: Dictionary
## Action → where it was shown, for the summary.
var seen := {}
## Riders put aboard the trains, outside the tree: freed at the end.
var riders: Array[Node] = []
func _initialize() -> void: call_deferred("run")
func finish(code: int) -> void:
	for rider in riders: if is_instance_valid(rider): rider.free()
	if settings != null:
		settings.path = settings.PATH
		settings.load_settings()
		settings.apply_hotkeys()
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
	hud._process(0)
func load_map(path: String) -> void:
	if is_instance_valid(game):
		game.free()
		await process_frame
	game = load(path).instantiate()
	root.add_child(game)
	for frame in range(3): await process_frame
	game.set_process(false)
	hud = game.get_node("Interface")
	hud.set_process(false)
	for name in ["EnemyPlayer","KnightsPlayer","PlayerAI"]:
		var ai = game.get_node_or_null(name)
		if ai != null: ai.set_process(false)
	var fog = get_first_node_in_group("fog_of_war")
	if fog != null: fog.set_process(false)
	for group in ["units","depots","mines","energy_generators","production_buildings"]:
		for node in get_nodes_in_group(group): node.set_process(false)
func spawn(path: String, parent: String, near: Vector3) -> Node3D:
	var node: Node3D = load(path).instantiate()
	if "rules" in node and node.rules == null: node.rules = game.get_node("DepotNetwork").supply_rules
	node.position = near
	game.get_node(parent).add_child(node)
	node.set_process(false)
	return node
## A building in range of `source`, on a 12 x 12 patch of empty buildable ground: the centre of the first one found
## 8 to 20 m from it.
func build_near(path: String, source: Node3D) -> Node3D:
	var ground = get_first_node_in_group("terrain_grid")
	var middle: Vector2i = ground.clamped_tile_at(source.global_position)
	for radius in range(4,40):
		for dx in range(-radius,radius+1):
			for dy in range(-radius,radius+1):
				if maxi(absi(dx),absi(dy)) != radius: continue
				var tile := middle+Vector2i(dx,dy)
				var spot: Vector3 = ground.tile_to_world(tile)
				var distance := Vector2(spot.x-source.global_position.x,spot.z-source.global_position.z).length()
				if distance < 8.0 or distance > 20.0: continue
				if not ground.is_footprint_valid(tile-Vector2i(6,6),Vector2i(12,12)): continue
				var building := spawn(path,"Entities/Buildings",spot)
				# Picks its paying Depot now, as its own processing would.
				if building.has_method("source_friendly"): building.source_friendly()
				return building
	push_error("No empty ground near %s for %s" % [source.name,path])
	return null
## A train off any track, which waits where it stands, with one rider aboard so its card shows Disembark.
func train_with_rider(path: String, rider: String, near: Vector3) -> Node3D:
	var train := spawn(path,"Entities/Units",near)
	riders.append(load(rider).instantiate())
	train.passengers.append(riders[-1])
	return train
func show(units: Array, building: Node3D = null) -> void:
	for unit in get_nodes_in_group("units"): unit.set_selected(units.has(unit))
	game.selected_building = building
	hud._process(0)
## Every tile shown with a key: its action is listed, and a new key shows on its badge, then the default again.
## A card with no keyed tiles at all (a Farm's, a House's) passes `need` false.
func sweep(label: String, need := true) -> bool:
	hud._process(0)
	var count := 0
	for panel in hud.key_panels():
		if not panel.is_visible_in_tree(): continue
		for button in panel.find_children("*","Button",true,false):
			if not button.is_visible_in_tree() or button.shortcut == null or button.shortcut.events.is_empty(): continue
			var action: StringName = button.shortcut.events[0].action
			if action in UNLISTED: continue
			if not check(names.has(action),"%s: %s's action %s should be in the Hotkeys panel" % [label,button.name,action]): return false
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
	print("%s: %d keyed tiles" % [label,count])
	return true
func sweep_header(label: String) -> bool:
	for action in HEADER:
		var header: Button = hud.get_node("Bottom/Body/Header/"+HEADER[action])
		if not header.visible: continue
		settings.set_hotkey(action,KEY_F2)
		if not check(header.text.ends_with(" · F2"),"%s: the %s header should show F2: %s" % [label,HEADER[action],header.text]): return false
		settings.reset_hotkey(action)
		if not seen.has(action): seen[action] = []
		seen[action].append(label+" header")
	return true
func run() -> void:
	settings = root.get_node_or_null("GameSettings")
	if not check(settings != null,"GameSettings should be an autoload"): return
	settings.path = TEST_SETTINGS
	DirAccess.remove_absolute(ProjectSettings.globalize_path(TEST_SETTINGS))
	settings.load_settings()
	settings.apply_hotkeys()
	names = HotkeyList.names()
	root.size = Vector2i(1600,900)

	# The Cyborgs: every unit, the Depot and its crate page, each building, the Build page and the Load page.
	await load_map("res://scenes/maps/resource_skirmish.tscn")
	var depot: Node3D = game.depot
	var units := [game.get_node("Entities/Units/Infantry"),game.get_node("Entities/Units/StarterTruck")]
	for scene in ["scout","grenadier","tank","motorcycle","drone","ubermech","depot_truck"]:
		units.append(spawn("res://scenes/gameplay/%s.tscn" % scene,"Entities/Units",depot.global_position+Vector3(-14,0,12)))
	var train := train_with_rider("res://scenes/gameplay/train.tscn","res://scenes/gameplay/infantry.tscn",depot.global_position+Vector3(14,0,12))
	units.append(train)
	for unit in units:
		show([unit])
		if not sweep("Cyborgs %s" % unit.name): return
	if not sweep_header("Cyborgs"): return
	show([],depot)
	if not sweep("Cyborgs Depot"): return
	hud.open_crate_page()
	if not sweep("Cyborgs crate page"): return
	hud.crate_page_open = false
	for scene in ["barracks","tank_factory","temple_of_science","foundry","energy_generator"]:
		var building := build_near("res://scenes/gameplay/%s.tscn" % scene,depot)
		if not check(building != null,"A %s should fit near the Depot" % scene): return
		show([],building)
		if not sweep("Cyborgs %s" % scene): return
	show([])
	hud.open_global_build()
	if not sweep("Cyborgs Build page"): return
	hud.close_build()
	show([units[1]])
	game.pending_unit_command = "load"
	if not sweep("Cyborgs Load page"): return
	game.pending_unit_command = ""
	# A rebound key works a Cyborg tile: Depot truck on J.
	show([],depot)
	var before: int = depot.queue if "queue" in depot else -1
	settings.set_hotkey(&"produce_depot_truck",KEY_J)
	press(KEY_D)
	var after_d: int = depot.queue if "queue" in depot else -1
	press(KEY_J)
	var after_j: int = depot.queue if "queue" in depot else -1
	settings.reset_hotkeys()
	if not check(before >= 0 and after_d == before and after_j == before+1,"On the Depot, J should queue a Depot truck and D no longer: %d, %d, %d" % [before,after_d,after_j]): return

	# Two Lakes has dam sites, so its Build page shows the Hydro Dam.
	await load_map("res://scenes/maps/lakes_skirmish.tscn")
	show([])
	hud.open_global_build()
	if not check(hud.build_menu.get_node("Actions/HydroDam").visible,"Two Lakes' Build page should show the Hydro Dam"): return
	if not sweep("Two Lakes Build page"): return
	hud.close_build()

	# The Knights: every unit, the Keep and its balloon manifest, the Academy and each other building, the Build page,
	# and the Hearth-Wain's Load page.
	await load_map("res://scenes/maps/arthurian_skirmish.tscn")
	var keep: Node3D = game.get_node("Entities/Buildings/Keep")
	var knights: Array = []
	for name in ["ForesterMaiden1","Warhound","RoundTableMarine","GrailSentinel","QuestingMarine","AzureDragon"]: knights.append(game.get_node("Entities/Units/"+name))
	var wain := spawn("res://scenes/gameplay/hearth_wain.tscn","Entities/Units",keep.global_position+Vector3(-14,0,12))
	knights.append(wain)
	var knights_train := train_with_rider("res://scenes/gameplay/knights_train.tscn","res://scenes/gameplay/round_table_marine.tscn",keep.global_position+Vector3(14,0,12))
	knights.append(knights_train)
	for unit in knights:
		show([unit])
		if not sweep("Knights %s" % unit.name): return
	if not sweep_header("Knights"): return
	show([],keep)
	if not sweep("Knights Keep"): return
	hud.card.get_node("LaunchBalloon").pressed.emit()
	hud._process(0)
	if hud.balloon_keep() != null:
		if not sweep("Knights balloon manifest"): return
	else: print("Knights balloon manifest: refused on this map (%s)" % keep.balloon_keep_refusal())
	game.pending_unit_command = ""
	show([],game.get_node("Entities/Buildings/Academy"))
	if not sweep("Knights Academy"): return
	for scene in ["dragon_yard","forge","farm","house"]:
		var building := build_near("res://scenes/gameplay/%s.tscn" % scene,keep)
		if not check(building != null,"A %s should fit near the Keep" % scene): return
		show([],building)
		# A Farm's card and a House's have no tiles.
		if not sweep("Knights %s" % scene,not scene in ["farm","house"]): return
	show([])
	hud.open_global_build()
	if not sweep("Knights Build page"): return
	hud.close_build()
	show([wain])
	game.pending_unit_command = "load"
	if not sweep("Knights Load page"): return
	game.pending_unit_command = ""
	# A rebound key works a Knights tile: Move on J for a Forester Maiden.
	show([knights[0]])
	settings.set_hotkey(&"command_move",KEY_J)
	press(KEY_M)
	var after_m: String = game.pending_unit_command
	press(KEY_J)
	var after_jm: String = game.pending_unit_command
	game.pending_unit_command = ""
	settings.reset_hotkeys()
	if not check(after_m != "move" and after_jm == "move","A Forester Maiden's Move should be on J, not M: '%s', '%s'" % [after_m,after_jm]): return

	# Between the two factions every listed action was shown on a tile, or has none.
	var never: Array = []
	for action in names:
		if not seen.has(action) and not action in NO_TILE: never.append(action)
	print("Shown: %d of %d listed actions; never shown: %s" % [seen.size(),names.size(),never])
	if not check(never.is_empty(),"Every listed action should be shown on some tile in one faction's match: %s" % [never]): return
	print("HOTKEY_FACTIONS_TEST_PASSED")
	finish(0)
