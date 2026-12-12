extends Node
## The menu skin options side by side on the real menu (scenes/ui/menu_skin_gallery.tscn, docs/MENU_SKINS.md): open the
## scene and press F6, then pick a skin in the corner or step through them with Page Up and Page Down. The menu works
## as usual under each. A tool for choosing, not part of the game: once a skin is chosen it is saved into the menu's
## scenes and this goes.

const Preview := preload("res://scripts/ui/menu_skin_preview.gd")

@export var menu_scene: PackedScene
@export var skins: Array[MenuSkin] = []

var _menu: Control

func _ready() -> void:
	%Skins.clear()
	%Skins.add_item("Current: the HUD's frames")
	for skin in skins: %Skins.add_item(skin.title)
	%Skins.item_selected.connect(show_skin)
	show_skin(0)

## Shows the menu afresh in skin `index` (0: as it is now).
func show_skin(index: int) -> void:
	if _menu != null: _menu.free()
	_menu = menu_scene.instantiate()
	add_child(_menu)
	move_child(_menu,0)
	%Skins.select(index)
	var skin: MenuSkin = skins[index-1] if index > 0 else null
	if skin != null: Preview.apply(_menu,skin)
	%About.text = skin.description if skin != null else "The menu as it is now: the HUD's art-deco frames and theme."

func _unhandled_key_input(event: InputEvent) -> void:
	if not event.is_pressed() or event.is_echo(): return
	var step := 0
	match event.keycode:
		KEY_PAGEDOWN: step = 1
		KEY_PAGEUP: step = -1
	if step == 0: return
	show_skin(posmod(%Skins.selected+step,skins.size()+1))
	get_viewport().set_input_as_handled()
