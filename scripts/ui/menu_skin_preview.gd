extends RefCounted
## Lays a MenuSkin (scripts/ui/menu_skin.gd) over the real main menu, so its options can be seen on the real screens
## (docs/MENU_SKINS.md): scenes/ui/menu_skin_gallery.tscn and the pictures in docs/images/menu_skin_*.jpg use it. It is
## a preview: the menu's scenes keep their own look, and the skin chosen will be saved into them instead.
##
## The menu's styles, fonts and colours are found by what they are in the scenes: a style or font by its id there
## (panel, list_selected, display_font...), a colour by being the menu's gold, cream or grey.

const DecoFrame := preload("res://scripts/ui/deco_frame.gd")
const MenuTile := preload("res://scripts/ui/menu_tile.gd")
const FactionCard := preload("res://scripts/ui/faction_card.gd")
const STYLE_NAMES: Array[StringName] = [&"panel",&"normal",&"hover",&"pressed",&"disabled",&"focus",&"selected",
	&"selected_focus",&"hover_pressed",&"background",&"fill"]
## Each screen's main action.
const PRIMARY: Array[String] = ["Start","FindMatch","CreateGame","LobbyStart","WatchReplay"]
const GOLDS: Array[Color] = [Color(0.95,0.7,0.3),Color(0.85,0.69,0.4),Color(0.855,0.69,0.4),Color(0.72,0.52,0.26)]
const CREAM := Color(0.96,0.94,0.83)
const GREY := Color(0.75,0.72,0.62)
const HUD_THEME := "res://assets/ui/supply_lines_theme.tres"

static func apply(root: Control, skin: MenuSkin) -> void:
	var hud_theme: Theme = load(HUD_THEME)
	_visit(root,skin,hud_theme)

static func _visit(node: Node, skin: MenuSkin, hud_theme: Theme) -> void:
	if node is Control: _restyle(node,skin,hud_theme)
	for child in node.get_children(): _visit(child,skin,hud_theme)

static func _restyle(control: Control, skin: MenuSkin, hud_theme: Theme) -> void:
	if control.theme == hud_theme: control.theme = skin.theme
	for name in STYLE_NAMES:
		if not control.has_theme_stylebox_override(name): continue
		var id := _role(control.get_theme_stylebox(name))
		if skin.styles.has(id): control.add_theme_stylebox_override(name,skin.styles[id])
	if control is Button and control.name in PRIMARY:
		for state in ["normal","hover","pressed","disabled"]:
			control.add_theme_stylebox_override(state,skin.styles[StringName("primary_"+state)])
		control.add_theme_stylebox_override("hover_pressed",skin.styles[&"primary_pressed"])
		for colour in ["font_color","font_hover_color","font_pressed_color","font_focus_color","font_hover_pressed_color"]:
			control.add_theme_color_override(colour,skin.primary_text)
	if control.has_theme_font_override("font"):
		match _role(control.get_theme_font("font")):
			&"display_font": control.add_theme_font_override("font",skin.display_font)
			&"title_font": control.add_theme_font_override("font",skin.title_font)
	if control.has_theme_color_override("font_color"):
		control.add_theme_color_override("font_color",_recolour(control.get_theme_color("font_color"),skin))
	if _is_gold(control.modulate): control.modulate = Color(skin.accent,control.modulate.a)
	if control is ColorRect and control.name == "Rule": control.color = skin.rule
	if control is MenuTile:
		control.title_color = skin.accent
		control.lit_title_color = skin.accent_lit
		control.call("_update",true)
	if control is TextureRect and control.name == "Glow" and control.get_parent() is MenuTile:
		control.texture = _glow(skin.glow,control.texture)
	if control is DecoFrame: _frame(control,skin)

static func _role(resource: Resource) -> StringName:
	if resource == null: return &""
	var id := resource.get_scene_unique_id()
	return &"card_backing" if id == "backing" else StringName(id)

static func _is_gold(colour: Color) -> bool:
	for gold in GOLDS:
		if absf(colour.r-gold.r) < 0.03 and absf(colour.g-gold.g) < 0.03 and absf(colour.b-gold.b) < 0.03: return true
	return false

static func _recolour(colour: Color, skin: MenuSkin) -> Color:
	if _is_gold(colour): return Color(skin.accent,colour.a)
	if colour.is_equal_approx(CREAM): return skin.text
	if absf(colour.r-GREY.r) < 0.02 and absf(colour.g-GREY.g) < 0.02 and absf(colour.b-GREY.b) < 0.02: return skin.muted
	return colour

static func _glow(colour: Color, old: Texture2D) -> Texture2D:
	var glow: GradientTexture2D = old.duplicate()
	var gradient := Gradient.new()
	gradient.set_color(0,colour)
	gradient.set_color(1,Color(colour,0))
	glow.gradient = gradient
	return glow

## A deco frame's two halves (each a nine-patch, so a centre emblem keeps its shape) take the left and right halves of
## the skin's frame: the outer margins stay, the inner ones are 0 so the bars meet in the middle.
static func _frame(frame: Control, skin: MenuSkin) -> void:
	var card := frame.get_parent() is FactionCard
	for group in ["Cyborgs","Knights"]:
		var texture := skin.tile_frame
		var margins := skin.tile_frame_margins
		if card:
			# the Cyborgs' half also shows for an opponent not found yet, and for Random: neutral then
			var faction: StringName = frame.get_parent().faction
			texture = skin.card_frame(&"arthurian_knights" if group == "Knights" else faction)
			margins = skin.card_frame_margins
		var half := texture.get_width()/2
		for side in ["Left","Right"]:
			var patch: NinePatchRect = frame.get_node(group+"/"+side)
			patch.texture = texture
			patch.region_rect = Rect2(0 if side == "Left" else half,0,half,texture.get_height())
			patch.patch_margin_left = margins.x if side == "Left" else 0
			patch.patch_margin_right = margins.z if side == "Right" else 0
			patch.patch_margin_top = margins.y
			patch.patch_margin_bottom = margins.w
			var mode := NinePatchRect.AXIS_STRETCH_MODE_TILE_FIT if skin.frames_tile else NinePatchRect.AXIS_STRETCH_MODE_STRETCH
			patch.axis_stretch_horizontal = mode
			patch.axis_stretch_vertical = mode
