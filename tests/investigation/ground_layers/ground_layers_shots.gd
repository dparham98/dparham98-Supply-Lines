extends SceneTree
# Prototype renders for the layered ground (docs/GROUND_LAYERS_PROTOTYPE.md): the West start of Two Lakes with the
# patch off and on, from three heights. Writes PNGs to GROUND_SHOTS (a folder).
const REGION := Vector3(10,172,128)
const NAMES := ["0_grass","1_dry_grass","2_dirt","3_rock_slab","4_scree","5_meadow"]
func _initialize() -> void: call_deferred("run")
func array_of(suffix: String) -> Texture2DArray:
	var images: Array[Image] = []
	for name in NAMES:
		var image := Image.load_from_file(ProjectSettings.globalize_path("res://prototype/ground_layers/%s_%s.png" % [name,suffix]))
		image.generate_mipmaps()
		images.append(image)
	var array := Texture2DArray.new(); array.create_from_images(images); return array
func control(name: String) -> ImageTexture:
	return ImageTexture.create_from_image(Image.load_from_file(ProjectSettings.globalize_path("res://prototype/ground_layers/%s.png" % name)))
func shot(rig: Node, at: Vector3, zoom: float, name: String) -> void:
	rig.focus_position(at,zoom)
	for frame in range(200): rig.advance_camera(1.0/60)
	for frame in range(4): await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(OS.get_environment("GROUND_SHOTS").path_join(name+".png"))
	print("shot ",name)
func run() -> void:
	root.size = Vector2i(1280,900)
	var game: Node3D = load("res://scenes/maps/lakes_skirmish.tscn").instantiate()
	root.add_child(game)
	for frame in range(4): await process_frame
	game.set_process(false)
	var rig = game.get_node("CameraRig"); rig.set_process(false)
	game.get_node("Interface").visible = false
	for fog in get_nodes_in_group("fog_of_war"): fog.queue_free()
	var fog_node := game.find_child("FogOfWar",true,false)
	if fog_node != null: fog_node.queue_free()
	var material: ShaderMaterial = game.get_node("Terrain/Ground").material_override
	material.set_shader_parameter("layer_albedo",array_of("albedo"))
	material.set_shader_parameter("layer_normal",array_of("normal"))
	material.set_shader_parameter("layer_control_a",control("control_a"))
	material.set_shader_parameter("layer_control_b",control("control_b"))
	var start: Vector3 = game.get_node("Sites/PlayerStart").global_position
	# A line-up of both factions on open grass, frozen, to judge how units read against the ground.
	var units: Array = []
	var kinds := ["infantry","grenadier","scout","motorcycle","tank","ubermech","forester_maiden","warhound","round_table_marine","grail_sentinel","questing_marine","azure_dragon"]
	for i in kinds.size():
		var unit: Node3D = load("res://scenes/gameplay/%s.tscn" % kinds[i]).instantiate()
		unit.team = "player"
		game.get_node("Entities/Units").add_child(unit,true)
		unit.global_position = start+Vector3(16+(i%6)*4.0,0,12+(i/6)*5.0)
		unit.set_process(false); unit.set_physics_process(false)
		units.append(unit)
	for frame in range(4): await process_frame
	var views := [["units",start+Vector3(26,0,15),30.0],["start",start+Vector3(0,0,-8),72.0],["close",start+Vector3(10,0,6),34.0],["east",start+Vector3(42,0,4),72.0],["wide",start+Vector3(8,0,0),130.0]]
	for on in [false,true]:
		material.set_shader_parameter("layer_region",REGION if on else Vector3.ZERO)
		for view in views:
			if OS.get_environment("GROUND_ONLY") != "" and not (view[0] in OS.get_environment("GROUND_ONLY").split(",")): continue
			await shot(rig,view[1],view[2],"%s_%s" % [view[0],"after" if on else "before"])
			if view[0] == "units":
				for unit in units: unit.visible = false
				await shot(rig,view[1],view[2],"units_bare_%s" % ("after" if on else "before"))
				for unit in units: unit.visible = true
	quit()
