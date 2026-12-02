extends SceneTree
## Paints the bottom console's two frames (docs/HUD_CONSOLE.md): the bronze one for the Cyborgs and the cobalt one for
## the Knights, each laid out once across the whole 1600 x 900 picture, with a pilaster standing between each pair of
## bays. Everything is cut from the existing frame art (assets/ui/hud_frame.png and knights_hud_frame.png):
## - the frame itself, stretched as HudFrame used to stretch it (two halves, nine-patch);
## - each pilaster's shaft, from a row of the frame's own side trim;
## - its caps, from the ornament in the middle of the frame's bottom border.
## Writes assets/ui/hud_console_frame.png and assets/ui/knights_hud_console_frame.png. Rerun it after changing a frame
## or the bays' widths:
##   Godot --headless --path . -s scripts/tools/make_console_frames.gd
## then Godot --headless --path . --import, so new images get their .import files.

## The frame covers the picture from x -2 to 1602 and y 603 to 912 (HudFrame in scenes/ui/skirmish_hud.tscn).
const ORIGIN := Vector2i(-2,603)
const SIZE := Vector2i(1604,309)
## The old frame's nine-patch: each half of the 440 x 147 image stretched to half the frame, these margins kept.
const HALF := Rect2i(0,0,220,147)
const MARGINS_LEFT := [90,88,119,53]
const MARGINS_RIGHT := [119,88,90,53]
## The pilasters: in the middle of each 22-unit gap between bays (x in the picture), from under the header strip to
## the top of the bottom border (y). The gaps are the HBox separation in Bottom/Body/Row; tests/hud_console_test.gd
## checks the pilasters still stand in them.
const PILLARS := [249,843,1151,1351]
const PILLAR_TOP := 666
const PILLAR_FOOT := 881

const FRAMES := [
	{
		target = "res://assets/ui/hud_console_frame.png",
		source = "res://assets/ui/hud_frame.png",
		# The shaft's cross-section: columns of the side trim at row 91, dark edges round the gold flutes.
		row = 91, columns = [5,12,13,14,15,16,17,18,19,20,5],
		# The fan over the bottom border's middle, shrunk to the gap: upright at the foot, upside down under the
		# header strip.
		cap = Rect2i(207,102,27,15), cap_size = Vector2i(17,10),
	},
	{
		target = "res://assets/ui/knights_hud_console_frame.png",
		source = "res://assets/ui/knights_hud_frame.png",
		# Dark edges, gold lines, the ivory middle.
		row = 91, columns = [5,13,7,8,9,10,9,8,7,13,5],
		# The gold keystone in the middle of the bottom border, with the border round it.
		cap = Rect2i(212,118,17,14), cap_size = Vector2i(15,12),
	},
]

func _initialize() -> void:
	for spec in FRAMES:
		var source := Image.load_from_file(ProjectSettings.globalize_path(spec.source))
		if source == null or source.is_empty():
			push_error("Could not read %s" % spec.source); quit(1); return
		source.convert(Image.FORMAT_RGBA8)
		var frame := Image.create(SIZE.x,SIZE.y,false,Image.FORMAT_RGBA8)
		ninepatch(source,HALF,MARGINS_LEFT,frame,Rect2i(0,0,SIZE.x/2,SIZE.y))
		ninepatch(source,Rect2i(HALF.size.x,0,HALF.size.x,HALF.size.y),MARGINS_RIGHT,frame,Rect2i(SIZE.x/2,0,SIZE.x/2,SIZE.y))
		for x in PILLARS: pilaster(source,spec,frame,x)
		var error := frame.save_png(ProjectSettings.globalize_path(spec.target))
		if error != OK:
			push_error("Could not write %s" % spec.target); quit(1); return
		print("Wrote ",spec.target)
	quit(0)

## Draws `region` of `source` into `at` of `target` as a NinePatchRect would: corners kept, edges and middle stretched.
func ninepatch(source: Image, region: Rect2i, margins: Array, target: Image, at: Rect2i) -> void:
	var xs := [region.position.x,region.position.x+margins[0],region.end.x-margins[2],region.end.x]
	var ys := [region.position.y,region.position.y+margins[1],region.end.y-margins[3],region.end.y]
	var xd := [at.position.x,at.position.x+margins[0],at.end.x-margins[2],at.end.x]
	var yd := [at.position.y,at.position.y+margins[1],at.end.y-margins[3],at.end.y]
	for i in 3:
		for j in 3:
			var from := Rect2i(xs[i],ys[j],xs[i+1]-xs[i],ys[j+1]-ys[j])
			var to := Rect2i(xd[i],yd[j],xd[i+1]-xd[i],yd[j+1]-yd[j])
			if from.size.x <= 0 or from.size.y <= 0 or to.size.x <= 0 or to.size.y <= 0: continue
			var piece := source.get_region(from)
			if piece.get_size() != to.size: piece.resize(to.size.x,to.size.y,Image.INTERPOLATE_BILINEAR)
			target.blend_rect(piece,Rect2i(Vector2i.ZERO,to.size),to.position)

## One pilaster centred on picture x `x`: its shaft, then a cap at each end.
func pilaster(source: Image, spec: Dictionary, target: Image, x: int) -> void:
	var columns: Array = spec.columns
	var cap: Rect2i = spec.cap
	var top := PILLAR_TOP-ORIGIN.y
	var foot := PILLAR_FOOT-ORIGIN.y
	var left := x-ORIGIN.x-columns.size()/2
	var shaft := Image.create(columns.size(),foot-top,false,Image.FORMAT_RGBA8)
	for i in columns.size():
		var colour := source.get_pixel(columns[i],spec.row)
		for y in shaft.get_height(): shaft.set_pixel(i,y,colour)
	target.blend_rect(shaft,Rect2i(Vector2i.ZERO,shaft.get_size()),Vector2i(left,top))
	var size: Vector2i = spec.cap_size
	var upright := source.get_region(cap)
	upright.resize(size.x,size.y,Image.INTERPOLATE_LANCZOS)
	var hung := upright.duplicate()
	hung.flip_y()
	var cap_left := x-ORIGIN.x-size.x/2
	target.blend_rect(hung,Rect2i(Vector2i.ZERO,size),Vector2i(cap_left,top))
	target.blend_rect(upright,Rect2i(Vector2i.ZERO,size),Vector2i(cap_left,foot-size.y))
