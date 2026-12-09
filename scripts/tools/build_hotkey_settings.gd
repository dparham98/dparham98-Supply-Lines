extends SceneTree
## Writes scenes/ui/hotkey_settings.tscn (docs/CUSTOM_HOTKEYS.md), the Hotkeys panel of the main menu and the pause
## menu: a row for each action in scripts/ui/hotkey_list.gd, under its heading, in two columns. Run it headless from
## the project folder after the list changes:
##   Godot --headless --path . --script res://scripts/tools/build_hotkey_settings.gd
const HotkeyList = preload("res://scripts/ui/hotkey_list.gd")
const OUTPUT := "res://scenes/ui/hotkey_settings.tscn"
const SCRIPT := "res://scripts/ui/hotkey_settings.gd"
const AMBER := Color(0.95,0.7,0.3,1)
const MUTED := Color(0.75,0.72,0.62,1)
const WIDTH := 1000.0
const HEIGHT := 760.0

func _initialize() -> void:
	var root := PanelContainer.new()
	root.name = "HotkeySettings"
	root.editor_description = "The Hotkeys panel (docs/CUSTOM_HOTKEYS.md), written by scripts/tools/build_hotkey_settings.gd from scripts/ui/hotkey_list.gd."
	root.visible = false
	root.set_anchors_preset(Control.PRESET_CENTER)
	root.offset_left = -WIDTH/2
	root.offset_right = WIDTH/2
	root.offset_top = -HEIGHT/2
	root.offset_bottom = HEIGHT/2
	root.grow_horizontal = Control.GROW_DIRECTION_BOTH
	root.grow_vertical = Control.GROW_DIRECTION_BOTH
	root.add_theme_stylebox_override("panel",panel_style())
	root.set_script(load(SCRIPT))
	var body := VBoxContainer.new()
	body.name = "Body"
	body.add_theme_constant_override("separation",8)
	add(root,body)
	var heading := label("Heading","HOTKEYS",AMBER,22)
	add(body,heading)
	var intro := label("Intro","Click a key, then press the new one; Esc stops listening. Right-click a key to put its default back. A key is kept as soon as it is set, and every tile and control with that action follows it. Keys can repeat on different cards.",MUTED,13)
	intro.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	intro.custom_minimum_size = Vector2(WIDTH-80,0)
	add(body,intro)
	var scroll := ScrollContainer.new()
	scroll.name = "Scroll"
	scroll.custom_minimum_size = Vector2(0,500)
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	# A key reached from the keyboard (the arrow keys) scrolls into view.
	scroll.follow_focus = true
	add(body,scroll)
	var columns := HBoxContainer.new()
	columns.name = "Columns"
	columns.unique_name_in_owner = true
	columns.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	columns.add_theme_constant_override("separation",36)
	add(scroll,columns)
	for side in [["Left",HotkeyList.LEFT],["Right",HotkeyList.RIGHT]]:
		var column := VBoxContainer.new()
		column.name = side[0]
		column.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		column.add_theme_constant_override("separation",4)
		add(columns,column)
		var index := 0
		for section in side[1]:
			index += 1
			if index > 1:
				var gap := Control.new()
				gap.name = "Gap%d" % index
				gap.custom_minimum_size = Vector2(0,8)
				gap.mouse_filter = Control.MOUSE_FILTER_IGNORE
				add(column,gap)
			add(column,label("Heading%d" % index,str(section.title).to_upper(),AMBER,13))
			for row in section.rows: add_row(column,row[0],row[1])
	var fixed := label("Fixed","Fixed: Esc cancels and opens the menu · Tab steps through a selection's types · Shift adds and queues · Ctrl with a group key saves the group · Alt shows every health bar · Enter and Backspace lay rail · F10 playtest tools · F11 full screen · the wheel zooms · right-click orders.",MUTED,12)
	fixed.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	fixed.custom_minimum_size = Vector2(WIDTH-80,0)
	add(body,fixed)
	var status := label("Status","",Color(0.96,0.94,0.83,1),13)
	status.unique_name_in_owner = true
	status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	status.custom_minimum_size = Vector2(WIDTH-80,36)
	add(body,status)
	var actions := HBoxContainer.new()
	actions.name = "Actions"
	actions.add_theme_constant_override("separation",12)
	add(body,actions)
	var reset := Button.new()
	reset.name = "Reset"
	reset.unique_name_in_owner = true
	reset.text = "Reset all keys"
	reset.tooltip_text = "Puts every key back on its default."
	reset.custom_minimum_size = Vector2(200,40)
	add(actions,reset)
	var spacer := Control.new()
	spacer.name = "Spacer"
	spacer.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	spacer.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add(actions,spacer)
	var close := Button.new()
	close.name = "Close"
	close.unique_name_in_owner = true
	close.text = "Done"
	close.custom_minimum_size = Vector2(160,40)
	add(actions,close)
	own(root,root)
	var scene := PackedScene.new()
	var packed := scene.pack(root)
	if packed != OK or ResourceSaver.save(scene,OUTPUT) != OK:
		push_error("Couldn't save %s" % OUTPUT)
		quit(1)
		return
	print("Saved %s: %d rows" % [OUTPUT,HotkeyList.names().size()])
	root.free()
	quit(0)

## Saves every node added here with the scene, but not a container's own internal children (the ScrollContainer's
## scroll bars), which it makes again when loaded: saved, they clash with its own (a Load Errors dialog in the editor).
func own(node: Node, root: Node) -> void:
	for child in node.get_children():
		child.owner = root
		own(child,root)

func add(parent: Node, child: Node) -> void:
	parent.add_child(child)
	if child is Control and parent is BoxContainer: child.layout_mode = 2

func label(id: String, text: String, colour: Color, size: int) -> Label:
	var node := Label.new()
	node.name = id
	node.text = text
	node.add_theme_color_override("font_color",colour)
	node.add_theme_font_size_override("font_size",size)
	return node

## A row: the action's name, and its key on a button. The row is named after the action.
func add_row(column: VBoxContainer, action: String, title: String) -> void:
	var row := HBoxContainer.new()
	row.name = action
	row.add_theme_constant_override("separation",12)
	add(column,row)
	var name_label := Label.new()
	name_label.name = "Name"
	name_label.text = title
	name_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	name_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	add(row,name_label)
	var key := Button.new()
	key.name = "Key"
	key.text = "?"
	key.custom_minimum_size = Vector2(120,28)
	# Pressing starts listening, so the same click can stop it again (hotkey_settings.gd).
	key.action_mode = BaseButton.ACTION_MODE_BUTTON_PRESS
	key.tooltip_text = "Click, then press the new key for %s." % title
	add(row,key)

func panel_style() -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.content_margin_left = 36
	style.content_margin_top = 28
	style.content_margin_right = 36
	style.content_margin_bottom = 30
	style.bg_color = Color(0.09,0.075,0.06,0.97)
	style.set_border_width_all(2)
	style.border_color = Color(0.72,0.52,0.26,1)
	style.set_corner_radius_all(4)
	style.shadow_color = Color(0,0,0,0.55)
	style.shadow_size = 16
	return style
