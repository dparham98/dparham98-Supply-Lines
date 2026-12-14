extends CanvasLayer
## The loading screen (docs/LOADING_SCREEN.md). MatchSetup shows it when a match starts from the menu or restarts. It
## does the slow start-up work behind a still screen, so the match begins on a smooth first frame:
## 1. **Loads** the map on worker threads, so the screen keeps drawing while the files load.
## 2. **Builds** the map. This is one long frame, behind the screen.
## 3. **Warms up** with the new match held paused. It reads every building the Build page and the AIs place
##    (`DepotNetwork.warm_plan_specs`), which loads their scenes, and opens and closes the Build page once. Those
##    stalled the first Build page by 0.3–0.5 s. It shows the whole-map overview for a few frames and goes back. Then
##    it waits until the renderer has stopped compiling shader pipelines for what's on screen.
## 4. **Starts** the match, unpaused, and fades out.
## It takes every key and click until the match starts.
signal finished
## The warm-up holds at least this many frames, and ends once this many frames in a row compiled no pipeline.
const MIN_WARM_FRAMES := 30
const QUIET_FRAMES := 20
## It never holds the start longer than this.
const MAX_WARM_SECONDS := 8.0
const FADE_SECONDS := 0.35
const MENU := "res://scenes/ui/main_menu.tscn"
const PIPELINES := [Performance.PIPELINE_COMPILATIONS_CANVAS,Performance.PIPELINE_COMPILATIONS_MESH,Performance.PIPELINE_COMPILATIONS_SURFACE,Performance.PIPELINE_COMPILATIONS_DRAW,Performance.PIPELINE_COMPILATIONS_SPECIALIZATION]
## The steps, in order, and how far along the bar each starts.
const STEPS := {
	"load": [0.02,"Loading the map…"],
	"build": [0.62,"Building the map…"],
	"built": [0.7,"Building the map…"],
	"buildings": [0.74,"Preparing buildings…"],
	"hud": [0.8,"Preparing the command card…"],
	"overview": [0.83,"Preparing the map view…"],
	"compile": [0.86,"Preparing shaders…"],
	"start": [1.0,"Ready"],
}
var map_path := ""
var stage := ""
## The match being warmed up, once it's built.
var game: Node = null
## How the warm-up went, for the tests and docs/LOADING_SCREEN.md.
var report := {}
var _began_ms := 0
var _warm_began_ms := 0
var _frames := 0
var _quiet := 0
var _compiled := -1
var _fade := 0.0
var _view := {}
@onready var screen: Control = $Screen

func _ready() -> void:
	# In the player's menu colour (docs/MENU_LOOK.md); the scene is saved in teal.
	var settings := get_node_or_null("/root/GameSettings")
	if settings != null: MenuLook.recolour(screen,settings.menu_colour)

## Starts loading `path` under a screen that names the match.
func begin(path: String, summary: String) -> void:
	map_path = path
	%Match.text = summary
	_began_ms = Time.get_ticks_msec()
	# A match being restarted stops behind the screen while the new one loads.
	get_tree().paused = true
	# One worker thread: with sub-threads, Godot 4.7 fails to parse scenes the threads load at once. A failed
	# request is loaded on the main thread instead, in step 2.
	report.threaded = ResourceLoader.load_threaded_request(path,"PackedScene",false) == OK
	_go("load" if report.threaded else "build")

## Takes the map this screen began loading in the background, if nothing has taken it yet, waiting for it on the main
## thread. Called when the screen is dropped mid-load (MatchSetup.to_menu), before the next scene loads: a load left
## running would load the same scenes at the same time (the menu's faction cards hold the map's unit models), and Godot
## 4.7 with Terrain3D does not survive two loads building one scene at once.
func settle() -> void:
	if report.get("threaded",false) and stage in ["load","build"]:
		ResourceLoader.load_threaded_get(map_path)
		report.threaded = false

func _go(next: String) -> void:
	stage = next
	_frames = 0
	if STEPS.has(next):
		%Progress.value = STEPS[next][0]
		%Status.text = STEPS[next][1]

func _process(delta: float) -> void:
	match stage:
		"load":
			var progress := []
			var status := ResourceLoader.load_threaded_get_status(map_path,progress)
			if status == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
				%Progress.value = lerpf(STEPS.load[0],STEPS.build[0],progress[0] if not progress.is_empty() else 0.0)
			else:
				report.load_ms = Time.get_ticks_msec()-_began_ms
				# The next frame builds the map; this one draws the new line first.
				_go("build")
		"build":
			_frames += 1
			if _frames < 2: return
			var packed: PackedScene = ResourceLoader.load_threaded_get(map_path) if report.threaded else null
			if packed == null: packed = load(map_path)
			if packed == null:
				# Nothing to start: back to the menu, which shows again as the screen goes.
				push_error("The loading screen could not load %s" % map_path)
				get_tree().paused = false
				get_tree().change_scene_to_file(MENU)
				stage = "fade"
				finished.emit()
				return
			get_tree().change_scene_to_packed(packed)
			_go("built")
		"built":
			var scene := get_tree().current_scene
			if scene == null or scene.scene_file_path != map_path or not scene.is_node_ready(): return
			game = scene
			report.build_ms = Time.get_ticks_msec()-_began_ms
			# Held still from its first frame (its playtest panel unpauses in _ready), and this screen moved last
			# under the root so its _input sees each key before the match's.
			get_tree().paused = true
			get_parent().move_child(self,-1)
			_warm_began_ms = Time.get_ticks_msec()
			_go("buildings")
		"buildings":
			var network = game.get_node_or_null("DepotNetwork")
			if network != null and network.has_method("warm_plan_specs"): network.warm_plan_specs()
			_go("hud")
		"hud":
			# The Build page once, so its tiles' art is loaded and drawn before anyone opens it.
			var hud = game.get_node_or_null("Interface")
			_frames += 1
			if hud == null or not hud.has_method("open_global_build"): _go("overview"); return
			if _frames == 1: hud.open_global_build()
			elif _frames >= 4:
				hud.close_build()
				_go("overview")
		"overview":
			# The whole map once, from the overview, then back. Without this the first zoom-out stalled 50–110 ms.
			var rig = game.get_node_or_null("CameraRig")
			_frames += 1
			if rig == null or not rig.has_method("overview_view"): _go("compile"); return
			if _frames == 1:
				_view = rig.current_view()
				var whole: Dictionary = rig.overview_view()
				rig.set_view(whole.focus,whole.zoom,whole.yaw,whole.pitch)
			elif _frames >= 4:
				rig.set_view(_view.focus,_view.zoom,_view.yaw,_view.pitch)
				_go("compile")
		"compile":
			_frames += 1
			var compiled := 0
			for monitor in PIPELINES: compiled += int(Performance.get_monitor(monitor))
			_quiet = _quiet+1 if compiled == _compiled else 0
			_compiled = compiled
			var held := Time.get_ticks_msec()-_warm_began_ms
			%Progress.value = lerpf(STEPS.compile[0],0.98,minf(1.0,float(_frames)/float(MIN_WARM_FRAMES+QUIET_FRAMES)))
			if (_frames >= MIN_WARM_FRAMES and _quiet >= QUIET_FRAMES) or held > MAX_WARM_SECONDS*1000.0:
				report.warm_ms = held
				report.pipelines = compiled
				report.total_ms = Time.get_ticks_msec()-_began_ms
				_go("start")
		"start":
			get_tree().paused = false
			screen.mouse_filter = Control.MOUSE_FILTER_IGNORE
			stage = "fade"
			finished.emit()
		"fade":
			_fade += delta
			screen.modulate.a = 1.0-clampf(_fade/FADE_SECONDS,0.0,1.0)
			if _fade >= FADE_SECONDS: queue_free()

## Until the match starts, keys and clicks stop here.
func _input(_event: InputEvent) -> void:
	if stage != "" and stage != "fade": get_viewport().set_input_as_handled()
