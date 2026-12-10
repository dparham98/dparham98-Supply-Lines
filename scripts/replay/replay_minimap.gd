extends Control
## The replay's minimap (docs/REPLAYS.md): the map's saved picture (the Terrain child), the fog of the vision chosen,
## every stand-in the vision shows as a dot in its side's colour (buildings and sites as squares), the selected one
## ringed, and the camera's view. Left-click or drag moves the camera there.
const TeamColors := preload("res://scripts/units/team_colors.gd")
## World rectangle the picture covers: +X right, +Z down.
@export var bounds := Rect2(-250,-250,500,500)
const REDRAW_SECONDS := 0.1
const FOG := Color(0,0,0,0.55)
const EDGE := Color(0.451,0.42,0.349)
var viewer: Node = null
var _drawn_at := -1.0
var _dragging := false

func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	var node: Node = self
	while node != null and not node.has_method("census"): node = node.get_parent()
	viewer = node

func _process(_delta: float) -> void:
	var now := Time.get_ticks_msec()/1000.0
	if now-_drawn_at < REDRAW_SECONDS: return
	_drawn_at = now
	queue_redraw()

func world_to_map(point: Vector3) -> Vector2:
	return (Vector2(point.x,point.z)-bounds.position)/bounds.size*size
func map_to_world(point: Vector2) -> Vector3:
	var value := bounds.position+(point/size).clamp(Vector2.ZERO,Vector2.ONE)*bounds.size
	return Vector3(value.x,0,value.y)

func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		_dragging = event.pressed
		if event.pressed: _look(event.position)
		accept_event()
	elif event is InputEventMouseMotion and _dragging:
		_look(event.position)
		accept_event()

func _look(point: Vector2) -> void:
	if viewer == null: return
	viewer.following = false
	viewer.rig.focus_position(map_to_world(point))

func _draw() -> void:
	if viewer == null: return
	var fog = viewer.fog
	if is_instance_valid(fog) and viewer.vision != "spectator" and fog.has_method("shade_texture") and fog.shade_texture() != null:
		var corner: Vector3 = fog.map_corner()
		var far: Vector3 = corner+fog.map_size()
		var from := world_to_map(corner)
		draw_texture_rect(fog.shade_texture(),Rect2(from,world_to_map(far)-from),false,FOG)
	for actor in viewer.actors.values():
		if not is_instance_valid(actor) or not actor.is_visible_in_tree(): continue
		var role: String = actor.kind.get("role","prop")
		if role == "prop": continue
		var colour := TeamColors.of(actor.team)
		var at := world_to_map(actor.global_position)
		if role in ["building","site"]:
			var footprint: Vector2i = actor.kind.get("size",Vector2i(4,4))
			var half := maxf(2.5,float(maxi(footprint.x,footprint.y))/bounds.size.x*size.x*0.5)
			if role == "building": half = maxf(half,3.5)
			draw_rect(Rect2(at-Vector2(half,half),Vector2(half,half)*2.0),Color(colour,0.55 if role == "site" else 1.0))
			draw_rect(Rect2(at-Vector2(half,half),Vector2(half,half)*2.0),Color(0,0,0,0.6),false,1.0)
		else: draw_circle(at,2.2,colour)
	if is_instance_valid(viewer.selected):
		draw_arc(world_to_map(viewer.selected.global_position),6.0,0,TAU,20,Color(1,1,1,0.9),1.5)
	_draw_view()
	draw_rect(Rect2(Vector2.ZERO,size),EDGE,false,2)

## The camera's view on the ground.
func _draw_view() -> void:
	var camera := get_viewport().get_camera_3d()
	if camera == null: return
	var screen := get_viewport().get_visible_rect().size
	var outline := PackedVector2Array()
	for corner in [Vector2.ZERO,Vector2(screen.x,0),screen,Vector2(0,screen.y)]:
		var point = Plane(Vector3.UP,0).intersects_ray(camera.project_ray_origin(corner),camera.project_ray_normal(corner))
		if point != null: outline.append(world_to_map(point))
	if outline.size() == 4:
		outline.append(outline[0])
		draw_polyline(outline,Color(1,1,1,0.85),1.0,true)
