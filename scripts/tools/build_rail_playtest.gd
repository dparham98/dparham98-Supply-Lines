extends SceneTree
## Writes scenes/maps/rail_playtest.tscn: Two Lakes (the compact track shape) for a hands-on rail playtest. The player has the
## West Depot plus two more Depots out in open ground, a lot of iron and energy in each, and a few lines of track already laid
## from the first Depot to its nearest mines, so there is track to extend, fork and run trains on. The enemy player is off.
##   Godot --headless --path . --script res://scripts/tools/build_rail_playtest.gd
const BASE := "res://scenes/maps/lakes_skirmish.tscn"
const OUTPUT := "res://scenes/maps/rail_playtest.tscn"
const DEPOT := "res://scenes/gameplay/depot.tscn"
const TRAIN := "res://scenes/gameplay/train.tscn"
const PIECES := {"straight": "res://scenes/gameplay/track_straight.tscn", "curve": "res://scenes/gameplay/track_curve.tscn", "fork_left": "res://scenes/gameplay/track_fork_left.tscn", "fork_right": "res://scenes/gameplay/track_fork_right.tscn"}
const IRON := 20000
const ENERGY := 5000
func _initialize() -> void: call_deferred("run")
func fail(message: String) -> void:
	push_error(message)
	quit(1)
## A free 10 x 10 spot for a Depot near `target` (world), searched in rings, or null.
func depot_spot(game: Node3D, rails: Node, target: Vector3):
	for radius in range(0,40,2):
		for step in range(0,16):
			var point := target+Vector3(cos(step*TAU/16),0,sin(step*TAU/16))*radius
			var start: Vector2i = game.ground.clamped_tile_at(point)-Vector2i(5,5)
			var cells: Array[Vector2i] = []
			for y in range(-1,11):
				for x in range(-1,11): cells.append(start+Vector2i(x,y))
			if rails.ground_clear(cells): return game.ground.tile_to_world(start)+Vector3(4.5,0,4.5)
	return null
func run() -> void:
	var game: Node3D = load(BASE).instantiate()
	root.add_child(game)
	for frame in range(3): await process_frame
	var ai = game.get_node_or_null("EnemyPlayer")
	if ai != null: ai.set_process(false)
	var rails = game.get_node("RailNetwork")
	var home: Node3D = game.get_node("Entities/Buildings/Depot")
	home.stockpile.deposit(&"iron",IRON)
	var plans: Array = []
	var mines := game.get_tree().get_nodes_in_group("mines")
	mines.sort_custom(func(a,b): return a.global_position.distance_to(home.global_position) < b.global_position.distance_to(home.global_position))
	var laid_for: Dictionary = {}
	for mine in mines:
		if laid_for.size() >= 2: break
		if mine.get("on_coal") == true or mine.global_position.distance_to(home.global_position) < 40.0: continue
		if rails.suggest_route(home,mine) <= 0: rails._set_plan([]); continue
		var plan: Array = []
		for entry in rails.pending: plan.append({kind = entry.kind, transform = entry.transform})
		var laid: Array = rails.commit_plan(home)
		if laid.size() != plan.size(): fail("Could not lay the track to %s: %s" % [mine.name,game.message]); return
		laid_for[mine.name] = plan
		await process_frame
	if laid_for.is_empty(): fail("No mine could be linked"); return
	# The extra Depots go in last, on ground the track leaves free.
	var extra: Array = []
	for want in [Vector3(-120,0,-40),Vector3(-130,0,40)]:
		var at = depot_spot(game,rails,want)
		if at == null: fail("No open ground for a Depot near %s" % want); return
		var depot: Node3D = load(DEPOT).instantiate()
		depot.name = "Depot%d" % (extra.size()+2)
		game.get_node("Entities/Buildings").add_child(depot,true)
		depot.global_position = at
		extra.append(depot)
	await process_frame
	var stop: Dictionary = rails.spawn_stop(home)
	# Write what stands now: laying the second line may replace straights of the first by a fork.
	var standing: Array = rails.pieces.duplicate()
	var kinds := {}
	for piece in standing: kinds[piece.kind] = true
	var text := "[gd_scene format=3]\n[ext_resource type=\"PackedScene\" path=\"%s\" id=\"base\"]\n[ext_resource type=\"PackedScene\" path=\"%s\" id=\"depot\"]\n[ext_resource type=\"PackedScene\" path=\"%s\" id=\"train\"]\n[ext_resource type=\"Script\" path=\"res://scripts/tools/playtest_logger.gd\" id=\"logger\"]\n" % [BASE,DEPOT,TRAIN]
	for kind in kinds: text += "[ext_resource type=\"PackedScene\" path=\"%s\" id=\"%s\"]\n" % [PIECES[kind],kind]
	text += "\n[node name=\"RailPlaytest\" instance=ExtResource(\"base\")]\n"
	text += "editor_description = \"Built by scripts/tools/build_rail_playtest.gd: Two Lakes with three player Depots, %d iron and %d energy each, track laid to %s and a train.\"\n" % [IRON,ENERGY,", ".join(laid_for.keys())]
	text += "message = \"Rail playtest: three Depots, plenty of iron. Press B and pick track to lay more; the enemy player is off.\"\n"
	text += "[node name=\"PlaytestLogger\" type=\"Node\" parent=\".\"]\nscript = ExtResource(\"logger\")\n"
	text += "[node name=\"EnemyPlayer\" parent=\".\"]\nprocess_mode = 4\n"
	text += "[node name=\"Depot\" parent=\"Entities/Buildings\"]\ninitial_energy = %d\ninitial_iron = %d\ninitial_wood = 400\ninitial_coal = 400\nstorage_capacity_override = 100000\n" % [ENERGY,IRON]
	for depot in extra:
		text += "[node name=\"%s\" parent=\"Entities/Buildings\" instance=ExtResource(\"depot\")]\nposition = %s\ninitial_energy = %d\ninitial_iron = %d\ninitial_wood = 400\ninitial_coal = 400\nstorage_capacity_override = 100000\n" % [depot.name,var_to_str(depot.position),ENERGY,IRON]
	text += "[node name=\"Rails\" type=\"Node3D\" parent=\"Entities\" index=\"2\"]\n"
	var i := 0
	for piece in standing:
		text += "[node name=\"Track%d\" parent=\"Entities/Rails\" instance=ExtResource(\"%s\")]\ntransform = %s\nassigned_depot_path = NodePath(\"../../Buildings/Depot\")\n" % [i,piece.kind,var_to_str(piece.transform)]
		i += 1
	if not stop.is_empty(): text += "[node name=\"Train\" parent=\"Entities/Units\" instance=ExtResource(\"train\")]\nposition = %s\n" % var_to_str(stop.position)
	var file := FileAccess.open(OUTPUT,FileAccess.WRITE)
	file.store_string(text)
	file.close()
	print("Rail playtest written: %d track pieces to %s, extra Depots at %s" % [i,", ".join(laid_for.keys()),extra.map(func(d): return d.position)])
	print("RAIL_PLAYTEST_BUILT")
	quit()
