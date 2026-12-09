extends SceneTree
# Headless (docs/KINGS_ROADS.md): moving the Road tool's cursor from open land onto ground with no open land in snap
# range (a mountain or a lake) clears the planned road and says why. It used to stop with a script error ("Trying to
# assign an array of type Array to a variable of type Array[Vector2i]") and keep showing the last road. A click there
# lays nothing.
var game: Node3D
var roads: RoadNetwork
var ground: Node3D
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
## The open-land point nearest the player's start where a road can't start: no open land within snap range.
func off_land_near(origin: Vector2i) -> Vector2i:
	for radius in range(4,200,3):
		for x in range(-radius,radius+1,3):
			for z in [-radius,radius]:
				for cell in [origin+Vector2i(x,z),origin+Vector2i(z,x)]:
					if ground.is_tile_in_bounds(cell) and not ground.land_open(cell) and roads.snap(ground.tile_to_world(cell)) == RoadNetwork.NONE: return cell
	return RoadNetwork.NONE
## An open cell from which a road can be planned to some other open cell nearby, as [from, to].
func open_pair_near(origin: Vector2i) -> Array:
	for radius in range(2,60,2):
		for x in range(-radius,radius+1,2):
			for z in [-radius,radius]:
				var a: Vector2i = origin+Vector2i(x,z)
				if not ground.land_open(a): continue
				for step in [Vector2i(8,0),Vector2i(-8,0),Vector2i(0,8),Vector2i(0,-8)]:
					if ground.land_open(a+step) and roads.route(a,a+step).size() >= 2: return [a,a+step]
	return []
func run() -> void:
	game = load("res://scenes/maps/lakes_skirmish.tscn").instantiate()
	root.add_child(game)
	for frame in range(3): await process_frame
	roads = game.get_node("RoadNetwork")
	ground = game.ground
	game.set_process(false)
	game.get_node("Interface").set_process(false)
	roads.set_process(false)
	for name in ["EnemyPlayer","KnightsPlayer","PlayerAI"]:
		var ai = game.get_node_or_null(name)
		if ai != null: ai.set_process(false)
	for fog in get_nodes_in_group("fog_of_war"): fog.free()
	var home: Vector2i = ground.clamped_tile_at(game.get_node("Sites/PlayerStart").global_position)
	var off_land := off_land_near(home)
	if not check(off_land != RoadNetwork.NONE,"Two Lakes has ground with no open land in snap range"): return
	var pair := open_pair_near(off_land)
	if not check(not pair.is_empty(),"Open land to plan a road on lies near it"): return
	var off_point: Vector3 = ground.tile_to_world(off_land)
	# Start a road, plan it to open land, then move the cursor off the land.
	roads.click(ground.tile_to_world(pair[0]))
	if not check(roads.start == pair[0],"The first click starts the road"): return
	roads.follow(ground.tile_to_world(pair[1]),"player",null,true)
	if not check(roads.plan.size() >= 2,"A road is planned over open land"): return
	roads.follow(off_point,"player",null,true)
	if not check(roads.plan.is_empty(),"Off the land the planned road is cleared, not left showing (%d cells)" % roads.plan.size()): return
	if not check(roads.plan_refusal == "No open land there","Off the land the tool says why: %s" % roads.plan_refusal): return
	if not check(roads.step() == 1,"The guide waits for open land"): return
	# A click off the land lays nothing.
	var laid := roads.roads.size()
	var said: Dictionary = roads.click(off_point)
	if not check(not said.laid and roads.roads.size() == laid,"A click off the land lays no road"): return
	if not check(str(said.text).begins_with("No open land there"),"The click says why: %s" % said.text): return
	# Back on open land the road is planned again.
	roads.follow(ground.tile_to_world(pair[1]),"player",null,true)
	if not check(roads.plan.size() >= 2,"Back on open land the road is planned again"): return
	print("ROAD_PLAN_OFF_LAND_TEST_PASSED")
	quit()
