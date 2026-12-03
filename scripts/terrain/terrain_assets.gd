@tool
extends Node3D
## Change these reusable prop scenes, then rebuild to update both editor and game scenery.
var forest_state: ForestStateVisuals
var coal_state: ForestStateVisuals
var ore_state: OreStateVisuals

func _ready() -> void:
	if Engine.is_editor_hint():
		set_process(false)
		return
	forest_state = ForestStateVisuals.new()
	forest_state.bind($Ground,get_node_or_null("Landmarks/Forests"),2)
	# The sculpted landscape keeps one tree per cell and draws cleared ground from the same match-local mask.
	forest_state.bind($Ground,get_node_or_null("Landmarks/Landscape/Forest"),1)
	# Coal lumps stand one cell each and shrink away when their cell is dug out. They keep their own state, so
	# digging coal never touches a tree patch that shares the cell's 2 x 2 square.
	if has_node("Landmarks/CoalDeposits"):
		coal_state = ForestStateVisuals.new()
		coal_state.bind($Ground,$Landmarks/CoalDeposits,1)
		$Ground.coal_depleted.connect(coal_state.clear_cell)
	# Trees get the same mask, so they can be cut away in front of a cleared cell (the sculpted landscape's) and thin
	# their leaves over coal (both kinds). One copy of each material.
	var copies := {}
	_forest_materials = copies
	for forest in [get_node_or_null("Landmarks/Landscape/Forest"),get_node_or_null("Landmarks/Forests")]:
		if forest == null or not $Ground.material_override is ShaderMaterial: continue
		for batch in forest.get_children():
			if not batch is MultiMeshInstance3D or not batch.material_override is ShaderMaterial: continue
			if not copies.has(batch.material_override):
				copies[batch.material_override] = batch.material_override.duplicate()
				copies[batch.material_override].set_shader_parameter("cleared_cells",$Ground.material_override.get_shader_parameter("cleared_cells"))
				copies[batch.material_override].set_shader_parameter("wind_sway",wind_sway)
			batch.material_override = copies[batch.material_override]
	# Ore rocks, old and sculpted, are hidden under mines and mine sites.
	ore_state = OreStateVisuals.new()
	var ore_batches: Array = []
	var old_ore := get_node_or_null("Landmarks/OreDeposits")
	if old_ore != null: ore_batches.append_array(old_ore.get_children())
	var scatter := get_node_or_null("Landmarks/Landscape/Scatter")
	if scatter != null: ore_batches.append_array(scatter.get_children().filter(func(n): return str(n.name).begins_with("Mesh_ore_")))
	if $Ground.has_signal("ore_cover_changed"): ore_state.bind($Ground,ore_batches)
	var sculpted := get_node_or_null("Landmarks/Landscape/Ground") as MeshInstance3D
	if sculpted != null and $Ground.material_override is ShaderMaterial and sculpted.mesh.surface_get_material(0) is ShaderMaterial:
		sculpted.material_override = sculpted.mesh.surface_get_material(0).duplicate()
		sculpted.material_override.set_shader_parameter("cleared_cells",$Ground.material_override.get_shader_parameter("cleared_cells"))
	# A Terrain3D ground (docs/TERRAIN3D.md) keeps its finest mesh where the camera looks, not where it stands.
	if has_node("Terrain3D"): _follow_camera.call_deferred()

## The match's own copies of the forest's materials, by the saved material each was copied from.
var _forest_materials := {}
## Turns the wind in the trees on or off (the Scenery motion setting, docs/SETTINGS.md).
func set_wind(on: bool) -> void:
	for material in _forest_materials.values(): material.set_shader_parameter("wind_sway",wind_sway if on else 0.0)

func _follow_camera() -> void:
	var rig: Node = get_viewport().get_camera_3d()
	while rig != null and not rig.has_method("focus_position"): rig = rig.get_parent()
	if rig is Node3D: $Terrain3D.set_clipmap_target(rig)

# Felled trees topple over a second or two; this only moves saved batch instances.
func _process(delta: float) -> void:
	if forest_state != null and forest_state.is_felling(): forest_state.advance(delta)
	if coal_state != null and coal_state.is_felling(): coal_state.advance(delta)

@export_category("Terrain Asset Slots")
@export var tree_scene: PackedScene
@export var mountain_scene: PackedScene
@export var ore_scene: PackedScene
## When set, forests use these patches of trees instead of tree_scene.
@export var forest_tile_scenes: Array[PackedScene] = []
## When set, this sculpted mesh replaces the scattered mountain_scene props.
@export var mountain_mesh: Mesh
## When set, its region is drawn as sculpted landscape (docs/LANDSCAPE_LOOKDEV.md).
@export var landscape: LandscapeSettings
## Lumps standing on Coal cells. Maps without coal leave this empty.
@export var coal_scene: PackedScene
## Plants and stones along the water's edge: reeds and rocks in the first water cells, lily pads a little further
## out. Empty leaves the shore bare.
@export var reed_scenes: Array[PackedScene] = []
@export var shore_rock_scenes: Array[PackedScene] = []
@export var lily_scenes: Array[PackedScene] = []
## When both are set the water is sunk below the ground: the bed of the shores and the water surface, written by
## scripts/tools/build_water_basin.gd. The Ground material must then have water_sunk set to 1.
@export var water_basin_mesh: Mesh
@export var water_surface_mesh: Mesh
## When above zero, forest batches are split into squares this many metres across, so the renderer can skip the
## ones off screen. Maps with a lot of forest need it; 0 keeps one batch per patch scene.
@export_range(0, 250, 1) var forest_chunk_metres: int = 0
## Metres the tops of the forest tiles sway in the wind. 0 holds them still, as on the maps that do not set it.
@export_range(0.0, 0.5, 0.01) var wind_sway: float = 0.0
## The scenery scene Rebuild writes and the Landmarks child shows. Each map's terrain scene has its own.
@export_file("*.tscn") var landmarks_path := "res://scenes/maps/terrain_landmarks.tscn"
@export var scatter_seed: int = 2817
@export_tool_button("Rebuild terrain scenery", "Reload") var rebuild_action: Callable = rebuild_scenery

func rebuild_scenery() -> void:
	if not tree_scene or not mountain_scene or not ore_scene:
		push_warning("Assign all three terrain asset scenes before rebuilding.")
		return
	var baker = load("res://scripts/tools/terrain_baker.gd").new()
	# The scenery is baked from the same cells the Ground node plays on.
	var cells_path = $Ground.get("cells_path")
	var output: Node3D = baker.build(tree_scene, mountain_scene, ore_scene, scatter_seed, forest_tile_scenes, mountain_mesh, landscape, cells_path if cells_path else baker.DEFAULT_CELLS, coal_scene, forest_chunk_metres, {"reeds": reed_scenes, "rocks": shore_rock_scenes, "lilies": lily_scenes, "basin": water_basin_mesh, "surface": water_surface_mesh, "ground_material": $Ground.material_override, "ground_sculpted": has_node("Terrain3D")})
	if output.get_child_count() == 0:
		output.free()
		return
	# Never replace the saved scenery with incomplete backend-generated buffers.
	for batch in output.find_children("*","MultiMeshInstance3D",true,false):
		if batch.multimesh.buffer.size() != batch.multimesh.instance_count*16:
			push_error("Terrain rebuild has incomplete instance data; saved scenery was not changed.")
			output.free()
			return
	var packed := PackedScene.new()
	if packed.pack(output) != OK: return
	if ResourceSaver.save(packed, landmarks_path) != OK: return
	packed = ResourceLoader.load(landmarks_path, "PackedScene", ResourceLoader.CACHE_MODE_IGNORE)
	output.free()
	var old := get_node_or_null("Landmarks")
	if old:
		remove_child(old)
		old.queue_free()
	var replacement := packed.instantiate()
	replacement.name = "Landmarks"
	add_child(replacement)
	replacement.owner = owner if owner else self
	print("Terrain scenery rebuilt and saved. Save the scene to keep changed asset slots.")
