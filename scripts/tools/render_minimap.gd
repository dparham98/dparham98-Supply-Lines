extends SceneTree
# Renders a map's minimap picture from its own terrain scene, seen from straight above in the map's own light, so
# the minimap shows the ground the player sees and not the flat colours of the layout (docs/TERRAIN3D.md).
# It needs a window, so run it without --headless, then import:
#   godot --path . --script res://scripts/tools/render_minimap.gd
#   godot --headless --path . --import
# Another map: -- --terrain=<terrain .tscn> --lighting=<lighting .tscn> --cells=<terrain_cells.bin> --output=<picture .png>
# Run it again after anything that changes how the ground looks: a new bake, new textures, new light.
const ToolArgs := preload("res://scripts/tools/tool_args.gd")
const METRES := 500.0
## The picture's size, and how many times that it is rendered at before being brought down, which smooths the trees.
const SIZE := 512
const OVERSAMPLE := 2
## A minimap is small and sits beside a bright scene, so the picture is lifted a little and given more colour.
const LIFT := 1.12
const COLOUR := 1.15
## Forest stops most units, and from above its crowns are nearly the green of the grass, so its cells are shaded.
const FOREST := 3
const FOREST_SHADE := 0.72

func _initialize() -> void: call_deferred("run")

func run() -> void:
	var view := SubViewport.new()
	view.size = Vector2i(SIZE,SIZE)*OVERSAMPLE
	view.own_world_3d = true
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	view.msaa_3d = Viewport.MSAA_4X
	root.add_child(view)
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = METRES
	camera.near = 1.0
	camera.far = 600.0
	view.add_child(camera)
	# Straight down, north up: the map's +X to the right and +Z down the picture, as the minimap draws it.
	camera.global_transform = Transform3D(Basis(Vector3.RIGHT,Vector3.BACK*-1.0,Vector3.UP),Vector3(0,300,0))
	camera.make_current()
	var lighting: Node = load(ToolArgs.value("lighting","res://scenes/maps/lakes_lighting.tscn")).instantiate()
	view.add_child(lighting)
	# Clouds drift; their shadows do not belong in a picture that stands for the whole match.
	var clouds := lighting.get_node_or_null("CloudShadows") as Node3D
	if clouds != null: clouds.visible = false
	# Seen from straight above the water throws the sun back at the camera; without glow that stays a glint.
	for node in lighting.find_children("*","WorldEnvironment",true,false):
		node.environment = node.environment.duplicate()
		node.environment.glow_enabled = false
	var terrain: Node = load(ToolArgs.value("terrain","res://scenes/maps/lakes_terrain.tscn")).instantiate()
	view.add_child(terrain)
	var sculpted := terrain.get_node_or_null("Terrain3D")
	if sculpted != null:
		sculpted.set_camera(camera)
		# The whole map at once: the finest mesh is centred on the map.
		sculpted.set_clipmap_target(terrain)
	for frame in range(30): await process_frame
	await RenderingServer.frame_post_draw
	var image := view.get_texture().get_image()
	image.convert(Image.FORMAT_RGB8)
	image.resize(SIZE,SIZE,Image.INTERPOLATE_LANCZOS)
	var cells := FileAccess.get_file_as_bytes(ToolArgs.value("cells","res://assets/maps/lakes/terrain_cells.bin"))
	var side := int(sqrt(float(cells.size())))
	for y in range(SIZE):
		for x in range(SIZE):
			var c := image.get_pixel(x,y)
			var grey := c.get_luminance()
			var lift := LIFT
			if side > 0 and cells[mini(y*side/SIZE,side-1)*side+mini(x*side/SIZE,side-1)] == FOREST: lift *= FOREST_SHADE
			image.set_pixel(x,y,Color(clampf(lerpf(grey,c.r,COLOUR)*lift,0.0,1.0),clampf(lerpf(grey,c.g,COLOUR)*lift,0.0,1.0),clampf(lerpf(grey,c.b,COLOUR)*lift,0.0,1.0)))
	var output := ToolArgs.value("output","res://assets/maps/lakes/minimap.png")
	if image.save_png(ProjectSettings.globalize_path(output)) != OK:
		push_error("Could not write "+output); quit(1); return
	print("MINIMAP_RENDERED ",output)
	quit()
