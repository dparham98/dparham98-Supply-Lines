extends SceneTree
# Headless, on Two Lakes: the marks play leaves on the ground (docs/GROUND_MARKS.md). Shells scorch it, treads and
# feet wear it and buildings pack it, only where the player can see at the time, in one texture over the map.
const SCORCH := 0
const WEAR := 1
const APRON := 2
var game: Node3D
var marks: Node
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
## Moves a unit `metres` east, a metre between each look the marks take.
func drive(unit: Node3D, metres: int) -> void:
	marks._mark_movers()
	for step in range(metres):
		unit.global_position += Vector3(1,0,0)
		marks._mark_movers()
func run() -> void:
	game = load("res://scenes/maps/lakes_skirmish.tscn").instantiate()
	root.add_child(game)
	for frame in range(3): await process_frame
	game.set_process(false)
	for node in get_nodes_in_group("units"): node.set_process(false)
	game.enemy_player().set_process(false)
	marks = game.get_node_or_null("Terrain/GroundMarks")
	if not check(marks != null,"Two Lakes should have its ground marks in the saved terrain scene"): return
	marks.set_process(false)
	# Terrain3D keeps no shader settings without a display, so what the shader is given is seen in the rendered check.
	if not check(marks.marks_texture() != null and marks.marks_texture().get_width() == 1000,"The marks should be kept at two pixels to the metre over the whole map"): return
	var fog: Node = game.fog_of_war()
	fog.update_now()
	var depot: Node3D = game.depot
	var home := depot.global_position
	var east: Vector3 = game.get_node("Sites/EnemyStart").global_position
	# Packed earth under the buildings the player can see, and not under the other side's.
	marks._mark_buildings()
	if not check(marks.mark_at(APRON,home) > 0.95 and marks.mark_at(APRON,home+Vector3(6.5,0,0)) > 0.3,"The Depot should stand on packed earth that reaches past its walls"): return
	if not check(marks.mark_at(APRON,home+Vector3(14,0,14)) == 0.0,"Open ground away from the Depot should not be packed"): return
	if not check(marks.mark_at(APRON,east) == 0.0,"The other side's start is out of sight and should show no packed earth"): return
	# A burst scorches the ground in sight, not out of it and not in the air.
	var spot := home+Vector3(12,0,12)
	marks.scorch(spot,1.2)
	if not check(marks.mark_at(SCORCH,spot) > 0.95 and marks.mark_at(SCORCH,spot+Vector3(4,0,0)) == 0.0,"A burst should scorch the ground under it and no further"): return
	marks.scorch(east+Vector3(12,0,12),1.2)
	if not check(marks.mark_at(SCORCH,east+Vector3(12,0,12)) == 0.0,"A burst out of the player's sight should leave no mark"): return
	marks.scorch(home+Vector3(-12,6,12),1.2)
	if not check(marks.mark_at(SCORCH,home+Vector3(-12,0,12)) == 0.0,"A burst high in the air should leave no mark"): return
	# A tank shell that lands leaves its mark.
	var shell: Node3D = load("res://scenes/gameplay/tank_shell.tscn").instantiate()
	if not check(shell.scorch_radius > 0.0,"The tank's shell should have a scorch radius"): return
	game.add_child(shell)
	var landing := home+Vector3(14,0,-2)
	shell.configure(landing+Vector3(-6,1.2,0),landing,"player")
	for frame in range(120):
		if not is_instance_valid(shell): break
		await process_frame
	if not check(not is_instance_valid(shell) and marks.mark_at(SCORCH,landing) > 0.5,"A tank shell should scorch the ground where it lands"): return
	# A tank wears two lines, one under each tread; infantry wear far less; nothing out of sight wears at all.
	var tank := actor("tank","player",home+Vector3(10,0,18))
	var start := tank.global_position
	for pass_index in range(4):
		tank.global_position = start
		drive(tank,4)
	var under_tread: float = marks.mark_at(WEAR,start+Vector3(2,0,marks.tread_offset))
	if not check(under_tread > 0.1 and marks.mark_at(WEAR,start+Vector3(2,0,-marks.tread_offset)) > 0.1,"A tank should wear the ground under both its treads (%.2f)" % under_tread): return
	if not check(marks.mark_at(WEAR,start+Vector3(2,0,4)) == 0.0,"A tank should wear only the ground it drives on"): return
	var soldier := actor("infantry","player",home+Vector3(10,0,26))
	var from := soldier.global_position
	for pass_index in range(4):
		soldier.global_position = from
		drive(soldier,4)
	var under_feet: float = marks.mark_at(WEAR,from+Vector3(2,0,0))
	if not check(under_feet < under_tread*0.5,"Infantry should wear the ground far less than a tank (%.2f against %.2f)" % [under_feet,under_tread]): return
	var raider := actor("tank","enemy",east+Vector3(10,0,18))
	fog.update_now()
	var far := raider.global_position
	drive(raider,4)
	if not check(marks.mark_at(WEAR,far+Vector3(2,0,marks.tread_offset)) == 0.0,"A tank out of the player's sight should leave no tracks"): return
	# Wear builds with use, to a limit below a building's packed earth.
	for pass_index in range(40):
		tank.global_position = start
		drive(tank,4)
	var worn: float = marks.mark_at(WEAR,start+Vector3(2,0,marks.tread_offset))
	if not check(worn > under_tread and worn <= marks.wear_limit+0.01,"Wear should build with use up to its limit (%.2f)" % worn): return
	print("GROUND_MARKS_TEST_PASSED")
	quit()
