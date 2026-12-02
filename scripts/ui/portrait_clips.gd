class_name PortraitClips
extends Resource
## An animated portrait (docs/UNIT_PORTRAITS.md): an idle clip that plays most of the time, and other clips played
## once each between runs of it. Each clip is one sheet of frames, left to right then top to bottom, `columns` across.
## `scripts/ui/portrait_clip_player.gd` plays it over the still portrait in the HUD's Ornament frame.
@export var idle: Texture2D
## Played one at a time after `idle_loops_min` to `idle_loops_max` runs of the idle clip, never the same one twice
## running when there is more than one.
@export var specials: Array[Texture2D] = []
@export_range(1,32,1) var columns := 6
@export_range(1,256,1) var frames := 30
@export_range(1,60,0.5) var fps := 10.0
@export_range(1,20,1) var idle_loops_min := 3
@export_range(1,20,1) var idle_loops_max := 5
## A switch between clips fades over this long, since a clip need not end in the pose the next one starts in.
@export_range(0,1,0.05) var blend_seconds := 0.2
func length() -> float:
	return frames/fps
## Clip `index`: 0 is the idle clip, then the specials in order.
func clip(index: int) -> Texture2D:
	return idle if index == 0 else specials[index-1]
func frame_size(sheet: Texture2D) -> Vector2:
	return sheet.get_size()/Vector2(columns,ceili(float(frames)/columns))
func frame_region(sheet: Texture2D, frame: int) -> Rect2:
	var size := frame_size(sheet)
	return Rect2(Vector2(frame % columns,frame/columns)*size,size)
