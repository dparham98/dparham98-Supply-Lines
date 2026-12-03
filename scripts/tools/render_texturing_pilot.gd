extends SceneTree
## Rendered comparison tool for the painterly texturing pilot:
## places Barracks, Forge, Keep (reference), Deforester (player/enemy),
## Round Table Marine (player/enemy), and Tank (reference) on an open grass
## clearing in Two Lakes and saves playzoom, buildings, and units PNGs.
## Usage:
##   Godot --path . --script res://scripts/tools/render_texturing_pilot.gd -- before
##   Godot --path . --script res://scripts/tools/render_texturing_pilot.gd -- after

const TestOutput = preload("res://tests/test_output.gd")
const TeamPaint = preload("res://scripts/components/team_paint.gd")

var _tag := "after"


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if not args.is_empty() and not str(args[0]).is_empty():
		_tag = str(args[0])
	call_deferred("run")


func _find_grass_clearing(game: Node3D, ground: Node) -> Vector3:
	var start: Vector3 = game.get_node("Sites/PlayerStart").global_position
	var existing: Array[Vector3] = []
	for group_name in ["selectable_buildings", "depots", "units"]:
		for node in get_nodes_in_group(group_name):
			if node is Node3D:
				existing.append((node as Node3D).global_position)
	for child in game.get_node("Entities/Buildings").get_children():
		if child is Node3D:
			existing.append((child as Node3D).global_position)

	var best := Vector3.INF
	var best_dist := INF
	var rx := 15
	var rz := 12
	for gz in range(30, 470, 4):
		for gx in range(30, 230, 4):
			var center_cell := Vector2i(gx, gz)
			var wpos: Vector3 = ground.tile_to_world(center_cell)
			var too_close := false
			for e in existing:
				if Vector2(wpos.x - e.x, wpos.z - e.z).length() < 34.0:
					too_close = true
					break
			if too_close:
				continue
			var ok := true
			for dz in range(-rz, rz + 1, 2):
				for dx in range(-rx, rx + 1, 2):
					var c := Vector2i(gx + dx, gz + dz)
					if ground.get_terrain(c) != 0: # Terrain.GRASS
						ok = false
						break
				if not ok:
					break
			if not ok:
				continue
			var d := wpos.distance_squared_to(start)
			if d < best_dist:
				best_dist = d
				best = Vector3(wpos.x, 0.0, wpos.z)
	return best


func _spawn_building_model(parent: Node3D, scene_path: String, pos: Vector3, team := "player") -> Node3D:
	var model: Node3D = load(scene_path).instantiate()
	parent.add_child(model)
	model.position = pos
	TeamPaint.apply(model, team)
	return model


func _spawn_unit(game: Node3D, scene_path: String, team: String, pos: Vector3) -> Node3D:
	var unit: Node3D = load(scene_path).instantiate()
	unit.team = team
	game.get_node("Entities/Units").add_child(unit)
	unit.set_process(false)
	for cell in unit._claimed.duplicate():
		unit._release(cell)
	unit.global_position = pos
	if unit.has_node("Visuals"):
		unit.get_node("Visuals").rotation.y = PI
	for lbl in ["Status", "Cargo"]:
		if unit.has_node(lbl):
			unit.get_node(lbl).visible = false
	if unit.has_node("Visuals/TeamMarker"):
		unit.get_node("Visuals/TeamMarker").visible = false
	return unit


func _capture(rig: Node, focus: Vector3, zoom: float, filename: String) -> void:
	rig.set_view(focus, zoom, 0.0, 50.0)
	rig.advance_camera(1.0)
	# Wait 8 frames so Terrain3D clipmap LOD streams crisp detail at the new camera view
	for _i in range(8):
		await process_frame
	await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	TestOutput.save_png(self, image, filename)


func run() -> void:
	root.size = Vector2i(1280, 720)
	var game: Node3D = load("res://scenes/maps/lakes_skirmish.tscn").instantiate()
	root.add_child(game)
	for _i in range(4):
		await process_frame

	game.set_process(false)
	game.selected_building = null
	for sub in ["EnemyPlayer", "PlayerAI", "DepotNetwork", "RoadNetwork", "RailNetwork"]:
		if game.has_node(sub):
			game.get_node(sub).set_process(false)
	for grp in ["units", "depots", "selectable_buildings", "production_buildings"]:
		for n in get_nodes_in_group(grp):
			n.set_process(false)

	var fog: Node = game.get_node_or_null("FogOfWar")
	if fog != null:
		fog.viewer = "spectator"
		fog.set_process(false)
		fog.update_now()

	if game.has_node("Interface"):
		game.get_node("Interface").visible = false

	var rig: Node = game.get_node("CameraRig")
	rig.set_process(false)
	rig.min_zoom = 6.0
	rig.screen_bottom_inset = 0.0

	var center := _find_grass_clearing(game, game.ground)
	if center == Vector3.INF:
		push_error("Could not find open 30x24m grass clearing in lakes_skirmish")
		quit(1)
		return
	print("SHOWCASE_CLEARING:", center)

	var stage := Node3D.new()
	stage.name = "PilotShowcase"
	game.add_child(stage)

	# Back row: Barracks (Cy), Forge (Kn), Keep (Kn reference)
	_spawn_building_model(stage, "res://scenes/models/barracks_model.tscn", center + Vector3(-8.5, 0.0, -3.5), "player")
	_spawn_building_model(stage, "res://scenes/models/forge_model.tscn", center + Vector3(0.0, 0.0, -3.5), "player")
	_spawn_building_model(stage, "res://scenes/models/keep_model.tscn", center + Vector3(8.5, 0.0, -3.5), "player")

	# Front row: Blue Deforester, Blue Round Table Marine, Blue Tank (ref), Red Round Table Marine, Red Deforester
	var u1 := _spawn_unit(game, "res://scenes/gameplay/infantry.tscn", "player", center + Vector3(-7.0, 0.0, 4.2))
	var u2 := _spawn_unit(game, "res://scenes/gameplay/round_table_marine.tscn", "player", center + Vector3(-4.2, 0.0, 4.2))
	var _u3 := _spawn_unit(game, "res://scenes/gameplay/tank.tscn", "player", center + Vector3(0.0, 0.0, 4.2))
	var u4 := _spawn_unit(game, "res://scenes/gameplay/round_table_marine.tscn", "enemy", center + Vector3(4.2, 0.0, 4.2))
	var u5 := _spawn_unit(game, "res://scenes/gameplay/infantry.tscn", "enemy", center + Vector3(7.0, 0.0, 4.2))

	for _i in range(6):
		await process_frame
	for u in [u1, u2, _u3, u4, u5]:
		if is_instance_valid(u):
			if u.has_node("Visuals/Model"):
				var m: Node = u.get_node("Visuals/Model")
				if m.get("player") != null and m.player.has_animation("Rest"):
					m.player.play("Rest")
					m.player.seek(0.0, true)
			u.process_mode = Node.PROCESS_MODE_DISABLED

	await _capture(rig, center + Vector3(0.0, 0.0, 0.4), 34.0, "pilot_%s_playzoom.png" % _tag)
	await _capture(rig, center + Vector3(0.0, 0.0, -3.0), 16.0, "pilot_%s_buildings.png" % _tag)
	await _capture(rig, center + Vector3(0.0, 0.0, 4.0), 10.5, "pilot_%s_units.png" % _tag)

	print("TEXTURING_PILOT_RENDER_DONE")
	quit(TestOutput.exit_code())
