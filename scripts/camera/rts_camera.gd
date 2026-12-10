@tool
extends Node3D
## Root = ground focus; YawPivot = orbit; PitchPivot = tilt; Camera = projection.
enum StartupFocus { AUTHORED_POSITION, HEADQUARTERS, WHOLE_MAP }
@export_category("Starting View")
@export var startup_focus: StartupFocus = StartupFocus.HEADQUARTERS
@export_range(20, 300, 1) var default_zoom: float = 95.0
@export_range(30, 75, 1) var pitch_degrees: float = 50.0
@export_range(-180, 180, 1) var yaw_degrees: float = 0.0
@export_range(40, 300, 1) var minimum_camera_distance: float = 110.0
@export_category("Movement")
@export_range(5, 150, 1) var pan_speed: float = 65.0
@export_range(1, 5, 0.1) var fast_pan_multiplier: float = 2.5
@export_range(1, 30, 0.5) var pan_response: float = 12.0
@export_range(1, 30, 0.5) var movement_smoothing: float = 12.0
@export var edge_pan_enabled: bool = true
## The cursor pans only inside this thin strip at the window's edge, over the world and the HUD alike.
@export_range(1, 32, 1) var edge_margin: float = 3.0
## Holds the cursor inside the window while it has focus, so it stops at the edge instead of leaving.
@export var confine_cursor: bool = true
@export_category("Zoom And Orbit")
@export_range(5, 80, 1) var min_zoom: float = 20.0
@export_range(100, 900, 1) var max_zoom: float = 480.0
@export_range(1.02, 1.4, 0.01) var wheel_zoom_factor: float = 1.15
@export_range(1, 30, 0.5) var zoom_smoothing: float = 14.0
@export var zoom_to_cursor: bool = true
@export_range(15, 180, 1) var rotation_speed_degrees: float = 75.0
@export_range(1, 30, 0.5) var rotation_smoothing: float = 14.0
@export_category("Map And Overview")
@export var map_bounds := Rect2(-250, -250, 500, 500)
@export var constrain_view_to_map: bool = true
## Pixels at the bottom of the window covered by the HUD. The map's edge may scroll up to the top
## of this strip instead of stopping behind it. The skirmish HUD sets it to its panel's height.
@export_range(0, 600, 1) var screen_bottom_inset: float = 0.0:
	set(value):
		screen_bottom_inset = value
		# The HUD reports its height as it is laid out, after the start-up focus: that focus is redone for it, so
		# the headquarters starts in the middle of the uncovered view, until the view is moved off it.
		if _starting_on_hq and value > 0:
			if _focus_target.is_equal_approx(_hq_focus): focus_hq()
			else: _starting_on_hq = false
		_refit_overview()
## Pixels at the window's left, top and right covered by panels round the view: the map editor's docks, menus and
## toolbar. As with the HUD's strip, the map's edges may come up to them instead of stopping behind them.
@export_range(0, 1200, 1) var screen_left_inset: float = 0.0:
	set(value):
		screen_left_inset = value
		_refit_overview()
@export_range(0, 600, 1) var screen_top_inset: float = 0.0:
	set(value):
		screen_top_inset = value
		_refit_overview()
@export_range(0, 1200, 1) var screen_right_inset: float = 0.0:
	set(value):
		screen_right_inset = value
		_refit_overview()
## Set from start-up while the view is still on the headquarters, so it follows the HUD's height.
var _starting_on_hq := false
var _hq_focus := Vector3.INF
@export_range(40, 80, 1) var overview_pitch_degrees: float = 60.0
@export_range(0, 0.3, 0.01) var overview_padding: float = 0.08
@export_category("Editor Preview")
@export_range(20, 600, 1) var preview_zoom: float = 140.0
@onready var yaw_pivot: Node3D = $YawPivot
@onready var pitch_pivot: Node3D = $YawPivot/PitchPivot
@onready var camera: Camera3D = $YawPivot/PitchPivot/Camera
var overview := false
var _focus_target := Vector3.ZERO
var _zoom_target := 95.0
var _yaw := 0.0
var _yaw_target := 0.0
var _pitch := 50.0
var _pitch_target := 50.0
var _pan_velocity := Vector3.ZERO
var _return_view: Dictionary = {}
var _dragging := false
var _drag_anchor := Vector3.ZERO
var _zoom_anchor_active := false
var _zoom_anchor_world := Vector3.ZERO
var _zoom_anchor_screen := Vector2.ZERO
var _editor_signature := Vector4(-1, -1, -1, -1)
## True after the pointer left the window, where it must not keep panning from its last position.
var _pointer_outside := false
var _cursor_confined := false
## Saved views, as in StarCraft II (docs/CAMERA_RIG.md): the camera location keys (F5 to F8 by default) jump to one,
## and with Ctrl held save the view there. Number → the view as `current_view()` gives it.
const LOCATION_ACTIONS: Array[StringName] = [&"camera_location_1",&"camera_location_2",&"camera_location_3",&"camera_location_4"]
var locations := {}
## Sent when a location is saved, and when the view jumps to one (`saved` false).
signal location_used(number: int, saved: bool)

func _ready() -> void:
	if Engine.is_editor_hint():
		_apply_editor_preview()
		return
	set_view(global_position, default_zoom, yaw_degrees, pitch_degrees)
	update_cursor_confinement()
	get_viewport().size_changed.connect(_on_viewport_resized)
	if startup_focus == StartupFocus.HEADQUARTERS:
		_starting_on_hq = true
		call_deferred("focus_hq")
	elif startup_focus == StartupFocus.WHOLE_MAP: call_deferred("show_overview")

func _exit_tree() -> void:
	if _cursor_confined: Input.mouse_mode = Input.MOUSE_MODE_VISIBLE

## Only in a real run. Test scripts add scenes to the tree without making them the current scene.
func wants_cursor_confined() -> bool:
	return confine_cursor and edge_pan_enabled and get_tree().current_scene != null

## Holds the cursor in the window, or lets it go, as Confine Cursor and edge panning now want: at start, and when the
## player changes them (GameSettings preferences, docs/SETTINGS.md).
func update_cursor_confinement() -> void:
	if not is_inside_tree(): return
	if wants_cursor_confined() and not _cursor_confined:
		Input.mouse_mode = Input.MOUSE_MODE_CONFINED
		_cursor_confined = true
	elif not wants_cursor_confined() and _cursor_confined:
		if Input.mouse_mode == Input.MOUSE_MODE_CONFINED: Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		_cursor_confined = false

func _process(delta: float) -> void:
	if Engine.is_editor_hint():
		_apply_editor_preview()
		return
	# Camera speed ignores playtest game speed.
	if Engine.time_scale > 0: delta /= Engine.time_scale
	if get_window().has_focus():
		var pan := Input.get_vector("camera_pan_left", "camera_pan_right", "camera_pan_forward", "camera_pan_back")
		var keyboard_panning := pan != Vector2.ZERO
		# Keyboard takes precedence so touching an edge never doubles its speed.
		if not keyboard_panning and edge_pan_enabled and not _dragging: pan = pointer_edge_pan()
		if _dragging: pan = Vector2.ZERO
		apply_navigation(pan.limit_length(), 0.0, Input.is_action_pressed("camera_fast_pan"), delta)
	else:
		cancel_pointer_navigation()
		_pan_velocity = Vector3.ZERO
	advance_camera(delta)

func _input(event: InputEvent) -> void:
	if Engine.is_editor_hint(): return
	# Focus HQ is Space, which a focused HUD button would also take as a press, so it is read first. A text
	# field, dropdown or open popup or dialog keeps Space for itself.
	if event.is_action_pressed("camera_focus_hq") and not event.is_echo() and not gui_wants_space():
		focus_hq()
		get_viewport().set_input_as_handled()
		return
	# Finish a gesture we already own even if the pointer moves over a UI panel.
	if not _dragging: return
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_MIDDLE and not event.pressed:
		cancel_pointer_navigation()
		get_viewport().set_input_as_handled()
	elif event is InputEventMouseMotion:
		if Input.is_mouse_button_pressed(MOUSE_BUTTON_MIDDLE): drag_to(event.position)
		else: cancel_pointer_navigation()
		get_viewport().set_input_as_handled()

## Whether a GUI control should get Space instead of Focus HQ: a focused text field or dropdown, or an
## open popup or dialog.
func gui_wants_space() -> bool:
	var focused := get_viewport().gui_get_focus_owner()
	if focused is LineEdit or focused is TextEdit or focused is OptionButton or focused is MenuButton: return true
	for window in get_viewport().get_embedded_subwindows():
		if window.visible: return true
	return false
func _unhandled_input(event: InputEvent) -> void:
	if Engine.is_editor_hint(): return
	if event is InputEventKey and event.echo: return
	if event is InputEventKey and event.pressed:
		for number in range(LOCATION_ACTIONS.size()):
			if not event.is_action_pressed(LOCATION_ACTIONS[number]): continue
			if event.ctrl_pressed: save_location(number+1)
			else: jump_to_location(number+1)
			get_viewport().set_input_as_handled()
			return
	if event.is_action_pressed("camera_overview"):
		if overview: return_from_overview()
		else: show_overview()
	elif event.is_action_pressed("camera_focus_selection"): focus_selection()
	elif event.is_action_pressed("camera_zoom_in") or event.is_action_pressed("camera_zoom_out"):
		var ticks := maxf(0.1, event.factor) if event is InputEventMouseButton else 1.0
		zoom_at_screen_position(get_viewport().get_mouse_position(), ticks if event.is_action_pressed("camera_zoom_in") else -ticks)
	elif event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_MIDDLE:
		if event.pressed: begin_drag(event.position)
		else: cancel_pointer_navigation()
	elif event is InputEventMouseMotion and _dragging:
		if not Input.is_mouse_button_pressed(MOUSE_BUTTON_MIDDLE): cancel_pointer_navigation()
		else: drag_to(event.position)
	else: return
	get_viewport().set_input_as_handled()

func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_WINDOW_FOCUS_OUT: cancel_pointer_navigation()
	elif what == NOTIFICATION_WM_MOUSE_EXIT: _pointer_outside = true
	elif what == NOTIFICATION_WM_MOUSE_ENTER: _pointer_outside = false

## The edge pan for the live pointer. Only the strip at the window's edge counts, and a pointer outside the window pans nothing.
func pointer_edge_pan() -> Vector2:
	if _pointer_outside: return Vector2.ZERO
	return edge_pan_vector(get_viewport().get_mouse_position(), get_viewport().get_visible_rect().size)

## Pan direction for a pointer position: the sides whose strip it is in, eight directions in all.
func edge_pan_vector(mouse: Vector2, viewport_size: Vector2) -> Vector2:
	if viewport_size.x <= 0 or viewport_size.y <= 0: return Vector2.ZERO
	var direction := Vector2.ZERO
	if mouse.x < edge_margin: direction.x = -1
	elif mouse.x > viewport_size.x - edge_margin: direction.x = 1
	if mouse.y < edge_margin: direction.y = -1
	elif mouse.y > viewport_size.y - edge_margin: direction.y = 1
	return direction.normalized()

func apply_navigation(pan: Vector2, rotation: float, fast: bool, delta: float) -> void:
	if overview and (pan != Vector2.ZERO or rotation != 0):
		overview = false
		# A map-sized footprint cannot pan; return to navigation scale first.
		_zoom_target = clampf(default_zoom, min_zoom, max_zoom)
		_pitch_target = pitch_degrees
	if pan != Vector2.ZERO or rotation != 0: _zoom_anchor_active = false
	var basis_ := Basis(Vector3.UP, _yaw)
	var speed := pan_speed * clampf(camera.size / default_zoom, 0.25, 5.0)
	if fast: speed *= fast_pan_multiplier
	var desired := (basis_.x * pan.x + basis_.z * pan.y) * speed
	var response := maxf(pan_response, 0.01)
	var decay := exp(-response * delta)
	# Exact integration of the acceleration response keeps pan distance frame-rate independent.
	_focus_target += desired * delta + (_pan_velocity - desired) * (1 - decay) / response
	_pan_velocity = desired + (_pan_velocity - desired) * decay
	_focus_target.y = 0
	_yaw_target = wrapf(_yaw_target + rotation * deg_to_rad(rotation_speed_degrees) * delta, -PI, PI)

func set_view(focus: Vector3, zoom: float, yaw: float, pitch: float) -> void:
	overview = false
	_focus_target = Vector3(focus.x, 0, focus.z)
	_zoom_target = clampf(zoom, min_zoom, max_zoom)
	_yaw = deg_to_rad(yaw)
	_yaw_target = _yaw
	_pitch = clampf(pitch, 30, 80)
	_pitch_target = _pitch
	_pan_velocity = Vector3.ZERO
	cancel_pointer_navigation()
	global_position = _focus_target
	camera.size = _zoom_target
	_apply_pose()
	_focus_target = _clamp_focus(_focus_target, camera.size, _yaw, _pitch)
	global_position = _focus_target

func advance_camera(delta: float) -> void:
	_yaw = lerp_angle(_yaw, _yaw_target, 1 - exp(-rotation_smoothing * delta))
	_pitch = lerpf(_pitch, _pitch_target, 1 - exp(-rotation_smoothing * delta))
	camera.size = lerpf(camera.size, _zoom_target, 1 - exp(-zoom_smoothing * delta))
	_apply_pose()
	if _zoom_anchor_active:
		var after = ground_point(_zoom_anchor_screen)
		if after != null:
			var correction: Vector3 = _zoom_anchor_world - after
			global_position += correction
			_focus_target += correction
		if absf(camera.size - _zoom_target) < 0.01: _zoom_anchor_active = false
	_focus_target = _clamp_focus(_focus_target, _zoom_target, _yaw_target, _pitch_target)
	global_position = global_position.lerp(_focus_target, 1 - exp(-movement_smoothing * delta))
	global_position = _clamp_focus(global_position, camera.size, _yaw, _pitch)
	_apply_pose()

func _apply_pose() -> void:
	yaw_pivot.rotation = Vector3(0, _yaw, 0)
	pitch_pivot.rotation = Vector3(-deg_to_rad(_pitch), 0, 0)
	var angle := deg_to_rad(_pitch)
	# Keep the entire orthographic near plane above terrain, including at overview zoom.
	var distance := maxf(minimum_camera_distance, (camera.size * 0.5 * cos(angle) + 30) / sin(angle))
	camera.position = Vector3(0, 0, distance)
	camera.rotation = Vector3.ZERO
	camera.force_update_transform()

func _aspect() -> float:
	var viewport_size := get_viewport().get_visible_rect().size
	return viewport_size.x / maxf(1, viewport_size.y)

## The part of the window that nothing covers (the HUD's strip, the editor's panels), in shares of its width and
## height, from its top left.
func _uncovered() -> Rect2:
	var window := get_viewport().get_visible_rect().size
	var width := maxf(1, window.x)
	var height := maxf(1, window.y)
	var part := Rect2(screen_left_inset / width, screen_top_inset / height, 0, 0)
	part.size = Vector2(clampf(1.0 - part.position.x - screen_right_inset / width, 0.2, 1.0), clampf(1.0 - part.position.y - screen_bottom_inset / height, 0.2, 1.0))
	part.position = part.position.min(Vector2.ONE - part.size)
	return part

## The share of the window's height that is not covered.
func _visible_fraction() -> float:
	return _uncovered().size.y

## From the focus to the middle of the uncovered part of the view, on the ground. The HUD covers the bottom of the
## window, so that middle sits ahead of the focus, toward the top of the screen; the editor's docks move it sideways.
func _uncovered_shift(zoom: float, yaw: float, pitch: float) -> Vector3:
	var middle := _uncovered().get_center()
	var ahead := Vector3(-sin(yaw), 0, -cos(yaw)) * zoom * 0.5 / sin(deg_to_rad(pitch)) * (1.0 - 2.0 * middle.y)
	var aside := Vector3(cos(yaw), 0, -sin(yaw)) * zoom * 0.5 * _aspect() * (2.0 * middle.x - 1.0)
	return ahead + aside

## Keeps the uncovered part of the view inside the map.
func _clamp_focus(focus: Vector3, zoom: float, yaw: float, pitch: float) -> Vector3:
	if not constrain_view_to_map: return Vector3(focus.x, 0, focus.z)
	var part := _uncovered()
	var half_width := zoom * 0.5 * _aspect() * part.size.x
	var half_depth := zoom * 0.5 / sin(deg_to_rad(pitch)) * part.size.y
	var ahead := _uncovered_shift(zoom, yaw, pitch)
	var visible := focus + ahead
	var x := absf(cos(yaw)) * half_width + absf(sin(yaw)) * half_depth
	var z := absf(sin(yaw)) * half_width + absf(cos(yaw)) * half_depth
	var center := map_bounds.get_center()
	visible = Vector3(center.x if x * 2 >= map_bounds.size.x else clampf(visible.x, map_bounds.position.x + x, map_bounds.end.x - x), 0, center.y if z * 2 >= map_bounds.size.y else clampf(visible.z, map_bounds.position.y + z, map_bounds.end.y - z))
	return visible - ahead

func ground_point(screen_position: Vector2) -> Variant:
	return Plane(Vector3.UP, 0).intersects_ray(camera.project_ray_origin(screen_position), camera.project_ray_normal(screen_position))

func zoom_at_screen_position(screen_position: Vector2, ticks: float) -> void:
	overview = false
	_pan_velocity = Vector3.ZERO
	_focus_target = global_position
	var anchor = ground_point(screen_position)
	_zoom_anchor_active = zoom_to_cursor and anchor != null
	if _zoom_anchor_active:
		_zoom_anchor_screen = screen_position
		_zoom_anchor_world = anchor
	_zoom_target = clampf(_zoom_target / pow(wheel_zoom_factor, ticks), min_zoom, max_zoom)

func begin_drag(screen_position: Vector2) -> void:
	var anchor = ground_point(screen_position)
	if anchor == null: return
	overview = false
	_dragging = true
	_drag_anchor = anchor
	_zoom_anchor_active = false
	_pan_velocity = Vector3.ZERO
	_focus_target = global_position

func drag_to(screen_position: Vector2) -> void:
	if not _dragging: return
	var point = ground_point(screen_position)
	if point == null: return
	_focus_target = _clamp_focus(global_position + _drag_anchor - point, camera.size, _yaw, _pitch)
	global_position = _focus_target
	_apply_pose()

func cancel_pointer_navigation() -> void:
	_dragging = false
	_zoom_anchor_active = false

func focus_position(point: Vector3, zoom: float = -1) -> void:
	overview = false
	cancel_pointer_navigation()
	_pan_velocity = Vector3.ZERO
	_focus_target = Vector3(point.x, 0, point.z)
	if zoom > 0: _zoom_target = clampf(zoom, min_zoom, max_zoom)
	_pitch_target = pitch_degrees

## Starts on the player's own headquarters: the skirmish's `depot` (a Knights start's Keep), else the first of the
## player's in the group, else any. The group holds every side's, in scene order, and a Knights start's Keep is
## added after the other side's Depot.
func focus_hq() -> void:
	var game := get_tree().get_first_node_in_group("skirmish")
	var own = game.get("depot") if game != null else null
	var hq: Node3D = own if is_instance_valid(own) and own is Node3D else null
	if hq == null:
		for node in get_tree().get_nodes_in_group("headquarters"):
			if node.get("team") == "player": hq = node; break
	if hq == null: hq = get_tree().get_first_node_in_group("headquarters") as Node3D
	# Centred in the part of the window the HUD leaves uncovered, rather than at the window's middle near its top.
	focus_position((hq.global_position if hq else Vector3.ZERO)-uncovered_offset(default_zoom), default_zoom)
	_hq_focus = _focus_target
## How far from the focus, on the ground, the middle of the view the HUD (or the editor's panels) leaves uncovered
## lies at `zoom`.
func uncovered_offset(zoom: float) -> Vector3:
	return _uncovered_shift(zoom, _yaw_target, pitch_degrees)

func focus_selection() -> void:
	var targets: Array[Vector3] = []
	for unit in get_tree().get_nodes_in_group("units"):
		if unit.get("is_selected") == true and unit.get("team") == "player": targets.append(unit.global_position)
	if targets.is_empty(): return
	var center := Vector3.ZERO
	var minimum: Vector3 = targets[0]
	var maximum: Vector3 = targets[0]
	for point in targets: center += point
	center /= targets.size()
	for point in targets:
		minimum = minimum.min(point)
		maximum = maximum.max(point)
	var span := maximum - minimum
	var width := absf(cos(_yaw_target)) * span.x + absf(sin(_yaw_target)) * span.z
	var depth := absf(sin(_yaw_target)) * span.x + absf(cos(_yaw_target)) * span.z
	focus_position(center, maxf(default_zoom, maxf(width / _aspect(), depth * sin(deg_to_rad(pitch_degrees))) * 1.3))

## Saves the view as camera location `number` (1 to 4).
func save_location(number: int) -> void:
	locations[number] = current_view()
	location_used.emit(number,true)
	_tell("Camera location %d saved. %s jumps back to it." % [number,_location_key(number)])

## Moves the view to camera location `number`, smoothly. False when nothing is saved there.
func jump_to_location(number: int) -> bool:
	if not locations.has(number):
		_tell("No camera location %d yet: Ctrl+%s saves the view there." % [number,_location_key(number)])
		return false
	var view: Dictionary = locations[number]
	overview = false
	cancel_pointer_navigation()
	_pan_velocity = Vector3.ZERO
	_focus_target = view.focus
	_zoom_target = clampf(view.zoom, min_zoom, max_zoom)
	_yaw_target = deg_to_rad(view.yaw)
	_pitch_target = view.pitch
	location_used.emit(number,false)
	return true

func _location_key(number: int) -> String:
	for event in InputMap.action_get_events(LOCATION_ACTIONS[number-1]):
		if event is InputEventKey: return event.as_text_physical_keycode()
	return "its key"

## A line on the match's message bar, where there is one.
func _tell(text: String) -> void:
	var game := get_tree().get_first_node_in_group("skirmish")
	if game != null and game.has_method("notify"): game.notify(text)

## The view as set_view takes it: where the camera is headed, its zoom, and its yaw and pitch in degrees.
func current_view() -> Dictionary:
	return {"focus": _focus_target, "zoom": _zoom_target, "yaw": rad_to_deg(_yaw_target), "pitch": _pitch_target}
## The whole-map overview (Space), as set_view takes it. The loading screen shows it for a few frames behind the
## screen, so the first real zoom-out doesn't stall (docs/LOADING_SCREEN.md).
func overview_view() -> Dictionary:
	var center := map_bounds.get_center()
	return {"focus": Vector3(center.x, 0, center.y), "zoom": overview_zoom(), "yaw": 0.0, "pitch": overview_pitch_degrees}
func overview_zoom() -> float:
	var part := _uncovered()
	var vertical := map_bounds.size.y * sin(deg_to_rad(overview_pitch_degrees)) / part.size.y
	return maxf(vertical, map_bounds.size.x / (_aspect() * part.size.x)) * (1 + overview_padding)

# The overview fits the uncovered part of the window: when that changes, it is fitted again.
func _refit_overview() -> void:
	if overview and is_inside_tree(): _zoom_target = overview_zoom()

func show_overview() -> void:
	if not overview: _return_view = {"focus": _focus_target, "zoom": _zoom_target, "yaw": _yaw_target, "pitch": _pitch_target}
	overview = true
	cancel_pointer_navigation()
	_pan_velocity = Vector3.ZERO
	var center := map_bounds.get_center()
	_focus_target = Vector3(center.x, 0, center.y)
	_zoom_target = overview_zoom()
	_yaw_target = 0
	_pitch_target = overview_pitch_degrees

func return_from_overview() -> void:
	if not overview: return
	overview = false
	cancel_pointer_navigation()
	_pan_velocity = Vector3.ZERO
	if _return_view.is_empty():
		focus_hq()
		return
	_focus_target = _return_view["focus"]
	_zoom_target = _return_view["zoom"]
	_yaw_target = _return_view["yaw"]
	_pitch_target = _return_view["pitch"]

func _on_viewport_resized() -> void:
	cancel_pointer_navigation()
	if overview: _zoom_target = overview_zoom()

func _apply_editor_preview() -> void:
	if camera == null: return
	var signature := Vector4(preview_zoom, pitch_degrees, yaw_degrees, minimum_camera_distance)
	if signature == _editor_signature: return
	_editor_signature = signature
	_yaw = deg_to_rad(yaw_degrees)
	_pitch = pitch_degrees
	camera.size = preview_zoom
	_apply_pose()
