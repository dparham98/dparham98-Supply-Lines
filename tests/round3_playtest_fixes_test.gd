extends SceneTree
# Headless (docs/ROUND3_PLAYTEST_FIXES.md), the fixes asked for after the Round 3 play-test on 2026-11-29:
# - A Keep stores 2,000 of every resource together, its ceiling; a Depot has no ceiling since 2026-12-01. A
#   Forester holding iron at a full Keep says what is full. The Keep's storage panel reads / 2,000, warns when full and
#   lists no Energy, and its crate page offers no Energy crate.
# - A Warhound attacks only Forester Maidens: left idle beside an enemy Deforester it leaves it be, and ordered at one
#   it runs to it; beside an enemy Forester it bites.
# - A Forester hit while idle runs to the Keep whose range she is in and, once nothing has hit her for 5 s, stands
#   idle. Hit on her way to a mine she runs, then goes back to the mine.
# - A Dragon standing still holds the cells round it, so another stops 3 m off; three sent to one point get goals at
#   least 5 m apart, and two sent there end apart.
# - Hovering a unit outlines its selection marker: the outline spans the marker's projected size.
# - 16 units sent to one point each get their own cell, settle and stay put; a unit sent onto a held cell stops beside it.
var game: Node3D
var hud: Node
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
func open(path: String) -> void:
	if is_instance_valid(game):
		game.queue_free()
		await process_frame
	game = load(path).instantiate()
	root.add_child(game)
	for frame in range(3): await process_frame
	hud = game.get_node("Interface")
	game.set_process(false)
	hud.set_process(false)
	var ai = game.get_node_or_null("EnemyPlayer")
	if ai != null: ai.set_process(false)
	for group in ["units","depots","production_buildings","farms","houses","energy_generators","mines"]:
		for node in get_nodes_in_group(group): node.set_process(false)
func spawn(id: String, point: Vector3, team := "player") -> Node3D:
	var unit = load("res://scenes/gameplay/"+id+".tscn").instantiate()
	unit.team = team
	game.get_node("Entities/Units").add_child(unit)
	unit.set_process(false)
	unit._stop_route()
	for cell in unit._claimed.duplicate(): unit._release(cell)
	unit.grid_position = game.ground.nearest_actor_cell(game.ground.get_tile_at_position(point),unit.mobility_layer(),unit._owner_key())
	unit.global_position = game.ground.tile_to_world(unit.grid_position)
	unit._claim(unit.grid_position)
	return unit
func step(nodes: Array, seconds: float, until := Callable()) -> float:
	var frames := ceili(seconds*60)
	for i in range(frames):
		for node in nodes:
			if is_instance_valid(node): node._process(1.0/60)
		if until.is_valid() and until.call(): return (i+1)/60.0
	return seconds
func run() -> void:
	if not await keep_ceiling(): return
	if not await foresters_run(): return
	if not await hounds(): return
	if not await dragons(): return
	if not await groups_settle(): return
	print("ROUND3_PLAYTEST_FIXES_TEST_PASSED")
	quit()
func keep_ceiling() -> bool:
	await open("res://scenes/maps/arthurian_skirmish.tscn")
	var keep = game.get_node("Entities/Buildings/Keep")
	# Its ceiling is its whole store: 2,000, every resource counted.
	if not check(keep.stockpile.capacity == 2000 and keep.raw_ceiling() == 2000 and keep.raw_ceiling_label() == "all resources","A Keep should store 2,000 of everything together: capacity %d, ceiling %d of %s" % [keep.stockpile.capacity,keep.raw_ceiling(),keep.raw_ceiling_label()]): return false
	for kind in [&"food",&"iron",&"wood",&"coal"]: keep.stockpile.set_amount(kind,0)
	keep.stockpile.set_amount(&"iron",900)
	keep.stockpile.set_amount(&"wood",400)
	keep.stockpile.set_amount(&"coal",300)
	keep.stockpile.set_amount(&"food",350)
	if not check(not keep.raw_ceiling_reached() and keep.raw_material_total() == 1950,"1,950 in all is under the Keep's 2,000: %d" % keep.raw_material_total()): return false
	keep.stockpile.set_amount(&"food",400)
	if not check(keep.raw_ceiling_reached(),"2,000 in all, Food and Coal counted, fills the Keep"): return false
	# A Forester bringing iron to the full Keep waits beside it, saying what is full; so does one bringing Food.
	var maiden = spawn("forester_maiden",keep.global_position+Vector3(10,0,10))
	maiden.cargo = 10
	maiden.cargo_kind = &"iron"
	maiden.command_return(keep)
	var waiting := func(): return maiden.state.contains("ceiling")
	step([maiden],15.0,waiting)
	if not check(waiting.call() and maiden.state.contains("all resources") and maiden.state.contains("2000") and maiden.cargo == 10,"The Forester should hold her iron at the full Keep and say so: '%s', carrying %d" % [maiden.state,maiden.cargo]): return false
	if not check(keep.holds_dropoff(&"food") and keep.holds_dropoff(&"coal"),"A full Keep holds back Food and Coal too"): return false
	# The Keep's storage panel: its total reads / 2,000, with the warning under it once full; no Energy.
	for unit in get_nodes_in_group("units"): unit.set_selected(false)
	game.selected_building = keep
	hud._process(0)
	var full: Control = hud.storage_panel.get_node("Storage/Full")
	var value: String = hud.storage_panel.get_node("Storage/Head/Value").text
	if not check(hud.storage_panel.visible and value == "2,000 / 2,000","The Keep's storage should read 2,000 / 2,000: '%s'" % value): return false
	if not check(full.visible and not hud.storage_panel.has_node("Storage/Ceiling"),"A full Keep shows the warning under its bar"): return false
	if not check(not hud.storage_panel.get_node("Storage/Legend/Energy").visible,"A Keep's storage shouldn't list Energy"): return false
	keep.stockpile.set_amount(&"iron",400)
	hud._process(0)
	value = hud.storage_panel.get_node("Storage/Head/Value").text
	if not check(value == "1,500 / 2,000" and not full.visible,"With room the Keep reads 1,500 / 2,000 with no warning: '%s', warning %s" % [value,full.visible]): return false
	hud.update_crate_page()
	if not check(not hud.load_tiles.get_node("Energy").visible and hud.load_tiles.get_node("Iron").visible,"A Keep's crate page shouldn't offer an Energy crate"): return false
	maiden.queue_free()
	await process_frame
	# A Depot has no ceiling since 2026-12-01 (docs/ROUND3_CYBORG_ECONOMY.md): its panel shows Energy and no warning,
	# even with 1,400 of Iron, Wood and Coal.
	await open("res://scenes/maps/resource_skirmish.tscn")
	var depot = game.depot
	depot.iron = 1000; depot.wood = 300; depot.coal = 100
	if not check(depot.raw_ceiling() == 0 and not depot.raw_ceiling_reached(),"A Depot should have no ceiling"): return false
	game.selected_building = depot
	hud._process(0)
	if not check(not hud.storage_panel.get_node("Storage/Full").visible and hud.storage_panel.get_node("Storage/Legend/Energy").visible,"A Depot's storage panel should show Energy and no warning"): return false
	return true
func foresters_run() -> bool:
	await open("res://scenes/maps/arthurian_skirmish.tscn")
	var keep = game.get_node("Entities/Buildings/Keep")
	var near: float = KnightHousing.rules().farm_raid_shelter_distance
	# Idle, 15 m from the Keep: hit, she runs to it and shelters there, then stands idle once 5 s pass unhit.
	var maiden = spawn("forester_maiden",keep.global_position+Vector3(15,0,0))
	var foe = spawn("infantry",maiden.global_position+Vector3(4,0,0),"enemy")
	foe._attack_enabled = false
	maiden.provoked_by(foe)
	if not check(maiden.order == "flee","Hit while idle, the Forester should run: %s" % maiden.order): return false
	var sheltered := func(): return maiden.global_position.distance_to(keep.global_position) <= near+0.5
	step([maiden],10.0,sheltered)
	if not check(sheltered.call(),"The Forester should run to the Keep: %.1f m off, '%s'" % [maiden.global_position.distance_to(keep.global_position),maiden.state]): return false
	var calm := func(): return maiden.order == "idle"
	var waited := step([maiden],8.0,calm)
	if not check(calm.call() and maiden.order_queue.is_empty(),"After 5 s unhit she should stand idle: %s, '%s'" % [maiden.order,maiden.state]): return false
	print("Forester sheltered at the Keep, idle again after %.1f s more" % waited)
	# On her way to a mine: hit, she runs, then goes back to the mine.
	var mine: Node3D = null
	for node in get_nodes_in_group("mines"):
		if mine == null or node.global_position.distance_to(keep.global_position) < mine.global_position.distance_to(keep.global_position): mine = node
	maiden.command_gather(mine)
	step([maiden],1.0)
	if not check(maiden.order == "gather","The Forester should be off to the mine: %s, '%s'" % [maiden.order,maiden.state]): return false
	maiden.provoked_by(foe)
	if not check(maiden.order == "flee","Hit on her way to the mine, she should run: %s" % maiden.order): return false
	var back := func(): return maiden.order in ["gather","return"] and maiden.source == mine
	step([maiden],20.0,back)
	if not check(back.call(),"Once safe she should go back to the mine: %s, '%s'" % [maiden.order,maiden.state]): return false
	# On an attack order she stands and fights instead.
	maiden.command_attack(foe)
	maiden.provoked_by(foe)
	if not check(maiden.order == "attack","On an attack order the Forester should keep fighting: %s" % maiden.order): return false
	return true
func hounds() -> bool:
	await open("res://scenes/maps/resource_skirmish.tscn")
	var near: Vector3 = game.depot.global_position+Vector3(-20,0,0)
	var hound = spawn("warhound",near)
	var deforester = spawn("infantry",near+Vector3(-2,0,0),"enemy")
	deforester._attack_enabled = false
	step([hound],2.0)
	if not check(deforester.health == deforester.max_health,"An idle Warhound shouldn't bite a Deforester: %d / %d" % [deforester.health,deforester.max_health]): return false
	if not check(not hound.fires_at(deforester) and not hound.fires_at(game.depot),"A Warhound shouldn't fire at a Deforester or a building"): return false
	hound.command_attack(deforester)
	if not check(hound.order == "move","Ordered at a Deforester, a Warhound should run to it: %s" % hound.order): return false
	hound.command_move(hound.global_position)
	step([hound],0.5)
	var maiden = spawn("forester_maiden",hound.global_position+Vector3(2,0,0),"enemy")
	var bitten := func(): return not is_instance_valid(maiden) or maiden.health < maiden.max_health
	step([hound,maiden],3.0,bitten)
	if not check(bitten.call(),"An idle Warhound should bite an enemy Forester beside it: '%s'" % hound.state): return false
	return true
## A point near `from` with open ground `reach` cells round it on every side, for the Forest layer the Dragon walks.
func open_ground(from: Vector3, reach: int) -> Vector3:
	var start: Vector2i = game.ground.get_tile_at_position(from)
	for ring in range(0,40):
		for dz in range(-ring,ring+1):
			for dx in range(-ring,ring+1):
				if maxi(absi(dx),absi(dz)) != ring: continue
				var centre: Vector2i = start+Vector2i(dx,dz)*2
				var clear := true
				for z in range(-reach,reach+1):
					for x in range(-reach,reach+1):
						if not game.ground.can_traverse(centre+Vector2i(x,z),MobilityRules.Layer.FOREST,"test_probe"): clear = false; break
					if not clear: break
				if clear: return game.ground.tile_to_world(centre)
	return Vector3.INF
func dragons() -> bool:
	await open("res://scenes/maps/resource_skirmish.tscn")
	var near := open_ground(game.depot.global_position+Vector3(-24,0,6),10)
	if not check(near != Vector3.INF,"No open ground for the Dragons"): return false
	var a = spawn("azure_dragon",near)
	var r: int = a.body_cells()
	if not check(r == 2,"A Dragon should keep 2 cells round it, not %d" % r): return false
	var here: Vector2i = game.ground.get_tile_at_position(a.global_position)
	var open_cells := 1
	for dz in range(-r,r+1):
		for dx in range(-r,r+1):
			if Vector2i(dx,dz) != Vector2i.ZERO and game.ground.can_traverse(here+Vector2i(dx,dz),a.mobility_layer(),"test_probe"): open_cells += 1
	step([a],1.0)
	var held := 0
	for dz in range(-r,r+1):
		for dx in range(-r,r+1):
			if a._is_ours(here+Vector2i(dx,dz)): held += 1
	if not check(open_cells >= 15 and held == open_cells,"A standing Dragon should hold the open cells round it: %d of %d" % [held,open_cells]): return false
	var b = spawn("azure_dragon",near+Vector3(1,0,0))
	if not check(b.global_position.distance_to(a.global_position) >= 2.9,"A second Dragon should stand clear of the first: %.1f m" % b.global_position.distance_to(a.global_position)): return false
	# Three sent to one point get goals spread apart.
	var c = spawn("azure_dragon",near+Vector3(0,0,8))
	for unit in get_nodes_in_group("units"): unit.set_selected(unit in [a,b,c])
	var point: Vector3 = near+Vector3(-14,0,0)
	var goals: Dictionary = game.spread_goals(point)
	if not check(goals.size() == 3,"Three Dragons should get three goals: %d" % goals.size()): return false
	for x in goals:
		for y in goals:
			if x != y and not check(goals[x].distance_to(goals[y]) >= 4.9,"Spread goals should be 5 m apart: %.1f" % goals[x].distance_to(goals[y])): return false
	# Two sent with a right-click end apart, both there.
	c.set_selected(false)
	game.issue_map_order(point,1.5,false)
	var arrived := func(): return a.order == "idle" and b.order == "idle" and not a.is_moving() and not b.is_moving()
	var took := step([a,b],20.0,arrived)
	if not check(arrived.call() and a.global_position.distance_to(b.global_position) >= 2.9 and a.global_position.distance_to(point) < 8.0 and b.global_position.distance_to(point) < 8.0,"Two Dragons should arrive apart: %.1f m apart, %.1f and %.1f m from the point, '%s' '%s'" % [a.global_position.distance_to(b.global_position),a.global_position.distance_to(point),b.global_position.distance_to(point),a.state,b.state]): return false
	print("Two Dragons arrived %.1f m apart in %.1f s" % [a.global_position.distance_to(b.global_position),took])
	# Hovering outlines the selection marker at its projected size.
	var overlay = hud.get_node("MapOverlay")
	var camera: Camera3D = root.get_viewport().get_camera_3d()
	camera.global_position = a.global_position+Vector3(0,24,24)
	camera.look_at(a.global_position)
	var widths: Array[float] = []
	for unit in [a,game.get_tree().get_nodes_in_group("units").filter(func(u): return u.unit_stats != null and u.unit_stats.unit_id == &"infantry")[0]]:
		var outline: PackedVector2Array = overlay.marker_outline(unit,camera)
		if not check(outline.size() == overlay.OUTLINE_POINTS+1,"%s should have a marker outline" % unit.name): return false
		var marker: MeshInstance3D = unit.get_node("Visuals/TeamMarker")
		var half: Vector2 = marker.get_instance_shader_parameter(&"half_size")
		var corners := Rect2(camera.unproject_position(marker.global_transform*Vector3(-half.x,0,-half.y)),Vector2.ZERO)
		for corner in [Vector3(half.x,0,-half.y),Vector3(-half.x,0,half.y),Vector3(half.x,0,half.y)]: corners = corners.expand(camera.unproject_position(marker.global_transform*corner))
		var drawn := Rect2(outline[0],Vector2.ZERO)
		for p in outline: drawn = drawn.expand(p)
		# A rounded shape inside its marker's square: as wide as the square, or about 0.7 of it seen corner on.
		if not check(corners.grow(1.0).encloses(drawn) and drawn.size.x >= corners.size.x*0.65,"%s's outline should span its marker: %s within %s" % [unit.name,drawn,corners]): return false
		widths.append(drawn.size.x/half.x)
	# Both outlines are drawn to the same scale as their markers: the Dragon's is not a box round its range.
	if not check(absf(widths[0]/widths[1]-1.0) < 0.25,"Outlines should scale with their markers: %s" % [widths]): return false
	return true

## A group of 16 sent to one point settles (more than fit within 1.5 m of it, which is all a unit going to the point
## itself would accept), each on its own cell, and stays put; a unit whose goal another unit holds stops
## beside it rather than circling.
func groups_settle() -> bool:
	await open("res://scenes/maps/resource_skirmish.tscn")
	var near := open_ground(game.depot.global_position+Vector3(-24,0,6),12)
	if not check(near != Vector3.INF,"No open ground for the group"): return false
	var group: Array = []
	for i in range(16): group.append(spawn("infantry",near+Vector3(-16+(i%4)*2,0,-3+(i/4)*2)))
	for unit in get_nodes_in_group("units"): unit.set_selected(unit in group)
	var point: Vector3 = near+Vector3(8,0,0)
	var goals: Dictionary = game.spread_goals(point)
	if not check(goals.size() == 16,"Sixteen units should get sixteen goals: %d" % goals.size()): return false
	var cells := {}
	for unit in goals:
		var cell: Vector2i = game.ground.get_tile_at_position(goals[unit])
		for other in cells:
			if not check(maxi(absi(cell.x-other.x),absi(cell.y-other.y)) >= 2,"Goals should keep a free cell between them: %s and %s" % [cell,other]): return false
		cells[cell] = true
		if not check(goals[unit].distance_to(point) < 6.0,"Goals should stay near the point: %.1f m" % goals[unit].distance_to(point)): return false
	# Sent by right-click, they arrive, go idle and stay put.
	game.issue_map_order(point,1.5,false)
	var settled := func(): return group.all(func(u): return u.order == "idle" and not u.is_moving())
	var took := step(group,30.0,settled)
	if not check(settled.call(),"The group should settle: %s" % [group.map(func(u): return "%s %s" % [u.order,u.state])]): return false
	var spots: Array = group.map(func(u): return u.global_position)
	step(group,3.0)
	for i in range(group.size()):
		if not check(group[i].global_position.distance_to(spots[i]) < 0.05 and group[i].order == "idle","A settled unit should stay put: moved %.2f m, '%s'" % [group[i].global_position.distance_to(spots[i]),group[i].order]): return false
	print("Sixteen Infantry settled in %.1f s, each on its own cell" % took)
	# A unit whose goal another unit holds stops on the nearest open cell and goes idle.
	for unit in get_nodes_in_group("units"): unit.set_selected(false)
	var blocker = group[0]
	var late = spawn("infantry",near+Vector3(-10,0,6))
	late.command_move(blocker.global_position)
	var stopped := func(): return late.order == "idle" and not late.is_moving()
	step([late],20.0,stopped)
	if not check(stopped.call() and late.global_position.distance_to(blocker.global_position) < 2.5,"A unit sent onto a held cell should stop beside it: '%s' '%s', %.1f m off" % [late.order,late.state,late.global_position.distance_to(blocker.global_position)]): return false
	return true
