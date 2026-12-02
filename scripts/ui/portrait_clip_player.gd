extends Control
## Plays a unit's animated portrait (PortraitClips, docs/UNIT_PORTRAITS.md) over its still one in the Ornament frame:
## the idle clip for a few runs, then one of the others once, then idle again. Each frame covers this control, trimmed
## evenly at the sides or top and bottom to fit, as the still composed portraits do. A switch between clips fades the
## last frame of the old clip out over the first frames of the new one. The HUD sets `clips` in `update_portrait`.
@export var clips: PortraitClips:
	set(value):
		if value == clips: return
		clips = value
		restart()
## Which clip is playing (0 is idle) and how far into it, in seconds.
var clip := 0
var time := 0.0
## Idle runs left before the next special clip, counting the one playing.
var idle_runs := 0
## The clip faded out after a switch, and how much of the fade is left (1 to 0).
var faded := -1
var fade := 0.0
var last_special := -1
var rng := RandomNumberGenerator.new()
var _drawn := Vector2i(-1,-1)
func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	resized.connect(queue_redraw)
	restart()
func restart() -> void:
	clip = 0; time = 0.0; faded = -1; fade = 0.0; last_special = -1
	idle_runs = rng.randi_range(clips.idle_loops_min,clips.idle_loops_max) if clips != null else 0
	_drawn = Vector2i(-1,-1)
	queue_redraw()
func _process(delta: float) -> void:
	if clips == null or not is_visible_in_tree(): return
	advance(delta)
## Moves the animation on by `delta` seconds; the tests call it directly.
func advance(delta: float) -> void:
	time += delta
	if fade > 0.0: fade = maxf(fade-delta/maxf(clips.blend_seconds,0.001),0.0); queue_redraw()
	var length := clips.length()
	while time >= length:
		time -= length
		if clip == 0 and idle_runs > 1:
			idle_runs -= 1
			continue
		switch_to(next_clip())
	var frame := Vector2i(clip,mini(int(time*clips.fps),clips.frames-1))
	if frame != _drawn: queue_redraw()
func next_clip() -> int:
	if clip != 0 or clips.specials.is_empty():
		idle_runs = rng.randi_range(clips.idle_loops_min,clips.idle_loops_max)
		return 0
	var choices := range(1,clips.specials.size()+1)
	if choices.size() > 1: choices.erase(last_special)
	last_special = choices[rng.randi_range(0,choices.size()-1)]
	return last_special
func switch_to(index: int) -> void:
	if clips.blend_seconds > 0.0 and index != clip: faded = clip; fade = 1.0
	clip = index
func _draw() -> void:
	if clips == null: return
	var frame := mini(int(time*clips.fps),clips.frames-1)
	_drawn = Vector2i(clip,frame)
	draw_frame(clips.clip(clip),frame,1.0)
	if fade > 0.0 and faded >= 0: draw_frame(clips.clip(faded),clips.frames-1,fade)
func draw_frame(sheet: Texture2D, frame: int, alpha: float) -> void:
	if sheet == null: return
	var region := clips.frame_region(sheet,frame)
	# Cover: trim the frame to this control's shape, keeping its centre.
	var want := size.x/maxf(size.y,1.0)
	var have := region.size.x/region.size.y
	if have > want: region = region.grow_individual(-(region.size.x-region.size.y*want)/2,0,-(region.size.x-region.size.y*want)/2,0)
	else: region = region.grow_individual(0,-(region.size.y-region.size.x/want)/2,0,-(region.size.y-region.size.x/want)/2)
	draw_texture_rect_region(sheet,Rect2(Vector2.ZERO,size),region,Color(1,1,1,alpha))
