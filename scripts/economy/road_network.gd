class_name RoadNetwork
extends Node3D
## King's Roads (docs/KINGS_ROADS.md), the Knights' Build → Road (D). The player clicks where a road starts; the road
## then follows the cursor over open land with its Wood cost, and a click where it ends lays it, paid by a friendly
## Keep whose range covers either end, or reaches the road an end joins. Shift-click lays it and starts the next road
## from its end, so a road can be run on far past the Keep, bit by bit; Backspace takes back
## the start; Esc stops. A road is `rules.road_width` cells wide. The side's ground units go faster on it and their
## routes take it (TerrainGrid.lay_road, unit_agent.road_scale). Saved in scenes/gameplay/road_network.tscn and placed
## in every map; laid roads and the preview are copies of the saved `segment_scene`.
@export var rules: KnightsRules
@export var segment_scene: PackedScene
## The preview's tints: where the road can be laid, and where it can't.
@export var ghost_valid: Material
@export var ghost_refused: Material
const NONE := Vector2i(-1,-1)
## How far round a click a road may start or end, looking for open land: a click on a Keep finds the land beside it.
const SNAP_CELLS := 10
## Seconds between the preview's searches as the cursor moves.
const FOLLOW_SECONDS := 0.06
## The road being planned: where it starts (NONE before the first click), the ground under the cursor, the road to
## the open land there (its corners: see route()), its Wood cost and why it can't be laid ("" when it can).
var start := NONE
var cursor = null
var plan: Array[Vector2i] = []
var plan_cost := 0
var plan_refusal := ""
var _planned_to := NONE
var _follow_left := 0.0
## Every road laid: {team, line (its corners), cost, payer}.
var roads: Array[Dictionary] = []
## The road (its index in `roads`) that laid each road cell, and which roads join up: a road whose cells meet
## another's is part of the same network (union-find over road indices).
var _cell_road := {}
var _parent: Array[int] = []
@onready var game = get_parent()
@onready var ground = get_tree().get_first_node_in_group("terrain_grid")
func _ready() -> void: add_to_group("road_network")
# ---- a road's shape, cost and cells
## Metres between samples taken along a road.
const SAMPLE := 0.5
## How far ahead along the route a straight run is looked for, in route cells.
const RUN_REACH := 48
## The road from cell `a` to cell `b`: the corners of straight runs over open land, both ends included, or [] when
## there is no open path. The shortest open-land path on the grid (TerrainGrid.road_route) steps cell to cell, so it
## is pulled straight: from each corner, on to the farthest cell of the path that a straight run of the road's width
## reaches over open land.
func route(a: Vector2i, b: Vector2i) -> Array[Vector2i]:
	var path: Array[Vector2i] = ground.road_route(a,b)
	var corners: Array[Vector2i] = []
	if path.size() < 2: return corners
	corners.append(path[0])
	var at := 0
	while at < path.size()-1:
		# The farthest open run, found by halving between a run known open and one known blocked; a one-cell step
		# is always open, being part of the path.
		var open := at+1
		var far := mini(at+RUN_REACH,path.size()-1)
		if band_open(path[at],path[far]): open = far
		else:
			var blocked := far
			while blocked-open > 1:
				var mid := (open+blocked)/2
				if band_open(path[at],path[mid]): open = mid
				else: blocked = mid
		# A run going on in the same direction as the last (along a building's wall, where the road's sides are
		# not all open) lengthens it.
		var next := path[open]
		if corners.size() >= 2:
			var last := corners[-1]-corners[-2]
			var step := next-corners[-1]
			if last.x*step.y == last.y*step.x and last.x*step.x+last.y*step.y > 0:
				corners[-1] = next
				at = open
				continue
		corners.append(next)
		at = open
	return corners
## Whether a straight run of road from cell `a` to cell `b` lies on open land: its centre and both sides, a metre
## out, sampled every SAMPLE metres.
func band_open(a: Vector2i, b: Vector2i) -> bool:
	var run := Vector2(b-a)
	var length := run.length()
	if length < 1.5: return true
	var side := Vector2(-run.y,run.x)/length
	var steps := ceili(length/SAMPLE)
	for offset in [0.0,1.0,-1.0]:
		for i in range(steps+1):
			var at: Vector2 = Vector2(a)+run*float(i)/steps+side*offset
			if not ground.land_open(Vector2i(roundi(at.x),roundi(at.y))): return false
	return true
## The road's length in metres, corner to corner, leaving out the stretches over `team`'s road already there.
func new_length(line: Array[Vector2i], team: String) -> float:
	var metres := 0.0
	for i in range(1,line.size()):
		var run := Vector2(line[i]-line[i-1])
		var steps := maxi(1,ceili(run.length()/SAMPLE))
		var fresh := 0
		for s in range(steps):
			var at := Vector2(line[i-1])+run*(s+0.5)/steps
			if not ground.is_road(Vector2i(roundi(at.x),roundi(at.y)),team): fresh += 1
		metres += run.length()*fresh/steps
	return metres
## Wood for a road along `line`: `road_wood_per_metre` for each metre of new road.
func cost_of(line: Array[Vector2i], team: String) -> int:
	return ceili(new_length(line,team)*rules.road_wood_per_metre-0.001)
## The cells a road along `line` covers: open land whose centre is within half the road's width of a run.
func cells_of(line: Array[Vector2i]) -> Array[Vector2i]:
	var half := rules.road_width*0.5
	var reach := ceili(half)
	var seen := {}
	var cells: Array[Vector2i] = []
	for i in range(1,line.size()):
		var a := Vector2(line[i-1])
		var b := Vector2(line[i])
		var low := Vector2i(mini(line[i-1].x,line[i].x)-reach,mini(line[i-1].y,line[i].y)-reach)
		var high := Vector2i(maxi(line[i-1].x,line[i].x)+reach,maxi(line[i-1].y,line[i].y)+reach)
		for z in range(low.y,high.y+1):
			for x in range(low.x,high.x+1):
				var cell := Vector2i(x,z)
				if seen.has(cell) or Geometry2D.get_closest_point_to_segment(Vector2(cell),a,b).distance_to(Vector2(cell)) > half+0.001: continue
				seen[cell] = true
				if ground.land_open(cell): cells.append(cell)
	return cells
## The open-land cell nearest `point`, within SNAP_CELLS, or NONE.
func snap(point: Vector3) -> Vector2i:
	var cell: Vector2i = ground.clamped_tile_at(point)
	if ground.land_open(cell): return cell
	var best := NONE
	var gap := INF
	for z in range(-SNAP_CELLS,SNAP_CELLS+1):
		for x in range(-SNAP_CELLS,SNAP_CELLS+1):
			var d := Vector2(x,z).length()
			if d < gap and d <= SNAP_CELLS and ground.land_open(cell+Vector2i(x,z)):
				best = cell+Vector2i(x,z)
				gap = d
	return best
## Whether `team` has seen the land: a road starts and ends only where the side has looked.
func explored(team: String, cell: Vector2i) -> bool:
	var fog = game.fog_of_war() if game.has_method("fog_of_war") else null
	return fog == null or fog.explored_by(team,ground.tile_to_world(cell))
## The friendly Keeps that may pay for a road along `line`, nearest the start first: those whose range covers either
## end, or reaches any part of the road network an end stands on.
func covering_keeps(line: Array[Vector2i], team: String) -> Array[Node3D]:
	var keeps: Array[Node3D] = []
	if line.is_empty(): return keeps
	var a: Vector3 = ground.tile_to_world(line.front())
	var b: Vector3 = ground.tile_to_world(line.back())
	var networks := {}
	for end in [line.front(),line.back()]:
		if _cell_road.has(end) and roads[_cell_road[end]].team == team: networks[_root(_cell_road[end])] = true
	for keep in get_tree().get_nodes_in_group("keeps"):
		if not SupplySource.available(keep,team): continue
		if SupplySource.covers(keep,a,team) or SupplySource.covers(keep,b,team) or networks.keys().any(func(root): return _network_reaches(root,keep)):
			keeps.append(keep)
	keeps.sort_custom(func(p,q): return p.global_position.distance_squared_to(a) < q.global_position.distance_squared_to(a))
	return keeps
## Whether the Keep's range reaches any run of the network `root`.
func _network_reaches(root: int, keep: Node3D) -> bool:
	var centre := Vector2(keep.global_position.x,keep.global_position.z)
	var reach := SupplySource.radius(keep)
	for i in range(roads.size()):
		if _root(i) != root: continue
		var line: Array[Vector2i] = roads[i].line
		for j in range(1,line.size()):
			var p: Vector3 = ground.tile_to_world(line[j-1])
			var q: Vector3 = ground.tile_to_world(line[j])
			if Geometry2D.get_closest_point_to_segment(centre,Vector2(p.x,p.z),Vector2(q.x,q.z)).distance_to(centre) <= reach: return true
	return false
func _root(i: int) -> int:
	while _parent[i] != i:
		_parent[i] = _parent[_parent[i]]
		i = _parent[i]
	return i
## The Keep that pays for a road along `line`: the pinned one when given, else the nearest covering one holding the
## Wood. Null when none can.
func payer_for(line: Array[Vector2i], team: String, pinned = null) -> Node3D:
	var cost := cost_of(line,team)
	for keep in covering_keeps(line,team):
		if (pinned == null or keep == pinned) and keep.stockpile.amount(&"wood") >= cost: return keep
	return null
## Why a road along `line` can't be laid for `team`, or "" when it can.
func refusal(line: Array[Vector2i], team: String, pinned = null) -> String:
	if line.size() < 2: return "No open path there"
	if not explored(team,line.front()) or not explored(team,line.back()): return "Both ends must be land you have explored"
	var cost := cost_of(line,team)
	if cost <= 0: return "That is all road already"
	var keeps := covering_keeps(line,team)
	if keeps.is_empty(): return "A Keep's range must reach one end, or the road it joins"
	if pinned != null and not keeps.has(pinned): return "%s's range reaches neither end" % pinned.name
	if payer_for(line,team,pinned) == null: return "Needs %d Wood in a Keep in reach" % cost
	return ""
# ---- laying
## Lays `team`'s road along the centre line `line`, paid by `payer`. Returns the Wood paid, or -1 when it can't.
func lay(line: Array[Vector2i], team: String, payer: Node3D) -> int:
	if line.size() < 2 or not is_instance_valid(payer): return -1
	var cost := cost_of(line,team)
	if cost <= 0 or not payer.stockpile.spend({&"wood": cost}): return -1
	var cells := cells_of(line)
	var index := roads.size()
	_parent.append(index)
	# Joined to every road of the side whose cells it meets.
	for cell in cells:
		if _cell_road.has(cell) and roads[_cell_road[cell]].team == team: _parent[_root(_cell_road[cell])] = _root(index)
	for cell in ground.lay_road(cells,team,rules.road_path_weight): _cell_road[cell] = index
	for run in runs(line):
		var piece: Node3D = segment_scene.instantiate()
		$Laid.add_child(piece)
		piece.set_span(ground.tile_to_world(run[0]),ground.tile_to_world(run[1]))
		piece.set_team(team)
	roads.append({team = team, line = line.duplicate(), cost = cost, payer = payer})
	return cost
## Plans and lays a road from `from` to `to` (world points, snapped to open land) for `team` without the cursor: for
## tests and players other than the HUD. Returns the Wood paid, or -1 when it can't be laid.
func build(from: Vector3, to: Vector3, team: String, pinned = null) -> int:
	var a := snap(from)
	var b := snap(to)
	if a == NONE or b == NONE: return -1
	var line: Array[Vector2i] = route(a,b)
	if not refusal(line,team,pinned).is_empty(): return -1
	return lay(line,team,payer_for(line,team,pinned))
## The straight runs of a road, as [from cell, to cell] pairs.
static func runs(line: Array[Vector2i]) -> Array:
	var result := []
	for i in range(1,line.size()): result.append([line[i-1],line[i]])
	return result
# ---- the Road tool (skirmish.gd: game.placing_road)
## A click while laying road. The first click sets the start; the next lays the road to the click, when it can be
## laid, and with `go_on` (Shift) starts the next road from its end. Returns {text, laid}: what to tell the player,
## and whether a road went down.
func click(point: Vector3, go_on := false, team := "player", pinned = null) -> Dictionary:
	if start == NONE:
		var cell := snap(point)
		if cell == NONE: return {text = "No open land there for a road: click grass or desert.", laid = false}
		if not explored(team,cell): return {text = "A road starts only on land you have explored.", laid = false}
		start = cell
		_planned_to = NONE
		follow(point,team,pinned)
		return {text = "Road from here: move to where it ends and click. 1 Wood for each %s m, from a Keep covering either end." % metres_per_wood(rules), laid = false}
	follow(point,team,pinned,true)
	if not plan_refusal.is_empty(): return {text = plan_refusal+".", laid = false}
	var payer := payer_for(plan,team,pinned)
	var length := new_length(plan,team)
	var paid := lay(plan,team,payer)
	if paid < 0: return {text = "The road could not be laid.", laid = false}
	var end: Vector2i = plan.back()
	start = end if go_on else NONE
	plan = []
	_planned_to = NONE
	_show_plan()
	return {text = "Road laid: %d m for %d Wood from %s.%s" % [roundi(length),paid,payer.name," Click where the next one ends." if go_on else ""], laid = true}
## How many metres of road a Wood pays for, as the HUD writes it: "2", "2.5".
static func metres_per_wood(road_rules: KnightsRules) -> String:
	if road_rules.road_wood_per_metre <= 0.0: return "any"
	var metres := snappedf(1.0/road_rules.road_wood_per_metre,0.1)
	return str(roundi(metres)) if is_equal_approx(metres,roundf(metres)) else str(metres)
## Plans the road from the start to the open land at `point`, and shows it. The route is searched again only when
## the end cell changes (or with `now`); what can pay is checked every time.
func follow(point: Vector3, team := "player", pinned = null, now := false) -> void:
	if start == NONE: return
	var end := snap(point)
	if end != _planned_to or now:
		_planned_to = end
		# Not `[] if … else …`: that `[]` is untyped, and assigning it to the typed plan stops with a script error.
		if end == NONE: plan = []
		else: plan = route(start,end)
		_follow_left = FOLLOW_SECONDS
	plan_cost = cost_of(plan,team)
	plan_refusal = "No open land there" if end == NONE else refusal(plan,team,pinned)
	_show_plan()
## Takes back the start and the planned road.
func drop() -> void:
	start = NONE
	cursor = null
	plan = []
	plan_cost = 0
	plan_refusal = ""
	_planned_to = NONE
	_show_plan()
## The guide's line while laying road (docs/PLACEMENT_GUIDE.md).
func status(team := "player") -> String:
	if start == NONE: return "ROAD · click where it starts, on land you have explored"
	if plan.size() < 2: return "FROM HERE · %s" % ("move to where it ends" if plan_refusal.is_empty() else plan_refusal.to_upper())
	return "%d M · %d WOOD · %s" % [roundi(new_length(plan,team)),plan_cost,"CLICK LAYS IT" if plan_refusal.is_empty() else plan_refusal.to_upper()]
## The guide's step: 0 before the start, 1 while no road can be laid to the cursor, 2 when a click lays it.
func step() -> int:
	if start == NONE: return 0
	return 2 if plan.size() >= 2 and plan_refusal.is_empty() else 1
## The player's pinned payer (the Build page's Pin) when it is a Keep: then only it pays for roads. A pinned Depot or
## truck doesn't hold Wood for roads, so it is passed over.
func pinned_keep() -> Node3D:
	var hud = game.get_node_or_null("Interface")
	if hud == null or not hud.global_pinned or not is_instance_valid(hud.global_payer): return null
	return hud.global_payer if hud.global_payer.is_in_group("keeps") else null
func _process(delta: float) -> void:
	var active: bool = game.get("placing_road") == true
	if $Preview.visible != active: $Preview.visible = active
	if not active: return
	_follow_left -= delta
	if start != NONE and cursor != null and _follow_left <= 0.0:
		follow(cursor,"player",pinned_keep())
		_follow_left = FOLLOW_SECONDS
## Draws the planned road with copies of the saved segment, tinted; spare copies are kept hidden for the next plan.
func _show_plan() -> void:
	var pieces := runs(plan)
	var preview: Node3D = $Preview
	while preview.get_child_count() < pieces.size():
		var ghost: Node3D = segment_scene.instantiate()
		preview.add_child(ghost)
	var tint: Material = ghost_valid if plan_refusal.is_empty() else ghost_refused
	for i in range(preview.get_child_count()):
		var ghost: Node3D = preview.get_child(i)
		ghost.visible = i < pieces.size()
		if not ghost.visible: continue
		ghost.show_as_plan(tint)
		ghost.set_span(ground.tile_to_world(pieces[i][0]),ground.tile_to_world(pieces[i][1]))
