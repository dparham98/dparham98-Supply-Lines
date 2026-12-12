@tool
class_name MenuSkin
extends Resource
## One look for the main menu, offered as an option to choose from (docs/MENU_SKINS.md): its own frames, buttons,
## panels, fonts and colours, so the menu need not be the HUD's art re-proportioned. The skins are made by
## scripts/tools/build_menu_skins.gd from the art in assets/ui/menu_skins/<skin>/; menu_skin_preview.gd lays one over
## the real menu for the gallery (scenes/ui/menu_skin_gallery.tscn).

@export var title := ""
@export_multiline var description := ""
## The ordinary controls: buttons, drop-downs and their lists, text fields, check boxes, tooltips.
@export var theme: Theme
## Styles by the role they play in the menu's scenes, named as the styles they replace there: menu_panel, panel,
## list_panel, list_focus, list_selected, key_badge, tile_backing, tile_focus, card_backing (faction_card.tscn's
## backing), field, field_focus, and primary_normal, _hover, _pressed, _disabled for each screen's main action.
@export var styles: Dictionary[StringName,StyleBox] = {}
## Screen titles, tile titles, headings, faction names.
@export var display_font: Font
## The game's name on the front screen.
@export var title_font: Font
## Titles, headings and key letters.
@export var accent := Color(0.95,0.7,0.3)
## A lit tile's title.
@export var accent_lit := Color(1,0.9,0.66)
## Bright text: names and values.
@export var text := Color(0.96,0.94,0.83)
## Quiet text: the lines under titles, blurbs.
@export var muted := Color(0.75,0.72,0.62)
## The line under each screen's title.
@export var rule := Color(0.72,0.52,0.26,0.55)
## The glow behind a lit tile.
@export var glow := Color(1,0.58,0.22,0.42)
## The text on a main action's button.
@export var primary_text := Color(1,1,1)
## The frame round each front-screen tile, and its nine-patch margins (left, top, right, bottom).
@export var tile_frame: Texture2D
@export var tile_frame_margins := Vector4i(36,36,36,36)
## The frame round a faction card, by faction (cyborgs, arthurian_knights; neutral for anything else).
@export var card_frames: Dictionary[StringName,Texture2D] = {}
@export var card_frame_margins := Vector4i(48,48,48,48)
## Frames whose edges repeat (a ruler, say) tile them instead of stretching.
@export var frames_tile := false

func card_frame(faction: StringName) -> Texture2D:
	return card_frames.get(faction,card_frames.get(&"neutral",tile_frame))
