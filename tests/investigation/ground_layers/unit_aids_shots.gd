extends SceneTree
# Prototype renders: ways to make units read against the ground, and sparse scenery on the layered patch.
const REGION := Vector3(10,172,128)
const NAMES := ["0_grass","1_dry_grass","2_dirt","3_rock_slab","4_scree","5_meadow"]
const KINDS := ["infantry","grenadier","scout","motorcycle","tank","ubermech","forester_maiden","warhound","round_table_marine","grail_sentinel","questing_marine","azure_dragon"]
var out_dir := OS.get_environment("GROUND_SHOTS")
func _initialize() -> void: call_deferred("run")
func file(name: String) -> String: return ProjectSettings.globalize_path("res://prototype/ground_layers/"+name)
func array_of(suffix: String) -> Texture2DArray:
	var images: Array[Image] = []
	for name in NAMES:
		if name == "0_grass" and OS.get_environment("GRASS") != "": name = "0_grass_"+OS.get_environment("GRASS")
		var image := Image.load_from_file(file("%s_%s.png" % [name,suffix])); image.generate_mipmaps(); images.append(image)
	var array := Texture2DArray.new(); array.create_from_images(images); return array
func shot(rig: Node, at: Vector3, zoom: float, name: String) -> void:
	rig.focus_position(at,zoom)
	for frame in range(200): rig.advance_camera(1.0/60)
	for frame in range(4): await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(out_dir.path_join(name+".png")); print("shot ",name)
func meshes(unit: Node) -> Array: return unit.get_node("Visuals").find_children("*","MeshInstance3D",true,false).filter(func(m): return m.name != "TeamMarker")
func run() -> void:
	root.size = Vector2i(1280,900)
	var game: Node3D = load("res://scenes/maps/lakes_skirmish.tscn").instantiate()
	root.add_child(game)
	for frame in range(4): await process_frame
	game.set_process(false)
	var rig = game.get_node("CameraRig"); rig.set_process(false)
	game.get_node("Interface").visible = false
	var fog_node := game.find_child("FogOfWar",true,false)
	if fog_node != null: fog_node.queue_free()
	var material: ShaderMaterial = game.get_node("Terrain/Ground").material_override
	material.set_shader_parameter("layer_albedo",array_of("albedo")); material.set_shader_parameter("layer_normal",array_of("normal"))
	var control_a := Image.load_from_file(file("control_a.png")); var control_b := Image.load_from_file(file("control_b.png"))
	material.set_shader_parameter("layer_control_a",ImageTexture.create_from_image(control_a))
	material.set_shader_parameter("layer_control_b",ImageTexture.create_from_image(control_b))
	material.set_shader_parameter("layer_region",REGION)
	var start: Vector3 = game.get_node("Sites/PlayerStart").global_position
	var units: Array = []
	for side in 2:
		for i in KINDS.size():
			var unit: Node3D = load("res://scenes/gameplay/%s.tscn" % KINDS[i]).instantiate()
			unit.team = "player" if side == 0 else "enemy"
			game.get_node("Entities/Units").add_child(unit,true)
			unit.global_position = start+Vector3(14+(i%6)*4.0+side*26.0,0,12+(i/6)*5.0)
			unit.set_process(false); unit.set_physics_process(false); units.append(unit)
	for frame in range(4): await process_frame
	var at := start+Vector3(36,0,15)
	var zoom := 40.0
	var only := OS.get_environment("AIDS_ONLY")
	var paint: StandardMaterial3D = load("res://assets/materials/units/team_paint_player.tres")
	var shadow_paint: StandardMaterial3D = load("res://assets/materials/units/team_paint_player_shadow.tres")
	var paint_now := paint.albedo_color; var shadow_now := shadow_paint.albedo_color
	var disc := ShaderMaterial.new(); disc.shader = load("res://prototype/unit_aids.gdshader")
	var outline := ShaderMaterial.new(); outline.shader = load("res://prototype/unit_outline.gdshader")
	var set_disc := func(on: bool, ring: float, ring_color: Color):
		disc.set_shader_parameter("ring",ring); disc.set_shader_parameter("ring_color",ring_color)
		for unit in units:
			var marker: MeshInstance3D = unit.get_node_or_null("Visuals/TeamMarker")
			if marker == null: continue
			marker.material_override = disc if on else null
			marker.visible = on
	var set_outline := func(on: bool):
		for unit in units:
			for mesh in meshes(unit): mesh.material_overlay = outline if on else null
	if only == "" or only == "aids":
		await shot(rig,at,zoom,"aid_0_none")
		set_disc.call(true,0.0,Color.WHITE); await shot(rig,at,zoom,"aid_1_disc")
		set_disc.call(false,0.0,Color.WHITE); set_outline.call(true); await shot(rig,at,zoom,"aid_2_outline")
		set_disc.call(true,0.0,Color.WHITE); await shot(rig,at,zoom,"aid_3_both")
		set_disc.call(false,0.0,Color.WHITE); set_outline.call(false)
		for option in [["blue",Color(0.16,0.45,0.95)],["gold",Color(0.95,0.72,0.12)],["white",Color(0.9,0.92,0.95)],["purple",Color(0.62,0.3,0.9)]]:
			paint.albedo_color = option[1]; shadow_paint.albedo_color = option[1].darkened(0.45)
			await shot(rig,at,zoom,"team_"+option[0])
		paint.albedo_color = paint_now; shadow_paint.albedo_color = shadow_now
		# Selection: the marker under a selected unit, in four colours, with the dark disc inside it.
		for option in [["green",Color(0.37,0.82,0.54)],["white",Color(1,1,1)],["yellow",Color(1.0,0.9,0.2)],["cyan",Color(0.3,0.9,1.0)]]:
			set_disc.call(true,1.0,option[1]); await shot(rig,at,zoom,"selected_"+option[0])
		set_disc.call(false,0.0,Color.WHITE)
	if only == "grass":
		var tag := OS.get_environment("GRASS") if OS.get_environment("GRASS") != "" else "faint"
		paint.albedo_color = Color(0.16,0.45,0.95); shadow_paint.albedo_color = Color(0.16,0.45,0.95).darkened(0.45)
		set_disc.call(true,0.0,Color.WHITE)
		await shot(rig,at,zoom,"grass_%s_units" % tag); await shot(rig,at,72.0,"grass_%s_play" % tag)
		for unit in units: unit.visible = false
		await shot(rig,at,zoom,"grass_%s_bare" % tag)
		if tag == "faint":
			for unit in units: unit.visible = true
			set_disc.call(false,0.0,Color.WHITE)
			await shot(rig,start+Vector3(18,0,12.5),9.0,"ids_close"); await shot(rig,start+Vector3(18,0,12.5),72.0,"ids_play")
			paint.albedo_color = paint_now; shadow_paint.albedo_color = shadow_now
			await shot(rig,start+Vector3(18,0,12.5),9.0,"ids_close_green")
		quit(); return
	if only == "outline":
		set_outline.call(true); await shot(rig,at,zoom,"aid_2_outline"); set_disc.call(true,0.0,Color.WHITE); await shot(rig,at,zoom,"aid_3_both")
		set_outline.call(false); set_disc.call(false,0.0,Color.WHITE)
		paint.albedo_color = Color(0.16,0.45,0.95); shadow_paint.albedo_color = Color(0.16,0.45,0.95).darkened(0.45)
		set_disc.call(true,0.0,Color.WHITE); await shot(rig,at,zoom,"blue_disc"); set_disc.call(false,0.0,Color.WHITE)
		await shot(rig,at,26.0,"blades_close")
	if only == "" or only == "scatter" or only == "outline":
		# Sparse scenery, placed by the paint: tufts and a few flowers on grass, dry tufts on dry grass, stones by scree.
		var ground = game.get_node("Terrain/Ground")
		var holder := Node3D.new(); game.add_child(holder)
		var rng := RandomNumberGenerator.new(); rng.seed = 11
		var kit := func(name: String) -> PackedScene: return load("res://scenes/terrain/kit/%s.tscn" % name)
		var placed := {}
		for n in 2600:
			var cx := rng.randf()*REGION.z; var cz := rng.randf()*REGION.z
			var cell := Vector2i(int(REGION.x+cx),int(REGION.y+cz))
			var terrain: int = ground.terrain_cells[cell.y*500+cell.x]
			if terrain != 0 and terrain != 2: continue
			var world := Vector3(REGION.x+cx-250.0,0,REGION.y+cz-250.0)
			if world.distance_to(start) < 9.0: continue
			var a := control_a.get_pixel(int(cx*4),int(cz*4)); var meadow := control_b.get_pixel(int(cx*4),int(cz*4)).r
			var roll := rng.randf(); var pick := ""
			if a.a > 0.35: pick = ["stones_01","stones_02","stones_03","mossy_rock_01"][rng.randi()%4] if roll < 0.5 else ""
			elif terrain == 2: pick = ["stones_01","dry_tuft_01","dry_bush_01"][rng.randi()%3] if roll < 0.05 else ""
			elif a.r > 0.4: pick = ["dry_tuft_01","dry_tuft_02"][rng.randi()%2] if roll < 0.22 else ""
			elif meadow > 0.4: pick = ["flower_01","flower_02","flower_03","tuft_01"][rng.randi()%4] if roll < 0.3 else ""
			elif a.g > 0.4: pick = ["stones_02","fern_01"][rng.randi()%2] if roll < 0.12 else ""
			else: pick = ["tuft_01","tuft_02","tuft_01","tuft_02","flower_02","stones_03"][rng.randi()%6] if roll < 0.035 else ""
			if pick == "": continue
			# Painted scenery is read as clumps, not single plants: a few pieces together, over twice life size.
			for member in (1 if pick.begins_with("stones") or pick.begins_with("mossy") else rng.randi_range(3,5)):
				var piece: Node3D = kit.call(pick).instantiate(); holder.add_child(piece)
				piece.global_position = world+Vector3(rng.randf_range(-0.7,0.7),0,rng.randf_range(-0.7,0.7))*(0.0 if member == 0 else 1.0)
				piece.rotation.y = rng.randf()*TAU; piece.scale *= rng.randf_range(2.0,2.8)
			placed[pick] = placed.get(pick,0)+1
		print("scatter ",placed)
		for frame in range(4): await process_frame
		await shot(rig,at,zoom,"scatter_units")
		await shot(rig,start+Vector3(10,0,-8),72.0,"scatter_start")
		await shot(rig,start+Vector3(40,0,-26),40.0,"scatter_scree")
		holder.visible = false
		await shot(rig,start+Vector3(10,0,-8),72.0,"plain_start")
		await shot(rig,start+Vector3(40,0,-26),40.0,"plain_scree")
	quit()
