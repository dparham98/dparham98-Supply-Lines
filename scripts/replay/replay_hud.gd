extends Control
## The replay viewer's HUD (docs/REPLAYS.md), laid out as StarCraft II's replay screen: the players along the top with
## their stock, workers and army; an observer panel under it (Resources, Army, Units, Production, Lost); the minimap
## at the bottom left, the selected unit in the middle and the playback controls at the bottom right. Every part is
## saved in scenes/replay/replay_hud.tscn; this script only fills it in from the viewer (replay_viewer.gd).
## Keys: P play or pause, + and - speed, comma and full stop skip 10 s, R A U D L the observer panels (the same key
## again hides it), V the vision, F follow the selected unit, Esc the menu.
const ReplayFile := preload("res://scripts/replay/replay_file.gd")
const TeamColors := preload("res://scripts/units/team_colors.gd")
const RENDER_PATH := "res://assets/ui/renders/%s.png"
const ICON_PATH := "res://assets/ui/icons/%s.svg"
const SIDES := {"player": "West", "enemy": "East"}
const TABS := ["resources","army","units","production","lost"]
const TAB_KEYS := {KEY_R: "resources", KEY_A: "army", KEY_U: "units", KEY_D: "production", KEY_L: "lost"}
const TAB_TITLES := {"resources": "Resources", "army": "Army", "units": "Units", "production": "Production", "lost": "Units lost"}
const SLOTS := 14
const VISION_NAMES := ["Everyone","West","East"]
## Seconds between refreshes of the panels that count things.
const REFRESH_SECONDS := 0.2
const MOTION_TEXT := ["Idle","Moving","Working","Fighting","Healing","Picking fruit"]

@export var viewer_path: NodePath = ^"../.."
var viewer: Node = null
## The observer panel showing, or "" for none.
var tab := "resources"
var _icons := {}
var _refresh_left := 0.0
var _syncing := false
var _scrubbing := false

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	viewer = get_node_or_null(viewer_path)
	%Menu.hide()
	%Problem.hide()
	if viewer == null: return
	viewer.loaded.connect(_on_loaded)
	viewer.changed.connect(_on_changed)
	viewer.selection_changed.connect(_show_selected)
	%Play.pressed.connect(viewer.toggle_play)
	%Restart.pressed.connect(viewer.seek.bind(0.0))
	%Back.pressed.connect(func() -> void: viewer.skip(-viewer.SKIP_SECONDS))
	%Forward.pressed.connect(func() -> void: viewer.skip(viewer.SKIP_SECONDS))
	%Slower.pressed.connect(viewer.slower)
	%Faster.pressed.connect(viewer.faster)
	%Leave.pressed.connect(viewer.leave)
	%Follow.pressed.connect(viewer.toggle_follow)
	%Vision.item_selected.connect(func(index: int) -> void: viewer.set_vision(viewer.VISIONS[index]))
	%Timeline.value_changed.connect(_on_timeline)
	%Timeline.drag_started.connect(func() -> void: _scrubbing = true)
	%Timeline.drag_ended.connect(func(_changed: bool) -> void:
		_scrubbing = false
		viewer.seek(%Timeline.value))
	%Resume.pressed.connect(close_menu)
	%FromStart.pressed.connect(func() -> void:
		close_menu()
		viewer.seek(0.0)
		viewer.play())
	%MenuLeave.pressed.connect(viewer.leave)
	%ProblemLeave.pressed.connect(viewer.leave)
	for name in TABS: get_node("%Tab"+name.capitalize()).pressed.connect(show_tab.bind(name))

func _on_loaded() -> void:
	if viewer.problem != "":
		%ProblemText.text = viewer.problem
		%Problem.show()
		return
	var header: Dictionary = viewer.header
	# The map, then the replay's own title, or its date when the title is the map's name and date.
	var map_name := str(header.get("map_name","?"))
	var title := ReplayFile.title_of(viewer.replay_path)
	if title.begins_with(map_name): title = str(header.get("date","")).replace("T"," ").left(16)
	%MapName.text = map_name+(" · "+title if not title.is_empty() else "")
	%Total.text = ReplayFile.clock(viewer.length)
	%Timeline.max_value = maxf(viewer.length,0.1)
	var players: Array = header.get("players",[])
	for team in SIDES:
		var side: String = SIDES[team]
		var player: Dictionary = {}
		for each in players:
			if each.team == team: player = each
		get_node("%"+side).visible = not player.is_empty()
		get_node("%"+side+"Row").visible = not player.is_empty()
		if player.is_empty(): continue
		var colour := TeamColors.of(team)
		get_node("%"+side+"Name").text = player.name
		get_node("%"+side+"Faction").text = "%s · %s" % [player.faction_name,side]
		get_node("%"+side+"Stripe").color = colour
		var row_name: Label = get_node("%"+side+"RowName")
		row_name.text = player.name
		row_name.add_theme_color_override(&"font_color",colour.lightened(0.25))
	show_tab(tab,true)
	_on_changed()
	_show_selected()
	_refresh()

func _process(delta: float) -> void:
	if viewer == null or viewer.frames.is_empty(): return
	%Clock.text = ReplayFile.clock(viewer.time)
	%Elapsed.text = %Clock.text
	if not _scrubbing:
		_syncing = true
		%Timeline.value = viewer.time
		_syncing = false
	_refresh_left -= delta/maxf(Engine.time_scale,0.01)
	if _refresh_left <= 0.0:
		_refresh_left = REFRESH_SECONDS
		_refresh()

func _on_timeline(value: float) -> void:
	if _syncing: return
	# Dragging shows each spot as it passes; a click on the bar jumps there.
	viewer.seek(value)

func _on_changed() -> void:
	%PlayGlyph.glyph = "pause" if viewer.playing else "play"
	%Play.tooltip_text = ("Pause" if viewer.playing else "Play")+" (P)"
	%Speed.text = viewer.speed_text()
	%Slower.disabled = viewer.speed_index == 0
	%Faster.disabled = viewer.speed_index == viewer.SPEEDS.size()-1
	%Vision.select(maxi(0,viewer.VISIONS.find(viewer.vision)))
	%Follow.text = "Following (F)" if viewer.following else "Follow (F)"
	var line := "Watching: %s" % VISION_NAMES[maxi(0,viewer.VISIONS.find(viewer.vision))].to_lower()
	if viewer.vision == "spectator": line = "Watching: everyone"
	if viewer.time >= viewer.length and not viewer.frames.is_empty():
		var outcome: String = viewer.header.get("outcome","")
		line = "Replay over" + (" · "+outcome if outcome != "" else ". Press P to watch it again.")
	%Status.text = line

## Shows an observer panel; the same one again hides it.
func show_tab(name: String, keep := false) -> void:
	tab = "" if tab == name and not keep else name
	%Observer.visible = tab != ""
	for each in TABS: get_node("%Tab"+each.capitalize()).button_pressed = each == tab
	_refresh()

func _refresh() -> void:
	if viewer == null or viewer.frames.is_empty(): return
	var stats: Dictionary = viewer.stats_now()
	var census: Dictionary = viewer.census()
	var losses: Dictionary = viewer.losses() if tab == "lost" else {}
	for team in SIDES:
		var side: String = SIDES[team]
		if not get_node("%"+side).visible: continue
		var stock: PackedInt32Array = stats.get(team,{}).get("stock",PackedInt32Array([0,0,0,0,0]))
		for i in range(stock.size()): get_node("%"+side+"Res"+str(i)).text = _number(stock[i])
		var roles: Dictionary = census[team].roles
		get_node("%"+side+"Workers").text = str(roles.get("worker",0))
		get_node("%"+side+"Army").text = str(roles.get("army",0))
		if tab != "": _fill_row(team,stats.get(team,{}),census[team],losses.get(team,{}))
	if tab != "": %ObserverTitle.text = TAB_TITLES[tab]
	if is_instance_valid(viewer.selected): _show_unit(viewer.selected)

## One player's row of the observer panel.
func _fill_row(team: String, stats: Dictionary, census: Dictionary, lost: Dictionary) -> void:
	var entries: Array = []
	match tab:
		"resources":
			var stock: PackedInt32Array = stats.get("stock",PackedInt32Array([0,0,0,0,0]))
			var total := 0
			for i in range(stock.size()):
				total += stock[i]
				entries.append({icon = _icon("res_"+str(ResourceStockpile.KINDS[i])), value = _number(stock[i]), tip = str(ResourceStockpile.KINDS[i]).capitalize()})
			entries.append({icon = _icon("cost"), value = _number(total), tip = "All stock"})
		"army":
			var roles: Dictionary = census.roles
			entries.append({icon = _icon("gather"), value = str(roles.get("worker",0)), tip = "Workers"})
			entries.append({icon = _icon("attack"), value = str(roles.get("army",0)), tip = "Army units"})
			entries.append({icon = _icon("cargo"), value = str(roles.get("transport",0)), tip = "Vehicles and transports"})
			entries.append({icon = _icon("armour"), value = _number(int(census.health)), tip = "Army health"})
			entries.append({icon = _icon("build"), value = str(roles.get("building",0)), tip = "Buildings"})
			entries.append({icon = _icon("plan"), value = str(roles.get("site",0)), tip = "Buildings going up"})
		"units":
			var counts: Dictionary = census.kinds
			var order := counts.keys()
			order.sort_custom(func(a, b) -> bool: return counts[a] > counts[b])
			for kind_index in order:
				var kind: Dictionary = viewer.kinds[kind_index]
				entries.append({icon = _portrait(kind.icon), value = str(counts[kind_index]), tip = kind.name})
		"production":
			for job in stats.get("making",[]):
				entries.append({icon = _portrait(job[0]), done = float(job[2]), count = int(job[3]), tip = job[1]})
			for site in census.sites:
				entries.append({icon = _portrait(site[0]), done = float(site[2]), tip = site[1]})
		"lost":
			entries.append({icon = _icon("attack"), value = str(lost.get("units",0)), tip = "Units lost"})
			entries.append({icon = _icon("build"), value = str(lost.get("buildings",0)), tip = "Buildings lost"})
			var counts: Dictionary = lost.get("kinds",{})
			for kind_index in counts:
				var kind: Dictionary = viewer.kinds[kind_index]
				entries.append({icon = _portrait(kind.icon), value = str(counts[kind_index]), tip = kind.name})
	var slots: Control = get_node("%"+SIDES[team]+"Slots")
	for i in range(SLOTS):
		var slot: Control = slots.get_node("Slot%d" % i)
		slot.visible = i < entries.size()
		if i >= entries.size(): continue
		var entry: Dictionary = entries[i]
		slot.get_node("Icon").texture = entry.icon
		slot.get_node("Value").text = entry.get("value","")
		slot.get_node("Value").visible = entry.has("value")
		slot.get_node("Bar").visible = entry.has("done")
		slot.get_node("Bar").value = entry.get("done",0.0)
		slot.get_node("Count").text = "×%d" % entry.count if entry.get("count",1) > 1 else ""
		slot.tooltip_text = entry.tip
	get_node("%"+SIDES[team]+"Empty").visible = entries.is_empty()

func _show_selected() -> void:
	var actor = viewer.selected if viewer != null else null
	%Unit.visible = is_instance_valid(actor)
	%InfoHint.visible = not is_instance_valid(actor)
	if is_instance_valid(actor): _show_unit(actor)
	_on_changed()

func _show_unit(actor: Node) -> void:
	var kind: Dictionary = actor.kind
	%Portrait.texture = _portrait(kind.get("icon",""))
	%InfoName.text = kind.get("name","")
	var owner_name := "Neutral"
	for player in viewer.header.get("players",[]):
		if player.team == actor.team: owner_name = "%s · %s" % [player.name,player.faction_name]
	%InfoOwner.text = owner_name
	%InfoOwner.add_theme_color_override(&"font_color",TeamColors.of(actor.team).lightened(0.3))
	var most: float = maxf(actor.max_health,1.0)
	%InfoHealth.max_value = most
	%InfoHealth.value = actor.health
	%InfoHealthText.text = "%d / %d" % [int(actor.health),int(most)] if actor.max_health > 0 else ""
	%InfoHealth.visible = actor.max_health > 0
	var row: PackedFloat32Array = viewer.rows.get(actor.entity,PackedFloat32Array())
	var line := ""
	if kind.role == "site" and row.size() > 7: line = "Building · %d%%" % int(row[7]*100.0)
	elif kind.role in ["worker","army","transport"] and row.size() > 6:
		line = MOTION_TEXT[clampi(int(row[6]) & 7,0,MOTION_TEXT.size()-1)]
		if actor.cargo > 0 and actor.cargo_kind != &"": line += " · carrying %s" % str(actor.cargo_kind)
	%InfoState.text = line
	%Follow.visible = kind.role in ["worker","army","transport"]

func _icon(name: String) -> Texture2D:
	var path := ICON_PATH % name
	if not _icons.has(path): _icons[path] = load(path) if ResourceLoader.exists(path) else null
	return _icons[path]
## A unit's or building's portrait: its render, else its command-card icon.
func _portrait(id: String) -> Texture2D:
	if id == "": return null
	var path := RENDER_PATH % id
	if not _icons.has(path): _icons[path] = load(path) if ResourceLoader.exists(path) else _icon(id)
	return _icons[path]

static func _number(value: int) -> String:
	var text := str(absi(value))
	var grouped := ""
	while text.length() > 3:
		grouped = ","+text.right(3)+grouped
		text = text.left(text.length()-3)
	return ("-" if value < 0 else "")+text+grouped

func open_menu() -> void:
	%Menu.show()
	%Resume.grab_focus()
func close_menu() -> void:
	%Menu.hide()

func _unhandled_input(event: InputEvent) -> void:
	if viewer == null or not event is InputEventKey or not event.pressed or event.echo: return
	if %Problem.visible: return
	var key: Key = event.physical_keycode
	if key == KEY_ESCAPE or key == KEY_F10:
		if %Menu.visible: close_menu()
		elif key == KEY_ESCAPE and is_instance_valid(viewer.selected): viewer.select(null)
		else: open_menu()
	elif %Menu.visible: return
	elif event.ctrl_pressed or event.alt_pressed or event.meta_pressed: return
	elif key == KEY_P: viewer.toggle_play()
	elif key in [KEY_EQUAL,KEY_KP_ADD]: viewer.faster()
	elif key in [KEY_MINUS,KEY_KP_SUBTRACT]: viewer.slower()
	elif key == KEY_COMMA: viewer.skip(-viewer.SKIP_SECONDS)
	elif key == KEY_PERIOD: viewer.skip(viewer.SKIP_SECONDS)
	elif TAB_KEYS.has(key): show_tab(TAB_KEYS[key])
	elif key == KEY_V: viewer.cycle_vision()
	elif key == KEY_F: viewer.toggle_follow()
	else: return
	get_viewport().set_input_as_handled()
