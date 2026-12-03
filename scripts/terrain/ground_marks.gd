extends Node
## Marks that play leaves on a Terrain3D ground (docs/GROUND_MARKS.md): scorch where shells and mines burst, the
## worn lines of treads and feet, and packed earth under buildings. One texture over the map, which the ground's
## shader draws. Drawing only: nothing in the game reads it, and a map without this node has no marks.
## Only what the fog of war's viewer can see at the time is marked, so the ground never gives away what the other
## side did out of sight.
@export var terrain: NodePath = ^"../Terrain3D"
@export var ground: NodePath = ^"../Ground"
## Pixels of the marks' texture to each metre of the map.
@export_range(1, 4, 1) var pixels_per_metre: int = 2
## Seconds between looks at where the units are, and between looks for new buildings.
@export_range(0.05, 2, 0.05) var interval := 0.2
@export_range(0.2, 10, 0.1) var building_interval := 1.0
## How much one pass of a vehicle's tread wears the ground (1 is bare earth), how much one of a walker's feet does,
## and the most that wear alone comes to.
@export_range(0, 1, 0.01) var tread_wear := 0.05
@export_range(0, 1, 0.01) var foot_wear := 0.01
@export_range(0, 1, 0.01) var wear_limit := 0.85
## Metres from a vehicle's middle to each tread.
@export_range(0, 3, 0.05) var tread_offset := 0.7
## Metres the packed earth reaches out past a building's cells.
@export_range(0, 4, 0.25) var apron_margin := 4.0
## Cells out from a building's middle that are searched for its footprint.
@export_range(2, 16, 1) var footprint_reach: int = 9
enum { SCORCH, WEAR, APRON }
## Off (the Ground marks setting, docs/SETTINGS.md): nothing is marked, and nothing is looked for.
var enabled := true
var _side := 0
var _metres := 0.0
var _origin := Vector2.ZERO
var _data: PackedByteArray
var _image: Image
var _texture: ImageTexture
var _dirty := false
var _left := 0.0
var _building_left := 0.0
var _last := {}
var _stamped := {}
var _ground: Node3D
func _ready() -> void:
	add_to_group("ground_marks")
	_ground = get_node(ground)
	_metres = _ground.grid_size.x*_ground.tile_size
	_side = int(_metres)*pixels_per_metre
	var corner: Vector3 = _ground.to_global(Vector3(-_metres*0.5,0,-_metres*0.5))
	_origin = Vector2(corner.x,corner.z)
	_data = PackedByteArray()
	_data.resize(_side*_side*4)
	_image = Image.create_from_data(_side,_side,false,Image.FORMAT_RGBA8,_data)
	_texture = ImageTexture.create_from_image(_image)
	# The ground's own copy of its material for this match (terrain_grid.gd made it).
	var sculpted := get_node_or_null(terrain)
	if sculpted != null and sculpted.get("material") != null: sculpted.material.set_shader_param("ground_marks",_texture)
func _process(delta: float) -> void:
	_left -= delta
	_building_left -= delta
	if _building_left <= 0.0:
		_building_left = building_interval
		_mark_buildings()
	if _left > 0.0: return
	_left = interval
	_mark_movers()
	if _dirty: show_now()
func set_enabled(on: bool) -> void:
	enabled = on
	set_process(on)
## Puts the marks made so far on screen.
func show_now() -> void:
	_dirty = false
	_image.set_data(_side,_side,false,Image.FORMAT_RGBA8,_data)
	_texture.update(_image)
## A burst on the ground at `point`, `radius` metres across its black middle.
func scorch(point: Vector3, radius: float) -> void:
	if not enabled or radius <= 0.0 or point.y > 3.0 or not _seen(point): return
	_disc(SCORCH,_pixel(point),radius*1.5*pixels_per_metre,1.0)
## Wear along the straight line from `from` to `to`, `amount` for each pass.
func wear(from: Vector3, to: Vector3, amount: float) -> void:
	var a := _pixel(from)
	var b := _pixel(to)
	var steps := maxi(1,ceili(a.distance_to(b)))
	for i in range(steps):
		var at := a.lerp(b,(i+1.0)/steps)
		var cell := Vector2i(roundi(at.x),roundi(at.y))
		var share := amount/pixels_per_metre*2.0
		_add(WEAR,cell,share,wear_limit)
		# A little spills to each side, so a line is soft at its edges and not a row of squares.
		for beside in [Vector2i.LEFT,Vector2i.RIGHT,Vector2i.UP,Vector2i.DOWN]: _add(WEAR,cell+beside,share*0.35,wear_limit*0.6)
	_dirty = true
## Packed earth under the cells `rect`, and a little way out from them.
func apron(rect: Rect2i) -> void:
	var first := Vector2i(((Vector2(rect.position)-Vector2.ONE*apron_margin)*pixels_per_metre).floor())
	var end := Vector2i(((Vector2(rect.end)+Vector2.ONE*apron_margin)*pixels_per_metre).ceil())
	var middle := Vector2(rect.position)+Vector2(rect.size)*0.5
	var half := Vector2(rect.size)*0.5
	for y in range(maxi(first.y,0),mini(end.y,_side)):
		for x in range(maxi(first.x,0),mini(end.x,_side)):
			# Full under the building, fading to nothing `apron_margin` out, with rounded corners.
			var out := (((Vector2(x,y)+Vector2(0.5,0.5))/pixels_per_metre-middle).abs()-half).max(Vector2.ZERO).length()
			var index := (y*_side+x)*4+APRON
			_data[index] = maxi(_data[index],int(clampf(1.0-out/apron_margin,0.0,1.0)*255.0))
	_dirty = true
## How strong the mark of `kind` (SCORCH, WEAR or APRON) is at `point`, 0 to 1.
func mark_at(kind: int, point: Vector3) -> float:
	var at := _pixel(point)
	var cell := Vector2i(roundi(at.x),roundi(at.y))
	if cell.x < 0 or cell.y < 0 or cell.x >= _side or cell.y >= _side: return 0.0
	return _data[(cell.y*_side+cell.x)*4+kind]/255.0
func marks_texture() -> Texture2D: return _texture
func _pixel(point: Vector3) -> Vector2:
	return (Vector2(point.x,point.z)-_origin)*pixels_per_metre-Vector2(0.5,0.5)
func _seen(point: Vector3) -> bool:
	var fog := get_tree().get_first_node_in_group("fog_of_war")
	return fog == null or fog.visible_to(fog.viewer,point)
func _add(kind: int, cell: Vector2i, amount: float, limit: float) -> void:
	if cell.x < 0 or cell.y < 0 or cell.x >= _side or cell.y >= _side: return
	var index := (cell.y*_side+cell.x)*4+kind
	var top := int(limit*255.0)
	if _data[index] >= top: return
	# Less than one step of the texture is added by chance, so faint wear still builds up at the right rate.
	var steps := amount*255.0
	var whole := int(steps)
	if randf() < steps-whole: whole += 1
	_data[index] = mini(_data[index]+whole,top)
func _disc(kind: int, centre: Vector2, radius: float, strength: float) -> void:
	var reach := ceili(radius)
	var middle := Vector2i(roundi(centre.x),roundi(centre.y))
	for dy in range(-reach,reach+1):
		var y := middle.y+dy
		if y < 0 or y >= _side: continue
		for dx in range(-reach,reach+1):
			var x := middle.x+dx
			if x < 0 or x >= _side: continue
			var value := int(clampf(1.4*(1.0-Vector2(x,y).distance_to(centre)/radius),0.0,1.0)*strength*255.0)
			var index := (y*_side+x)*4+kind
			if value > _data[index]: _data[index] = value
	_dirty = true
## Wears the ground under every unit and truck that has moved since the last look.
func _mark_movers() -> void:
	var seen_now := {}
	for group in ["units","mobile_supplies"]:
		for node in get_tree().get_nodes_in_group(group):
			var mover := node as Node3D
			if mover == null or not mover.is_inside_tree() or not mover.visible: continue
			var id := mover.get_instance_id()
			if seen_now.has(id): continue
			var here := mover.global_position
			seen_now[id] = here
			if not _last.has(id): continue
			var from: Vector3 = _last[id]
			var moved := Vector2(here.x-from.x,here.z-from.z)
			var span := moved.length()
			# Standing still wears nothing; a jump (a unit set down from a train) is not a walk.
			if span < 0.05 or span > 8.0 or _flies(mover) or not _seen(here): continue
			if _heavy(mover):
				var side := Vector3(-moved.y,0,moved.x)/span*tread_offset
				wear(from+side,here+side,tread_wear)
				wear(from-side,here-side,tread_wear)
			else: wear(from,here,foot_wear)
	_last = seen_now
func _flies(mover: Node3D) -> bool:
	if mover.global_position.y > 1.5: return true
	var stats = mover.get("unit_stats")
	return stats != null and stats.mobility != null and stats.mobility.layer == MobilityRules.Layer.AIR
func _heavy(mover: Node3D) -> bool:
	if mover.is_in_group("mobile_supplies"): return true
	var stats = mover.get("unit_stats")
	return (stats != null and stats.armoured) or mover.get("armoured") == true
## Packs the earth under each building the first time it is seen standing.
func _mark_buildings() -> void:
	for building in get_tree().get_nodes_in_group("selectable_buildings"):
		var node := building as Node3D
		if node == null or _stamped.has(node.get_instance_id()) or not _seen(node.global_position): continue
		var rect := _footprint(node)
		# A building that does not hold its cells yet is looked at again.
		if rect.size == Vector2i.ZERO: continue
		_stamped[node.get_instance_id()] = true
		apron(rect)
## The cells a building holds: those joined to the one under its middle that something other than a unit occupies.
func _footprint(node: Node3D) -> Rect2i:
	var start = _ground.get_tile_at_position(node.global_position)
	if start == null or not _held(start): return Rect2i()
	var rect := Rect2i(start,Vector2i.ONE)
	var open: Array[Vector2i] = [start]
	var done := {start: true}
	while not open.is_empty():
		var cell: Vector2i = open.pop_back()
		rect = rect.expand(cell).expand(cell+Vector2i.ONE)
		for step in [Vector2i.LEFT,Vector2i.RIGHT,Vector2i.UP,Vector2i.DOWN]:
			var next: Vector2i = cell+step
			if done.has(next) or absi(next.x-start.x) > footprint_reach or absi(next.y-start.y) > footprint_reach: continue
			done[next] = true
			if _held(next): open.append(next)
	return rect
func _held(cell: Vector2i) -> bool:
	if not _ground.is_tile_in_bounds(cell): return false
	var holder = _ground.tiles[cell.y*_ground.grid_size.x+cell.x].occupied_by
	return holder != null and not str(holder).begins_with("agent_")
