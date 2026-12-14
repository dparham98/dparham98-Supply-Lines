@tool
class_name MenuLook
extends Resource
## The main menu's look, Command Glass (docs/MENU_LOOK.md), in one of its colours: dark tinted glass with two corners
## cut away, thin luminous edges and bright brackets, and squared technical capitals. Each colour is a folder of
## assets/ui/menu_look/ (teal, red, gold) made by scripts/tools/build_menu_look.gd: look.tres (this), theme.tres,
## a style file for each role in styles/, the frames and the tile glow. The same files are in every folder.
##
## The menu's scenes are saved in teal, with these files (main_menu.tscn, faction_card.tscn, loading_screen.tscn,
## menu_frame.tscn). recolour() changes a screen to the player's colour (GameSettings.menu_colour): each file of one
## colour's folder for the same file in the other's, and each of one colour's palette (accent, text...) for the other's.

const DIR := "res://assets/ui/menu_look/"
const GameSettingsScript := preload("res://scripts/gameplay/game_settings.gd")
const STYLE_NAMES: Array[StringName] = [&"panel",&"normal",&"hover",&"pressed",&"disabled",&"focus",&"selected",
	&"selected_focus",&"hover_pressed",&"background",&"fill"]
const COLOUR_NAMES: Array[StringName] = [&"font_color",&"font_hover_color",&"font_pressed_color",&"font_focus_color",
	&"font_hover_pressed_color",&"font_selected_color"]
## The palette fields a colour is matched by when a screen is recoloured.
const PALETTE: Array[StringName] = [&"accent",&"accent_lit",&"text",&"muted",&"rule",&"glow",&"primary_text"]

## The colour's id: its folder, and its name in GameSettings.MENU_COLOURS.
@export var id := ""
@export var title := ""
## The ordinary controls: buttons, drop-downs and their lists, text fields, check boxes, tooltips.
@export var theme: Theme
## Styles by the role they play in the menu: menu_panel, panel, list_panel, list_focus, list_selected, key_badge,
## tile_backing, tile_focus, card_backing, bar_back, bar_fill, and primary_normal, _hover, _pressed, _disabled for
## each screen's main action.
@export var styles: Dictionary[StringName,StyleBox] = {}
## Screen titles, tile titles, headings, faction names.
@export var display_font: Font
## The game's name on the front screen.
@export var title_font: Font
## Titles, headings and key letters.
@export var accent := Color(0.45,0.87,0.95)
## A lit tile's title.
@export var accent_lit := Color(0.82,0.98,1)
## Bright text: names and values.
@export var text := Color(0.9,0.96,0.98)
## Quiet text: the lines under titles, blurbs.
@export var muted := Color(0.6,0.72,0.78)
## The line under each screen's title.
@export var rule := Color(0.35,0.84,0.93,0.5)
## The glow behind a lit tile.
@export var glow := Color(0.3,0.85,1,0.35)
## The text on a main action's button.
@export var primary_text := Color(0.02,0.08,0.1)
## The frame round each front-screen tile, and its nine-patch margins (left, top, right, bottom).
@export var tile_frame: Texture2D
@export var tile_frame_margins := Vector4i(40,40,40,40)
## The frame round a faction card, by faction (cyborgs, arthurian_knights; neutral for anything else). A faction's
## frame is its own colour in every look.
@export var card_frames: Dictionary[StringName,Texture2D] = {}
@export var card_frame_margins := Vector4i(56,56,56,56)

func card_frame(faction: StringName) -> Texture2D:
	return card_frames.get(faction,card_frames.get(&"neutral",tile_frame))

static var _looks := {}

## The look in `colour` (an id of GameSettings.MENU_COLOURS), loaded once.
static func of(colour: String) -> MenuLook:
	if not _looks.has(colour): _looks[colour] = load(DIR+colour+"/look.tres")
	return _looks[colour]

## The colours there are (GameSettings.MENU_COLOURS).
static func colours() -> Array[String]:
	return GameSettingsScript.MENU_COLOURS

## Changes every control under `root` to `colour`'s look, from whichever colour it is in: its theme, styles, frames and
## the tile glow for the same files of that colour, and its palette colours for that colour's. Fonts are the same in
## every colour.
static func recolour(root: Node, colour: String) -> void:
	var look := of(colour)
	if look == null: return
	var palettes: Array[MenuLook] = []
	for other in colours():
		if other != colour and of(other) != null: palettes.append(of(other))
	_visit(root,look,palettes)

static func _visit(node: Node, look: MenuLook, palettes: Array[MenuLook]) -> void:
	if node is CanvasItem: _restyle(node,look,palettes)
	for child in node.get_children(): _visit(child,look,palettes)

static func _restyle(item: CanvasItem, look: MenuLook, palettes: Array[MenuLook]) -> void:
	item.modulate = _colour(item.modulate,look,palettes)
	item.self_modulate = _colour(item.self_modulate,look,palettes)
	if not item is Control:
		return
	var control: Control = item
	if control.theme != null: control.theme = _file(control.theme,look)
	for name in STYLE_NAMES+[&"title_button_normal",&"title_button_hover",&"title_button_pressed"]:
		if control.has_theme_stylebox_override(name):
			control.add_theme_stylebox_override(name,_file(control.get_theme_stylebox(name),look))
	for name in COLOUR_NAMES+ADOPTED_COLOUR_NAMES:
		if control.has_theme_color_override(name):
			control.add_theme_color_override(name,_colour(control.get_theme_color(name),look,palettes))
	if control is ColorRect: control.color = _colour(control.color,look,palettes)
	if control is TextureRect: control.texture = _file(control.texture,look)
	if control is NinePatchRect: control.texture = _file(control.texture,look)
	for property in [&"title_color",&"lit_title_color"]:
		if property in control and control.get(property) is Color:
			control.set(property,_colour(control.get(property),look,palettes))
	if control.has_method("recoloured"): control.call("recoloured",look)

## The same file in `look`'s folder, for a file in another colour's folder; anything else as it is.
static func _file(resource: Resource, look: MenuLook) -> Resource:
	if resource == null or not resource.resource_path.begins_with(DIR): return resource
	var rest := resource.resource_path.trim_prefix(DIR)
	var slash := rest.find("/")
	if slash < 0 or rest.left(slash) == look.id: return resource
	var path := DIR+look.id+rest.substr(slash)
	return load(path) if ResourceLoader.exists(path) else resource

## The game's own styles in the panels the menu shares with the pause menu, and the role in the look that stands for
## each (adopt). The Hotkeys panel's empty command-card slots keep the HUD's look: they are the in-game card.
const ADOPTED := {
	"res://scenes/ui/hotkey_settings.tscn::panel": &"hotkeys_panel",
	"res://scenes/ui/hotkey_settings.tscn::list_panel": &"hotkeys_list",
	"res://scenes/ui/hotkey_settings.tscn::list_focus": &"list_focus",
	"res://scenes/ui/hotkey_settings.tscn::list_selected": &"hotkeys_list_selected",
	"res://scenes/ui/hotkey_settings.tscn::card_box": &"hotkeys_card",
	"res://scenes/ui/hotkey_settings.tscn::title_button": &"hotkeys_title_button",
	"res://scenes/ui/hotkey_settings.tscn::key_button": &"key_button",
	"res://scenes/ui/hotkey_settings.tscn::key_hover": &"key_hover",
	"res://scenes/ui/hotkey_settings.tscn::key_listening": &"key_listening",
	"res://scenes/ui/hotkey_settings.tscn::chosen": &"key_chosen",
	"res://scenes/ui/hotkey_settings.tscn::badge": &"key_corner_badge",
	"res://scenes/ui/preferences_panel.tscn::panel": &"preferences_panel",
}
const HUD_THEME := "res://assets/ui/supply_lines_theme.tres"
## The game's gold, cream and grey, and the palette colour each becomes (adopt).
const HUD_COLOURS := [[Color(0.95,0.7,0.3),&"accent"],[Color(0.95,0.75,0.4),&"accent"],[Color(0.85,0.69,0.4),&"accent"],
	[Color(0.96,0.94,0.83),&"text"],[Color(0.75,0.72,0.62),&"muted"]]
const ADOPTED_COLOUR_NAMES: Array[StringName] = [&"title_button_color"]

## Gives a panel in the game's own look (the Hotkeys, Gameplay and volume panels, which the pause menu shares) the
## menu's look in `look`'s colour, when the menu shows it: the menu's theme for the HUD's, the look's style for each of
## its own (ADOPTED), the look's font for its display font, and the palette for its gold, cream and grey. A panel
## adopted once is in the look's files, so recolour() changes it with the rest of the menu.
static func adopt(root: Node, look: MenuLook) -> void:
	var hud_theme: Theme = load(HUD_THEME)
	for node in [root]+root.find_children("*","Control",true,false):
		if not node is Control: continue
		var control: Control = node
		if control.theme == hud_theme: control.theme = look.theme
		for name in STYLE_NAMES+[&"title_button_normal",&"title_button_hover",&"title_button_pressed"]:
			if not control.has_theme_stylebox_override(name): continue
			var role: StringName = ADOPTED.get(control.get_theme_stylebox(name).resource_path,&"")
			if role != &"" and look.styles.has(role): control.add_theme_stylebox_override(name,look.styles[role])
		if control.has_theme_font_override("font") and control.get_theme_font("font").resource_path.ends_with("::display_font"):
			control.add_theme_font_override("font",look.display_font)
		for name in COLOUR_NAMES+ADOPTED_COLOUR_NAMES:
			if not control.has_theme_color_override(name): continue
			var colour := control.get_theme_color(name)
			for pair in HUD_COLOURS:
				if absf(colour.r-pair[0].r) < 0.004 and absf(colour.g-pair[0].g) < 0.004 and absf(colour.b-pair[0].b) < 0.004:
					control.add_theme_color_override(name,Color(look.get(pair[1]),colour.a))
					break
		if control.has_method("recoloured"): control.call("recoloured",look)

## `look`'s palette colour for one of another colour's (matched by its red, green and blue; the alpha is kept).
static func _colour(colour: Color, look: MenuLook, palettes: Array[MenuLook]) -> Color:
	for palette in palettes:
		for field in PALETTE:
			var from: Color = palette.get(field)
			if absf(colour.r-from.r) < 0.004 and absf(colour.g-from.g) < 0.004 and absf(colour.b-from.b) < 0.004:
				var to: Color = look.get(field)
				return Color(to.r,to.g,to.b,colour.a)
	return colour
