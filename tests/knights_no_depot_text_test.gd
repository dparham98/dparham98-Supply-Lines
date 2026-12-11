extends SceneTree
# Headless: the Knights have Keeps, never Depots (play-test of 2026-12-10: a Knights Railhead's placement said "No Depot
# range here"). With the player as the Knights, every card, hint, state line, tooltip and notice the HUD shows for their
# own units, buildings and build page names a Keep (or a pitched Hearth-Wain, workers) and never a Depot, Cargo truck or
# Deforester. Buildings stand inside and outside the Keep's range, so both "pays from" and "no Keep in range" show.
var game: Node3D
var hud: CanvasLayer
var seen: Array[String] = []
func _initialize() -> void: call_deferred("run")
func check(ok: bool, message: String) -> bool:
	if ok: return true
	push_error(message); quit(1); return false
## Every text the HUD shows for what is selected now: its name, state, details, hint, and each shown tile's text.
func shown_text(what: String) -> Array[String]:
	var out: Array[String] = []
	for text in [hud.hint_text,hud.info.get_node("Details").text,hud.state_label.text,game.message]:
		if not str(text).is_empty(): out.append("%s: %s" % [what,text])
	for panel in [hud.card,hud.build_menu.get_node("Actions"),hud.load_tiles]:
		for button in panel.get_children():
			if button is Button and button.is_visible_in_tree():
				for text in [button.tooltip_text,str(button.get_meta("detail","")),str(button.get_meta("disabled_reason",""))]:
					if not text.is_empty(): out.append("%s/%s: %s" % [what,button.name,text])
	for label in hud.info.find_children("*","Label",true,false):
		if label.is_visible_in_tree() and not label.text.is_empty(): out.append("%s/%s: %s" % [what,label.name,label.text])
	return out
func look(what: String, building: Node3D = null, unit: Node3D = null) -> void:
	game.selected_building = building
	for other in get_nodes_in_group("units"): other.set_selected(false)
	if unit != null: unit.set_selected(true)
	hud._process(0)
	seen.append_array(shown_text(what))
func spawn(path: String, point: Vector3) -> Node3D:
	var node: Node3D = load(path).instantiate()
	node.team = "player"
	node.position = point
	game.get_node("Entities/Buildings" if not path.contains("marine") and not path.contains("maiden") and not path.contains("wain") and not path.contains("train") else "Entities/Units").add_child(node)
	return node
## Open ground for a 6 x 6 building (with a margin) about `distance` m from `centre`, or Vector3.INF.
func open_spot(centre: Vector3, distance: float) -> Vector3:
	var ground = game.ground
	for angle in range(0,360,15):
		var point := centre+Vector3.FORWARD.rotated(Vector3.UP,deg_to_rad(angle))*distance
		var cell = ground.get_tile_at_position(point)
		if cell != null and ground.is_footprint_valid(cell-Vector2i(5,5),Vector2i(11,11)): return ground.tile_to_world(cell)
	return Vector3.INF
func run() -> void:
	root.size = Vector2i(1280,900)
	game = load("res://scenes/maps/arthurian_skirmish.tscn").instantiate()
	root.add_child(game)
	for i in range(3): await process_frame
	for name in ["EnemyPlayer","KnightsPlayer","PlayerAI"]:
		var ai = game.get_node_or_null(name)
		if ai != null: ai.process_mode = Node.PROCESS_MODE_DISABLED
	hud = game.get_node("Interface")
	game.set_process(false)
	hud.set_process(false)
	if not check(SupplySource.knights(self,"player") and SupplySource.store_name(self,"player") == "Keep" and hud.store() == "Keep","The player should play the Knights here"): return
	var keep: Node3D = game.get_node("Entities/Buildings/Keep")
	var radius := SupplySource.radius(keep)
	var near := open_spot(keep.global_position,radius-10.0)
	var far := open_spot(keep.global_position,radius+20.0)
	if not check(near != Vector3.INF and far != Vector3.INF,"The map should have open ground in and out of the Keep's range"): return
	for at in [near,far]:
		for path in ["res://scenes/gameplay/chapterhouse.tscn","res://scenes/gameplay/dragon_yard.tscn","res://scenes/gameplay/forge.tscn"]:
			var building := spawn(path,at)
			for i in range(2): await process_frame
			if not check(is_instance_valid(building),"%s should stand at %s" % [path,at]): return
			look("%s %s" % [building.name,"in range" if at == near else "out of range"],building)
			building.free()
			for i in range(2): await process_frame
	look("Keep",keep)
	hud.open_crate_page(); hud._process(0); seen.append_array(shown_text("Keep crate page")); game.cancel_armed(); hud.crate_page_open = false
	for path in ["res://scenes/gameplay/forester_maiden.tscn","res://scenes/gameplay/round_table_marine.tscn","res://scenes/gameplay/hearth_wain.tscn","res://scenes/gameplay/knights_train.tscn"]:
		var unit := spawn(path,near+Vector3(0,0,6))
		for i in range(2): await process_frame
		look(unit.name,null,unit)
		if unit.get("is_cargo_vehicle"):
			for command in ["load","unload"]:
				game.pending_unit_command = command; hud._process(0); seen.append_array(shown_text("%s %s" % [unit.name,command]))
				hud.pick_stop(keep.get_parent()); seen.append_array(shown_text("%s %s misclick" % [unit.name,command]))
				game.cancel_armed()
			unit.command_load(null,far); seen.append_array(shown_text("%s load refused" % unit.name))
		unit.free()
	# The build page, its Pin, and each plan's placement preview inside and outside the Keep's range.
	look("Build page",keep)
	hud.open_global_build(); hud._process(0); seen.append_array(shown_text("Build page"))
	hud.toggle_pin(); hud._process(0); seen.append_array(shown_text("Pin"))
	seen.append("Pin prompt: "+hud.pick_prompt() if hud.has_method("pick_prompt") else "")
	game.cancel_armed()
	for kind in [&"railhead",&"house",&"farm",&"forge",&"dragon_yard",&"chapterhouse",&"keep"]:
		game.global_plan_kind = kind
		for at in [near,far,keep.global_position+Vector3(radius*0.5,0,0)]:
			game.get_node("DepotNetwork").update_global_preview(at)
			seen.append("%s plan: %s" % [kind,game.get_node("DepotNetwork").placement_text])
	game.global_plan_kind = &""
	seen.append("Keep spacing: "+game.get_node("DepotNetwork").spacing_notice(keep.global_position+Vector3(4,0,0)))
	seen.append("Rail help: "+game.rail_help())
	# Only the text itself counts, not the tile's node name before ": " (DepotStorage is the Keep's storage tile too).
	var wrong := seen.filter(func(line: String):
		var text := line.substr(line.find(": ")+2)
		return text.contains("Depot") or text.contains("Cargo truck") or text.contains("Deforester"))
	if not check(seen.size() > 40,"The sweep should read the HUD's text (%d lines)" % seen.size()): return
	if not check(wrong.is_empty(),"Knights text should name Keeps and workers, never a Depot, Cargo truck or Deforester:\n"+"\n".join(wrong)): return
	print("KNIGHTS_NO_DEPOT_TEXT_TEST_PASSED: %d lines read" % seen.size())
	quit(0)
