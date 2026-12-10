extends SceneTree
# Saves the camera keys to the Input Map; the only place they are set. Focus HQ is Space, which the camera
# reads before the HUD so a focused button never takes it. There is no rotate key: Q and E are command keys.
# The camera locations are F5 to F8 (Ctrl saves), as in StarCraft II, and Page Up and Page Down zoom as the wheel does.
func _initialize() -> void:
	var keys := {"camera_pan_left": KEY_LEFT, "camera_pan_right": KEY_RIGHT, "camera_pan_forward": KEY_UP, "camera_pan_back": KEY_DOWN, "camera_fast_pan": KEY_SHIFT, "camera_overview": KEY_O, "camera_focus_hq": KEY_SPACE, "camera_focus_selection": KEY_HOME,
		"camera_location_1": KEY_F5, "camera_location_2": KEY_F6, "camera_location_3": KEY_F7, "camera_location_4": KEY_F8}
	for action in keys:
		var event := InputEventKey.new()
		event.physical_keycode = keys[action]
		ProjectSettings.set_setting("input/" + action, {"deadzone": 0.2, "events": [event]})
	for action in ["camera_zoom_in", "camera_zoom_out"]:
		var event := InputEventMouseButton.new()
		event.button_index = MOUSE_BUTTON_WHEEL_UP if action == "camera_zoom_in" else MOUSE_BUTTON_WHEEL_DOWN
		var key := InputEventKey.new()
		key.physical_keycode = KEY_PAGEUP if action == "camera_zoom_in" else KEY_PAGEDOWN
		ProjectSettings.set_setting("input/" + action, {"deadzone": 0.2, "events": [event, key]})
	assert(ProjectSettings.save() == OK)
	print("Camera Input Map saved")
	quit(0)
