extends Node
## The player's settings, kept between runs in `user://settings.cfg` (docs/SETTINGS.md), as the `GameSettings`
## autoload. The main menu sets them, and MatchSetup applies them to each map it loads from the menu. A map run straight
## from the editor or a test keeps the lighting it was saved with.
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
var shadow_quality := "high"
## Interface size (docs/HUD_SCALING.md). The whole interface, HUD and menus, is laid out for a 1280 × 900 window and
## scaled with the window from there (project.godot: stretch mode canvas_items, aspect expand), so it keeps the same
## proportions in every window. This makes it bigger or smaller on top, as a share of that size. A size over 100% is
## held back to what still fits the bottom panel's 1280 units across the window: up to 125% in a 16:9 window, none at
## 1280 × 900.
const UI_SCALES: Array[float] = [0.8,0.9,1.0,1.1,1.25]
## The narrowest the interface fits, in interface units: the bottom panel's columns, as laid out at 1280 × 900.
const UI_MIN_WIDTH := 1280.0
var ui_scale := 1.0
## False in a test (a SceneTree script runs the game): the interface stays at 100% whatever the player chose, until
## the test sets a size itself.
var ui_scale_applies := true
## Where the settings are kept. The tests point it at a file of their own, so they never change the player's.
var path := PATH

func _ready() -> void:
	ui_scale_applies = get_tree().get_script() == null
	load_settings()
	get_tree().root.size_changed.connect(apply_ui_scale)
	apply_ui_scale()

func load_settings() -> void:
	shadow_quality = "high"
	ui_scale = 1.0
	var file := ConfigFile.new()
	if file.load(path) != OK: return
	var level := str(file.get_value("graphics","shadow_quality","high"))
	if level in SHADOW_LEVELS: shadow_quality = level
	ui_scale = nearest_ui_scale(float(file.get_value("interface","ui_scale",1.0)))

func save_settings() -> void:
	var file := ConfigFile.new()
	file.load(path)
	file.set_value("graphics","shadow_quality",shadow_quality)
	file.set_value("interface","ui_scale",ui_scale)
	file.save(path)

func set_shadow_quality(level: String) -> void:
	if not level in SHADOW_LEVELS or level == shadow_quality: return
	shadow_quality = level
	save_settings()

## The listed interface size nearest `value`.
static func nearest_ui_scale(value: float) -> float:
	var best := 1.0
	for size in UI_SCALES:
		if absf(size-value) < absf(best-value): best = size
	return best

func set_ui_scale(value: float) -> void:
	ui_scale = nearest_ui_scale(value)
	ui_scale_applies = true
	save_settings()
	apply_ui_scale()

## The interface size in effect in the window now: the one chosen, held back so the bottom panel still fits across.
func effective_ui_scale() -> float:
	var chosen := ui_scale if ui_scale_applies else 1.0
	var window := get_tree().root
	var base := Vector2(window.content_scale_size)
	var size := Vector2(window.size)
	if base.x <= 0.0 or base.y <= 0.0 or size.x <= 0.0 or size.y <= 0.0: return chosen
	# The stretch from the 1280 × 900 layout alone; the interface is then this much wider than 1280 units.
	var stretch := minf(size.x/base.x,size.y/base.y)
	return minf(chosen,maxf(1.0,size.x/(UI_MIN_WIDTH*stretch)))

func apply_ui_scale() -> void:
	var window := get_tree().root
	var scale := effective_ui_scale()
	if not is_equal_approx(window.content_scale_factor,scale): window.content_scale_factor = scale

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
