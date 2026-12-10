extends SceneTree
# The map editor's docks, menus and status bar cover the window round its view (docs/MAP_EDITOR.md): the camera
# treats them as covered, so every edge of the map can be brought up to them and brushed, and the overview shows the
# whole map between them.
const SIZE := Vector2i(1600,900)
const LEFT := 300.0
const TOP := 70.0
const RIGHT := 280.0
const BOTTOM := 26.0
var rig: Node3D
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
func settle() -> void:
	for i in range(600): rig.advance_camera(1.0/60)
func at(screen: Vector2) -> Vector3: return rig.ground_point(screen)
func run() -> void:
	root.size = SIZE
	rig = load("res://scenes/camera/rts_camera.tscn").instantiate()
	root.add_child(rig); await process_frame
	rig.set_process(false); rig.set_process_unhandled_input(false)
	rig.edge_pan_enabled = false
	rig.screen_left_inset = LEFT
	rig.screen_top_inset = TOP
	rig.screen_right_inset = RIGHT
	rig.screen_bottom_inset = BOTTOM
	var bounds: Rect2 = rig.map_bounds
	var middle_y := (TOP+SIZE.y-BOTTOM)*0.5
	var middle_x := (LEFT+SIZE.x-RIGHT)*0.5
	# Zoomed in, each edge comes up to the panel beside it.
	rig.focus_position(Vector3(bounds.position.x-500,0,0),rig.min_zoom)
	settle()
	if not check(absf(at(Vector2(LEFT+0.5,middle_y)).x-bounds.position.x) < 1.0,"West edge stops behind the left dock: %.2f" % at(Vector2(LEFT+0.5,middle_y)).x): return
	rig.focus_position(Vector3(bounds.end.x+500,0,0),rig.min_zoom)
	settle()
	if not check(absf(at(Vector2(SIZE.x-RIGHT-0.5,middle_y)).x-bounds.end.x) < 1.0,"East edge stops behind the right dock: %.2f" % at(Vector2(SIZE.x-RIGHT-0.5,middle_y)).x): return
	rig.focus_position(Vector3(0,0,bounds.position.y-500),rig.min_zoom)
	settle()
	if not check(absf(at(Vector2(middle_x,TOP+0.5)).z-bounds.position.y) < 1.0,"North edge stops behind the toolbar: %.2f" % at(Vector2(middle_x,TOP+0.5)).z): return
	rig.focus_position(Vector3(0,0,bounds.end.y+500),rig.min_zoom)
	settle()
	if not check(absf(at(Vector2(middle_x,SIZE.y-BOTTOM-0.5)).z-bounds.end.y) < 1.0,"South edge stops behind the status bar: %.2f" % at(Vector2(middle_x,SIZE.y-BOTTOM-0.5)).z): return
	# A point asked for lands in the middle of the uncovered view.
	var point := Vector3(40,0,-30)
	rig.focus_position(point-rig.uncovered_offset(60.0),60.0)
	settle()
	var seen: Vector3 = at(Vector2(middle_x,middle_y))
	if not check(Vector2(seen.x-point.x,seen.z-point.z).length() < 1.0,"Point not in the middle of the uncovered view: %s" % seen): return
	# The overview shows the whole map between the panels.
	rig.show_overview()
	settle()
	var nw: Vector3 = at(Vector2(LEFT+0.5,TOP+0.5))
	var se: Vector3 = at(Vector2(SIZE.x-RIGHT-0.5,SIZE.y-BOTTOM-0.5))
	if not check(nw.x <= bounds.position.x+0.5 and nw.z <= bounds.position.y+0.5 and se.x >= bounds.end.x-0.5 and se.z >= bounds.end.y-0.5,"Overview hides part of the map behind the panels: %s %s" % [nw,se]): return
	# The panels growing refits the overview.
	var before: float = rig._zoom_target
	rig.screen_left_inset = LEFT+200
	if not check(rig._zoom_target > before,"Overview not refitted when a dock grew"): return
	print("CAMERA_SIDE_INSET_TEST_PASSED")
	quit(0)
