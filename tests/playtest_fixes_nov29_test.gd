extends SceneTree
# Headless (docs/PLAYTEST_FIXES_NOV29.md), asked for after the Round 3 play-test (2026-11-29):
# - Shots at an Azure Dragon land on its body. Its breath meshes, shrunk to nothing until it breathes, no longer count
#   as its body for aiming, picking or bars: they had put the aim point 4 m ahead of its head.
# - A group with Grail Sentinels in it can be sent to attack: the Sentinel's card has Attack, and an Attack order sends
#   the unarmed Sentinel walking with the others, healing hurt friends on the way, instead of refusing.
# - A unit's life bar hangs at a fixed height over it, so a Dragon's bar doesn't move as it turns or breathes.
# - A Knights side's housing, shared by all its Keeps and Houses, shows at the top left whatever is selected.
# - A Forge's, Foundry's or Generator's rising smoke no longer counts as the building, so its bar holds still.
var game: Node3D
var hud: CanvasLayer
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
	hud._process(0)
func run() -> void:
	root.size = Vector2i(1280,900)
	game = load("res://scenes/maps/arthurian_skirmish.tscn").instantiate()
	root.add_child(game)
	for i in range(3): await process_frame
	for name in ["EnemyPlayer","KnightsPlayer"]:
		var ai = game.get_node_or_null(name)
		if ai != null: ai.set_process(false)
	var fog = get_first_node_in_group("fog_of_war")
	if fog != null: fog.set_process(false)
	hud = game.get_node("Interface"); hud.set_process(false)
	for node in get_nodes_in_group("units"): node.set_process(false)
	var keep: Node3D = null
	for node in get_nodes_in_group("keeps"):
		if node.team == "player": keep = node
	var spot: Vector3 = keep.global_position+Vector3(40,0,30)
	if not await housing_header(spot): return
	if not await attack_card(spot): return
	var strip := open_strip(spot)
	if not check(strip != Vector3.INF,"No open strip of ground for the walk"): return
	if not await heals_on_the_way(strip): return
	if not steady_bar(spot): return
	if not dragon_aim(spot): return
	if not await smoke_free_bars(spot): return
	print("PLAYTEST_FIXES_NOV29_PASSED")
	quit(0)

## The plaque shows the side's housing with nothing selected, turns amber when full, follows units in and out, and
## hides while spectating or for a side with no Keep. It sits at the top right since the play-test of 2026-12-01
## (docs/HUD_CONSOLE.md); the play-test panel stacks under the hub pills at the top left.
func housing_header(spot: Vector3) -> bool:
	var panel: Control = hud.get_node_or_null("HousingPanel")
	if not check(panel != null and panel.get_node_or_null("Row/Text") is Label and panel.get_node_or_null("Row/Icon") is TextureRect,"The HUD should have a saved HousingPanel with its icon and Text"): return false
	var label: Label = panel.get_node("Row/Text")
	select([])
	hud.update_housing(1.0)
	await process_frame
	var width: float = hud.get_viewport().get_visible_rect().size.x
	# Beside the storage panel's corner since 2026-12-01 (docs/HUD_CONSOLE.md).
	if not check(panel.visible and panel.position.x+panel.size.x >= width-hud.storage_panel.size.x-24 and panel.position.x > width/2 and panel.position.y <= 16,"Housing should sit at the top right: %s" % panel.get_rect()): return false
	var used: int = KnightHousing.used(self,"player")
	var cap: int = KnightHousing.cap(self,"player")
	if not check(label.text == "%d / %d" % [used,cap],"The plaque should show housing with nothing selected: '%s'" % label.text): return false
	# The play-test panel starts under the hub pills; the storage panel and the feed under the housing.
	var playtest: Control = hud.get_node_or_null("PlaytestPanel")
	if playtest != null:
		var was: bool = playtest.visible
		playtest.visible = true
		hud.update_housing(0.0)
		if not check(is_equal_approx(playtest.offset_top,hud.stack_top([hud.hub_ribbon])),"The play-test panel should sit under the hub pills: %.0f" % playtest.offset_top): return false
		playtest.visible = was
	if not check(hud.stack_top([panel]) >= panel.position.y+panel.size.y,"Panels should start under the housing"): return false
	if not check(label.get_theme_color("font_color") == (hud.HOUSING_FULL if used >= cap else hud.GLYPH_TINT),"Housing should be amber only when full"): return false
	print("The Knights start at Housing %d / %d" % [used,cap])
	# Set starting Knights aside (out of the units group) until there's room for two.
	var aside: Array = []
	for unit in get_nodes_in_group("units"):
		if KnightHousing.used(self,"player") <= cap-2: break
		if unit.team == "player" and unit.get("unit_stats") != null and KnightHousing.cost(unit.unit_stats.unit_id) > 0:
			unit.remove_from_group("units"); aside.append(unit)
	used = KnightHousing.used(self,"player")
	if not check(cap > 0 and used <= cap-2,"There should be room after setting units aside: %d / %d" % [used,cap]): return false
	hud.update_housing(1.0)
	if not check(label.text == "%d / %d" % [used,cap] and label.get_theme_color("font_color") == hud.GLYPH_TINT,"Housing with room should be the plain colour: '%s'" % label.text): return false
	var r := KnightHousing.rules()
	if not check(panel.tooltip_text.contains("each Keep gives %d" % r.keep_room) and panel.tooltip_text.contains("House inside a Keep's range %d" % r.house_room),"The tooltip should give the Keep and House room: %s" % panel.tooltip_text): return false
	# Fill it with Foresters (1 each). The count refreshes every quarter second, not every frame.
	var extra: Array = []
	for i in range(cap-used): extra.append(spawn("forester_maiden","player",spot+Vector3(i%6*1.5,0,i/6*1.5)))
	hud.update_housing(0.1)
	if not check(label.text == "%d / %d" % [used,cap],"The count should wait for its quarter second"): return false
	hud.update_housing(0.2)
	if not check(label.text == "%d / %d" % [cap,cap],"The plaque should count the new units: '%s'" % label.text): return false
	if not check(label.get_theme_color("font_color") == hud.HOUSING_FULL and panel.tooltip_text.contains("Full"),"Full housing should turn amber and say so"): return false
	print("The top left shows Housing %d / %d, amber at %d / %d" % [used,cap,cap,cap])
	for unit in extra: unit.queue_free()
	hud.update_housing(1.0)
	if not check(label.text == "%d / %d" % [used,cap] and label.get_theme_color("font_color") == hud.GLYPH_TINT,"Losing units should free the room: '%s'" % label.text): return false
	game.spectating = true
	hud.update_housing(1.0)
	if not check(not panel.visible,"A spectator sees no housing"): return false
	game.spectating = false
	var keeps: Array = get_nodes_in_group("keeps").filter(func(k): return k.team == "player")
	for k in keeps: k.remove_from_group("keeps")
	hud.update_housing(1.0)
	# Since the side plaque (docs/HUD_EXTRAS.md) the plaque stays, with net energy in place of the housing.
	if not check(panel.visible and not label.visible and panel.get_node("Row/Energy").visible,"A side with no Keep has no housing to show"): return false
	for k in keeps: k.add_to_group("keeps")
	for unit in aside: unit.add_to_group("units")
	hud.update_housing(1.0)
	return check(panel.visible and label.visible and not panel.get_node("Row/Energy").visible,"Housing should show again with the Keep back")
## The smoke over a Forge, Foundry and Generator is left out of the building's body, so its bar, which sits on the
## top of its on-screen box, holds still while the smoke rises and resets.
func smoke_free_bars(spot: Vector3) -> bool:
	var Bounds = preload("res://scripts/units/selection_bounds.gd")
	var overlay = hud.get_node("MapOverlay")
	var camera: Camera3D = root.get_viewport().get_camera_3d()
	for pair in [["forge","smoke_",8],["foundry","smoke_",9],["energy_generator","puff_",3]]:
		var site := clear_site(spot,Vector2i(10,10))
		if not check(site != Vector3.INF,"No clear site for a %s" % pair[0]): return false
		var building: Node3D = load("res://scenes/gameplay/%s.tscn" % pair[0]).instantiate()
		building.team = "player"
		building.position = site
		game.get_node("Entities/Buildings").add_child(building,true)
		if not check(is_instance_valid(building) and not building.is_queued_for_deletion(),"The %s should stand at %s" % [pair[0],site]): return false
		building.set_process(false)
		var smoke: Array = building.find_children(pair[1]+"*","MeshInstance3D",true,false)
		if not check(smoke.size() == pair[2],"%s should have %d smoke meshes: %d" % [pair[0],pair[2],smoke.size()]): return false
		if not check(Bounds.meshes(building).all(func(m): return not str(m.name).begins_with(pair[1])),"%s's smoke should not count as its body" % pair[0]): return false
		var tops: Array = []
		for i in range(90):
			await process_frame
			# The camera rig moves the camera each frame: put it back before measuring.
			camera.global_position = site+Vector3(0,24,24)
			camera.look_at(site)
			tops.append(overlay.top_of(building,camera).y)
		if not check(tops.max()-tops.min() < 0.5,"%s's bar should hold still as its smoke rises: it moved %.1f px" % [pair[0],tops.max()-tops.min()]): return false
		building.queue_free()
	print("Forge, Foundry and Generator bars hold still over their smoke")
	return true
## The centre of an empty `size` footprint near `near`, or Vector3.INF.
func clear_site(near: Vector3, size: Vector2i) -> Vector3:
	var ground = game.ground
	for r in range(0,160,4):
		for a in range(0,360,30):
			var centre = ground.get_tile_at_position(near+Vector3(cos(deg_to_rad(a))*r,0,sin(deg_to_rad(a))*r))
			if centre != null and ground.is_footprint_valid(centre-size/2,size): return ground.tile_to_world(centre)
	return Vector3.INF
## A point with open ground for 34 m east of it and 5 m either side, so a walk east meets no forest, water or building.
func open_strip(near: Vector3) -> Vector3:
	var ground = game.ground
	for r in range(0,160,4):
		for a in range(0,360,20):
			var p := near+Vector3(cos(deg_to_rad(a))*r,0,sin(deg_to_rad(a))*r)
			var clear := true
			for dx in range(-2,35):
				for dz in range(-5,6):
					var cell = ground.get_tile_at_position(p+Vector3(dx,0,dz))
					if cell == null or not ground.can_traverse(cell,MobilityRules.Layer.GROUND,""): clear = false; break
				if not clear: break
			if clear: return ground.tile_to_world(ground.get_tile_at_position(p))
	return Vector3.INF
## The Sentinel's card has Attack, alone or as the shown unit of a mixed group, with a note that it doesn't fire.
func attack_card(spot: Vector3) -> bool:
	var sentinel := spawn("grail_sentinel","player",spot)
	var marine := spawn("round_table_marine","player",spot+Vector3(3,0,0))
	var attack: Button = hud.card.get_node("Attack")
	select([sentinel])
	if not check(attack.visible and attack.tooltip_text.contains("doesn't fire"),"A selected Sentinel should show Attack, saying it doesn't fire: '%s'" % attack.tooltip_text): return false
	get_root().get_node("SelectionManager").primary_type = sentinel.scene_file_path
	select([sentinel,marine])
	if not check(hud.selected_object() == sentinel and attack.visible,"A group shown by its Sentinel should still show Attack"): return false
	get_root().get_node("SelectionManager").primary_type = marine.scene_file_path
	select([sentinel,marine])
	if not check(hud.selected_object() == marine and attack.visible and not attack.tooltip_text.contains("doesn't fire"),"An armed unit's Attack keeps its own tip: '%s'" % attack.tooltip_text): return false
	select([])
	sentinel.queue_free(); marine.queue_free()
	await process_frame
	return true

## Sent at an enemy with a Marine, the Sentinel walks toward it, stops to heal a hurt friend it passes, and walks on.
func heals_on_the_way(spot: Vector3) -> bool:
	var sentinel := spawn("grail_sentinel","player",spot)
	sentinel.med_reserve = 200
	var marine := spawn("round_table_marine","player",spot+Vector3(0,0,-3))
	var enemy := spawn("infantry","enemy",spot+Vector3(30,0,0))
	var wounded := spawn("round_table_marine","player",spot+Vector3(15,0,2))
	wounded.health = wounded.max_health-30
	# A right-click on the enemy gives each selected unit an attack order (skirmish.gd).
	for unit in [marine,sentinel]: game.give_order(unit,{kind = "attack", target = enemy},false)
	if not check(marine.order == "attack" and marine.order_target == enemy,"The Marine should attack: '%s'" % marine.order): return false
	if not check(sentinel.order == "attack_move" and sentinel.move_goal.distance_to(enemy.global_position) < 0.1 and not sentinel.fires_at(enemy),"The Sentinel should attack-move to the enemy without firing: '%s' '%s'" % [sentinel.order,sentinel.state]): return false
	var healed_on_way := false
	var start_gap: float = sentinel.global_position.distance_to(enemy.global_position)
	for i in range(30*20):
		sentinel._process(1.0/30)
		if sentinel.order == "heal" and sentinel.order_target == wounded: healed_on_way = true
		if healed_on_way and wounded.health >= wounded.max_health and sentinel.order == "attack_move": break
	if not check(healed_on_way and wounded.health == wounded.max_health,"The Sentinel should heal the hurt Marine it passes: %d / %d HP, '%s'" % [wounded.health,wounded.max_health,sentinel.state]): return false
	if not check(sentinel.order == "attack_move" and sentinel.move_goal.distance_to(enemy.global_position) < 0.1,"After healing it should walk on to the enemy: '%s' '%s'" % [sentinel.order,sentinel.state]): return false
	for i in range(30*10): sentinel._process(1.0/30)
	if not check(sentinel.global_position.distance_to(enemy.global_position) < start_gap-20.0,"The Sentinel should have walked on toward the enemy: %.1f m off (started %.1f)" % [sentinel.global_position.distance_to(enemy.global_position),start_gap]): return false
	print("The Sentinel healed on the way and walked on: %.1f m off the enemy" % sentinel.global_position.distance_to(enemy.global_position))
	# A forced Attack (A on a friend) sends it there the same way, still without firing.
	var friend := spawn("round_table_marine","player",spot+Vector3(-12,0,0))
	sentinel.command_attack(friend,true)
	if not check(sentinel.order == "attack_move" and not sentinel.fires_at(friend) and sentinel.projectile_scene == null,"A forced Attack should send the Sentinel there without firing: '%s'" % sentinel.order): return false
	for unit in [sentinel,marine,enemy,wounded,friend]: unit.queue_free()
	await process_frame
	return true

## A Dragon's life bar stays put as it turns and breathes fire; before, it followed the top of the model's screen box.
func steady_bar(spot: Vector3) -> bool:
	var dragon := spawn("azure_dragon","player",spot)
	dragon.health = dragon.max_health-50
	var overlay = hud.get_node("MapOverlay")
	var camera: Camera3D = root.get_viewport().get_camera_3d()
	camera.global_position = dragon.global_position+Vector3(0,24,24)
	camera.look_at(dragon.global_position)
	var Bounds = preload("res://scripts/units/selection_bounds.gd")
	var height: float = Bounds.model_top(dragon)
	if not check(height > 1.5 and height < 8.0,"The Dragon's bar should sit over its model: %.2f m" % height): return false
	var bar: Vector2 = overlay.top_of(dragon,camera)
	var old_top := func():
		var rect: Rect2 = Bounds.screen_rect(dragon,camera)
		return Vector2(rect.get_center().x,rect.position.y)
	var before: Vector2 = old_top.call()
	dragon.global_rotation.y += PI/2
	if not check(overlay.top_of(dragon,camera).distance_to(bar) < 0.5,"Turning should not move the bar: %s -> %s" % [bar,overlay.top_of(dragon,camera)]): return false
	print("Turned 90°: the old box top moved %.1f px, the bar 0" % before.distance_to(old_top.call()))
	var cones := dragon.find_children("Dragon_Fire_Cone*","",true,false)
	for cone in cones: cone.visible = true
	if not check(overlay.top_of(dragon,camera).distance_to(bar) < 0.5,"Breath showing should not move the bar"): return false
	for cone in cones: cone.visible = false
	# The bar is drawn over the Dragon, above its origin on screen.
	if not check(bar.y < camera.unproject_position(dragon.global_position).y-20,"The bar should be above the Dragon on screen"): return false
	# Buildings keep their screen-box top.
	var box: Rect2 = Bounds.screen_rect(get_nodes_in_group("keeps")[0],camera)
	if box.size != Vector2.ZERO and not check(overlay.top_of(get_nodes_in_group("keeps")[0],camera) == Vector2(box.get_center().x,box.position.y),"A building's bar keeps its box top"): return false
	return true

## A Dragon's breath meshes take no part in its body: shots aimed at it end on it, and a click ahead of it misses.
func dragon_aim(spot: Vector3) -> bool:
	var Bounds = preload("res://scripts/units/selection_bounds.gd")
	var dragon := spawn("azure_dragon","enemy",spot)
	var infantry := spawn("infantry","player",spot+Vector3(-15,0,4))
	var breath := dragon.find_children("Dragon_Fire*","MeshInstance3D",true,false)
	if not check(breath.size() == 9,"The Dragon should have 9 breath meshes: %d" % breath.size()): return false
	var parts: Array = Bounds.meshes(dragon)
	if not check(not parts.is_empty() and parts.all(func(m): return not str(m.name).begins_with("Dragon_Fire")),"Breath meshes should not count as the Dragon's body"): return false
	var body: MeshInstance3D = dragon.find_child("Dragon_Body",true,false)
	var body_box: AABB = body.global_transform*body.get_aabb()
	var muzzle: Vector3 = infantry.global_position+Vector3.UP*1.7
	var end: Vector3 = infantry._shot_end(muzzle,dragon,Vector3.INF)
	var flat := Vector2(end.x-body_box.get_center().x,end.z-body_box.get_center().z).length()
	if not check(flat < 2.5 and end.y > 0.2 and end.y < 3.0,"A shot at the Dragon should end on its body: %.1f m off the body's centre, %.1f m up" % [flat,end.y]): return false
	print("A shot at the Dragon ends %.1f m off its body's centre (it was 4 m and more ahead of its head)" % flat)
	# A click where its breath would be, in front of its head, no longer picks it.
	var camera: Camera3D = root.get_viewport().get_camera_3d()
	camera.global_position = dragon.global_position+Vector3(0,24,24)
	camera.look_at(dragon.global_position)
	var cone: MeshInstance3D = dragon.find_child("Dragon_Fire_Cone_Outer",true,false)
	var ahead: Vector3 = (cone.global_transform*cone.get_aabb()).get_center()
	if not check(body_box.grow(0.5).has_point(ahead) == false,"The breath box should lie outside the body"): return false
	if not check(Bounds.hit_distance(dragon,camera,camera.unproject_position(ahead)) == INF,"A click in front of the Dragon's head should not pick it"): return false
	if not check(Bounds.hit_distance(dragon,camera,camera.unproject_position(body_box.get_center())) < INF,"A click on its body still picks it"): return false
	for unit in [dragon,infantry]: unit.queue_free()
	return true
