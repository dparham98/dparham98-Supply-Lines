extends SceneTree
# Headless: the interface keeps the 1280 x 900 layout's proportions in every window (docs/HUD_SCALING.md).
# - The canvas: the 1280 x 900 layout grows with the window, and a wider window gets more width, never a squashed or
#   stretched panel (project.godot: stretch mode canvas_items, aspect expand).
# - The bottom panel is 272 units tall across the whole canvas; the minimap, info and stats columns keep their
#   1280 x 900 places and widths; the portrait stays 172 x 204 beside the commands; nothing runs off the right edge.
# - At 1280 x 900 the Azure Dragon's Cost, a group and the Build page all fit.
# - Interface size: saved and read back, held back where the panel wouldn't fit across, re-applied as the window
#   changes size, and the main menu's note says when it is held back.
# - A click in window pixels lands on the unit under it, in a stretched window and at 125%.
const TEST_SETTINGS := "user://hud_scaling_test_settings.cfg"
## Window → canvas at 100%.
const WINDOWS := [
	[Vector2i(1280,900),Vector2(1280,900)],
	[Vector2i(1920,1080),Vector2(1600,900)],
	[Vector2i(2560,1440),Vector2(1600,900)],
	[Vector2i(3840,2160),Vector2(1600,900)],
	[Vector2i(1366,768),Vector2(1600.8,900)],
	[Vector2i(1440,900),Vector2(1440,900)],
	[Vector2i(2560,1080),Vector2(2133.3,900)],
	[Vector2i(1280,1024),Vector2(1280,1024)],
]
## Window → the size 125% is held back to: the bottom panel's 1280 units must still fit across.
const HELD_125 := {Vector2i(1280,900): 1.0, Vector2i(1920,1080): 1.25, Vector2i(1366,768): 1.25, Vector2i(1440,900): 1.125, Vector2i(2560,1080): 1.25, Vector2i(1280,1024): 1.0}
var settings: Node
var game: Node3D
var hud: CanvasLayer
## Where the columns sit at 1280 x 900: every other window keeps them.
var columns := {}

func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); finish(1); return false
func finish(code: int) -> void:
	if settings != null:
		settings.path = settings.PATH
		settings.load_settings()
		settings.ui_scale_applies = false
		settings.apply_ui_scale()
	DirAccess.remove_absolute(ProjectSettings.globalize_path(TEST_SETTINGS))
	quit(code)
func settle(frames := 6) -> void:
	for i in frames: await process_frame
func window(size: Vector2i) -> void:
	root.size = size
	await settle()
func view() -> Vector2:
	return root.get_visible_rect().size

func run() -> void:
	settings = root.get_node_or_null("GameSettings")
	if not check(settings != null,"GameSettings should be an autoload"): return
	settings.path = TEST_SETTINGS
	DirAccess.remove_absolute(ProjectSettings.globalize_path(TEST_SETTINGS))
	settings.load_settings()
	if not check(is_equal_approx(settings.ui_scale,1.0),"With no settings file, the interface is 100%"): return
	if not await canvas_sizes(): return
	if not await interface_size(): return
	if not await menu_note(): return
	if not await hud_layout(): return
	if not await clicks(): return
	print("HUD_SCALING_TEST_PASSED")
	finish(0)

func canvas_sizes() -> bool:
	settings.set_ui_scale(1.0)
	for entry in WINDOWS:
		await window(entry[0])
		if not check(view().distance_to(entry[1]) < 1.5,"A %s window should give a %s canvas, gives %s" % [entry[0],entry[1],view()]): return false
		if not check(is_equal_approx(root.content_scale_factor,1.0),"100% should leave the factor at 1"): return false
	# 80% is never held back: a 16:9 window gets 2000 x 1125 units.
	settings.set_ui_scale(0.8)
	await window(Vector2i(1920,1080))
	if not check(view().distance_to(Vector2(2000,1125)) < 1.5 and is_equal_approx(root.content_scale_factor,0.8),"80%% in 1920 x 1080 should give 2000 x 1125, gives %s" % view()): return false
	return true

func interface_size() -> bool:
	settings.set_ui_scale(1.25)
	for size in HELD_125:
		await window(size)
		if not check(is_equal_approx(settings.effective_ui_scale(),HELD_125[size]) and is_equal_approx(root.content_scale_factor,HELD_125[size]),"125%% in a %s window should show %.3f, shows %.3f" % [size,HELD_125[size],root.content_scale_factor]): return false
		if not check(view().x >= 1280.0-0.5,"The canvas should stay at least 1280 units wide, is %s in %s" % [view(),size]): return false
	# Re-applied as the window changes size: back to 125% once it is wide enough again.
	await window(Vector2i(1280,900))
	await window(Vector2i(1920,1080))
	if not check(is_equal_approx(root.content_scale_factor,1.25) and view().distance_to(Vector2(1280,720)) < 1.5,"125%% should come back with a 1920 x 1080 window: %s" % view()): return false
	# Saved, and the nearest listed size is read back.
	settings.set_ui_scale(1.1)
	settings.ui_scale = 1.0
	settings.load_settings()
	if not check(is_equal_approx(settings.ui_scale,1.1),"1.1 should be read back, is %s" % settings.ui_scale): return false
	var file := ConfigFile.new()
	file.load(TEST_SETTINGS)
	file.set_value("interface","ui_scale",3.0)
	file.save(TEST_SETTINGS)
	settings.load_settings()
	if not check(is_equal_approx(settings.ui_scale,1.25) and is_equal_approx(settings.nearest_ui_scale(0.86),0.9),"A size off the list should come back as the nearest listed: %s" % settings.ui_scale): return false
	settings.set_ui_scale(1.0)
	return true

func menu_note() -> bool:
	var menu = load("res://scenes/ui/main_menu.tscn").instantiate()
	root.add_child(menu)
	await window(Vector2i(1280,900))
	menu.get_node("%InterfaceSize").select(settings.UI_SCALES.find(1.25))
	menu.get_node("%InterfaceSize").item_selected.emit(settings.UI_SCALES.find(1.25))
	await settle()
	if not check(is_equal_approx(settings.ui_scale,1.25) and menu.get_node("%InterfaceNote").text.begins_with("100% here"),"At 1280 x 900, 125%% should be held back and say so: '%s'" % menu.get_node("%InterfaceNote").text): return false
	await window(Vector2i(1920,1080))
	if not check(not "here" in menu.get_node("%InterfaceNote").text,"In 1920 x 1080, 125%% fits and the note should not hold it back: '%s'" % menu.get_node("%InterfaceNote").text): return false
	# 125% in 16:9 leaves 720 units of height: the menu panel shrinks to fit, so Start match stays on screen.
	var panel: Control = menu.get_node("Center/Panel")
	var start: Control = menu.get_node("%Start")
	if not check(panel.get_global_rect().position.y >= -0.5 and start.get_global_rect().end.y <= view().y+0.5,"The menu should fit a 720-unit canvas: panel %s, Start ends at %.0f" % [panel.get_global_rect(),start.get_global_rect().end.y]): return false
	menu.get_node("%InterfaceSize").item_selected.emit(settings.UI_SCALES.find(1.0))
	await settle()
	menu.free()
	return true

func fixture() -> void:
	game = load("res://scenes/maps/resource_skirmish.tscn").instantiate()
	root.add_child(game)
	await settle()
	hud = game.get_node("Interface")
	for name in ["EnemyPlayer","PlayerAI"]:
		var ai = game.get_node_or_null(name)
		if ai != null: ai.process_mode = Node.PROCESS_MODE_DISABLED
	for unit in get_nodes_in_group("units"):
		unit.set_process(false); unit.set_physics_process(false)
func select(units: Array, building: Node3D = null) -> void:
	for unit in get_nodes_in_group("units"): unit.set_selected(units.has(unit))
	game.selected_building = building
func part(path: String) -> Control:
	return hud.get_node("Bottom/Body/Row/"+path)
## Whether a label shows all its text in the width it has.
func fits(label: Label) -> bool:
	var width := label.get_theme_font("font").get_string_size(label.text,HORIZONTAL_ALIGNMENT_LEFT,-1,label.get_theme_font_size("font_size")).x
	return width <= label.size.x+0.5
## Each column's minimum, for a failure message.
func sizes() -> String:
	var parts := PackedStringArray()
	for node in hud.get_node("Bottom/Body/Row").get_children():
		if node is Control and node.visible: parts.append("%s %s" % [node.name,node.get_combined_minimum_size()])
	for node in hud.get_node("Bottom/Body/Row/Info").get_children():
		if node is Control and node.visible: parts.append("Info/%s %s" % [node.name,node.get_combined_minimum_size()])
	return ", ".join(parts)
func layout_ok(label: String) -> bool:
	var bottom: Control = hud.get_node("Bottom")
	var rect := bottom.get_global_rect()
	if not check(is_equal_approx(bottom.size.y,272.0),"%s: the bottom panel should be 272 units tall, is %.0f (%s)" % [label,bottom.size.y,sizes()]): return false
	if not check(absf(rect.position.x) < 0.5 and absf(rect.end.x-view().x) < 0.5 and absf(rect.end.y-view().y) < 0.5,"%s: the bottom panel should span the canvas %s, is %s" % [label,view(),rect]): return false
	var commands := part("Commands")
	if not check(commands.get_global_rect().end.x <= view().x+0.5,"%s: the commands should end inside the canvas, at %.0f of %.0f" % [label,commands.get_global_rect().end.x,view().x]): return false
	for name in ["MapColumn","Info","Context"]:
		var node := part(name)
		var at := Vector2(node.global_position.x,node.size.x)
		if not columns.has(name): columns[name] = at
		elif not check(at.is_equal_approx(columns[name]),"%s: %s should keep its 1280 x 900 place and width %s, has %s" % [label,name,columns[name],at]): return false
	var portrait: Control = part("Ornament/Portrait")
	if portrait.is_visible_in_tree():
		if not check(portrait.size.is_equal_approx(Vector2(172,204)),"%s: the portrait should be 172 x 204, is %s" % [label,portrait.size]): return false
		var gap := commands.global_position.x-portrait.get_global_rect().end.x
		if not check(gap >= 0.0 and gap < 40.0,"%s: the portrait should sit beside the commands, %.0f units off" % [label,gap]): return false
	return true
## A unit, the Depot and a group, each with and without the Build page; then an Azure Dragon on its own (a Knights
## unit on the Cyborg side would give the Build page both sides' buildings).
func states(label: String) -> bool:
	var worker = game.get_node("Entities/Units/Infantry")
	var mine: Array = []
	for unit in get_nodes_in_group("units"):
		if unit.team == "player" and not unit.is_depot_truck: mine.append(unit)
	for state in [["a unit",[worker],null],["the Depot",[],game.depot],["a group",mine,null]]:
		select(state[1],state[2])
		hud.close_build()
		await settle()
		if not layout_ok("%s, %s" % [label,state[0]]): return false
		hud.open_global_build()
		await settle()
		if not check(hud.build_menu.visible,"%s, %s: the Build page should open" % [label,state[0]]): return false
		if not layout_ok("%s, %s, Build page" % [label,state[0]]): return false
	hud.close_build()
	var dragon = load("res://scenes/gameplay/azure_dragon.tscn").instantiate()
	dragon.position = game.depot.global_position+Vector3(20,0,-14)
	game.get_node("Entities/Units").add_child(dragon)
	dragon.set_process(false); dragon.set_physics_process(false)
	select([dragon])
	await settle()
	if not layout_ok("%s, the Azure Dragon" % label): return false
	var grid = hud.context.get_node("Stats")
	for i in range(1,7):
		var value: Label = grid.get_node("V%d" % i)
		if value.visible and not check(fits(value),"%s: the Dragon's %s should show in full: '%s'" % [label,grid.get_node("K%d" % i).text,value.text]): return false
	select([])
	dragon.free()
	await settle()
	return true
func hud_layout() -> bool:
	settings.set_ui_scale(1.0)
	await window(Vector2i(1280,900))
	await fixture()
	if not await states("1280 x 900"): return false
	for size in [Vector2i(1920,1080),Vector2i(1366,768),Vector2i(2560,1080),Vector2i(3840,2160)]:
		await window(size)
		if not await states("%d x %d" % [size.x,size.y]): return false
	settings.set_ui_scale(1.25)
	await window(Vector2i(1920,1080))
	if not await states("1920 x 1080 at 125%"): return false
	settings.set_ui_scale(0.8)
	await settle()
	if not await states("1920 x 1080 at 80%"): return false
	settings.set_ui_scale(1.0)
	return true

## A left click in window pixels, as the player makes it.
func click_window(pixel: Vector2) -> void:
	var motion := InputEventMouseMotion.new()
	motion.position = pixel
	root.push_input(motion)
	for pressed in [true,false]:
		var event := InputEventMouseButton.new()
		event.position = pixel
		event.button_index = MOUSE_BUTTON_LEFT
		event.pressed = pressed
		root.push_input(event)
		await settle(4)
func clicks() -> bool:
	var rig = game.find_child("CameraRig",true,false)
	if rig != null:
		if rig.get("edge_pan_enabled") != null: rig.edge_pan_enabled = false
		if rig.get("confine_cursor") != null: rig.confine_cursor = false
	var worker = game.get_node("Entities/Units/Infantry")
	for entry in [[Vector2i(1920,1080),1.0],[Vector2i(2560,1440),1.25],[Vector2i(1280,900),1.0]]:
		settings.set_ui_scale(entry[1])
		await window(entry[0])
		select([])
		# The worker in the middle of the view the HUD leaves uncovered.
		if rig != null: rig.set_view(worker.global_position-rig.uncovered_offset(rig.default_zoom),rig.default_zoom,rig.yaw_degrees,rig.pitch_degrees)
		await settle()
		var camera := root.get_camera_3d()
		var canvas_point := camera.unproject_position(worker.global_position+Vector3.UP*0.8)
		if not check(Rect2(Vector2(0,60),view()-Vector2(0,60+272)).has_point(canvas_point),"The worker should be in view above the panel in %s, at %s" % [entry[0],canvas_point]): return false
		# The ground under a canvas point is the point it was projected from.
		var ground = game.ground_at(camera.unproject_position(Vector3(worker.global_position.x,0,worker.global_position.z)))
		if not check(ground != null and Vector2(ground.x,ground.z).distance_to(Vector2(worker.global_position.x,worker.global_position.z)) < 0.05,"The ground under the worker should pick back to it in %s: %s" % [entry[0],ground]): return false
		var pixel: Vector2 = root.get_final_transform()*canvas_point
		await click_window(pixel)
		if not check(worker.is_selected,"A click at window pixel %s (canvas %s) in %s at %d%% should select the worker" % [pixel.round(),canvas_point.round(),entry[0],roundi(entry[1]*100)]): return false
	settings.set_ui_scale(1.0)
	return true
