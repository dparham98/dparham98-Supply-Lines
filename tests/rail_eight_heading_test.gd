extends SceneTree
# Headless, on Two Lakes: the 8-heading router prototype (docs/RAIL_GRID.md). With RailNetwork.eight_headings on, the
# router may also lay diagonal straights and 45-degree turns; every plan must still be layable and join head-on, and
# switching it off must give the four-heading plans back.
var game: Node3D
var rails: Node
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
func close(a: Vector3, b: Vector3, tol := 0.02) -> bool: return a.distance_to(b) <= tol
func plan_iron() -> int: return rails.plan_cost()
func joined_ok() -> String:
	# Every end of a planned piece meets another planned piece's end, except the two ends of the whole route.
	var ends: Array = []
	for entry in rails.pending:
		var p: Node3D = rails.probe(entry.kind)
		for i in range(p.end_count()):
			ends.append(entry.transform*(p.local_end(i).position as Vector3))
	var loose := 0
	for i in range(ends.size()):
		var met := false
		for j in range(ends.size()):
			if i != j and close(ends[i],ends[j]): met = true; break
		if not met: loose += 1
	return "" if loose <= 2 else "%d loose ends" % loose
func run() -> void:
	game = load("res://scenes/maps/lakes_skirmish.tscn").instantiate()
	root.add_child(game)
	for frame in range(3): await process_frame
	game.set_process(false)
	rails = game.get_node("RailNetwork")
	rails.set_process(false)
	var depot: Node3D = game.depot
	depot.set_process(false)
	depot.storage_capacity = 100000; depot.iron = 50000; depot.energy = 50000
	for unit in get_nodes_in_group("units"): unit.set_process(false)
	# Piece geometry.
	var diag: Node3D = rails.probe("diagonal")
	var step: float = diag._step()
	if not check(absf(diag.length()-step*sqrt(2.0)) < 0.001,"diagonal length %f" % diag.length()): return
	var d_end: Dictionary = diag.local_end(1)
	if not check(close(d_end.position,Vector3(0,0,step*sqrt(2.0)),0.001),"diagonal end %s" % d_end.position): return
	for kind in ["turn45_left","turn45_right"]:
		var p: Node3D = rails.probe(kind)
		var e: Dictionary = p.local_end(1)
		var sign := 1.0 if kind == "turn45_left" else -1.0
		if not check(absf(absf(e.position.x)-2.0*step) < 0.01 and absf(e.position.z-4.0*step) < 0.01,"%s should move (2,4) steps: %s" % [kind,e.position]): return
		var tan: Vector3 = (p.local_tangent(p.length()) as Vector3)
		if not check(absf(tan.dot(Vector3(sign,0,1).normalized())-1.0) < 0.001,"%s should leave at 45 degrees: %s" % [kind,tan]): return
		if not check(close(p.local_point(p.length()),e.position,0.001),"%s end mismatch" % kind): return
		if not check(absf(p.length()-11.09*1.25) < 0.01,"%s length %f" % [kind,p.length()]): return
	print("geometry ok")
	var mines := get_nodes_in_group("mines")
	mines.sort_custom(func(a,b): return a.global_position.distance_to(depot.global_position) < b.global_position.distance_to(depot.global_position))
	var four := {}
	var iron4 := 0
	for mine in mines:
		var n: int = rails.suggest_route(depot,mine)
		if n > 0: four[mine.name] = plan_iron(); iron4 += plan_iron()
		rails._set_plan([])
	rails.eight_headings = true
	var iron8 := 0
	var reached := 0
	var same_iron4 := 0
	var diag_count := 0
	for mine in mines:
		var n: int = rails.suggest_route(depot,mine)
		if n == 0:
			if not check(not four.has(mine.name),"%s was reachable with four headings but not eight" % mine.name): return
			rails._set_plan([]); continue
		reached += 1
		iron8 += plan_iron(); same_iron4 += int(four.get(mine.name,0))
		for entry in rails.pending: if entry.kind in ["diagonal","turn45_left","turn45_right"]: diag_count += 1
		var bad := joined_ok()
		if not check(bad == "","%s: %s" % [mine.name,bad]): return
		var unlayable: Array = rails.pending.filter(func(entry): return not rails.ground_clear(rails.cells_for(entry.kind,entry.transform)))
		if not check(unlayable.is_empty(),"%s: %d pieces are not layable" % [mine.name,unlayable.size()]): return
		var planned: int = rails.pending.size()
		var laid: Array = rails.commit_plan()
		if not check(laid.size() == planned,"%s: laid %d of %d: %s" % [mine.name,laid.size(),planned,game.message]): return
		for piece in laid:
			rails.unregister(piece,true)
			piece.queue_free()
		await process_frame
	if not check(reached == four.size(),"eight headings reached %d mines, four reached %d" % [reached,four.size()]): return
	print("mines reached %d; iron four %d eight %d (%.1f%%); 45-degree pieces %d" % [reached,same_iron4,iron8,100.0*(iron8-same_iron4)/maxf(1,same_iron4),diag_count])
	if not check(iron8 < same_iron4,"eight headings should cost less iron: %d vs %d" % [iron8,same_iron4]): return
	if not check(diag_count > 0,"no 45-degree pieces were used"): return
	rails.eight_headings = false
	var again := 0
	for mine in mines:
		var n: int = rails.suggest_route(depot,mine)
		if n > 0: again += plan_iron()
		rails._set_plan([])
	if not check(again == iron4,"back to four headings, iron should be %d, was %d" % [iron4,again]): return
	print("RAIL_EIGHT_HEADING_TEST_PASSED")
	quit(0)
