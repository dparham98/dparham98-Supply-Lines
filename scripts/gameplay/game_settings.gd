extends Node
## The player's settings, kept between runs in `user://settings.cfg` (docs/SETTINGS.md), as the `GameSettings`
## autoload. The main menu's Graphics settings panel sets the graphics ones, and MatchSetup applies them to each map it
## loads from the menu. A map run straight from the editor or a test keeps the picture it was saved with. The volumes
## are set from the main menu and the pause menu, and take effect at once, everywhere.
const PATH := "user://settings.cfg"
## Shadow quality, best first. Only the Sun casts shadows (scenes/maps/lighting.tscn). Each level sets:
## - **High:** the Sun as saved: four cascades, a 4096 px shadow map, soft edges.
## - **Medium:** two cascades, the same map and edges.
## - **Low:** two cascades on a 2048 px map (a quarter of the memory), with hard edges. On an RTX 5070 Ti it costs
##   about what Medium does; the smaller map and plainer edges are for weaker cards (docs/SETTINGS.md). One cascade
##   was tried: its coarse map lost the mountains' shadows to the Sun's normal bias, and cost no less.
## - **Off:** no sun shadows.
const SHADOW_LEVELS: Array[String] = ["high","medium","low","off"]
const SHADOW_NAMES := {"high": "High", "medium": "Medium", "low": "Low", "off": "Off"}
const LOW_SHADOW_MAP := 2048
## Every graphics choice: its levels in the order the menu lists them, the first being the default, which is the
## picture the maps were saved with. The menu's lists are saved in the scene in the same order.
## - antialiasing: smoothing of the edges of models. MSAA is the cleanest and costs the most; FXAA is nearly free
##   and softens the whole picture a little.
## - render_scale: per cent of the window's pixels the 3D scene is drawn at, then stretched. The HUD stays sharp.
## - ambient_occlusion: the soft shade where units and buildings meet the ground.
## - glow: the bloom on muzzle flashes, lamps and other bright lights.
## - scenery_motion: the wind in the trees and the drifting cloud shadows (Two Lakes).
## - ground_marks: scorch, tread lines and packed earth left by play (docs/GROUND_MARKS.md).
## - vsync: frames kept in step with the monitor.
const CHOICES := {
	"shadow_quality": ["high","medium","low","off"],
	"antialiasing": ["off","fxaa","msaa2","msaa4"],
	"render_scale": ["100","85","70","50"],
	"ambient_occlusion": ["on","off"],
	"glow": ["on","off"],
	"scenery_motion": ["on","off"],
	"ground_marks": ["on","off"],
	"vsync": ["on","off"],
}
## Presets, best first. High is every default. A set of choices that matches none of them is shown as Custom.
const PRESETS: Array[String] = ["best","high","medium","low"]
const PRESET_CHOICES := {
	"best": {"antialiasing": "msaa4"},
	"high": {},
	"medium": {"shadow_quality": "medium", "render_scale": "85"},
	"low": {"shadow_quality": "low", "render_scale": "70", "ambient_occlusion": "off", "glow": "off", "scenery_motion": "off"},
}
## Volumes (docs/SETTINGS.md, Audio): per cent of full volume for each audio bus (default_bus_layout.tres), 0 to 100 in
## steps of VOLUME_STEP, all 100 by default. Music is the faction themes, Voice the narrator. A bus takes the square of
## its share, so the slider's middle sounds about half as loud rather than barely quieter (50% is -12 dB); 0 mutes it.
const VOLUME_BUSES: Array[String] = ["Master","Music","Voice"]
const VOLUME_STEP := 5
var values := {}
var volumes := {}
## The shadow level, kept as its own variable for the code that reads it by name.
var shadow_quality: String:
	get: return choice("shadow_quality")
	set(level): if level in SHADOW_LEVELS: values["shadow_quality"] = level
## Where the settings are kept. The tests point it at a file of their own, so they never change the player's.
var path := PATH

func _ready() -> void:
	load_settings()
	apply_volumes()

func choice(key: String) -> String:
	return values.get(key,CHOICES[key][0])

func load_settings() -> void:
	values = {}
	volumes = {}
	var file := ConfigFile.new()
	if file.load(path) != OK: return
	for key in CHOICES:
		var value := str(file.get_value("graphics",key,CHOICES[key][0]))
		if value in CHOICES[key]: values[key] = value
	for bus in VOLUME_BUSES:
		var level = file.get_value("audio",bus.to_lower(),100)
		if level is int or level is float: volumes[bus] = snap_volume(level)

func save_settings() -> void:
	var file := ConfigFile.new()
	file.load(path)
	for key in CHOICES: file.set_value("graphics",key,choice(key))
	for bus in VOLUME_BUSES: file.set_value("audio",bus.to_lower(),volume(bus))
	file.save(path)

## The volume of `bus`, per cent.
func volume(bus: String) -> int:
	return volumes.get(bus,100)

static func snap_volume(level: float) -> int:
	return clampi(snappedi(roundi(level),VOLUME_STEP),0,100)

## Sets the volume of `bus` (per cent, snapped to the step), hears it at once and saves it. False for a bus it doesn't
## have or the volume it has already.
func set_volume(bus: String, level: float) -> bool:
	if not bus in VOLUME_BUSES or snap_volume(level) == volume(bus): return false
	volumes[bus] = snap_volume(level)
	apply_volumes()
	save_settings()
	return true

## The decibels a bus is set to for `level` per cent.
static func volume_db(level: int) -> float:
	return linear_to_db(pow(level/100.0,2.0)) if level > 0 else -80.0

## Sets every volume on its audio bus.
func apply_volumes() -> void:
	for bus in VOLUME_BUSES:
		var index := AudioServer.get_bus_index(bus)
		if index < 0: continue
		AudioServer.set_bus_volume_db(index,volume_db(volume(bus)))
		AudioServer.set_bus_mute(index,volume(bus) <= 0)

## Sets one choice and saves it. False when it isn't a level of that choice, or is the level already set.
func set_choice(key: String, value: String) -> bool:
	if not CHOICES.has(key) or not value in CHOICES[key] or value == choice(key): return false
	values[key] = value
	save_settings()
	return true

func set_shadow_quality(level: String) -> void:
	set_choice("shadow_quality",level)

## The preset the present choices match, or "custom".
func preset() -> String:
	for name in PRESETS:
		var matches := true
		for key in CHOICES:
			# Vertical sync and the marks are the player's taste, not quality: no preset changes them.
			if key == "vsync" or key == "ground_marks": continue
			if choice(key) != PRESET_CHOICES[name].get(key,CHOICES[key][0]): matches = false
		if matches: return name
	return "custom"

## Sets every choice a preset covers, and saves. Vertical sync and ground marks are left as the player has them.
func set_preset(name: String) -> void:
	if not PRESET_CHOICES.has(name): return
	for key in CHOICES:
		if key == "vsync" or key == "ground_marks": continue
		values[key] = PRESET_CHOICES[name].get(key,CHOICES[key][0])
	save_settings()

## Sets every graphics choice on a map that has just been loaded.
func apply(scene: Node) -> void:
	apply_shadows(scene)
	apply_view(scene.get_viewport())
	apply_environment(scene)
	apply_scenery(scene)
	if DisplayServer.get_name() != "headless":
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_ENABLED if choice("vsync") == "on" else DisplayServer.VSYNC_DISABLED)

## Edge smoothing and render scale, on the viewport the map is drawn in.
func apply_view(view: Viewport) -> void:
	if view == null: return
	var smoothing := choice("antialiasing")
	view.msaa_3d = Viewport.MSAA_4X if smoothing == "msaa4" else Viewport.MSAA_2X if smoothing == "msaa2" else Viewport.MSAA_DISABLED
	view.screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA if smoothing == "fxaa" else Viewport.SCREEN_SPACE_AA_DISABLED
	view.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
	view.scaling_3d_scale = float(choice("render_scale"))/100.0

## Ambient occlusion and glow, on the map's sky. On puts back what the map saved, kept on the environment as
## `saved_effects` meta, so a map lit without one never gains it.
func apply_environment(scene: Node) -> void:
	for node in scene.find_children("*","WorldEnvironment",true,false):
		var sky := (node as WorldEnvironment).environment
		if sky == null: continue
		if not sky.has_meta("saved_effects"): sky.set_meta("saved_effects",{"ssao": sky.ssao_enabled, "glow": sky.glow_enabled})
		var saved: Dictionary = sky.get_meta("saved_effects")
		sky.ssao_enabled = saved.ssao and choice("ambient_occlusion") == "on"
		sky.glow_enabled = saved.glow and choice("glow") == "on"

## The scenery's motion and the marks play leaves, on the maps that have them.
func apply_scenery(scene: Node) -> void:
	var moving := choice("scenery_motion") == "on"
	var clouds := scene.find_child("CloudShadows",true,false) as Node3D
	if clouds != null: clouds.visible = moving
	var terrain := scene.get_node_or_null("Terrain")
	if terrain != null and terrain.has_method("set_wind"): terrain.set_wind(moving)
	var marks := get_tree().get_first_node_in_group("ground_marks")
	if marks != null and marks.has_method("set_enabled"): marks.set_enabled(choice("ground_marks") == "on")

## Sets the shadow quality on a map's Sun and on the renderer's sun shadow map. High restores the Sun as the map
## saved it.
func apply_shadows(scene: Node, level := shadow_quality) -> void:
	var sun := scene.get_node_or_null("Lighting/Sun") as DirectionalLight3D
	if sun == null: sun = scene.find_child("Sun",true,false) as DirectionalLight3D
	if sun == null: return
	if not sun.has_meta("saved_shadow"):
		sun.set_meta("saved_shadow",{"enabled": sun.shadow_enabled, "mode": sun.directional_shadow_mode})
	var saved: Dictionary = sun.get_meta("saved_shadow")
	var size: int = ProjectSettings.get_setting("rendering/lights_and_shadows/directional_shadow/size",4096)
	var bits16: bool = ProjectSettings.get_setting("rendering/lights_and_shadows/directional_shadow/16_bits",true)
	var filter: int = ProjectSettings.get_setting("rendering/lights_and_shadows/directional_shadow/soft_shadow_filter_quality",RenderingServer.SHADOW_QUALITY_SOFT_LOW)
	sun.shadow_enabled = saved.enabled and level != "off"
	match level:
		"high": sun.directional_shadow_mode = saved.mode
		"medium": sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
		"low":
			sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
			size = mini(size,LOW_SHADOW_MAP)
			filter = RenderingServer.SHADOW_QUALITY_HARD
	RenderingServer.directional_shadow_atlas_set_size(size,bits16)
	RenderingServer.directional_soft_shadow_filter_set_quality(filter)
