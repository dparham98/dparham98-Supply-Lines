extends Control
## Several selected buildings of one type, a line each (docs/HUD_EXTRAS.md), drawn by this one saved node in the
## Context bay in place of the single building's queue:
## - the job at the head, with its progress along its foot (dimmed while it waits to be paid);
## - the time left, what it waits for, or "Idle";
## - a small picture for each job queued behind it, then dashed slots up to the queue's limit;
## - its marks (Stoked, 2x power and so on), as coloured words;
## - on the last line shown, "+2" at its end when more are selected than lines fit (`more`).
## The building shown on the rest of the card is edged gold. The HUD fills it with `show_rows` (each row a Dictionary:
## picture, progress, text, waiting, queued, limit, marks, shown, tip, and optionally more); a click sends
## `row_pressed` with the row's index and whether it was a double click, and the hint over a row is its `tip`.
signal row_pressed(index: int, double: bool)
const ROW := 24.0
const GAP := 3.0
const HEAD := 22.0
const MINI := 16.0
const MINI_GAP := 2.0
const TEXT_WIDTH := 58.0
const FONT_SIZE := 11
const FILL := Color(0.055,0.09,0.114,0.88)
const EDGE := Color(0.55,0.47,0.33)
const SHOWN_EDGE := Color(0.95,0.78,0.42)
const WAIT_EDGE := Color(1.0,0.45,0.2)
const PROGRESS := Color(0.498,0.827,0.902)
const EMPTY := Color(0.55,0.47,0.33,0.5)
const UNPAID := Color(1,1,1,0.5)
const TEXT := Color(0.96,0.94,0.83)
const DIM := Color(0.72,0.69,0.59)
## The most lines shown; the last ends in "+N" for the rest, and its hint says what they are doing.
@export var max_rows := 4
var rows: Array = []
var _key := ""
func show_rows(new_rows: Array) -> void:
	var key := ""
	for row in new_rows:
		key += "%s|%.3f|%s|%s|%d|%s|%s|%s|%d;" % [row.picture.resource_path if row.picture != null else "",row.progress,row.text,row.waiting,row.limit,row.shown,row.tip,row.marks,row.get("more",0)]
		for picture in row.queued: key += picture.resource_path if picture != null else "-"
	if key == _key: return
	var resized: bool = mini(new_rows.size(),max_rows) != mini(rows.size(),max_rows)
	_key = key
	rows = new_rows
	if resized: update_minimum_size()
	queue_redraw()
func _get_minimum_size() -> Vector2:
	var count := mini(rows.size(),max_rows)
	return Vector2(0,count*ROW+maxi(count-1,0)*GAP)
func row_rect(index: int) -> Rect2:
	return Rect2(0,index*(ROW+GAP),size.x,ROW)
func _draw() -> void:
	var font := get_theme_default_font()
	for i in mini(rows.size(),max_rows):
		var row: Dictionary = rows[i]
		var rect := row_rect(i)
		draw_rect(rect,FILL)
		draw_rect(rect.grow(-0.75),SHOWN_EDGE if row.shown else EDGE,false,1.0)
		var head := Rect2(rect.position.x+1,rect.position.y+1,HEAD,HEAD)
		if row.picture != null:
			draw_texture_rect(row.picture,head.grow(-2),false,UNPAID if row.waiting else Color.WHITE)
			if row.progress > 0: draw_rect(Rect2(head.position.x+2,head.end.y-4,(HEAD-4)*clampf(row.progress,0,1),2),PROGRESS)
			if row.waiting: draw_rect(head.grow(-0.5),WAIT_EDGE,false,1.0)
		var baseline := rect.position.y+ROW/2+FONT_SIZE*0.36
		var x := head.end.x+4
		draw_string(font,Vector2(x,baseline),row.text,HORIZONTAL_ALIGNMENT_LEFT,TEXT_WIDTH,FONT_SIZE,TEXT if row.picture != null else DIM)
		x += TEXT_WIDTH+2
		var top := rect.position.y+(ROW-MINI)/2
		for slot in maxi(row.limit-1,row.queued.size()):
			var mini_rect := Rect2(x,top,MINI,MINI)
			if slot < row.queued.size():
				if row.queued[slot] != null: draw_texture_rect(row.queued[slot],mini_rect,false,UNPAID)
			else:
				var corners := [mini_rect.position,Vector2(mini_rect.end.x,mini_rect.position.y),mini_rect.end,Vector2(mini_rect.position.x,mini_rect.end.y)]
				for c in 4: draw_dashed_line(corners[c],corners[(c+1)%4],EMPTY,1,3)
			x += MINI+MINI_GAP
		x += 2
		var right := rect.end.x-3
		if row.get("more",0) > 0:
			var label := "+%d" % row.more
			var label_width := font.get_string_size(label,HORIZONTAL_ALIGNMENT_LEFT,-1,FONT_SIZE).x
			draw_string(font,Vector2(right-label_width,baseline),label,HORIZONTAL_ALIGNMENT_LEFT,-1,FONT_SIZE,SHOWN_EDGE)
			right -= label_width+5
		for mark in row.marks:
			var width := font.get_string_size(mark[0],HORIZONTAL_ALIGNMENT_LEFT,-1,FONT_SIZE-1).x
			if x+width > right: break
			draw_string(font,Vector2(x,baseline),mark[0],HORIZONTAL_ALIGNMENT_LEFT,-1,FONT_SIZE-1,mark[1])
			x += width+5
## The line under `point`, in this control's own coordinates, or -1.
func row_at(point: Vector2) -> int:
	for i in mini(rows.size(),max_rows):
		if row_rect(i).has_point(point): return i
	return -1
func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		var at := row_at(event.position)
		var tip: String = rows[at].tip if at >= 0 else ""
		if tooltip_text != tip: tooltip_text = tip
	elif event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and event.pressed:
		var at := row_at(event.position)
		if at < 0: return
		accept_event()
		row_pressed.emit(at,event.double_click)
