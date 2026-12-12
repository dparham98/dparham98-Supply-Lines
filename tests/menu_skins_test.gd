extends SceneTree
# Headless: the main menu's skin options (docs/MENU_SKINS.md). Each skin loads with its own theme, fonts, frames and
# a style for every role the menu's scenes use; laid over the real menu it restyles the panels, the tiles' frames, the
# faction cards' frames for each faction, each screen's main action, the fonts and the gold; and the gallery steps
# through them, rebuilding the menu each time, with the menu still working underneath.
const Preview := preload("res://scripts/ui/menu_skin_preview.gd")
const GALLERY := "res://scenes/ui/menu_skin_gallery.tscn"
const ROLES: Array[StringName] = [&"menu_panel",&"panel",&"list_panel",&"list_focus",&"list_selected",&"key_badge",
	&"tile_backing",&"tile_focus",&"card_backing",&"primary_normal",&"primary_hover",&"primary_pressed",&"primary_disabled"]
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
func frames(gallery: Node) -> void:
	for i in 3: await process_frame
func run() -> void:
	root.size = Vector2i(1600,900)
	change_scene_to_file(GALLERY)
	for i in 10: await process_frame
	var gallery: Node = current_scene
	if not check(gallery != null and gallery.skins.size() == 4,"The gallery offers four skins"): return
	var titles := {}
	for skin: MenuSkin in gallery.skins:
		titles[skin.title] = true
		if not check(skin.theme != null and skin.display_font != null and skin.title_font != null and skin.description != "","%s needs a theme, fonts and a description" % skin.title): return
		for role in ROLES:
			if not check(skin.styles.has(role) and skin.styles[role] != null,"%s has no %s style" % [skin.title,role]): return
		if not check(skin.tile_frame != null and skin.card_frame(&"cyborgs") != skin.card_frame(&"arthurian_knights") and skin.card_frame(&"unknown") == skin.card_frames[&"neutral"],"%s frames the tiles, and each faction's card its own way" % skin.title): return
		var base: FontVariation = skin.display_font
		if not check(base.base_font is FontFile and base.base_font.get_font_name() != "","%s's display font loads: %s" % [skin.title,base.base_font]): return
		if not check(skin.theme.get_stylebox("normal","Button") != load("res://assets/ui/supply_lines_theme.tres").get_stylebox("normal","Button"),"%s restyles the buttons" % skin.title): return
	if not check(titles.size() == 4,"Each skin has its own name"): return
	# Current first, as the menu is now.
	var menu: Control = gallery.get_child(0)
	var hud_frame: Texture2D = load("res://assets/ui/hud_frame.png")
	if not check(menu.name == "MainMenu" and gallery.get_node("%Skins").item_count == 5 and gallery.get_node("%Skins").selected == 0,"The gallery opens on the menu as it is"): return
	if not check(menu.get_node("%VsAITile/Frame/Cyborgs/Left").texture == hud_frame,"Unskinned, the tiles keep the HUD's frame"): return
	for index in range(1,5):
		gallery.show_skin(index)
		await frames(gallery)
		menu = gallery.get_child(0)
		var skin: MenuSkin = gallery.skins[index-1]
		if not check(gallery.get_child_count() == 2 and menu.name == "MainMenu" and menu.theme == skin.theme,"%s: one menu, in the skin's theme" % skin.title): return
		var tile: NinePatchRect = menu.get_node("%VsAITile/Frame/Cyborgs/Left")
		if not check(tile.texture == skin.tile_frame and tile.patch_margin_left == skin.tile_frame_margins.x and tile.patch_margin_right == 0,"%s frames the tiles" % skin.title): return
		if not check(menu.get_node("%VsAITile").title_color == skin.accent,"%s colours the tile titles" % skin.title): return
		if not check(menu.get_node("%Start").get_theme_stylebox("normal") == skin.styles[&"primary_normal"] and menu.get_node("%FindMatch").get_theme_stylebox("hover") == skin.styles[&"primary_hover"],"%s marks each screen's main action" % skin.title): return
		if not check(menu.get_node("Center/Skirmish/Body/Settings").get_theme_stylebox("panel") == skin.styles[&"panel"],"%s restyles the panels" % skin.title): return
		if not check(menu.get_node("Center/Skirmish/Header/Title").get_theme_font("font") == skin.display_font and menu.get_node("Center/Skirmish/Header/Title").get_theme_color("font_color") == skin.accent,"%s sets the titles' font and colour" % skin.title): return
		# The cards: the Cyborgs' frame for the Cyborgs, the Knights' for the Knights.
		var card: Control = menu.get_node("%SkirmishCard")
		var cyborg_half: NinePatchRect = card.get_node("%Frame/Cyborgs/Left")
		var knight_half: NinePatchRect = card.get_node("%Frame/Knights/Left")
		if not check(cyborg_half.texture == skin.card_frame(&"cyborgs") and knight_half.texture == skin.card_frame(&"arthurian_knights"),"%s frames each faction's card its own way" % skin.title): return
		if not check(card.get_node("Backing").get_theme_stylebox("panel") == skin.styles[&"card_backing"],"%s backs the cards" % skin.title): return
		var opponent: NinePatchRect = menu.get_node("%LadderOpponent/Frame/Cyborgs/Left")
		if not check(opponent.texture == skin.card_frame(&"neutral"),"%s gives an opponent not found yet the neutral frame" % skin.title): return
		# The menu still works under the skin.
		menu.show_screen("Ladder",true)
		await frames(gallery)
		if not check(menu.screen == "Ladder" and menu.get_node("%Ladder").visible,"%s: the menu still changes screens" % skin.title): return
	# Page Down steps on and wraps to Current.
	var event := InputEventKey.new()
	event.keycode = KEY_PAGEDOWN
	event.pressed = true
	gallery._unhandled_key_input(event)
	await frames(gallery)
	menu = gallery.get_child(0)
	if not check(gallery.get_node("%Skins").selected == 0 and menu.get_node("%VsAITile/Frame/Cyborgs/Left").texture == hud_frame,"Page Down from the last skin goes back to the menu as it is"): return
	print("MENU_SKINS_TEST_PASSED")
	quit(0)
