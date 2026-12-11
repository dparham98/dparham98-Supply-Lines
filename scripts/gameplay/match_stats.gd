extends Node
## Each side's numbers for the score screen (docs/END_SCREEN.md): what it made, built, lost and destroyed, what it
## collected and spent of each resource, and how its army, workers, buildings and stock went over the match. It
## starts with the match and stops when the skirmish has an outcome. A child of the end screen, so every skirmish
## that has the HUD keeps them.
##
## - Units and buildings are looked over four times a second. One that was there at the start is a starting unit;
##   one that turns up later was made (units) or built (buildings). One that leaves the tree with no health left was
##   lost by its side, and killed (units) or razed (buildings) by the other.
## - Resources are counted from what each side holds: its Depots' and Keeps' stock, its vehicles' and trains' loads,
##   its crates and what its workers carry. What that gains is collected and what it loses is spent, so goods moved
##   between a side's own stores count as neither. Stock lost with a destroyed store counts as spent.
const ReplayRecorder := preload("res://scripts/replay/replay_recorder.gd")
const TEAMS: Array[String] = ["player","enemy"]
const KINDS := ResourceStockpile.KINDS
const SAMPLE_SECONDS := 0.25
## How often the graphs take a point.
const GRAPH_SECONDS := 5.0

## The match is over: the numbers stop.
signal finished

var game: Node
## Seconds of game time since the match started; it stops with the outcome.
var time := 0.0
var running := false
var outcome := ""
## Team -> {made, lost, killed, built, buildings_lost, razed: {name: count}, collected, spent: {kind: amount},
## army_peak, workers_peak: int}.
var teams := {}
## One point every GRAPH_SECONDS, and one at the end: {t, player: {army, workers, buildings, stock, collected},
## enemy: {...}}.
var timeline: Array[Dictionary] = []
## Instance id -> {team, role, name, icon}, for everything seen.
var _known := {}
var _holdings := {}
var _sample_left := 0.0
var _graph_left := 0.0

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_PAUSABLE
	if game == null: game = get_tree().get_first_node_in_group("skirmish")
	for team in TEAMS: teams[team] = _empty_side()
	# After the map and MatchSetup have set the sides up: the first look takes what is there as the start.
	set_process(false)
	_begin.call_deferred()

func _empty_side() -> Dictionary:
	var side := {made = {}, lost = {}, killed = {}, built = {}, buildings_lost = {}, razed = {}, collected = {}, spent = {}, army_peak = 0, workers_peak = 0}
	for kind in KINDS:
		side.collected[kind] = 0
		side.spent[kind] = 0
	return side

func _begin() -> void:
	if game == null or not is_inside_tree(): return
	for team in TEAMS: _holdings[team] = holdings(team)
	_look(false)
	running = true
	set_process(true)
	_graph_point()

func _process(delta: float) -> void:
	if not running: return
	time += delta
	_sample_left -= delta
	_graph_left -= delta
	if _sample_left <= 0.0:
		_sample_left += SAMPLE_SECONDS
		sample()
	if _graph_left <= 0.0: _graph_point()
	var line := str(game.get("outcome")) if game != null else ""
	if line != "": finish(line)

## Looks over the sides now: new units and buildings, and what the resources did.
func sample() -> void:
	_look(true)
	for team in TEAMS:
		var now := holdings(team)
		var before: PackedInt32Array = _holdings[team]
		for i in range(KINDS.size()):
			var change := now[i]-before[i]
			if change > 0: teams[team].collected[KINDS[i]] += change
			elif change < 0: teams[team].spent[KINDS[i]] -= change
		_holdings[team] = now
	var counts := role_counts()
	for team in TEAMS:
		teams[team].army_peak = maxi(teams[team].army_peak,counts[team].get("army",0))
		teams[team].workers_peak = maxi(teams[team].workers_peak,counts[team].get("worker",0))

## Stops the numbers with the match's outcome line.
func finish(line: String) -> void:
	if not running: return
	sample()
	outcome = line
	running = false
	_graph_point()
	finished.emit()

func _look(made: bool) -> void:
	for group in ["units","selectable_buildings"]:
		for node in get_tree().get_nodes_in_group(group):
			var id := node.get_instance_id()
			if _known.has(id) or node.is_queued_for_deletion(): continue
			var team := str(node.get("team"))
			var role := ReplayRecorder.role_of(node)
			_known[id] = {team = team, role = role, name = name_of(node), icon = icon_of(node)}
			node.tree_exiting.connect(_on_leaving.bind(node),CONNECT_ONE_SHOT)
			if made and teams.has(team): _add(teams[team]["built" if role == "building" else "made"],_known[id].name)

func _on_leaving(node: Node) -> void:
	if not running: return
	var seen: Dictionary = _known.get(node.get_instance_id(),{})
	var health = node.get("health")
	if not (health is int or health is float) or health > 0: return
	# The side it is on now: a captured building is lost by its new owner.
	var team := str(node.get("team"))
	if not teams.has(team): team = seen.get("team","")
	if not teams.has(team): return
	var building: bool = seen.get("role","") == "building"
	var name_: String = seen.get("name",str(node.name))
	_add(teams[team]["buildings_lost" if building else "lost"],name_)
	var other := "enemy" if team == "player" else "player"
	_add(teams[other]["razed" if building else "killed"],name_)

static func _add(tally: Dictionary, key: String) -> void:
	tally[key] = int(tally.get(key,0))+1

## Each resource a side holds now, in ResourceStockpile.KINDS' order.
func holdings(team: String) -> PackedInt32Array:
	var held := PackedInt32Array()
	held.resize(KINDS.size())
	var counted := {}
	for group in ["depots","units","supply_crates"]:
		for node in get_tree().get_nodes_in_group(group):
			if str(node.get("team")) != team or counted.has(node.get_instance_id()) or node.is_queued_for_deletion(): continue
			counted[node.get_instance_id()] = true
			var pile = node.get("stockpile")
			if pile is ResourceStockpile:
				for i in range(KINDS.size()): held[i] += pile.amount(KINDS[i])
			if node.is_in_group("supply_crates"):
				var i := KINDS.find(node.resource_kind)
				if i >= 0: held[i] += int(node.amount)
			elif node.get("cargo") is int and int(node.cargo) > 0:
				var i := KINDS.find(node.get("cargo_kind"))
				if i >= 0: held[i] += int(node.cargo)
	return held

## Team -> role -> how many: workers, army, transport and building.
func role_counts() -> Dictionary:
	var counts := {}
	for team in TEAMS: counts[team] = {}
	for group in ["units","selectable_buildings"]:
		for node in get_tree().get_nodes_in_group(group):
			var team := str(node.get("team"))
			if not counts.has(team) or node.is_queued_for_deletion(): continue
			var role := ReplayRecorder.role_of(node)
			counts[team][role] = int(counts[team].get(role,0))+1
	return counts

func _graph_point() -> void:
	_graph_left = GRAPH_SECONDS
	var counts := role_counts()
	var point := {t = time}
	for team in TEAMS:
		var held := holdings(team) if is_inside_tree() else PackedInt32Array()
		var stock := 0
		for amount in held: stock += amount
		point[team] = {army = counts[team].get("army",0), workers = counts[team].get("worker",0), buildings = counts[team].get("building",0), stock = stock, collected = total(teams[team].collected)}
	timeline.append(point)

## The sum of a tally's values.
static func total(tally: Dictionary) -> int:
	var sum := 0
	for key in tally: sum += int(tally[key])
	return sum

func _hud() -> Node:
	var hud = game.get("hud") if game != null else null
	return hud if is_instance_valid(hud) and hud.has_method("icon_name") else null

## "Barracks", "Deforester": the HUD's name without a building's own name in front.
func name_of(node: Node) -> String:
	var hud := _hud()
	var text: String = hud.object_name(node) if hud != null and node is Node3D else str(node.name)
	return text.get_slice(" · ",text.get_slice_count(" · ")-1)

## The portrait's id (skirmish_hud.gd icon_name).
func icon_of(node: Node) -> String:
	var hud := _hud()
	return hud.icon_name(node) if hud != null else ""

## The portrait id of a unit or building seen under `name`, or "".
func icon_named(name_: String) -> String:
	for entry in _known.values():
		if entry.name == name_: return entry.icon
	return ""
