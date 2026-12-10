extends RefCounted
## Shows every command card of each faction on a live HUD and reads its tiles (docs/CUSTOM_HOTKEYS.md): in a Cyborg
## match each unit, a train with a rider, the Depot and its crate page, each building, Two Lakes' Build page (it has the
## Hydro Dam) and a truck's Load page; in a Knights match each unit, a Hearth-Wain, a Knights train with a rider, the
## Keep and its balloon manifest, the Academy and each other building, the Build page and the Hearth-Wain's Load page.
## A card without a single tile (a Farm's, a House's) is left out.
##
## scripts/tools/build_hotkey_cards.gd saves what it reads as scripts/ui/hotkey_cards.gd, for the Hotkeys screen's
## command cards; tests/hotkey_factions_test.gd runs it again to check every keyed tile against the panel and the saved
## cards against the HUD.
const MAPS := {&"cyborgs": "res://scenes/maps/resource_skirmish.tscn", &"arthurian_knights": "res://scenes/maps/arthurian_skirmish.tscn"}
## The Build page with the Hydro Dam, which only maps with dam sites show.
const DAM_MAP := "res://scenes/maps/lakes_skirmish.tscn"
## The grid's pitch: a 46 px tile and its 4 px gap (skirmish_hud.gd TILE and TILE_GAP).
const PITCH := 50.0
var tree: SceneTree
var game: Node3D
var hud: CanvasLayer
## Riders put aboard the trains, outside the tree: freed by `finish()`.
var riders: Array[Node] = []
## Faction → its cards in the order they were shown: {name, group, icon, tiles}. Each tile is [slot, action, card
## image, label], the slot row-major on the 4 × 4 grid.
var cards := {&"cyborgs": [], &"arthurian_knights": []}
## Called on each card as it shows, with the faction and a label naming what is shown ("Cyborgs Depot"). It returns
## false to stop the sweep, which then returns false itself.
var visit := Callable()

func _init(scene_tree: SceneTree) -> void:
	tree = scene_tree

## Shows every card of both factions in turn. False when `visit` stopped it, or a building found no room.
func run() -> bool:
	await load_map(MAPS[&"cyborgs"])
	var depot: Node3D = game.depot
	var units: Array = [game.get_node("Entities/Units/Infantry"),game.get_node("Entities/Units/StarterTruck")]
	for scene in ["scout","grenadier","tank","motorcycle","drone","ubermech","depot_truck"]:
		units.append(spawn("res://scenes/gameplay/%s.tscn" % scene,"Entities/Units",depot.global_position+Vector3(-14,0,12)))
	units.append(train_with_rider("res://scenes/gameplay/train.tscn","res://scenes/gameplay/infantry.tscn",depot.global_position+Vector3(14,0,12)))
	for unit in units:
		show([unit])
		if not await take(&"cyborgs","Units","Cyborgs %s" % unit.name): return false
	show([],depot)
	if not await take(&"cyborgs","Buildings","Cyborgs Depot"): return false
	hud.open_crate_page()
	if not await take(&"cyborgs","Pages","Cyborgs crate page","Crate page"): return false
	hud.crate_page_open = false
	for scene in ["barracks","tank_factory","temple_of_science","foundry","energy_generator"]:
		var building := build_near("res://scenes/gameplay/%s.tscn" % scene,depot)
		if building == null: return false
		show([],building)
		if not await take(&"cyborgs","Buildings","Cyborgs %s" % scene): return false
	show([units[1]])
	game.pending_unit_command = "load"
	if not await take(&"cyborgs","Pages","Cyborgs Load page","Load page"): return false
	game.pending_unit_command = ""
	show([])
	hud.open_global_build()
	if not await take(&"cyborgs","Pages","Cyborgs Build page (First Contact)",""): return false
	hud.close_build()
	await load_map(DAM_MAP)
	show([])
	hud.open_global_build()
	if not await take(&"cyborgs","Pages","Cyborgs Build page","Build page"): return false
	hud.close_build()

	await load_map(MAPS[&"arthurian_knights"])
	var keep: Node3D = game.get_node("Entities/Buildings/Keep")
	var knights: Array = []
	for name in ["ForesterMaiden1","Warhound","RoundTableMarine","GrailSentinel","QuestingMarine","AzureDragon"]: knights.append(game.get_node("Entities/Units/"+name))
	var wain := spawn("res://scenes/gameplay/hearth_wain.tscn","Entities/Units",keep.global_position+Vector3(-14,0,12))
	knights.append(wain)
	knights.append(train_with_rider("res://scenes/gameplay/knights_train.tscn","res://scenes/gameplay/round_table_marine.tscn",keep.global_position+Vector3(14,0,12)))
	for unit in knights:
		show([unit])
		if not await take(&"arthurian_knights","Units","Knights %s" % unit.name): return false
	show([],keep)
	if not await take(&"arthurian_knights","Buildings","Knights Keep"): return false
	hud.card.get_node("LaunchBalloon").pressed.emit()
	hud._process(0)
	if hud.balloon_keep() != null:
		if not await take(&"arthurian_knights","Pages","Knights balloon manifest","Balloon manifest"): return false
	game.pending_unit_command = ""
	show([],game.get_node("Entities/Buildings/Academy"))
	if not await take(&"arthurian_knights","Buildings","Knights Academy"): return false
	for scene in ["dragon_yard","forge","farm","house"]:
		var building := build_near("res://scenes/gameplay/%s.tscn" % scene,keep)
		if building == null: return false
		show([],building)
		if not await take(&"arthurian_knights","Buildings","Knights %s" % scene): return false
	show([wain])
	game.pending_unit_command = "load"
	if not await take(&"arthurian_knights","Pages","Knights Load page","Load page"): return false
	game.pending_unit_command = ""
	show([])
	hud.open_global_build()
	if not await take(&"arthurian_knights","Pages","Knights Build page","Build page"): return false
	hud.close_build()
	return true

## Frees the last map and the riders.
func finish() -> void:
	for rider in riders: if is_instance_valid(rider): rider.free()
	riders.clear()
	if is_instance_valid(game): game.free()

## Reads the card on show into `cards` (unless `card_name` is empty: a card shown only for `visit`), then visits it.
## `card_name` defaults to the selection's name on the HUD.
func take(faction: StringName, group: String, label: String, card_name := "-") -> bool:
	var tiles := read_tiles()
	if card_name == "-":
		# A building's name can read twice ("Generator · Generator"): each part once.
		var parts: Array[String] = []
		for part in hud.name_label.text.split(" · "): if not part in parts: parts.append(part)
		card_name = " · ".join(parts)
	if not card_name.is_empty() and not tiles.is_empty():
		var icon: Texture2D = hud.info.get_node("Head/Icon").texture if group != "Pages" else null
		var known: Array = cards[faction].filter(func(card): return card.name == card_name)
		if known.is_empty(): cards[faction].append({name = card_name, group = group, icon = icon.resource_path if icon != null else "", tiles = tiles})
	if visit.is_valid(): return await visit.call(faction,label)
	return true

## The tiles shown now: [slot, action, card image, label] each, by slot. A tile with no key has the empty action.
func read_tiles() -> Array:
	hud._process(0)
	var tiles := []
	if hud.card.is_visible_in_tree():
		for button in hud.card.get_children():
			if button is Button and button.visible and hud.SLOTS.has(str(button.name)): tiles.append(tile(button,hud.SLOTS[str(button.name)]))
	var actions: Control = hud.build_menu.get_node("Actions")
	if actions.is_visible_in_tree():
		hud.place_build_tiles()
		for button in actions.get_children():
			if button is Button and button.visible: tiles.append(tile(button,roundi(button.position.x/PITCH)+4*roundi(button.position.y/PITCH)))
	if hud.pick.is_visible_in_tree():
		var index := 0
		if hud.load_tiles.visible:
			for button in hud.load_tiles.get_children():
				if button is Button and button.visible:
					tiles.append(tile(button,index))
					index += 1
		var cancel: Button = hud.pick.get_node_or_null("Cancel")
		if cancel != null and cancel.visible: tiles.append(tile(cancel,15))
	tiles.sort_custom(func(a,b): return a[0] < b[0])
	return tiles

func tile(button: Button, slot: int) -> Array:
	var action := &""
	if button.shortcut != null and not button.shortcut.events.is_empty() and button.shortcut.events[0] is InputEventAction: action = button.shortcut.events[0].action
	var label := str(button.get_meta("label",""))
	if label.is_empty(): label = button.tooltip_text.get_slice("\n",0)
	if label.is_empty(): label = button.text
	if label.is_empty(): label = str(button.name).capitalize()
	# The hint's first line names the key, which the Hotkeys screen shows on its own.
	var bracket := label.rfind(" [")
	if bracket > 0 and label.ends_with("]"): label = label.left(bracket)
	return [slot,action,button.icon.resource_path if button.icon != null else "",label]

func load_map(path: String) -> void:
	if is_instance_valid(game):
		game.free()
		await tree.process_frame
	game = load(path).instantiate()
	tree.root.add_child(game)
	for frame in range(3): await tree.process_frame
	game.set_process(false)
	hud = game.get_node("Interface")
	hud.set_process(false)
	for name in ["EnemyPlayer","KnightsPlayer","PlayerAI"]:
		var ai = game.get_node_or_null(name)
		if ai != null: ai.set_process(false)
	var fog = tree.get_first_node_in_group("fog_of_war")
	if fog != null: fog.set_process(false)
	for group in ["units","depots","mines","energy_generators","production_buildings"]:
		for node in tree.get_nodes_in_group(group): node.set_process(false)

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
	var ground = tree.get_first_node_in_group("terrain_grid")
	var middle: Vector2i = ground.clamped_tile_at(source.global_position)
	for radius in range(4,40):
		for dx in range(-radius,radius+1):
			for dy in range(-radius,radius+1):
				if maxi(absi(dx),absi(dy)) != radius: continue
				var cell := middle+Vector2i(dx,dy)
				var spot: Vector3 = ground.tile_to_world(cell)
				var distance := Vector2(spot.x-source.global_position.x,spot.z-source.global_position.z).length()
				if distance < 8.0 or distance > 20.0: continue
				if not ground.is_footprint_valid(cell-Vector2i(6,6),Vector2i(12,12)): continue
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
	for unit in tree.get_nodes_in_group("units"): unit.set_selected(units.has(unit))
	game.selected_building = building
	hud._process(0)
