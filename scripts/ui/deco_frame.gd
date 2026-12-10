extends Control
## The game's art-deco frame round a menu panel (scenes/ui/deco_frame.tscn, docs/MAIN_MENU.md). Both factions' frames
## are saved in the scene; `style` shows the Knights' for the Arthurian Knights and the Cyborgs' otherwise, as the HUD
## does for the player's faction.
@export var style: StringName = &"cyborgs": set = set_style
func set_style(value: StringName) -> void:
	style = value
	if is_node_ready(): _apply()
func _ready() -> void:
	_apply()
func _apply() -> void:
	$Knights.visible = style == &"arthurian_knights"
	$Cyborgs.visible = not $Knights.visible
