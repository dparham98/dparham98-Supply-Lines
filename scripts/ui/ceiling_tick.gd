extends Control
## The raw-material ceiling's mark on a storage bar (docs/HUD_READOUTS.md): a Depot's Iron, Wood and Coal, drawn
## after its Energy, stop at 1,400 of its 2,000. `mark` is where on the bar, 0 to 1, or -1 for none. A saved node
## laid over the bar's segments in its Track.
var mark := -1.0:
	set(value):
		if is_equal_approx(value,mark): return
		mark = value
		queue_redraw()
func _draw() -> void:
	if mark <= 0.0 or mark >= 1.0: return
	var x := roundf(size.x*mark)
	draw_line(Vector2(x,-2),Vector2(x,size.y+2),Color(0.96,0.94,0.83),2)
