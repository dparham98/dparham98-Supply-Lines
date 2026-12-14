extends SceneTree
# Headless: the main menu's look, Command Glass, and its colour setting (docs/MENU_LOOK.md).
# - Each colour (teal, Cyborg red, gold) has the same files: a theme, a style for every role, the frames, the glow,
#   the shared fonts. No colour of one colour's palette is another's, so a screen can be told from its colours.
# - The menu's scenes are saved in teal: no HUD theme, HUD style or HUD gold left in them. The Hotkeys, Gameplay and
#   volume panels, which the pause menu shares in the game's look, take the menu's when it shows them.
# - Options' Menu colour changes the menu at once (panels, tiles, frames, titles, main actions, cards; a faction's
#   card keeps its faction's colour), is saved and read back, and goes back to teal file for file. The loading screen
#   opens in the colour chosen. This test keeps its own settings file, so the player's is never touched.
const MENU := "res://scenes/ui/main_menu.tscn"
const LOADING := "res://scenes/ui/loading_screen.tscn"
const TEST_SETTINGS := "user://menu_look_test_settings.cfg"
const ROLES: Array[StringName] = [&"menu_panel",&"panel",&"list_panel",&"list_focus",&"list_selected",&"key_badge",
	&"tile_backing",&"tile_focus",&"card_backing",&"bar_back",&"bar_fill",&"primary_normal",&"primary_hover",
	&"primary_pressed",&"primary_disabled"]
const HUD_GOLDS: Array[Color] = [Color(0.95,0.7,0.3),Color(0.85,0.69,0.4),Color(0.96,0.94,0.83),Color(0.75,0.72,0.62)]
var settings: Node

func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message)
	finish(1)
	return false
func finish(code: int) -> void:
	if settings != null:
		DirAccess.remove_absolute(ProjectSettings.globalize_path(TEST_SETTINGS))
		settings.path = settings.PATH
		settings.load_settings()
	quit(code)
func frames(count := 3) -> void:
	for i in count: await process_frame

## The colour folder a resource is from ("teal", "red", "gold"), or "" for a file outside the look.
func folder(resource: Resource) -> String:
	if resource == null or not resource.resource_path.begins_with(MenuLook.DIR): return ""
	return resource.resource_path.trim_prefix(MenuLook.DIR).get_slice("/",0)

func near(a: Color, b: Color) -> bool:
	return absf(a.r-b.r) < 0.004 and absf(a.g-b.g) < 0.004 and absf(a.b-b.b) < 0.004

## Every look file the controls under `root` use, by colour folder: theme, styles, textures.
func folders(root: Node) -> Dictionary:
	var seen := {}
	for control: Control in root.find_children("*","Control",true,false):
		var used: Array[Resource] = [control.theme]
		for name in MenuLook.STYLE_NAMES:
			if control.has_theme_stylebox_override(name): used.append(control.get_theme_stylebox(name))
		if control is TextureRect or control is NinePatchRect: used.append(control.texture)
		for resource in used:
			var id := folder(resource)
			if id != "": seen[id] = true
	return seen

func run() -> void:
	root.size = Vector2i(1600,900)
	settings = root.get_node_or_null("GameSettings")
	if not check(settings != null,"GameSettings should be an autoload"): return
	settings.path = TEST_SETTINGS
	DirAccess.remove_absolute(ProjectSettings.globalize_path(TEST_SETTINGS))
	settings.load_settings()
	if not check(settings.menu_colour == "teal","With no settings file, the menu is teal"): return
	# Every colour has every part, and its palette is its own.
	var looks: Array[MenuLook] = []
	for id in settings.MENU_COLOURS:
		var look := MenuLook.of(id)
		if not check(look != null and look.id == id and look.title == settings.MENU_COLOUR_NAMES[id],"The %s look loads" % id): return
		if not check(look.theme != null and folder(look.theme) == id and look.display_font != null and look.title_font != null,"%s has its theme and the fonts" % id): return
		var font: FontVariation = look.display_font
		if not check(font.base_font is FontFile and font.base_font.get_font_name() != "","%s's font loads" % id): return
		for role in ROLES:
			if not check(look.styles.has(role) and folder(look.styles[role]) == id,"%s has its own %s style" % [id,role]): return
		if not check(folder(look.tile_frame) == id and folder(look.card_frame(&"cyborgs")) == id and look.card_frame(&"cyborgs") != look.card_frame(&"arthurian_knights") and look.card_frame(&"unknown") == look.card_frames[&"neutral"],"%s frames the tiles and each faction's card" % id): return
		if not check(ResourceLoader.exists(MenuLook.DIR+id+"/tile_glow.tres"),"%s has a tile glow" % id): return
		looks.append(look)
	for look in looks:
		for other in looks:
			if other == look: continue
			for field in MenuLook.PALETTE:
				for other_field in MenuLook.PALETTE:
					if not check(not near(look.get(field),other.get(other_field)),"%s's %s is not %s's %s" % [look.id,field,other.id,other_field]): return
	# The menu, saved in teal.
	var menu: Control = load(MENU).instantiate()
	if not check(folders(menu).keys() == ["teal"],"The menu is saved in teal only: %s" % [folders(menu).keys()]): return
	for label: Label in menu.find_children("*","Label",true,false):
		if label.owner != menu or not label.has_theme_color_override("font_color"): continue
		for gold in HUD_GOLDS:
			if not check(not near(label.get_theme_color("font_color"),gold),"%s still has the HUD's colours" % label.name): return
	if not check(menu.theme.resource_path == MenuLook.DIR+"teal/theme.tres","The menu's theme is the look's"): return
	menu.free()
	# The menu opens in the player's colour, and Options changes it at once.
	change_scene_to_file(MENU)
	await frames(10)
	menu = current_scene
	if not check(menu != null and menu.name == "MainMenu","The main menu opens"): return
	var picker: OptionButton = menu.get_node("%MenuColour")
	if not check(picker.item_count == 3 and picker.selected == 0 and picker.is_visible_in_tree() == false,"Options offers three colours, teal chosen"): return
	menu.show_screen("Options")
	await frames()
	if not check(picker.is_visible_in_tree(),"The colour is chosen on the Options screen"): return
	# The Hotkeys, Gameplay and volume panels, the pause menu's too, take the menu's look here.
	var panels: Array[Control] = [menu.get_node("%HotkeySettings"),menu.get_node("%PreferencesPanel"),menu.get_node("%Volume")]
	for panel in panels:
		for control: Control in [panel]+panel.find_children("*","Control",true,false):
			if not check(control.theme == null or folder(control.theme) == "teal","%s has the menu's theme" % control.name): return
			for name in MenuLook.STYLE_NAMES:
				if control.has_theme_stylebox_override(name) and control.get_theme_stylebox(name).resource_path.ends_with("::panel"):
					push_error("%s keeps the game's panel" % control.name); finish(1); return
			if control.has_theme_color_override("font_color"):
				for gold in HUD_GOLDS:
					if not check(not near(control.get_theme_color("font_color"),gold),"%s in %s still has the game's colours" % [control.name,panel.name]): return
	var start: Button = menu.get_node("%Start")
	var tile: Button = menu.get_node("%VsAITile")
	var card: Control = menu.get_node("%SkirmishCard")
	for id in ["red","gold","teal"]:
		var look := MenuLook.of(id)
		picker.select(settings.MENU_COLOURS.find(id))
		picker.item_selected.emit(picker.selected)
		await frames()
		if not check(settings.menu_colour == id,"Choosing %s sets it" % id): return
		if not check(folders(menu).keys() == [id],"The whole menu is %s: %s" % [id,folders(menu).keys()]): return
		if not check(start.get_theme_stylebox("normal") == look.styles[&"primary_normal"] and near(start.get_theme_color("font_color"),look.primary_text),"Start match is %s's main action" % id): return
		if not check(tile.get_node("Frame").frame == look.tile_frame and tile.get_node("Frame/Patch").texture == look.tile_frame and near(tile.title_color,look.accent) and near(tile.get_node("Title").modulate,look.lit_title_color if tile.lit else look.accent),"The tiles are framed and titled in %s" % id): return
		if not check(near(menu.get_node("Center/Options/Header/Title").get_theme_color("font_color"),look.accent) and near(menu.get_node("Center/Options/Rule").color,look.rule),"The screen's title and rule are %s" % id): return
		var frame: Control = card.get_node("%Frame")
		if not check(frame.frame == look.card_frames[&"neutral"] and frame.cyborgs_frame == look.card_frames[&"cyborgs"] and frame.knights_frame == look.card_frames[&"arthurian_knights"],"The faction card's frames are %s's" % id): return
		if not check(menu.get_node("%VsAITile/Glow").texture.resource_path == MenuLook.DIR+id+"/tile_glow.tres","The tile glow is %s" % id): return
		var hotkeys: Control = menu.get_node("%HotkeySettings")
		if not check(hotkeys.get_theme_stylebox("panel") == look.styles[&"hotkeys_panel"] and folder(hotkeys.theme) == id and hotkeys.changed_colour == look.accent and hotkeys.pale_colour == look.text,"The Hotkeys panel is %s" % id): return
		if not check(menu.get_node("%PreferencesPanel").get_theme_stylebox("panel") == look.styles[&"preferences_panel"],"The Gameplay panel is %s" % id): return
		# Kept for next time.
		settings.menu_colour = "teal" if id != "teal" else "gold"
		settings.load_settings()
		if not check(settings.menu_colour == id,"%s is read back" % id): return
	# The loading screen opens in the colour chosen.
	settings.set_menu_colour("red")
	var loading: CanvasLayer = load(LOADING).instantiate()
	root.add_child(loading)
	await frames()
	if not check(folders(loading).keys() == ["red"],"The loading screen opens in red: %s" % [folders(loading).keys()]): return
	loading.free()
	# Outside the menu (the pause menu's), the panels keep the game's own look.
	var hud_theme: Theme = load(MenuLook.HUD_THEME)
	for path in ["res://scenes/ui/hotkey_settings.tscn","res://scenes/ui/preferences_panel.tscn"]:
		var own: Control = load(path).instantiate()
		root.add_child(own)
		await frames()
		if not check(own.theme == hud_theme and folders(own).is_empty(),"%s keeps the game's look outside the menu" % path): return
		own.free()
	print("MENU_LOOK_TEST_PASSED")
	finish(0)
