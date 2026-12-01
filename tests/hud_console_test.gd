extends SceneTree
# Headless: the bottom console (docs/HUD_CONSOLE.md), item 7 of the HUD suggestions, in the 1600 x 900 canvas:
# - five fixed bays, minimap, selection, logistics, portrait and command grid, the same for a unit, the Depot, a
#   Barracks, two Barracks and a group, with the frame's pilasters in the gaps between them and clear of every column;
# - the logistics bay: the storage, then the Depot's energy or the Barracks' power; a unit group's summary and stats
#   take it instead, while a group of Barracks keeps it in the stats' place; nothing is left in the corners of the map
#   but the hub pills and the alert feed;
# - the command grid is 4 x 4, and the Build page lays its tiles on the same grid, Pin and Back at the bottom right,
#   on Two Lakes (where the Hydro Dam makes the Cyborgs' longest page) and for the Knights; its payer line is in the
#   selection column;
# - the console frames: both images, the pilasters painted where the tool says, and the Knights' frame in their match.
const FrameTool = preload("res://scripts/tools/make_console_frames.gd")
## Each bay's x range: the minimap, the selection (details and stats), logistics, the portrait, the command grid.
const BAYS := [Vector2(30,238),Vector2(260,832),Vector2(854,1140),Vector2(1162,1340),Vector2(1362,1570)]
## Half a pilaster's width, and a little more, that no column may come into.
const PILLAR_HALF := 6.0
## Clear enough to count as no paint: the old frame art has a few all but invisible specks inside it.
const CLEAR := 0.05
var game: Node3D
var hud: CanvasLayer
var network: Node
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
func frames(count := 4) -> void:
	for i in count: await process_frame
func load_map(path: String) -> void:
	if is_instance_valid(game):
		game.queue_free()
		await frames(2)
	game = load(path).instantiate()
	root.add_child(game)
	await frames(6)
	hud = game.get_node("Interface")
	network = game.get_node("DepotNetwork")
	for name in ["EnemyPlayer","KnightsPlayer","PlayerAI"]:
		var ai = game.get_node_or_null(name)
		if ai != null: ai.process_mode = Node.PROCESS_MODE_DISABLED
	for unit in get_nodes_in_group("units"):
		unit.set_process(false); unit.set_physics_process(false)
func select(units: Array, building: Node3D = null) -> void:
	for unit in get_nodes_in_group("units"): unit.set_selected(units.has(unit))
	game.selected_building = building
	await frames()
func site(kind: StringName, near: Vector3) -> Vector3:
	var spec: Dictionary = network.plan_spec(kind)
	for radius in range(10,100,4):
		for offset in [Vector3(radius,0,0),Vector3(-radius,0,0),Vector3(0,0,radius),Vector3(0,0,-radius)]:
			var point: Vector3 = near+offset
			var start: Vector2i = network.footprint_start(point,spec.size)
			if network.plan_terrain_valid(start,spec.size,kind) and not network.plan_overlaps(start,spec.size) and network.can_place_size(point,game.depot,spec.size): return point
	return Vector3.INF
func row(name: String) -> Control:
	return hud.get_node("Bottom/Body/Row/"+name)
func span(control: Control) -> Vector2:
	var rect := control.get_global_rect()
	return Vector2(rect.position.x,rect.end.x)
## The panel holds its height, and no shown column (nor the portrait's drawn frame) comes into a pilaster's gap.
func bays_ok(label: String) -> bool:
	if not check(is_equal_approx(hud.get_node("Bottom").size.y,272.0),"%s: the bottom panel should stay 272 tall, is %.0f" % [label,hud.get_node("Bottom").size.y]): return false
	for column in hud.get_node("Bottom/Body/Row").get_children():
		if not (column is Control and column.visible): continue
		var x := span(column)
		if column.name == "Ornament": x.x = x.y-column.frame_width
		for pillar in FrameTool.PILLARS:
			if not check(x.y <= pillar-PILLAR_HALF or x.x >= pillar+PILLAR_HALF,"%s: %s (%s) runs into the pilaster at %d" % [label,column.name,x,pillar]): return false
	for pair in [["MapColumn",0],["Commands",4]]:
		if not check(span(row(pair[0])).is_equal_approx(BAYS[pair[1]]),"%s: %s should fill its bay %s, is %s" % [label,pair[0],BAYS[pair[1]],span(row(pair[0]))]): return false
	var portrait := span(row("Ornament"))
	if not check(is_equal_approx(portrait.y,BAYS[3].y) and portrait.y-row("Ornament").frame_width >= BAYS[3].x-0.5,"%s: the portrait frame should fill its bay, ends at %.0f" % [label,portrait.y]): return false
	return true
func run() -> void:
	root.size = Vector2i(1600,900)
	# The pilasters stand in the gaps between bays, as painted.
	for i in FrameTool.PILLARS.size():
		var pillar: float = FrameTool.PILLARS[i]
		if not check(pillar-PILLAR_HALF >= BAYS[i].y and pillar+PILLAR_HALF <= BAYS[i+1].x,"The pilaster at %d should stand between bays %d and %d" % [pillar,i,i+1]): return
	if not frames_painted(): return
	await load_map("res://scenes/maps/resource_skirmish.tscn")
	if not await cyborg_console(): return
	await load_map("res://scenes/maps/lakes_skirmish.tscn")
	if not await build_page("Two Lakes",13,[&"Depot",&"Generator",&"HydroDam",&"Barracks"]): return
	await load_map("res://scenes/maps/arthurian_skirmish.tscn")
	if not await knights_console(): return
	print("HUD_CONSOLE_TEST_PASSED")
	quit(0)
## Both frame images: the frame's size, a pilaster at each gap from under the header strip to the bottom border,
## and the panel left clear between them.
func frames_painted() -> bool:
	for path in ["res://assets/ui/hud_console_frame.png","res://assets/ui/knights_hud_console_frame.png"]:
		var image := Image.load_from_file(ProjectSettings.globalize_path(path))
		if not check(image != null and image.get_size() == FrameTool.SIZE,"%s should be %s" % [path,FrameTool.SIZE]): return false
		var middle: int = (FrameTool.PILLAR_TOP+FrameTool.PILLAR_FOOT)/2-FrameTool.ORIGIN.y
		for pillar in FrameTool.PILLARS:
			var x: int = pillar-FrameTool.ORIGIN.x
			if not check(image.get_pixel(x,middle).a > 0.9,"%s: no pilaster painted at %d" % [path,pillar]): return false
			if not check(image.get_pixel(x-PILLAR_HALF-1,middle).a < CLEAR and image.get_pixel(x+PILLAR_HALF+1,middle).a < CLEAR,"%s: the pilaster at %d is wider than its gap" % [path,pillar]): return false
		if not check(image.get_pixel(550-FrameTool.ORIGIN.x,middle).a < CLEAR,"%s: the panel should show through between pilasters" % path): return false
	return true
func cyborg_console() -> bool:
	var frame: NinePatchRect = hud.get_node("HudFrame/Left")
	if not check(frame.texture.resource_path == "res://assets/ui/hud_console_frame.png" and frame.region_rect == Rect2(0,0,802,309) and hud.get_node("HudFrame/Right").region_rect == Rect2(802,0,802,309),"The Cyborg HUD should use its console frame, half each side"): return false
	# The corner panels are in the bottom panel now; the alert feed takes the top right.
	for panel in [hud.depot_panel,hud.storage_panel,hud.production_panel]:
		if not check(hud.logistics.is_ancestor_of(panel),"%s should be in the logistics bay" % panel.name): return false
	if not check(is_equal_approx(hud.feed.offset_top,hud.FEED_TOP) and hud.FEED_TOP == 12.0,"The alert feed should start at the top right corner"): return false
	# The 4 x 4 grid.
	var slots: Array = hud.card.get_node("Slots").get_children()
	if not check(slots.size() == 16 and hud.card.custom_minimum_size == Vector2(196,196),"The command grid should be 4 x 4"): return false
	for i in 16:
		if not check(slots[i].position == Vector2((i%4)*50,(i/4)*50),"Slot %d is out of place" % i): return false
	for name in hud.SLOTS:
		if not check(hud.SLOTS[name] >= 0 and hud.SLOTS[name] < 16,"%s is off the grid" % name): return false
	if not check(hud.SLOTS["CancelPlan"] == 15,"Cancel should take the bottom right"): return false
	# A unit: its details and stats, the logistics bay empty.
	var units: Array = get_nodes_in_group("units").filter(func(u): return u.team == "player")
	if not check(units.size() >= 2,"The map should start with two of your units"): return false
	await select([units[0]])
	if not bays_ok("A unit"): return false
	if not check(not hud.logistics.visible and span(hud.info).is_equal_approx(Vector2(260,548)) and span(hud.context).is_equal_approx(Vector2(570,832)),"A unit: details and stats in the selection bay, no logistics (%s, %s)" % [span(hud.info),span(hud.context)]): return false
	# The Depot: its storage and energy in the logistics bay.
	var depot: Node3D = game.depot
	await select([],depot)
	if not bays_ok("The Depot"): return false
	if not check(hud.logistics.visible and span(hud.logistics).is_equal_approx(BAYS[2]) and hud.storage_panel.visible and hud.depot_panel.visible and not hud.production_panel.visible,"The Depot should show storage and energy in the logistics bay"): return false
	if not check(hud.storage_panel.get_global_rect().end.y <= hud.depot_panel.get_global_rect().position.y and hud.depot_panel.get_global_rect().end.y <= hud.get_node("Bottom").get_global_rect().end.y,"The Depot's storage then energy, inside the panel"): return false
	# A Barracks: the storage and its power.
	depot.storage_capacity = 100000
	depot.energy = 2000; depot.iron = 2000
	var barracks: Node3D = network.queue_plan(site(&"barracks",depot.global_position),&"barracks").complete_from_stock()
	await select([],barracks)
	if not bays_ok("A Barracks"): return false
	if not check(hud.logistics.visible and hud.storage_panel.visible and hud.production_panel.visible and not hud.depot_panel.visible,"A Barracks should show storage and its power"): return false
	# Two Barracks: their portraits across the selection bay, the logistics bay in the stats' place, since power
	# applies to both.
	var second: Node3D = network.queue_plan(site(&"barracks",depot.global_position),&"barracks").complete_from_stock()
	game.selected_building = barracks
	game.selected_buildings.append(second)
	await frames()
	if not bays_ok("Two Barracks"): return false
	if not check(hud.portraits.visible and not hud.unit_group and not hud.context.visible and is_equal_approx(hud.info.size.x,hud.GROUP_INFO_WIDTH) and hud.production_panel.visible and span(hud.logistics).is_equal_approx(BAYS[2]),"Two Barracks: portraits across the selection bay, power in the logistics bay (%s, %s)" % [span(hud.info),span(hud.logistics)]): return false
	game.selected_buildings.clear()
	await select([],barracks)
	if not check(hud.context.visible and not hud.portraits.visible,"One Barracks again: its stats back"): return false
	# A group: portraits across the selection bay, the summary and stats in the logistics bay.
	await select(units)
	if not bays_ok("A group"): return false
	if not check(hud.portraits.visible and hud.unit_group and hud.context.visible and not hud.logistics.visible and is_equal_approx(hud.info.size.x,hud.GROUP_INFO_WIDTH) and is_equal_approx(span(hud.context).x,BAYS[2].x),"A group: portraits across the selection bay, its stats in the logistics bay (%s, %s)" % [span(hud.info),span(hud.context)]): return false
	await select([])
	if not await build_page("The Cyborg Build page",12,[&"Depot",&"Generator",&"Barracks"]): return false
	return true
## The Build page over `label`'s map: `tiles` tiles counting Pin and Back, each on its own slot of the 4 x 4 grid,
## `first` in the first slots in order, Pin and Back at the bottom right, and the payer line under the page's name.
func build_page(label: String, tiles: int, first: Array) -> bool:
	hud.open_global_build()
	await frames()
	if not bays_ok(label): return false
	var actions: Control = hud.build_menu.get_node("Actions")
	if not check(hud.build_menu.visible and not hud.card.visible and hud.build_menu.size == Vector2(196,196) and hud.build_menu.get_node("Slots").get_child_count() == 16 and hud.build_menu.get_global_rect().position == hud.card.get_global_rect().position,"%s should use the command grid's place and slots" % label): return false
	var used := {}
	var shown: Array[Button] = []
	for button in actions.get_children():
		if not (button is Button and button.visible): continue
		shown.append(button)
		var slot := Vector2i(roundi(button.position.x/50),roundi(button.position.y/50))
		if not check(button.size == Vector2(46,46) and button.position == Vector2(slot*50) and slot.x < 4 and slot.y < 4 and not used.has(slot),"%s: %s is not on its own slot (%s)" % [label,button.name,button.position]): return false
		used[slot] = true
	if not check(shown.size() == tiles,"%s should show %d tiles, shows %d" % [label,tiles,shown.size()]): return false
	if not check(actions.get_node("Pin").position == Vector2(100,150) and actions.get_node("Back").position == Vector2(150,150),"%s: Pin and Back should take the bottom right" % label): return false
	for i in first.size():
		if not check(actions.get_node(str(first[i])).position == Vector2((i%4)*50,(i/4)*50),"%s: %s should be tile %d" % [label,first[i],i]): return false
	if not check(hud.state_label.text == hud.bank_line and hud.bank_line == "Pays: Auto (nearest)","%s: the payer line should be under the page's name: '%s'" % [label,hud.state_label.text]): return false
	hud.close_build()
	await frames()
	return true
func knights_console() -> bool:
	var frame: NinePatchRect = hud.get_node("HudFrame/Right")
	if not check(frame.texture.resource_path == "res://assets/ui/knights_hud_console_frame.png","The Knights should have their console frame"): return false
	if not check(hud.build_menu.get_node("Slots").get_child(15).get_theme_stylebox("panel") == hud.card.get_node("Slots").get_child(15).get_theme_stylebox("panel"),"The Build page's slots should be the Knights' too"): return false
	# The Keep: its storage only (a Keep has no Generators).
	var keep: Node3D = game.get_node("Entities/Buildings/Keep")
	await select([],keep)
	if not bays_ok("The Keep"): return false
	if not check(hud.logistics.visible and hud.storage_panel.visible and not hud.depot_panel.visible,"The Keep should show its storage in the logistics bay"): return false
	var army: Array = get_nodes_in_group("units").filter(func(u): return u.team == "player")
	await select(army)
	if not bays_ok("The Knights army"): return false
	await select([])
	return await build_page("The Knights Build page",12,[])
