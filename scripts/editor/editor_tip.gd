extends PanelContainer
## The map editor's tooltips (docs/MAP_EDITOR.md). The project turns Godot's own tooltips off, so the editor draws
## its own: after the pointer rests on a control for a moment, the control's tooltip shows beside it, its first
## line as a title and the rest below.

## How long the pointer rests on a control before its tooltip shows, in seconds.
@export_range(0.0, 2.0, 0.05) var delay := 0.45
## The widest a tooltip grows before its text wraps, in pixels.
@export_range(120, 600, 10) var wrap_width := 300
@onready var title: Label = $Lines/Title
@onready var body: Label = $Lines/Body
var _over: Control
var _text := ""
var _rested := 0.0

func _ready() -> void:
	visible = false

func _process(delta: float) -> void:
	var viewport := get_viewport()
	var over := viewport.gui_get_hovered_control()
	var text := ""
	if over != null and Input.get_mouse_button_mask() == 0:
		text = over.get_tooltip(over.get_local_mouse_position())
		if text.is_empty() and over.mouse_filter == Control.MOUSE_FILTER_PASS:
			# Rows of a setting pass the pointer through to their parts: their tip covers them all.
			var parent := over.get_parent() as Control
			if parent != null: text = parent.get_tooltip(parent.get_local_mouse_position())
	if over != _over or text != _text:
		_over = over
		_text = text
		_rested = 0.0
		visible = false
	if text.is_empty(): return
	_rested += delta
	if _rested < delay: return
	if not visible: _show(text)
	_place(viewport.get_mouse_position(),viewport.get_visible_rect().size)

func _show(text: String) -> void:
	var lines := text.split("\n",true,1)
	title.text = lines[0]
	body.text = lines[1].strip_edges() if lines.size() > 1 else ""
	body.visible = not body.text.is_empty()
	var font := body.get_theme_font("font")
	var font_size := body.get_theme_font_size("font_size")
	var wide := body.visible and font.get_string_size(body.text,HORIZONTAL_ALIGNMENT_LEFT,-1,font_size).x > wrap_width
	body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART if wide else TextServer.AUTOWRAP_OFF
	body.custom_minimum_size.x = wrap_width if wide else 0.0
	visible = true
	reset_size()

# Beside the pointer, below and to the right, kept on the screen.
func _place(mouse: Vector2, screen: Vector2) -> void:
	var at := mouse+Vector2(16,22)
	if at.x+size.x > screen.x-4: at.x = mouse.x-size.x-10
	if at.y+size.y > screen.y-4: at.y = mouse.y-size.y-10
	global_position = at.max(Vector2(4,4))

## Hides the tooltip until the pointer rests again, as after a click.
func dismiss() -> void:
	visible = false
	_rested = -1e9 if not _text.is_empty() else 0.0
