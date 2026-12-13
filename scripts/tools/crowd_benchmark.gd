extends SceneTree
## Measures what the unit and building models cost to draw at each Model detail level (docs/PERFORMANCE.md, Model
## detail budgets). It puts model crowds on Two Lakes near the player's start, playing their move clips, and times
## 5 s at each level. Only the models are spawned: no unit scripts, economy or AI, so the figures are the drawing.
## Run it with a window, from the project folder, on the machine to be measured:
##   Godot --path . --script res://scripts/tools/crowd_benchmark.gd
##   Godot --path . --script res://scripts/tools/crowd_benchmark.gd -- deforesters high,ultra
## The first argument picks scenarios (comma-separated, default all), the second the levels (default all).
## The player's saved Shadows and smoothing settings are used and printed; nothing is saved.
## Results print as BENCH lines and go to crowd_benchmark.json under the test output folder.

const TestOutput = preload("res://tests/test_output.gd")
const GameSettings = preload("res://scripts/gameplay/game_settings.gd")
const TeamPaint = preload("res://scripts/components/team_paint.gd")

const SECONDS := 5.0
const SETTLE_FRAMES := 90
const PLAY_ZOOM := 28.0
const SPACING := 1.6
## Each scenario: [model scene, count] pairs. Units stand in rows of 10, 1.6 m apart; buildings in a row, 12 m apart.
const SCENARIOS := {
	"map": [],
	"deforesters": [["infantry_model", 80]],
	"army": [
		["infantry_model", 20], ["scout_model", 10], ["tank_model", 10],
		["round_table_marine_model", 20], ["forester_maiden_model", 10], ["warhound_model", 10],
	],
	"buildings": [
		["keep_model", 1], ["dragon_yard_model", 1], ["hydro_dam_model", 1], ["chapterhouse_model", 1],
		["barracks_model", 1], ["tank_factory_model", 1], ["depot_model", 1], ["foundry_model", 1],
	],
}
const BUILDING_SCENARIOS := ["buildings"]
## Budgets on the reference machine (an RTX 5070 Ti at 1600 × 900, shadows as saved). A level misses its budget when
## a crowd scenario runs below its frame rate, or video memory goes over VRAM_BUDGET_MB. Lower levels only draw fewer
## triangles, so they share High's floor: a crowd held back by draw calls (the mixed army) runs no faster on them.
const MIN_FPS := {"ultra": 45.0, "high": 60.0, "medium": 60.0, "low": 60.0}
## Frames played before the first measurement, so shader compiles land outside it.
const WARM_UP_FRAMES := 300
const VRAM_BUDGET_MB := 2048

var game: Node3D
var rig: Node
var vp: RID
var spawned: Array[Node] = []
var results: Array = []
var misses := 0


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var args := OS.get_cmdline_user_args()
	var scenarios: Array = SCENARIOS.keys()
	var levels: Array = GameSettings.CHOICES["model_detail"]
	if args.size() > 0 and not str(args[0]).is_empty() and str(args[0]) != "all": scenarios = str(args[0]).split(",")
	if args.size() > 1 and not str(args[1]).is_empty(): levels = str(args[1]).split(",")
	for s in scenarios:
		if not SCENARIOS.has(s):
			printerr("Unknown scenario %s; choose from %s" % [s,SCENARIOS.keys()]); quit(1); return
	for l in levels:
		if not GameSettings.MODEL_LOD_THRESHOLD.has(l):
			printerr("Unknown level %s; choose from %s" % [l,GameSettings.MODEL_LOD_THRESHOLD.keys()]); quit(1); return

	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	root.size = Vector2i(1600,900)
	game = load("res://scenes/maps/lakes_skirmish.tscn").instantiate()
	root.add_child(game)
	for _f in range(5): await process_frame
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	vp = root.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(vp,true)
	rig = game.get_node("CameraRig")
	rig.set_process(false)
	var settings: Node = root.get_node("GameSettings")
	var centre: Vector3 = game.get_node("Sites/PlayerStart").global_position+Vector3(0,0,14)
	rig.focus_position(centre,PLAY_ZOOM)
	for _f in range(240): rig.advance_camera(1.0/60.0)
	print("BENCH setup | window %s | shadows %s | smoothing %s | render scale %s | GPU %s" % [root.size,settings.shadow_quality,
			settings.choice("antialiasing"),settings.choice("render_scale"),RenderingServer.get_video_adapter_name()])

	var warmed := false
	for scenario in scenarios:
		spawn(scenario,centre)
		if not warmed:
			for _f in WARM_UP_FRAMES: await process_frame
			warmed = true
		for level in levels:
			root.mesh_lod_threshold = GameSettings.MODEL_LOD_THRESHOLD[level]
			await measure(scenario,level)
		clear()

	var summary := {"window": [root.size.x,root.size.y], "shadows": settings.shadow_quality,
			"antialiasing": settings.choice("antialiasing"), "render_scale": settings.choice("render_scale"),
			"gpu": RenderingServer.get_video_adapter_name(), "min_fps": MIN_FPS, "vram_budget_mb": VRAM_BUDGET_MB,
			"results": results, "budget_misses": misses}
	TestOutput.write_text(self,"crowd_benchmark.json",JSON.stringify(summary,"\t"))
	print("BENCH_DONE budget misses %d" % misses)
	quit(0)


func spawn(scenario: String, centre: Vector3) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 280
	var index := 0
	var building := scenario in BUILDING_SCENARIOS
	for entry in SCENARIOS[scenario]:
		var scene: PackedScene = load("res://scenes/models/%s.tscn" % entry[0])
		for _i in entry[1]:
			var model: Node3D = scene.instantiate()
			game.add_child(model)
			var at: Vector3
			if building:
				at = centre+Vector3((index%4-1.5)*12.0,0,(index/4)*12.0-6.0)
			else:
				at = centre+Vector3((index%10-4.5)*SPACING,0,(index/10)*SPACING-6.0)
			if game.ground.has_method("height_at"): at.y = game.ground.height_at(at)
			model.global_position = at
			model.rotation.y = rng.randf()*TAU if not building else 0.0
			TeamPaint.apply(model,"player" if index%2 == 0 else "enemy")
			if not building: play_move_clip(model,rng)
			spawned.append(model)
			index += 1


func play_move_clip(model: Node, rng: RandomNumberGenerator) -> void:
	var players := model.find_children("*","AnimationPlayer",true,false)
	if players.is_empty(): return
	var player: AnimationPlayer = players[0]
	var clips := player.get_animation_list()
	if clips.is_empty(): return
	var clip: StringName = clips[0]
	for name in ["Run","Walk","Move","Drive"]:
		if player.has_animation(name):
			clip = name
			break
	player.get_animation(clip).loop_mode = Animation.LOOP_LINEAR
	player.play(clip)
	player.seek(rng.randf()*player.current_animation_length,true)


func clear() -> void:
	for model in spawned:
		if is_instance_valid(model): model.queue_free()
	spawned.clear()


func measure(scenario: String, level: String) -> void:
	for _i in SETTLE_FRAMES: await process_frame
	var frames := 0
	var worst := 0.0
	var gpu := 0.0
	var start := Time.get_ticks_usec()
	var last := start
	while Time.get_ticks_usec()-start < int(SECONDS*1_000_000):
		await process_frame
		var now := Time.get_ticks_usec()
		worst = maxf(worst,(now-last)/1000.0)
		last = now
		frames += 1
		gpu += RenderingServer.viewport_get_measured_render_time_gpu(vp)
	var fps := frames/((Time.get_ticks_usec()-start)/1e6)
	var triangles := RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)
	var draws := RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)
	var vram := RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED)/1048576
	var crowd := scenario != "map"
	var under: bool = crowd and fps < float(MIN_FPS[level])
	var over := vram > VRAM_BUDGET_MB
	var verdict := "ok"
	if under or over:
		misses += 1
		verdict = "MISS" + (" fps < %d" % MIN_FPS[level] if under else "") + (" VRAM > %d MB" % VRAM_BUDGET_MB if over else "")
	results.append({"scenario": scenario, "level": level, "fps": snappedf(fps,0.1), "worst_ms": snappedf(worst,0.1),
			"gpu_ms": snappedf(gpu/maxi(frames,1),0.01), "triangles": triangles, "draw_calls": draws, "vram_mb": vram,
			"verdict": verdict})
	print("BENCH | %-11s | %-6s | %6.1f fps | worst %5.1f ms | GPU %5.2f ms | %6.1f M triangles | %6d draw calls | VRAM %5d MB | %s" % [
			scenario,level,fps,worst,gpu/maxi(frames,1),triangles/1e6,draws,vram,verdict])
