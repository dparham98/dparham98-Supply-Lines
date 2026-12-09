extends PanelContainer
## The Hotkeys panel (docs/CUSTOM_HOTKEYS.md), saved as scenes/ui/hotkey_settings.tscn by
## scripts/tools/build_hotkey_settings.gd from HotkeyList, and placed in the main menu and the pause menu. Each row is
## an action and the key it is on. Click a key, then press the new one: GameSettings keeps it at once and sets it in
## the Input Map, so every tile and control with that action follows. Esc stops listening; right-click a key to put
## its default back. Without the GameSettings autoload the keys can't be changed, and the menus hide their button.
signal closed
const HotkeyList = preload("res://scripts/ui/hotkey_list.gd")
## A key the player has rebound shows in this colour.
const CHANGED := Color(0.95,0.7,0.3,1)
@onready var settings = get_node_or_null("/root/GameSettings")
## The action waiting for its new key, or empty.
var listening := &""
## Action → its row's key button.
var buttons := {}
## Action → its name in the panel.
var names := HotkeyList.names()
## The action whose listening a click has just stopped, so the same click doesn't start it again.
var _stopped := &""

func _ready() -> void:
	for action in names:
		var button: Button = %Columns.find_child(action,true,false).get_node("Key")
		buttons[action] = button
		button.pressed.connect(_on_key_pressed.bind(action))
		button.gui_input.connect(_on_key_gui.bind(action))
	%Reset.pressed.connect(reset_all)
	%Close.pressed.connect(close)
	if settings != null: settings.hotkeys_changed.connect(refresh)
	refresh()

func open() -> void:
	listening = &""
	refresh()
	%Status.text = changed_text()
	visible = true
	%Close.grab_focus()

func close() -> void:
	if not visible: return
	listening = &""
	visible = false
	closed.emit()

## Shows each action's key: the player's in amber, with its default in the tooltip.
func refresh() -> void:
	if settings == null: return
	for action in buttons:
		var button: Button = buttons[action]
		var key: int = settings.hotkey(action)
		button.text = "Press a key…" if action == listening else settings.key_name(key)
		var changed: bool = settings.hotkeys.has(action)
		if changed: button.add_theme_color_override("font_color",CHANGED)
		else: button.remove_theme_color_override("font_color")
		button.tooltip_text = "Click, then press the new key for %s." % names[action]+("\nRight-click puts back its default, %s." % settings.key_name(settings.default_key(action)) if changed else "")
	%Reset.disabled = settings.hotkeys.is_empty()

func changed_text() -> String:
	if settings == null or settings.hotkeys.is_empty(): return "Every key is on its default."
	return "%d %s changed from the defaults." % [settings.hotkeys.size(),"key" if settings.hotkeys.size() == 1 else "keys"]

## Starts listening for `action`'s new key.
func listen(action: StringName) -> void:
	listening = action
	refresh()
	%Status.text = "Press the new key for %s. Esc stops." % names[action]

func _on_key_pressed(action: StringName) -> void:
	if action == _stopped: return
	listen(action)

## Right-click puts the default back.
func _on_key_gui(event: InputEvent, action: StringName) -> void:
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_RIGHT and settings != null:
		listening = &""
		if settings.reset_hotkey(action): %Status.text = "%s is back on %s." % [names[action],settings.key_name(settings.hotkey(action))]
		refresh()
		accept_event()

## Puts every key back on its default.
func reset_all() -> void:
	if settings == null: return
	listening = &""
	settings.reset_hotkeys()
	refresh()
	%Status.text = "Every key is back on its default."

## Sets the key being listened for to `key` (a physical keycode). A key the game keeps for itself is refused, and the
## panel goes on listening.
func choose(key: int) -> void:
	var action := listening
	if HotkeyList.RESERVED.has(key):
		%Status.text = "%s %s: choose another key for %s." % [settings.key_name(key),HotkeyList.RESERVED[key],names[action]]
		return
	listening = &""
	settings.set_hotkey(action,key)
	refresh()
	%Status.text = "%s is on %s." % [names[action],settings.key_name(key)]+sharing(action,key)

## The other actions on `key`, if any.
func sharing(action: StringName, key: int) -> String:
	var others: Array[String] = []
	for other in names:
		if other != action and settings.hotkey(other) == key: others.append(names[other])
	if others.is_empty(): return ""
	return " So are %s: fine on different cards. Two tiles shown together with one key get red badges, and the key presses only one." % ", ".join(others)

## While listening, the next key is the new one and nothing else hears it; Esc or a click elsewhere stops (the wheel
## only scrolls). Otherwise Esc closes the panel.
func _input(event: InputEvent) -> void:
	if not visible: return
	if listening != &"" and event is InputEventMouseButton and event.pressed and event.button_index in [MOUSE_BUTTON_LEFT,MOUSE_BUTTON_RIGHT,MOUSE_BUTTON_MIDDLE]:
		_stopped = listening
		listening = &""
		refresh()
		%Status.text = changed_text()
		(func(): _stopped = &"").call_deferred()
		return
	if not event is InputEventKey or not event.pressed or event.echo: return
	if listening != &"":
		if event.keycode == KEY_ESCAPE:
			listening = &""
			refresh()
			%Status.text = changed_text()
		else: choose(event.physical_keycode if event.physical_keycode != KEY_NONE else event.keycode)
		get_viewport().set_input_as_handled()
	elif event.keycode == KEY_ESCAPE:
		close()
		get_viewport().set_input_as_handled()
