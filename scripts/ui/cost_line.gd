extends Control
## A price as resource icons with their amounts, in the hint over a priced tile (docs/RESOURCE_ICONS.md):
## "[wheat] 65  [ingot] 25  [house] 2". Each icon is in its resource's colour from the map overlay, housing in the light
## blue of move orders. A part the payer is short of is red, icon and amount, so the hint shows at a glance what is
## holding the purchase back.
##
## It is a saved node in the HUD's Tip; the HUD hands it the parts to show and it draws them.
const Overlay = preload("res://scripts/ui/map_overlay.gd")
## The resources' icons are the map overlay's, as on the stock readouts; housing adds a house.
const HOUSING_ICON := preload("res://assets/ui/icons/res_housing.svg")
## Housing has no resource colour: it takes the light blue of the map's move orders.
const HOUSING_COLOR := Color(0.498,0.827,0.902)
## The map overlay's warning red.
const SHORT_COLOR := Overlay.RED
const TEXT_COLOR := Color(0.96,0.94,0.83)
## The icon's side, the gap between an icon and its amount, and between one part and the next, in interface units.
const ICON := 16.0
const ICON_GAP := 3.0
const PART_GAP := 12.0
const FONT_SIZE := 13
## What is shown: [resource, amount, short] for each part of the price.
var parts: Array = []

static func color_of(kind: StringName) -> Color:
	return HOUSING_COLOR if kind == &"housing" else Overlay.RESOURCE_COLORS.get(kind,Color.WHITE)
static func icon_of(kind: StringName) -> Texture2D:
	return HOUSING_ICON if kind == &"housing" else Overlay.RESOURCE_ICONS.get(kind)

func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE

## Shows `new_parts` ([[&"food", 65, false], [&"housing", 2, true]]); nothing is redrawn while they stay the same.
func show_parts(new_parts: Array) -> void:
	if new_parts == parts: return
	parts = new_parts.duplicate(true)
	update_minimum_size()
	queue_redraw()

func _font() -> Font:
	return get_theme_font("font")

func _get_minimum_size() -> Vector2:
	var width := 0.0
	for i in parts.size():
		width += ICON+ICON_GAP+_font().get_string_size(str(parts[i][1]),HORIZONTAL_ALIGNMENT_LEFT,-1,FONT_SIZE).x
		if i > 0: width += PART_GAP
	return Vector2(width,ICON+2.0)

func _draw() -> void:
	var font := _font()
	var x := 0.0
	var baseline := (size.y+font.get_ascent(FONT_SIZE)-font.get_descent(FONT_SIZE))/2.0
	for part in parts:
		var kind: StringName = part[0]
		var short: bool = part[2]
		draw_texture_rect(icon_of(kind),Rect2(x,(size.y-ICON)/2.0,ICON,ICON),false,SHORT_COLOR if short else color_of(kind))
		x += ICON+ICON_GAP
		var amount := str(part[1])
		draw_string(font,Vector2(x,baseline),amount,HORIZONTAL_ALIGNMENT_LEFT,-1,FONT_SIZE,SHORT_COLOR if short else TEXT_COLOR)
		x += font.get_string_size(amount,HORIZONTAL_ALIGNMENT_LEFT,-1,FONT_SIZE).x+PART_GAP
