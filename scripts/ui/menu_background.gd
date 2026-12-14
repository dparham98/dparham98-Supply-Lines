extends Control
## The picture behind the main menu and the loading screen (scenes/ui/menu_background.tscn, docs/MAIN_MENU.md, "The
## background"): a clip that loops, over a still (its poster) that shows until the clip's first frame and wherever the
## clip is off. Both are saved on the scene's Video and Poster nodes; to put in the final animation, give Video a new
## stream (an Ogg Theora .ogv: Godot doesn't play GIFs) and Poster its first frame.
##
## The clip is scaled to cover the screen whatever its shape, keeping its own, and plays muted.

## Play the clip. The loading screen shows only the poster: a load stalls the game, and a stalled clip would stutter.
@export var play_video := true:
	set(value):
		play_video = value
		if is_node_ready(): _play()
## The clip's width over its height.
@export var video_aspect := 16.0/9.0

func _ready() -> void:
	resized.connect(_cover)
	_cover()
	_play()

func _play() -> void:
	%Video.visible = play_video and %Video.stream != null
	if %Video.visible:
		if not %Video.is_playing(): %Video.play()
	else:
		%Video.stop()

func _cover() -> void:
	var width := maxf(size.x,size.y*video_aspect)
	var shape := Vector2(width,width/video_aspect)
	%Video.size = shape
	%Video.position = (size-shape)/2

## True while the clip is running (tests).
func playing() -> bool:
	return %Video.visible and %Video.is_playing()
