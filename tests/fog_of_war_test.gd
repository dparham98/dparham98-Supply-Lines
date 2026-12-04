extends SceneTree
# Headless, on Two Lakes: fog of war (docs/FOG_OF_WAR.md). Each side sees round its own units and buildings, as far
# as each one's vision; the other side's units, buildings and shots show only inside the player's sight and cannot
# be picked from the minimap outside it, nor marked by the map overlay (bars, icons, "+N" pop-ups, even with Alt's
# show-all); what a side has seen stays explored; shared mines show as last seen.
var game: Node3D
var fog: Node
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
func actor(id: String, team: String, point: Vector3) -> Node3D:
	var unit = load("res://scenes/gameplay/"+id+".tscn").instantiate()
	unit.team = team
	game.get_node("Entities/Units").add_child(unit)
	unit.set_process(false)
	unit.global_position = point
	return unit
func run() -> void:
	game = load("res://scenes/maps/lakes_skirmish.tscn").instantiate()
	root.add_child(game)
	# This check builds or destroys Iron Mines, which the maps now hold for good (docs/PERMANENT_IRON_MINES.md).
	game.get_node("DepotNetwork").engineering_rules.permanent_iron_mines = false
	for frame in range(3): await process_frame
	game.set_process(false)
	for node in get_nodes_in_group("units"): node.set_process(false)
	game.enemy_player().set_process(false)
	fog = game.fog_of_war()
	if not check(fog != null and fog.get_parent() == game,"Two Lakes should have its fog of war in the saved scene"): return
	fog.update_now()
	var depot: Node3D = game.depot
	var east: Vector3 = game.get_node("Sites/EnemyStart").global_position
	# Each side sees its own start and not the other's.
	if not check(fog.visible_to("player",depot.global_position) and not fog.visible_to("player",east),"The player should see the West start and not the East"): return
	if not check(fog.visible_to("enemy",east) and not fog.visible_to("enemy",depot.global_position),"The enemy should see the East start and not the West"): return
	# The enemy's starting units are hidden; the player's own and the shared mines are not.
	var hidden := 0
	for unit in get_nodes_in_group("units"):
		if unit.team == "enemy":
			if not check(not unit.visible,"%s should be hidden in the fog" % unit.name): return
			hidden += 1
		elif unit.team == "player":
			if not check(unit.visible,"%s is the player's own and should show" % unit.name): return
	if not check(hidden >= 2,"The East start's enemies should all be hidden: %d" % hidden): return
	var east_depot: Node3D = game.get_node("Entities/Buildings/EnemyDepot")
	if not check(not east_depot.visible,"The enemy's Depot should be hidden in the fog"): return
	for mine in get_nodes_in_group("mines"):
		if not check(mine.visible,"Shared mines always show"): return
	# The map overlay marks nothing of theirs in the fog: not a damaged unit's bar, even with Alt held to show every
	# bar, and not a delivery's pop-up at their Depot. Yours still show.
	var overlay: Control = game.get_node("Interface/MapOverlay")
	var enemy_units := get_nodes_in_group("units").filter(func(unit): return unit.team == "enemy")
	enemy_units[0].health = enemy_units[0].max_health-1
	Input.action_press("map_show_all")
	var marked: Array = overlay.entries().map(func(entry): return entry.node)
	if not check(not marked.any(func(node): return node.get("team") == "enemy"),"The overlay should mark nothing of the enemy's in the fog: %s" % [marked.filter(func(node): return node.get("team") == "enemy")]): return
	if not check(marked.has(depot),"Alt should still show the player's own bars"): return
	game.delivered(east_depot,&"wood",10)
	game.delivered(depot,&"wood",10)
	var popped: Array = overlay.popups.map(func(popup): return popup.node)
	if not check(not popped.has(east_depot) and popped.has(depot),"Only the player's delivery should pop up: %s" % [popped]): return
	# Vision is each unit's own: from a lone Scout (50 m) a point 40 m off is in sight, from an Infantry (30 m) not.
	var spot := Vector3(0,0,150)
	var scout := actor("scout","player",spot)
	var foe := actor("infantry","enemy",spot+Vector3(40,0,0))
	fog.update_now()
	if not check(fog.visible_to("player",spot+Vector3(40,0,0)) and foe.visible,"A Scout should see an enemy 40 m away"): return
	scout.free()
	var rifle := actor("infantry","player",spot)
	fog.update_now()
	if not check(not fog.visible_to("player",spot+Vector3(40,0,0)) and not foe.visible,"An Infantry should not see 40 m"): return
	if not check(fog.explored_by("player",spot+Vector3(40,0,0)),"Ground once seen stays explored"): return
	# A hidden enemy cannot be picked from the minimap; once in sight it can.
	var pick = game.get_script().MapPick.new(foe.global_position,4.0)
	var camera: Camera3D = game.get_viewport().get_camera_3d()
	if not check(game.pick_distance(foe,camera,pick) == INF,"A hidden enemy should not be picked from the minimap"): return
	foe.global_position = spot+Vector3(10,0,0)
	fog.update_now()
	pick = game.get_script().MapPick.new(foe.global_position,4.0)
	if not check(foe.visible and game.pick_distance(foe,camera,pick) < INF,"An enemy in sight should show and be pickable"): return
	if not check(overlay.entries().any(func(entry): return entry.node == foe),"An enemy in sight should show its bar with Alt held"): return
	Input.action_release("map_show_all")
	# Shots: the enemy's in the fog are hidden, the player's and those landing in sight show.
	var far_shot: Node3D = game.show_shot(east,east+Vector3(5,1,0),"enemy")
	var near_shot: Node3D = game.show_shot(east,spot,"enemy")
	var own_shot: Node3D = game.show_shot(east,east+Vector3(5,1,0),"player")
	if not check(not far_shot.visible and near_shot.visible and own_shot.visible,"Enemy shots should show only where the player sees them"): return
	# The shade drawn over the map: clear in sight, dark in fog.
	# (The image the texture is updated from; a headless run keeps no copy of the texture itself.)
	if not check((fog.overlay.material_override as ShaderMaterial).get_shader_parameter("shade") == fog.shade_texture(),"The overlay should draw the player's shade"): return
	var image: Image = fog._shade["player"]
	var at := func(point: Vector3) -> float:
		var cell: Vector2i = fog._cell(point)
		return image.get_pixelv(cell).a
	if not check(at.call(depot.global_position) < 0.5 and at.call(east) > 0.5,"The shade should be clear at the Depot and dark at the East start"): return
	rifle.free()
	foe.free()
	if not await mines_as_last_seen(east,overlay): return
	print("FOG_OF_WAR_TEST_PASSED")
	quit()
## Shared mines show as the player last saw them: the East home mine, worked and shot at in the fog, keeps its reserves,
## health and idle pithead, and catches up once seen; destroyed in the fog it leaves its model until the spot is
## seen; and one built in the fog stays hidden until then.
func mines_as_last_seen(east: Vector3, overlay: Control) -> bool:
	var mine: Node3D = null
	for each in get_nodes_in_group("mines"):
		if mine == null or each.global_position.distance_to(east) < mine.global_position.distance_to(east): mine = each
	fog.update_now()
	if not check(mine.visible and not mine.in_sight,"The East home mine should show, out of the player's sight"): return false
	var seen_iron: int = mine.seen_remaining
	mine.extract(50,"enemy")
	mine.take_damage(100)
	game.mark_attacked(mine)
	mine._process(0.1)
	fog.update_now()
	if not check(mine.remaining < seen_iron and mine.seen_remaining == seen_iron and mine.seen_health == mine.max_health and not mine.seen_working,"In the fog the mine should keep its last-seen iron, health and rest: %d of %d seen, health %d" % [mine.remaining,mine.seen_remaining,mine.seen_health]): return false
	if not check(not mine.get_node("Visuals/Model").working(),"Its pithead should not wind while it is out of sight"): return false
	var entry: Dictionary = overlay.status_for(mine)
	if not check(entry.health < 0 and not entry.icons.any(func(icon): return icon[0] == "attack"),"The overlay should show neither its damage nor the attack: %s" % [entry]): return false
	var spotter := actor("scout","player",mine.global_position+Vector3(0,0,20))
	fog.update_now()
	if not check(mine.in_sight and mine.seen_remaining == mine.remaining and mine.seen_health == mine.health,"Seen again, the mine should show as it is"): return false
	spotter.free()
	fog.update_now()
	var spot: Vector3 = mine.global_position
	mine.take_damage(mine.health)
	var memories := get_nodes_in_group("remembered_mines")
	if not check(memories.size() == 1 and Vector2(memories[0].global_position.x-spot.x,memories[0].global_position.z-spot.z).length() < 6.0,"A mine destroyed in the fog should leave its model as last seen"): return false
	await process_frame
	var rebuilt: Node3D = load("res://scenes/gameplay/site_mine.tscn").instantiate()
	rebuilt.position = spot
	game.get_node("Entities/Buildings").add_child(rebuilt)
	if not check(rebuilt.is_inside_tree() and not rebuilt.visible and not fog.shows(rebuilt),"A mine built in the fog should stay hidden until seen"): return false
	spotter = actor("scout","player",spot+Vector3(0,0,20))
	fog.update_now()
	if not check(rebuilt.visible and fog.shows(rebuilt) and memories[0].is_queued_for_deletion(),"Once seen, the new mine should show and the remembered one go"): return false
	spotter.free()
	return true
