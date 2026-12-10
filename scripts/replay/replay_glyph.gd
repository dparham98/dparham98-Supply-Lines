@tool
extends Control
## A playback symbol drawn on a replay control button (docs/REPLAYS.md): play, pause, skip back or forward, back to the
## start, slower or faster. It takes the button's font colour, so it brightens on hover like the button's text.
@export_enum("play","pause","back","forward","restart","slower","faster") var glyph := "play":
	set(value):
		glyph = value
		queue_redraw()

func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	var button := get_parent() as Button
	if button != null:
		button.mouse_entered.connect(queue_redraw)
		button.mouse_exited.connect(queue_redraw)
		button.button_down.connect(queue_redraw)
		button.button_up.connect(queue_redraw)

func _colour() -> Color:
	var button := get_parent() as Button
	if button == null: return Color(0.85,0.82,0.72)
	if button.disabled: return button.get_theme_color(&"font_disabled_color")
	if button.is_hovered(): return button.get_theme_color(&"font_hover_color")
	return button.get_theme_color(&"font_color")

func _draw() -> void:
	var c := size*0.5
	var r := minf(size.x,size.y)*0.26
	var colour := _colour()
	match glyph:
		"play": _triangle(c+Vector2(r*0.15,0),r,1.0,colour)
		"pause":
			draw_rect(Rect2(c+Vector2(-r*0.75,-r),Vector2(r*0.5,r*2.0)),colour)
			draw_rect(Rect2(c+Vector2(r*0.25,-r),Vector2(r*0.5,r*2.0)),colour)
		"back":
			_triangle(c+Vector2(-r*0.45,0),r*0.8,-1.0,colour)
			_triangle(c+Vector2(r*0.45,0),r*0.8,-1.0,colour)
		"forward":
			_triangle(c+Vector2(-r*0.45,0),r*0.8,1.0,colour)
			_triangle(c+Vector2(r*0.45,0),r*0.8,1.0,colour)
		"restart":
			draw_rect(Rect2(c+Vector2(-r*1.0,-r),Vector2(r*0.3,r*2.0)),colour)
			_triangle(c+Vector2(r*0.2,0),r,-1.0,colour)
		"slower": draw_rect(Rect2(c+Vector2(-r,-r*0.17),Vector2(r*2.0,r*0.34)),colour)
		"faster":
			draw_rect(Rect2(c+Vector2(-r,-r*0.17),Vector2(r*2.0,r*0.34)),colour)
			draw_rect(Rect2(c+Vector2(-r*0.17,-r),Vector2(r*0.34,r*2.0)),colour)

## A triangle pointing right (`facing` 1) or left (-1), `r` from its middle to its tip.
func _triangle(middle: Vector2, r: float, facing: float, colour: Color) -> void:
	var tip := middle+Vector2(r*facing,0)
	var back := middle-Vector2(r*0.8*facing,0)
	draw_colored_polygon(PackedVector2Array([tip,back+Vector2(0,-r),back+Vector2(0,r)]),colour)
