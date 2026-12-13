extends SceneTree
## Verifies the redesigned Hearth-Wain levitating 6-unit transport platform:
## - Model loads with 6 deck slots, TeamPaint, and levitating hover clearance.
## - Boards up to 6 foot units visibly standing on deck; refuses a 7th and refuses armoured/giants.
## - Boarded Marines glide smoothly with the moving platform and fire moving shots at enemies in range.
## - Riders are shielded behind the dragon-armor walls and counted once in KnightHousing.
## - Disembark works on open ground anywhere; destruction throws riders out with crash damage & slow.

const TeamPaint := preload("res://scripts/components/team_paint.gd")
var game: Node3D

func _initialize() -> void:
	call_deferred("run")

func check(ok: bool, msg: String) -> bool:
	if not ok:
		push_error(msg)
		quit(1)
	return ok

func place(node: Node3D, point: Vector3) -> void:
	for cell in node._claimed.duplicate():
		node._release(cell)
	node._stop_route()
	node.grid_position = game.ground.nearest_actor_cell(game.ground.get_tile_at_position(point), node.mobility_layer(), node._owner_key())
	node.global_position = game.ground.tile_to_world(node.grid_position)
	node._claim(node.grid_position)

func spawn(scene_path: String, team: String, point: Vector3) -> Node3D:
	var unit: Node3D = load(scene_path).instantiate()
	unit.team = team
	game.get_node("Entities/Units").add_child(unit)
	unit.set_process(false)
	place(unit, point)
	return unit

func run() -> void:
	root.size = Vector2i(1280, 900)
	game = load("res://scenes/maps/arthurian_skirmish.tscn").instantiate()
	root.add_child(game)
	for _i in range(3):
		await process_frame
	game.set_process(false)
	game.get_node("Interface").set_process(false)
	for fog in get_nodes_in_group("fog_of_war"):
		fog.free()
	for grp in ["units", "depots", "production_buildings", "farms", "houses"]:
		for n in get_nodes_in_group(grp):
			n.set_process(false)

	var keep := game.get_node("Entities/Buildings/Keep") as Node3D
	var origin: Vector3 = keep.global_position + Vector3(14.0, 0.0, 10.0)

	# 1. Spawn levitating Hearth-Wain platform and verify model + slots + TeamPaint.
	var wain := spawn("res://scenes/gameplay/hearth_wain.tscn", "player", origin)
	var model := wain.get_node("Visuals/Model")
	if not check(model != null and model.has_method("slot_world_position") and model.slot_count() == 6,
		"HearthWain model should expose 6 deck slots"): return
	if not check(TeamPaint.apply(model, "player") >= 1, "HearthWain model should accept TeamPaint"): return
	var hull := model.find_child("hull", true, false) as Node3D
	if not check(hull != null and hull.position.y > 0.45, "HearthWain hull should levitate above ground"): return

	# 2. Board 6 Round Table Marines visibly onto the open deck; refuse 7th and refuse Tank.
	var marines: Array[Node3D] = []
	for i in range(7):
		var m := spawn("res://scenes/gameplay/round_table_marine.tscn", "player", origin + Vector3(-2.5 + float(i % 4) * 1.4, 0.0, 2.5 + float(i / 4) * 1.5))
		marines.append(m)
	var housing_before := KnightHousing.used(self, "player")
	for i in range(6):
		if not check(wain.take_passenger(marines[i]), "Marine %d should board platform" % i): return
	if not check(wain.passengers.size() == 6 and wain.free_slots() == 0, "Platform should hold 6 riders"): return
	if not check(not wain.take_passenger(marines[6]), "7th Marine should be refused when full"): return
	if not check(wain.board_refusal().contains("full"), "Full platform should explain capacity refusal"): return
	var dragon := spawn("res://scenes/gameplay/azure_dragon.tscn", "player", origin + Vector3(4.0, 0.0, 4.0))
	if not check(not TroopCars.refusal(dragon, wain).is_empty(), "Giant Azure Dragon should not board platform"): return
	if not check(KnightHousing.used(self, "player") == housing_before + KnightHousing.cost(&"azure_dragon"),
		"Boarded Marines should remain counted once in KnightHousing"): return
	dragon.queue_free()

	# Verify all 6 Marines stand visibly on the elevated open deck (Y > 1.0) at distinct slot positions.
	for i in range(6):
		var m := marines[i]
		if not check(m.is_inside_tree() and m.boarded_transport == wain and m.global_position.y > 1.0,
			"Marine %d should stand visibly on elevated deck (y=%.2f)" % [i, m.global_position.y]): return

	# 3. Moving Shot test: glide the platform past an enemy Tank while all 6 Marines fire moving shots!
	var enemy := spawn("res://scenes/gameplay/tank.tscn", "enemy", origin + Vector3(8.0, 0.0, -10.0))
	var enemy_hp_before: int = enemy.health
	if not check(not enemy._may_hit(marines[0]), "Enemy should not directly target Marines shielded behind dragon-armor walls"): return
	var dest: Vector3 = origin + Vector3(14.0, 0.0, 0.0)
	wain.command_move(dest)
	var start_pos: Vector3 = wain.global_position
	var actors: Array = [wain] + marines
	var elapsed := 0.0
	while elapsed < 3.0:
		for a in actors:
			a._process(1.0 / 30.0)
		elapsed += 1.0 / 30.0
	var moved := start_pos.distance_to(wain.global_position)
	if not check(moved > 5.0, "Levitating platform should move smoothly while carrying 6 units (moved %.2f m)" % moved): return
	if not check(enemy.health < enemy_hp_before,
		"Boarded Marines should perform moving shots and damage enemy while gliding (hp %d -> %d)" % [enemy_hp_before, enemy.health]): return
	for i in range(6):
		var err := marines[i].global_position.distance_to(model.slot_world_position(i))
		if not check(err < 0.25, "Marine %d should stay synced to deck slot %d (err=%.3f)" % [i, i, err]): return

	# 4. Disembark anywhere on open ground.
	var got_off: int = wain.disembark()
	if not check(got_off == 6 and wain.passengers.is_empty(), "Disembark should release all 6 riders on open ground"): return
	for i in range(6):
		if not check(marines[i].boarded_transport == null and marines[i].global_position.y < 0.35,
			"Disembarked Marine %d should stand back on terrain" % i): return

	# 4b. Crates aboard stand on the deck, as riders do (play-test of 2026-12-10): one shown for each, in its band colour.
	if not check(model.crates_shown() == 0, "An empty hold should show no crates on deck"): return
	for kind in [&"food", &"iron"]:
		wain.stockpile.deposit(kind, 25)
		wain.crates.append({kind = kind, amount = 25})
	wain._process(1.0 / 30.0)
	if not check(model.crates_shown() == 2, "2 crates aboard should show 2 crates on deck (%d)" % model.crates_shown()): return
	var deck_crate := model.find_child("Crate_1", true, false) as Node3D
	if not check(deck_crate.global_position.y > 1.0 and deck_crate.global_position.distance_to(wain.global_position) < 3.0, "A deck crate should stand on the deck"): return
	wain.crates.clear()
	wain._process(1.0 / 30.0)
	if not check(model.crates_shown() == 0, "Unloaded, the deck should show no crates"): return

	# 5. Destruction throws boarded riders out with crash damage & slow.
	if not check(wain.take_passenger(marines[0]) and wain.take_passenger(marines[1]), "2 Marines should re-board"): return
	var hp0: int = marines[0].health
	wain.take_damage(999)
	if not check(wain.passengers.is_empty() and marines[0].boarded_transport == null and marines[0].health < hp0,
		"Destroyed platform should eject riders with crash damage"): return

	print("HEARTH_WAIN_TRANSPORT_TEST_PASSED")
	quit(0)
