extends Node
## Bakes a map for the game from what the map editor saved (docs/MAP_EDITOR.md): the map tools of
## docs/TWO_LAKES_MAP.md, one after another, each in a Godot process of its own, on a thread so the editor stays in
## use. Everything the game reads is built here from the saved layout and paint layer; nothing is drawn by hand. It
## needs the Godot editor that runs the project, so it only works in a run from the editor.

## Before each step, with its number from 1.
signal progressed(step: int, steps: int, text: String)
signal finished(ok: bool, message: String)

## Everything the tools printed, step by step.
var output := ""
var running := false
var _thread: Thread
var _steps: Array[Dictionary] = []

## Whether this run can bake: it is the Godot editor's own executable, which can run the tools.
static func available() -> bool:
	return OS.has_feature("editor")

## The tools that bake `map` (a MapDocument.MAPS entry), in order: what each is shown as, its arguments after
## --path, and what it prints when it worked ("" when its exit code says enough).
static func steps_for(map: Dictionary) -> Array[Dictionary]:
	var folder: String = map.folder
	var cells := "--cells="+folder+"/terrain_cells.bin"
	return [
		{"text": "Building the game's map files from the layout", "marker": "MAP_DATA_BUILT",
			"args": ["--headless","--script","res://scripts/tools/build_map_data.gd","--","--map="+folder]},
		{"text": "Drawing the desert's edge and the shore", "marker": "GROUND_BLEND_MAP_BUILT",
			"args": ["--headless","--script","res://scripts/tools/build_ground_blend_map.gd","--",cells,"--output="+folder+"/ground_blend.png"]},
		{"text": "Baking the ground (about a minute)", "marker": "TERRAIN3D_MAP_BUILT",
			"args": ["--headless","--script","res://scripts/tools/build_terrain3d_map.gd","--","--map="+folder,"--scene="+str(map.skirmish),"--crossing=%d" % int(map.crossing)]},
		{"text": "Building the water", "marker": "WATER_BASIN_BUILT",
			"args": ["--headless","--script","res://scripts/tools/build_water_basin.gd","--",cells,"--basin="+folder+"/water_basin.res","--surface="+folder+"/water_surface.res","--material="+folder+"/map_water.tres"]},
		{"text": "Importing the new pictures", "marker": "", "args": ["--headless","--import"]},
		{"text": "Planting the trees and dressing the shore", "marker": "TERRAIN_SCENERY_REBUILT",
			"args": ["--headless","--script","res://scripts/tools/rebuild_terrain_scenery.gd","--","--terrain="+str(map.terrain)]},
		{"text": "Drawing the minimap", "marker": "MINIMAP_RENDERED",
			"args": ["--script","res://scripts/tools/render_minimap.gd","--","--terrain="+str(map.terrain),"--lighting="+str(map.lighting),cells,"--output="+folder+"/minimap.png"]},
		{"text": "Importing the minimap", "marker": "", "args": ["--headless","--import"]},
	]

## Starts baking `map`. False when a bake is already running or this run cannot bake.
func start(map: Dictionary) -> bool:
	if running or not available(): return false
	_steps = steps_for(map)
	output = ""
	running = true
	_thread = Thread.new()
	_thread.start(_run.bind(OS.get_executable_path(),ProjectSettings.globalize_path("res://")))
	return true

func _exit_tree() -> void:
	if _thread != null and _thread.is_started(): _thread.wait_to_finish()

func _run(godot: String, project: String) -> void:
	for i in range(_steps.size()):
		var step: Dictionary = _steps[i]
		_report.call_deferred(i+1,step.text)
		var printed := []
		var code := OS.execute(godot,PackedStringArray(["--path",project])+PackedStringArray(step.args),printed,true)
		var text := "\n".join(printed)
		var ok: bool = code == 0 and (step.marker.is_empty() or text.contains(step.marker)) and not text.contains("SCRIPT ERROR")
		_record.call_deferred("== %s (exit %d)\n%s\n" % [step.text,code,text])
		if not ok:
			_done.call_deferred(false,"%s failed. The bake stopped there; what it printed is in the log." % step.text)
			return
	_done.call_deferred(true,"Baked: the game now plays the map as saved.")

func _report(step: int, text: String) -> void:
	progressed.emit(step,_steps.size(),text)

func _record(text: String) -> void:
	output += text

func _done(ok: bool, message: String) -> void:
	_thread.wait_to_finish()
	_thread = null
	running = false
	finished.emit(ok,message)
