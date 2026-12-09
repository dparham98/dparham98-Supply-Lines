extends Control
## A player's card in the main menu (scenes/ui/faction_card.tscn, docs/MAIN_MENU.md): the faction's unit on its
## pedestal, framed, with the side above (YOU, OPPONENT, WEST AI…) and the faction's name below. `random` shows the two
## units in turn as silhouettes under a question mark; `unknown` does the same for an opponent not found yet.
## The unit each faction shows, named under the faction.
const UNITS := {&"cyborgs": "Deforester", &"arthurian_knights": "Round Table Marine"}
const NAMES := {&"cyborgs": "Cyborgs", &"arthurian_knights": "Arthurian Knights", &"random": "Random", &"unknown": "Unknown"}
## The side, shown above the unit.
@export var side := "YOU": set = set_side
## A faction id, or `random` or `unknown`.
@export var faction: StringName = &"cyborgs": set = set_faction
## Degrees the unit is turned from facing the camera: positive looks to the right of the screen.
@export_range(-90,90,1) var facing_degrees := 25.0
## The line under the faction's name. Empty shows the faction's unit.
var detail := "": set = set_detail
func _ready() -> void:
	%Preview.facing_degrees = facing_degrees
	_apply()
func set_side(value: String) -> void:
	side = value
	if is_node_ready(): %Side.text = side
func set_faction(id: StringName) -> void:
	faction = id
	if is_node_ready(): _apply()
func set_detail(value: String) -> void:
	detail = value
	if is_node_ready(): _apply()
func preview() -> SubViewportContainer:
	return %Preview
func _apply() -> void:
	%Side.text = side
	%Preview.faction = faction
	%Frame.style = faction
	%Unknown.visible = %Preview.cycling()
	%FactionName.text = String(NAMES.get(faction,String(faction).capitalize())).to_upper()
	%Detail.text = detail if detail != "" else UNITS.get(faction,"")
	%Detail.visible = %Detail.text != ""
	%Spotlight.self_modulate = Color(%Preview.accent(),0.16 if %Preview.cycling() else 0.3)
