extends PanelContainer
## The Gameplay preferences panel (docs/SETTINGS.md, Gameplay), saved as scenes/ui/preferences_panel.tscn and placed in
## the main menu and the pause menu. Each control sets one GameSettings preference, kept at once; a match started from
## the menu takes them as it loads, and a change made in its pause menu at once. Done or Esc closes it.
signal closed
## Each toggle's node and the preference it sets: on or off.
const TOGGLES := {"EdgeScroll": "edge_scroll", "ConfineCursor": "confine_cursor", "ZoomToCursor": "zoom_to_cursor", "SaveReplays": "save_replays"}
## Each list's node, its preference, and the level each of its items sets, in order.
const LISTS := {
	"HealthBars": ["health_bars", ["damaged","always"]],
	"TooltipDelay": ["tooltip_delay", ["normal","short","long","off"]],
}
## The scroll speed slider's steps, slowest first: per cent.
const SPEEDS: Array[String] = ["50","75","100","125","150","200"]
@onready var settings = get_node_or_null("/root/GameSettings")

func _ready() -> void:
	for node in TOGGLES: get_node("%"+node).toggled.connect(_on_toggle.bind(TOGGLES[node]))
	for node in LISTS: get_node("%"+node).item_selected.connect(_on_list.bind(node))
	%ScrollSpeed.max_value = SPEEDS.size()-1
	%ScrollSpeed.step = 1
	%ScrollSpeed.value_changed.connect(_on_speed)
	%Reset.pressed.connect(reset)
	%Close.pressed.connect(close)
	refresh()

func open() -> void:
	refresh()
	%Status.text = status_text()
	visible = true
	%Close.grab_focus()

func close() -> void:
	if not visible: return
	visible = false
	closed.emit()

## Shows every preference as GameSettings has it.
func refresh() -> void:
	if settings == null: return
	for node in TOGGLES: get_node("%"+node).set_pressed_no_signal(settings.preference(TOGGLES[node]) == "on")
	for node in LISTS: get_node("%"+node).select(maxi(0,LISTS[node][1].find(settings.preference(LISTS[node][0]))))
	var speed: String = settings.preference("scroll_speed")
	%ScrollSpeed.set_value_no_signal(maxi(0,SPEEDS.find(speed)))
	%ScrollValue.text = speed+"%"
	%Reset.disabled = settings.preferences.is_empty()

func status_text() -> String:
	if settings == null or settings.preferences.is_empty(): return "Every preference is on its default."
	var count: int = settings.preferences.size()
	return "%d %s changed from the defaults." % [count,"preference" if count == 1 else "preferences"]

func _on_toggle(on: bool, key: String) -> void:
	change(key,"on" if on else "off")

func _on_list(index: int, node: String) -> void:
	change(LISTS[node][0],LISTS[node][1][index])

func _on_speed(value: float) -> void:
	change("scroll_speed",SPEEDS[clampi(roundi(value),0,SPEEDS.size()-1)])

func change(key: String, level: String) -> void:
	if settings == null: return
	settings.set_preference(key,level)
	refresh()
	%Status.text = status_text()

func reset() -> void:
	if settings == null: return
	settings.reset_preferences()
	refresh()
	%Status.text = "Every preference is back on its default."

func _input(event: InputEvent) -> void:
	if not visible or not event is InputEventKey or not event.pressed or event.echo: return
	if event.keycode == KEY_ESCAPE:
		close()
		get_viewport().set_input_as_handled()
