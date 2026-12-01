extends Control
## Cost chips on the command card's priced tiles (docs/COST_CHIPS.md). Each part of a tile's price gets a small icon
## along the tile's bottom edge, in the order the price is worded, in that resource's colour from the map overlay:
## Food, Wood, Energy, Iron, Coal, then the housing a Knights unit takes. A part the payer is short of turns red, so
## the tile shows which resource is holding it back before it is hovered. The amounts are in the tile's tooltip.
##
## It lies over the card's tiles (the last child of `Commands/Main`) and ignores the mouse. The HUD hands it each
## tile's chips as it fills the card; it redraws only when what they show changes.
const Overlay = preload("res://scripts/ui/map_overlay.gd")
const ICONS := {
	&"food": preload("res://assets/ui/icons/res_food.svg"),
	&"wood": preload("res://assets/ui/icons/res_wood.svg"),
	&"energy": preload("res://assets/ui/icons/res_energy.svg"),
	&"iron": preload("res://assets/ui/icons/res_iron.svg"),
	&"coal": preload("res://assets/ui/icons/res_coal.svg"),
	&"housing": preload("res://assets/ui/icons/res_housing.svg"),
}
## Housing has no resource colour: it takes the light blue of the map's move orders.
const HOUSING_COLOR := Color(0.498,0.827,0.902)
## The map overlay's warning red.
const SHORT_COLOR := Overlay.RED
const BACKING := Color(0.05,0.055,0.047,0.85)
## A chip's side, the gap between chips and the margin to the tile's edges, in interface units. Four chips fit a
## 46-unit tile at full size: the Azure Dragon's Food, Iron, Coal and housing.
const CHIP := 10.0
const GAP := 1.0
const MARGIN := 1.0
## Tile name -> its chips, gathered while the HUD fills the card. A chip is [resource, short].
var _wanted := {}
## What is drawn: [tile rect, chips] for each shown tile.
var shown: Array = []

static func color_of(kind: StringName) -> Color:
	return HOUSING_COLOR if kind == &"housing" else Overlay.RESOURCE_COLORS.get(kind,Color.WHITE)

func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE

## Called before the HUD fills the card.
func begin() -> void:
	_wanted.clear()

## `tile`'s price as chips: [[&"food", false], [&"coal", true], ...].
func put(tile: String, chips: Array) -> void:
	_wanted[tile] = chips

## The chips given to `tile` while the card was filled last.
func chips_of(tile: String) -> Array:
	return _wanted.get(tile,[])

## Called once the card's tiles are shown and placed.
func commit(card: Control) -> void:
	var now: Array = []
	for tile in _wanted:
		var button := card.get_node_or_null(NodePath(tile)) as Control
		if button != null and button.visible and not _wanted[tile].is_empty():
			now.append([Rect2(button.position,button.size),_wanted[tile]])
	if now != shown:
		shown = now
		queue_redraw()

## The chips' squares on a tile: centred along its bottom edge, smaller when more than four must fit.
static func chip_rects(tile: Rect2, count: int) -> Array[Rect2]:
	var out: Array[Rect2] = []
	if count <= 0: return out
	var side := minf(CHIP,floorf((tile.size.x-2.0*MARGIN-(count-1)*GAP)/count))
	var width := count*side+(count-1)*GAP
	var x := tile.position.x+(tile.size.x-width)/2.0
	var y := tile.end.y-side-MARGIN
	for i in count:
		out.append(Rect2(x+i*(side+GAP),y,side,side))
	return out

func _draw() -> void:
	for entry in shown:
		var chips: Array = entry[1]
		var rects := chip_rects(entry[0],chips.size())
		for i in chips.size():
			var kind: StringName = chips[i][0]
			var short: bool = chips[i][1]
			draw_rect(rects[i],SHORT_COLOR if short else BACKING)
			draw_texture_rect(ICONS[kind],rects[i].grow(-1.0),false,Color(1,0.96,0.92) if short else color_of(kind))
