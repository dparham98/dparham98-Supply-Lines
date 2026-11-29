extends SceneTree
# Headless (docs/SPELL_PREVIEWS.md), asked for after the Round 3 play-test (2026-11-29): every spell and placement
# armed for a click shows a ghost under the pointer.
# - Mist, Slow and Stimulus: the spell's circle at its real radius, in its own colour.
# - Lay mine: the mine's spot and its trigger ring.
# - Launch balloon: where the crates come down.
# - Found Keep: the Keep's footprint, snapped as a plan is, and the new Keep's range.
# Each is red, with the reason, exactly where the click would be refused, and every map with a construction ghost
# carries the spell ghost.
var game: Node3D
var preview: Node3D
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
func spawn(id: String, team: String, point: Vector3) -> Node3D:
	var unit = load("res://scenes/gameplay/%s.tscn" % id).instantiate()
	unit.team = team
	unit.position = point
	game.get_node("Entities/Units").add_child(unit,true)
	unit.set_process(false)
	unit.global_position = point
	return unit
func select(units: Array) -> void:
	game.selected_building = null
	for node in get_nodes_in_group("units"): node.set_selected(units.has(node))
## Shows the ghost for `kind` at `point` with its checks run now.
func ghost_at(kind: String, point) -> bool:
	preview._check_wait = 0.0
	return preview.show_for(kind,point)
func tinted(ghost: Node3D) -> bool:
	return ghost.get_node("Rim").get_surface_override_material(0) == preview.refused_rim
func run() -> void:
	root.size = Vector2i(1280,900)
	game = load("res://scenes/maps/arthurian_skirmish.tscn").instantiate()
	root.add_child(game)
	for i in range(3): await process_frame
	for name in ["EnemyPlayer","KnightsPlayer"]:
		var ai = game.get_node_or_null(name)
		if ai != null: ai.set_process(false)
	game.get_node("Interface").set_process(false)
	for node in get_nodes_in_group("units"): node.set_process(false)
	preview = game.get_node_or_null("SpellPreview")
	if not check(preview != null,"The map should carry a saved SpellPreview"): return
	preview.set_process(false)
	for file in DirAccess.get_files_at("res://scenes/maps"):
		if not file.ends_with(".tscn"): continue
		var text := FileAccess.get_file_as_string("res://scenes/maps/"+file)
		if text.contains("construction_preview.tscn") and not check(text.contains("spell_preview.tscn"),"%s has a construction ghost but no spell ghost" % file): return
	var keep: Node3D = null
	for node in get_nodes_in_group("keeps"):
		if node.team == "player": keep = node
	var spot := open_point(keep.global_position+Vector3(30,0,24))
	if not check(spot != Vector3.INF,"No open ground near the Keep"): return
	if not spells(spot): return
	if not mine(spot,keep): return
	if not balloon(spot,keep): return
	if not found_keep(keep): return
	if not hides(spot): return
	print("SPELL_PREVIEW_TEST_PASSED")
	quit(0)

## Open ground the Derailer could reach, near `near`.
func open_point(near: Vector3) -> Vector3:
	var ground = game.ground
	for r in range(0,120,3):
		for a in range(0,360,30):
			var cell = ground.get_tile_at_position(near+Vector3(cos(deg_to_rad(a))*r,0,sin(deg_to_rad(a))*r))
			if cell == null: continue
			var clear := true
			for dz in range(-3,4):
				for dx in range(-3,4):
					if not ground.can_traverse(cell+Vector2i(dx,dz),MobilityRules.Layer.GROUND,""): clear = false
			if clear: return ground.tile_to_world(cell)
	return Vector3.INF

## Mist, Slow and Stimulus show their circles at the rules' radii, red with the reason when no Sentinel can cast.
func spells(spot: Vector3) -> bool:
	var sentinel := spawn("grail_sentinel","player",spot+Vector3(-5,0,0))
	sentinel.med_reserve = sentinel.med_reserve_capacity
	select([sentinel])
	var rules: SpellRules = sentinel.spell_rules
	var point := spot+Vector3(3,0,2)
	for pair in [["mist","Mist",rules.mist_radius],["stimulus","Stimulus",rules.stimulus_radius]]:
		if not check(ghost_at(pair[0],point),"%s should show a ghost" % pair[0]): return false
		var ghost: Node3D = preview.get_node(pair[1])
		if not check(ghost.visible and preview.get_children().filter(func(c): return c.visible).size() == 1,"Only the %s ghost should show" % pair[0]): return false
		if not check(is_equal_approx(ghost.get_node("Area").scale.x,pair[2]) and is_equal_approx(ghost.get_node("Rim").scale.z,pair[2]),"%s's ghost should be its %.1f m circle: %s" % [pair[0],pair[2],ghost.get_node("Area").scale]): return false
		if not check(Vector2(ghost.global_position.x-point.x,ghost.global_position.z-point.z).length() < 0.01,"%s's ghost should sit on the pointer" % pair[0]): return false
		if not check(preview.refusal.is_empty() and not tinted(ghost),"%s should be castable: %s" % [pair[0],preview.refusal]): return false
	# Slow wants the Forge's research first.
	ghost_at("slow",point)
	var slow: Node3D = preview.get_node("Slow")
	if not check(preview.refusal.contains("Research Slow") and tinted(slow) and slow.get_node("Area").get_surface_override_material(0) == preview.refused_area,"Slow before its research should be red and say why: '%s'" % preview.refusal): return false
	Research.complete(game,"player",Research.SLOW)
	ghost_at("slow",point)
	if not check(preview.refusal.is_empty() and not tinted(slow) and is_equal_approx(slow.get_node("Area").scale.x,rules.slow_radius),"Slow once researched: '%s'" % preview.refusal): return false
	sentinel.med_reserve = 0
	ghost_at("mist",point)
	if not check(preview.refusal.contains("reserve") and tinted(preview.get_node("Mist")),"An empty reserve should turn Mist red: '%s'" % preview.refusal): return false
	select([])
	ghost_at("mist",point)
	if not check(preview.refusal == "Select a Grail Sentinel.","With no Sentinel Mist is refused: '%s'" % preview.refusal): return false
	print("Mist %.0f m, Slow %.0f m and Stimulus %.0f m ghosts, red with the reason when refused" % [rules.mist_radius,rules.slow_radius,rules.stimulus_radius])
	sentinel.queue_free()
	return true

## Lay mine shows the mine's spot and trigger ring, red off open ground or before Minelaying.
func mine(spot: Vector3, keep: Node3D) -> bool:
	var derailer := spawn("motorcycle","player",spot+Vector3(-8,0,4))
	if not check(derailer.has_method("lay_mine_blocker"),"The Derailer should lay mines"): return false
	select([derailer])
	ghost_at("lay_mine",spot)
	var ghost: Node3D = preview.get_node("Mine")
	if not check(ghost.visible and preview.refusal.contains("Minelaying") and tinted(ghost),"Before Minelaying the mine ghost should be red: '%s'" % preview.refusal): return false
	Research.complete(game,"player",Research.MINELAYING)
	derailer.mines = 1
	ghost_at("lay_mine",spot)
	if not check(preview.refusal.is_empty() and not tinted(ghost),"A Derailer with a mine on open ground: '%s'" % preview.refusal): return false
	if not check(is_equal_approx(ghost.get_node("Rim").scale.x,derailer.mine_rules.trigger_radius) and ghost.get_node("Body").visible and ghost.get_node("Body").get_surface_override_material(0) != preview.refused_area,"The mine ghost should show its %.1f m trigger ring and the mine" % derailer.mine_rules.trigger_radius): return false
	ghost_at("lay_mine",keep.global_position)
	if not check(preview.refusal.contains("open ground") and tinted(ghost),"A mine on the Keep should be red: '%s'" % preview.refusal): return false
	select([])
	derailer.queue_free()
	return true

## Launch balloon shows where the crates come down, red exactly where the Keep would refuse.
func balloon(spot: Vector3, keep: Node3D) -> bool:
	game.selected_building = keep
	ghost_at("launch_balloon",spot)
	var ghost: Node3D = preview.get_node("Balloon")
	if not check(ghost.visible and is_equal_approx(ghost.get_node("Area").scale.x,preview.balloon_radius),"The balloon ghost should show its drop circle"): return false
	if not check(preview.refusal == keep.balloon_refusal(spot) and tinted(ghost) == not preview.refusal.is_empty(),"The balloon ghost should follow the Keep's check: '%s'" % preview.refusal): return false
	keep.stockpile.deposit(&"wood",200)
	keep.stockpile.deposit(&"food",200)
	keep.balloon_manifest = {&"food": 1}
	ghost_at("launch_balloon",spot)
	if not check(preview.refusal.is_empty() and not tinted(ghost),"With a manifest it should go to explored open land: '%s'" % preview.refusal): return false
	# Far across the map, unexplored.
	var fog = game.fog_of_war()
	if fog != null:
		var far: Vector3 = Vector3.INF
		for node in get_nodes_in_group("depots"):
			if node.team == "enemy" and not fog.explored_by("player",node.global_position): far = node.global_position+Vector3(0,0,12)
		if far != Vector3.INF:
			ghost_at("launch_balloon",far)
			if not check(preview.refusal.contains("explored") and tinted(ghost),"Unexplored land should be red: '%s'" % preview.refusal): return false
	keep.balloon_manifest = {}
	return true

## Found Keep shows the Keep's footprint snapped to cells and its range, red where the Sky-Pavilion can't go.
func found_keep(keep: Node3D) -> bool:
	game.selected_building = keep
	var network = game.get_node("DepotNetwork")
	var size: Vector2i = network.plan_spec(&"keep").size
	var ghost: Node3D = preview.get_node("KeepSite")
	var point: Vector3 = keep.global_position+Vector3(3.3,0,2.6)
	ghost_at("found_keep",point)
	var start: Vector2i = network.footprint_start(point,size)
	var centre: Vector3 = game.ground.tile_to_world(start)+Vector3(size.x*0.5-0.5,0,size.y*0.5-0.5)
	if not check(ghost.visible and Vector2(ghost.global_position.x-centre.x,ghost.global_position.z-centre.z).length() < 0.01,"The Keep ghost should snap to its footprint"): return false
	if not check(ghost.get_node("Footprint").scale == Vector3(size.x,1,size.y) and is_equal_approx(ghost.get_node("Rim").scale.x,keep.rules.construction_radius),"The Keep ghost should show its %s footprint and %.0f m range" % [size,keep.rules.construction_radius]): return false
	if not check(not preview.refusal.is_empty() and preview.refusal == keep.pavilion_refusal(point) and tinted(ghost) and ghost.get_node("Footprint").get_surface_override_material(0) == preview.refused_area,"On top of the Keep the site should be red: '%s'" % preview.refusal): return false
	# A site the Keep accepts.
	var good: Vector3 = Vector3.INF
	for r in range(40,140,6):
		for a in range(0,360,20):
			var p: Vector3 = keep.global_position+Vector3(cos(deg_to_rad(a))*r,0,sin(deg_to_rad(a))*r)
			if keep.pavilion_refusal(p).is_empty(): good = p; break
		if good != Vector3.INF: break
	if not check(good != Vector3.INF,"No Keep site found to check"): return false
	ghost_at("found_keep",good)
	if not check(preview.refusal.is_empty() and not tinted(ghost) and ghost.get_node("Footprint").get_surface_override_material(0) == ghost.get_node("Footprint").get_meta(&"own_material"),"A good site should be green: '%s'" % preview.refusal): return false
	print("Keep ghost: %s footprint and %.0f m range, red on a refused site, green %.0f m out" % [size,keep.rules.construction_radius,good.distance_to(keep.global_position)])
	game.selected_building = null
	return true

## Other commands, no point, or nothing armed hide every ghost.
func hides(spot: Vector3) -> bool:
	if not check(not ghost_at("move",spot) and not preview.visible,"Move has no ghost"): return false
	if not check(not ghost_at("mist",null) and not preview.visible,"No ground point, no ghost"): return false
	game.pending_unit_command = "stimulus"
	preview._process(0.0)
	var shown: bool = preview.visible
	game.pending_unit_command = ""
	preview._process(0.0)
	return check(not preview.visible and preview.get_children().all(func(c): return not c.visible),"Disarming should hide the ghost (it showed while armed: %s)" % shown)
