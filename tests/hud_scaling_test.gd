extends SceneTree
# Headless: the game is one 16:9 picture, 1600 x 900 interface units, in every window (docs/HUD_SCALING.md).
# - The canvas: every window shows the same 1600 x 900 units, scaled evenly to fit and centred, with black bars where
#   the window isn't 16:9 (project.godot: stretch mode canvas_items, aspect keep). So the HUD is the same share of the
#   picture for every player.
# - The bottom panel is 272 units tall across the whole canvas; the portrait stays 172 x 204 beside the commands;
#   nothing runs off the right edge, with a unit, the Depot, a group of every size the portraits show, the Build page
#   or an Azure Dragon selected.
# - A click in window pixels lands on the unit under it, in a 16:9 window and in letterboxed and pillarboxed ones.
const CANVAS := Vector2(1600,900)
## Window → the picture's scale and its top-left corner in the window.
const WINDOWS := [
	[Vector2i(1600,900),1.0,Vector2(0,0)],
	[Vector2i(1920,1080),1.2,Vector2(0,0)],
	[Vector2i(2560,1440),1.6,Vector2(0,0)],
	[Vector2i(3840,2160),2.4,Vector2(0,0)],
	[Vector2i(1280,720),0.8,Vector2(0,0)],
	[Vector2i(1280,900),0.8,Vector2(0,90)],
	[Vector2i(1920,1200),1.2,Vector2(0,60)],
	[Vector2i(2560,1080),1.2,Vector2(320,0)],
]
var game: Node3D
var hud: CanvasLayer

func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
func settle(frames := 6) -> void:
	for i in frames: await process_frame
func window(size: Vector2i) -> void:
	root.size = size
	await settle()
func view() -> Vector2:
	return root.get_visible_rect().size

func run() -> void:
	if not check(ProjectSettings.get_setting("display/window/size/viewport_width") == 1600 and ProjectSettings.get_setting("display/window/size/viewport_height") == 900,"The game is laid out for 1600 x 900"): return
	if not check(ProjectSettings.get_setting("display/window/stretch/mode") == "canvas_items" and ProjectSettings.get_setting("display/window/stretch/aspect") == "keep","The picture scales evenly and keeps 16:9"): return
	if not check(root.get_node_or_null("GameSettings") != null and not "ui_scale" in root.get_node("GameSettings"),"There is no Interface size setting: the HUD is the same share of the picture for everyone"): return
	if not await canvas_sizes(): return
	if not await hud_layout(): return
	if not await clicks(): return
	print("HUD_SCALING_TEST_PASSED")
	quit(0)

func canvas_sizes() -> bool:
	for entry in WINDOWS:
		await window(entry[0])
		if not check(view().is_equal_approx(CANVAS),"A %s window should show the 1600 x 900 canvas, shows %s" % [entry[0],view()]): return false
		var shown: Transform2D = root.get_final_transform()
		if not check(is_equal_approx(shown.get_scale().x,entry[1]) and is_equal_approx(shown.get_scale().y,entry[1]),"A %s window should scale the picture evenly by %s, scales %s" % [entry[0],entry[1],shown.get_scale()]): return false
		if not check(shown.origin.distance_to(entry[2]) < 0.6,"A %s window should centre the picture at %s, has it at %s" % [entry[0],entry[2],shown.origin]): return false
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
	if not check(rect.position.distance_to(Vector2(0,CANVAS.y-272)) < 0.5 and rect.size.is_equal_approx(Vector2(CANVAS.x,272)),"%s: the bottom panel should span the canvas, is %s (%s)" % [label,rect,sizes()]): return false
	var commands := part("Commands")
	if not check(commands.get_global_rect().end.x <= CANVAS.x+0.5,"%s: the commands should end inside the canvas, at %.0f (%s)" % [label,commands.get_global_rect().end.x,sizes()]): return false
	var map := part("MapColumn")
	if not check(map.get_global_rect().position.x >= 0.0 and map.size.x >= map.get_combined_minimum_size().x-0.5,"%s: the minimap should show whole, is %s (%s)" % [label,map.get_global_rect(),sizes()]): return false
	var portrait: Control = part("Ornament/Portrait")
	if portrait.is_visible_in_tree():
		if not check(portrait.size.is_equal_approx(Vector2(172,204)),"%s: the portrait should be 172 x 204, is %s" % [label,portrait.size]): return false
		var gap := commands.global_position.x-portrait.get_global_rect().end.x
		if not check(gap >= 0.0 and gap < 40.0,"%s: the portrait should sit beside the commands, %.0f units off" % [label,gap]): return false
	return true
## A unit, the Depot, a small group and the most portraits a group shows (33, three rows of 11), each with and
## without the Build page; then an Azure Dragon on its own (a Knights unit on the Cyborg side would give the Build
## page both sides' buildings).
func states(label: String) -> bool:
	var worker = game.get_node("Entities/Units/Infantry")
	var mine: Array = []
	for unit in get_nodes_in_group("units"):
		if unit.team == "player" and not unit.is_depot_truck: mine.append(unit)
	var crowd: Array = []
	for unit in get_nodes_in_group("units"):
		if unit.team == "player" and unit.has_meta("hud_scaling_crowd"): crowd.append(unit)
	for state in [["a unit",[worker],null],["the Depot",[],game.depot],["a group",mine,null],["33 units",crowd,null]]:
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
	await window(Vector2i(1600,900))
	await fixture()
	# Enough Infantry for the group portraits to fill all three rows (the play-test of 2026-12-01 overflowed with 14).
	var worker = game.get_node("Entities/Units/Infantry")
	for i in 33:
		var unit: Node3D = load("res://scenes/gameplay/infantry.tscn").instantiate()
		unit.position = worker.global_position+Vector3(2+(i%11)*1.5,0,6+(i/11)*1.5)
		unit.set_meta("hud_scaling_crowd",true)
		game.get_node("Entities/Units").add_child(unit)
		unit.set_process(false); unit.set_physics_process(false)
	await settle()
	for size in [Vector2i(1600,900),Vector2i(1280,900),Vector2i(1920,1080),Vector2i(2560,1080)]:
		await window(size)
		if not await states("%d x %d" % [size.x,size.y]): return false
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
	for size in [Vector2i(1920,1080),Vector2i(1280,900),Vector2i(2560,1080)]:
		await window(size)
		select([])
		# The worker in the middle of the view the HUD leaves uncovered.
		if rig != null: rig.set_view(worker.global_position-rig.uncovered_offset(rig.default_zoom),rig.default_zoom,rig.yaw_degrees,rig.pitch_degrees)
		await settle()
		var camera := root.get_camera_3d()
		var canvas_point := camera.unproject_position(worker.global_position+Vector3.UP*0.8)
		if not check(Rect2(Vector2(0,60),CANVAS-Vector2(0,60+272)).has_point(canvas_point),"The worker should be in view above the panel in %s, at %s" % [size,canvas_point]): return false
		# The ground under a canvas point is the point it was projected from.
		var ground = game.ground_at(camera.unproject_position(Vector3(worker.global_position.x,0,worker.global_position.z)))
		if not check(ground != null and Vector2(ground.x,ground.z).distance_to(Vector2(worker.global_position.x,worker.global_position.z)) < 0.05,"The ground under the worker should pick back to it in %s: %s" % [size,ground]): return false
		var pixel: Vector2 = root.get_final_transform()*canvas_point
		await click_window(pixel)
		if not check(worker.is_selected,"A click at window pixel %s (canvas %s) in %s should select the worker" % [pixel.round(),canvas_point.round(),size]): return false
	return true
