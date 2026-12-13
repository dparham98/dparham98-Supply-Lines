extends SceneTree
# Headless: the Graphics settings (docs/SETTINGS.md). Every choice defaults to the picture the maps were saved with,
# is saved when chosen and read back, the presets set them together, the menu's panel shows and sets them, and each
# is set on a map. It uses a settings file of its own, so the player's is never touched.
const TEST_SETTINGS := "user://graphics_settings_test.cfg"
var settings: Node
func _initialize() -> void: call_deferred("run")
func finish(code: int) -> void:
	if settings != null:
		settings.path = settings.PATH
		settings.load_settings()
	DirAccess.remove_absolute(ProjectSettings.globalize_path(TEST_SETTINGS))
	quit(code)
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); finish(1); return false
func run() -> void:
	settings = root.get_node_or_null("GameSettings")
	if not check(settings != null,"GameSettings should be an autoload"): return
	settings.path = TEST_SETTINGS
	DirAccess.remove_absolute(ProjectSettings.globalize_path(TEST_SETTINGS))
	settings.load_settings()
	# With no file every choice is its first level, but Model detail, listed best first, is High; that is the High preset.
	for key in settings.CHOICES:
		if not check(settings.choice(key) == settings.CHOICES[key][0 if key != "model_detail" else 1],"%s should default to the picture the maps were saved with" % key): return
	if not check(settings.preset() == "high","The defaults are the High preset"): return
	# A choice is saved when made and read back; a level it doesn't have is refused.
	if not check(settings.set_choice("antialiasing","msaa4") and not settings.set_choice("antialiasing","msaa16") and not settings.set_choice("nonsense","on"),"Only a choice's own levels can be set"): return
	if not check(settings.preset() == "custom","MSAA 4x alone is not yet Best"): return
	settings.set_choice("model_detail","ultra")
	if not check(settings.preset() == "best","High with MSAA 4x and Ultra models is the Best preset"): return
	settings.set_choice("glow","off")
	settings.values = {}
	settings.load_settings()
	if not check(settings.choice("antialiasing") == "msaa4" and settings.choice("glow") == "off","Choices should be read back on the next run"): return
	if not check(settings.preset() == "custom","Choices that match no preset are Custom"): return
	# A preset sets the quality choices together and leaves vertical sync and the marks alone.
	settings.set_choice("vsync","off")
	settings.set_choice("ground_marks","off")
	settings.set_preset("low")
	if not check(settings.shadow_quality == "low" and settings.choice("render_scale") == "70" and settings.choice("ambient_occlusion") == "off" and settings.choice("scenery_motion") == "off" and settings.choice("antialiasing") == "off" and settings.choice("model_detail") == "low","Low should set the cheap level of each quality choice"): return
	if not check(settings.choice("vsync") == "off" and settings.choice("ground_marks") == "off" and settings.preset() == "low","A preset should leave vertical sync and the marks as they are"): return
	# The menu's panel shows what is set, and sets what is chosen.
	var menu: Control = load("res://scenes/ui/main_menu.tscn").instantiate()
	root.add_child(menu)
	await process_frame
	var panel: Control = menu.get_node("%GraphicsPanel")
	if not check(not panel.visible and menu.get_node("%GraphicsSummary").text == "Preset: Low","The menu should show the preset and keep the panel shut"): return
	menu.get_node("%GraphicsOpen").pressed.emit()
	if not check(panel.visible and not menu.get_node("Center").visible,"Graphics settings should open the panel in place of the menu"): return
	for list in menu.GRAPHICS:
		var key: String = menu.GRAPHICS[list]
		var option: OptionButton = menu.get_node("%"+list)
		if not check(option.item_count == settings.CHOICES[key].size() and option.selected == settings.CHOICES[key].find(settings.choice(key)),"%s should list its levels and show the one set" % list): return
	menu.get_node("%RenderScale").select(1)
	menu.get_node("%RenderScale").item_selected.emit(1)
	if not check(settings.choice("render_scale") == "85" and menu.get_node("%Preset").selected == settings.PRESETS.size(),"Choosing a level sets it, and the preset reads Custom"): return
	menu.get_node("%Preset").item_selected.emit(1)
	if not check(settings.preset() == "high" and menu.get_node("%RenderScale").selected == 0 and menu.get_node("%ShadowQuality").selected == 0,"Choosing the High preset sets every list"): return
	menu.get_node("%GraphicsClose").pressed.emit()
	if not check(not panel.visible and menu.get_node("Center").visible,"Done should bring the menu back"): return
	menu.queue_free()
	# On a map: every choice is set, and On puts back what the map was saved with.
	var game: Node3D = load("res://scenes/maps/lakes_skirmish.tscn").instantiate()
	root.add_child(game)
	for frame in range(3): await process_frame
	game.set_process(false)
	var sky: Environment = game.find_children("*","WorldEnvironment",true,false)[0].environment
	var clouds: Node3D = game.find_child("CloudShadows",true,false)
	var marks: Node = game.get_node("Terrain/GroundMarks")
	var view := game.get_viewport()
	if not check(sky.ssao_enabled and sky.glow_enabled and clouds.visible and marks.enabled,"Two Lakes is saved with its effects on"): return
	settings.set_preset("low")
	settings.set_choice("antialiasing","fxaa")
	settings.apply(game)
	if not check(not sky.ssao_enabled and not sky.glow_enabled and not clouds.visible and not marks.enabled and not marks.is_processing(),"Low with the marks off should switch the effects off"): return
	if not check(view.screen_space_aa == Viewport.SCREEN_SPACE_AA_FXAA and view.msaa_3d == Viewport.MSAA_DISABLED and is_equal_approx(view.scaling_3d_scale,0.7) and is_equal_approx(view.mesh_lod_threshold,4.0),"FXAA, a 70% render scale and Low model detail should be set on the view"): return
	marks.scorch(game.depot.global_position+Vector3(12,0,12),1.2)
	if not check(marks.mark_at(0,game.depot.global_position+Vector3(12,0,12)) == 0.0,"With the marks off a burst should leave none"): return
	settings.set_preset("best")
	settings.set_choice("ground_marks","on")
	settings.apply(game)
	if not check(sky.ssao_enabled and sky.glow_enabled and clouds.visible and marks.enabled and marks.is_processing(),"Best should put the effects back"): return
	if not check(view.msaa_3d == Viewport.MSAA_4X and view.screen_space_aa == Viewport.SCREEN_SPACE_AA_DISABLED and is_equal_approx(view.scaling_3d_scale,1.0) and view.mesh_lod_threshold == 0.0,"Best should set MSAA 4x at full scale with every model whole"): return
	settings.set_preset("high")
	settings.apply(game)
	if not check(is_equal_approx(view.mesh_lod_threshold,1.0),"High model detail is Godot's own threshold"): return
	print("GRAPHICS_SETTINGS_TEST_PASSED")
	finish(0)
