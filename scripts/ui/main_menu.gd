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
	# Shadows: saved as soon as they're chosen, and set on the map when it loads.
	%ShadowRow.visible = settings != null
	if settings != null: %ShadowQuality.select(maxi(0,settings.SHADOW_LEVELS.find(settings.shadow_quality)))
	%ShadowQuality.item_selected.connect(_on_shadow_quality)
	# Interface size (docs/HUD_SCALING.md): saved and applied at once, so the menu itself shows the new size.
	%InterfaceRow.visible = settings != null
	if settings != null:
		%InterfaceSize.select(maxi(0,settings.UI_SCALES.find(settings.ui_scale)))
		get_tree().root.size_changed.connect(refresh)
	get_tree().root.size_changed.connect(_fit_panel)
	$Center/Panel.resized.connect(_fit_panel)
	_fit_panel.call_deferred()
	%InterfaceSize.item_selected.connect(_on_interface_size)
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
func _on_interface_size(index: int) -> void:
	if settings != null: settings.set_ui_scale(settings.UI_SCALES[clampi(index,0,settings.UI_SCALES.size()-1)])
	refresh()
func _on_mode(on: bool, new_mode: String) -> void:
	if on: set_mode(new_mode)
func set_mode(new_mode: String) -> void:
	mode = new_mode
	refresh()
func refresh() -> void:
	%ModeNote.text = NOTES[mode]
	%ShadowNote.visible = settings != null
	if settings != null: %ShadowNote.text = SHADOW_NOTES[settings.shadow_quality]
	%InterfaceNote.visible = settings != null
	if settings != null: %InterfaceNote.text = interface_note()
	%EnemyRow.visible = mode != "sandbox"
	%PlayerSide.text = "West AI" if mode == "spectate" else "You"
	%EnemySide.text = "East AI" if mode == "spectate" else "AI opponent"
	%Start.text = "Start watching" if mode == "spectate" else "Start match"
	_lock_for_ai(%PlayerFaction,mode == "spectate")
	_lock_for_ai(%EnemyFaction,true)
## A short window (a big Interface size in a wide one) shrinks the panel to fit, so Start match never leaves the screen.
## The CenterContainer is scaled about its middle: a container resets its children's scale when it lays them out.
func _fit_panel() -> void:
	var center: Control = $Center
	var panel: Control = $Center/Panel
	if panel.size.y <= 0.0: return
	var fit := minf(1.0,(get_viewport_rect().size.y-24.0)/panel.size.y)
	center.pivot_offset = center.size/2.0
	if not center.scale.is_equal_approx(Vector2.ONE*fit): center.scale = Vector2.ONE*fit
## The line under the Interface size choice: what 100% is, or what the window holds a bigger choice back to.
func interface_note() -> String:
	var shown: float = settings.effective_ui_scale()
	if settings.ui_scale_applies and shown < settings.ui_scale-0.001:
		return "%d%% here: a bigger size wouldn't fit this window's width. A wider window shows more." % roundi(shown*100)
	return "The HUD keeps its proportions in any window. 100% is its size in a 1280 × 900 window, grown to fit yours."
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
