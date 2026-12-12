extends SceneTree
## Makes the main menu's skin options (docs/MENU_SKINS.md) from the art scripts/tools/make_menu_skin_art.py draws:
## assets/ui/menu_skins/<skin>/<skin>.tres, each a MenuSkin (scripts/ui/menu_skin.gd). Run it after the art, and after
## Godot has imported the art:
##
##   python3 scripts/tools/make_menu_skin_art.py
##   godot --headless --path . --import
##   godot --headless --path . --script res://scripts/tools/build_menu_skins.gd
##
## Each skin starts from the HUD's theme (assets/ui/supply_lines_theme.tres) for anything it doesn't restyle.

const BASE_THEME := "res://assets/ui/supply_lines_theme.tres"
const DIR := "res://assets/ui/menu_skins/"
const FONTS := "res://assets/fonts/"

func _initialize() -> void:
	var failed := false
	for skin_id in ["rail_yard","brass_and_glass","field_map","command_glass"]:
		var skin: MenuSkin = call(skin_id)
		var path: String = DIR+skin_id+"/"+skin_id+".tres"
		var error := ResourceSaver.save(skin,path)
		print("%s %s" % ["saved" if error == OK else "FAILED",path])
		failed = failed or error != OK
	quit(1 if failed else 0)

# --- helpers --------------------------------------------------------------------------------------------------------

func art(skin_id: String, file: String) -> Texture2D:
	return load(DIR+skin_id+"/"+file+".png")

func boxed(texture: Texture2D, margin: Vector4, content: Vector4, tile := false) -> StyleBoxTexture:
	var box := StyleBoxTexture.new()
	box.texture = texture
	box.texture_margin_left = margin.x
	box.texture_margin_top = margin.y
	box.texture_margin_right = margin.z
	box.texture_margin_bottom = margin.w
	box.content_margin_left = content.x
	box.content_margin_top = content.y
	box.content_margin_right = content.z
	box.content_margin_bottom = content.w
	if tile:
		box.axis_stretch_horizontal = StyleBoxTexture.AXIS_STRETCH_MODE_TILE_FIT
		box.axis_stretch_vertical = StyleBoxTexture.AXIS_STRETCH_MODE_TILE_FIT
	return box

## A flat box. `cut` > 0 cuts the top-left and bottom-right corners off at 45 degrees instead of rounding all four
## by `radius`.
func flat(bg: Color, border := Color.TRANSPARENT, width := 0, radius := 0, cut := 0, content := Vector4(8,4,8,4)) -> StyleBoxFlat:
	var box := StyleBoxFlat.new()
	box.bg_color = bg
	box.draw_center = bg.a > 0
	box.border_color = border
	box.set_border_width_all(width)
	if cut > 0:
		box.corner_detail = 1
		box.corner_radius_top_left = cut
		box.corner_radius_bottom_right = cut
	else:
		box.set_corner_radius_all(radius)
	box.content_margin_left = content.x
	box.content_margin_top = content.y
	box.content_margin_right = content.z
	box.content_margin_bottom = content.w
	return box

func outline(colour: Color, width: int, grow: int, radius := 0, cut := 0) -> StyleBoxFlat:
	var box := flat(Color.TRANSPARENT,colour,width,radius,cut)
	box.set_expand_margin_all(grow)
	return box

func font(file: String, weight := 0, spacing := 0, embolden := 0.0) -> FontVariation:
	var variation := FontVariation.new()
	variation.base_font = load(FONTS+file)
	if weight > 0: variation.variation_opentype = {TextServerManager.get_primary_interface().name_to_tag("wght"): weight}
	variation.spacing_glyph = spacing
	variation.variation_embolden = embolden
	return variation

## The HUD's theme, copied, with the skin's buttons, fields, lists and colours.
func theme_for(buttons: Dictionary, field: StyleBox, field_focus: StyleBox, popup: StyleBox, popup_hover: StyleBox,
		tooltip: StyleBox, list: StyleBox, text: Color, button_text: Color, pressed_text: Color, disabled_text: Color,
		body_font: Font = null) -> Theme:
	var theme: Theme = load(BASE_THEME).duplicate(true)
	for type in ["Button","OptionButton","CheckBox"]:
		if type != "CheckBox":
			for state in ["normal","hover","pressed","disabled","focus"]:
				theme.set_stylebox(state,type,buttons[state])
			theme.set_stylebox("hover_pressed",type,buttons["pressed"])
		theme.set_color("font_color",type,button_text)
		theme.set_color("font_focus_color",type,button_text)
		theme.set_color("font_hover_color",type,text)
		theme.set_color("font_pressed_color",type,pressed_text)
		theme.set_color("font_hover_pressed_color",type,pressed_text)
		theme.set_color("font_disabled_color",type,disabled_text)
	theme.set_stylebox("normal","LineEdit",field)
	theme.set_stylebox("focus","LineEdit",field_focus)
	theme.set_stylebox("read_only","LineEdit",field)
	theme.set_color("font_color","LineEdit",text)
	theme.set_stylebox("panel","PopupMenu",popup)
	theme.set_stylebox("hover","PopupMenu",popup_hover)
	theme.set_color("font_color","PopupMenu",button_text)
	theme.set_color("font_hover_color","PopupMenu",text)
	theme.set_stylebox("panel","TooltipPanel",tooltip)
	theme.set_color("font_color","TooltipLabel",text)
	theme.set_color("font_color","Label",text)
	theme.set_stylebox("panel","ItemList",list)
	theme.set_stylebox("focus","ItemList",StyleBoxEmpty.new())
	theme.set_color("font_color","ItemList",button_text)
	theme.set_color("font_selected_color","ItemList",pressed_text)
	theme.set_stylebox("panel","Tree",list)
	theme.set_stylebox("focus","Tree",StyleBoxEmpty.new())
	theme.set_color("font_color","Tree",button_text)
	if body_font != null: theme.default_font = body_font
	return theme

func primaries(skin: MenuSkin, boxes: Array) -> void:
	for i in 4: skin.styles[StringName("primary_"+["normal","hover","pressed","disabled"][i])] = boxes[i]

# --- the skins ------------------------------------------------------------------------------------------------------

## Rail Yard: riveted gunmetal plate, chamfered corners, stencil type and safety amber, after the rail yards and depots
## the game is about.
func rail_yard() -> MenuSkin:
	var id := "rail_yard"
	var skin := MenuSkin.new()
	skin.title = "Rail Yard"
	skin.description = "Riveted gunmetal plate with chamfered corners, stencilled type and safety amber, like the rail yards and depots of the game. Main actions are hazard-striped amber plates."
	skin.accent = Color(0.96,0.67,0.17)
	skin.accent_lit = Color(1,0.86,0.48)
	skin.text = Color(0.93,0.93,0.9)
	skin.muted = Color(0.66,0.68,0.68)
	skin.rule = Color(0.96,0.67,0.17,0.45)
	skin.glow = Color(1,0.6,0.12,0.4)
	skin.primary_text = Color(0.09,0.08,0.06)
	skin.display_font = font("bigshouldersstencildisplay/BigShouldersStencilDisplay-Variable.ttf",800,2)
	skin.title_font = font("bigshouldersstencildisplay/BigShouldersStencilDisplay-Variable.ttf",900,10)
	var panel := boxed(art(id,"panel"),Vector4(28,28,28,28),Vector4(32,26,32,26))
	var list := boxed(art(id,"list"),Vector4(10,10,10,10),Vector4(8,6,8,6))
	var buttons := {
		"normal": boxed(art(id,"button_normal"),Vector4(10,10,10,10),Vector4(12,5,12,5)),
		"hover": boxed(art(id,"button_hover"),Vector4(10,10,10,10),Vector4(12,5,12,5)),
		"pressed": boxed(art(id,"button_pressed"),Vector4(10,10,10,10),Vector4(12,6,12,4)),
		"disabled": boxed(art(id,"button_disabled"),Vector4(10,10,10,10),Vector4(12,5,12,5)),
		"focus": outline(skin.accent,1,2,0,6),
	}
	skin.styles = {
		&"menu_panel": panel, &"panel": panel, &"list_panel": list,
		&"list_focus": outline(skin.accent,1,0,0,4),
		&"list_selected": flat(Color(0.36,0.25,0.06),skin.accent,1,0,4,Vector4(6,2,6,2)),
		&"key_badge": boxed(art(id,"key_badge"),Vector4(8,8,8,8),Vector4(7,2,7,2)),
		&"tile_backing": flat(Color(0.075,0.08,0.085,0.95),Color.TRANSPARENT,0,0,12),
		&"tile_focus": outline(skin.accent,2,6,0,16),
		&"card_backing": flat(Color(0.06,0.065,0.07,0.95),Color.TRANSPARENT,0,0,16),
	}
	primaries(skin,[
		boxed(art(id,"primary_normal"),Vector4(16,12,16,12),Vector4(20,6,20,6)),
		boxed(art(id,"primary_hover"),Vector4(16,12,16,12),Vector4(20,6,20,6)),
		boxed(art(id,"primary_pressed"),Vector4(16,12,16,12),Vector4(20,7,20,5)),
		boxed(art(id,"primary_disabled"),Vector4(16,12,16,12),Vector4(20,6,20,6))])
	var popup := flat(Color(0.09,0.095,0.1,0.98),Color(0.4,0.42,0.44),1,0,6,Vector4(6,6,6,6))
	skin.theme = theme_for(buttons,list,boxed(art(id,"list"),Vector4(10,10,10,10),Vector4(8,6,8,6)),popup,
		flat(Color(0.36,0.25,0.06),Color.TRANSPARENT,0,0,0),popup,list,skin.text,Color(0.86,0.87,0.85),
		Color(1,0.9,0.6),Color(0.42,0.43,0.43))
	skin.tile_frame = art(id,"tile_frame")
	skin.tile_frame_margins = Vector4i(40,40,40,40)
	skin.card_frames = {&"cyborgs": art(id,"card_frame_cyborgs"), &"arthurian_knights": art(id,"card_frame_knights"),
		&"neutral": art(id,"card_frame_neutral")}
	skin.card_frame_margins = Vector4i(56,56,56,56)
	return skin

## Brass & Glass: polished brass bezels with screw heads round smoked glass, engraved capitals: an instrument panel.
func brass_and_glass() -> MenuSkin:
	var id := "brass_and_glass"
	var skin := MenuSkin.new()
	skin.title = "Brass & Glass"
	skin.description = "Polished brass bezels held by screws round panes of smoked glass, with engraved capitals: a locomotive's gauges or a field instrument. Main actions are brass plates."
	skin.accent = Color(0.95,0.79,0.47)
	skin.accent_lit = Color(1,0.93,0.74)
	skin.text = Color(0.95,0.92,0.84)
	skin.muted = Color(0.72,0.68,0.6)
	skin.rule = Color(0.85,0.66,0.32,0.55)
	skin.glow = Color(1,0.7,0.3,0.42)
	skin.primary_text = Color(0.14,0.09,0.03)
	skin.display_font = font("cinzel/Cinzel-Variable.ttf",700,1)
	skin.title_font = font("cinzel/Cinzel-Variable.ttf",900,8)
	var panel := boxed(art(id,"panel"),Vector4(26,26,26,26),Vector4(30,24,30,24))
	var list := boxed(art(id,"list"),Vector4(12,12,12,12),Vector4(8,6,8,6))
	var buttons := {
		"normal": boxed(art(id,"button_normal"),Vector4(12,12,12,12),Vector4(14,5,14,5)),
		"hover": boxed(art(id,"button_hover"),Vector4(12,12,12,12),Vector4(14,5,14,5)),
		"pressed": boxed(art(id,"button_pressed"),Vector4(12,12,12,12),Vector4(14,5,14,5)),
		"disabled": boxed(art(id,"button_disabled"),Vector4(12,12,12,12),Vector4(14,5,14,5)),
		"focus": outline(skin.accent,1,2,9),
	}
	skin.styles = {
		&"menu_panel": panel, &"panel": panel, &"list_panel": list,
		&"list_focus": outline(skin.accent,1,0,6),
		&"list_selected": flat(Color(0.33,0.24,0.1),skin.accent,1,4,0,Vector4(6,2,6,2)),
		&"key_badge": boxed(art(id,"key_badge"),Vector4(8,8,8,8),Vector4(7,2,7,2)),
		&"tile_backing": flat(Color(0.04,0.045,0.05,0.93),Color.TRANSPARENT,0,16),
		&"tile_focus": outline(skin.accent,2,6,20),
		&"card_backing": flat(Color(0.035,0.04,0.045,0.94),Color.TRANSPARENT,0,18),
	}
	primaries(skin,[
		boxed(art(id,"primary_normal"),Vector4(14,14,14,14),Vector4(20,6,20,6)),
		boxed(art(id,"primary_hover"),Vector4(14,14,14,14),Vector4(20,6,20,6)),
		boxed(art(id,"primary_pressed"),Vector4(14,14,14,14),Vector4(20,6,20,6)),
		boxed(art(id,"primary_disabled"),Vector4(14,14,14,14),Vector4(20,6,20,6))])
	var popup := flat(Color(0.05,0.055,0.06,0.98),Color(0.7,0.55,0.28),1,6,0,Vector4(6,6,6,6))
	skin.theme = theme_for(buttons,list,list,popup,flat(Color(0.33,0.24,0.1),Color.TRANSPARENT,0,3),popup,list,
		skin.text,Color(0.9,0.84,0.7),Color(0.14,0.09,0.03),Color(0.45,0.4,0.32))
	skin.tile_frame = art(id,"tile_frame")
	skin.tile_frame_margins = Vector4i(36,36,36,36)
	skin.card_frames = {&"cyborgs": art(id,"card_frame_cyborgs"), &"arthurian_knights": art(id,"card_frame_knights"),
		&"neutral": art(id,"card_frame_neutral")}
	skin.card_frame_margins = Vector4i(48,48,48,48)
	return skin

## Field Map: blueprint paper with a ruled grid, white rules with survey marks at the corners and red marker for the
## main actions: the planning table where supply lines are drawn.
func field_map() -> MenuSkin:
	var id := "field_map"
	var skin := MenuSkin.new()
	skin.title = "Field Map"
	skin.description = "Blueprint paper ruled in a grid, white rules with survey marks at the corners, condensed draughtsman's capitals and red marker for the main actions: the planning table where supply lines are drawn."
	skin.accent = Color(0.94,0.97,1)
	skin.accent_lit = Color(1,0.66,0.5)
	skin.text = Color(0.93,0.96,1)
	skin.muted = Color(0.62,0.72,0.82)
	skin.rule = Color(0.85,0.92,1,0.5)
	skin.glow = Color(0.45,0.72,1,0.35)
	skin.primary_text = Color(1,1,1)
	skin.display_font = font("barlowcondensed/BarlowCondensed-Bold.ttf",0,3)
	skin.title_font = font("barlowcondensed/BarlowCondensed-Bold.ttf",0,14)
	var panel := boxed(art(id,"panel"),Vector4(20,20,20,20),Vector4(28,24,28,24),true)
	var list := boxed(art(id,"list"),Vector4(12,12,12,12),Vector4(10,8,10,8))
	var buttons := {
		"normal": boxed(art(id,"button_normal"),Vector4(8,8,8,8),Vector4(12,5,12,5)),
		"hover": boxed(art(id,"button_hover"),Vector4(8,8,8,8),Vector4(12,5,12,5)),
		"pressed": boxed(art(id,"button_pressed"),Vector4(8,8,8,8),Vector4(12,5,12,5)),
		"disabled": boxed(art(id,"button_disabled"),Vector4(8,8,8,8),Vector4(12,5,12,5)),
		"focus": outline(Color(1,0.66,0.5),1,3),
	}
	var navy := Color(0.055,0.14,0.24)
	skin.styles = {
		&"menu_panel": panel, &"panel": panel, &"list_panel": list,
		&"list_focus": outline(skin.accent,1,0),
		&"list_selected": flat(Color(0.85,0.31,0.18),Color(0.94,0.97,1),1,0,0,Vector4(6,2,6,2)),
		&"key_badge": boxed(art(id,"key_badge"),Vector4(8,8,8,8),Vector4(7,2,7,2)),
		&"tile_backing": flat(Color(navy,0.92)),
		&"tile_focus": outline(Color(1,0.66,0.5),2,8),
		&"card_backing": flat(Color(navy.darkened(0.25),0.94)),
	}
	primaries(skin,[
		boxed(art(id,"primary_normal"),Vector4(8,8,8,8),Vector4(18,6,18,6)),
		boxed(art(id,"primary_hover"),Vector4(8,8,8,8),Vector4(18,6,18,6)),
		boxed(art(id,"primary_pressed"),Vector4(8,8,8,8),Vector4(18,6,18,6)),
		boxed(art(id,"primary_disabled"),Vector4(8,8,8,8),Vector4(18,6,18,6))])
	var popup := flat(Color(navy,0.98),Color(0.85,0.92,1,0.7),1,0,0,Vector4(6,6,6,6))
	skin.theme = theme_for(buttons,list,list,popup,flat(Color(0.85,0.31,0.18)),popup,list,skin.text,
		Color(0.88,0.93,1),navy,Color(0.45,0.52,0.6),font("barlowcondensed/BarlowCondensed-SemiBold.ttf",0,1))
	skin.theme.default_font_size = 16
	skin.tile_frame = art(id,"tile_frame")
	skin.tile_frame_margins = Vector4i(30,30,30,30)
	skin.card_frames = {&"cyborgs": art(id,"card_frame_cyborgs"), &"arthurian_knights": art(id,"card_frame_knights"),
		&"neutral": art(id,"card_frame_neutral")}
	skin.card_frame_margins = Vector4i(30,30,30,30)
	skin.frames_tile = true
	return skin

## Command Glass: dark tinted glass with corners cut away and luminous cyan brackets, a tactical display's look.
func command_glass() -> MenuSkin:
	var id := "command_glass"
	var skin := MenuSkin.new()
	skin.title = "Command Glass"
	skin.description = "Dark tinted glass with two corners cut away, thin luminous edges and bright brackets, and squared technical capitals: a command console's tactical display."
	skin.accent = Color(0.45,0.87,0.95)
	skin.accent_lit = Color(0.82,0.98,1)
	skin.text = Color(0.9,0.96,0.98)
	skin.muted = Color(0.6,0.72,0.78)
	skin.rule = Color(0.35,0.84,0.93,0.5)
	skin.glow = Color(0.3,0.85,1,0.35)
	skin.primary_text = Color(0.02,0.08,0.1)
	skin.display_font = font("rajdhani/Rajdhani-Bold.ttf",0,3)
	skin.title_font = font("rajdhani/Rajdhani-Bold.ttf",0,14)
	var edge := Color(0.3,0.75,0.85,0.5)
	var panel := flat(Color(0.02,0.055,0.08,0.84),edge,1,0,14,Vector4(30,24,30,24))
	var list := flat(Color(0.015,0.04,0.06,0.9),Color(0.3,0.75,0.85,0.3),1,0,8,Vector4(8,6,8,6))
	var buttons := {
		"normal": flat(Color(0.04,0.1,0.14,0.9),edge,1,0,7,Vector4(12,5,12,5)),
		"hover": flat(Color(0.07,0.2,0.26,0.95),Color(0.55,0.93,1),1,0,7,Vector4(12,5,12,5)),
		"pressed": flat(Color(0.22,0.62,0.72),Color(0.65,0.96,1),1,0,7,Vector4(12,5,12,5)),
		"disabled": flat(Color(0.03,0.06,0.08,0.7),Color(0.25,0.35,0.4,0.4),1,0,7,Vector4(12,5,12,5)),
		"focus": outline(Color(0.55,0.93,1),1,2,0,8),
	}
	skin.styles = {
		&"menu_panel": panel, &"panel": panel, &"list_panel": list,
		&"list_focus": outline(skin.accent,1,0,0,5),
		&"list_selected": flat(Color(0.12,0.42,0.5),Color(0.55,0.93,1),1,0,5,Vector4(6,2,6,2)),
		&"key_badge": flat(Color(0.02,0.06,0.08,0.95),edge,1,0,4,Vector4(6,1,6,1)),
		&"tile_backing": flat(Color(0.015,0.045,0.07,0.86),Color.TRANSPARENT,0,0,16),
		&"tile_focus": outline(Color(0.55,0.93,1),2,6,0,18),
		&"card_backing": flat(Color(0.012,0.035,0.055,0.9),Color.TRANSPARENT,0,0,22),
	}
	primaries(skin,[
		flat(Color(0.3,0.78,0.88),Color(0.75,0.98,1),1,0,8,Vector4(20,6,20,6)),
		flat(Color(0.45,0.88,0.96),Color(0.85,1,1),1,0,8,Vector4(20,6,20,6)),
		flat(Color(0.18,0.52,0.6),Color(0.75,0.98,1),1,0,8,Vector4(20,6,20,6)),
		flat(Color(0.1,0.22,0.26,0.8),Color(0.25,0.4,0.45),1,0,8,Vector4(20,6,20,6))])
	var popup := flat(Color(0.02,0.055,0.08,0.97),edge,1,0,6,Vector4(6,6,6,6))
	skin.theme = theme_for(buttons,list,flat(Color(0.015,0.04,0.06,0.95),Color(0.55,0.93,1),1,0,8,Vector4(8,6,8,6)),
		popup,flat(Color(0.12,0.42,0.5)),popup,list,skin.text,Color(0.8,0.9,0.94),Color(0.02,0.08,0.1),
		Color(0.35,0.45,0.5),font("rajdhani/Rajdhani-SemiBold.ttf",0,0))
	skin.theme.default_font_size = 16
	skin.tile_frame = art(id,"tile_frame")
	skin.tile_frame_margins = Vector4i(40,40,40,40)
	skin.card_frames = {&"cyborgs": art(id,"card_frame_cyborgs"), &"arthurian_knights": art(id,"card_frame_knights"),
		&"neutral": art(id,"card_frame_neutral")}
	skin.card_frame_margins = Vector4i(56,56,56,56)
	return skin
