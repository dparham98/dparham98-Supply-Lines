@tool
extends Control
## The menu look's frame round a front-screen tile or a faction card (scenes/ui/menu_frame.tscn, docs/MENU_LOOK.md):
## one nine-patch, so its corner brackets keep their size and only the plain edges stretch. A card's frame takes its
## faction's colour: `style` (set by faction_card.gd) shows `cyborgs_frame` or `knights_frame` where there is one, and
## `frame` for anything else. It takes no clicks.

@export var frame: Texture2D: set = set_frame
@export var cyborgs_frame: Texture2D: set = set_cyborgs_frame
@export var knights_frame: Texture2D: set = set_knights_frame
## The nine-patch margins: left, top, right, bottom.
@export var margins := Vector4i(40,40,40,40): set = set_margins
@export var style: StringName = &"": set = set_style

func set_frame(value: Texture2D) -> void:
	frame = value
	_apply()
func set_cyborgs_frame(value: Texture2D) -> void:
	cyborgs_frame = value
	_apply()
func set_knights_frame(value: Texture2D) -> void:
	knights_frame = value
	_apply()
func set_margins(value: Vector4i) -> void:
	margins = value
	_apply()
func set_style(value: StringName) -> void:
	style = value
	_apply()

func _ready() -> void:
	_apply()

## The texture showing for `style`.
func shown() -> Texture2D:
	if style == &"cyborgs" and cyborgs_frame != null: return cyborgs_frame
	if style == &"arthurian_knights" and knights_frame != null: return knights_frame
	return frame

func _apply() -> void:
	var patch := get_node_or_null("Patch") as NinePatchRect
	if patch == null: return
	patch.texture = shown()
	patch.patch_margin_left = margins.x
	patch.patch_margin_top = margins.y
	patch.patch_margin_right = margins.z
	patch.patch_margin_bottom = margins.w

## MenuLook.recolour: the same frames in the new colour.
func recoloured(look: MenuLook) -> void:
	frame = MenuLook._file(frame,look)
	cyborgs_frame = MenuLook._file(cyborgs_frame,look)
	knights_frame = MenuLook._file(knights_frame,look)
