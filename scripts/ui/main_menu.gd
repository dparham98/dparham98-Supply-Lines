extends Control
## The main menu (docs/MAIN_MENU.md): the game opens here. Choose the match (one AI opponent, no opponent, or an AI
## on each side to watch) and each side's faction, then Start match loads Two Lakes set up that way (MatchSetup).
## The faction lists are saved in the scene in this order. The AI only plays the Cyborgs, so the Knights are for
## You alone: locked on the AI's row, and on yours while spectating (the West start is an AI then).
const FACTION_ORDER: Array[StringName] = [&"cyborgs",&"arthurian_knights"]
const NOTES := {
	"ai": "You take the West start. The AI takes the East and plays by your rules: same economy, same fog. As the Knights you start with a Keep and two Forester Maidens.",
	"sandbox": "You take the West start alone. The East start is empty and nothing attacks: build and test freely.",
	"spectate": "An AI plays each start. You watch the whole map, without fog, and can inspect anything, but give no orders.",
}
## One line under the Shadows choice for each level (GameSettings, docs/SETTINGS.md).
const SHADOW_NOTES := {
	"high": "Soft shadows in four cascades, as the maps are lit.",
	"medium": "Two cascades: a little softer in the distance, a little cheaper.",
	"low": "Two cascades on a smaller map, with hard edges: cheaper still.",
	"off": "No sun shadows: the cheapest, and flatter to look at.",
}
## The Graphics settings panel's lists (docs/SETTINGS.md): each one's node and the GameSettings choice it sets. The
## lists are saved in the scene in the order of GameSettings.CHOICES.
const GRAPHICS := {"Antialiasing": "antialiasing", "RenderScale": "render_scale", "AmbientOcclusion": "ambient_occlusion",
	"Glow": "glow", "SceneryMotion": "scenery_motion", "GroundMarks": "ground_marks", "Vsync": "vsync"}
const MAP_EDITOR := "res://scenes/editor/map_editor.tscn"
var mode := "ai"
@onready var setup = get_node_or_null("/root/MatchSetup")
@onready var settings = get_node_or_null("/root/GameSettings")
func _ready() -> void:
	get_tree().paused = false
	%ModeAI.toggled.connect(_on_mode.bind("ai"))
	%ModeSandbox.toggled.connect(_on_mode.bind("sandbox"))
	%ModeSpectate.toggled.connect(_on_mode.bind("spectate"))
	%Start.pressed.connect(start)
	%Quit.pressed.connect(func(): get_tree().quit())
	# The map editor writes the project's own files, which only a run from the Godot editor can.
	%MapEditor.visible = OS.has_feature("editor")
	%MapEditor.pressed.connect(func(): get_tree().change_scene_to_file(MAP_EDITOR))
	# Graphics: saved as soon as they're chosen, and set on the map when it loads.
	%GraphicsOpen.visible = settings != null
	%GraphicsOpen.pressed.connect(open_graphics)
	%GraphicsClose.pressed.connect(close_graphics)
	%ShadowQuality.item_selected.connect(_on_shadow_quality)
	%Preset.item_selected.connect(_on_preset)
	for list in GRAPHICS: get_node("%"+list).item_selected.connect(_on_graphics.bind(GRAPHICS[list]))
	# Hotkeys (docs/CUSTOM_HOTKEYS.md): saved as soon as they're set, and in force at once.
	%HotkeysOpen.visible = settings != null
	%HotkeysOpen.pressed.connect(open_hotkeys)
	%HotkeySettings.closed.connect(close_hotkeys)
	# The menu opens on the last match chosen.
	if setup != null and setup.configured:
		{"ai": %ModeAI, "sandbox": %ModeSandbox, "spectate": %ModeSpectate}[setup.mode].button_pressed = true
		%PlayerFaction.select(maxi(0,FACTION_ORDER.find(setup.factions.player)))
		%EnemyFaction.select(maxi(0,FACTION_ORDER.find(setup.factions.enemy)))
	refresh()
	%Start.grab_focus()
func _on_shadow_quality(index: int) -> void:
	if settings != null: settings.set_shadow_quality(settings.SHADOW_LEVELS[clampi(index,0,settings.SHADOW_LEVELS.size()-1)])
	refresh()
func _on_graphics(index: int, key: String) -> void:
	if settings != null: settings.set_choice(key,settings.CHOICES[key][clampi(index,0,settings.CHOICES[key].size()-1)])
	refresh()
func _on_preset(index: int) -> void:
	# Custom, the last item, only reports that the choices match no preset.
	if settings != null and index < settings.PRESETS.size(): settings.set_preset(settings.PRESETS[index])
	refresh()
func open_graphics() -> void:
	$Center.visible = false
	%GraphicsPanel.visible = true
	%GraphicsClose.grab_focus()
func close_graphics() -> void:
	%GraphicsPanel.visible = false
	$Center.visible = true
	%GraphicsOpen.grab_focus()
func open_hotkeys() -> void:
	$Center.visible = false
	%HotkeySettings.open()
func close_hotkeys() -> void:
	$Center.visible = true
	refresh()
	%HotkeysOpen.grab_focus()
func _unhandled_input(event: InputEvent) -> void:
	if %GraphicsPanel.visible and event.is_action_pressed("ui_cancel"):
		close_graphics()
		get_viewport().set_input_as_handled()
func _on_mode(on: bool, new_mode: String) -> void:
	if on: set_mode(new_mode)
func set_mode(new_mode: String) -> void:
	mode = new_mode
	refresh()
func refresh() -> void:
	%ModeNote.text = NOTES[mode]
	%ShadowNote.visible = settings != null
	if settings != null:
		%ShadowNote.text = SHADOW_NOTES[settings.shadow_quality]
		%ShadowQuality.select(maxi(0,settings.SHADOW_LEVELS.find(settings.shadow_quality)))
		for list in GRAPHICS: get_node("%"+list).select(maxi(0,settings.CHOICES[GRAPHICS[list]].find(settings.choice(GRAPHICS[list]))))
		var preset: String = settings.preset()
		%Preset.select(settings.PRESETS.find(preset) if preset != "custom" else settings.PRESETS.size())
		%Preset.set_item_disabled(settings.PRESETS.size(),true)
		%GraphicsSummary.text = "Preset: "+%Preset.get_item_text(%Preset.selected)
		var changed: int = settings.hotkeys.size()
		%HotkeysOpen.tooltip_text = "Rebind the command, build and camera keys. Kept for next time.
"+("Every key is on its default." if changed == 0 else "%d %s changed." % [changed,"key" if changed == 1 else "keys"])
	%EnemyRow.visible = mode != "sandbox"
	%PlayerSide.text = "West AI" if mode == "spectate" else "You"
	%EnemySide.text = "East AI" if mode == "spectate" else "AI opponent"
	%Start.text = "Start watching" if mode == "spectate" else "Start match"
	_lock_for_ai(%PlayerFaction,mode == "spectate")
	_lock_for_ai(%EnemyFaction,true)
## Locks the factions an AI can't play on a row an AI plays, and moves its choice off one.
func _lock_for_ai(option: OptionButton, ai_side: bool) -> void:
	if setup == null: return
	for i in range(FACTION_ORDER.size()):
		var id := FACTION_ORDER[i]
		var locked: bool = not (setup.ai_playable(id) if ai_side else setup.playable(id))
		option.set_item_disabled(i,locked)
		option.set_item_text(i,setup.FACTIONS[id].name+(" · You only" if locked and setup.playable(id) else ""))
	if option.is_item_disabled(option.selected): option.select(0)
func faction(option: OptionButton) -> StringName:
	return FACTION_ORDER[clampi(option.selected,0,FACTION_ORDER.size()-1)]
func start() -> bool:
	if setup == null: return false
	return setup.start(mode,faction(%PlayerFaction),faction(%EnemyFaction))
