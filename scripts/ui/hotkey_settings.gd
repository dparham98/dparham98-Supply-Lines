extends PanelContainer
## The Hotkeys screen (docs/CUSTOM_HOTKEYS.md), laid out as StarCraft II's (scenes/ui/hotkey_settings.tscn), and
## placed in the main menu and the pause menu.
## - **Profiles** across the top: Standard is the defaults and can't change; New… starts a profile with the keys in use,
##   Rename… and Delete work on the player's own. The first key changed on Standard starts a profile, Custom.
## - **Categories** on the left: General, Camera and Control groups, whose keys work everywhere, then each faction's
##   units, buildings and pages, from its real command cards (scripts/ui/hotkey_cards.gd).
## - **Commands** in the middle: the category's commands with each one's key and alternate. Click a key (or press Enter
##   on a row), then press the new key; right-click a row puts its default back.
## - **The command card** on the right for a unit, building or page, as the HUD lays it out: click a tile, then press
##   its new key. Under it, the chosen command's key and alternate, its default and anything it clashes with.
## A clash is shown in red: two tiles on one card on the same key (the key works only one of them), or two of the keys
## that work everywhere on one key. GameSettings keeps every change at once and sets it in the Input Map, so the HUD and
## camera follow. Without the GameSettings autoload nothing can change, and the menus hide their button.
signal closed
const HotkeyList = preload("res://scripts/ui/hotkey_list.gd")
const HotkeyCards = preload("res://scripts/ui/hotkey_cards.gd")
const KNIGHTS_SLOT: StyleBox = preload("res://assets/ui/knights_slot_empty.tres")
## A key the player has changed shows in this colour; a clashing one in red; a key no one can change in grey.
const CHANGED := Color(0.95,0.7,0.3,1)
const CONFLICT := Color(1,0.42,0.36,1)
const FIXED := Color(0.58,0.56,0.5,1)
const PALE := Color(0.96,0.94,0.83,1)
const GOLD := Color(0.95,0.7,0.3,1)
const MUTED := Color(0.75,0.72,0.62,1)
const FACTIONS := {&"cyborgs": "Cyborgs", &"arthurian_knights": "Arthurian Knights"}
const GROUPS: Array[String] = ["Units","Buildings","Pages"]
## A click that stops listening on a key doesn't start listening on it again for this long, in milliseconds.
const RESTART_GUARD := 400
## The colours in use: the game's (above), or the menu look's when the main menu shows this panel (recoloured).
var changed_colour := CHANGED
var pale_colour := PALE
var heading_colour := GOLD
@onready var settings = get_node_or_null("/root/GameSettings")
## The category on show: {kind = "list", index} for General, Camera or Control groups, else {kind = "card", faction,
## index} for one of a faction's cards.
var category := {}
## The command chosen, or empty.
var chosen := &""
## The command waiting for its new key, or empty, and which of its keys: "key" or "alternate".
var listening := &""
var listening_slot := "key"
## What the name row is doing: "new", "rename", "delete", or empty.
var naming := ""
## Every action's name.
var names := HotkeyList.names()
## Clashes, worked out on each refresh: on each card ("faction/index" → action → the other actions on its key), and
## among the keys that work everywhere (action → the others).
var card_clashes := {}
var global_clashes := {}
var tiles: Array[Button] = []
var slots: Array[Panel] = []
var _slot_style: StyleBox
## Category key ("list/1", "card/cyborgs/3") → its item in the tree.
var _category_items := {}
## Action → its row in the commands list.
var _rows := {}
var _stopped := &""
var _stopped_at := -RESTART_GUARD

func _ready() -> void:
	for i in range(16):
		tiles.append(%Card.get_node("Tile%d" % i))
		slots.append(%Card.get_node("Slot%d" % i))
		tiles[i].pressed.connect(_on_tile_pressed.bind(i))
		tiles[i].gui_input.connect(_on_tile_gui.bind(i))
	_slot_style = slots[0].get_theme_stylebox("panel")
	%Categories.item_selected.connect(_on_category_selected)
	%Commands.set_column_title(0,"Command")
	%Commands.set_column_title(1,"Hotkey")
	%Commands.set_column_title(2,"Alternate")
	%Commands.set_column_expand(0,true)
	for column in [1,2]:
		%Commands.set_column_expand(column,false)
		%Commands.set_column_custom_minimum_width(column,124)
		%Commands.set_column_title_alignment(column,HORIZONTAL_ALIGNMENT_CENTER)
	%Commands.allow_rmb_select = true
	%Commands.item_selected.connect(_on_command_selected)
	%Commands.item_mouse_selected.connect(_on_command_clicked)
	%Commands.item_activated.connect(func(): if chosen != &"" and _bindable(chosen): listen(chosen,"key"))
	%PrimaryKey.pressed.connect(func(): _on_key_button("key"))
	%AlternateKey.pressed.connect(func(): _on_key_button("alternate"))
	%ClearAlternate.pressed.connect(clear_alternate)
	%ResetCommand.pressed.connect(func(): reset_command(chosen))
	%ResetProfile.pressed.connect(reset_all)
	%Close.pressed.connect(close)
	%Profile.item_selected.connect(_on_profile_selected)
	%NewProfile.pressed.connect(func(): start_naming("new"))
	%RenameProfile.pressed.connect(func(): start_naming("rename"))
	%DeleteProfile.pressed.connect(func(): start_naming("delete"))
	%NameSave.pressed.connect(finish_naming)
	%NameCancel.pressed.connect(stop_naming)
	%ProfileName.text_submitted.connect(func(_text): finish_naming())
	build_categories()
	if settings != null: settings.hotkeys_changed.connect(refresh)
	show_category({kind = "list", index = 1})
	refresh()

func open() -> void:
	listening = &""
	stop_naming()
	refresh()
	%Status.text = changed_text()
	visible = true
	%Close.grab_focus()

func close() -> void:
	if not visible: return
	listening = &""
	stop_naming()
	visible = false
	closed.emit()

# ------------------------------------------------------------------ categories

## The tree of categories: General, Camera and Control groups, then each faction with its units, buildings and pages.
func build_categories() -> void:
	var tree: Tree = %Categories
	tree.clear()
	_category_items.clear()
	var root := tree.create_item()
	for index in range(HotkeyList.LISTS.size()):
		var item := tree.create_item(root)
		item.set_text(0,HotkeyList.LISTS[index].title)
		item.set_metadata(0,{kind = "list", index = index})
		_category_items["list/%d" % index] = item
	for faction in FACTIONS:
		var head := tree.create_item(root)
		head.set_text(0,FACTIONS[faction].to_upper())
		head.set_custom_color(0,heading_colour)
		head.set_selectable(0,false)
		var cards: Array = HotkeyCards.CARDS.get(faction,[])
		for group in GROUPS:
			var under := head
			var first := true
			for index in range(cards.size()):
				if cards[index].group != group: continue
				if first:
					under = tree.create_item(head)
					under.set_text(0,group)
					under.set_selectable(0,false)
					under.set_custom_color(0,MUTED)
					first = false
				var item := tree.create_item(under)
				item.set_text(0,cards[index].name)
				if not str(cards[index].icon).is_empty() and ResourceLoader.exists(cards[index].icon): item.set_icon(0,load(cards[index].icon))
				item.set_metadata(0,{kind = "card", faction = faction, index = index})
				_category_items["card/%s/%d" % [faction,index]] = item

static func category_key(which: Dictionary) -> String:
	if which.get("kind","") == "card": return "card/%s/%d" % [which.faction,which.index]
	return "list/%d" % which.get("index",0)

func _on_category_selected() -> void:
	var item: TreeItem = %Categories.get_selected()
	if item == null or item.get_metadata(0) == null: return
	var which: Dictionary = item.get_metadata(0)
	if category_key(which) != category_key(category): show_category(which)

## Shows a category: its commands, and its command card if it has one.
func show_category(which: Dictionary) -> void:
	category = which
	listening = &""
	var item: TreeItem = _category_items.get(category_key(which))
	if item != null and %Categories.get_selected() != item:
		item.select(0)
		%Categories.scroll_to_item(item)
	var card := current_card()
	%CardBox.visible = not card.is_empty()
	%NoCard.visible = card.is_empty()
	%CardHeading.text = "COMMAND CARD" if not card.is_empty() else "WORKS EVERYWHERE"
	if card.is_empty(): %ListTitle.text = HotkeyList.LISTS[which.index].title.to_upper()
	else: %ListTitle.text = "%s · %s" % [card.name.to_upper(),FACTIONS[which.faction].to_upper()]
	for i in range(16): slots[i].add_theme_stylebox_override("panel",KNIGHTS_SLOT if which.get("faction") == &"arthurian_knights" else _slot_style)
	fill_commands()
	var first := &""
	for row in commands():
		if _bindable(row.action):
			first = row.action
			break
	choose(first)
	refresh()

## The card on show, or empty for General, Camera and Control groups.
func current_card() -> Dictionary:
	if category.get("kind","") != "card": return {}
	return HotkeyCards.CARDS[category.faction][category.index]

## The category's commands: {action, name, slot, image} each; a General line about a key no one can change has the empty
## action and its key as `fixed`.
func commands() -> Array:
	var rows := []
	var card := current_card()
	if card.is_empty():
		for action in HotkeyList.LISTS[category.get("index",0)].rows: rows.append({action = action, name = names.get(action,str(action)), slot = -1, image = ""})
		if category.get("index",0) == 0:
			for line in HotkeyList.FIXED: rows.append({action = &"", name = line[1], slot = -1, image = "", fixed = line[0]})
		return rows
	for tile in card.tiles:
		var action: StringName = tile[1]
		var label: String = tile[3]
		# A tile's name can carry its state ("Trips: once"): the command alone is listed.
		if ": " in label: label = label.get_slice(": ",0)
		var row := {action = action if names.has(action) else &"", name = label, slot = tile[0], image = tile[2]}
		if not names.has(action): row.fixed = _fixed_key(action)
		rows.append(row)
	return rows

## The key of a tile the screen doesn't list (Back is Esc, the Iron Mine is I), as its badge shows it.
func _fixed_key(action: StringName) -> String:
	if action == &"" or not InputMap.has_action(action): return ""
	for event in InputMap.action_get_events(action):
		if event is InputEventKey: return event.as_text_physical_keycode()
	return ""

func _bindable(action: StringName) -> bool:
	return action != &"" and names.has(action) and settings != null

## Fills the commands list for the category on show.
func fill_commands() -> void:
	var tree: Tree = %Commands
	tree.clear()
	_rows.clear()
	var root := tree.create_item()
	for row in commands():
		var item := tree.create_item(root)
		item.set_text(0,row.name)
		if not str(row.image).is_empty() and ResourceLoader.exists(row.image): item.set_icon(0,load(row.image))
		item.set_metadata(0,row.action)
		for column in [1,2]: item.set_text_alignment(column,HORIZONTAL_ALIGNMENT_CENTER)
		if row.has("fixed"):
			item.set_text(1,row.fixed)
			for column in range(3):
				item.set_custom_color(column,FIXED)
				item.set_selectable(column,false)
			item.set_tooltip_text(0,"%s: %s. Fixed: no one can change it." % [row.fixed,row.name])
		else:
			_rows[row.action] = item
			item.set_tooltip_text(1,"Click, then press the new key. Right-click puts the default back.")
			item.set_tooltip_text(2,"A second key for the same command. Click, then press it.")

# ------------------------------------------------------------------ showing keys

func key_text(key: int) -> String:
	return settings.key_name(key) if settings != null and key != KEY_NONE else ""

## Shows every key: the commands list, the card's badges, the chosen command's details, the profile row and the
## categories' clash marks.
func refresh() -> void:
	if settings == null: return
	find_clashes()
	refresh_profiles()
	var card := current_card()
	var clashes: Dictionary = card_clashes.get(category_key(category),{}) if not card.is_empty() else global_clashes
	var changed_count := 0
	for action in _rows:
		var item: TreeItem = _rows[action]
		var clash: bool = clashes.has(action)
		var changed: bool = settings.changed(action)
		if changed: changed_count += 1
		item.set_text(1,"Press a key…" if action == listening and listening_slot == "key" else key_text(settings.hotkey(action)))
		item.set_text(2,"Press a key…" if action == listening and listening_slot == "alternate" else key_text(settings.alternate(action)))
		for column in [1,2]:
			var colour := CONFLICT if clash else (changed_colour if changed else pale_colour)
			item.set_custom_color(column,colour)
		item.set_custom_color(0,CONFLICT if clash else pale_colour)
	var rows := commands()
	%ListNote.text = "%d %s%s" % [_rows.size(),"command" if _rows.size() == 1 else "commands",(" · %d changed" % changed_count) if changed_count > 0 else ""]
	# The card's tiles, as the HUD lays them out.
	for i in range(16): tiles[i].visible = false
	for row in rows:
		if row.slot < 0 or row.slot > 15: continue
		var button := tiles[row.slot]
		if button.visible: continue
		button.visible = true
		button.icon = load(row.image) if not str(row.image).is_empty() and ResourceLoader.exists(row.image) else null
		button.set_meta("action",row.action)
		var badge: Label = button.get_node("Key")
		var action: StringName = row.action
		if action == &"":
			badge.text = row.get("fixed","")
			badge.add_theme_color_override("font_color",FIXED)
		else:
			badge.text = "…" if action == listening else key_text(settings.hotkey(action))
			badge.add_theme_color_override("font_color",CONFLICT if clashes.has(action) else (changed_colour if settings.changed(action) else pale_colour))
		badge.visible = not badge.text.is_empty()
		button.get_node("Chosen").visible = action != &"" and action == chosen
		button.tooltip_text = row.name+(" [%s]" % badge.text if not badge.text.is_empty() else "")+("\nClick, then press its new key." if action != &"" else "\nFixed: no one can change this key.")
	# Clash marks on the categories.
	for key in _category_items:
		var item: TreeItem = _category_items[key]
		var clash: bool = (key.begins_with("card/") and not card_clashes.get(key,{}).is_empty()) or (key.begins_with("list/") and _list_has_clash(int(key.get_slice("/",1))))
		item.set_custom_color(0,CONFLICT if clash else pale_colour)
		item.set_suffix(0,"  !" if clash else "")
		item.set_tooltip_text(0,"Two of its commands share a key." if clash else "")
	show_details()
	%ResetProfile.disabled = settings.hotkeys.is_empty() and settings.alternates.is_empty()

func _list_has_clash(index: int) -> bool:
	for action in HotkeyList.LISTS[index].rows:
		if global_clashes.has(action): return true
	return false

## The chosen command's keys, default, clashes and the keys it shares with the keys that work everywhere.
func show_details() -> void:
	var action := chosen
	var editable := _bindable(action)
	%PrimaryKey.disabled = not editable
	%AlternateKey.disabled = not editable
	%ClearAlternate.disabled = not editable or settings.alternate(action) == KEY_NONE
	%ResetCommand.disabled = not editable or not settings.changed(action)
	%Conflict.visible = false
	%Shared.visible = false
	if not editable:
		%CommandName.text = "No command chosen" if action == &"" else names.get(action,str(action))
		%CommandWhere.text = "Choose a command in the list or on the card."
		%PrimaryKey.text = "—"
		%AlternateKey.text = "—"
		%Default.text = ""
		return
	var row := {}
	for each in commands():
		if each.action == action: row = each
	%CommandName.text = row.get("name",names[action])
	var card := current_card()
	if card.is_empty(): %CommandWhere.text = "%s · works everywhere in a match" % HotkeyList.LISTS[category.index].title
	else:
		var others := cards_with(action).size()-1
		%CommandWhere.text = "%s · %s" % [card.name,FACTIONS[category.faction]]+(" · also on %d other %s, which take the same key" % [others,"card" if others == 1 else "cards"] if others > 0 else "")
	%PrimaryKey.text = "Press a key…" if listening == action and listening_slot == "key" else key_text(settings.hotkey(action))
	%AlternateKey.text = "Press a key…" if listening == action and listening_slot == "alternate" else (key_text(settings.alternate(action)) if settings.alternate(action) != KEY_NONE else "None")
	_mark_listening(%PrimaryKey,listening == action and listening_slot == "key")
	_mark_listening(%AlternateKey,listening == action and listening_slot == "alternate")
	%PrimaryKey.add_theme_color_override("font_color",changed_colour if settings.hotkeys.has(action) else pale_colour)
	%AlternateKey.add_theme_color_override("font_color",changed_colour if settings.alternates.has(action) else pale_colour)
	%Default.text = "Default: %s, no alternate." % key_text(settings.default_key(action))
	var note: String = HotkeyList.NOTES.get(action,HotkeyList.GROUP_NOTE if str(action).begins_with("control_group_") else "")
	if not note.is_empty(): %Default.text = note+"\n"+%Default.text
	var clashes: Dictionary = card_clashes.get(category_key(category),{}) if not card.is_empty() else global_clashes
	if clashes.has(action):
		var other: Array[String] = []
		for each in clashes[action]: other.append(names.get(each,str(each)))
		var where := "on this card on the same key" if not card.is_empty() else "on the same key, and works everywhere too"
		%Conflict.text = "Clash: %s %s %s, so the key works only one of them. Change one." % [", ".join(other),"is" if other.size() == 1 else "are",where]
		%Conflict.visible = true
	var shared := shared_with(action)
	if not shared.is_empty():
		%Shared.text = ("Shares its key with %s. While that card shows, the key works the tile." if not card.is_empty() else "Shares its key with %s. While that card shows, the key works the tile instead.") % ", ".join(shared.slice(0,3))+(" (and %d more)" % (shared.size()-3) if shared.size() > 3 else "")
		%Shared.visible = true

## Shows a key button listening, in its pressed look.
func _mark_listening(button: Button, on: bool) -> void:
	if not button.has_meta("normal_style"): button.set_meta("normal_style",button.get_theme_stylebox("normal"))
	button.add_theme_stylebox_override("normal",button.get_theme_stylebox("pressed") if on else button.get_meta("normal_style"))

## The cards, of both factions, with a tile for `action`: "faction/index" each.
func cards_with(action: StringName) -> Array[String]:
	var found: Array[String] = []
	for faction in HotkeyCards.CARDS:
		var cards: Array = HotkeyCards.CARDS[faction]
		for index in range(cards.size()):
			for tile in cards[index].tiles:
				if tile[1] == action:
					found.append("%s/%d" % [faction,index])
					break
	return found

## For a key that works everywhere, the tiles on its keys ("Forge on the Arthurian Knights Build page"); for a tile, the
## keys that work everywhere on its keys.
func shared_with(action: StringName) -> Array[String]:
	var found: Array[String] = []
	var keys: Array[int] = settings.keys_of(action)
	var global := HotkeyList.global_actions()
	if action in global:
		for faction in HotkeyCards.CARDS:
			for card in HotkeyCards.CARDS[faction]:
				# The Build header is off while the Build page shows.
				if action == &"command_global_build" and card.name == "Build page": continue
				for tile in card.tiles:
					var other: StringName = tile[1]
					if not names.has(other) or other in global: continue
					if settings.keys_of(other).any(func(key): return key in keys):
						var text := "%s on the %s %s" % [tile[3].get_slice(": ",0),FACTIONS[faction],card.name]
						if not text in found: found.append(text)
	else:
		for other in global:
			if settings.keys_of(other).any(func(key): return key in keys): found.append(names[other])
	return found

## Works out the clashes (see `card_clashes` and `global_clashes`). A tile the screen doesn't list (Back on Esc) never
## clashes.
func find_clashes() -> void:
	card_clashes = {}
	for faction in HotkeyCards.CARDS:
		var cards: Array = HotkeyCards.CARDS[faction]
		for index in range(cards.size()):
			var actions: Array[StringName] = []
			for tile in cards[index].tiles:
				if names.has(tile[1]) and not tile[1] in actions: actions.append(tile[1])
			var found := clashes_among(actions)
			if not found.is_empty(): card_clashes["card/%s/%d" % [faction,index]] = found
	global_clashes = clashes_among(HotkeyList.global_actions())

## Among `actions`, each one on a key another is also on, with those others.
func clashes_among(actions: Array[StringName]) -> Dictionary:
	var on_key := {}
	for action in actions:
		for key in settings.keys_of(action):
			if not on_key.has(key): on_key[key] = []
			if not action in on_key[key]: on_key[key].append(action)
	var found := {}
	for key in on_key:
		if on_key[key].size() < 2: continue
		for action in on_key[key]:
			if not found.has(action): found[action] = []
			for other in on_key[key]:
				if other != action and not other in found[action]: found[action].append(other)
	return found

func changed_text() -> String:
	if settings == null: return ""
	var count: int = settings.hotkeys.size()+settings.alternates.size()
	if settings.profile == settings.STANDARD: return "Standard: every key is on its default. Change one to start a profile of your own."
	if count == 0: return "%s: every key is on its default." % settings.profile
	return "%s: %d %s changed from the defaults." % [settings.profile,count,"key" if count == 1 else "keys"]

# ------------------------------------------------------------------ choosing and rebinding

## Chooses a command: its row in the list, its tile on the card, and its details.
func choose(action: StringName) -> void:
	chosen = action
	var item: TreeItem = _rows.get(action)
	if item != null and %Commands.get_selected() != item:
		item.select(0)
		%Commands.scroll_to_item(item)
	for button in tiles: button.get_node("Chosen").visible = button.visible and action != &"" and button.get_meta("action",&"") == action
	show_details()

func _on_command_selected() -> void:
	var item: TreeItem = %Commands.get_selected()
	if item == null: return
	var action: StringName = item.get_metadata(0)
	if action != chosen: choose(action)

## A click on a key in the list listens for it; a right-click puts the command's default back.
func _on_command_clicked(at: Vector2, button: int) -> void:
	var item: TreeItem = %Commands.get_selected()
	if item == null: return
	var action: StringName = item.get_metadata(0)
	if not _bindable(action): return
	var column: int = %Commands.get_column_at_position(at)
	if button == MOUSE_BUTTON_RIGHT: reset_command(action)
	elif button == MOUSE_BUTTON_LEFT and column in [1,2] and not _just_stopped(action): listen(action,"key" if column == 1 else "alternate")

func _on_tile_pressed(index: int) -> void:
	var action: StringName = tiles[index].get_meta("action",&"")
	choose(action)
	if _bindable(action) and not _just_stopped(action): listen(action,"key")

func _on_tile_gui(event: InputEvent, index: int) -> void:
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_RIGHT:
		var action: StringName = tiles[index].get_meta("action",&"")
		if _bindable(action):
			choose(action)
			reset_command(action)
		accept_event()

func _on_key_button(slot: String) -> void:
	if _bindable(chosen) and not _just_stopped(chosen): listen(chosen,slot)

func _just_stopped(action: StringName) -> bool:
	return action == _stopped and Time.get_ticks_msec()-_stopped_at < RESTART_GUARD

## Starts listening for `action`'s new key ("key") or alternate ("alternate").
func listen(action: StringName, slot := "key") -> void:
	if not _bindable(action): return
	if action != chosen: choose(action)
	listening = action
	listening_slot = slot
	refresh()
	%Status.text = "Press the new %s for %s. Esc stops." % ["key" if slot == "key" else "alternate key",names[action]]

func stop_listening(text := "") -> void:
	if listening == &"": return
	_stopped = listening
	_stopped_at = Time.get_ticks_msec()
	listening = &""
	refresh()
	%Status.text = text if not text.is_empty() else changed_text()

## Sets the key being listened for to `key` (a physical keycode). A key the game keeps for itself is refused, and the
## screen goes on listening. On Standard the change starts a profile of the player's own, and says so.
func assign(key: int) -> void:
	var action := listening
	if action == &"": return
	if HotkeyList.RESERVED.has(key):
		%Status.text = "%s %s: choose another key for %s." % [settings.key_name(key),HotkeyList.RESERVED[key],names[action]]
		return
	var slot := listening_slot
	var before: String = settings.profile
	listening = &""
	var done: bool
	if slot == "key":
		done = settings.set_hotkey(action,key) or settings.hotkey(action) == key
	else:
		done = settings.set_alternate(action,key) or settings.alternate(action) == key
	refresh()
	if not done:
		%Status.text = "%s is already %s's key." % [settings.key_name(key),names[action]]
		return
	var text := "%s %s %s." % [names[action],"is on" if slot == "key" else "also takes",settings.key_name(key)]
	if before != settings.profile: text += " Standard can't change, so your keys are now kept in a profile of your own, %s." % settings.profile
	var clash := _clash_text(action)
	if not clash.is_empty(): text += " "+clash
	%Status.text = text

func _clash_text(action: StringName) -> String:
	var clashes: Dictionary = card_clashes.get(category_key(category),{}) if not current_card().is_empty() else global_clashes
	if not clashes.has(action): return ""
	var other: Array[String] = []
	for each in clashes[action]: other.append(names.get(each,str(each)))
	return "It clashes with %s: change one, or the key works only one." % ", ".join(other)

func clear_alternate() -> void:
	if not _bindable(chosen): return
	listening = &""
	if settings.set_alternate(chosen,KEY_NONE): %Status.text = "%s has no alternate key now." % names[chosen]
	refresh()

## Puts `action` back on its default key, with no alternate.
func reset_command(action: StringName) -> void:
	if not _bindable(action): return
	listening = &""
	if settings.reset_hotkey(action): %Status.text = "%s is back on %s." % [names[action],settings.key_name(settings.hotkey(action))]
	refresh()

## Puts every key in the profile back on its default.
func reset_all() -> void:
	if settings == null: return
	listening = &""
	settings.reset_hotkeys()
	refresh()
	%Status.text = "Every key in %s is back on its default." % settings.profile

# ------------------------------------------------------------------ profiles

func refresh_profiles() -> void:
	var picker: OptionButton = %Profile
	var wanted: Array[String] = settings.profile_names()
	var shown: Array[String] = []
	for i in range(picker.item_count): shown.append(picker.get_item_text(i))
	if shown != wanted:
		picker.clear()
		for name in wanted: picker.add_item(name)
	picker.select(wanted.find(settings.profile))
	var own: bool = settings.profile != settings.STANDARD
	%RenameProfile.disabled = not own
	%DeleteProfile.disabled = not own

func _on_profile_selected(index: int) -> void:
	stop_naming()
	listening = &""
	var name: String = %Profile.get_item_text(index)
	if settings.use_profile(name): %Status.text = "Using %s. %s" % [name,changed_text()]
	refresh()

## Opens the name row: naming a new profile ("new"), renaming this one ("rename"), or confirming its delete ("delete").
func start_naming(mode: String) -> void:
	if settings == null: return
	listening = &""
	naming = mode
	%NameRow.visible = true
	%ProfileName.visible = mode != "delete"
	%NameNote.text = ""
	match mode:
		"new":
			%NameLabel.text = "Name the new profile"
			%ProfileName.text = settings.free_profile_name("My keys")
			%NameSave.text = "Save"
			%NameCancel.text = "Cancel"
			%NameNote.text = "It starts with the keys you have now."
		"rename":
			%NameLabel.text = "Rename %s to" % settings.profile
			%ProfileName.text = settings.profile
			%NameSave.text = "Rename"
			%NameCancel.text = "Cancel"
		"delete":
			%NameLabel.text = "Delete the profile %s? Its keys go, and Standard takes its place." % settings.profile
			%NameSave.text = "Delete %s" % settings.profile
			%NameCancel.text = "Keep it"
	if mode != "delete":
		%ProfileName.grab_focus()
		%ProfileName.select_all()
	else: %NameCancel.grab_focus()

func stop_naming() -> void:
	naming = ""
	%NameRow.visible = false

func finish_naming() -> void:
	var name: String = %ProfileName.text.strip_edges()
	var done := false
	match naming:
		"new":
			done = settings.new_profile(name)
			if done: %Status.text = "Using the new profile %s, with the keys you had." % name
		"rename":
			var old: String = settings.profile
			done = name == old or settings.rename_profile(old,name)
			if done: %Status.text = "%s is now called %s." % [old,name]
		"delete":
			var old: String = settings.profile
			done = settings.delete_profile(old)
			if done: %Status.text = "Deleted %s. Using Standard: every key on its default." % old
	if not done:
		%NameNote.text = "A name needs 1 to %d characters, no brackets or quotes, and can't be one in use or Standard." % settings.PROFILE_NAME_LENGTH
		return
	stop_naming()
	refresh()

# ------------------------------------------------------------------ keys

## While listening, the next key is the new one and nothing else hears it; Esc or a click elsewhere stops (the wheel
## only scrolls). Otherwise Esc closes the name row, then the screen.
func _input(event: InputEvent) -> void:
	if not visible: return
	if listening != &"" and event is InputEventMouseButton and event.pressed and event.button_index in [MOUSE_BUTTON_LEFT,MOUSE_BUTTON_RIGHT,MOUSE_BUTTON_MIDDLE]:
		stop_listening()
		return
	if not event is InputEventKey or not event.pressed or event.echo: return
	if listening != &"":
		if event.keycode == KEY_ESCAPE: stop_listening()
		else: assign(event.physical_keycode if event.physical_keycode != KEY_NONE else event.keycode)
		get_viewport().set_input_as_handled()
	elif event.keycode == KEY_ESCAPE:
		if naming != "": stop_naming()
		else: close()
		get_viewport().set_input_as_handled()

## MenuLook.recolour or adopt: the main menu shows this panel in its look (docs/MENU_LOOK.md). Its changed keys take
## the look's accent, its keys and the faction headings its text and accent; clashes stay red.
func recoloured(look: Resource) -> void:
	changed_colour = look.accent
	pale_colour = look.text
	heading_colour = look.accent
	var top: TreeItem = %Categories.get_root()
	if top != null:
		for item in top.get_children():
			if not item.is_selectable(0): item.set_custom_color(0,heading_colour)
	refresh()
