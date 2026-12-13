extends Control
## The end of a match (docs/END_SCREEN.md). When the skirmish has an outcome, a moment later a banner says VICTORY or
## DEFEAT (in a spectated match, which side won), why, and how long the match took, over the game, which goes on
## under it. From the banner: the score screen (S), Keep playing (Esc) or the main menu.
##
## The score screen has StarCraft's tabs, for both sides side by side: Summary (units made, lost and killed,
## buildings built, lost and razed, resources collected and spent, the largest army and the most workers), Units and
## Buildings (each kind, with its portrait), Resources (each kind collected, spent and held at the end) and Graphs
## (army, workers, buildings, stock and resources collected over the match). Keys 1 to 5 choose a tab. From it: Watch
## replay (the match's replay, saved there and then), Rematch, Keep playing and the main menu. Kept playing, a Score
## screen button at the top of the window brings it back. The numbers come from MatchStats (`$Stats`), which stops
## with the outcome.
##
## Each faction has its own look: the Cyborgs' bronze panels and frame, or the Knights' cobalt and navy panels, their
## silver-gold border and frame (the styles are the scene's `knights_*` StyleBoxes), and a motto under the title.
const TeamColors := preload("res://scripts/units/team_colors.gd")
const MatchStats := preload("res://scripts/gameplay/match_stats.gd")
const RENDER_PATH := "res://assets/ui/renders/%s.png"
const ICON_PATH := "res://assets/ui/icons/%s.svg"
## Seconds from the outcome to the banner, so the last moment of the match can be seen.
const BANNER_DELAY := 1.5
const TABS: Array[String] = ["Summary","Units","Buildings","Resources","Graphs"]
const TAB_KEYS: Array[Key] = [KEY_1,KEY_2,KEY_3,KEY_4,KEY_5]
const RESOURCE_NAMES := {&"energy": "Energy", &"iron": "Iron", &"wood": "Wood", &"coal": "Coal", &"food": "Food"}
const WIN_COLOUR := Color(0.98,0.78,0.36)
const LOSS_COLOUR := Color(0.93,0.36,0.3)
const BETTER_COLOUR := Color(1.0,0.93,0.72)
const PLAIN_COLOUR := Color(0.78,0.75,0.66)
const HEADING_COLOUR := Color(0.95,0.7,0.3)
const KNIGHTS := &"arthurian_knights"
const KNIGHTS_WIN_COLOUR := Color(0.95,0.88,0.62)
## The motto under the title, by faction: [won, lost].
const MOTTOS := {&"cyborgs": ["DIRECTIVE COMPLETE","SYSTEMS LOST"], KNIGHTS: ["THE REALM PREVAILS","THE REALM HAS FALLEN"]}
## Summary rows: the title, how to read it from a side, and whether more is better.
const SUMMARY: Array = [
	["Units made", "made", true], ["Units lost", "lost", false], ["Units killed", "killed", true],
	["Buildings built", "built", true], ["Buildings lost", "buildings_lost", false], ["Buildings razed", "razed", true],
	["Resources collected", "collected", true], ["Resources spent", "spent", true],
	["Largest army", "army_peak", true], ["Most workers", "workers_peak", true]]

## The Knights' panels, score-screen pages and chosen tab; the scene's own styles are the Cyborgs'.
@export var knights_panel: StyleBox
@export var knights_page: StyleBox
@export var knights_pressed: StyleBox

@onready var stats = $Stats
@onready var setup = get_node_or_null("/root/MatchSetup")
@onready var game = get_tree().get_first_node_in_group("skirmish")
## "player" when the player won, "enemy" when they lost, "" when the line names neither.
var winner := ""
var tab := "Summary"
var _banner_left := INF
var _icons := {}
## The scene's own (Cyborg) panel styles, kept while the Knights' are shown.
var _own_styles := {}

func _ready() -> void:
	visible = false
	%Reopen.visible = false
	stats.finished.connect(_on_finished)
	%ScoreButton.pressed.connect(show_score)
	%KeepPlaying.pressed.connect(keep_playing)
	%BackToGame.pressed.connect(keep_playing)
	%Reopen.pressed.connect(show_score)
	%BannerMenu.pressed.connect(main_menu)
	%ScoreMenu.pressed.connect(main_menu)
	%WatchReplay.pressed.connect(watch_replay)
	%Rematch.pressed.connect(rematch)
	for i in range(TABS.size()):
		get_node("%Tab"+TABS[i]).pressed.connect(choose_tab.bind(TABS[i]))
	for series in %Graph.SERIES:
		get_node("%Series"+series.capitalize()).pressed.connect(func(): %Graph.series = series)
	if setup != null and setup.return_scene != "":
		%BannerMenu.text = "Back to editor"
		%ScoreMenu.text = "Back to editor"

func _process(delta: float) -> void:
	if _banner_left == INF: return
	_banner_left -= delta
	if _banner_left <= 0.0:
		_banner_left = INF
		show_banner()

func _on_finished() -> void:
	winner = MatchStats.ReplayRecorder.winner_of(stats.outcome)
	_banner_left = BANNER_DELAY

## Whether the match has ended.
func over() -> bool:
	return not stats.running and stats.outcome != ""

## VICTORY or DEFEAT over the game.
func show_banner() -> void:
	_fill_heading()
	visible = true
	$Dim.visible = true
	$Banner.visible = true
	$Score.visible = false
	%Reopen.visible = false
	%ScoreButton.grab_focus()

## The score screen, on the tab last chosen.
func show_score() -> void:
	if not over(): return
	_fill_heading()
	_fill()
	visible = true
	$Dim.visible = true
	$Banner.visible = false
	$Score.visible = true
	%Reopen.visible = false
	choose_tab(tab)

## Back to the game; the Score screen button at the top brings the numbers back.
func keep_playing() -> void:
	$Dim.visible = false
	$Banner.visible = false
	$Score.visible = false
	%Reopen.visible = true
	visible = true

func main_menu() -> void:
	if setup != null: setup.to_menu()
	else: get_tree().change_scene_to_file("res://scenes/ui/main_menu.tscn")

func rematch() -> void:
	if setup != null: setup.restart()
	else: get_tree().reload_current_scene()

## The match's replay, saved now, in the replay viewer.
func watch_replay() -> void:
	var path := _replay()
	if path != "" and setup != null: setup.watch_replay(path)

func _recorder() -> Node:
	return game.get_node_or_null("ReplayRecorder") if game != null else null

func _replay() -> String:
	var recorder := _recorder()
	if recorder == null: return ""
	return recorder.saved_path if recorder.saved_path != "" else recorder.save()

func choose_tab(name_: String) -> void:
	tab = name_
	for other in TABS:
		get_node("%Tab"+other).set_pressed_no_signal(other == name_)
		get_node("%"+other+"Page").visible = other == name_

func _input(event: InputEvent) -> void:
	if not visible or not (event is InputEventKey) or not event.pressed or event.echo: return
	if $Banner.visible:
		if event.keycode == KEY_S: show_score()
		elif event.keycode == KEY_ESCAPE: keep_playing()
		else: return
	elif $Score.visible:
		var index := TAB_KEYS.find(event.keycode)
		if index >= 0: choose_tab(TABS[index])
		elif event.keycode == KEY_ESCAPE: keep_playing()
		else: return
	else: return
	get_viewport().set_input_as_handled()

# --- Filling in --------------------------------------------------------------------------------------------------

func _spectating() -> bool:
	return setup != null and setup.configured and setup.mode == "spectate"

## The title for the outcome, from the player's side (or the winner's, spectating).
func title() -> String:
	if _spectating(): return "WEST WINS" if winner == "player" else ("EAST WINS" if winner == "enemy" else "MATCH OVER")
	return "VICTORY" if winner == "player" else ("DEFEAT" if winner == "enemy" else "MATCH OVER")

## The outcome line without its title: "The enemy has no buildings left."
func reason() -> String:
	var line: String = stats.outcome
	var at := line.find("—")
	var text := line.substr(at+1).strip_edges() if at >= 0 else line
	return text.substr(0,1).to_upper()+text.substr(1) if text != "" else ""

## "Two Lakes · 12:34".
func match_line() -> String:
	var parts: Array[String] = []
	if setup != null and setup.configured: parts.append(str(setup.MAPS[setup.map_id].name))
	parts.append(clock(stats.time))
	return " · ".join(parts)

## A side's name on the score screen: "You (Cyborgs)", "AI (Knights)", "West AI (Cyborgs)".
func side_name(team: String) -> String:
	var faction := ""
	if setup != null and setup.configured: faction = " (%s)" % setup.faction_name(team)
	if _spectating(): return ("West AI" if team == "player" else "East AI")+faction
	return ("You" if team == "player" else "AI")+faction

static func clock(seconds: float) -> String:
	var whole := int(seconds)
	return "%d:%02d:%02d" % [whole/3600,whole/60%60,whole%60] if whole >= 3600 else "%d:%02d" % [whole/60,whole%60]

## Whose look the screens take: the player's faction, or the winner's when spectating.
func faction() -> StringName:
	if setup == null or not setup.configured: return &"cyborgs"
	var team := winner if _spectating() and winner != "" else "player"
	return setup.factions.get(team,&"cyborgs")

## The motto under the title: the faction's for a win or a loss, none for an outcome that names no winner.
func motto() -> String:
	if winner == "": return ""
	var lines: Array = MOTTOS.get(faction(),MOTTOS[&"cyborgs"])
	return lines[1] if winner == "enemy" and not _spectating() else lines[0]

func _fill_heading() -> void:
	var look := faction()
	var knights := look == KNIGHTS
	%Frame.style = look
	%ScoreFrame.style = look
	var panels := {$Banner/Panel: knights_panel, $Score/Panel: knights_panel, %Pages: knights_page}
	for panel in panels:
		if not _own_styles.has(panel): _own_styles[panel] = panel.get_theme_stylebox(&"panel")
		panel.add_theme_stylebox_override(&"panel",panels[panel] if knights else _own_styles[panel])
	for button in _toggles():
		if knights: button.add_theme_stylebox_override(&"pressed",knights_pressed)
		else: button.remove_theme_stylebox_override(&"pressed")
	var lost := winner == "enemy" and not _spectating()
	var colour := LOSS_COLOUR if lost else (KNIGHTS_WIN_COLOUR if knights else WIN_COLOUR)
	for label in [%Title,%ScoreTitle]:
		label.text = title()
		label.add_theme_color_override(&"font_color",colour)
	%Motto.text = motto()
	%Motto.visible = %Motto.text != ""
	%Motto.add_theme_color_override(&"font_color",colour.darkened(0.15))
	%Reason.text = reason()
	%MatchLine.text = match_line()
	%ScoreLine.text = match_line()
	%WatchReplay.visible = _recorder() != null and setup != null
	%Rematch.visible = setup != null and setup.return_scene == ""

## The tab and graph-series buttons, which show the faction's pressed style.
func _toggles() -> Array:
	var buttons: Array = []
	for name_ in TABS: buttons.append(get_node("%Tab"+name_))
	for series in %Graph.SERIES: buttons.append(get_node("%Series"+series.capitalize()))
	return buttons

func _fill() -> void:
	%PlayerName.text = side_name("player")
	%PlayerName.add_theme_color_override(&"font_color",TeamColors.of("player").lightened(0.25))
	%EnemyName.text = side_name("enemy")
	%EnemyName.add_theme_color_override(&"font_color",TeamColors.of("enemy").lightened(0.25))
	_fill_summary()
	_fill_kinds(%UnitsGrid,["made","lost","killed"],["Made","Lost","Killed"])
	_fill_kinds(%BuildingsGrid,["built","buildings_lost","razed"],["Built","Lost","Razed"])
	_fill_resources()
	%Graph.timeline = stats.timeline

func _value(team: String, key: String) -> int:
	var value = stats.teams[team][key]
	return MatchStats.total(value) if value is Dictionary else int(value)

func _fill_summary() -> void:
	var grid: GridContainer = %SummaryGrid
	_clear(grid)
	_cell(grid,"",PLAIN_COLOUR)
	_cell(grid,side_name("player"),TeamColors.of("player").lightened(0.25),true)
	_cell(grid,side_name("enemy"),TeamColors.of("enemy").lightened(0.25),true)
	for row in SUMMARY:
		var mine := _value("player",row[1])
		var theirs := _value("enemy",row[1])
		_cell(grid,row[0],PLAIN_COLOUR)
		for value in [mine,theirs]:
			var best: bool = mine != theirs and (value == maxi(mine,theirs)) == row[2]
			_cell(grid,_number(value),BETTER_COLOUR if best else PLAIN_COLOUR,true,best)

## One row a kind of unit or building, with each side's counts under `keys`.
func _fill_kinds(grid: GridContainer, keys: Array, titles: Array) -> void:
	_clear(grid)
	var names := {}
	for team in MatchStats.TEAMS:
		for key in keys:
			for name_ in stats.teams[team][key]: names[name_] = true
	_blank(grid)
	_cell(grid,"",PLAIN_COLOUR)
	for team in MatchStats.TEAMS:
		for title_ in titles: _cell(grid,title_,TeamColors.of(team).lightened(0.25),true)
	if names.is_empty():
		_blank(grid)
		_cell(grid,"None",PLAIN_COLOUR)
		for i in range(keys.size()*2): _cell(grid,"–",PLAIN_COLOUR,true)
		return
	var sorted: Array = names.keys()
	sorted.sort()
	for name_ in sorted:
		var icon := TextureRect.new()
		icon.custom_minimum_size = Vector2(36,36)
		icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		icon.texture = portrait(stats.icon_named(name_))
		grid.add_child(icon)
		_cell(grid,name_,PLAIN_COLOUR)
		for team in MatchStats.TEAMS:
			for key in keys:
				var count := int(stats.teams[team][key].get(name_,0))
				_cell(grid,str(count) if count > 0 else "–",BETTER_COLOUR if count > 0 else PLAIN_COLOUR,true)

func _fill_resources() -> void:
	var grid: GridContainer = %ResourcesGrid
	_clear(grid)
	_blank(grid)
	_cell(grid,"",PLAIN_COLOUR)
	for team in MatchStats.TEAMS:
		for title_ in ["Collected","Spent","Held"]: _cell(grid,title_,TeamColors.of(team).lightened(0.25),true)
	var held := {}
	for team in MatchStats.TEAMS: held[team] = stats.holdings(team) if stats.is_inside_tree() else PackedInt32Array()
	for i in range(MatchStats.KINDS.size()):
		var kind: StringName = MatchStats.KINDS[i]
		var icon := TextureRect.new()
		icon.custom_minimum_size = Vector2(24,24)
		icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		icon.texture = _load(ICON_PATH % ("res_"+str(kind)))
		grid.add_child(icon)
		_cell(grid,RESOURCE_NAMES[kind],PLAIN_COLOUR)
		for team in MatchStats.TEAMS:
			var side: Dictionary = stats.teams[team]
			var final_: int = held[team][i] if held[team].size() > i else 0
			for value in [side.collected[kind],side.spent[kind],final_]: _cell(grid,_number(value),PLAIN_COLOUR,true)

# An empty cell for the portrait column's heading.
func _blank(grid: Container) -> void:
	var gap := Control.new()
	gap.mouse_filter = Control.MOUSE_FILTER_IGNORE
	grid.add_child(gap)

func _clear(grid: Container) -> void:
	for child in grid.get_children():
		grid.remove_child(child)
		child.queue_free()

func _cell(grid: Container, text: String, colour: Color, number := false, bold := false) -> Label:
	var label := Label.new()
	label.text = text
	label.add_theme_color_override(&"font_color",colour)
	label.add_theme_font_size_override(&"font_size",17 if bold else 15)
	if number:
		label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		label.custom_minimum_size.x = 92
	else: label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	grid.add_child(label)
	return label

static func _number(value: int) -> String:
	var text := str(absi(value))
	var grouped := ""
	while text.length() > 3:
		grouped = ","+text.substr(text.length()-3)+grouped
		text = text.substr(0,text.length()-3)
	return ("-" if value < 0 else "")+text+grouped

## A unit's or building's render, else its glyph, else nothing.
func portrait(id: String) -> Texture2D:
	if id == "": return null
	var texture := _load(RENDER_PATH % id)
	return texture if texture != null else _load(ICON_PATH % id)

func _load(path: String) -> Texture2D:
	if not _icons.has(path): _icons[path] = load(path) if ResourceLoader.exists(path) else null
	return _icons[path]

