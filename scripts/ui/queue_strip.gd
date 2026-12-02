extends Control
## A building's production queue as pictures (docs/PRODUCTION_QUEUE.md), drawn by this one saved node under the
## progress bar:
## - the job at the head first, with its progress along its foot, edged gold (orange and dimmed while it waits to be
##   paid);
## - then each queued job, dimmed: it isn't paid for until its turn;
## - then a dashed empty slot for each free place up to the queue's limit;
## - then up to two small status pills, one over the other, for how the head job goes (docs/HUD_EXTRAS.md): each is
##   a coloured word or two, such as "2× power" or "No Coal", with its `tip`.
## Clicking a job that isn't paid for yet takes it out of the queue; nothing was spent on it. The HUD fills it with
## `show_queue` and gets the clicks through `slot_pressed`; the hint over a slot is its `tip`.
signal slot_pressed(index: int)
const SLOT := 34.0
const GAP := 4.0
const FILL := Color(0.055,0.09,0.114,0.88)
const EDGE := Color(0.55,0.47,0.33)
const HEAD_EDGE := Color(0.95,0.78,0.42)
const WAIT_EDGE := Color(1.0,0.45,0.2)
const PROGRESS := Color(0.498,0.827,0.902)
const EMPTY := Color(0.55,0.47,0.33,0.5)
const UNPAID := Color(1,1,1,0.5)
const STATUS_HEIGHT := 15.0
const STATUS_GAP := 4.0
const STATUS_FONT := 10
const STATUS_PAD := 4.0
## Each job: picture, tip, and whether a click takes it out (cancel).
var slots: Array = []
var limit := 0
var progress := 0.0
var waiting := false
## Each status pill: text, color and tip; at most two are drawn.
var status: Array = []
var _key := ""
func show_queue(new_slots: Array, new_limit: int, new_progress: float, new_waiting: bool, new_status: Array = []) -> void:
	var key := "%d|%.3f|%s" % [new_limit,new_progress,new_waiting]
	for slot in new_slots: key += "|%s|%s|%s" % [slot.picture.resource_path if slot.picture != null else "",slot.tip,slot.cancel]
	for pill in new_status: key += "|%s|%s" % [pill.text,pill.color]
	if key == _key: return
	var resized: bool = maxi(new_limit,new_slots.size()) != maxi(limit,slots.size()) or new_status.size() != status.size()
	_key = key
	slots = new_slots
	limit = new_limit
	progress = new_progress
	waiting = new_waiting
	status = new_status.slice(0,2)
	update_minimum_size()
	queue_redraw()
func _get_minimum_size() -> Vector2:
	var count := maxi(limit,slots.size())
	var width := count*SLOT+maxi(count-1,0)*GAP
	for i in status.size(): width = maxf(width,status_rect(i).end.x)
	return Vector2(width,SLOT if count > 0 else 0.0)
func slot_rect(index: int) -> Rect2:
	return Rect2(index*(SLOT+GAP),0,SLOT,SLOT)
## Where status pill `index` sits: after the slots, the first at the top and the second under it.
func status_rect(index: int) -> Rect2:
	var count := maxi(limit,slots.size())
	var x := count*SLOT+maxi(count-1,0)*GAP+STATUS_GAP+2
	var width: float = get_theme_default_font().get_string_size(status[index].text,HORIZONTAL_ALIGNMENT_LEFT,-1,STATUS_FONT).x+STATUS_PAD*2
	return Rect2(x,index*(STATUS_HEIGHT+STATUS_GAP),width,STATUS_HEIGHT)
func _draw() -> void:
	for i in maxi(limit,slots.size()):
		var rect := slot_rect(i)
		if i >= slots.size():
			var corners := [rect.position,Vector2(rect.end.x,rect.position.y),rect.end,Vector2(rect.position.x,rect.end.y)]
			for c in 4: draw_dashed_line(corners[c],corners[(c+1)%4],EMPTY,1,4)
			continue
		var slot: Dictionary = slots[i]
		var head: bool = i == 0 and not waiting
		draw_rect(rect,FILL)
		if slot.picture != null: draw_texture_rect(slot.picture,rect.grow(-3),false,Color.WHITE if head else UNPAID)
		if i == 0 and progress > 0: draw_rect(Rect2(rect.position.x+3,rect.end.y-6,(SLOT-6)*clampf(progress,0,1),3),PROGRESS)
		draw_rect(rect.grow(-0.75),(WAIT_EDGE if waiting else HEAD_EDGE) if i == 0 else EDGE,false,1.5)
	var font := get_theme_default_font()
	for i in status.size():
		var rect := status_rect(i)
		draw_rect(rect,FILL)
		draw_rect(rect.grow(-0.5),status[i].color,false,1.0)
		draw_string(font,Vector2(rect.position.x+STATUS_PAD,rect.position.y+STATUS_HEIGHT/2+STATUS_FONT*0.36),status[i].text,HORIZONTAL_ALIGNMENT_LEFT,-1,STATUS_FONT,status[i].color)
## The job under `point`, in this control's own coordinates, or -1.
func slot_at(point: Vector2) -> int:
	for i in slots.size():
		if slot_rect(i).has_point(point): return i
	return -1
func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		var at := slot_at(event.position)
		var tip: String = slots[at].tip if at >= 0 else ""
		for i in status.size():
			if status_rect(i).has_point(event.position): tip = status[i].tip
		if tooltip_text != tip: tooltip_text = tip
	elif event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and event.pressed:
		var at := slot_at(event.position)
		if at < 0 or not slots[at].cancel: return
		accept_event()
		slot_pressed.emit(at)
