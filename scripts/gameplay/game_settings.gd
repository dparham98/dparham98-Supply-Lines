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
## Where the settings are kept. The tests point it at a file of their own, so they never change the player's.
var path := PATH

func _ready() -> void:
	load_settings()

func load_settings() -> void:
	shadow_quality = "high"
	var file := ConfigFile.new()
	if file.load(path) != OK: return
	var level := str(file.get_value("graphics","shadow_quality","high"))
	if level in SHADOW_LEVELS: shadow_quality = level

func save_settings() -> void:
	var file := ConfigFile.new()
	file.load(path)
	file.set_value("graphics","shadow_quality",shadow_quality)
	file.save(path)

func set_shadow_quality(level: String) -> void:
	if not level in SHADOW_LEVELS or level == shadow_quality: return
	shadow_quality = level
	save_settings()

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
