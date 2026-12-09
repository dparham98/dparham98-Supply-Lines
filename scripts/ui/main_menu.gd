extends Control
## The main menu (docs/MAIN_MENU.md): the game opens here, on a front screen after StarCraft's whose tiles open the
## ways to play and the options. Each screen is a child of Center, shown one at a time; Back or Esc returns.
## - VS AI: one AI opponent, no opponent, or an AI on each side to watch, and each side's faction, on Two Lakes.
## - Ranked ladder: queue for a 1 v 1 with your faction's unit on your side (scenes/ui/faction_card.tscn). There is no
##   ladder server yet, so a search runs its clock and never finds an opponent; Practice vs AI plays the computer now.
## - Custom games: the list of lobbies to join (always empty until custom games are online), and Create game, which
##   hosts a lobby. A lobby whose other slot is the Computer or Closed starts at once, as VS AI or the sandbox.
## - Options: the Graphics and Hotkeys panels, shown in the menu's place, and the volumes.
## Every match starts through MatchSetup, which keeps what the menu showed (`MatchSetup.menu_state`), so the menu opens
## again on the screen the last match was started from.
## The faction lists are saved in the scenes in this order.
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
## The screens under Center, and where Back (Esc) goes from each.
const SCREENS: Array[String] = ["Front","Skirmish","Ladder","Custom","Lobby","Options"]
const BACK := {"Skirmish": "Front", "Ladder": "Front", "Custom": "Front", "Lobby": "Custom", "Options": "Front"}
## The front screen's tile for each screen it opens, focused again on the way back.
const TILES := {"Skirmish": "VsAITile", "Ladder": "LadderTile", "Custom": "CustomTile", "Options": "OptionsTile"}
## The control each screen focuses when it opens.
const FOCUS := {"Skirmish": "Start", "Ladder": "FindMatch", "Custom": "CreateGame", "Lobby": "LobbyStart", "Options": "GraphicsOpen"}
## The ladder's faction buttons, in this order; Random picks a faction when a match starts.
const LADDER_FACTIONS: Array[StringName] = [&"cyborgs",&"arthurian_knights",&"random"]
const LADDER_BUTTONS: Array[String] = ["LadderCyborgs","LadderKnights","LadderRandom"]
## The lobby's other slot, in the order of its list, and the match each one starts ("" waits for a player).
const SLOT_TYPES: Array[String] = ["computer","open","closed"]
const SLOT_MODES := {"computer": "ai", "open": "", "closed": "sandbox"}
const SLOT_NOTES := {
	"computer": "The computer plays the East start. Start game to play it now.",
	"open": "Waiting for a player to join. Custom games aren't online yet, so no one can: set the slot to Computer or Closed to start now.",
	"closed": "Nobody plays the East start: you build alone, as in the sandbox, and nothing attacks.",
}
var mode := "ai"
var screen := "Front"
var ladder_faction: StringName = &"cyborgs"
## True while the ladder searches; `search_time` is how long it has (seconds).
var searching := false
var search_time := 0.0
## The lobbies listed to join, each a Dictionary of name, host, map and players. None until custom games are online.
var lobbies: Array[Dictionary] = []
var _fade: Tween
@onready var setup = get_node_or_null("/root/MatchSetup")
@onready var settings = get_node_or_null("/root/GameSettings")
func _ready() -> void:
	get_tree().paused = false
	# The front screen.
	for target in TILES: get_node("%"+TILES[target]).pressed.connect(show_screen.bind(target))
	%Quit.pressed.connect(func(): get_tree().quit())
	for back_button in ["SkirmishBack","LadderBack","CustomBack","LobbyBack","OptionsBack"]: get_node("%"+back_button).pressed.connect(back)
	# VS AI.
	%ModeAI.toggled.connect(_on_mode.bind("ai"))
	%ModeSandbox.toggled.connect(_on_mode.bind("sandbox"))
	%ModeSpectate.toggled.connect(_on_mode.bind("spectate"))
	%PlayerFaction.item_selected.connect(func(_index: int) -> void: refresh())
	%Start.pressed.connect(start)
	# The ladder.
	for i in range(LADDER_BUTTONS.size()): get_node("%"+LADDER_BUTTONS[i]).toggled.connect(_on_ladder_faction.bind(LADDER_FACTIONS[i]))
	%FindMatch.pressed.connect(func() -> void: set_searching(not searching))
	%LadderPractice.pressed.connect(practice)
	# Custom games and the lobby.
	%Lobbies.item_selected.connect(_show_lobby)
	%CreateGame.pressed.connect(show_screen.bind("Lobby"))
	%CreateFromEmpty.pressed.connect(show_screen.bind("Lobby"))
	for list in ["HostFaction","SlotType","SlotFaction"]: get_node("%"+list).item_selected.connect(func(_index: int) -> void: refresh_lobby())
	%LobbyStart.pressed.connect(start_lobby)
	%LobbyMaps.select(0)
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
	# The menu opens as the last match left it: the screen, the match and the choices on the ladder and in the lobby.
	var opening := "Front"
	if setup != null and setup.configured:
		{"ai": %ModeAI, "sandbox": %ModeSandbox, "spectate": %ModeSpectate}[setup.mode].button_pressed = true
		%PlayerFaction.select(maxi(0,FACTION_ORDER.find(setup.factions.player)))
		%EnemyFaction.select(maxi(0,FACTION_ORDER.find(setup.factions.enemy)))
		var state: Dictionary = setup.menu_state
		opening = state.get("screen","Front")
		var ladder_index := LADDER_FACTIONS.find(state.get("ladder_faction",&"cyborgs"))
		if ladder_index >= 0: get_node("%"+LADDER_BUTTONS[ladder_index]).button_pressed = true
		%GameName.text = state.get("game_name",%GameName.text)
		%HostFaction.select(clampi(state.get("host_faction",0),0,%HostFaction.item_count-1))
		%SlotType.select(clampi(state.get("slot_type",0),0,%SlotType.item_count-1))
		%SlotFaction.select(clampi(state.get("slot_faction",0),0,%SlotFaction.item_count-1))
	refresh()
	show_lobbies(lobbies)
	show_screen(opening if opening in SCREENS else "Front",true)
## Shows one screen and focuses its main control. A screen opened from a tile focuses that tile when it is left.
func show_screen(target: String, instant := false) -> void:
	if screen == "Ladder" and target != "Ladder": set_searching(false)
	var from := screen
	screen = target
	for each in SCREENS: get_node("%"+each).visible = each == target
	refresh()
	var shown: Control = get_node("%"+target)
	if _fade: _fade.kill()
	if instant: shown.modulate.a = 1.0
	else:
		shown.modulate.a = 0.0
		_fade = create_tween()
		_fade.tween_property(shown,"modulate:a",1.0,0.16)
	if target == "Front": get_node("%"+TILES.get(from,"VsAITile")).grab_focus()
	elif FOCUS.has(target) and get_node("%"+FOCUS[target]).is_visible_in_tree(): get_node("%"+FOCUS[target]).grab_focus()
func back() -> void:
	if BACK.has(screen): show_screen(BACK[screen])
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
## Esc closes the Graphics panel, then stops a ladder search, then goes back a screen. The Hotkeys panel takes its
## own Esc first.
func _unhandled_input(event: InputEvent) -> void:
	if not event.is_action_pressed("ui_cancel"): return
	if %GraphicsPanel.visible: close_graphics()
	elif searching: set_searching(false)
	elif BACK.has(screen) and $Center.visible: back()
	else: return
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
		var keys := "Every key is on its default." if changed == 0 else "%d %s changed." % [changed,"key" if changed == 1 else "keys"]
		%HotkeysOpen.tooltip_text = "Rebind the command, build and camera keys. Kept for next time.\n"+keys
		%HotkeysSummary.text = keys
	%EnemyRow.visible = mode != "sandbox"
	%PlayerSide.text = "West AI" if mode == "spectate" else "You"
	%EnemySide.text = "East AI" if mode == "spectate" else "AI opponent"
	%Start.text = "Start watching" if mode == "spectate" else "Start match"
	_lock_for_ai(%PlayerFaction,mode == "spectate")
	_lock_for_ai(%EnemyFaction,true)
	%SkirmishCard.side = "WEST AI" if mode == "spectate" else "YOU"
	%SkirmishCard.faction = faction(%PlayerFaction)
	refresh_ladder()
	refresh_lobby()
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
## Starts the VS AI match chosen.
func start() -> bool:
	if setup == null: return false
	_remember("Skirmish")
	return setup.start(mode,faction(%PlayerFaction),faction(%EnemyFaction))
## Keeps the screen a match starts from and the choices that aren't part of the match, so the menu opens the same way
## after it.
func _remember(from: String) -> void:
	if setup == null: return
	setup.menu_state = {"screen": from, "ladder_faction": ladder_faction, "game_name": %GameName.text,
		"host_faction": %HostFaction.selected, "slot_type": %SlotType.selected, "slot_faction": %SlotFaction.selected}

# The ranked ladder.
func _on_ladder_faction(on: bool, id: StringName) -> void:
	if on:
		ladder_faction = id
		refresh_ladder()
## Starts or stops the search. The faction is locked while it searches.
func set_searching(on: bool) -> void:
	searching = on
	search_time = 0.0
	refresh_ladder()
func refresh_ladder() -> void:
	%LadderYou.faction = ladder_faction
	%LadderYou.detail = "Picked when the match starts" if ladder_faction == &"random" else ""
	for button in LADDER_BUTTONS: get_node("%"+button).disabled = searching
	%FindMatch.text = "Cancel search" if searching else "Find match"
	%FindMatch.tooltip_text = "Stop searching (Esc)." if searching else "Search the ranked ladder for an opponent. A preview: no ladder server is connected yet, so none will be found."
	%LadderOpponent.detail = "Searching…" if searching else "Not searching"
	%LadderOpponent.preview().still = not searching
	%OpponentNote.text = "No ladder server yet: none will be found." if searching else "Find match to start searching."
	_show_search()
func _show_search() -> void:
	var seconds := int(search_time)
	%QueueTime.text = "%d:%02d" % [seconds/60,seconds%60]
	%QueueStatus.text = ("Searching for an opponent"+".".repeat(1+seconds%3)) if searching else "Pick a faction, then Find match."
func _process(delta: float) -> void:
	if not searching: return
	var before := int(search_time)
	search_time += delta
	if int(search_time) != before: _show_search()
## Plays the computer now on Two Lakes as the queued faction (Random picks one); the computer's faction is random, as
## an opponent's on the ladder would be.
func practice() -> bool:
	if setup == null: return false
	set_searching(false)
	var mine := ladder_faction if ladder_faction != &"random" else _random_faction(false)
	var theirs := _random_faction(true)
	_remember("Ladder")
	return setup.start("ai",mine,theirs)
## A faction at random from those a player can play, or with `ai_only`, those an AI can.
func _random_faction(ai_only: bool) -> StringName:
	var open := FACTION_ORDER.filter(func(id: StringName) -> bool: return setup.ai_playable(id) if ai_only else setup.playable(id))
	return open.pick_random() if not open.is_empty() else FACTION_ORDER[0]

# Custom games.
## Lists the lobbies to join: each a Dictionary of name, host, map and players. Nothing calls this with any until custom
## games are online, so the list shows its empty state.
func show_lobbies(list: Array[Dictionary]) -> void:
	lobbies = list
	var tree: Tree = %Lobbies
	tree.clear()
	var top := tree.create_item()
	for lobby in lobbies:
		var row := tree.create_item(top)
		for column in range(4): row.set_text(column,str(lobby.get(["name","host","map","players"][column],"")))
	tree.visible = not lobbies.is_empty()
	%LobbiesEmpty.visible = lobbies.is_empty()
	%DetailName.text = "No lobby selected"
	%DetailBody.text = "Select a lobby to see its map, host and players."
func _show_lobby() -> void:
	var row: TreeItem = %Lobbies.get_selected()
	if row == null: return
	var lobby: Dictionary = lobbies[row.get_index()]
	%DetailName.text = str(lobby.get("name",""))
	%DetailBody.text = "Hosted by %s on %s · %s players.\nJoining needs the online service, which isn't connected yet." % [lobby.get("host","?"),lobby.get("map","?"),lobby.get("players","?")]
func slot_type() -> String:
	return SLOT_TYPES[clampi(%SlotType.selected,0,SLOT_TYPES.size()-1)]
func refresh_lobby() -> void:
	var type := slot_type()
	_lock_for_ai(%SlotFaction,true)
	%SlotFaction.visible = type == "computer"
	%SlotWaiting.visible = not %SlotFaction.visible
	%SlotWaiting.text = "Their choice" if type == "open" else "—"
	%SlotNote.text = SLOT_NOTES[type]
	%LobbyStart.disabled = SLOT_MODES[type] == ""
	%LobbyStart.tooltip_text = "Waiting for a player to join the open slot." if %LobbyStart.disabled else "Start the game on Two Lakes."
	%LobbyCard.faction = faction(%HostFaction)
## Starts the lobby's game: against the computer, or alone when the other slot is closed. An open slot waits.
func start_lobby() -> bool:
	var lobby_mode: String = SLOT_MODES[slot_type()]
	if setup == null or lobby_mode == "": return false
	_remember("Lobby")
	return setup.start(lobby_mode,faction(%HostFaction),faction(%SlotFaction))
