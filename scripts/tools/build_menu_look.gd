extends SceneTree
## Makes the main menu's look, Command Glass (docs/MENU_LOOK.md), in each of its colours from the frames
## scripts/tools/make_menu_look_art.py draws: in assets/ui/menu_look/<colour>/, look.tres (a MenuLook,
## scripts/ui/menu_look.gd), theme.tres, styles/<role>.tres and tile_glow.tres, and the fonts every colour shares in
## assets/ui/menu_look/. Run it after the art, once Godot has imported it:
##
##   python3 scripts/tools/make_menu_look_art.py
##   godot --headless --path . --import
##   godot --headless --path . --script res://scripts/tools/build_menu_look.gd
##
## Teal is the look as chosen. Red and gold are the same look with its colours turned to another hue (tint()): the
## glass and its edges, the text and the main actions alike. The menu's scenes are saved with the teal files.

const BASE_THEME := "res://assets/ui/supply_lines_theme.tres"
const DIR := "res://assets/ui/menu_look/"
const FONTS := "res://assets/fonts/rajdhani/"
const GameSettingsScript := preload("res://scripts/gameplay/game_settings.gd")
## Each colour's hue for the dark glass and for the bright edges and text (0 to 1 round the wheel), and how much more
## or less saturated and bright its bright colours are than teal's. Teal keeps its own colours. Red's are deepened:
## teal's light, soft brights turned red alone read pink, not the Cyborgs' rust. A deep red main action takes light
## text (primary_text), where teal's and gold's take dark.
const HUES := {
	"red": {"dark": 0.975, "bright": 0.016, "saturation": 1.5, "value": 0.9, "primary_text": Color(0.99,0.93,0.88)},
	"gold": {"dark": 0.09, "bright": 0.115, "saturation": 0.95, "value": 1.0},
}

var colour := "teal"
var failed := false

func _initialize() -> void:
	var display := save(font("Rajdhani-Bold.ttf",3),DIR+"display_font.tres")
	var title := save(font("Rajdhani-Bold.ttf",14),DIR+"title_font.tres")
	var body := save(font("Rajdhani-SemiBold.ttf",0),DIR+"body_font.tres")
	for id in GameSettingsScript.MENU_COLOURS:
		colour = id
		var look := build(display,title,body)
		save(look,DIR+id+"/look.tres")
	quit(1 if failed else 0)

func save(resource: Resource, path: String) -> Resource:
	DirAccess.make_dir_recursive_absolute(path.get_base_dir())
	var error := ResourceSaver.save(resource,path,ResourceSaver.FLAG_CHANGE_PATH)
	print("%s %s" % ["saved" if error == OK else "FAILED",path])
	failed = failed or error != OK
	resource.take_over_path(path)
	return resource

## A teal colour in this colour: its hue turned to the colour's (one hue for the dark glass, another for the bright
## edges and text), the brights' saturation and brightness scaled as HUES says.
func tint(c: Color) -> Color:
	if colour == "teal": return c
	var hue: Dictionary = HUES[colour]
	if c.v < 0.35: return Color.from_hsv(hue.dark,c.s,c.v,c.a)
	return Color.from_hsv(hue.bright,clampf(c.s*hue.saturation,0,1),c.v*hue.value,c.a)

func font(file: String, spacing: int) -> FontVariation:
	var variation := FontVariation.new()
	variation.base_font = load(FONTS+file)
	variation.spacing_glyph = spacing
	return variation

## A flat box with its top-left and bottom-right corners cut off at 45 degrees (`cut` pixels), in this colour.
func flat(bg: Color, border := Color.TRANSPARENT, width := 0, cut := 0, content := Vector4(8,4,8,4)) -> StyleBoxFlat:
	var box := StyleBoxFlat.new()
	box.bg_color = tint(bg)
	box.draw_center = bg.a > 0
	box.border_color = tint(border)
	box.set_border_width_all(width)
	if cut > 0:
		box.corner_detail = 1
		box.corner_radius_top_left = cut
		box.corner_radius_bottom_right = cut
	box.content_margin_left = content.x
	box.content_margin_top = content.y
	box.content_margin_right = content.z
	box.content_margin_bottom = content.w
	return box

func outline(c: Color, width: int, grow: int, cut := 0) -> StyleBoxFlat:
	var box := flat(Color.TRANSPARENT,c,width,cut)
	box.set_expand_margin_all(grow)
	return box

func build(display: Font, title: Font, body: Font) -> MenuLook:
	var look := MenuLook.new()
	look.id = colour
	look.title = GameSettingsScript.MENU_COLOUR_NAMES[colour]
	look.display_font = display
	look.title_font = title
	look.accent = tint(Color(0.45,0.87,0.95))
	look.accent_lit = tint(Color(0.82,0.98,1))
	look.text = tint(Color(0.9,0.96,0.98))
	look.muted = tint(Color(0.6,0.72,0.78))
	look.rule = tint(Color(0.35,0.84,0.93,0.5))
	look.glow = tint(Color(0.3,0.85,1,0.35))
	look.primary_text = HUES.get(colour,{}).get("primary_text",tint(Color(0.02,0.08,0.1)))
	var edge := Color(0.3,0.75,0.85,0.5)
	var bright := Color(0.55,0.93,1)
	var panel := flat(Color(0.02,0.055,0.08,0.84),edge,1,14,Vector4(30,24,30,24))
	var list := flat(Color(0.015,0.04,0.06,0.9),Color(0.3,0.75,0.85,0.3),1,8,Vector4(8,6,8,6))
	var menu_panel := flat(Color(0.02,0.05,0.075,0.96),edge,1,16,Vector4(36,28,36,30))
	menu_panel.shadow_color = Color(0,0,0,0.55)
	menu_panel.shadow_size = 16
	var styles := {
		&"menu_panel": menu_panel, &"panel": panel, &"list_panel": list,
		&"list_focus": outline(look.accent,1,0,5),
		&"list_selected": flat(Color(0.12,0.42,0.5),bright,1,5,Vector4(6,2,6,2)),
		&"key_badge": flat(Color(0.02,0.06,0.08,0.95),edge,1,4,Vector4(6,1,6,1)),
		&"tile_backing": flat(Color(0.015,0.045,0.07,0.86),Color.TRANSPARENT,0,16),
		&"tile_focus": outline(bright,2,6,18),
		&"card_backing": flat(Color(0.012,0.035,0.055,0.9),Color.TRANSPARENT,0,22),
		&"bar_back": flat(Color(0.015,0.04,0.06,1),edge,1,4,Vector4(0,0,0,0)),
		&"bar_fill": flat(Color(0.3,0.78,0.88),Color.TRANSPARENT,0,4,Vector4(0,0,0,0)),
		&"primary_normal": flat(Color(0.3,0.78,0.88),Color(0.75,0.98,1),1,8,Vector4(20,6,20,6)),
		&"primary_hover": flat(Color(0.45,0.88,0.96),Color(0.85,1,1),1,8,Vector4(20,6,20,6)),
		&"primary_pressed": flat(Color(0.18,0.52,0.6),Color(0.75,0.98,1),1,8,Vector4(20,6,20,6)),
		&"primary_disabled": flat(Color(0.1,0.22,0.26,0.8),Color(0.25,0.4,0.45),1,8,Vector4(20,6,20,6)),
	}
	styles.merge(panel_styles(edge,bright))
	for role in styles: look.styles[role] = save(styles[role],"%s%s/styles/%s.tres" % [DIR,colour,role])
	var gradient := Gradient.new()
	gradient.set_color(0,look.glow)
	gradient.set_color(1,Color(look.glow,0))
	var glow := GradientTexture2D.new()
	glow.gradient = gradient
	glow.width = 256
	glow.height = 128
	glow.fill = GradientTexture2D.FILL_RADIAL
	glow.fill_from = Vector2(0.2,0.5)
	glow.fill_to = Vector2(0.78,0.5)
	save(glow,DIR+colour+"/tile_glow.tres")
	look.theme = save(theme(edge,bright,list,body,look),DIR+colour+"/theme.tres")
	look.tile_frame = load(DIR+colour+"/tile_frame.png")
	look.card_frames = {&"cyborgs": load(DIR+colour+"/card_frame_cyborgs.png"),
		&"arthurian_knights": load(DIR+colour+"/card_frame_knights.png"),
		&"neutral": load(DIR+colour+"/card_frame_neutral.png")}
	return look

## The Hotkeys and Gameplay panels' styles in the look (MenuLook.adopt, when the menu opens them), each the size of
## the panel's own style it stands for: the same content margins, so nothing in the panels moves.
func panel_styles(edge: Color, bright: Color) -> Dictionary:
	var hotkeys := flat(Color(0.02,0.055,0.08,0.97),edge,1,14,Vector4(26,26,26,26))
	var preferences := flat(Color(0.02,0.055,0.08,0.97),edge,1,14,Vector4(30,30,30,30))
	for box in [hotkeys,preferences]:
		box.shadow_color = Color(0,0,0,0.55)
		box.shadow_size = 16
	var title_button := flat(Color(0.04,0.1,0.14,1),edge,0,0,Vector4(6,4,6,4))
	title_button.border_width_bottom = 1
	return {
		&"hotkeys_panel": hotkeys, &"preferences_panel": preferences,
		&"hotkeys_list": flat(Color(0.015,0.04,0.06,0.9),Color(0.3,0.75,0.85,0.3),1,6,Vector4(4,4,4,4)),
		&"hotkeys_list_selected": flat(Color(0.12,0.42,0.5),bright,1,4,Vector4(6,0,6,0)),
		&"hotkeys_card": flat(Color(0.012,0.035,0.055,0.95),edge,1,10,Vector4(12,12,12,12)),
		&"hotkeys_title_button": title_button,
		&"key_button": flat(Color(0.02,0.06,0.08,0.95),edge,1,4,Vector4(8,0,8,0)),
		&"key_hover": flat(Color(0.07,0.2,0.26,1),bright,1,4,Vector4(8,0,8,0)),
		&"key_listening": flat(Color(0.12,0.42,0.5),bright,2,4,Vector4(8,0,8,0)),
		&"key_chosen": outline(bright,3,3,4),
		&"key_corner_badge": flat(Color(0.01,0.03,0.045,0.82),Color.TRANSPARENT,0,0,Vector4(4,0,4,0)),
	}

## The HUD's theme, copied, with the look's buttons, fields, lists, text and font.
func theme(edge: Color, bright: Color, list: StyleBox, body: Font, look: MenuLook) -> Theme:
	var buttons := {
		"normal": flat(Color(0.04,0.1,0.14,0.9),edge,1,7,Vector4(12,5,12,5)),
		"hover": flat(Color(0.07,0.2,0.26,0.95),bright,1,7,Vector4(12,5,12,5)),
		"pressed": flat(Color(0.22,0.62,0.72),Color(0.65,0.96,1),1,7,Vector4(12,5,12,5)),
		"disabled": flat(Color(0.03,0.06,0.08,0.7),Color(0.25,0.35,0.4,0.4),1,7,Vector4(12,5,12,5)),
		"focus": outline(bright,1,2,8),
	}
	var button_text := tint(Color(0.8,0.9,0.94))
	var pressed_text := look.primary_text
	var disabled_text := tint(Color(0.35,0.45,0.5))
	var popup := flat(Color(0.02,0.055,0.08,0.97),edge,1,6,Vector4(6,6,6,6))
	var result: Theme = load(BASE_THEME).duplicate(true)
	for type in ["Button","OptionButton","CheckBox"]:
		if type != "CheckBox":
			for state in buttons: result.set_stylebox(state,type,buttons[state])
			result.set_stylebox("hover_pressed",type,buttons.pressed)
		result.set_color("font_color",type,button_text)
		result.set_color("font_focus_color",type,button_text)
		result.set_color("font_hover_color",type,look.text)
		result.set_color("font_pressed_color",type,pressed_text)
		result.set_color("font_hover_pressed_color",type,pressed_text)
		result.set_color("font_disabled_color",type,disabled_text)
	result.set_stylebox("normal","LineEdit",list)
	result.set_stylebox("focus","LineEdit",flat(Color(0.015,0.04,0.06,0.95),bright,1,8,Vector4(8,6,8,6)))
	result.set_stylebox("read_only","LineEdit",list)
	result.set_color("font_color","LineEdit",look.text)
	result.set_stylebox("panel","PopupMenu",popup)
	result.set_stylebox("hover","PopupMenu",flat(Color(0.12,0.42,0.5)))
	result.set_color("font_color","PopupMenu",button_text)
	result.set_color("font_hover_color","PopupMenu",look.text)
	result.set_stylebox("panel","TooltipPanel",popup)
	result.set_color("font_color","TooltipLabel",look.text)
	result.set_color("font_color","Label",look.text)
	result.set_stylebox("panel","ItemList",list)
	result.set_stylebox("focus","ItemList",StyleBoxEmpty.new())
	result.set_color("font_color","ItemList",button_text)
	result.set_color("font_selected_color","ItemList",pressed_text)
	result.set_stylebox("panel","Tree",list)
	result.set_stylebox("focus","Tree",StyleBoxEmpty.new())
	result.set_color("font_color","Tree",button_text)
	result.default_font = body
	result.default_font_size = 16
	return result
