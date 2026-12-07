extends "res://scripts/gameplay/resource_node.gd"
@export var rules: EngineeringRules
## Shared infrastructure: team does not restrict extraction, repair or explicit attack.
@export var team := "neutral"
## Seconds the pithead keeps winding after the last iron taken from it (docs/IRON_MINE_MODEL.md).
@export_range(0,10,0.1) var work_hold := 2.5
## Iron the site holds at the start, shared over its cells, in place of the usual iron_per_site_tile each
## (Round 3, Two Lakes' tiers: docs/ROUND3_CYBORG_ECONOMY.md). -1 keeps the usual amount.
@export_range(-1,100000) var site_reserve := -1
var health := 1000
var _work_left := 0.0
var _wreck: Node3D
var max_health: int:
	get: return rules.mine_health
var cells: Array[Vector2i] = []
## A mine built on a coal seam (docs/COAL_MINES.md) is the same building; it yields coal from the whole seam.
var on_coal := false
## What the player last saw of this mine (docs/FOG_OF_WAR.md, Shared mines). The fog of war says whether the player
## sees it now (`set_in_sight`). While it does, or on a map without fog, these follow the mine; in the fog they keep
## what it was as it went out of sight. The model, the map overlay and the HUD show these, not the live values.
var in_sight := true
var seen_remaining: int:
	get: return remaining if in_sight else _last_remaining
var seen_health: int:
	get: return health if in_sight else _last_health
var seen_working: bool:
	get: return working() if in_sight else _last_working
var _last_remaining := 0
var _last_health := 0
var _last_working := false
@onready var ground = get_tree().get_first_node_in_group("terrain_grid")
func _ready() -> void:
	resource_kind = &"iron"; resource_name = "Shared iron mine"
	health = max_health
	var center = ground.get_tile_at_position(global_position)
	var footprint: Vector2i = rules.mine_footprint
	var start: Vector2i = center-footprint/2 if center != null else Vector2i(-1,-1)
	# On a mine site the mine takes the whole site, whichever of its cells it was set down on.
	if center != null and ground.get_terrain(center) == ground.Terrain.MINE_SITE:
		var site: Rect2i = ground.mine_site_rect(center)
		start = site.position; footprint = site.size
	if not ground.ore_footprint_valid(start,footprint): push_error("Mine requires an empty iron-deposit footprint"); queue_free(); return
	global_position = ground.tile_to_world(start)+Vector3(footprint.x*0.5-0.5,0,footprint.y*0.5-0.5)
	for z in range(start.y,start.y+footprint.y):
		for x in range(start.x,start.x+footprint.x):
			var cell := Vector2i(x,z)
			cells.append(cell)
			ground.set_tile_feature(cell,"occupied_by",_key())
			ground.iron_mines[cell] = self
	# On a mine site the mine has its back to the mountain and looks out over the open ground.
	var facing: Vector2i = ground.mine_site_facing(start,footprint) if ground.get_terrain(start) == ground.Terrain.MINE_SITE else Vector2i.ZERO
	if facing != Vector2i.ZERO and has_node("Visuals"): $Visuals.rotation.y = atan2(facing.x,facing.y)
	on_coal = ground.get_terrain(start) == ground.Terrain.COAL
	if site_reserve >= 0 and not on_coal:
		for i in range(cells.size()): ground.set_iron_amount(cells[i],site_reserve/cells.size()+(1 if i < site_reserve%cells.size() else 0))
	if on_coal: resource_kind = &"coal"; resource_name = "Shared coal mine"
	add_to_group("mines"); add_to_group("selectable_buildings")
	# The ore rocks drawn on and around the footprint give way to the pithead.
	if ground.has_method("cover_ore"): ground.cover_ore(_key(),cells)
	amount = reserves()
	super._ready()
	var fog = get_tree().get_first_node_in_group("fog_of_war")
	if fog != null: fog.meet_mine(self)
func reserves() -> int:
	if on_coal: return ground.coal_field_remaining(ground.coal_field_at(cells[0]))
	var total := 0
	for cell in cells: total += ground.iron_amount(cell)
	return total
## An Iron Mine that is part of the map: no damage reaches it (EngineeringRules.permanent_iron_mines).
func permanent() -> bool:
	return not on_coal and rules != null and rules.permanent_iron_mines
func can_extract(_team: String) -> bool: return health > 0 and not is_queued_for_deletion()
func extract(requested: int, extracting_team := "") -> int:
	if not can_extract(extracting_team): return 0
	var taken := 0
	if on_coal: taken = ground.mine_coal(cells[0],maxi(0,requested))
	else:
		for cell in cells: taken += ground.extract_iron(cell,maxi(0,requested-taken))
	remaining = reserves()
	if taken > 0: _work_left = work_hold
	_update_model()
	update_label()
	return taken
func update_label() -> void:
	if permanent(): $Label.text = "SHARED MINE · %s %d" % [resource_kind,remaining]
	else: $Label.text = "SHARED MINE · %s %d · %d/%d HP" % [resource_kind,remaining,health,max_health]
func _process(delta: float) -> void:
	remaining = reserves(); update_label()
	_work_left = maxf(0.0,_work_left-delta)
	_update_model()
func set_in_sight(value: bool) -> void:
	if in_sight and not value:
		_last_remaining = remaining; _last_health = health; _last_working = working()
	in_sight = value
	_update_model()
## Being mined: iron taken within the last `work_hold` seconds, with some left.
func working() -> bool:
	return _work_left > 0.0 and remaining > 0
## The animated model (docs/IRON_MINE_MODEL.md) winds while Infantry mine it and goes dark once it is worked out, as
## the player last saw it.
func _update_model() -> void:
	var model := get_node_or_null("Visuals/Model")
	if model != null and model.has_method("show_state"): model.show_state(seen_working,seen_remaining <= 0)
## The model stays behind as a wreck that plays its death clip and removes itself.
func _leave_wreck() -> void:
	var model := get_node_or_null("Visuals/Model")
	if model == null or not model.has_method("has_death_clip") or not model.has_death_clip() or get_parent() == null: return
	model.reparent(get_parent())
	model.play_death()
	_wreck = model
## Destroyed out of the player's sight: its model stays as last seen, in `remembered_mines`, until the fog of war sees
## the spot again and removes it (docs/FOG_OF_WAR.md).
func _leave_memory() -> void:
	var model := get_node_or_null("Visuals/Model")
	if model == null or get_parent() == null: return
	model.reparent(get_parent())
	model.add_to_group("remembered_mines")
	model.set_meta(&"on_coal",on_coal)
	_wreck = model
func _key() -> String: return "mine_%s" % get_instance_id()
func take_damage(amount_: int) -> void:
	if permanent(): return
	health = maxi(0,health-maxi(0,amount_))
	if health <= 0:
		set_process(false)
		for group in get_groups(): remove_from_group(group)
		if in_sight: _leave_wreck()
		elif visible: _leave_memory()
		queue_free()
func _exit_tree() -> void:
	if not is_instance_valid(ground): return
	# The ore rocks come back once the wreck has sunk away.
	if ground.has_method("uncover_ore"):
		if is_instance_valid(_wreck) and _wreck.is_inside_tree(): _wreck.tree_exited.connect(ground.uncover_ore.bind(_key()),CONNECT_ONE_SHOT)
		else: ground.uncover_ore(_key())
	for cell in cells:
		if ground.iron_mines.get(cell) == self: ground.iron_mines.erase(cell)
		if ground.tiles[cell.y*500+cell.x].occupied_by == _key(): ground.set_tile_feature(cell,"occupied_by",null)
