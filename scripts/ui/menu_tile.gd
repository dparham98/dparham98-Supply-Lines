extends Button
## A tile on the main menu's front screen (docs/MAIN_MENU.md), after StarCraft's menu hotspots: framed art, a title, a
## line on what it opens and its key. Pointing at it or focusing it lights it: the glow behind comes up, the art lifts
## and the title brightens. Its parts are saved in the scene (Glow, Art, Title); this only animates them.
const LIFT := 1.07
const SECONDS := 0.14
@export var title_color := Color(0.45,0.87,0.95)
@export var lit_title_color := Color(0.82,0.98,1)
var lit := false
var _tween: Tween
func _ready() -> void:
	# Deferred: mouse_exited comes before the button stops counting itself hovered.
	for signal_name in ["mouse_entered","mouse_exited","focus_entered","focus_exited"]:
		connect(signal_name,func() -> void: _update.call_deferred())
	$Art.resized.connect(func() -> void: $Art.pivot_offset = $Art.size/2)
	$Art.pivot_offset = $Art.size/2
	_update(true)
func _update(instant := false) -> void:
	var on := has_focus() or (is_hovered() and not disabled)
	if on == lit and not instant: return
	lit = on
	if _tween: _tween.kill()
	var glow := 1.0 if on else 0.0
	var lift := Vector2.ONE*(LIFT if on else 1.0)
	var title := lit_title_color if on else title_color
	if instant:
		$Glow.modulate.a = glow
		$Art.scale = lift
		$Title.modulate = title
		return
	_tween = create_tween().set_parallel().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	_tween.tween_property($Glow,"modulate:a",glow,SECONDS)
	_tween.tween_property($Art,"scale",lift,SECONDS)
	_tween.tween_property($Title,"modulate",title,SECONDS)

## MenuLook.recolour has changed the title colours: show them.
func recoloured(_look: Resource) -> void:
	_update(true)
