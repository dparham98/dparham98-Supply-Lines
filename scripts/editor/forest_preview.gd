extends Node3D
## The map editor's trees (docs/MAP_EDITOR.md). Like the scenery bake (scripts/tools/terrain_baker.gd) it stands one
## forest patch on every 2 x 2 square whose forest spot is a Forest cell, in squares of 50 m that are drawn again as
## Forest is painted. Which patch stands on a spot and how it is turned follow from the spot itself here, so they hold
## still while the map is edited; the bake chooses its own when the map is baked, and the woods then look the same
## but their trees stand a little differently.
const SIZE := 500
const CHUNK := 50
const FOREST := 3

## The forest patches, as on the map's terrain scene (its forest_tile_scenes).
@export var tile_scenes: Array[PackedScene] = []
## Above this zoom (the camera's size, in metres) the trees cast no shadows. Zoomed out, the whole map's forest is
## on screen, and its shadows are most of what the editor draws (some 16.8 million triangles in 4,000 draw calls at
## the overview, against 6.4 million in 1,100 without them), for shadows too small there to make out.
@export_range(40, 600, 1) var shadow_zoom: float = 160.0
## Whether the trees cast their shadows now.
var shadows := true
var doc
# For each patch scene, its meshes: {mesh, transform, material, shadows}.
var _parts: Array = []
# Square -> its batches, one for each mesh of each patch scene.
var _chunks := {}

func open(document) -> void:
	doc = document
	if not doc.cells_changed.is_connected(_on_cells_changed): doc.cells_changed.connect(_on_cells_changed)
	if _parts.is_empty():
		for scene in tile_scenes: _parts.append(_meshes(scene))
	for z in range(SIZE/CHUNK):
		for x in range(SIZE/CHUNK): _rebuild(Vector2i(x,z))

func _on_cells_changed(area: Rect2i) -> void:
	var low := area.position/CHUNK
	var high := (area.end-Vector2i.ONE)/CHUNK
	for z in range(low.y,high.y+1):
		for x in range(low.x,high.x+1): _rebuild(Vector2i(x,z))

# The static meshes of a scene and where each sits in it.
func _meshes(scene: PackedScene) -> Array:
	var found := []
	var prototype := scene.instantiate()
	var stack: Array = [[prototype,Transform3D.IDENTITY]]
	while not stack.is_empty():
		var entry: Array = stack.pop_back()
		var node: Node = entry[0]
		var placed: Transform3D = entry[1]
		if node is Node3D: placed = placed*node.transform
		if node is MeshInstance3D and node.mesh != null:
			found.append({"mesh": node.mesh, "transform": placed, "material": node.material_override, "shadows": node.cast_shadow})
		for child in node.get_children(): stack.append([child,placed])
	prototype.free()
	return found

func _rebuild(square: Vector2i) -> void:
	if _parts.is_empty(): return
	var placements: Array = []
	for i in range(_parts.size()): placements.append([])
	var rng := RandomNumberGenerator.new()
	for z in range(square.y*CHUNK+1,mini((square.y+1)*CHUNK,SIZE-1),2):
		for x in range(square.x*CHUNK+1,mini((square.x+1)*CHUNK,SIZE-1),2):
			if doc.cells[z*SIZE+x] != FOREST: continue
			rng.seed = hash(Vector2i(x,z))
			var size := rng.randf_range(0.8,1.25)
			var basis := Basis(Vector3.UP,rng.randf_range(0,TAU)).scaled(Vector3.ONE*size)
			var at := Vector3(x+0.5-SIZE*0.5+rng.randf_range(-0.3,0.3),0,z+0.5-SIZE*0.5+rng.randf_range(-0.3,0.3))
			placements[rng.randi_range(0,_parts.size()-1)].append([Transform3D(basis,at),Color.WHITE*rng.randf_range(0.8,1.18)])
	if not _chunks.has(square): _chunks[square] = []
	var batches: Array = _chunks[square]
	var index := 0
	for tile in range(_parts.size()):
		for part: Dictionary in _parts[tile]:
			if index >= batches.size():
				var batch := MultiMeshInstance3D.new()
				batch.name = "Square%d_%d_%d" % [square.x,square.y,index]
				batch.multimesh = MultiMesh.new()
				batch.multimesh.transform_format = MultiMesh.TRANSFORM_3D
				batch.multimesh.use_colors = true
				batch.multimesh.mesh = part.mesh
				batch.material_override = part.material
				batch.cast_shadow = part.shadows if shadows else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				batch.set_meta("shadows",part.shadows)
				# Off the layer the brush and the tile overlay are cast on.
				batch.layers = 2
				add_child(batch)
				batches.append(batch)
			var spots: Array = placements[tile]
			var buffer := PackedFloat32Array()
			buffer.resize(spots.size()*16)
			for i in range(spots.size()):
				var placed: Transform3D = spots[i][0]*part.transform
				var tint: Color = spots[i][1]
				var values := [placed.basis.x.x,placed.basis.y.x,placed.basis.z.x,placed.origin.x,
					placed.basis.x.y,placed.basis.y.y,placed.basis.z.y,placed.origin.y,
					placed.basis.x.z,placed.basis.y.z,placed.basis.z.z,placed.origin.z,tint.r,tint.g,tint.b,tint.a]
				for k in 16: buffer[i*16+k] = values[k]
			var multimesh: MultiMesh = batches[index].multimesh
			multimesh.instance_count = spots.size()
			if not spots.is_empty(): multimesh.buffer = buffer
			batches[index].visible = not spots.is_empty()
			index += 1

func _process(_delta: float) -> void:
	var camera := get_viewport().get_camera_3d()
	if camera == null or camera.projection != Camera3D.PROJECTION_ORTHOGONAL: return
	set_shadows(camera.size <= shadow_zoom)

## Turns the trees' shadows on (as each patch's scene has them) or off.
func set_shadows(on: bool) -> void:
	if on == shadows: return
	shadows = on
	for batches: Array in _chunks.values():
		for batch: MultiMeshInstance3D in batches:
			batch.cast_shadow = batch.get_meta("shadows") if on else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
