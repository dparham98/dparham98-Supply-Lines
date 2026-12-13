extends CanvasLayer
## The console frames, with a pilaster between each pair of bays (scripts/tools/make_console_frames.gd).
const KNIGHTS_HUD_FRAME := preload("res://assets/ui/knights_hud_console_frame.png")
const KNIGHTS_HEADER_COLOR := Color("#122138")
const CostLine = preload("res://scripts/ui/cost_line.gd")
const MapOverlay = preload("res://scripts/ui/map_overlay.gd")
@onready var game = get_parent()
@onready var network = game.get_node("DepotNetwork")
@onready var commands = $Bottom/Body/Row/Commands
@onready var card = $Bottom/Body/Row/Commands/Main
@onready var info = $Bottom/Body/Row/Info
@onready var build_menu = $Bottom/Body/Row/Commands/BuildMenu
## Each priced tile's cost, for its hint to show as resource icons (docs/RESOURCE_ICONS.md): tile name ->
## {parts = [[resource, amount, short], ...], text = the price in words}. Gathered as the card is filled.
var tile_costs := {}
@onready var bars = $Bottom/Body/Row/Info/Bars
@onready var feed = $Feed
## One portrait per selected unit while more than one is selected (docs/SELECTION_PORTRAITS.md).
@onready var portraits = $Bottom/Body/Row/Info/Portraits
## A group's unit types over its portraits, and your hubs at the top left (docs/HUD_READOUTS.md).
@onready var type_pills = $Bottom/Body/Row/Info/Types
## The control group tabs above the console (docs/CONTROL_GROUP_BAR.md).
@onready var group_bar: Control = $ControlGroups
## Each group tab's last contents, so a tab is filled again only when its group or the selection changes.
var _group_shown := {}
@onready var hub_ribbon = $HubRibbon
## The selected building's queue as pictures under its progress bar (docs/PRODUCTION_QUEUE.md).
@onready var queue_strip = $Bottom/Body/Row/Context/Production/Queue
@onready var queue_rows = $Bottom/Body/Row/Context/Rows
var queue_building: Node3D
var portrait_units: Array[Node3D] = []
## Top left: the energy banking rate and the Generator settings of the Depot in context. Top right: its
## storage. Both show while your Depot, or a building in its range, is selected (docs/DEPOT_PANELS.md).
@onready var depot_panel = $DepotPanel
@onready var storage_panel = $StoragePanel
var panel_depot: Node3D
## Under the Depot panel: the selected production building's power (docs/PRODUCTION_POWER.md).
@onready var production_panel = $ProductionPanel
var panel_building: Node3D
const FEED_TOP := 44.0
const PANEL_GAP := 8.0
@onready var name_label: Label = $Bottom/Body/Row/Info/Head/Text/Name
@onready var context = $Bottom/Body/Row/Context
@onready var manifest_panel = $Bottom/Body/Row/Context/Manifest
## Replaces the card while Load, Unload or Pin waits for a stop picked on the map or minimap.
@onready var pick = $Bottom/Body/Row/Commands/Pick
@onready var load_tiles = $Bottom/Body/Row/Commands/Pick/LoadTiles
## The player's settings (GameSettings): the HUD follows a key rebound in the pause menu's Hotkeys panel.
@onready var game_settings = get_node_or_null("/root/GameSettings")
## The selection's hint, shown as a tooltip over the Info and Context columns rather than taking HUD space.
var hint_text := ""
## Hints are drawn by $Tip inside this layer after TIP_DELAY over a control with tooltip text. Godot's own
## tooltip is a popup window, and one opening between a press and its release swallows the click, so the
## project's tooltip delay is set so high that it never opens.
const TIP_DELAY := 0.25
const TIP_WIDTH := 260.0
var tip_delay := TIP_DELAY
var _tip_control: Control
var _tip_since := 0.0
## Fixed command slots, row-major in the 4 × 4 grid (docs/HUD_CONSOLE.md). Commands that never share a card may share
## a slot. Cancel takes the bottom right, as Back does on the Build page.
const SLOTS := {"Move": 0, "Stop": 1, "Attack": 2, "ToggleRefuel": 3, "Gather": 4, "Return": 5, "DropMaterials": 6, "Build": 7,
	"BurnWood": 4, "BurnCoal": 5, "BurnEither": 6, "MakeCrates": 3, "Worksite": 7,
	"Mist": 4, "Slow": 5, "Stimulus": 6,
	"Repair": 8, "Heal": 8, "Derail": 8, "LayMine": 9, "BuyMine": 10, "DeployTruck": 10, "Fell": 10, "CancelPlan": 15,
	"DeployCargo": 2, "Load": 4, "Unload": 5, "Trips": 6, "Disembark": 9,
	"PrintTruck": 0, "PrintCargo": 1, "PrintTrain": 2, "DepotStorage": 4,
	"TrainForester": 0, "TrainWarhound": 1, "LaunchBalloon": 2, "FoundKeep": 5, "KeepTrain": 4,
	"PrintInfantry": 0, "ProduceScout": 1, "ProduceGrenadier": 2, "ProduceTank": 3, "ProduceMotorcycle": 4, "ProduceDrone": 5, "ProduceUbermech": 6,
	"ProduceRoundTableMarine": 0, "ProduceGrailSentinel": 1, "ProduceQuestingMarine": 2, "ProduceAzureDragon": 3, "ProduceHearthWain": 5,
	"ToggleGenerator": 0, "FocusAssigned": 1, "StokeBrazier": 8,
	"Research": 0, "ResearchMines": 1, "MineIron": 7,
	"Upgrade1": 0, "Upgrade2": 1, "Upgrade3": 2, "Upgrade4": 3, "Upgrade5": 4}
const TILE := 46
## Research tiles on the Foundry's and Forge's cards: Upgrade1 to Upgrade5.
const UPGRADE_TILES := 5
const TRIP_LABELS := {"once": "once", "all": "all available", "repeat": "repeat"}
## One icon per stat row (assets/ui/icons).
const STAT_ICONS := {"Speed": "speed", "Range": "focus", "Damage": "damage", "Vision": "scout", "Vs armour": "depot", "Splash": "splash",
	"Cost": "cost", "Deploys": "deploy", "Output": "generator", "Burning": "refuel", "Cycle": "cycle", "Mode": "mode",
	"Energy": "generator", "Food": "crate", "Iron": "mine", "Queue": "queue", "Fuel left": "cargo", "Energy ceiling": "generator", "Coal kept": "refuel",
	"Housing": "depot", "Food a beat": "crate", "Workers": "queue"}
const TILE_GAP := 4
## The Build page's tiles that keep their place on its 4 × 4 grid; the rest fill it from the top left in turn.
const BUILD_FIXED := {"Pin": 14, "Back": 15}
## The selection column's width (docs/HUD_CONSOLE.md): one selection's details beside its stats, or a group's
## portraits across the whole selection bay, its stats then in the bay beside it.
const INFO_WIDTH := 288.0
const GROUP_INFO_WIDTH := 572.0
## The Build page's payer line, in the selection column under "Construction plans", and its hint.
var bank_line := ""
var bank_hint := ""
@onready var state_label: Label = $Bottom/Body/Row/Info/Head/Text/State
const RESOURCE_KINDS := [&"energy",&"iron",&"wood",&"coal",&"food"]
const UNIT_BUTTONS := {
	&"infantry": "PrintInfantry",
	&"scout": "ProduceScout",
	&"grenadier": "ProduceGrenadier",
	&"tank": "ProduceTank",
	&"motorcycle": "ProduceMotorcycle",
	&"drone": "ProduceDrone",
	&"ubermech": "ProduceUbermech",
	&"round_table_marine": "ProduceRoundTableMarine",
	&"grail_sentinel": "ProduceGrailSentinel",
	&"questing_marine": "ProduceQuestingMarine",
	&"azure_dragon": "ProduceAzureDragon",
	&"hearth_wain": "ProduceHearthWain",
}
const ARTHURIAN_UNIT_IDS := SupplySource.KNIGHTS_UNIT_IDS
func production_button_id(unit_id: StringName) -> String:
	return UNIT_BUTTONS.get(unit_id, "Produce"+str(unit_id).capitalize())
## Command cards: the ruby set, and the Knights' cobalt copies that match their HUD frame (docs/COMMAND_CARDS.md).
const CARD_FOLDER := "res://assets/ui/command_cards/"
const KNIGHTS_CARD_FOLDER := "res://assets/ui/command_cards/knights/"
const KNIGHTS_SLOT: StyleBox = preload("res://assets/ui/knights_slot_empty.tres")
## Where set_card() looks first: the Knights' folder in a Knights match.
var card_folder := CARD_FOLDER
## Text names the player's own supply buildings: the Knights have Keeps (and pitched Hearth-Wains) and workers,
## never Depots, Cargo trucks or Deforesters (play-test of 2026-12-10).
func store() -> String: return SupplySource.store_name(get_tree(),"player") if is_inside_tree() else "Depot"
func payers_text() -> String: return "Keep or pitched Hearth-Wain" if store() == "Keep" else "Depot or deployed Cargo truck"
func builders_text() -> String: return "workers" if store() == "Keep" else "Deforesters"
func has_arthurian_faction() -> bool:
	if not is_inside_tree(): return false
	for node in get_tree().get_nodes_in_group("keeps"):
		if node.get("team") == "player": return true
	for unit in get_tree().get_nodes_in_group("units"):
		if unit.get("team") == "player" and unit.get("unit_stats") != null and unit.unit_stats.unit_id in ARTHURIAN_UNIT_IDS: return true
	return false
## Build-page buildings only the Cyborgs see; Keep and Chapterhouse are the Knights'. Mines are for both, though the
## Iron Mine tile shows only while Iron Mines can be built (EngineeringRules.permanent_iron_mines).
const CYBORG_BUILDINGS := [&"depot",&"generator",&"hydro_dam",&"barracks",&"tank_factory",&"temple_of_science",&"foundry",&"rail"]
const KNIGHT_BUILDINGS := [&"keep",&"chapterhouse",&"farm",&"house",&"forge",&"dragon_yard"]
## True when the player builds as the Cyborgs: the match setup's faction, or, in a scene run straight from the
## editor or a test, any Depot of the player's that is not a Keep, or no Knights presence at all.
func has_cyborg_faction() -> bool:
	var setup = get_node_or_null("/root/MatchSetup")
	if setup != null and setup.configured: return setup.factions.get("player",&"cyborgs") == &"cyborgs"
	if not is_inside_tree(): return true
	for node in get_tree().get_nodes_in_group("depots"):
		if node.get("team") == "player" and not node.is_in_group("keeps"): return true
	return not has_arthurian_faction()
## Whether the player's Build page offers this building kind.
func build_kind_offered(kind: StringName) -> bool:
	if kind in CYBORG_BUILDINGS: return has_cyborg_faction()
	if kind in KNIGHT_BUILDINGS: return knights_build()
	return true
## True when the player builds as the Knights (see has_cyborg_faction).
func knights_build() -> bool:
	var setup = get_node_or_null("/root/MatchSetup")
	if setup != null and setup.configured: return setup.factions.get("player",&"cyborgs") == &"arthurian_knights"
	return has_arthurian_faction()
var _icons := {}
# Cargo vehicles open on their delivery route page; Orders shows the ordinary command card.
var feed_points: Array[Vector3] = []
## Darkens a whole-card image that cannot be paid for yet. The card keeps its own colours.
const UNAFFORDABLE := Color(0.5,0.42,0.4)
## Darkens the fuel choices that are not the current one.
const UNSELECTED := Color(0.5,0.46,0.44)
## Warnings (the alert feed and the header message) show for FEED_SECONDS, then fade out over FEED_FADE_SECONDS
## (docs/HUD_POLISH.md). Nothing needs closing by hand.
const FEED_SECONDS := 3.0
const FEED_FADE_SECONDS := 0.6
## How visible a warning `age` seconds old is: 1 while it shows, falling to 0 as it fades.
static func warning_alpha(age: float) -> float:
	return clampf((FEED_SECONDS+FEED_FADE_SECONDS-age)/FEED_FADE_SECONDS,0.0,1.0)
## The build page holds global, unpaid plans only; Infantry and Depots have no build menus of their own.
var global_build_open := false
## The build page opened from a truck's Worksite tile (docs/TRUCK_WORKSITES.md).
var worksite_open := false
## The Depot's Make crates page, which reuses the Load page's resource tiles.
var crate_page_open := false
## Pin: new plans pay only from this stockpile. Unpinned plans pay from the nearest covering one able to pay.
var global_payer: Node3D
var global_pinned := false
var shown: Node3D
var desired_buttons: Array[String] = []
# Seconds to the next refresh of the side's housing count at the top left.
var _housing_wait := 0.0
const HOUSING_EVERY := 0.25
const HOUSING_FULL := Color(1,0.72,0.2)
func _ready() -> void:
	if knights_build():
		$HudFrame/Left.texture = KNIGHTS_HUD_FRAME
		$HudFrame/Right.texture = KNIGHTS_HUD_FRAME
		$Bottom/HeaderBand/Strip.color = KNIGHTS_HEADER_COLOR
	$Bottom/Body/Header/GlobalBuild.pressed.connect(open_global_build)
	for i in portraits.get_child_count():
		portraits.get_child(i).pressed.connect(pick_portrait.bind(i))
	for index in range(1,10):
		var tab: Button = group_bar.get_node("Group%d" % index)
		tab.pressed.connect(pick_group.bind(index))
		tab.gui_input.connect(_on_group_tab_input.bind(index))
	type_pills.pill_pressed.connect(pick_type)
	hub_ribbon.pill_pressed.connect(select_hub)
	queue_rows.row_pressed.connect(select_row)
	queue_strip.slot_pressed.connect(func(index: int):
		if is_instance_valid(queue_building) and queue_building.team == "player" and not game.spectating: queue_building.cancel_queued(index))
	for i in feed.get_child_count():
		feed.get_child(i).pressed.connect(focus_alert.bind(i))
	card.get_node("CancelPlan").pressed.connect(func():
		if is_instance_valid(shown) and shown.is_in_group("construction_plans"): shown.cancel()
		elif is_instance_valid(shown) and shown.is_in_group("research_buildings"): shown.cancel_research()
		elif is_instance_valid(shown) and shown.is_in_group("depots"): shown.cancel_current())
	card.get_node("ToggleRefuel").pressed.connect(toggle_refuel)
	# Supply panel buttons with fixed text get their key label once.
	for button in card.get_children():
		if button is Button: button.set_meta("detail",button.tooltip_text)
	# Each bound button shows its key in a corner badge; tooltips also list it.
	for panel in key_panels():
		for button in panel.get_children():
			# Tooltips already name the key; Godot's own "(A - Physical)" line would repeat it.
			if button is Button: button.shortcut_in_tooltip = false
	for id in ["GlobalBuild","Focus"]: $Bottom/Body/Header.get_node(id).shortcut_in_tooltip = false
	refresh_hotkeys()
	if game_settings != null: game_settings.hotkeys_changed.connect(refresh_hotkeys)
	card.get_node("StokeBrazier").pressed.connect(func():
		if is_instance_valid(shown) and shown.has_method("set_brazier") and shown.team == "player":
			var on: bool = not shown.brazier_on
			for node in same_buildings():
				if node.has_method("set_brazier"): node.set_brazier(on))
	card.get_node("ToggleGenerator").pressed.connect(func():
		if is_instance_valid(shown) and shown.is_in_group("energy_generators"):
			var on: bool = not shown.enabled
			for node in same_buildings(): node.enabled = on)
	card.get_node("DeployCargo").pressed.connect(func():
		var vehicle = selected_cargo()
		if vehicle:
			# With Shift held, behind the orders it has (docs/COMMAND_QUEUE.md): it deploys where they leave it.
			if Input.is_key_pressed(KEY_SHIFT) and not vehicle.deployed and vehicle.supply_transition.is_empty() and (vehicle.order != "idle" or not vehicle.order_queue.is_empty()):
				var stops: Array[Vector3] = vehicle.waypoint_points()
				vehicle.queue_order({kind = "deploy_supplies", point = stops.back() if not stops.is_empty() else vehicle.global_position})
				game.notify("%s queued: it deploys once the orders before it are done." % ("Pitch Hearth" if vehicle.is_in_group("hearth_wains") else "Deploy supplies"))
			elif vehicle.deployed: vehicle.pack_supplies()
			elif not vehicle.deploy_supplies(): game.notify("Cannot deploy supplies here or during another transition."))
	for mode in ["load","unload"]:
		card.get_node(mode.capitalize()).pressed.connect(func(): game.pending_unit_command = mode; game.notify("%s: choose a stop on the map or minimap." % mode.capitalize()))
	# Troop cars (docs/ROUND3_TROOP_TRAINS.md): every selected train at a station sets its riders down.
	card.get_node("Disembark").pressed.connect(func():
		for unit in selected_units():
			if (unit.is_in_group("rail_trains") or unit.is_in_group("hearth_wains")) and unit.has_method("disembark"): unit.disembark())
	pick.get_node("Cancel").pressed.connect(func(): game.cancel_armed(); game.notify("Command cancelled."))
	card.get_node("Trips").pressed.connect(func():
		var vehicle = selected_cargo()
		if vehicle:
			var mode: String = vehicle.cycle_trips()
			for unit in selected_units():
				if unit.is_cargo_vehicle: unit.trips = mode
			game.notify("Trips: %s." % TRIP_LABELS[mode]))
	for pair in [["Iron",&"iron"],["Wood",&"wood"],["Coal",&"coal"],["Food",&"food"]]:
		load_tiles.get_node(pair[0]).pressed.connect(func():
			if crate_page_open: make_crates(pair[1],Input.is_key_pressed(KEY_SHIFT))
			else: edit_manifest(pair[1],Input.is_key_pressed(KEY_SHIFT)))
		# Right-click takes a crate off the manifest; Shift+right-click takes all of that resource off.
		load_tiles.get_node(pair[0]).gui_input.connect(func(event: InputEvent):
			if crate_page_open or not event is InputEventMouseButton or event.button_index != MOUSE_BUTTON_RIGHT or not event.pressed: return
			lower_manifest(pair[1],event.shift_pressed)
			load_tiles.get_node(pair[0]).accept_event())
	load_tiles.get_node("Clear").pressed.connect(clear_manifest)
	card.get_node("MakeCrates").pressed.connect(open_crate_page)
	depot_panel.get_node("Body/CeilingSlider").value_changed.connect(func(value: float):
		if is_instance_valid(panel_depot): panel_depot.set_energy_ceiling(value))
	depot_panel.get_node("Body/CoalSlider").value_changed.connect(func(value: float):
		if is_instance_valid(panel_depot): panel_depot.set_coal_reserve(value))
	production_panel.get_node("Body/PowerSlider").value_changed.connect(func(value: float):
		if is_instance_valid(panel_building):
			for node in same_buildings(): node.set_power(value))
	card.get_node("Worksite").pressed.connect(open_worksite)
	for pair in [["BurnWood","wood"],["BurnCoal","coal"],["BurnEither","either"]]:
		card.get_node(pair[0]).pressed.connect(func():
			if is_instance_valid(shown) and shown.is_in_group("energy_generators"):
				for node in same_buildings(): node.set_fuel_preference(pair[1]))
	card.get_node("DropMaterials").pressed.connect(func():
		for unit in selected_units():
			if unit.can_gather and unit.cargo > 0:
				unit.order_queue.clear()
				unit._stop_route(); unit.order = "idle"; unit.source = null
				game.drop_material(unit)
		game.notify("Materials dropped. Any Deforester can gather the pile before spending it."))
	for mode in ["move","attack","gather","fell","repair","heal","derail"]:
		card.get_node(mode.capitalize()).pressed.connect(func(): game.pending_unit_command = mode; game.notify("Click a target for %s. Esc cancels." % mode))
	card.get_node("Stop").pressed.connect(stop_units)
	# Lay mine (docs/MINES.md): arms a click on the map for the selected Derailers that carry mines.
	card.get_node("LayMine").pressed.connect(func():
		var layers := selected_units().filter(func(u): return u.has_method("lay_mine_blocker") and u.lay_mine_blocker().is_empty())
		if layers.is_empty():
			var first = selected_units().front() if not selected_units().is_empty() else null
			game.notify(first.lay_mine_blocker() if first != null and first.has_method("lay_mine_blocker") else "Select a Derailer carrying mines.")
			return
		game.pending_unit_command = "lay_mine"
		game.notify("Lay mine: click where the Derailer should lay it. Esc cancels."))
	# Buy mine (docs/MINES.md): each selected Derailer that can buys one.
	card.get_node("BuyMine").pressed.connect(func():
		var bought := 0
		for unit in selected_units():
			if unit.has_method("command_buy_mine") and unit.command_buy_mine(): bought += 1
		if bought > 0: game.notify("%d mine%s bought." % [bought,"" if bought == 1 else "s"])
		else:
			var first = selected_units().front() if not selected_units().is_empty() else null
			game.notify(first.buy_mine_blocker() if first != null and first.has_method("buy_mine_blocker") else "Select a Derailer."))
	# Right-click on the Fell card switches autocast (docs/FELL.md).
	card.get_node("Fell").gui_input.connect(func(event: InputEvent):
		if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_RIGHT:
			toggle_fell_autocast()
			card.get_node("Fell").accept_event())
	card.get_node("Return").pressed.connect(return_units)
	card.get_node("PrintInfantry").pressed.connect(func():
		if is_instance_valid(shown) and shown.is_in_group("production_buildings"): least_busy().request_unit(&"infantry"))
	card.get_node("PrintTruck").pressed.connect(func():
		# Each refusal is told by the Depot, with what is missing (docs/SHORTFALL_WARNINGS.md).
		if network.owned_selected(): least_busy().request_truck())
	card.get_node("PrintTrain").pressed.connect(queue_train)
	# Expanded Storage (docs/DEPOT_STORAGE.md): queued at a selected Depot of yours that can take it.
	card.get_node("DepotStorage").pressed.connect(research_storage)
	# The Keep's coal train (docs/KNIGHTS_RAIL.md) is queued the same way, choosing a line when it has several.
	card.get_node("KeepTrain").pressed.connect(queue_train)
	# The Temple of Science's research (docs/TEMPLE_OF_SCIENCE.md) and the Mining Trains order it unlocks.
	card.get_node("Research").pressed.connect(func():
		if is_instance_valid(shown) and shown.is_in_group("research_buildings"): shown.request_research(Research.MINING_TRAINS))
	card.get_node("ResearchMines").pressed.connect(func():
		if is_instance_valid(shown) and shown.is_in_group("research_buildings"): shown.request_research(Research.MINELAYING))
	# The Foundry's and Forge's upgrade lines (docs/UPGRADES.md): each tile asks for its line's next level.
	for n in range(1,UPGRADE_TILES+1):
		var tile: Button = card.get_node("Upgrade%d" % n)
		tile.pressed.connect(func():
			if is_instance_valid(shown) and shown.is_in_group("research_buildings") and tile.has_meta("research"): shown.request_research(tile.get_meta("research")))
	# The Grail Sentinel's Mist and Slow (docs/MIST_AND_SLOW.md): click a point; a Sentinel walks within range and casts.
	card.get_node("Mist").pressed.connect(func(): game.pending_unit_command = "mist"; game.notify("Mist: click a point. Units in the 8 m cloud are hidden from anyone more than 8 m away for 8 s. Esc cancels."))
	card.get_node("Slow").pressed.connect(func(): game.pending_unit_command = "slow"; game.notify("Slow: click a point. Enemy units within 5 m move 40% slower for 5 s. Esc cancels."))
	card.get_node("Stimulus").pressed.connect(func(): game.pending_unit_command = "stimulus"; game.notify("Stimulus: click a point. Your units within 5 m that aren't vehicles move and attack 25% faster for 7 s. Esc cancels."))
	card.get_node("MineIron").pressed.connect(func(): game.pending_unit_command = "mine_rail"; game.notify("Mine iron: click an Iron Mine joined to this train's track. Esc cancels."))
	card.get_node("PrintCargo").pressed.connect(func():
		if network.owned_selected(): least_busy().request_cargo())
	card.get_node("TrainForester").pressed.connect(func():
		if is_instance_valid(shown) and shown.is_in_group("keeps") and shown.team == "player":
			least_busy().request_forester())
	# Launch balloon (docs/AIR_BALLOON.md): arms a click on the map for the selected Keep's balloon.
	# It opens the Load tiles as the balloon's manifest of crates from the Keep's stock (docs/ROUND3_SKY_PAVILION.md).
	card.get_node("LaunchBalloon").pressed.connect(func():
		if not is_instance_valid(shown) or not shown.is_in_group("keeps") or shown.team != "player": return
		var refusal: String = shown.balloon_keep_refusal()
		if not refusal.is_empty(): game.notify(refusal); return
		game.pending_unit_command = "launch_balloon"
		game.notify("Launch balloon: add up to %d crates from the Keep's stock, then click explored land. Esc cancels." % KnightHousing.rules().balloon_crates))
	# Found Keep (docs/ROUND3_SKY_PAVILION.md): arms a click on the map for the selected Keep's Sky-Pavilion.
	card.get_node("FoundKeep").pressed.connect(func():
		if not is_instance_valid(shown) or not shown.is_in_group("keeps") or shown.team != "player": return
		var refusal: String = shown.pavilion_refusal()
		if not refusal.is_empty(): game.notify(refusal); return
		game.pending_unit_command = "found_keep"
		game.notify("Found Keep: click explored land where %s's Sky-Pavilion should found a Keep. Esc cancels." % shown.name))
	card.get_node("TrainWarhound").pressed.connect(func():
		if is_instance_valid(shown) and shown.is_in_group("keeps") and shown.team == "player":
			least_busy().request_warhound())
	for id in ["scout","grenadier","tank","motorcycle","drone","ubermech","round_table_marine","grail_sentinel","questing_marine","azure_dragon","hearth_wain"]:
		var btn_id := production_button_id(StringName(id))
		card.get_node(btn_id).pressed.connect(func():
			if is_instance_valid(shown) and shown.is_in_group("production_buildings"): least_busy().request_unit(StringName(id)))
	for pair in [["Depot",&"depot"],["Generator",&"generator"],["HydroDam",&"hydro_dam"],["Barracks",&"barracks"],["TankFactory",&"tank_factory"],["Temple",&"temple_of_science"],["Foundry",&"foundry"],["Mine",&"iron_mine"],["CoalMine",&"coal_mine"],["Rail",&"rail"],["Keep",&"keep"],["Chapterhouse",&"chapterhouse"],["Farm",&"farm"],["House",&"house"],["Forge",&"forge"],["DragonYard",&"dragon_yard"],["Railhead",&"railhead"]]:
		build_menu.get_node("Actions/"+pair[0]).pressed.connect(begin_global_placement.bind(pair[1]))
	build_menu.get_node("Actions/Road").pressed.connect(begin_global_placement.bind(&"road"))
	build_menu.get_node("Actions/Pin").pressed.connect(toggle_pin)
	card.get_node("DeployTruck").pressed.connect(func(): game.pending_unit_command = "deploy"; game.notify("Click a site for the Depot. Only an empty Depot footprint is accepted; Shift queues."))
	card.get_node("FocusAssigned").pressed.connect(func():
		if is_instance_valid(shown) and is_instance_valid(shown.assigned_depot): game.get_node("CameraRig").focus_position(shown.assigned_depot.global_position))
	build_menu.get_node("Actions/Back").pressed.connect(func(): game.cancel_armed(); close_build())
	$Bottom/Body/Header/Focus.pressed.connect(func():
		if is_instance_valid(shown): game.get_node("CameraRig").focus_position(shown.global_position))
	# A menu match restarts behind the loading screen (docs/LOADING_SCREEN.md).
	$Bottom/Body/Header/Restart.pressed.connect(func():
		var setup: Node = get_node_or_null("/root/MatchSetup")
		if setup != null: setup.restart()
		else: get_tree().reload_current_scene())
	$Bottom/Body/Header/Menu.pressed.connect(func(): $PauseMenu.open())
	if knights_build(): use_knights_cards()
## A Knights player's command grid, build page and pick prompt show the cobalt cards, and the empty slots are blue.
func use_knights_cards() -> void:
	card_folder = KNIGHTS_CARD_FOLDER
	for button in commands.find_children("*","Button",true,false):
		if button.theme_type_variation != &"CommandCard" or button.icon == null: continue
		var twin := cobalt_card(button.icon.resource_path)
		if twin != button.icon.resource_path: button.icon = load(twin)
	for slot in card.get_node("Slots").get_children()+build_menu.get_node("Slots").get_children(): slot.add_theme_stylebox_override("panel",KNIGHTS_SLOT)
## The Knights' copy of a ruby card, or the card itself where there is no copy.
func cobalt_card(path: String) -> String:
	if not path.begins_with(CARD_FOLDER) or path.begins_with(KNIGHTS_CARD_FOLDER): return path
	var twin := KNIGHTS_CARD_FOLDER+path.get_file()
	return twin if ResourceLoader.exists(twin) else path
func toggle_refuel() -> void:
	if not is_instance_valid(shown) or not shown.is_in_group("units"): return
	var enable: bool = not shown.auto_refuel
	for unit in selected_units():
		if unit.fuel_active(): unit.auto_refuel = enable
func selected_units() -> Array[Node3D]:
	return get_node("/root/SelectionManager").selected_units()
## A portrait-style button's picture of a unit or building: a render in its own colours, a little brighter on hover;
## a glyph in the scene's gold.
func show_image(button: Button, id: String) -> void:
	var image := unit_image(id)
	if button.icon == image: return
	button.icon = image
	if has_render(id):
		tint(button,"icon_normal_color",Color.WHITE)
		tint(button,"icon_hover_color",Color(1.15,1.15,1.15))
		tint(button,"icon_pressed_color",Color(0.85,0.85,0.85))
	else:
		tint(button,"icon_normal_color",GLYPH_TINT)
		tint(button,"icon_hover_color",Color(1,0.86,0.58))
		tint(button,"icon_pressed_color",Color(0.72,0.6,0.38))
## What is selected now, units or else buildings, as a control group would hold it.
func current_selection() -> Array:
	var units := selected_units()
	if not units.is_empty(): return units
	var buildings: Array = game.building_selection()
	if buildings.is_empty() and is_instance_valid(game.selected_building) and game.selected_building.get("team") == "player": buildings = [game.selected_building]
	return buildings
## The control group tabs (docs/CONTROL_GROUP_BAR.md), like StarCraft II's: one per group key, showing its key, the
## picture of its lead unit (the one whose card it opens on) and how many it holds; dim while empty, outlined while
## it is the selection. Hidden while spectating.
func update_control_groups() -> void:
	group_bar.visible = not game.spectating
	if not group_bar.visible: return
	var manager = get_node("/root/SelectionManager")
	var selection := current_selection()
	for index in range(1,10):
		var tab: Button = group_bar.get_node("Group%d" % index)
		var key := group_key(index)
		if tab.get_node("Key").text != key: tab.get_node("Key").text = key
		var members: Array = manager.members_of(index)
		var current: bool = not members.is_empty() and members.size() == selection.size() and members.all(func(member): return selection.has(member))
		var shown_now := [members.hash(),current,key]
		if _group_shown.get(index) == shown_now: continue
		_group_shown[index] = shown_now
		tab.get_node("Current").visible = current
		tab.get_node("Count").text = str(members.size()) if not members.is_empty() else ""
		tab.modulate.a = 1.0 if not members.is_empty() else 0.45
		var assign := "Right-click: make your selection group %s (as Ctrl+%s does)." % [key,key]
		if members.is_empty():
			tab.icon = null
			tab.tooltip_text = "Group %s is empty.
%s" % [key,assign]
			continue
		var units: Array[Node3D] = []
		for member in members: if member.is_in_group("units"): units.append(member)
		# The lead is the first of the group's first type, the one whose card a recall opens on.
		var types: Array[String] = manager.types_of(units)
		var lead: Node3D = members[0] if units.is_empty() else units.filter(func(unit): return unit.scene_file_path == types[0])[0]
		show_image(tab,icon_name(lead))
		var parts: PackedStringArray = []
		if units.is_empty(): parts.append("%d building%s" % [members.size(),"" if members.size() == 1 else "s"])
		for type in types:
			var alike: Array = units.filter(func(unit): return unit.scene_file_path == type)
			parts.append("%d %s" % [alike.size(),object_name(alike[0])])
		tab.tooltip_text = "Group %s: %s
Click: select it; click again: centre on it.
%s" % [key,", ".join(parts),assign]
## The key a control group is on, as the Input Map has it.
static func group_key(index: int) -> String:
	for event in InputMap.action_get_events("control_group_%d" % index):
		if event is InputEventKey: return OS.get_keycode_string(event.physical_keycode if event.physical_keycode != KEY_NONE else event.keycode)
	return str(index)
## A click on a group tab selects the group, as its key does; a second click soon after centres the camera on it.
func pick_group(index: int) -> void:
	if game.spectating: return
	get_node("/root/SelectionManager").recall_group(index)
## A right-click on a group tab makes the selection that group, as Ctrl with its key does. With nothing selected it
## leaves the group as it is.
func _on_group_tab_input(event: InputEvent, index: int) -> void:
	if not (event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_RIGHT): return
	group_bar.get_node("Group%d" % index).accept_event()
	if game.spectating or current_selection().is_empty(): return
	get_node("/root/SelectionManager").save_group(index)
	game.notify("Group %s set." % group_key(index))
func selected_object() -> Node3D:
	var units := selected_units()
	# The primary unit (Tab steps it through the types, docs/HUD_HOTKEYS.md).
	if not units.is_empty(): return get_node("/root/SelectionManager").primary_of(units)
	var node = game.selected_building
	if not is_instance_valid(node) or not node.is_inside_tree(): return null
	# An enemy unit is shown read-only (docs/SELECTION_INSPECT.md).
	if node.is_in_group("units"): return node if node.team != "player" and node.health > 0 else null
	# So is a Forest or Coal tile, until it is cut or dug out (docs/CURSORS.md).
	if node.is_in_group("forest_cells") or node.is_in_group("coal_cells"): return node if node.remaining > 0 else null
	# A land mine, while it lies there and the viewer sees it (docs/MINES.md).
	if node.is_in_group("land_mines"): return node if node.health > 0 and node.is_visible_in_tree() else null
	return node if node.is_in_group("selectable_buildings") or node.is_in_group("construction_plans") else null
## Your selected buildings of the shown building's type (docs/SELECTION_INSPECT.md), the shown one first.
func same_buildings() -> Array[Node3D]:
	var nodes: Array[Node3D] = []
	if not is_instance_valid(shown): return nodes
	nodes.append(shown)
	if shown.get("team") != "player": return nodes
	var site: bool = shown.is_in_group("construction_plans")
	for node in game.building_selection():
		if node == shown or node.get("team") != "player" or node.scene_file_path != shown.scene_file_path: continue
		# Construction sites share one scene: a site goes with sites of the same building.
		if site and node.kind != shown.kind: continue
		nodes.append(node)
	return nodes
## Every building and site you have selected, the shown one first, whatever their types (docs/RALLY_POINTS.md).
func all_buildings() -> Array[Node3D]:
	if not is_instance_valid(shown) or shown.get("team") != "player": return same_buildings()
	return get_node("/root/SelectionManager").selected_buildings(game)
## Of those, the one whose production queue is shortest (the shown one on a tie): orders from the card go there,
## so several buildings share the work. Only buildings that can pay from a friendly Depot count.
## Expanded Storage goes to the selected Depot with the shortest queue that can take it (the shown one on a tie); only
## that Depot gains the room. With none that can, the shown one says why.
func research_storage() -> void:
	if not network.owned_selected() or not is_instance_valid(shown) or not shown.has_method("request_storage_research"): return
	var best: Node3D = null
	for node in same_buildings():
		if node.storage_research_blocker().is_empty() and (best == null or node.queue < best.queue): best = node
	(best if best != null else shown).request_storage_research()
func least_busy() -> Node3D:
	var best: Node3D = shown
	for node in same_buildings():
		if node.has_method("source_friendly") and not node.source_friendly(): continue
		if best.has_method("source_friendly") and not best.source_friendly(): best = node; continue
		if node.queue < best.queue: best = node
	return best
func selected_cargo() -> Node3D:
	var node = selected_object()
	return node if is_instance_valid(node) and node.is_in_group("units") and node.is_cargo_vehicle else null
func object_name(node: Node3D) -> String:
	if node.is_in_group("construction_plans"): return "%s site" % node.spec.title
	if node.is_in_group("mines"): return "Coal Mine" if node.get("on_coal") == true else "Iron Mine"
	if node.is_in_group("production_buildings"): return node.stats.display_name
	if node.is_in_group("keeps"): return "Keep" if node.name == "Keep" else "%s · Keep" % node.name
	if node.is_in_group("depots"): return "Depot" if node.name == "Depot" else "%s · Depot" % node.name
	if node.is_in_group("energy_generators"): return "%s · Generator" % node.name
	if node.is_in_group("hydro_dams"): return "Hydro Dam" if node.name == "HydroDam" else "%s · Hydro Dam" % node.name
	if node.is_in_group("rail_trains"): return "Train"
	if node.is_in_group("farms"): return "Farm" if node.name == "Farm" else "%s · Farm" % node.name
	if node.is_in_group("houses"): return "House" if node.name == "House" else "%s · House" % node.name
	if node.is_in_group("railheads"): return "Railhead" if node.name == "Railhead" else "%s · Railhead" % node.name
	if node.is_in_group("hearth_wains"): return "Hearth-Wain"
	if node.is_cargo_vehicle: return "Cargo Vehicle"
	if node.is_depot_truck: return "Depot Truck"
	if node.get("farmer") == true: return "Farmer"
	return node.unit_stats.display_name if node.unit_stats != null else "Deforester"
func nearest_depot(node: Node3D) -> Node3D:
	var nearest: Node3D
	var distance := INF
	for depot in get_tree().get_nodes_in_group("depots"):
		var d: float = node.global_position.distance_to(depot.global_position)
		if depot.team == node.team and d < distance: nearest = depot; distance = d
	return nearest
func _process(_delta: float) -> void:
	update_housing(_delta)
	update_hubs(_delta)
	var manager = get_node("/root/SelectionManager")
	$SelectionBox.visible = manager.selecting and manager.drag_distance >= 6.0
	var rect := Rect2(manager.start_pos,manager.end_pos-manager.start_pos).abs()
	# A Fell box (docs/FELL.md) shows in the same outline.
	if game.fell_dragging and game.fell_drag_from.distance_to(game.fell_drag_to) >= game.FELL_DRAG:
		$SelectionBox.visible = true
		rect = Rect2(game.fell_drag_from,game.fell_drag_to-game.fell_drag_from).abs()
	$SelectionBox.position = rect.position
	$SelectionBox.size = rect.size
	desired_buttons.clear()
	tile_costs.clear()
	_staging += 1
	update_contents()
	var units := selected_units()
	if units.size() > 1 and not global_build_open:
		commands.get_node("Title").text = "%d FRIENDLY UNITS SELECTED" % units.size()
		hint_text = "Right-click moves the group. Commands apply where each unit supports them; the card and stats show the outlined unit. Click a portrait to select only that unit, Shift-click to remove it. Ctrl-click keeps only that type, Ctrl+Shift-click removes that type. Tab and Shift+Tab step the card through the types."
	var group: Array[Node3D] = []
	var buildings: Array[Node3D] = []
	if units.is_empty() and not global_build_open:
		group = same_buildings()
		buildings = all_buildings()
	if buildings.size() > group.size():
		commands.get_node("Title").text = "%d BUILDINGS SELECTED" % buildings.size()
		hint_text = "Right-click sets one rally point for every selected building that trains units, finished or still being built. The card shows the outlined building; its orders go to the selected buildings of its type. Click a portrait to keep only that building, Shift-click to remove it, Ctrl-click to keep only its type. Shift-click a building to add or remove it; a box with none of your units in it selects your buildings."
		update_portraits(buildings)
	elif group.size() > 1:
		commands.get_node("Title").text = "%d %s SELECTED" % [group.size(),object_name(group[0]).to_upper()]
		hint_text = "Production goes to the selected building with the shortest queue. Power, rally points and generator settings apply to all of them. Click a portrait to keep only that building, Shift-click to remove it. Double-click a building selects your others of its type on screen; Shift-click adds or removes one."
		update_portraits(group)
	else: update_portraits(units)
	_end_staging()
	update_control_groups()
	# A spectator only inspects (docs/MAIN_MENU.md): no commands, no Build page.
	if game.spectating:
		desired_buttons.clear()
		hint_text = "Spectating: click anything to inspect it. Esc opens the menu."
	$Bottom/Body/Header/GlobalBuild.visible = not game.spectating
	# Apply final visibility once. Hiding a pressed button cancels its GUI gesture.
	for button in card.get_children():
		if button is Button: button.visible = desired_buttons.has(str(button.name))
	for column in [info,context]:
		if column.tooltip_text != hint_text: column.tooltip_text = hint_text
	var prompt := pick_prompt()
	pick.visible = not prompt.is_empty()
	if pick.visible:
		card.visible = false; build_menu.visible = false
		if pick.get_node("Prompt").text != prompt: pick.get_node("Prompt").text = prompt
	# Load is a page of tiles. Its instructions and the manifest sit in the Context column. The Depot's
	# Make crates page uses the same tiles, without Clear or the manifest.
	var loading: bool = pick.visible and (game.pending_unit_command == "load" or balloon_keep() != null)
	var crating: bool = pick.visible and crate_page_open
	load_tiles.visible = loading or crating
	load_tiles.get_node("Clear").visible = loading
	pick.get_node("Prompt").visible = not (loading or crating)
	manifest_panel.visible = loading
	if loading: update_manifest_panel()
	if crating: update_crate_page()
	# The camera lets the map's edge scroll up past the bottom panel instead of stopping behind it.
	var rig = game.get_node_or_null("CameraRig")
	if rig != null and not is_equal_approx(rig.screen_bottom_inset,$Bottom.size.y): rig.screen_bottom_inset = $Bottom.size.y
	# B opens the build page; there, B is Barracks.
	$Bottom/Body/Header/GlobalBuild.disabled = global_build_open
	place_tiles()
	if build_menu.visible: place_build_tiles()
	# Only rebound keys can put two tiles shown together on one key.
	if game_settings != null and not game_settings.hotkeys.is_empty():
		for panel in key_panels(): if panel.is_visible_in_tree(): mark_key_clashes(panel)
	update_tip()
	update_depot_panels()
	if game.spectating:
		depot_panel.visible = false
		production_panel.visible = false
	update_feed()
	update_guide()
## The player's Depot whose panels show for the selected object: the Depot itself, the Depot a Generator or
## production building uses, or else the nearest of your Depots whose range covers the selected building,
## mine or plan. Units and other sides' buildings show none.
func context_depot(node: Node3D) -> Node3D:
	if not is_instance_valid(node): return null
	if node.is_in_group("depots"): return node if node.team == "player" and node.health > 0 else null
	if not (node.is_in_group("energy_generators") or node.is_in_group("hydro_dams") or node.is_in_group("production_buildings") or node.is_in_group("mines") or node.is_in_group("construction_plans")): return null
	if not node.is_in_group("mines") and node.get("team") != null and node.team != "player": return null
	var own = node.get("assigned_depot")
	if is_instance_valid(own) and own.team == "player" and own.health > 0: return own
	var best: Node3D = null
	for depot in get_tree().get_nodes_in_group("depots"):
		if depot.team != "player" or depot.health <= 0 or not SupplySource.covers(depot,node.global_position,"player"): continue
		if best == null or depot.global_position.distance_to(node.global_position) < best.global_position.distance_to(node.global_position): best = depot
	return best
func update_depot_panels() -> void:
	# The shown object may have been destroyed since update_contents last ran.
	var depot := context_depot(shown if is_instance_valid(shown) else null)
	var is_keep := depot != null and depot.is_in_group("keeps")
	update_production_panel(depot)
	depot_panel.visible = depot != null and not is_keep
	storage_panel.visible = depot != null
	# Top right: the storage panel in the corner with the housing plaque beside it, then the alert feed under both.
	var feed_top: float = maxf(FEED_TOP,stack_top([$HousingPanel,storage_panel]))
	if not is_equal_approx(feed.offset_top,feed_top): feed.offset_top = feed_top
	if depot == null:
		panel_depot = null
		return
	# Top left: under the hub pills and the play-test panel.
	var panel_top: float = stack_top([hub_ribbon,get_node_or_null("PlaytestPanel")])
	if not is_equal_approx(depot_panel.offset_top,panel_top): depot_panel.offset_top = panel_top
	var body = depot_panel.get_node("Body")
	body.get_node("Title").text = "%s · ENERGY" % str(depot.name).to_upper()
	# The bar fills towards the energy ceiling, where the Generators pause; with no ceiling, the storage.
	var cap: int = mini(depot.energy_ceiling,depot.storage_capacity)
	body.get_node("Stock/Value").text = "%s / %s E" % [grouped(depot.energy),grouped(cap)]
	var bar: ProgressBar = body.get_node("StockBar")
	bar.max_value = maxf(cap,1.0)
	bar.value = minf(depot.energy,cap)
	var ceiling: HSlider = body.get_node("CeilingSlider")
	var coal: HSlider = body.get_node("CoalSlider")
	ceiling.max_value = depot.storage_capacity
	coal.max_value = depot.COAL_RESERVE_MAX
	# The sliders write straight to the Depot with the same steps, so following the Depot each frame never
	# pulls back a drag, and shows changes made elsewhere.
	panel_depot = depot
	if ceiling.value != depot.energy_ceiling: ceiling.set_value_no_signal(depot.energy_ceiling)
	if coal.value != depot.coal_reserve: coal.set_value_no_signal(depot.coal_reserve)
	body.get_node("Ceiling/Value").text = "No ceiling" if depot.energy_ceiling >= depot.storage_capacity else "%s E" % grouped(depot.energy_ceiling)
	body.get_node("Coal/Value").text = grouped(depot.coal_reserve)
	# Generators and the Hydro Dams banking into this Depot, all together.
	var sources: Array[Node3D] = depot.energy_sources()
	var rate: float = depot.generation_rate()
	body.get_node("Banking/Value").text = "+%.1f E/s" % rate if rate > 0 else ("0 E/s" if not sources.is_empty() else "No Generators")
	# Stopped: say why, from the first Generator or Dam.
	var note := ""
	if sources.is_empty(): note = "Build a Generator in this Depot's range to bank energy here."
	elif rate <= 0: note = sources[0].describe_state()
	var note_label: Label = body.get_node("Note")
	note_label.visible = not note.is_empty()
	note_label.text = note
	show_storage("%s storage" % depot.name,depot.stockpile,storage_panel.get_node("Storage"))
	# A full Keep makes every drop-off wait (docs/ROUND3_PLAYTEST_FIXES.md); a Depot has no ceiling short of its
	# storage. Shown or hidden once: showing it and then hiding it laid the panel out again every frame.
	var full: Label = storage_panel.get_node("Storage/Full")
	var is_full: bool = depot.raw_ceiling_reached()
	if full.visible != is_full: full.visible = is_full
## Your production building's power slider, under the Depot panel (docs/PRODUCTION_POWER.md).
func update_production_panel(depot: Node3D) -> void:
	var building: Node3D = shown if is_instance_valid(shown) and shown.is_in_group("production_buildings") and shown.team == "player" and not shown.stats.unit_scenes.is_empty() and shown.stats.max_power > 1.0 else null
	production_panel.visible = building != null
	panel_building = building
	if building == null: return
	# Under the Depot panel when it shows, which sizes itself a frame after its contents change; else under the hub
	# pills and the play-test panel.
	var top: float = stack_top([hub_ribbon,get_node_or_null("PlaytestPanel"),depot_panel if depot != null else null])
	if not is_equal_approx(production_panel.offset_top,top): production_panel.offset_top = top
	var body = production_panel.get_node("Body")
	body.get_node("Title").text = "%s · PRODUCTION SPEED" % building.stats.display_name.to_upper()
	var slider: HSlider = body.get_node("PowerSlider")
	slider.max_value = building.stats.max_power
	slider.step = building.stats.power_step
	if slider.value != building.power: slider.set_value_no_signal(building.power)
	body.get_node("Power/Value").text = "%.1fx %s" % [building.power,"pace" if depot != null and depot.is_in_group("keeps") else "energy"]
	# What the power means for the unit printing now, or the building's first unit.
	var scene: PackedScene = building.pending[0] if not building.pending.is_empty() else building.stats.unit_scenes[0]
	var unit = building.unit_stats_for(scene)
	var note := "%s: %s s for %s F (base %s s, %s F)" % [unit.display_name,_seconds(building.seconds_at_power(scene)),grouped(unit.food_cost),_seconds(unit.build_seconds),grouped(unit.food_cost)] if unit.food_cost > 0 else "%s: %s s for %s E (base %s s, %s E)" % [unit.display_name,_seconds(building.seconds_at_power(scene)),grouped(building.energy_at_power(scene)),_seconds(unit.build_seconds),grouped(unit.energy_cost)]
	if building.power_starved: note += "\nThe Depot is short of energy: printing at 1x."
	body.get_node("Note").text = note
static func _seconds(value: float) -> String:
	return ("%.1f" % value).trim_suffix(".0")
# A Knights side's housing is shared by every Keep and House, so a plaque at the top right shows it whatever is
# selected (docs/PLAYTEST_FIXES_NOV29.md, docs/HUD_CONSOLE.md): housing's icon, as in the hints' costs, then "23 / 44"
# (docs/RESOURCE_ICONS.md). Amber when full. A side without Keeps (the Cyborgs) shows its net energy there instead, and
# both sides their upgrade levels: the side plaque (docs/HUD_EXTRAS.md). Hidden while spectating.
# It sits beside the storage panel's corner and keeps its place while that is hidden; the alert feed stacks under both.
# The play-test panel stacks under the hub pills at the top left.
func update_housing(delta: float) -> void:
	var panel: Control = $HousingPanel
	var playtest: Control = get_node_or_null("PlaytestPanel")
	if playtest != null:
		var top := stack_top([hub_ribbon])
		if not is_equal_approx(playtest.offset_top,top): playtest.offset_top = top
	_housing_wait -= delta
	if _housing_wait > 0.0: return
	_housing_wait = HOUSING_EVERY
	var label: Label = panel.get_node("Row/Text")
	var icon: TextureRect = panel.get_node("Row/Icon")
	# The side plaque (docs/HUD_EXTRAS.md): housing for a Knights side, net energy for the Cyborgs, and the side's
	# attack and armour upgrade levels for both.
	var show: bool = not game.spectating
	if panel.visible != show: panel.visible = show
	if not show: return
	var knights: bool = KnightHousing.applies(get_tree(),"player")
	var tips: PackedStringArray = []
	update_side_tiers(panel,knights,tips)
	_stage_plain(panel.get_node("Row/Energy"),not knights)
	if not knights: tips.insert(0,update_net_energy(panel.get_node("Row/Energy")))
	_stage_plain(label,knights)
	_stage_plain(icon,knights)
	if not knights:
		var side_tip := "\n".join(tips)
		if panel.tooltip_text != side_tip: panel.tooltip_text = side_tip
		return
	var used: int = KnightHousing.used(get_tree(),"player")
	var cap: int = KnightHousing.cap(get_tree(),"player")
	var text := "%d / %d" % [used,cap]
	if label.text != text: label.text = text
	var full: bool = used >= cap
	var colour: Color = HOUSING_FULL if full else GLYPH_TINT
	tint(label,"font_color",colour)
	var icon_colour: Color = HOUSING_FULL if full else CostLine.HOUSING_COLOR
	if icon.self_modulate != icon_colour: icon.self_modulate = icon_colour
	var r := KnightHousing.rules()
	var tip := "Housing for your whole side: each Keep gives %d, each House inside a Keep's range %d. Forester and Warhound take 1, Marines and Sentinel 2, Azure Dragon 4; units in training count too." % [r.keep_room,r.house_room]
	if full: tip += "\nFull: build a House inside a Keep's range to train more."
	tips.insert(0,tip)
	tip = "\n".join(tips)
	if panel.tooltip_text != tip: panel.tooltip_text = tip
## Shows or hides a plaque part only when that changes.
static func _stage_plain(control: Control, show: bool) -> void:
	if control.visible != show: control.visible = show
const ROMAN := ["–","I","II","III"]
const TIER_NONE := Color(0.55,0.52,0.45)
## The side's upgrade levels on the plaque: Arms and Mail for the Knights; Infantry and Vehicle Weapons and Armour for
## the Cyborgs, each pair after its kind's picture (docs/UPGRADES.md). Adds each line's words to `tips`.
func update_side_tiers(panel: Control, knights: bool, tips: PackedStringArray) -> void:
	var pairs := [["Infantry",Upgrades.ARMS,Upgrades.MAIL]] if knights else [["Infantry",Upgrades.INFANTRY_WEAPONS,Upgrades.INFANTRY_ARMOUR],["Vehicles",Upgrades.VEHICLE_WEAPONS,Upgrades.VEHICLE_ARMOUR]]
	_stage_plain(panel.get_node("Row/Vehicles"),not knights)
	_stage_plain(panel.get_node("Row/Infantry/Kind"),not knights)
	_stage_plain(panel.get_node("Row/Vehicles/Kind"),not knights)
	var words: PackedStringArray = []
	for pair in pairs:
		var box: Control = panel.get_node("Row/"+pair[0])
		for part in [["Weapons",pair[1]],["Armour",pair[2]]]:
			var level: int = Upgrades.level(game,"player",part[1])
			var text: Label = box.get_node(part[0]+"Text")
			if text.text != ROMAN[level]: text.text = ROMAN[level]
			tint(text,"font_color",GLYPH_TINT if level > 0 else TIER_NONE)
			words.append("%s %d/%d" % [str(part[1]).capitalize(),level,Upgrades.LEVELS])
	tips.append("Upgrades for your whole side, researched at the %s: %s." % ["Forge" if knights else "Foundry"," · ".join(words)])
## The Cyborgs' net energy on the plaque: what every Generator and Hydro Dam of your side banks now, a second. Returns
## its hint.
func update_net_energy(box: Control) -> String:
	var rate := 0.0
	var sources := 0
	for group in ["energy_generators","hydro_dams"]:
		for node in get_tree().get_nodes_in_group(group):
			if node.get("team") != "player" or node.health <= 0 or not node.has_method("output_rate"): continue
			sources += 1
			rate += node.output_rate()
	var text := "+%.1f E/s" % rate if rate > 0 else "0 E/s"
	var label: Label = box.get_node("Text")
	if label.text != text: label.text = text
	tint(label,"font_color",GLYPH_TINT if rate > 0 else TIER_NONE)
	return "Energy your whole side banks now: %s from %d Generator%s and Hydro Dam%s. Each Depot's panel shows its own." % [text,sources,"" if sources == 1 else "s","" if sources == 1 else "s"]
## Where the next panel at the top left starts: under the lowest of `above` that shows, else at the top.
## Your hubs at the top left (docs/HUD_READOUTS.md): a pill for each of your Keeps, Depots, pitched Hearth-Wains and
## deployed Cargo trucks (docs/HUD_EXTRAS.md), in that order, with its picture and how full its storage is (a
## Hearth-Wain: its Food). The pill's edge is gold while the hub is selected, red while it is under attack, amber when
## its storage is nearly full. A red coal lump at its end says something it pays for is short of Coal (`coal_shortage`). Click selects the hub; a double click also takes the camera there. In the top left corner (the
## housing plaque is at the top right); the play-test, Depot and production panels stack under it. Hidden while
## spectating.
const HUB_EDGE := Color(0.55,0.47,0.33)
const HUB_SELECTED := Color(0.95,0.78,0.42)
var hub_nodes: Array[Node3D] = []
var _hubs_wait := 0.0
func player_hubs() -> Array[Node3D]:
	var keeps: Array[Node3D] = []
	var depots: Array[Node3D] = []
	var wains: Array[Node3D] = []
	for node in get_tree().get_nodes_in_group("depots"):
		if node.get("team") != "player" or node.health <= 0 or node.is_queued_for_deletion() or node.is_in_group("hearth_wains"): continue
		if node.is_in_group("keeps"): keeps.append(node)
		else: depots.append(node)
	for wain in get_tree().get_nodes_in_group("hearth_wains"):
		if wain.get("team") == "player" and wain.health > 0 and not wain.is_queued_for_deletion() and wain.pitched(): wains.append(wain)
	var trucks: Array[Node3D] = []
	for truck in get_tree().get_nodes_in_group("mobile_supplies"):
		if truck.get("team") != "player" or truck.is_in_group("hearth_wains") or truck.is_in_group("rail_trains"): continue
		if truck.deployed and truck.health > 0 and not truck.is_queued_for_deletion(): trucks.append(truck)
	var hubs: Array[Node3D] = []
	for list in [keeps,depots,wains,trucks]:
		list.sort_custom(func(a,b): return str(a.name).naturalnocasecmp_to(str(b.name)) < 0)
		hubs.append_array(list)
	return hubs
## One hub's pill: its picture, fill and edge, and the hint over it.
func hub_pill(hub: Node3D) -> Dictionary:
	var attacked: bool = game.recently_attacked(hub)
	var text := ""
	var state := ""
	var full := false
	if hub.is_in_group("hearth_wains"):
		text = grouped(hub.food)
		state = "Food %s" % grouped(hub.food)
	else:
		var stock: ResourceStockpile = hub.stockpile
		var held := stock.total()+stock.reserved
		text = "%d%%" % roundi(100.0*held/maxi(1,stock.capacity))
		state = "storage %s / %s" % [grouped(held),grouped(stock.capacity)]
		if held >= stock.capacity*MapOverlay.STORAGE_WARNING:
			full = true
			state += " · nearly full"
	if attacked: state += " · under attack"
	if hub.is_in_group("mobile_supplies") and not hub.is_in_group("hearth_wains"): state += " · deployed"
	var coal := coal_shortage(hub)
	if not coal.is_empty(): state += "\nShort of Coal: " + coal
	var selected: bool = hub == game.selected_building or (hub.is_in_group("units") and hub.get("is_selected") == true)
	var edge := HUB_SELECTED if selected else (MapOverlay.RED if attacked else (MapOverlay.AMBER if full else HUB_EDGE))
	return {picture = unit_image(icon_name(hub)), text = text, edge = edge, badge = MapOverlay.RESOURCE_ICONS[&"coal"] if not coal.is_empty() else null, badge_tint = MapOverlay.RED, tip = "%s · %s\nClick: select it · Double-click: go there" % [object_name(hub),state]}
## What `hub` pays for that is short of Coal, in words, or "": its Generators waiting for coal fuel (or for the coal it
## keeps for vehicles), braziers with no Coal to burn, and queues waiting for Coal, its own included.
func coal_shortage(hub: Node3D) -> String:
	var reasons: Array[String] = []
	var generators := 0
	for generator in get_tree().get_nodes_in_group("energy_generators"):
		if generator.get("assigned_depot") != hub or generator.health <= 0: continue
		var state: String = generator.describe_state()
		if state.begins_with("Waiting") and (state.contains("coal") or state.contains("either")): generators += 1
	if generators > 0: reasons.append("%d Generator%s waiting for coal" % [generators,"" if generators == 1 else "s"])
	var braziers := 0
	var queues := 0
	for building in get_tree().get_nodes_in_group("production_buildings"):
		if building.get("assigned_depot") != hub or building.health <= 0: continue
		if building.brazier_starved: braziers += 1
		if str(building.waiting_for).to_lower().contains("coal"): queues += 1
	if str(hub.get("waiting_for")).to_lower().contains("coal"): queues += 1
	if braziers > 0: reasons.append("%d brazier%s unlit" % [braziers,"" if braziers == 1 else "s"])
	if queues > 0: reasons.append("%d queue%s waiting" % [queues,"" if queues == 1 else "s"])
	return ", ".join(reasons)
func update_hubs(delta: float) -> void:
	if not hub_ribbon.position.is_equal_approx(Vector2(12,12)): hub_ribbon.position = Vector2(12,12)
	_hubs_wait -= delta
	if _hubs_wait > 0.0: return
	_hubs_wait = HOUSING_EVERY
	hub_nodes = player_hubs() if not game.spectating else ([] as Array[Node3D])
	var pills: Array = []
	for hub in hub_nodes: pills.append(hub_pill(hub))
	hub_ribbon.show_pills(pills)
	if hub_ribbon.size != hub_ribbon.get_combined_minimum_size(): hub_ribbon.size = hub_ribbon.get_combined_minimum_size()
	if hub_ribbon.visible != not pills.is_empty(): hub_ribbon.visible = not pills.is_empty()
## A hub pill clicked: that hub alone is selected; a double click also takes the camera there.
func select_hub(index: int, double: bool) -> void:
	if game.spectating or index >= hub_nodes.size() or not is_instance_valid(hub_nodes[index]): return
	select_only(hub_nodes[index],double)
	_hubs_wait = 0.0
## Selects `node` alone, a unit or a building; `double` also takes the camera there.
func select_only(node: Node3D, double: bool) -> void:
	var manager = get_node("/root/SelectionManager")
	for unit in selected_units(): unit.set_selected(false)
	if node.is_in_group("units"):
		node.set_selected(true)
		manager.selection_changed(node)
	else:
		var picked: Array[Node3D] = [node]
		manager.selection_changed(node,picked)
	if double: game.get_node("CameraRig").focus_position(node.global_position)
## A building's line clicked (docs/HUD_EXTRAS.md): that building alone is selected; a double click also goes there.
func select_row(index: int, double: bool) -> void:
	if game.spectating or index >= row_nodes.size() or not is_instance_valid(row_nodes[index]): return
	select_only(row_nodes[index],double)
func stack_top(above: Array) -> float:
	var top := 12.0
	for control in above:
		if control != null and control.visible: top = maxf(top,control.position.y+control.size.y+PANEL_GAP)
	return top
# Fuel and cargo bars under health. Fuel turns amber when low and red when empty.
func update_bars(node: Node3D) -> void:
	if node.fuel_active():
		var fuel_bar: ProgressBar = bars.get_node("Fuel")
		fuel_bar.max_value = node.fuel_rules.reserve_capacity
		fuel_bar.value = node.fuel
		var fuel_colour := Color(0.95,0.3,0.25) if node.fuel <= 0 else (Color(1,0.72,0.2) if node.fuel_low() else Color(0.4,0.85,0.45))
		var fuel_fill: StyleBoxFlat = fuel_bar.get_theme_stylebox("fill")
		if fuel_fill.bg_color != fuel_colour: fuel_fill.bg_color = fuel_colour
		bars.get_node("FuelLabel").text = "Tank fuel" if node.is_cargo_vehicle else "Fuel"
		bars.get_node("FuelValue").text = "%.0f / %.0f" % [node.fuel,node.fuel_rules.reserve_capacity]
		for id in ["FuelLabel","Fuel","FuelValue"]: _stage(bars.get_node(id),true)
	var capacity := 0
	var carried := 0
	if node.can_gather and not node.is_cargo_vehicle: capacity = node.carry_capacity; carried = node.cargo
	if capacity > 0:
		var cargo_bar: ProgressBar = bars.get_node("Cargo")
		cargo_bar.max_value = capacity
		cargo_bar.value = carried
		bars.get_node("CargoValue").text = "%d / %d%s" % [carried,capacity," "+str(node.cargo_kind) if carried > 0 else ""]
		for id in ["CargoLabel","Cargo","CargoValue"]: _stage(bars.get_node(id),true)
	# A Grail Sentinel's mana (docs/SENTINEL_MANA.md): what it heals and casts from.
	if node.can_heal and node.med_reserve_capacity > 0:
		var mana_bar: ProgressBar = bars.get_node("Mana")
		mana_bar.max_value = node.med_reserve_capacity
		mana_bar.value = node.med_reserve
		bars.get_node("ManaValue").text = "%d / %d" % [node.med_reserve,node.med_reserve_capacity]
		for id in ["ManaLabel","Mana","ManaValue"]: _stage(bars.get_node(id),true)
const DEPOT_PRODUCTS := {"infantry":"Deforester","truck":"Depot truck","cargo":"Cargo vehicle","train":"Train","forester_maiden":"Forester Maiden","warhound":"Warhound","sky_pavilion":"Sky-Pavilion"}
## Rendered pictures of the units and buildings (docs/HUD_RENDERS.md), made by scripts/tools/render_hud_images.gd.
const RENDER_PATH := "res://assets/ui/renders/%s.png"
const PORTRAIT_PATH := "res://assets/ui/portraits/%s.png"
## Portraits composed for the frame itself, which fill it and trim to fit (docs/UNIT_PORTRAITS.md); every other
## portrait is a render, shown whole and centred (docs/HUD_RENDERS.md).
const COMPOSED_PORTRAITS := ["infantry","motorcycle"]
## Animated portraits (PortraitClips) played over the still one, by the same id: the Deforester's so far.
const PORTRAIT_CLIPS_PATH := "res://assets/ui/portraits/%s_clips.tres"
const GLYPH_TINT := Color(0.855,0.69,0.4)
func set_icon(id: String) -> void:
	if _staging > 0: _wanted_icon = id; _icon_staged = true; return
	_show_icon(id)
func _show_icon(id: String) -> void:
	var icon: TextureRect = info.get_node("Head/Icon")
	if id.is_empty(): icon.texture = null; return
	icon.texture = unit_image(id)
	# A render keeps its own colours; a glyph takes the HUD's gold.
	icon.modulate = Color.WHITE if has_render(id) else GLYPH_TINT
## A unit's or building's render where there is one, else its glyph.
func unit_image(id: String) -> Texture2D:
	var key := "image:"+id
	if not _icons.has(key): _icons[key] = load(RENDER_PATH % id) if has_render(id) else load("res://assets/ui/icons/%s.svg" % glyph_name(id))
	return _icons[key]
func has_render(id: String) -> bool:
	return ResourceLoader.exists(RENDER_PATH % id)
## The glyph for an id with no render, or for one with no glyph of its own.
static func glyph_name(id: String) -> String:
	if id in ["barracks","tank_factory"]: return "factory"
	if id == "pithead": return "mine"
	return id if ResourceLoader.exists("res://assets/ui/icons/%s.svg" % id) else "infantry"
## The shown unit's or building's portrait in the Ornament frame, a render from assets/ui/portraits
## (docs/UNIT_PORTRAITS.md); the frame's emblem where there is none.
func update_portrait(node) -> void:
	var frame: TextureRect = $Bottom/Body/Row/Ornament/Portrait
	var path := ""
	var id := ""
	if is_instance_valid(node) and (node.is_in_group("units") or node.is_in_group("selectable_buildings")):
		id = icon_name(node)
		# The Arthurian units have portraits by their unit id.
		var unit_id := str(node.unit_stats.unit_id) if node.is_in_group("units") and node.get("unit_stats") != null else ""
		if not unit_id.is_empty() and unit_id != id and ResourceLoader.exists(PORTRAIT_PATH % unit_id): id = unit_id
		path = PORTRAIT_PATH % id
	elif is_instance_valid(node) and node.is_in_group("land_mines"):
		id = "land_mine"
		path = PORTRAIT_PATH % id
	if path.is_empty() or not ResourceLoader.exists(path): frame.visible = false; return
	frame.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED if COMPOSED_PORTRAITS.has(id) else TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	if not _icons.has(path): _icons[path] = load(path)
	frame.texture = _icons[path]
	frame.visible = true
	# Its animated portrait, where it has one, plays over the still; it carries on when another of the type is shown.
	var clip_path := PORTRAIT_CLIPS_PATH % id
	if not _icons.has(clip_path): _icons[clip_path] = load(clip_path) if ResourceLoader.exists(clip_path) else null
	var clip: Control = frame.get_node("Clip")
	clip.clips = _icons[clip_path]
	clip.visible = clip.clips != null
## Across the foot of the portrait (docs/HUD_EXTRAS.md): the outlined unit's name, with "×6" when six of its type are
## selected, then its weapons and armour levels (I to III, a dim "–" for none) while it has any upgrade. Shown for a
## unit with a portrait when more of its type are selected or it has an upgrade; never for a building.
func update_caption(node) -> void:
	var caption: Control = $Bottom/Body/Row/Ornament/Caption
	var portrait: Control = $Bottom/Body/Row/Ornament/Portrait
	if not is_instance_valid(node) or not node.is_in_group("units") or not portrait.visible:
		_stage(caption,false)
		return
	var count := 0
	if node.get("team") == "player":
		for unit in selected_units():
			if unit.scene_file_path == node.scene_file_path: count += 1
	count = maxi(count,1)
	var attack := Upgrades.attack_level(node)
	var armour := Upgrades.armour_level(node)
	var upgraded := attack > 0 or armour > 0
	_stage(caption,count > 1 or upgraded)
	if count <= 1 and not upgraded: return
	var row: Control = caption.get_node("Row")
	_set_text(row.get_node("Name"),object_name(node)+(" ×%d" % count if count > 1 else ""))
	for part in [["Weapons",attack],["Armour",armour]]:
		_stage_plain(row.get_node(part[0]),upgraded)
		var text: Label = row.get_node(part[0]+"Text")
		_stage_plain(text,upgraded)
		_set_text(text,ROMAN[mini(part[1],3)])
		tint(text,"font_color",GLYPH_TINT if part[1] > 0 else TIER_NONE)
	var tips: PackedStringArray = []
	if count > 1: tips.append("%d of this type selected; the card shows its commands." % count)
	if upgraded: tips.append("Upgrades: %s" % Upgrades.summary(node))
	var tip := "\n".join(tips)
	if caption.tooltip_text != tip: caption.tooltip_text = tip
## The icon a construction site shows, by plan kind, where it differs from the kind.
const SITE_ICONS := {&"temple_of_science": "temple", &"iron_mine": "pithead", &"coal_mine": "pithead"}
func icon_name(node: Node) -> String:
	# A construction site shows the building it becomes.
	if node.is_in_group("construction_plans"): return SITE_ICONS.get(node.kind,str(node.kind))
	# A Keep is in the depots group too, but has its own model.
	if node.is_in_group("keeps"): return "keep"
	if node.is_in_group("depots"): return "depot"
	if node.is_in_group("farms"): return "farm"
	if node.is_in_group("houses"): return "house"
	if node.is_in_group("railheads"): return "railhead"
	if node.is_in_group("mines"): return "mine" if str(node.scene_file_path).ends_with("site_mine.tscn") else "pithead"
	if node.is_in_group("research_buildings"):
		# The Foundry and Forge have their own models (docs/FOUNDRY_MODEL.md, docs/FORGE_MODEL.md).
		var building_id := str(node.stats.building_id) if node.get("stats") != null else ""
		return building_id if building_id in ["foundry","forge"] else "temple"
	if node.is_in_group("production_buildings"):
		# The Knights' Chapterhouse and Dragon Yard have models of their own; a Barracks and a Tank Factory are told
		# apart by their scenes.
		var production_id := str(node.stats.building_id) if node.get("stats") != null else ""
		if production_id in ["chapterhouse","dragon_yard"]: return production_id
		return "barracks" if str(node.scene_file_path).ends_with("barracks.tscn") else "tank_factory"
	if node.is_in_group("energy_generators"): return "generator"
	if node.is_in_group("hydro_dams"): return "hydro_dam"
	if node.is_in_group("rail_trains"): return "knights_train" if node.get("coal_fuelled") == true else "train"
	if node.is_in_group("hearth_wains"): return "hearth_wain"
	if node.get("is_cargo_vehicle"): return "cargo"
	if node.get("is_depot_truck"): return "truck"
	return str(node.unit_stats.unit_id) if node.get("unit_stats") != null else "infantry"
func team_label(node: Node) -> String:
	return str(node.team).capitalize()
func grouped(value: int) -> String:
	var digits := str(absi(value))
	var out := ""
	for i in digits.length():
		if i > 0 and (digits.length()-i) % 3 == 0: out += ","
		out += digits[i]
	return ("-" if value < 0 else "")+out
# One storage bar split by resource against capacity, with a legend of exact amounts.
func show_storage(title: String, stockpile: ResourceStockpile, section: Control = null) -> void:
	if section == null: section = info.get_node("Storage")
	_stage(section,true)
	section.get_node("Head/Label").text = title
	section.get_node("Legend").visible = true
	section.get_node("Head/Value").text = "%s / %s" % [grouped(stockpile.total()+stockpile.reserved),grouped(stockpile.capacity)]
	var segments = section.get_node("Track/Segments")
	# A Keep holds no Energy, so its storage doesn't list it (asked for on 2026-11-29).
	var keep: bool = (is_instance_valid(shown) and shown.is_in_group("keeps")) or (section == storage_panel.get_node("Storage") and is_instance_valid(panel_depot) and panel_depot.is_in_group("keeps"))
	for kind in RESOURCE_KINDS:
		var amount := stockpile.amount(kind)
		var segment: Control = segments.get_node(str(kind).capitalize())
		segment.visible = amount > 0
		segment.size_flags_stretch_ratio = maxf(amount,0.001)
		var entry := section.get_node("Legend/%s" % str(kind).capitalize())
		if kind == &"energy": entry.visible = amount > 0 or not keep
		if kind == &"food":
			entry.visible = amount > 0 or keep
		# The resource's icon, then the amount (docs/RESOURCE_ICONS.md); the entry's hint names it.
		_set_text(entry.get_node("Amount"),grouped(amount))
	var crates_segment: Control = segments.get_node("Crates")
	crates_segment.visible = stockpile.reserved > 0
	crates_segment.size_flags_stretch_ratio = maxf(stockpile.reserved,0.001)
	var free: Control = segments.get_node("Free")
	free.visible = stockpile.space() > 0
	free.size_flags_stretch_ratio = maxf(stockpile.space(),0.001)
## What a waiting job is short of, short enough to fit the progress line beside its name: "90 energy" for "90 more
## energy". The building's own line and the slot's hint keep the whole words.
static func short_wait(words: String) -> String:
	return words.replace(" more ", " ")
## A Keep's or Depot's job in progress and its queue: the time left, or what the head job waits for.
func show_hub_queue(node: Node3D, verb: String) -> void:
	var denom: float = maxf(0.1,node.current_seconds())
	var ratio: float = node.progress/denom
	var waiting: bool = not node.waiting_for.is_empty()
	var value := short_wait(node.waiting_for) if waiting else "%d%% · %s s left" % [roundi(ratio*100),_seconds(ceilf(maxf(0.0,denom-node.progress)))]
	show_progress(("Waiting · " if waiting else verb)+hub_job_name(node,node.pending[0]),value,ratio)
	var jobs: Array = []
	for kind in node.pending:
		var id: String = "knights_train" if kind == "train" and node.is_in_group("keeps") else str(kind)
		# Expanded Storage (docs/DEPOT_STORAGE.md) shows the Depot or Keep it is for.
		if kind == node.STORAGE_JOB: id = "keep" if node.is_in_group("keeps") else "depot"
		jobs.append([id,hub_job_name(node,kind)])
	show_queue(node,jobs,node.queue_limit,ratio)
## A Depot's or Keep's queued job by name: a product, or Expanded Storage (docs/DEPOT_STORAGE.md).
func hub_job_name(node: Node3D, kind: String) -> String:
	if kind == node.STORAGE_JOB and node.storage_entry() != null: return node.storage_entry().display_name
	return DEPOT_PRODUCTS.get(kind,kind.capitalize())
## The queue strip under the progress bar (docs/PRODUCTION_QUEUE.md): `jobs` is each queued job's [picture id, name],
## head first. Only the head is paid for, once it starts; a job not paid for yet can be taken out with a click.
## `status` is the status pills after the slots (`work_status`).
func show_queue(node: Node3D, jobs: Array, limit: int, ratio: float, status: Array = []) -> void:
	queue_building = node
	_stage(queue_strip,true)
	var own: bool = node.team == "player" and not game.spectating
	var slots: Array = []
	for i in jobs.size():
		var cancel: bool = own and node.can_cancel_queued(i)
		var state := "queued · not paid for until it starts"
		if i == 0 and node.head_paid: state = "in progress · paid for"
		elif i == 0 and not node.waiting_for.is_empty(): state = "waiting for %s" % node.waiting_for
		slots.append({picture = unit_image(jobs[i][0]), tip = "%s · %s%s" % [jobs[i][1],state,"\nClick: take it out of the queue (nothing was spent on it)" if cancel else ""], cancel = cancel})
	queue_strip.show_queue(slots,limit,ratio,not node.waiting_for.is_empty(),status)
## How a production building's work goes (docs/HUD_EXTRAS.md), for the status pills after its queue and the marks on
## its line when several are selected: exit blocked, a Stoke Brazier with no Coal or burning, and power above 1x or
## starved of the energy for it. Each is {text, color, tip}: amber, red, orange (Stoked) or cyan (2x power).
const STOKED := Color(1,0.6,0.25)
const OVERCLOCKED := Color(0.45,0.85,1)
func work_status(node: Node3D) -> Array:
	var out: Array = []
	if node.exit_blocked: out.append({text = "Exit blocked", color = MapOverlay.AMBER, tip = "Exit blocked: a finished unit waits for a free cell beside the building."})
	if node.brazier_starved: out.append({text = "No Coal", color = MapOverlay.RED, tip = "The Stoke Brazier is on with no Coal to burn: work goes at 1×."})
	elif node.brazier_lit: out.append({text = "Stoked %s×" % _seconds(node.stats.stoked_speed), color = STOKED, tip = "The Stoke Brazier burns: work goes %s× as fast, for 1 Coal every %s s." % [_seconds(node.stats.stoked_speed),_seconds(node.stats.brazier_coal_interval)]})
	if node.power > 1.0 and node.queue > 0:
		if node.power_starved: out.append({text = "No energy", color = MapOverlay.RED, tip = "Set to %s× power, but its Depot can't pay the energy for it: work goes at 1×." % _seconds(node.power)})
		else: out.append({text = "%s× power" % _seconds(node.power), color = OVERCLOCKED, tip = "Working at %s× power: %s× as fast, for more energy a unit." % [_seconds(node.power),_seconds(node.power)]})
	return out
var row_nodes: Array[Node3D] = []
## Several of your selected buildings of the shown one's type (docs/HUD_EXTRAS.md): a line each in place of the queue,
## the shown one first and edged gold, each with its head job, time left, queued jobs and marks.
func show_rows(nodes: Array[Node3D]) -> void:
	row_nodes = nodes
	_stage(queue_rows,true)
	var rows: Array = []
	for node in nodes:
		var working: bool = node.queue > 0 and not node.pending.is_empty()
		var waiting: bool = working and not node.waiting_for.is_empty()
		var picture: Texture2D = null
		var text := "Idle"
		var state := "idle"
		var queued: Array = []
		if working:
			var head: UnitStats = node.unit_stats_for(node.pending[0])
			picture = unit_image(str(head.unit_id))
			text = "Waiting" if waiting else "%s s" % _seconds(ceilf(node.seconds_left()))
			state = ("waiting for %s" % node.waiting_for) if waiting else "%s · %d%% · %s s left" % [head.display_name,roundi(node.fraction()*100),_seconds(ceilf(node.seconds_left()))]
			for i in range(1,node.pending.size()): queued.append(unit_image(str(node.unit_stats_for(node.pending[i]).unit_id)))
		var status := work_status(node)
		var tip := "%s · %s · queue %d / %d" % [object_name(node),state,node.queue,node.stats.queue_limit]
		for pill in status: tip += "\n" + pill.tip
		tip += "\nClick: select it alone · Double-click: go there"
		rows.append({picture = picture, progress = node.fraction() if working else 0.0, text = text, waiting = waiting, queued = queued, limit = node.stats.queue_limit, marks = status.map(func(pill): return [pill.text,pill.color]), shown = node == shown, tip = tip})
	# More than fit: the last line ends in "+N", and its hint says what the rest are doing.
	var hidden: int = rows.size()-queue_rows.max_rows
	if hidden > 0:
		var counts := {"working": 0, "waiting": 0, "idle": 0}
		for i in range(queue_rows.max_rows,rows.size()):
			var row: Dictionary = rows[i]
			counts["idle" if row.picture == null else ("waiting" if row.waiting else "working")] += 1
		var words: PackedStringArray = []
		for state in counts:
			if counts[state] > 0: words.append("%d %s" % [counts[state],state])
		var last: Dictionary = rows[queue_rows.max_rows-1]
		last.more = hidden
		last.tip += "\n+%d more selected, not listed: %s. Select fewer to see them." % [hidden,", ".join(words)]
	queue_rows.show_rows(rows)
func show_progress(label: String, value: String, ratio: float) -> void:
	var section = context.get_node("Production")
	_stage(section,true)
	# The queue strip shows only for a building with a queue, which calls show_queue next.
	_stage(queue_strip,false)
	section.get_node("Head/Label").text = label
	section.get_node("Head/Value").text = value
	section.get_node("Bar").max_value = 1.0
	section.get_node("Bar").step = 0.0
	section.get_node("Bar").value = clampf(ratio,0,1)
# Plain label and value pairs; information is never boxed.
func set_stats(pairs: Array) -> void:
	var grid = context.get_node("Stats")
	_stage(grid,not pairs.is_empty())
	for i in range(1,7):
		var shown := i <= pairs.size()
		for part in ["I","K","V"]: grid.get_node("%s%d" % [part,i]).visible = shown
		if shown:
			grid.get_node("K%d" % i).text = pairs[i-1][0]
			grid.get_node("V%d" % i).text = pairs[i-1][1]
			var icon: String = STAT_ICONS.get(pairs[i-1][0],"focus")
			if not _icons.has(icon): _icons[icon] = load("res://assets/ui/icons/%s.svg" % icon)
			grid.get_node("I%d" % i).texture = _icons[icon]
func fuel_note(node: Node) -> String:
	if not node.fuel_active(): return "Fuel not required here"
	var status := "OUT OF FUEL · " if node.out_of_fuel else ("LOW FUEL · " if node.fuel_low() else "")
	var lines: PackedStringArray = node.fuel_summary().split("\n")
	return status+(lines[1] if lines.size() > 1 else "")
## The target classes in a weapon's flags (CombatResolver), as words.
func _classes(flags: int) -> String:
	var names: Array[String] = []
	for pair in [[CombatResolver.LIGHT,"light"],[CombatResolver.ARMOURED,"armour"],[CombatResolver.FLYER,"flyers"],[CombatResolver.BUILDING,"buildings"]]:
		if flags & pair[0]: names.append(pair[1])
	return ", ".join(names)
## `inspect` is an enemy unit: its stats and abilities only, not what it carries or where it is going.
func update_unit_sections(node: Node3D, inspect := false) -> void:
	# On its side's King's Road it goes faster (docs/KINGS_ROADS.md), so Speed is what it moves at where it stands.
	var road: float = node.road_scale()
	var pairs := [["Speed","%.1f%s" % [node.move_speed*road,"" if is_equal_approx(road,1.0) else " · road"]]]
	if node.vision > 0: pairs.append(["Vision","%.1f" % node.vision])
	var abilities: Array[String] = []
	if node.is_cargo_vehicle or node.is_depot_truck:
		abilities.append("Non-combat vehicle")
	elif node._attack_enabled:
		# Damage as it hits now, with the side's attack upgrades (docs/UPGRADES.md), as CombatResolver deals it.
		var stats: UnitStats = node.unit_stats
		pairs.insert(1,["Range","%.0f–%.0f" % [node.min_attack_range,node.attack_range] if node.min_attack_range > 0 else "%.1f" % node.attack_range])
		pairs.insert(2,["Damage","%d / %.1fs" % [Upgrades.with_attack(node,node.attack_damage,stats.attack_upgrade_bonus if stats != null else 1),node.shot_interval]])
		if stats != null:
			if stats.heavy_target_damage >= 0:
				pairs.append(["Vs armour","%d / %.1fs" % [Upgrades.with_attack(node,stats.heavy_target_damage,stats.heavy_upgrade_bonus),stats.heavy_target_interval]])
			# The splash goes on the abilities line, so the grid's six rows keep room for the Cost.
			if stats.splash_radius > 0.0: abilities.append("%s m splash at %s damage" % [_seconds(stats.splash_radius),"half" if is_equal_approx(stats.splash_share,0.5) else "%d%%" % roundi(stats.splash_share*100)])
			if stats.second_damage >= 0: abilities.append("Second weapon %d / %.1fs at %.0f–%.0f vs %s" % [Upgrades.with_attack(node,stats.second_damage,stats.second_upgrade_bonus),stats.second_interval,stats.second_min_range,stats.second_range,_classes(stats.second_targets)])
			if stats.targets != 15: abilities.append("Main weapon vs %s" % _classes(stats.targets))
			if stats.fire_while_moving: abilities.append("Fires while moving")
			if not stats.has_resolved_attack(): abilities.append("Fallback attack stats")
		var roof: Node = node.get_node_or_null("CloseDefense")
		if roof != null:
			# The stat grid is full on a Tank, so the roof gun goes on the abilities line.
			abilities.insert(0,"Roof gun %d / %.2fs at units within %.0f" % [roof.shot_damage(),roof.shot_interval,roof.attack_range])
	elif node.can_heal: abilities.append("Unarmed support")
	else: abilities.append("Unarmed worker" if node.can_gather else "Attack unavailable · unresolved stats")
	if node.get("armoured") == true: abilities.append("Armoured")
	var upgrades := Upgrades.summary(node)
	if not upgrades.is_empty(): abilities.append(upgrades)
	if node.can_heal: abilities.append("Heal · %d HP/s at %.0f m, by itself (%d/%d mana)" % [roundi(node.heal_hp/node.heal_interval),node.heal_range,node.med_reserve,node.med_reserve_capacity])
	if node.mobility_layer() == MobilityRules.Layer.AIR: abilities.append("Flies on a separate air layer")
	elif node.unit_stats != null and node.unit_stats.mobility != null and node.unit_stats.mobility.clears_forest: abilities.append("Clears forest")
	elif node.mobility_layer() == MobilityRules.Layer.FOREST: abilities.append("Moves through forest")
	var cost_energy: int = node.energy_cost
	var cost_iron: int = node.iron_cost
	var cost_coal: int = node.unit_stats.coal_cost if node.unit_stats != null else 0
	if node.is_cargo_vehicle: cost_energy = node.supply_rules.cargo_energy_cost; cost_iron = node.supply_rules.cargo_iron_cost; cost_coal = 0
	elif node.is_depot_truck:
		cost_energy = node.deployment_rules.truck_energy_cost; cost_iron = node.deployment_rules.truck_iron_cost; cost_coal = 0
		pairs.append(["Deploys","%d E · %d I" % [node.deployment_rules.deployed_energy,node.deployment_rules.testing_starting_iron if node.deployment_rules.testing_starting_iron >= 0 and game.get("testing_iron_grant") != false else node.deployment_rules.deployed_iron]])
	# A vehicle's full tank is part of its price where new ones get no free one (docs/FUEL_BATCH.md).
	if not node.scene_file_path.is_empty(): cost_coal += FuelRules.tank_coal(game,load(node.scene_file_path))
	# Worded as its Build tile words it: Coal, and the housing a Knights unit takes, are part of the price.
	pairs.append(["Cost",price_text(cost_energy,cost_iron,node.food_cost,node.wood_cost,cost_coal,node.unit_stats.unit_id if node.unit_stats != null else &"")])
	set_stats(pairs.slice(0,6))
	var line = context.get_node("Abilities")
	line.text = " · ".join(abilities)
	_stage(line,not abilities.is_empty())
	if node.is_cargo_vehicle and not inspect:
		show_storage("Cargo · %d/%d crates" % [node.crates.size(),node.crate_slots()],node.stockpile)
		# Crate pips replace the loose-cargo legend unless the vehicle also carries loose cargo.
		var aboard = info.get_node("Storage/Aboard")
		info.get_node("Storage/Legend").visible = node.stockpile.total() > 0
		_stage(aboard,not info.get_node("Storage/Legend").visible)
		aboard.show_crates(node.crates,node.crate_slots())
		# A legacy route, or the current crate trip (pickup → delivery), with progress between them.
		var ends: Array = []
		if node.route_active and is_instance_valid(node.origin_depot) and is_instance_valid(node.destination_depot):
			ends = [[str(node.origin_depot.name),node.origin_depot.global_position],[str(node.destination_depot.name),node.destination_depot.global_position]]
		else:
			var stops: Array = node.shipment_stops()
			for i in range(stops.size()): ends.append([node.stop_title(stops[i],i == 0),stops[i].point])
		if not ends.is_empty():
			_set_state("%s → %s · %s" % [ends[0][0],ends[1][0],("repeating" if node.repeating else "once") if node.route_active else "trips: "+TRIP_LABELS[node.trips]])
			var route = context.get_node("Route")
			_stage(route,true)
			route.get_node("From").text = ends[0][0]
			route.get_node("To").text = ends[1][0]
			var to_origin: float = node.global_position.distance_to(ends[0][1])
			var to_destination: float = node.global_position.distance_to(ends[1][1])
			route.get_node("Bar").max_value = 1.0
			route.get_node("Bar").step = 0.0
			route.get_node("Bar").value = to_origin/maxf(0.001,to_origin+to_destination)
# One button per unit type in a mixed selection.
## Portraits replace the single unit's health, bars and details. Units are grouped by type, in the order the
## types were first selected. The unit the card shows (the primary, first of its type) is outlined; Tab moves it to
## the next type.
func update_portraits(units: Array[Node3D]) -> void:
	var many := units.size() > 1 and not global_build_open
	portraits.visible = many
	# A group's portraits take the whole selection bay, its stats the bay beside it (docs/HUD_CONSOLE.md).
	var width := GROUP_INFO_WIDTH if many else INFO_WIDTH
	if info.custom_minimum_size.x != width: info.custom_minimum_size.x = width
	portrait_units.clear()
	# The single selection's health number, bars and details come back once the portraits go: they used to stay
	# hidden after any group selection, which hid every vehicle's fuel and the health number from then on.
	if not many:
		for id in ["HealthText","Bars","Details"]: _stage(info.get_node(id),true)
		_stage(type_pills,false)
		_stage(info.get_node("Head"),true)
		return
	for id in ["Health","HealthText","Bars","Storage","Warning","Details"]: _stage(info.get_node(id),false)
	var manager = get_node("/root/SelectionManager")
	var types: Array[String] = manager.types_of(units)
	var primary: Node3D = manager.primary_of(units) if units[0].is_in_group("units") else units[0]
	show_group(units,types,primary)
	for type in types:
		for unit in units:
			if unit.scene_file_path == type: portrait_units.append(unit)
	var slots := portraits.get_child_count()
	var more := portrait_units.size()-slots
	_set_state("Card shows %s (outlined)%s%s" % [object_name(primary)," · Tab: next type" if types.size() > 1 and primary.is_in_group("units") else ""," · %d more not shown" % more if more > 0 else ""])
	for i in slots:
		var button: Button = portraits.get_child(i)
		button.visible = i < portrait_units.size()
		if not button.visible: continue
		var unit: Node3D = portrait_units[i]
		show_image(button,icon_name(unit))
		var health: ProgressBar = button.get_node("Health")
		# A construction site's bar shows how far it is built.
		var site: bool = unit.is_in_group("construction_plans")
		health.max_value = 100 if site else unit.max_health
		health.value = unit.progress_percent() if site else unit.health
		# The health as a number too (docs/SELECTION_PORTRAITS.md).
		var number := str(unit.health)
		if button.get_node("HealthText").text != number: button.get_node("HealthText").text = number
		button.get_node("Primary").visible = unit == primary
		# Under the health, a Sentinel's mana or a vehicle's fuel (docs/HUD_READOUTS.md).
		var under: ColorRect = button.get_node("Under")
		var level := under_level(unit)
		if under.visible != not level.is_empty(): under.visible = not level.is_empty()
		if not level.is_empty():
			var fill: ColorRect = under.get_node("Fill")
			if not is_equal_approx(fill.anchor_right,level[0]): fill.anchor_right = level[0]
			if fill.color != level[1]: fill.color = level[1]
		var tip := "%s · Health %d / %d · %s\nClick: only this unit · Shift: remove it · Ctrl: only this type · Ctrl+Shift: remove this type" % [object_name(unit),unit.health,unit.max_health,unit.state] if unit.is_in_group("units") else "%s · Health %d / %d\nClick: only this building · Shift: remove it" % [object_name(unit),unit.health,unit.max_health]
		if button.tooltip_text != tip: button.tooltip_text = tip
## A group of units (docs/HUD_READOUTS.md): a pill per unit type over the portraits when there is more than one, the
## card's type edged in gold, and the group's summary at the top of the Context column.
var group_types: Array[String] = []
func show_group(units: Array[Node3D], types: Array[String], primary: Node3D) -> void:
	var is_units: bool = units[0].is_in_group("units")
	group_types = types if is_units and types.size() > 1 else ([] as Array[String])
	# The pills take the place of the name line, which says the same: the panel keeps its height.
	_stage(type_pills,not group_types.is_empty())
	_stage(info.get_node("Head"),group_types.is_empty())
	if not group_types.is_empty():
		var pills: Array = []
		for type in group_types:
			var first: Node3D = null
			var count := 0
			for unit in units:
				if unit.scene_file_path != type: continue
				count += 1
				if first == null: first = unit
			pills.append({picture = unit_image(icon_name(first)), text = "×%d" % count, edge = HUB_SELECTED if type == primary.scene_file_path else HUB_EDGE, tip = "%s ×%d\nClick (or Tab): its commands on the card · Ctrl: only this type · Shift: remove this type" % [object_name(first),count]})
		type_pills.show_pills(pills)
	var summary: Label = context.get_node("Group")
	_stage(summary,is_units)
	if is_units: _set_text(summary,group_summary(units))
## The group's summary: how many units and the housing they take, the casts its Grail Sentinels hold between them,
## and how many are wounded or low on fuel.
func group_summary(units: Array[Node3D]) -> String:
	var lines: PackedStringArray = []
	var head := "%d units" % units.size()
	var unseen: int = units.size()-portraits.get_child_count()
	if unseen > 0: head += " (%d not shown)" % unseen
	if KnightHousing.applies(get_tree(),"player"):
		var housing := 0
		for unit in units:
			if unit.get("unit_stats") != null: housing += KnightHousing.cost(unit.unit_stats.unit_id)
		head += " · %d housing" % housing
	lines.append(head)
	var sentinels := units.filter(func(unit): return unit.get("can_heal") == true and unit.get("spell_rules") != null and unit.has_method("spell_cost"))
	if not sentinels.is_empty():
		var casts: PackedStringArray = []
		for kind in ["stimulus","mist","slow"]:
			var total := 0
			var known := false
			for sentinel in sentinels:
				if kind == "slow" and not Research.has(sentinel,sentinel.team,Research.SLOW): continue
				known = true
				var cost: int = sentinel.spell_cost(kind)
				if cost > 0: total += int(sentinel.med_reserve/cost)
			if known: casts.append("%s %d" % [kind.capitalize(),total])
		lines.append("Casts ready · "+" · ".join(casts))
	var wounded := 0
	var low_fuel := 0
	for unit in units:
		if unit.health < unit.max_health: wounded += 1
		if unit.has_method("fuel_active") and unit.fuel_active() and (unit.fuel <= 0 or unit.fuel_low()): low_fuel += 1
	var notes: PackedStringArray = []
	if wounded > 0: notes.append("%d wounded" % wounded)
	if low_fuel > 0: notes.append("%d low on fuel" % low_fuel)
	lines.append(" · ".join(notes) if not notes.is_empty() else "All at full health")
	return "\n".join(lines)
## The bar under a portrait's health: [share, colour] for a Grail Sentinel's mana or a vehicle's fuel, else none.
func under_level(unit: Node3D) -> Array:
	if unit.get("can_heal") == true and unit.get("med_reserve_capacity") != null and unit.med_reserve_capacity > 0:
		return [clampf(float(unit.med_reserve)/unit.med_reserve_capacity,0,1),MapOverlay.MANA]
	if unit.has_method("fuel_active") and unit.fuel_active():
		return [clampf(unit.fuel/unit.fuel_rules.reserve_capacity,0,1),Color(1,0.72,0.2) if unit.fuel <= 0 or unit.fuel_low() else Color(0.4,0.85,0.45)]
	return []
## A type pill clicked: the card shows that type; with Ctrl only that type stays selected, with Shift it is removed.
func pick_type(index: int, _double: bool) -> void:
	if index >= group_types.size(): return
	var type := group_types[index]
	if Input.is_key_pressed(KEY_CTRL) or Input.is_key_pressed(KEY_SHIFT):
		var remove := Input.is_key_pressed(KEY_SHIFT) and not Input.is_key_pressed(KEY_CTRL)
		for unit in selected_units(): unit.set_selected(unit.scene_file_path != type if remove else unit.scene_file_path == type)
		return
	get_node("/root/SelectionManager").primary_type = type
## Click keeps only that unit selected; Shift-click drops it. With Ctrl the same goes for its whole type.
func pick_portrait(index: int) -> void:
	if index >= portrait_units.size() or not is_instance_valid(portrait_units[index]): return
	var picked: Node3D = portrait_units[index]
	var by_type := Input.is_key_pressed(KEY_CTRL)
	var remove := Input.is_key_pressed(KEY_SHIFT)
	if not picked.is_in_group("units"):
		var kept: Array[Node3D] = all_buildings()
		if by_type: kept = kept.filter(func(node): return (node.scene_file_path != picked.scene_file_path) == remove)
		elif remove: kept.erase(picked)
		else: kept = [picked]
		get_node("/root/SelectionManager").selection_changed(kept[0] if not kept.is_empty() else null,kept)
		return
	for unit in selected_units():
		var hit: bool = unit.scene_file_path == picked.scene_file_path if by_type else unit == picked
		unit.set_selected(not hit if remove else hit)
## The guide in the bottom panel while laying rail or placing a building (docs/PLACEMENT_GUIDE.md): the
## steps of track laying with the current one lit, or the placement colours with the one under the cursor lit; then
## the line about what is under the cursor, and the keys.
const RAIL_STEPS := ["Click the start","Click the end","Shape it, click to lay"]
const ROAD_STEPS := ["Click the start","Move to the end","Click to lay it"]
const PLACE_STEPS := ["Builds here","Short of stock","Can't go here"]
const PLACE_COLOURS := [Color(0.2,1,0.4),Color(1,0.85,0.1),Color(1,0.15,0.1)]
const PLACE_STATES := ["ok","short","blocked"]
func update_guide() -> void:
	var guide: Control = $Bottom/Body/Row/Guide
	var rails = game.get_node_or_null("RailNetwork")
	var depots = game.get_node_or_null("DepotNetwork")
	var mode := ""
	var roads = game.get_node_or_null("RoadNetwork")
	if game.placing_rail and rails != null: mode = "rail"
	elif game.get("placing_road") == true and roads != null: mode = "road"
	elif depots != null and depots.has_method("placement_active") and depots.placement_active(): mode = "place"
	# In the bottom panel, in place of the info and context columns, so it never covers the map.
	if guide.visible != not mode.is_empty(): guide.visible = not mode.is_empty()
	if info.visible != mode.is_empty(): info.visible = mode.is_empty()
	if context.visible != mode.is_empty(): context.visible = mode.is_empty()
	if mode.is_empty(): return
	var body := guide.get_node("Body")
	var current := 0
	if mode == "rail":
		current = 0 if not is_instance_valid(rails.route_from) else (1 if not is_instance_valid(rails.route_to) else 2)
		_set_text(body.get_node("Title"),"LAY RAIL")
		_set_text(body.get_node("Status"),rails.route_status())
		_set_text(body.get_node("Keys"),"Backspace takes back a pick  ·  Enter lays it  ·  Esc cancels")
	elif mode == "road":
		current = roads.step()
		_set_text(body.get_node("Title"),"LAY ROAD")
		_set_text(body.get_node("Status"),roads.status())
		_set_text(body.get_node("Keys"),"Shift-click lays it and goes on  ·  Backspace takes back the start  ·  Esc cancels")
	else:
		current = PLACE_STATES.find(depots.placement_state)
		_set_text(body.get_node("Title"),depots.placement_title)
		_set_text(body.get_node("Status"),depots.placement_text)
		_set_text(body.get_node("Keys"),"Click to place  ·  Esc cancels")
	for i in range(3):
		var step: Control = body.get_node("Steps/Step%d" % (i+1))
		var numbered := mode == "rail" or mode == "road"
		step.get_node("Row/Number").visible = numbered
		step.get_node("Row/Swatch").visible = mode == "place"
		step.get_node("Row/Swatch").color = PLACE_COLOURS[i]
		_set_text(step.get_node("Row/Text"),(RAIL_STEPS if mode == "rail" else (ROAD_STEPS if mode == "road" else PLACE_STEPS))[i])
		# The current step is lit; steps done are green; the rest are dimmed.
		var tone := Color.WHITE if i == current else (Color(0.62,0.95,0.6,0.85) if numbered and i < current else Color(1,1,1,0.35))
		if step.modulate != tone: step.modulate = tone
	for arrow in ["Arrow1","Arrow2"]: body.get_node("Steps/"+arrow).visible = mode == "rail" or mode == "road"
## Setting a theme override notifies the control each time, even with the same value, and that relayouts it and its
## container. The HUD sets these every frame, so they are set only when they differ (docs/HUD_PERFORMANCE.md).
static func tint(control: Control, name: StringName, colour: Color) -> void:
	if not control.has_theme_color_override(name) or control.get_theme_color(name) != colour: control.add_theme_color_override(name,colour)
static func untint(control: Control, name: StringName) -> void:
	if control.has_theme_color_override(name): control.remove_theme_color_override(name)
func _set_text(label: Label, text: String) -> void:
	if label.text != text: label.text = text
func update_feed() -> void:
	var now := Time.get_ticks_msec()/1000.0
	feed_points.clear()
	for entry in game.alerts:
		var alpha := warning_alpha(now-entry.time)
		if alpha > 0.0 and feed_points.size() < feed.get_child_count():
			var button: Button = feed.get_child(feed_points.size())
			if button.text != entry.text: button.text = entry.text
			button.modulate.a = alpha
			set_alert_style(button,entry.get("kind",""))
			feed_points.append(entry.point)
	for i in feed.get_child_count(): feed.get_child(i).visible = i < feed_points.size()
const ALERT_STYLES := {"attack": ["attack",Color(0.89,0.35,0.31)], "lost": ["cancel",Color(0.89,0.35,0.31)], "fuel": ["refuel",Color(0.941,0.698,0.29)], "rail": ["cancel",Color(0.941,0.698,0.29)], "short": ["cost",Color(0.941,0.698,0.29)]}
# Feed entries show an icon and colour for their alert kind.
func set_alert_style(button: Button, kind: String) -> void:
	var style: Array = ALERT_STYLES.get(kind,["focus",Color(0.855,0.69,0.4)])
	if not _icons.has(style[0]): _icons[style[0]] = load("res://assets/ui/icons/%s.svg" % style[0])
	if button.icon != _icons[style[0]]: button.icon = _icons[style[0]]
	tint(button,"icon_normal_color",style[1])
	tint(button,"icon_hover_color",style[1])
func focus_alert(index: int) -> void:
	if index < feed_points.size(): game.get_node("CameraRig").focus_position(feed_points[index])
## Command keys pressed with Shift already held (docs/MINIMAP_ORDERS.md). A button's shortcut needs an exact key
## match, so Shift+A matched nothing and the command never armed: the Shift-clicks meant to queue orders then
## panned the minimap or boxed a selection. No action is bound to Shift, so a Shift-held key that is some visible,
## enabled button's shortcut is sent again without Shift. The clicks that follow carry their own Shift and queue.
func _unhandled_key_input(event: InputEvent) -> void:
	if not event is InputEventKey or not event.pressed or event.echo or not event.shift_pressed: return
	if event.keycode == KEY_SHIFT: return
	var plain: InputEventKey = event.duplicate()
	plain.shift_pressed = false
	for button in find_children("*","BaseButton",true,false):
		if button.shortcut == null or button.disabled or not button.is_visible_in_tree(): continue
		if button.shortcut.matches_event(plain):
			get_viewport().set_input_as_handled()
			get_viewport().push_input(plain)
			return
# Shortcuts only fire for visible, enabled buttons.
## The Depot whose train waits for the player to click its line (docs/RAIL_PLANNING.md).
var train_line_depot: Node3D
## Queues a train at the selected Depot. With more than one line of track reaching it, the player first clicks
## the line the train starts on.
func queue_train() -> void:
	var depot: Node3D
	# A Dragon Yard's train is built at the covering Keep with track (docs/KNIGHTS_RAIL.md).
	if is_instance_valid(shown) and shown.is_in_group("production_buildings") and shown.stats.building_id == &"dragon_yard":
		depot = KnightRail.train_keep(shown)
		if depot == null: game.notify(KnightRail.yard_train_refusal(shown)); return
	elif network.owned_selected(): depot = network.selected
	else: return
	var reaching: Array = game.get_node("RailNetwork").depot_lines(depot)
	if reaching.size() > 1:
		train_line_depot = depot
		game.pending_unit_command = "train_line"
		game.notify("%s has %d rail lines: click the line the train starts on. Esc cancels." % [depot.name,reaching.size()])
		return
	depot.request_train()
## The panels whose tiles carry a key badge.
func key_panels() -> Array:
	return [card,build_menu.get_node("Actions"),pick,load_tiles]
## Each tile's key badge, and the header buttons' keys in their labels: at the start, and again whenever the player
## rebinds a key (docs/CUSTOM_HOTKEYS.md).
func refresh_hotkeys() -> void:
	for panel in key_panels():
		for button in panel.get_children():
			if button is Button and button.has_node("Key"):
				button.get_node("Key").text = hotkey_text(button)
				_mark_clash(button,false)
	for id in ["GlobalBuild","Focus"]:
		var header: Button = $Bottom/Body/Header.get_node(id)
		if not header.has_meta("base_text"): header.set_meta("base_text",header.text)
		var key := hotkey_text(header)
		header.text = str(header.get_meta("base_text"))+(" · "+key if not key.is_empty() else "")
## Red badges on the tiles of `panel` shown together on one key (docs/CUSTOM_HOTKEYS.md): the key presses only one of
## them, so the player can see which rebound key to change.
const KEY_CLASH := Color(1,0.36,0.3)
func mark_key_clashes(panel: Control) -> void:
	var shown := {}
	for button in panel.get_children():
		if button is Button and button.visible and button.has_node("Key"):
			var key: String = button.get_node("Key").text
			if not key.is_empty(): shown[key] = shown.get(key,0)+1
	for button in panel.get_children():
		if button is Button and button.has_node("Key"): _mark_clash(button,button.visible and shown.get(button.get_node("Key").text,0) > 1)
func _mark_clash(button: Button, clash: bool) -> void:
	if clash == button.get_meta("key_clash",false): return
	button.set_meta("key_clash",clash)
	var badge: Label = button.get_node("Key")
	if not badge.has_meta("colour"): badge.set_meta("colour",badge.get_theme_color("font_color"))
	badge.add_theme_color_override("font_color",KEY_CLASH if clash else badge.get_meta("colour"))
func hotkey_text(button: Button) -> String:
	if button.shortcut == null or button.shortcut.events.is_empty() or not button.shortcut.events[0] is InputEventAction: return ""
	var action: StringName = button.shortcut.events[0].action
	if not InputMap.has_action(action): return ""
	for event in InputMap.action_get_events(action):
		if event is InputEventKey: return event.as_text_physical_keycode()
	return ""
## A Forest or Coal tile selected to inspect (docs/CURSORS.md): its size, what it holds, and what it is part of.
var _patch := {}
var _patch_at := -INF
var _patch_cell := Vector2i(-1,-1)
func show_cell(node: Node3D) -> void:
	var wood: bool = node.is_in_group("forest_cells")
	var ground = game.ground
	# A forest tile is a stand of 2 x 2 cells (docs/FOREST_STANDS.md).
	var side: float = ground.tile_size*(ground.STAND_CELLS if wood else 1)
	_stage(info.get_node("Health"),false)
	name_label.text = "Forest tile" if wood else "Coal tile"
	commands.get_node("Title").text = "FOREST" if wood else "COAL DEPOSIT"
	info.get_node("HealthText").text = "%d / %d %s left" % [node.remaining,node.amount,"wood" if wood else "coal"]
	var whole := ""
	if wood:
		# The patch is counted again at most once a second, as felling changes it.
		var now := Time.get_ticks_msec()/1000.0
		if node.cell != _patch_cell or now-_patch_at > 1.0:
			_patch = ground.forest_patch(node.cell)
			_patch_at = now
			_patch_cell = node.cell
		whole = "This wood: %s%d tiles · %s%d wood" % ["over " if _patch.capped else "",_patch.tiles,"over " if _patch.capped else "",_patch.wood]
	else:
		whole = "This seam: %d coal left" % node.field_remaining()
	info.get_node("Details").text = "Tile %s × %s m · cell %d, %d\n%s" % [_metres(side),_metres(side),node.cell.x,node.cell.y,whole]
	hint_text = "Right-click with Deforesters to gather its wood, or Fell (F) to clear it without carrying the wood home." if wood else ("Build a Coal Mine on the seam, then Deforesters gather from the mine." if ground.harvesting_rules.coal_needs_mine else "Right-click with Deforesters to dig coal here.")
## A land mine's card (docs/MINES.md): read-only; enemies attack it from their own card.
func show_land_mine(node: Node3D) -> void:
	var own: bool = node.team == "player"
	name_label.text = "Land mine"
	set_icon("land_mine")
	commands.get_node("Title").text = "LAND MINE"
	_set_state("%s · %s" % [team_label(node),"armed" if node.armed else "arming"])
	_stage(info.get_node("Health"),true)
	info.get_node("Health").max_value = node.max_health
	info.get_node("Health").value = node.health
	info.get_node("HealthText").text = "%d / %d HP" % [node.health,node.max_health]
	info.get_node("Details").text = "Sets off under an enemy ground unit within %.0f m: %d damage, %d to others within %.0f m. A train on it derails." % [node.rules.trigger_radius,node.rules.damage,roundi(node.rules.damage*node.rules.splash_share),node.rules.splash_radius]
	hint_text = "Yours: hidden from the other side once armed, except near its detectors." if own else "Detected: right-click it with units, or Attack (A) it, to shoot it before something drives over it."
func _metres(value: float) -> String:
	return str(int(value)) if is_equal_approx(value,roundf(value)) else "%.1f" % value
## The info and context sections are worked out afresh each frame: each is first marked hidden, then shown again where
## it applies, and the state line and icon are cleared and set again. Doing that to the controls themselves had the
## HUD's columns laid out and drawn again every frame, so what is wanted is gathered while staging and set once, only
## where it changed (docs/HUD_PERFORMANCE.md).
var _staging := 0
var _wanted := {}
var _wanted_state := ""
var _state_staged := false
var _wanted_icon := ""
var _icon_staged := false
func _stage(control: Control, on: bool) -> void:
	if _staging > 0: _wanted[control] = on
	elif control.visible != on: control.visible = on
func _set_state(text: String) -> void:
	if _staging > 0: _wanted_state = text; _state_staged = true
	elif state_label.text != text: state_label.text = text
func _end_staging() -> void:
	_staging -= 1
	if _staging > 0: return
	for control in _wanted:
		if is_instance_valid(control) and control.visible != _wanted[control]: control.visible = _wanted[control]
	_wanted.clear()
	if _state_staged:
		_state_staged = false
		if state_label.text != _wanted_state: state_label.text = _wanted_state
	if _icon_staged:
		_icon_staged = false
		_show_icon(_wanted_icon)
func update_contents() -> void:
	_staging += 1
	_fill_contents()
	_end_staging()
	_tip_details()
## Details too long for the column end in an ellipsis, so a long text like the Farm's no longer makes the console
## taller than its frame (play-test of 2026-12-01, docs/HUD_CONSOLE.md). The whole text is then the hint.
func _tip_details() -> void:
	var details: Label = info.get_node("Details")
	var tip := details.text if details.visible and details.get_visible_line_count() < details.get_line_count() else ""
	if details.tooltip_text != tip: details.tooltip_text = tip
func _fill_contents() -> void:
	var node = selected_object()
	if node != shown:
		close_build()
		shown = node
	for bar in bars.get_children(): _stage(bar,false)
	_stage(bars.get_node("Fuel/Need"),false)
	for section in ["Group","Production","Rows","Route","Stats","Abilities"]: _stage(context.get_node(section),false)
	_stage(info.get_node("Storage"),false)
	_stage(info.get_node("Storage/Aboard"),false)
	_stage(info.get_node("Warning"),false)
	_set_state("")
	set_icon("")
	update_portrait(node)
	update_caption(node)
	hint_text = ""
	var show_build := global_build_open
	build_menu.visible = show_build
	card.visible = not show_build
	_stage(info.get_node("Health"),is_instance_valid(node))
	$Bottom/Body/Header/Focus.disabled = not is_instance_valid(node)
	var header: Label = $Bottom/Body/Header/Message
	header.text = game.outcome if not game.outcome.is_empty() else game.message
	# The outcome stays; any other message fades like the alert feed.
	header.modulate.a = 1.0 if not game.outcome.is_empty() else warning_alpha(Time.get_ticks_msec()/1000.0-game.message_time)
	if global_build_open and worksite_open:
		commands.get_node("Title").text = "WORKSITE · CHOOSE A BUILDING"
		refresh_global_menu()
		_stage(info.get_node("Health"),false)
		name_label.text = "Worksite"
		_set_state(bank_line)
		var trucks := worksite_trucks()
		info.get_node("HealthText").text = "%d truck%s will fetch" % [trucks.size(),"" if trucks.size() == 1 else "s"]
		info.get_node("Details").text = "Place a building. The selected trucks\nbring exactly its materials from the\nnearest Depot, then Deforesters build it.\nShift places more and queues them."
		hint_text = "Each tile's key places that building. The trucks load exact amounts, deliver them to the footprint and go back until it is covered. Esc stops placing; Back returns to the truck.\n"+bank_hint
		return
	if global_build_open:
		commands.get_node("Title").text = "GLOBAL BUILD · UNPAID PLANS"
		refresh_global_menu()
		_stage(info.get_node("Health"),false)
		name_label.text = "Construction plans"
		_set_state(bank_line)
		info.get_node("HealthText").text = "%d pending" % get_tree().get_nodes_in_group("construction_plans").filter(func(p): return p.team == "player").size()
		info.get_node("Details").text = "Place on valid terrain, or on a pile.\nDeliver wood and iron to the footprint,\nthen order workers to construct it." if store() == "Keep" else "Place on valid terrain, or on a pile.\nDeliver iron to the footprint, then\norder Deforesters to construct; a covering\nstockpile pays the energy as they build."
		hint_text = "B opens this page; each tile's key places that plan. Pin (P) makes new plans pay only from one %s you pick on the map or minimap.\n" % payers_text()+bank_hint
		return
	if is_instance_valid(node) and (node.is_in_group("forest_cells") or node.is_in_group("coal_cells")):
		show_cell(node)
		return
	if is_instance_valid(node) and node.is_in_group("land_mines"):
		show_land_mine(node)
		return
	if is_instance_valid(node) and node.is_in_group("construction_plans"):
		_stage(info.get_node("Health"),false)
		name_label.text = node.spec.title+" plan"
		set_icon("plan")
		var payer_text: String = str(node.payer.name) if is_instance_valid(node.payer) else ("Unavailable" if node.pinned else "Auto covering stockpile")
		if node.kind == &"rail":
			info.get_node("HealthText").text = "Unpaid · no resources reserved"
			info.get_node("Details").text = "%s\nCost %d E / %d I\nPayer: %s\nDoes not block movement" % [node.state,node.spec.energy,node.spec.iron,payer_text]
			hint_text = "Rail completes when the tile is clear and one covering %s can pay. Cancel is free." % store()
		else:
			info.get_node("HealthText").text = ("Materials on site" if node.materials_covered() else "Needs materials on site") if not node.state.begins_with("Constructing") else node.state
			# A line a material, and the energy only when it costs any, so a two-material plan fits (docs/HUD_EXTRAS.md).
			var lines: PackedStringArray = []
			for material in node.materials():
				lines.append("%s on site %d/%d · built %d/%d" % [str(material).capitalize(),node.on_site(material),node.needed(material),node.added.get(material,0),node.materials()[material]])
			if lines.is_empty(): lines.append("No materials needed")
			lines.append(node.state)
			if node.spec.energy > 0: lines.append("Energy %d/%d from %s" % [node.energy_paid,node.spec.energy,payer_text])
			lines.append("Does not block movement")
			info.get_node("Details").text = "\n".join(lines)
			hint_text = "Unload a Cargo truck here, or right-click with a worker carrying iron, to pile materials on the footprint. Right-click with Deforesters to construct: 5 iron per saw blow, energy charged as they build. Cancel is free; piles stay."
		commands.get_node("Title").text = "PENDING CONSTRUCTION"
		show_button("CancelPlan","Cancel plan")
		return
	if not is_instance_valid(node):
		name_label.text = "Nothing selected"
		info.get_node("HealthText").text = "Select a unit or building"
		info.get_node("Details").text = "Minimap: left-click moves the camera, right-click orders selected units there.\nBlue: friendly · red: hostile\nGrey: neutral · gold: resources"
		commands.get_node("Title").text = "COMMAND CARD"
		hint_text = "Left-click selects. Drag selects units. Right-click gives orders. B opens the build page."
		return
	var units := selected_units()
	var group: Array[Node3D] = []
	if units.is_empty(): group = same_buildings()
	name_label.text = object_name(node) if units.size() <= 1 else "%d units selected" % units.size()
	if group.size() > 1: name_label.text = "%d × %s" % [group.size(),object_name(node)]
	var health = MapOverlay.seen_health(node)
	if health == null:
		# A permanent Iron Mine has no health (docs/PERMANENT_IRON_MINES.md).
		_stage(info.get_node("Health"),false)
		info.get_node("HealthText").text = "Part of the map"
	else:
		info.get_node("Health").max_value = node.max_health
		info.get_node("Health").value = health
		info.get_node("HealthText").text = "Health %d / %d" % [health,node.max_health]
	set_icon(icon_name(node))
	if node.is_in_group("depots"):
		if node.is_in_group("keeps"):
			commands.get_node("Title").text = "KEEP · PRODUCTION"
			_set_state("%s · territory %.0f · %d Food · housing %s" % [team_label(node),node.rules.construction_radius,node.food,KnightHousing.text(get_tree(),node.team)])
			if node.team != "player": show_storage("Loose storage",node.stockpile)
			if node.queue > 0 and not node.pending.is_empty(): show_hub_queue(node,"Researching · " if node.pending[0] == node.STORAGE_JOB else "Training · ")
			info.get_node("Details").text = "Queue %d / %d%s" % [node.queue,node.queue_limit," · Expanded Storage: stores %s" % grouped(node.storage_capacity) if node.storage_researched else ""]
			if node.team == "player":
				show_button("MakeCrates","Make crates")
				if node.can_cancel(): show_button("CancelPlan","Cancel production")
				_storage_tile(node)
				var forester_stats: UnitStats = node.unit_stats_for_kind("forester_maiden")
				show_production("TrainForester",forester_stats.display_name,forester_stats.energy_cost,forester_stats.iron_cost,node,forester_stats.food_cost,forester_stats.wood_cost,forester_stats.unit_id)
				var hound_stats: UnitStats = node.unit_stats_for_kind("warhound")
				show_production("TrainWarhound",hound_stats.display_name,hound_stats.energy_cost,hound_stats.iron_cost,node,hound_stats.food_cost,hound_stats.wood_cost,hound_stats.unit_id)
				var balloon_button: Button = card.get_node("LaunchBalloon")
				var aboard: Array[Node3D] = node.balloon_crates()
				balloon_button.set_meta("detail","%d Wood. Takes up to %d crates of 25 to land you have explored, sets them down and is gone; inside a Keep's range it unloads into that Keep. Opens a manifest of crates from the Keep's stock (%s); with none set it takes the full crates packed beside the Keep (%d ready). 40 health: shot down, it drops nothing." % [KnightHousing.rules().balloon_wood_cost,KnightHousing.rules().balloon_crates,"%d set" % node.balloon_manifest_total() if node.balloon_manifest_total() > 0 else "none set",aboard.size()])
				show_button("LaunchBalloon","Launch balloon")
				var refusal: String = node.balloon_keep_refusal()
				explain(balloon_button,not refusal.is_empty(),refusal)
				var pavilion: UnitStats = node.unit_stats_for_kind("sky_pavilion")
				show_production("FoundKeep","Found Keep",pavilion.energy_cost,pavilion.iron_cost,node,pavilion.food_cost,pavilion.wood_cost,pavilion.unit_id)
				card.get_node("FoundKeep").set_meta("detail","Charters a Sky-Pavilion (%s s prep, %d health, 1 housing) to land you have explored where a Keep could stand. It flies there and sets down a Keep site that is already part built, with the rest of its Wood and Iron: send a Forester Maiden to finish it. It brings no Maiden. If the site is blocked when it lands, it sets down %d Wood and %d Iron instead. Shot down, it drops nothing." % [_seconds(pavilion.build_seconds),pavilion.max_health,pavilion.wood_cost,pavilion.iron_cost])
				hint_text = "Keep stores Food, Wood and Iron locally and trains Forester Maidens and Warhounds; Expanded Storage adds to this Keep's store alone. Found forward Keeps anywhere from 50 Wood and 50 Iron on site (B → K)."
		else:
			commands.get_node("Title").text = "DEPOT · PRODUCTION"
			_set_state("%s · territory %.0f · %+.1f E/s" % [team_label(node),node.rules.construction_radius,node.generation_rate()])
			# Your own Depot's storage shows in the top-right panel instead.
			if node.team != "player": show_storage("Loose storage",node.stockpile)
			if node.queue > 0 and not node.pending.is_empty(): show_hub_queue(node,"Producing · ")
			info.get_node("Details").text = "Queue %d / %d%s" % [node.queue,node.queue_limit," · Expanded Storage: stores %s" % grouped(node.storage_capacity) if node.storage_researched else ""]
			if node.team == "player":
				show_button("MakeCrates","Make crates")
				if node.can_cancel(): show_button("CancelPlan","Cancel production")
				_storage_tile(node)
				# Coal on a tile is the vehicle's full tank, paid with it where new vehicles get no free one (docs/FUEL_BATCH.md).
				show_production("PrintTruck","Depot truck",node.rules.truck_energy_cost,node.rules.truck_iron_cost,node,0,0,&"",node.job_cost("truck").get(&"coal",0))
				show_production("PrintCargo","Cargo vehicle",network.supply_rules.cargo_energy_cost,network.supply_rules.cargo_iron_cost,node,0,0,&"",node.job_cost("cargo").get(&"coal",0))
				var rails = game.get_node("RailNetwork").rules
				show_production("PrintTrain","Train",rails.cargo_energy_cost,rails.cargo_iron_cost,node,0,0,&"",node.job_cost("train").get(&"coal",0))
				hint_text = "Production and research spend this Depot only; Expanded Storage adds to this Depot's storage alone. Train launch/load/unload needs friendly track within %.0f units. Build plans with B." % node.dropoff_range
	elif node.is_in_group("mines"):
		commands.get_node("Title").text = "SHARED MINE · IRON EXTRACTION"
		var lasting: bool = node.has_method("permanent") and node.permanent()
		_set_state("Shared · any side can gather; part of the map, it cannot be destroyed" if lasting else "Shared · any side can gather, repair or destroy")
		# As last seen, in the fog (docs/FOG_OF_WAR.md).
		var left: int = MapOverlay.seen_remaining(node)
		show_progress("Iron reserves","%s / %s" % [grouped(left),grouped(node.amount)],float(left)/maxi(1,node.amount))
		info.get_node("Details").text = "Shared access · no capture"
		hint_text = "Deforesters gather with right-click. Iron Mines are part of the map: none can be built or destroyed." if lasting else "Deforesters gather with right-click. Use its Repair card to repair this shared mine, or Attack to destroy it."
	elif node.is_in_group("research_buildings"): show_research_building(node)
	elif node.is_in_group("production_buildings"):
		commands.get_node("Title").text = node.stats.display_name.to_upper()+" · PRODUCTION"
		var payer = node.assigned_depot
		_set_state("%s · %s" % [team_label(node),("pays from "+str(payer.name)) if node.source_friendly() else "no friendly %s in range" % store()])
		if node.queue > 0 and not node.pending.is_empty():
			var waiting: bool = not node.waiting_for.is_empty()
			var value := short_wait(node.waiting_for) if waiting else "%d%% · %s s left" % [roundi(node.fraction()*100),_seconds(ceilf(node.seconds_left()))]
			show_progress(("Waiting · " if waiting else "Producing · ")+node.unit_stats_for(node.pending[0]).display_name,value,node.fraction())
			var jobs: Array = []
			for scene in node.pending:
				var unit: UnitStats = node.unit_stats_for(scene)
				jobs.append([str(unit.unit_id),unit.display_name])
			show_queue(node,jobs,node.stats.queue_limit,node.fraction(),work_status(node))
		# Several of the same building selected: a line each in place of the one queue (docs/HUD_EXTRAS.md).
		var same := same_buildings()
		if same.size() > 1:
			_stage(context.get_node("Production"),false)
			show_rows(same)
		if is_instance_valid(payer):
			# A Keep pays in Food (docs/ARTHURIAN_KNIGHTS.md); a Depot in energy.
			var primary := ["Food",grouped(payer.food)] if payer.is_in_group("keeps") else ["Energy",grouped(payer.energy)]
			var rows := [primary,["Iron",grouped(payer.iron)],["Queue","%d / %d" % [node.queue,node.stats.queue_limit]]]
			if payer.is_in_group("keeps"): rows.append(["Housing",KnightHousing.text(get_tree(),node.team)])
			set_stats(rows)
		info.get_node("Details").text = "Pays from a friendly "+store()+" whose range covers it:
the one shown while it can, else another that can."
		if node.source_friendly():
			for scene in node.stats.unit_scenes:
				var stats = node.unit_stats_for(scene)
				# Its price, with a vehicle's full tank of coal where new vehicles get no free one (docs/FUEL_BATCH.md).
				var price: Dictionary = node.price_of(scene)
				# The tile names the Depot that would pay: the current one, or another covering one that can.
				var pays = node.payer_for_price(price)
				show_production(production_button_id(stats.unit_id),stats.display_name,stats.energy_cost,stats.iron_cost,pays if pays != null else node.assigned_depot,stats.food_cost,stats.wood_cost,stats.unit_id,price.get(&"coal",0))
		# The Dragon Yard's train (docs/KNIGHTS_RAIL.md): paid by and leaving from a covering Keep with track.
		if node.stats.building_id == &"dragon_yard" and node.team == "player":
			var r := KnightHousing.rules()
			var train_at = KnightRail.train_keep(node)
			var train_keep = train_at if train_at != null else node.assigned_depot
			var tank: int = train_keep.job_cost("train").get(&"coal",0) if is_instance_valid(train_keep) and train_keep.is_in_group("keeps") else 0
			show_production("KeepTrain","Train (%s s, burns coal)" % _seconds(r.train_build_seconds),0,r.train_iron_cost,train_keep,r.train_food_cost,r.train_wood_cost,&"",tank)
			var train_refusal: String = KnightRail.yard_train_refusal(node)
			var train_tile: Button = card.get_node("KeepTrain")
			# Set both ways: the tile shown before any track was laid must come back on once track is down.
			train_tile.disabled = not train_refusal.is_empty()
			if train_tile.disabled: explain(train_tile,true,train_refusal)
			else: train_tile.tooltip_text += "\nBuilt at %s and leaves on its track." % train_at.name
		hint_text = "Production pays from a friendly "+store()+" whose range covers this building, picked for you: the one it has while that one can pay, otherwise the nearest covering one that can."
		_brazier_tile(node)
	elif node.is_in_group("energy_generators"):
		commands.get_node("Title").text = "GENERATOR · LOCAL POWER"
		var source = node.assigned_depot
		_set_state(node.describe_state())
		set_stats([["Output","%.1f E/s" % node.output_rate()],["Burning",str(node.cycle_kind).capitalize() if not node.cycle_kind.is_empty() else "Waiting"],["Cycle","%.1f / %.1fs" % [node.cycle_elapsed,node.cycle_seconds]],["Fuel left",node.fuel_left_text()]])
		if is_instance_valid(source) and node.team != "player": show_storage("%s storage" % source.name,source.stockpile)
		info.get_node("Details").text = "Assigned Depot: %s" % (source.name if is_instance_valid(source) else "none")
		hint_text = "Burns fuel from the Depot whose range it stands in, and banks the energy there. Wood: 1 → %d E / %.1fs. Coal: 1 → %d E / %.1fs. Either uses wood first. Changes apply next cycle. It pauses at the Depot's energy ceiling or full storage, and leaves the Depot's coal reserve for vehicles." % [node.fuel_rules.wood_output,node.fuel_rules.wood_seconds,node.fuel_rules.coal_output,node.fuel_rules.coal_seconds]
		if node.team == "player":
			show_button("ToggleGenerator","Pause" if node.enabled else "Resume")
			set_card(card.get_node("ToggleGenerator"),"generator_pause" if node.enabled else "generator_resume")
			show_fuel_tile("BurnWood","Burn wood","wood",node.fuel_preference)
			show_fuel_tile("BurnCoal","Burn coal","coal",node.fuel_preference)
			show_fuel_tile("BurnEither","Burn either (wood first)","either",node.fuel_preference)
		if is_instance_valid(node.assigned_depot): show_button("FocusAssigned","Focus Depot")
	elif node.is_in_group("hydro_dams"):
		commands.get_node("Title").text = "HYDRO DAM · LOCAL POWER"
		var dam_depot = node.assigned_depot if node.source_valid() else null
		_set_state("%s · %s" % [team_label(node),node.describe_state()])
		set_stats([["Output","%.1f E/s" % node.output_rate()],["Beat","%.1f / %.1fs" % [node.beat_elapsed,node.stats.beat_seconds]]])
		info.get_node("Details").text = "Assigned Depot: %s" % (dam_depot.name if dam_depot != null else "none")
		hint_text = "Stands across a dam channel and burns nothing: every %s s it banks %d E into the friendly Depot whose range covers it, while that Depot has room." % [str(node.stats.beat_seconds),node.stats.energy_per_beat]
		if dam_depot != null: show_button("FocusAssigned","Focus Depot")
	elif node.is_in_group("farms"):
		commands.get_node("Title").text = "LAKESIDE FARM · %d Food/beat" % node.food_per_beat() if node.lakeside else "FARM · FOOD"
		var tiller = node.worker if node.worker_busy() else null
		var status: String = ("harvested by "+str(tiller.name)) if tiller != null else "no Farmer"
		if node.raided: status = "enemy on the field: no Food"
		if not node.covered(): status = "Dormant · needs Keep or Hearth-Wain in range"
		elif node._since_provision < 1.5: status += " · Provisioning Grail"
		_set_state("%s · %s" % [team_label(node),status])
		set_stats([["Food a pick","%d%s" % [node.food_per_beat()," · lakeside" if node.lakeside else ""]],["Farmer","%d / 1" % (1 if tiller != null else 0)]])
		info.get_node("Details").text = "A field units can cross. Its Farmer carries grapes to a Keep or pitched Hearth-Wain in range; with neither, it lies dormant, and an enemy ground unit on it stops it. A Grail Sentinel beside it refills mana, a Food off each payout."
		hint_text = "Right-click the Farm with one Forester Maiden: she becomes its Farmer for good and no longer builds, fells or fights. A Farm takes one Farmer; she may leave a dormant one for another Farm. The Food goes to the nearest Keep or pitched Hearth-Wain."
	elif node.is_in_group("railheads"):
		commands.get_node("Title").text = "RAILHEAD · TRAIN STOP"
		var here: Array[Node3D] = node.trains_here()
		_set_state("%s · %s" % [team_label(node),"%d train%s stopped here" % [here.size(),"" if here.size() == 1 else "s"] if not here.is_empty() else "no train here"])
		info.get_node("Details").text = "A train stop beside your track, with no supply range and no store. Riders get on and off trains here, and a train unloading here sets its crates down round the platform."
		hint_text = "Send a train here with Unload to set its crates down, or to carry riders forward: select the train and Disembark (U). Right-click a stopped train here with foot soldiers to board it."
	elif node.is_in_group("houses"):
		commands.get_node("Title").text = "HOUSE · HOUSING"
		_set_state("%s · %s" % [team_label(node),"+%d housing" % KnightHousing.rules().house_room if node.housed() else "outside every Keep's range: no housing"])
		set_stats([["Housing",KnightHousing.text(get_tree(),node.team)]])
		info.get_node("Details").text = "Housing counts for the whole side while the House stands inside one of its Keeps' range."
		hint_text = "Knights units take housing: Forester, Warhound and Hearth-Wain 1, Marines and Sentinel 2, Azure Dragon 4. Each Keep gives %d, each House in a Keep's range %d." % [KnightHousing.rules().keep_room,KnightHousing.rules().house_room]
	elif node.team != "player":
		# An enemy unit shows only its health and stats: no state, orders, fuel or cargo (docs/SELECTION_INSPECT.md).
		_set_state(team_label(node))
		info.get_node("Details").text = ""
		update_unit_sections(node,true)
		commands.get_node("Title").text = "%s UNIT · INSPECT" % team_label(node).to_upper()
		hint_text = "Enemy units show their health and stats here and never take your orders. Right-click with your own units to attack it."
	else:
		var nearest = nearest_depot(node)
		_set_state("%s · %s%s" % [team_label(node),node.state," · %d queued" % node.order_queue.size() if not node.order_queue.is_empty() else ""])
		var notes: Array[String] = []
		notes.append("Nearest %s: %s · %.1f units away" % ["Keep" if nearest.is_in_group("keeps") else "Depot",nearest.name,node.global_position.distance_to(nearest.global_position)] if nearest != null else "No friendly Depot or Keep")
		if node.fuel_rules != null: notes.append(fuel_note(node))
		if node.is_cargo_vehicle and not node.manifest.is_empty(): notes.append("Manifest: "+node.manifest_text())
		if node.can_gather:
			var sources := SupplySource.candidates(get_tree(),node.global_position,node.team)
			if not sources.is_empty(): notes.append("Pays from and delivers to %s (nearest)" % sources[0].name)
		info.get_node("Details").text = "\n".join(notes)
		update_bars(node)
		update_unit_sections(node)
		commands.get_node("Title").text = "UNIT · ORDERS"
		# A Sky-Pavilion takes no orders either (docs/ROUND3_SKY_PAVILION.md).
		if node.is_in_group("sky_pavilions"):
			info.get_node("Details").text = "Flying to found a Keep\nFlies only where its Keep sent it"
			commands.get_node("Title").text = "SKY-PAVILION"
			hint_text = "A Sky-Pavilion flies to where its Keep sent it and sets down a part-built Keep site for a Forester Maiden to finish; on a blocked site it sets down 50 Wood and 50 Iron. It brings no Maiden and takes no orders. Shot down, it drops nothing."
			return
		# An Air Balloon takes no orders (docs/AIR_BALLOON.md).
		if node.is_in_group("air_balloons"):
			info.get_node("Details").text = "Carrying %s
Flies only where its Keep sent it" % node.cargo_text()
			commands.get_node("Title").text = "AIR BALLOON"
			hint_text = "An Air Balloon flies its crates to where its Keep sent it, sets them down and is gone. It takes no orders. Shot down, it drops nothing."
			return
		show_button("Move","Move")
		show_button("Stop","Stop")
		if node.fuel_active():
			show_button("ToggleRefuel","Auto-refuel: %s" % ("on" if node.auto_refuel else "off"))
			set_card(card.get_node("ToggleRefuel"),"auto_refuel_on" if node.auto_refuel else "auto_refuel_off")
		if node.is_cargo_vehicle:
			var wain: bool = node.is_in_group("hearth_wains")
			if wain: show_button("DeployCargo","Pack up the Hearth" if node.deployed else "Pitch Hearth")
			else: show_button("DeployCargo","Pack up supplies" if node.deployed else "Deploy supplies")
			set_card(card.get_node("DeployCargo"),"pack_supplies" if node.deployed else "deploy_supplies")
			explain(card.get_node("DeployCargo"),not node.supply_transition.is_empty(),"Wait for deploying or packing to finish.")
			show_button("Load","Load crates")
			show_button("Unload","Unload crates")
			show_button("Trips","Trips: %s" % TRIP_LABELS[node.trips])
			set_card(card.get_node("Trips"),"trips_"+str(node.trips))
			if not node.is_in_group("rail_trains") and not wain: show_button("Worksite","Worksite")
			elif node.has_method("can_mine"): show_mine_tile(node)
			var riders = node.get("passengers")
			if riders is Array and not riders.is_empty():
				var free_drop: bool = node.has_method("can_disembark_anywhere") and node.can_disembark_anywhere()
				show_button("Disembark","Disembark %d rider%s" % [riders.size(),"" if riders.size() == 1 else "s"])
				if free_drop:
					card.get_node("Disembark").set_meta("detail","Sets every rider down on open ground round the levitating platform.")
					explain(card.get_node("Disembark"),false,"")
				else:
					card.get_node("Disembark").set_meta("detail","Sets every rider down on open ground round the train. Only while it is stopped at a friendly Depot, Keep or Railhead.")
					explain(card.get_node("Disembark"),node.station() == null,"Stop at a friendly Depot, Keep or Railhead first.")
			var stop_name := ("Keep or Railhead" if node.is_in_group("rail_trains") else "Keep") if store() == "Keep" else "Depot"
			hint_text = "Worksite places a building and fetches exactly its materials. Right-click a build site to fetch for it. Load sets a manifest of crates, then picks a %s. Unload at a %s to unpack, or on open ground to set crates down. Shift queues stops. Trips: %s." % [stop_name,stop_name,TRIP_LABELS[node.trips]]
			if wain:
				var r := KnightHousing.rules()
				card.get_node("DeployCargo").set_meta("detail","Pitched (%s s), it is a Knights supply of %.0f m paid from its hold: plans, Academy and Forge costs, Stoke Braziers and drop-offs. Farms may stand and work in its range, and Grail Sentinels within %.0f m refill their mana from its Food: %d mana for %d Food." % [_seconds(node.mobile_rules.deploy_seconds),r.hearth_radius,r.hearth_medic_radius,r.hearth_medic_points,r.hearth_medic_food])
				hint_text = "Levitating transport & field supply platform: right-click with up to 6 foot units to board and fire moving shots from the armored deck, or Pitch Hearth (D) for a %.0f m Knights supply hub. Trips: %s." % [r.hearth_radius,TRIP_LABELS[node.trips]]
		elif node.is_depot_truck:
			show_button("DeployTruck","Deploy")
			hint_text = "Deploy on an empty Depot footprint. This vehicle does not carry transferable cargo."
		else:
			# An unarmed healer takes Attack too, so a group with Sentinels in it can be sent (docs/PLAYTEST_FIXES_NOV29.md).
			if node._attack_enabled or node.can_heal:
				card.get_node("Attack").set_meta("detail","" if node._attack_enabled else "%s doesn't fire: it walks with the attack to the target or point, healing hurt friends on the way." % (node.unit_stats.display_name if node.unit_stats != null else "This unit"))
				show_button("Attack","Attack")
			if node.get("farmer") == true:
				# A Farmer works only a Farm (docs/KNIGHTS_ECONOMY.md).
				show_button("Gather","Work an empty Farm")
			elif node.can_gather:
				show_button("Gather","Gather")
				show_button("Fell","Fell")
				card.get_node("Fell/Auto").visible = fell_autocast_on()
				show_button("Return","Deliver")
				show_button("DropMaterials","Drop")
				explain(card.get_node("DropMaterials"),node.cargo <= 0,"Nothing carried to drop.")
			if node.can_repair:
				show_button("Repair","Repair")
				var fix: EngineeringRules = node.engineering_rules
				card.get_node("Repair").tooltip_text = "Restore up to %d HP every %.1fs to a building or any unit of yours, for %d energy and %d iron from the Depot or deployed Cargo truck covering it." % [fix.repair_hp,fix.repair_interval,fix.repair_energy,fix.repair_iron]
			if node.can_heal:
				show_button("Heal","Heal")
				var k := KnightHousing.rules()
				card.get_node("Heal").tooltip_text = "Heal: %d HP every %.1fs from its mana (%d / %d), one mana for one HP. Idle or attack-moving, it heals the most hurt friend within %.0f m by itself. A Keep doesn't refill mana: it refills on or beside a working Farm (%d mana a %s s beat, a Food off the Farm's next payout), within %.0f m of a pitched Hearth-Wain (%d mana for %d of its Food) or beside a %s crate (%d mana for %d). Does not heal vehicles." % [node.heal_hp,node.heal_interval,node.med_reserve,node.med_reserve_capacity,node.heal_range,k.draught_points,_seconds(k.draught_beat_seconds),k.hearth_medic_radius,k.hearth_medic_points,k.hearth_medic_food,str(node.med_refill_kind).capitalize(),node.med_refill_points,node.med_refill_cost]
			if node.can_heal and node.get("spell_rules") != null:
				var spells: SpellRules = node.spell_rules
				show_button("Mist","Mist")
				card.get_node("Mist").set_meta("detail","Mist · %d mana: for %.0f s, units inside an %.0f m circle can be seen only from within %.0f m. Cast up to %.0f m away." % [spells.mist_cost,spells.mist_seconds,spells.mist_radius,spells.mist_reveal,spells.cast_range])
				explain(card.get_node("Mist"),not node.spell_blocker("mist").is_empty(),node.spell_blocker("mist"))
				show_button("Slow","Slow")
				card.get_node("Slow").set_meta("detail","Slow · %d mana: enemy units within %.0f m move %d%% slower for %.0f s. Cast up to %.0f m away. Research it at a Forge." % [spells.slow_cost,spells.slow_radius,roundi((1.0-spells.slow_factor)*100),spells.slow_seconds,spells.cast_range])
				explain(card.get_node("Slow"),not node.spell_blocker("slow").is_empty(),node.spell_blocker("slow"))
				show_button("Stimulus","Stimulus")
				card.get_node("Stimulus").set_meta("detail","Stimulus · %d mana: your units within %.0f m that aren't vehicles, the Dragon too, move and attack %d%% faster for %.0f s. Another Stimulus restarts the time. Cast up to %.0f m away." % [spells.stimulus_cost,spells.stimulus_radius,roundi(spells.stimulus_boost*100),spells.stimulus_seconds,spells.stimulus_cast_range])
				explain(card.get_node("Stimulus"),not node.spell_blocker("stimulus").is_empty(),node.spell_blocker("stimulus"))
			if node.has_ability(&"derail"):
				show_button("Derail","Derail")
				explain(card.get_node("Derail"),node.derail_cooldown > 0.0,"Recharging: %d s" % ceili(node.derail_cooldown))
				if node.get("mine_rules") != null:
					show_button("BuyMine","Buy mine")
					var buy: Button = card.get_node("BuyMine")
					var buy_blocker: String = node.buy_mine_blocker()
					explain(buy,not buy_blocker.is_empty(),buy_blocker)
					if buy_blocker.is_empty(): buy.tooltip_text = "Buy mine (Q): %d iron from the covering stockpile. %d of %d mines aboard." % [node.mine_rules.iron_per_mine,node.mines,node.mine_rules.capacity]
					show_button("LayMine","Lay mine")
					var lay: Button = card.get_node("LayMine")
					var blocker: String = node.lay_mine_blocker()
					explain(lay,not blocker.is_empty(),blocker)
					if blocker.is_empty(): lay.tooltip_text = "Lay mine (E): click a point, track included. %d of %d mines aboard. It arms after %.0f s and is then hidden from the other side except near its detectors (Depots, Keeps, Drones, Warhounds). An enemy ground unit within %.0f m sets it off for %d damage; a train on it derails." % [node.mines,node.mine_rules.capacity,node.mine_rules.arm_seconds,node.mine_rules.trigger_radius,node.mine_rules.damage]
			hint_text = "Right-click to move, gather or attack. Workers pay from and deliver to the nearest stockpile unless you right-click a %s. Build plans with B." % store()
			if node.get("farmer") == true: hint_text = "A Farmer works its Farm for good and carries the Food to the nearest Keep. It does not build, fell or fight. If its Farm is lost, right-click an empty Farm."
# Card art that follows the state of a button. Unchanged art is not reassigned, so buttons do not redraw each frame.
func set_card(button: Button, id: String) -> void:
	var path := CARD_FOLDER+"sl_%s.png" % id
	if card_folder != CARD_FOLDER: path = cobalt_card(path)
	if not _icons.has(path): _icons[path] = load(path)
	if button.icon != _icons[path]: button.icon = _icons[path]
func show_button(id: String, text: String) -> void:
	desired_buttons.append(id)
	set_tile(card.get_node(id),text,str(card.get_node(id).get_meta("detail","")))
# Icon-only tile: the label and detail go to the tooltip and the hover line.
func set_tile(button: Button, label: String, detail: String) -> void:
	button.set_meta("label",label)
	if not button.text.is_empty(): button.text = ""
	var key := hotkey_text(button)
	var tip := label+(" [%s]" % key if not key.is_empty() else "")+("\n"+detail if not detail.is_empty() else "")
	if button.tooltip_text != tip: button.tooltip_text = tip
func label_of(button: Button) -> String:
	return str(button.get_meta("label",button.text))
## The Build page's tiles on the same 4 × 4 grid as the card (docs/HUD_CONSOLE.md): each tile shown, in turn from the
## top left, then Pin and Back at the bottom right.
func place_build_tiles() -> void:
	var next := 0
	for button in build_menu.get_node("Actions").get_children():
		if not (button is Button and button.visible): continue
		var slot: int = BUILD_FIXED.get(str(button.name),-1)
		if slot < 0:
			slot = next
			next += 1
		var spot := Vector2((slot%4)*(TILE+TILE_GAP),(slot/4)*(TILE+TILE_GAP))
		if button.position != spot: button.position = spot
		if button.size != Vector2(TILE,TILE): button.size = Vector2(TILE,TILE)
func place_tiles() -> void:
	for button in card.get_children():
		if button is Button and button.visible and SLOTS.has(str(button.name)):
			var slot: int = SLOTS[str(button.name)]
			button.position = Vector2((slot%4)*(TILE+TILE_GAP),(slot/4)*(TILE+TILE_GAP))
			button.size = Vector2(TILE,TILE)
## A hint split for the Tip (docs/RESOURCE_ICONS.md): over a priced tile, its first line (`head`), its price as icons
## (`cost`: [resource, amount, short] each) and the rest (`rest`), the price's words taken off the front of it, so
## "Train Marine [T]\n65 F · 25 I · 2 housing · needs 20 more food" shows as the name, the icons and "Needs 20 more
## food". Anything else is all `head`.
func tip_parts(control: Control, text: String) -> Dictionary:
	var cost: Dictionary = tile_costs.get(str(control.name),{}) if control != null and control.get_parent() == card else {}
	if cost.is_empty(): return {head = text, cost = [], rest = ""}
	var lines := text.split("\n")
	var tail := Array(lines.slice(1))
	if not tail.is_empty():
		var first: String = tail[0]
		if first.begins_with(cost.text): first = first.substr(cost.text.length()).trim_prefix(" · ")
		if first.is_empty(): tail.pop_front()
		else: tail[0] = first.left(1).to_upper()+first.substr(1)
	return {head = lines[0], cost = cost.parts, rest = "\n".join(PackedStringArray(tail))}
# The hint for the hovered control, once the pointer has rested on it. Hidden while a button is held,
# so a hint can never appear in the middle of a click.
func update_tip() -> void:
	var tip: PanelContainer = $Tip
	var hovered := get_viewport().gui_get_hovered_control()
	var mouse := get_viewport().get_mouse_position()
	var text := ""
	var control := hovered
	while control != null and text.is_empty():
		text = control.get_tooltip(mouse-control.get_global_position()) if control.is_inside_tree() else ""
		if text.is_empty(): control = control.get_parent_control()
	var now := Time.get_ticks_msec()/1000.0
	if control != _tip_control: _tip_control = control; _tip_since = now
	var show := control != null and now-_tip_since >= tip_delay and Input.get_mouse_button_mask() == 0
	if tip.visible != show: tip.visible = show
	if not show: return
	var label: Label = tip.get_node("Body/Text")
	var more: Label = tip.get_node("Body/More")
	var cost_line: Control = tip.get_node("Body/Cost")
	var parts := tip_parts(control,text)
	if not parts.cost.is_empty(): cost_line.show_parts(parts.cost)
	if cost_line.visible == parts.cost.is_empty(): cost_line.visible = not parts.cost.is_empty()
	if more.visible == parts.rest.is_empty(): more.visible = not parts.rest.is_empty()
	if label.text != parts.head or more.text != parts.rest:
		label.text = parts.head
		more.text = parts.rest
		# Each wide enough for its longest line, up to TIP_WIDTH; longer lines wrap.
		for each in [label,more]:
			var widest := 0.0
			for line in each.text.split("\n"): widest = maxf(widest,each.get_theme_font("font").get_string_size(line,HORIZONTAL_ALIGNMENT_LEFT,-1,each.get_theme_font_size("font_size")).x)
			each.custom_minimum_size.x = minf(TIP_WIDTH,widest+2)
		tip.size = Vector2.ZERO
	var size := tip.get_combined_minimum_size()
	tip.size = size
	var viewport_size := get_viewport().get_visible_rect().size
	var at := mouse+Vector2(14,18)
	if at.x+size.x > viewport_size.x: at.x = mouse.x-size.x-6
	if at.y+size.y > viewport_size.y: at.y = mouse.y-size.y-8
	tip.position = at.max(Vector2.ZERO)
# Set a label with its hotkey; unchanged text isn't reassigned, so buttons don't relayout each frame.
# Unchanged text isn't reassigned, so buttons don't relayout every frame.
func set_label(button: Button, text: String) -> void:
	if button.text != text: button.text = text
# Production tiles: name over cost. Unaffordable costs turn amber and the tooltip says what's missing.
## The Temple of Science (docs/TEMPLE_OF_SCIENCE.md): its research, under way or to start.
func show_research_building(node: Node3D) -> void:
	commands.get_node("Title").text = node.stats.display_name.to_upper()+" · RESEARCH"
	if node.research.any(func(r): return r.level > 0): show_upgrade_building(node); return
	var payer = node.assigned_depot
	_set_state("%s · %s" % [team_label(node),("pays from "+str(payer.name)) if node.source_friendly() else "no friendly %s in range" % store()])
	if node.researching != null: show_progress("Researching · "+node.researching.display_name,"%d%% · %s s left%s" % [roundi(node.fraction()*100),_seconds(ceilf(node.seconds_left())),node.brazier_note()],node.fraction())
	if is_instance_valid(payer): set_stats([["Energy",grouped(payer.energy)],["Iron",grouped(payer.iron)]])
	var done_names: Array[String] = []
	for entry in node.research:
		if node.is_done(entry.research_id): done_names.append(entry.display_name)
	info.get_node("Details").text = ("Researched: "+", ".join(done_names)) if not done_names.is_empty() else "Research holds for every building and unit of yours.\nPays from a covering Depot when started."
	hint_text = "Research is paid when it starts, from a friendly Depot whose range covers the Temple. Cancel gives the cost back. One research at a time; a finished research holds for your whole side."
	if node.team != "player": return
	if node.researching != null: show_button("CancelPlan","Cancel research")
	for pair in [["Research",Research.MINING_TRAINS],["ResearchMines",Research.MINELAYING]]:
		_research_tile(node,pair[0],pair[1])
## Expanded Storage (docs/DEPOT_STORAGE.md) on a Depot or Keep of yours: queued like a truck and paid by that building
## when it starts (a Keep pays in Food); done, it adds to that building's storage alone. Greyed out once researched there.
func _storage_tile(node: Node3D) -> void:
	var entry: ResearchStats = node.storage_entry()
	if entry == null: return
	var button: Button = card.get_node("DepotStorage")
	# The card shows the building whose store it adds to: a Keep's shows the Keep.
	set_card(button,"research_keep_storage" if node.is_in_group("keeps") else "research_depot_storage")
	if node.storage_researched:
		desired_buttons.append("DepotStorage")
		tint(button,"icon_normal_color",UNAFFORDABLE)
		set_tile(button,entry.display_name+" · researched","%s stores %s." % [node.name,grouped(node.storage_capacity)])
		button.disabled = true
		return
	show_production("DepotStorage","Research %s (%s s)" % [entry.display_name,_seconds(entry.seconds)],entry.energy_cost,entry.iron_cost,node,entry.food_cost,0,&"",entry.coal_cost)
	var blocker: String = node.storage_research_blocker()
	button.disabled = not blocker.is_empty()
	button.tooltip_text += "
"+(entry.summary if blocker.is_empty() else blocker)
## The Stoke Brazier tile (docs/ROUND3_KNIGHTS_COAL.md) on a building of yours that has one: on or off, and burning or not.
func _brazier_tile(node: Node3D) -> void:
	if node.team != "player" or not node.stats.can_stoke_brazier: return
	var button: Button = card.get_node("StokeBrazier")
	var now := "Burning: %sx speed." % _seconds(node.stats.stoked_speed) if node.brazier_lit else ("Unlit: no Coal in the paying Keep, so it works at 1x." if node.brazier_starved else ("Lit while it works." if node.brazier_on else "Off."))
	button.set_meta("detail","While it trains or researches, %sx speed for 1 Coal every %s s from the paying Keep. With no Coal it works at 1x and the queue goes on.\n%s" % [_seconds(node.stats.stoked_speed),_seconds(node.stats.brazier_coal_interval),now])
	show_button("StokeBrazier","Stoke Brazier: %s" % ("on" if node.brazier_on else "off"))
## One research tile on the Temple's card (docs/TEMPLE_OF_SCIENCE.md).
func _research_tile(node: Node3D, tile: String, id: StringName) -> void:
	var entry: ResearchStats = node.research_by_id(id)
	if entry == null: return
	var payer = node.assigned_depot
	var button: Button = card.get_node(tile)
	if node.is_done(id):
		desired_buttons.append(tile)
		tint(button,"icon_normal_color",UNAFFORDABLE)
		set_tile(button,entry.display_name+" · researched",entry.summary)
		button.disabled = true
		return
	var pays = node.payer_for(entry.energy_cost,entry.iron_cost,entry.food_cost,0,entry.coal_cost)
	show_production(tile,"Research "+entry.display_name+" (%s s)" % _seconds(entry.seconds),entry.energy_cost,entry.iron_cost,pays if pays != null else payer,entry.food_cost,0,&"",entry.coal_cost)
	var blocker: String = node.research_blocker(id)
	button.disabled = node.researching != null or (not blocker.is_empty() and pays != null)
	if not button.disabled: button.tooltip_text += "\n"+entry.summary
	elif node.researching != null: button.tooltip_text += "\nResearching now."
## The Foundry's or Forge's card (docs/UPGRADES.md): one tile per upgrade line, offering its next level.
func show_upgrade_building(node: Node3D) -> void:
	var payer = node.assigned_depot
	var keep: bool = node.stats.building_id == &"forge"
	_set_state("%s · %s" % [team_label(node),("pays from "+str(payer.name)) if node.source_friendly() else ("no friendly Keep in range" if keep else "no friendly Depot in range")])
	if node.researching != null: show_progress("Researching · "+node.researching.display_name,"%d%% · %s s left%s" % [roundi(node.fraction()*100),_seconds(ceilf(node.seconds_left())),node.brazier_note()],node.fraction())
	if is_instance_valid(payer): set_stats([["Food",grouped(payer.food)],["Iron",grouped(payer.iron)],["Coal",grouped(payer.coal)]] if keep else [["Energy",grouped(payer.energy)],["Iron",grouped(payer.iron)]])
	var lines: Array[StringName] = []
	var plain: Array[ResearchStats] = []
	for entry in node.research:
		if entry.level > 0 and not entry.line in lines: lines.append(entry.line)
		elif entry.level <= 0: plain.append(entry)
	var levels: Array[String] = []
	for line in lines: levels.append("%s %d/%d" % [_line_title(node,line),Upgrades.level(node,node.team,line),Upgrades.LEVELS])
	info.get_node("Details").text = "Levels: "+" · ".join(levels)
	hint_text = "Each line has three levels, researched in order. Attack adds each weapon's own bonus a level (shown on the unit card); armour takes 1 off every hit a level, never below 1. Paid when started from a covering %s; Cancel gives it back. One research at a time; levels hold for your whole side." % ("Keep" if keep else "Depot")
	if node.team != "player": return
	if node.researching != null: show_button("CancelPlan","Cancel research")
	_brazier_tile(node)
	for i in range(mini(lines.size(),UPGRADE_TILES)):
		var line := lines[i]
		var id := "Upgrade%d" % (i+1)
		var button: Button = card.get_node(id)
		set_card(button,"upgrade_"+str(line))
		var have := Upgrades.level(node,node.team,line)
		if have >= Upgrades.LEVELS:
			desired_buttons.append(id)
			if button.has_meta("research"): button.remove_meta("research")
			tint(button,"icon_normal_color",UNAFFORDABLE)
			set_tile(button,"%s · all %d levels" % [_line_title(node,line),Upgrades.LEVELS],"Researched in full.")
			button.disabled = true
			continue
		var entry: ResearchStats = node.research_by_id(Upgrades.research_id(line,have+1))
		if entry == null: continue
		button.set_meta("research",entry.research_id)
		var pays = node.payer_for(entry.energy_cost,entry.iron_cost,entry.food_cost,0,entry.coal_cost)
		show_production(id,"Research "+entry.display_name+" (%s s)" % _seconds(entry.seconds),entry.energy_cost,entry.iron_cost,pays if pays != null else payer,entry.food_cost,0,&"",entry.coal_cost)
		var blocker: String = node.research_blocker(entry.research_id)
		button.disabled = node.researching != null or (not blocker.is_empty() and pays != null)
		if not button.disabled: button.tooltip_text += "\n"+entry.summary
		elif node.researching != null: button.tooltip_text += "\nResearching now."
		elif not blocker.is_empty(): button.tooltip_text += "\n"+blocker
	# Research that is not an upgrade line: the Forge's Slow, Sundering Lances and Forest Camouflage
	# (docs/MIST_AND_SLOW.md, docs/ROUND3_SPELLS_AND_RESEARCH.md).
	for i in range(plain.size()):
		if lines.size()+i >= UPGRADE_TILES: break
		var entry := plain[i]
		var id := "Upgrade%d" % (lines.size()+i+1)
		var button: Button = card.get_node(id)
		set_card(button,"research_"+String(entry.research_id))
		if node.is_done(entry.research_id):
			desired_buttons.append(id)
			if button.has_meta("research"): button.remove_meta("research")
			tint(button,"icon_normal_color",UNAFFORDABLE)
			set_tile(button,entry.display_name+" · researched",entry.summary)
			button.disabled = true
			continue
		button.set_meta("research",entry.research_id)
		var pays = node.payer_for(entry.energy_cost,entry.iron_cost,entry.food_cost,0,entry.coal_cost)
		show_production(id,"Research "+entry.display_name+" (%s s)" % _seconds(entry.seconds),entry.energy_cost,entry.iron_cost,pays if pays != null else payer,entry.food_cost,0,&"",entry.coal_cost)
		var blocker: String = node.research_blocker(entry.research_id)
		button.disabled = node.researching != null or (not blocker.is_empty() and pays != null)
		if not button.disabled: button.tooltip_text += "\n"+entry.summary
		elif node.researching != null: button.tooltip_text += "\nResearching now."
		elif not blocker.is_empty(): button.tooltip_text += "\n"+blocker
## "Infantry Weapons" from the line's level-1 entry.
func _line_title(node: Node3D, line: StringName) -> String:
	var entry: ResearchStats = node.research_by_id(Upgrades.research_id(line,1))
	return entry.display_name.trim_suffix(" I") if entry != null else str(line)
## A train's Mine iron tile: open once Mining Trains is researched (docs/TEMPLE_OF_SCIENCE.md).
func show_mine_tile(node: Node3D) -> void:
	show_button("MineIron","Mine iron")
	explain(card.get_node("MineIron"),not node.can_mine(),"Research Mining Trains at a Temple of Science first.")
## A price in words, for the Build and production tiles and a selected unit's Cost: "100 E · 50 I", or once it has
## Food, Wood or Coal in it, only the parts it has. The housing a Knights unit (`unit_id`) takes is part of its price.
static func price_text(energy: int, iron: int, food := 0, wood := 0, coal := 0, unit_id: StringName = &"") -> String:
	var text := "%d E · %d I" % [energy,iron]
	if food > 0 or wood > 0 or coal > 0:
		var parts := PackedStringArray()
		if food > 0: parts.append("%d F" % food)
		if wood > 0: parts.append("%d W" % wood)
		if energy > 0: parts.append("%d E" % energy)
		if iron > 0: parts.append("%d I" % iron)
		if coal > 0: parts.append("%d C" % coal)
		text = " · ".join(parts)
	var housing := KnightHousing.cost(unit_id) if not unit_id.is_empty() else 0
	if housing > 0: text += " · %d housing" % housing
	return text
func show_production(id: String, title: String, energy_cost: int, iron_cost: int, payer: Node, food_cost := 0, wood_cost := 0, unit_id: StringName = &"", coal_cost := 0) -> void:
	desired_buttons.append(id)
	var button: Button = card.get_node(id)
	# What is missing is worded as the warning on a refused click words it (docs/SHORTFALL_WARNINGS.md).
	var price := Shortfall.price(energy_cost,iron_cost,food_cost,wood_cost,coal_cost)
	var missing := Array(Shortfall.missing(payer,price))
	# Knights training waits for housing (docs/KNIGHTS_ECONOMY.md).
	var room := Shortfall.housing(get_tree(),"player",unit_id) if not unit_id.is_empty() else ""
	if not room.is_empty(): missing.append(room)
	var cost_text := price_text(energy_cost,iron_cost,food_cost,wood_cost,coal_cost,unit_id)
	# The hint shows the price as icons, red where the payer is short (docs/RESOURCE_ICONS.md).
	var short := Shortfall.short_kinds(payer,price)
	var parts: Array = []
	for kind in Shortfall.ORDER:
		if price.has(kind): parts.append([kind,int(price[kind]),short.has(kind)])
	var housing := KnightHousing.cost(unit_id) if not unit_id.is_empty() else 0
	if housing > 0: parts.append([&"housing",housing,not room.is_empty()])
	tile_costs[id] = {parts = parts, text = cost_text}
	if missing.is_empty():
		untint(button,"icon_normal_color")
		set_tile(button,title,"%s · from %s" % [cost_text,payer.name if is_instance_valid(payer) else "the paying "+store()])
	else:
		tint(button,"icon_normal_color",UNAFFORDABLE)
		set_tile(button,title,"%s · needs %s" % [cost_text," and ".join(missing)])
# Disabled actions stay visible and explain why.
func explain(button: Button, disabled: bool, reason: String) -> void:
	button.disabled = disabled
	if button.has_meta("label"): set_tile(button,label_of(button),reason if disabled else str(button.get_meta("detail","")))
	elif disabled: button.tooltip_text = reason
	elif button.tooltip_text == reason: button.tooltip_text = ""
func close_build() -> void:
	global_build_open = false
	worksite_open = false
	crate_page_open = false
	game.global_plan_kind = &""
	if game.pending_unit_command == "pin": game.pending_unit_command = ""
	game.placing_rail = false
	game.placing_road = false
	game.placing_depot = false
	game.placing_generator = false
	game.placing_structure = &""
	network.clear_builder()
## Selected player units that can fell.
func fellers() -> Array:
	return get_tree().get_nodes_in_group("units").filter(func(u): return u.team == "player" and u.is_selected and u.can_gather and not u.is_cargo_vehicle and not u.is_depot_truck)
## True when every selected unit that can fell has autocast on.
func fell_autocast_on() -> bool:
	var units := fellers()
	return not units.is_empty() and units.all(func(u): return u.fell_autocast)
## Autocast Fell on for the selection, or off when it is already on for all of it.
func toggle_fell_autocast() -> void:
	var units := fellers()
	if units.is_empty(): return
	var on := not fell_autocast_on()
	for unit in units: unit.set_fell_autocast(on)
	card.get_node("Fell/Auto").visible = on
	game.notify("Autocast Fell on: idle Deforesters fell the trees round where they are left." if on else "Autocast Fell off.")
func stop_units() -> void:
	for unit in selected_units():
		unit.order_queue.clear()
		if unit.is_cargo_vehicle: unit.cancel_supply_route()
		else: unit._stop_route(); unit.order = "idle"; unit.source = null; unit.order_target = null
func return_units() -> void:
	for unit in selected_units():
		if not unit.is_cargo_vehicle and not unit.is_depot_truck:
			unit.order_queue.clear()
			unit.command_return(unit.supply_payer if unit.supply_payer_explicit else nearest_depot(unit))
			# Only a stockpile the player chose stays the drop-off for later trips.
			unit.return_explicit = unit.supply_payer_explicit
## The player's Keep whose balloon manifest the Load page shows while Launch balloon is armed, or null.
func balloon_keep() -> Node3D:
	if game.pending_unit_command != "launch_balloon" or not is_instance_valid(shown) or not shown.is_in_group("keeps") or shown.team != "player": return null
	return shown
# The Load page: a manifest of crates for the selected vehicles (docs/CRATE_MANIFESTS.md), or for the selected
# Keep's balloon while Launch balloon is armed.
func edit_manifest(kind: StringName, fill := false) -> void:
	var keep := balloon_keep()
	if keep != null:
		if not (keep.balloon_manifest_fill(kind) if fill else keep.balloon_manifest_add(kind)): game.notify("A balloon carries %d crates. Take one off to change the mix." % KnightHousing.rules().balloon_crates)
		return
	var changed := false
	for unit in selected_units():
		if unit.is_cargo_vehicle and (unit.manifest_fill(kind) if fill else unit.manifest_add(kind)): changed = true
	if not changed: game.notify("The manifest is full. Clear it to change the mix.")
func lower_manifest(kind: StringName, every := false) -> void:
	var keep := balloon_keep()
	if keep != null:
		if not keep.balloon_manifest_remove(kind,every): game.notify("No %s crates on the balloon's manifest to take off." % kind)
		return
	var changed := false
	for unit in selected_units():
		if unit.is_cargo_vehicle and unit.manifest_remove(kind,every): changed = true
	if not changed: game.notify("No %s crates on the manifest to take off." % kind)
func clear_manifest() -> void:
	var keep := balloon_keep()
	if keep != null: keep.balloon_manifest.clear()
	for unit in selected_units():
		if unit.is_cargo_vehicle: unit.manifest.clear()
func update_manifest_panel() -> void:
	var keep := balloon_keep()
	if keep != null:
		_update_balloon_manifest(keep)
		return
	var vehicle := selected_cargo()
	manifest_panel.get_node("Head/Label").text = "Load manifest"
	manifest_panel.get_node("Hint").text = "Add crates, then left-click a %s on the map or minimap. Click a crate to pick it up instead. Shift queues." % store()
	manifest_panel.get_node("Head/Value").text = "%d / %d crates" % [vehicle.manifest_total(),vehicle.crate_slots()]
	var planned: Array[Dictionary] = []
	for kind in ResourceStockpile.KINDS:
		for i in range(vehicle.manifest.get(kind,0)): planned.append({kind = kind, amount = ResourceStockpile.CRATE})
	manifest_panel.get_node("Pips").show_crates(planned,vehicle.crate_slots())
	for pair in [["Iron","Iron"],["Wood","Wood"],["Coal","Coal"],["Food","Food"]]:
		set_tile(load_tiles.get_node(pair[0]),pair[1]+" crate","Adds one crate to the manifest. Shift fills every free slot.\nRight-click takes one off; Shift+right-click takes them all off.")
		load_tiles.get_node(pair[0]).disabled = false
		load_tiles.get_node(pair[0]).visible = true
	# Food rides any train, either side's (docs/ROUND3_TROOP_TRAINS.md); other vehicles carry it for the Knights.
	load_tiles.get_node("Food").visible = has_arthurian_faction() or vehicle.is_in_group("rail_trains")
	set_tile(load_tiles.get_node("Clear"),"Clear manifest","Removes every crate from the manifest.")
## The Load page as the balloon's manifest: up to `balloon_crates` crates of Food, Wood, Iron or Coal from the Keep.
func _update_balloon_manifest(keep: Node3D) -> void:
	var slots: int = KnightHousing.rules().balloon_crates
	var set_up: int = keep.balloon_manifest_total()
	manifest_panel.get_node("Head/Label").text = "Balloon manifest"
	manifest_panel.get_node("Hint").text = "Add crates from the Keep's stock, then left-click explored land on the map or minimap. Left empty, it takes the crates packed beside the Keep."
	manifest_panel.get_node("Head/Value").text = "%d / %d crates" % [set_up,slots] if set_up > 0 else "%d beside the Keep" % keep.balloon_crates().size()
	var planned: Array[Dictionary] = []
	for kind in keep.BALLOON_KINDS:
		for i in range(keep.balloon_manifest.get(kind,0)): planned.append({kind = kind, amount = ResourceStockpile.CRATE})
	manifest_panel.get_node("Pips").show_crates(planned,slots)
	for pair in [["Iron",&"iron"],["Wood",&"wood"],["Coal",&"coal"],["Food",&"food"]]:
		var tile: Button = load_tiles.get_node(pair[0])
		set_tile(tile,"%s crate" % str(pair[1]).capitalize(),"Puts a crate of 25 %s from %s's stock (%d) on the balloon. Shift fills every free slot.\nRight-click takes one off; Shift+right-click takes them all off." % [str(pair[1]).capitalize(),keep.name,keep.stockpile.amount(pair[1])])
		tile.disabled = false
		tile.visible = true
	set_tile(load_tiles.get_node("Clear"),"Clear manifest","Empties the balloon's manifest: it then takes the full crates packed beside the Keep.")
func show_fuel_tile(id: String, label: String, mode: String, current: String) -> void:
	show_button(id,label)
	var button: Button = card.get_node(id)
	if mode == current: untint(button,"icon_normal_color")
	else: tint(button,"icon_normal_color",UNSELECTED)

## The Worksite page: the build page for the selected trucks (docs/TRUCK_WORKSITES.md).
func open_worksite() -> void:
	if worksite_trucks().is_empty(): return
	close_build()
	game.cancel_armed()
	global_build_open = true
	worksite_open = true
	shown = selected_object()
	refresh_global_menu()
	game.notify("Worksite: choose a building, then place it. The selected trucks fetch exactly its materials.")
func worksite_trucks() -> Array[Node3D]:
	var trucks: Array[Node3D] = []
	for unit in selected_units():
		if unit.is_cargo_vehicle and not unit.is_in_group("rail_trains"): trucks.append(unit)
	return trucks
## The Depot's Make crates page: each resource tile sets down one full crate beside it.
func open_crate_page() -> void:
	if not is_instance_valid(shown) or not shown.is_in_group("depots"): return
	game.cancel_armed()
	crate_page_open = true
	game.notify("Make crates: each tile sets down a full %d-unit crate beside %s. Shift makes five. Esc closes." % [ResourceStockpile.CRATE,shown.name])
const CRATE_BATCH := 5
func make_crates(kind: StringName, batch := false) -> int:
	if not is_instance_valid(shown) or not shown.is_in_group("depots"): return 0
	var made := 0
	for i in range(CRATE_BATCH if batch else 1):
		if shown.stockpile.amount(kind) < ResourceStockpile.CRATE:
			if made == 0: game.notify("%s needs %d %s for a crate." % [shown.name,ResourceStockpile.CRATE,kind])
			break
		if CrateYard.pack(shown,kind) == null:
			if made == 0: game.notify("No open tile beside %s for a crate." % shown.name)
			break
		made += 1
	if made > 0: game.notify("%d %s crate%s set down beside %s." % [made,kind,"" if made == 1 else "s",shown.name])
	return made
func update_crate_page() -> void:
	for pair in [["Iron",&"iron"],["Wood",&"wood"],["Coal",&"coal"],["Food",&"food"]]:
		var button: Button = load_tiles.get_node(pair[0])
		if pair[1] == &"food":
			button.visible = has_arthurian_faction() or (is_instance_valid(shown) and shown.stockpile.amount(&"food") > 0)
		var short: bool = shown.stockpile.amount(pair[1]) < ResourceStockpile.CRATE
		set_tile(button,pair[0]+" crate","Sets down a full %d-unit %s crate beside the %s. Shift makes %d." % [ResourceStockpile.CRATE,pair[1],"Keep" if is_instance_valid(shown) and shown.is_in_group("keeps") else "Depot",CRATE_BATCH])
		explain(button,short,"Needs %d %s here." % [ResourceStockpile.CRATE,pair[1]])
func open_global_build() -> void:
	close_build()
	game.pending_unit_command = ""
	global_build_open = true
	shown = selected_object()
	refresh_global_menu()
func begin_global_placement(kind: StringName) -> void:
	game.pending_unit_command = ""
	game.placing_rail = false; game.placing_road = false; game.placing_depot = false; game.placing_generator = false; game.placing_structure = &""
	game.global_plan_kind = &""
	if kind == &"road":
		# King's Roads (docs/KINGS_ROADS.md): two clicks, the road found over open land between them.
		game.placing_road = true
		game.notify(game.ROAD_HELP)
		return
	if kind == &"rail":
		# Track connects two buildings: the player picks them and the game suggests the path (docs/RAIL_PLANNING.md).
		game.placing_rail = true
		game.notify(game.rail_help())
		return
	game.global_plan_kind = kind
	game.notify("Click valid terrain to place an unpaid %s plan. Esc cancels placement; existing plans remain." % network.plan_spec(kind).title)
func refresh_global_menu() -> void:
	build_menu.get_node("Actions/Pin").visible = not worksite_open
	# The Knights lay track once they have a Dragon Yard (docs/KNIGHTS_RAIL.md).
	build_menu.get_node("Actions/Rail").visible = not worksite_open and (build_kind_offered(&"rail") or (knights_build() and KnightRail.has_dragon_yard(game,"player")))
	var arthurian := knights_build() and not worksite_open
	build_menu.get_node("Actions/Keep").visible = arthurian
	build_menu.get_node("Actions/Chapterhouse").visible = arthurian
	build_menu.get_node("Actions/Farm").visible = arthurian
	build_menu.get_node("Actions/House").visible = arthurian
	build_menu.get_node("Actions/Forge").visible = arthurian
	build_menu.get_node("Actions/DragonYard").visible = arthurian
	build_menu.get_node("Actions/Road").visible = arthurian
	# Either side's Forward Railhead (docs/ROUND3_TROOP_TRAINS.md).
	build_menu.get_node("Actions/Railhead").visible = not worksite_open
	# Iron Mines stand on the map from the start and cannot be built (docs/PERMANENT_IRON_MINES.md).
	build_menu.get_node("Actions/Mine").visible = not network.engineering_rules.permanent_iron_mines
	for pair in [[&"depot","Depot"],[&"generator","Generator"],[&"barracks","Barracks"],[&"tank_factory","TankFactory"],[&"temple_of_science","Temple"],[&"foundry","Foundry"]]:
		build_menu.get_node("Actions/"+pair[1]).visible = build_kind_offered(pair[0])
	# The Hydro Dam is offered only on a map with dam channels, and trucks cannot unload on water.
	build_menu.get_node("Actions/HydroDam").visible = build_kind_offered(&"hydro_dam") and not worksite_open and dam_sites_exist()
	if worksite_open:
		bank_line = "Delivers: exact materials"
		bank_hint = "The selected trucks load exactly what the building needs and unload it on the footprint. A covering stockpile pays the energy as Deforesters build."
		for pair in [[&"depot","Depot"],[&"generator","Generator"],[&"barracks","Barracks"],[&"tank_factory","TankFactory"],[&"temple_of_science","Temple"],[&"foundry","Foundry"],[&"iron_mine","Mine"],[&"coal_mine","CoalMine"]]:
			var spec: Dictionary = network.plan_spec(pair[0])
			var button: Button = build_menu.get_node("Actions/"+pair[1])
			button.disabled = false
			set_tile(button,spec.title+" worksite","%d E · %d I · the trucks bring the %d iron; energy is paid as Deforesters build" % [spec.energy,spec.iron,spec.iron])
		return
	var pin_name := str(global_payer.name) if global_pinned and SupplySource.available(global_payer,"player") else ""
	if not global_pinned: bank_line = "Pays: Auto (nearest)"
	elif pin_name.is_empty(): bank_line = "Pays: pin lost · plans wait"
	else: bank_line = "Pays: %s only" % pin_name
	bank_hint = "Wood and iron must be delivered to the footprint first; then workers build it. Track pays fully from a covering Keep. No pooled resources." if store() == "Keep" else "One covering Depot or deployed Cargo truck pays each plan's energy as Deforesters build it. Iron must be delivered to the footprint first. Rails pay fully from Depots. No pooled resources."
	var road_rules := KnightHousing.rules()
	set_tile(build_menu.get_node("Actions/Road"),"King's Road","1 W per %s m · from a Keep covering either end · your ground units go %d%% faster on it" % [RoadNetwork.metres_per_wood(road_rules),roundi((road_rules.road_speed_scale-1.0)*100.0)])
	set_card(build_menu.get_node("Actions/Pin"),"unpin_payer" if global_pinned else "pin_payer")
	set_tile(build_menu.get_node("Actions/Pin"),"Unpin payer (back to Auto)" if global_pinned else "Pin payer","New plans pay from the nearest covering stockpile that can pay." if global_pinned else "Pick one %s on the map or minimap; new plans pay only from it." % payers_text())
	for pair in [[&"depot","Depot"],[&"generator","Generator"],[&"hydro_dam","HydroDam"],[&"barracks","Barracks"],[&"tank_factory","TankFactory"],[&"temple_of_science","Temple"],[&"foundry","Foundry"],[&"iron_mine","Mine"],[&"coal_mine","CoalMine"],[&"rail","Rail"],[&"keep","Keep"],[&"chapterhouse","Chapterhouse"],[&"farm","Farm"],[&"house","House"],[&"forge","Forge"],[&"dragon_yard","DragonYard"],[&"railhead","Railhead"]]:
		var spec: Dictionary = network.plan_spec(pair[0])
		var button: Button = build_menu.get_node("Actions/"+pair[1])
		button.disabled = false
		if pair[0] == &"rail":
			var rails = game.get_node("RailNetwork")
			set_tile(button,"Maglev track","%d I straight · %d I curve · laid end to end, %s-paid" % [rails.cost("straight"),rails.cost("curve"),store()])
		elif pair[0] == &"keep":
			set_tile(button,spec.title,"%d W · %d I · site materials only, no Keep range needed" % [spec.wood,spec.iron])
		elif pair[0] == &"chapterhouse":
			set_tile(button,spec.title,"%d F · %d W · %d I · from a covering Keep's stock, else Wood & Iron on site" % [spec.food,spec.wood,spec.iron])
		elif pair[0] == &"forge":
			set_tile(button,spec.title,"%d W · %d I · from a covering Keep's stock, else on site · researches Arms and Mail" % [spec.wood,spec.iron])
		elif pair[0] == &"farm":
			set_tile(button,spec.title,"%d W · inside a Keep's range, from its stock · one Forester picks grapes for Food" % spec.wood)
		elif pair[0] == &"dragon_yard":
			set_tile(button,spec.title,"%d W · %d I · inside a Keep's range, from its stock · raises Azure Dragons and Hearth-Wains, builds coal trains and lets your Keeps lay track" % [spec.wood,spec.iron])
		elif pair[0] == &"house":
			set_tile(button,spec.title,"%d W · +%d housing while inside a Keep's range" % [spec.wood,KnightHousing.rules().house_room])
		elif pair[0] == &"railhead":
			set_tile(button,spec.title,"%d I · beside your track, anywhere · a train stop where riders get on and off and crates are set down; no supply range, stores nothing" % spec.iron)
		elif pair[0] == &"hydro_dam":
			var dam: HydroDamStats = network.HYDRO_DAM_STATS
			set_tile(button,spec.title,"%d I · across a dam channel between lakes · iron delivered to the site · banks %d E every %s s into the Depot whose range covers it" % [spec.iron,dam.energy_per_beat,str(dam.beat_seconds)])
		else: set_tile(button,spec.title,"%d E · %d I · iron delivered to the site, energy as built" % [spec.energy,spec.iron])
## Whether this map has dam channels for the Hydro Dam (TerrainGrid.dam_channels).
func dam_sites_exist() -> bool:
	var channels = game.ground.get("dam_channels") if game.ground != null else null
	return channels != null and not channels.is_empty()
func toggle_pin() -> void:
	if not global_pinned:
		game.global_plan_kind = &""
		game.pending_unit_command = "pin"
		game.notify("Pin: choose a paying %s on the map or minimap." % payers_text())
		return
	global_pinned = false; global_payer = null
	game.notify("New plans pay from the nearest covering %s that can pay." % payers_text())

# Map picking for Load, Unload and Pin: the card becomes a prompt, and eligible stops pulse on the minimap.
func pick_prompt() -> String:
	if crate_page_open:
		if is_instance_valid(shown) and shown.is_in_group("depots") and shown.team == "player": return "MAKE CRATES"
		crate_page_open = false
	match game.pending_unit_command:
		"load":
			if selected_cargo() != null: return "LOAD · CHOOSE A STOP"
		"launch_balloon":
			if balloon_keep() != null: return "LAUNCH BALLOON · CHOOSE A POINT"
		"unload":
			if selected_cargo() != null: return "UNLOAD · CHOOSE A STOP\nLeft-click a "+store()+" on the map or minimap to unpack there, a build site to deliver its materials, or open ground to set crates down. Shift queues. Right-click or Esc cancels."
		"pin":
			if global_build_open: return "PIN A PAYER\nLeft-click a "+payers_text()+" on the map or minimap. New plans pay only from it. Right-click or Esc cancels."
	return ""
func pick_stops() -> Array[Node3D]:
	var stops: Array[Node3D] = []
	# The balloon's manifest page waits for a point, not a stop.
	if pick_prompt().is_empty() or crate_page_open or balloon_keep() != null: return stops
	var vehicle := selected_cargo()
	# Railheads are stops for trains only (docs/ROUND3_TROOP_TRAINS.md); shipment_endpoint refuses them to trucks.
	for group in ["depots","mobile_supplies","railheads"]:
		if group == "railheads" and game.pending_unit_command == "pin": continue
		for node in get_tree().get_nodes_in_group(group):
			if (SupplySource.available(node,"player") if game.pending_unit_command == "pin" else vehicle.shipment_endpoint(node)): stops.append(node)
	if game.pending_unit_command == "unload":
		for plan in get_tree().get_nodes_in_group("construction_plans"):
			if vehicle.stop_valid("unload",plan,plan.global_position): stops.append(plan)
	return stops
func pick_stop(stop: Node3D, queued := false) -> void:
	var mode: String = game.pending_unit_command
	if not pick_stops().has(stop):
		var train: bool = mode != "pin" and selected_cargo() != null and selected_cargo().is_in_group("rail_trains")
		game.notify("Pick a friendly %s." % (("Keep or Railhead" if store() == "Keep" else "Depot, Keep or Railhead") if train else payers_text()))
		return
	if mode == "pin":
		global_payer = stop; global_pinned = true
		game.pending_unit_command = ""
		game.notify("New plans pay only from %s. Press Pin again for Auto." % stop.name)
		return
	var ordered := 0
	for unit in selected_units():
		if unit.is_cargo_vehicle and unit.stop_valid(mode,stop,stop.global_position):
			game.give_order(unit,{kind = mode, target = stop, point = stop.global_position},queued)
			ordered += 1
	if ordered == 0: game.notify("Can't %s at %s." % [mode,stop.name]); return
	game.notify("%s at %s %s." % [mode.capitalize(),stop.name,"queued" if queued else "ordered"])
	if not queued: game.pending_unit_command = ""
