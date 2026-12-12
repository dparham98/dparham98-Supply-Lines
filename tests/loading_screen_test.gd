extends SceneTree
# Headless: the loading screen (docs/LOADING_SCREEN.md) and the shadow setting (docs/SETTINGS.md).
# - The menu's Shadows choice is saved as soon as it's chosen, and read back on the next run. This test keeps its own
#   settings file, so the player's is never touched.
# - Start match shows the loading screen over everything, on the menu background's poster. The map is built behind it
#   and held paused while every building is read and the Build page is opened once. Keys stop at the screen. The match
#   then starts unpaused and the screen fades and goes.
# - The chosen shadow quality is set on the map's Sun: Medium two cascades, Off none, High as the map saved it.
# - Restart, from the pause menu or the HUD, loads again behind the screen.
# - A map run straight from the editor keeps its saved Sun whatever is chosen.
const TEST_SETTINGS := "user://loading_screen_test_settings.cfg"
var setup: Node
var settings: Node
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); finish(1); return false
func finish(code: int) -> void:
	if settings != null:
		settings.path = settings.PATH
		settings.load_settings()
	DirAccess.remove_absolute(ProjectSettings.globalize_path(TEST_SETTINGS))
	if setup != null: setup.configured = false
	quit(code)
func scene_named(name: String) -> Node:
	for frame in range(30):
		await process_frame
		if current_scene != null and current_scene.name == name: return current_scene
	return null
func until_started() -> bool:
	for frame in range(1200):
		if not setup.loading: return true
		await process_frame
	return false
func sun() -> DirectionalLight3D:
	return current_scene.get_node("Lighting/Sun")
func run() -> void:
	root.size = Vector2i(1280,900)
	node_added.connect(func(node: Node):
		if node.name == "CameraRig" and node.get("edge_pan_enabled") != null:
			node.edge_pan_enabled = false
			node.confine_cursor = false)
	setup = root.get_node("MatchSetup")
	settings = root.get_node_or_null("GameSettings")
	if not check(settings != null,"GameSettings should be an autoload"): return
	settings.path = TEST_SETTINGS
	DirAccess.remove_absolute(ProjectSettings.globalize_path(TEST_SETTINGS))
	settings.load_settings()
	if not check(settings.shadow_quality == "high","With no settings file, shadows are High"): return
	# The menu's Shadows choice is saved at once.
	change_scene_to_file("res://scenes/ui/main_menu.tscn")
	var menu: Control = await scene_named("MainMenu")
	if not check(menu != null,"The menu should open"): return
	var option: OptionButton = menu.get_node("%ShadowQuality")
	if not check(option.item_count == 4 and option.selected == 0 and option.get_item_text(0) == "High","The Shadows choice lists High first, chosen"): return
	option.select(1)
	option.item_selected.emit(1)
	if not check(settings.shadow_quality == "medium" and menu.get_node("%ShadowNote").text == menu.SHADOW_NOTES.medium,"Choosing Medium sets it and its note"): return
	var file := ConfigFile.new()
	if not check(file.load(TEST_SETTINGS) == OK and file.get_value("graphics","shadow_quality") == "medium","Medium should be saved: %s" % file.get_value("graphics","shadow_quality","none")): return
	settings.shadow_quality = "high"
	settings.load_settings()
	if not check(settings.shadow_quality == "medium","Medium is read back on the next run"): return
	# Start match: the loading screen over everything.
	menu.get_node("%ModeAI").button_pressed = true
	if not check(menu.start() and setup.loading,"Start match begins loading"): return
	var screen: CanvasLayer = setup._screen
	if not check(is_instance_valid(screen) and screen.get_parent() == root and screen.layer >= 100 and screen.stage in ["load","build"],"The loading screen should show over everything"): return
	if not check(screen.get_node("%Match").text == setup.summary(),"The screen names the match: %s" % screen.get_node("%Match").text): return
	# Behind it, the menu's background as a still: its poster, with the clip off (a load stalls; docs/MAIN_MENU.md).
	var backdrop: Control = screen.get_node("%Background")
	if not check(not backdrop.play_video and not backdrop.playing() and backdrop.get_node("%Poster").texture != null,"The loading screen shows the menu background's poster, not its clip"): return
	# The map is built behind it and held paused while it warms up.
	var held := false
	for frame in range(1200):
		await process_frame
		if not is_instance_valid(screen) or screen.stage == "compile": held = is_instance_valid(screen); break
	if not check(held,"The warm-up should reach its last step"): return
	var game: Node = current_scene
	if not check(game.scene_file_path == setup.map_path() and paused,"The match is built and held paused behind the screen"): return
	if not check(root.get_child(-1) == screen,"The screen is the root's last child, so it sees each key first"): return
	var network = game.get_node("DepotNetwork")
	for scene in [network.depot_scene,network.production_scene(&"chapterhouse"),network.production_scene(&"dragon_yard"),network.production_scene(&"tank_factory")]:
		if not check(network._facts.has(scene),"Every building should be read behind the screen: %s" % scene.resource_path): return
	var hud: CanvasLayer = game.get_node("Interface")
	if not check(not hud.global_build_open,"The Build page is opened once and closed again"): return
	var b := InputEventKey.new()
	b.keycode = KEY_B; b.physical_keycode = KEY_B; b.pressed = true
	root.push_input(b)
	if not check(not hud.global_build_open,"Keys stop at the loading screen"): return
	# The match starts unpaused, and the screen fades and goes.
	if not check(await until_started(),"The match should start"): return
	if not check(not paused and current_scene == game,"The match runs once the screen lifts"): return
	if not check(is_instance_valid(screen) and screen.stage == "fade" and screen.report.has("total_ms"),"The screen fades out"): return
	print("Loading: %s" % [screen.report])
	for frame in range(200):
		if not is_instance_valid(screen): break
		await create_timer(0.02).timeout
	if not check(not is_instance_valid(screen),"The screen goes once it has faded"): return
	# Medium: two cascades.
	if not check(sun().shadow_enabled and sun().directional_shadow_mode == DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS,"Medium shadows: two cascades"): return
	# Off, through the pause menu's Restart: loads again behind the screen, with no sun shadows.
	settings.set_shadow_quality("off")
	var pause: Control = hud.get_node("PauseMenu")
	pause.open()
	pause.get_node("%Restart").pressed.emit()
	if not check(setup.loading and is_instance_valid(setup._screen) and paused,"Restart loads again behind the screen, the old match paused meanwhile"): return
	if not check(await until_started(),"The restarted match should start"): return
	if not check(current_scene != game and not paused,"Restart builds a new match"): return
	game = current_scene
	if not check(not sun().shadow_enabled,"Off: no sun shadows"): return
	# High, through the HUD's Restart: the Sun as the map saved it.
	settings.set_shadow_quality("high")
	game.get_node("Interface/Bottom/Body/Header/Restart").pressed.emit()
	if not check(setup.loading,"The HUD's Restart loads behind the screen too"): return
	if not check(await until_started(),"The match should start again"): return
	game = current_scene
	if not check(sun().shadow_enabled and sun().directional_shadow_mode == DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS,"High: four cascades, as saved"): return
	# Back to the menu mid-load: the screen goes and nothing is left loading.
	setup.restart()
	setup.to_menu()
	menu = await scene_named("MainMenu")
	if not check(menu != null and not setup.loading and not is_instance_valid(setup._screen) and not paused,"Back to the menu drops the loading screen"): return
	if not check(menu.get_node("%ShadowQuality").selected == 0,"The menu shows the saved choice: High"): return
	# The dropped load was taken before the menu loaded (LoadingScreen.settle): left running, it would build the
	# map's unit models while the menu's faction cards load the same ones, which Godot 4.7 with Terrain3D does not
	# survive reliably (docs/LOADING_SCREEN.md).
	if not check(ResourceLoader.load_threaded_get_status(setup.map_path()) != ResourceLoader.THREAD_LOAD_IN_PROGRESS,"Back to the menu should take the dropped load first, leaving nothing loading"): return
	# A map run straight from the editor keeps its saved Sun.
	settings.set_shadow_quality("off")
	setup.configured = false
	change_scene_to_file(setup.map_path())
	for frame in range(20): await process_frame
	if not check(current_scene.scene_file_path == setup.map_path() and sun().shadow_enabled,"A map run directly keeps its saved shadows"): return
	print("LOADING_SCREEN_TEST_PASSED")
	finish(0)
