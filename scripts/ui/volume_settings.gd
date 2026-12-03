extends VBoxContainer
## The volume sliders (docs/SETTINGS.md, Audio), saved as scenes/ui/volume_settings.tscn and placed in the main menu
## and the pause menu: Master, Music (the faction themes) and Voice (the narrator), 0-100% in steps of 5. A change is
## heard at once and kept for next time (GameSettings). Without the GameSettings autoload they are hidden.
const ROWS: Array[String] = ["Master","Music","Voice"]
@onready var settings = get_node_or_null("/root/GameSettings")
func _ready() -> void:
	visible = settings != null
	for bus in ROWS: slider(bus).value_changed.connect(_on_volume.bind(bus))
	refresh()
func slider(bus: String) -> HSlider:
	return get_node("%sRow/%s" % [bus,bus])
## Shows the volumes as they are set.
func refresh() -> void:
	if settings == null: return
	for bus in ROWS:
		slider(bus).set_value_no_signal(settings.volume(bus))
		_show(bus)
func _on_volume(value: float, bus: String) -> void:
	if settings != null: settings.set_volume(bus,value)
	_show(bus)
func _show(bus: String) -> void:
	var level: int = settings.volume(bus) if settings != null else roundi(slider(bus).value)
	(get_node("%sRow/%sValue" % [bus,bus]) as Label).text = "%d%%" % level if level > 0 else "Off"
