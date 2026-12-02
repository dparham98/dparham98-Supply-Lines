extends Control
## A row of small pills drawn by this one saved node (docs/HUD_READOUTS.md): each is a picture, a short text and a
## coloured edge, and optionally a small badge after the text (`badge`, a texture drawn in `badge_tint`). The HUD fills
## it with `show_pills` (each pill a Dictionary: picture, text, edge, tip, and badge); a click sends
## `pill_pressed` with the pill's index and whether it was a double click, and the hint over a pill is its `tip`.
## Used for your hubs at the top left and for a group's unit types over its portraits: their number changes, the
## nodes don't.
signal pill_pressed(index: int, double: bool)
const HEIGHT := 24.0
const PICTURE := 20.0
const BADGE := 14.0
const PAD := 3.0
const GAP := 4.0
const FONT_SIZE := 12
const TEXT := Color(0.96,0.94,0.83)
const FILL := Color(0.055,0.09,0.114,0.88)
## The widest the row may grow; pills that don't fit aren't shown. 0 for no limit.
@export var max_width := 0.0
var pills: Array = []
var _rects: Array[Rect2] = []
var _key := ""
## Shows `new_pills`, laying the row out and redrawing only when they change.
func show_pills(new_pills: Array) -> void:
	var key := ""
	for pill in new_pills: key += "%s|%s|%s|%s|%s;" % [pill.text,pill.edge,pill.picture.resource_path if pill.picture != null else "",pill.tip,pill.get("badge") != null]
	if key == _key: return
	_key = key
	pills = new_pills
	_layout()
	update_minimum_size()
	queue_redraw()
## How wide a pill is: its picture, then its text, then its badge.
func pill_width(pill: Dictionary) -> float:
	var font := get_theme_default_font()
	return PAD*3+PICTURE+font.get_string_size(pill.text,HORIZONTAL_ALIGNMENT_LEFT,-1,FONT_SIZE).x+PAD+(BADGE+PAD if pill.get("badge") != null else 0.0)
func _layout() -> void:
	_rects.clear()
	var x := 0.0
	for pill in pills:
		var width := pill_width(pill)
		if max_width > 0 and x+width > max_width: break
		_rects.append(Rect2(x,0,width,HEIGHT))
		x += width+GAP
func _get_minimum_size() -> Vector2:
	return Vector2(_rects[-1].end.x if not _rects.is_empty() else 0.0,HEIGHT if not _rects.is_empty() else 0.0)
func _draw() -> void:
	var font := get_theme_default_font()
	for i in _rects.size():
		var rect := _rects[i]
		var pill: Dictionary = pills[i]
		draw_rect(rect,FILL)
		draw_rect(rect.grow(-0.75),pill.edge,false,1.5)
		if pill.picture != null: draw_texture_rect(pill.picture,Rect2(rect.position.x+PAD,rect.position.y+(HEIGHT-PICTURE)/2,PICTURE,PICTURE),false)
		draw_string(font,Vector2(rect.position.x+PAD*2+PICTURE,rect.position.y+HEIGHT/2+FONT_SIZE*0.36),pill.text,HORIZONTAL_ALIGNMENT_LEFT,-1,FONT_SIZE,TEXT)
		if pill.get("badge") != null: draw_texture_rect(pill.badge,Rect2(rect.end.x-PAD*2-BADGE,rect.position.y+(HEIGHT-BADGE)/2,BADGE,BADGE),false,pill.get("badge_tint",Color.WHITE))
## The pill under `point` (in this control's own coordinates), or -1.
func pill_at(point: Vector2) -> int:
	for i in _rects.size():
		if _rects[i].has_point(point): return i
	return -1
func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		var at := pill_at(event.position)
		var tip: String = pills[at].tip if at >= 0 else ""
		if tooltip_text != tip: tooltip_text = tip
	elif event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and event.pressed:
		var at := pill_at(event.position)
		if at < 0: return
		accept_event()
		pill_pressed.emit(at,event.double_click)
