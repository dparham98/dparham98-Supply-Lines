extends Node3D
## Ghosts for armed spells and placements (docs/SPELL_PREVIEWS.md). While Mist, Slow, Stimulus, Lay mine, Launch
## balloon or Found Keep waits for a click, the ghost under the pointer shows where it lands and how far it reaches,
## from the same rules the order uses. It turns red, and `refusal` says why, where the click would be refused.
## Deploy and building plans have their own ghost (ConstructionPreview).
##
## Every ghost is saved in scenes/gameplay/spell_preview.tscn; this only places, sizes, shows and tints them.

## Armed command → the child that ghosts it.
const KINDS := {"mist": "Mist", "slow": "Slow", "stimulus": "Stimulus", "lay_mine": "Mine", "launch_balloon": "Balloon", "found_keep": "KeepSite"}
const DEFAULT_SPELLS: SpellRules = preload("res://assets/combat/spell_rules.tres")
const DEFAULT_MINES: MineRules = preload("res://assets/combat/mine_rules.tres")
## Height of a ghost over the ground, clear of the terrain's surface.
const LIFT := 0.1
## Laid over a ghost's area or footprint, and over its ring, where the click would be refused.
@export var refused_area: Material
@export var refused_rim: Material
## Launch balloon's ghost: about where its crates come down round the clicked point.
@export_range(0.5,20,0.5) var balloon_radius := 3.0
## Seconds between re-checking a ghost that hasn't moved to another cell (reserve, stock and fog change slowly).
@export_range(0.05,2,0.05) var recheck_seconds := 0.25
## The armed command shown, or "".
var kind := ""
## Why the click would be refused where the ghost is, or "" when it would go.
var refusal := ""
var game: Node
var _checked_cell = null
var _checked_kind := ""
var _check_wait := 0.0

func _ready() -> void:
	game = get_tree().get_first_node_in_group("skirmish")
	visible = false
	# Each part's own saved material, put back when it stops being refused.
	for ghost in get_children():
		for part in ghost.get_children():
			if part is MeshInstance3D: part.set_meta(&"own_material",part.get_surface_override_material(0))

func _process(delta: float) -> void:
	if game == null: return
	_check_wait -= delta
	var point = null
	# Over the HUD a click doesn't land on the map.
	if KINDS.has(game.pending_unit_command) and get_viewport().gui_get_hovered_control() == null:
		point = game.ground_at(get_viewport().get_mouse_position())
	show_for(game.pending_unit_command,point)

## Shows the ghost for `command` at `point`, hiding the rest; `point` null, or a command with no ghost, hides them
## all. Returns whether a ghost shows.
func show_for(command: String, point) -> bool:
	var ghost_name: String = KINDS.get(command,"")
	var showing: bool = not ghost_name.is_empty() and point is Vector3 and game != null
	if visible != showing: visible = showing
	for child in get_children():
		var want: bool = showing and child.name == ghost_name
		if child.visible != want: child.visible = want
	kind = command if showing else ""
	if not showing:
		refusal = ""
		_checked_kind = ""
		return false
	var ghost: Node3D = get_node(ghost_name)
	match command:
		"mist","slow","stimulus": _place_spell(ghost,command,point)
		"lay_mine": _place_mine(ghost,point)
		"launch_balloon": _place_ring(ghost,point,balloon_radius)
		"found_keep": _place_keep(ghost,point)
	# The checks walk the map, so they run when the ghost reaches another cell, or now and then.
	var cell = game.ground.get_tile_at_position(point)
	if command != _checked_kind or cell != _checked_cell or _check_wait <= 0.0:
		_checked_kind = command
		_checked_cell = cell
		_check_wait = recheck_seconds
		refusal = refusal_for(command,point)
	_tint(ghost,not refusal.is_empty())
	return true

## Why `command` clicked at `point` would be refused, or "". The same checks the order makes.
func refusal_for(command: String, point: Vector3) -> String:
	match command:
		"mist","slow","stimulus":
			var casters := _casters()
			if casters.is_empty(): return "Select a Grail Sentinel."
			for unit in casters:
				if unit.spell_blocker(command).is_empty(): return ""
			return casters[0].spell_blocker(command)
		"lay_mine":
			var layers := _selected().filter(func(u): return u.has_method("lay_mine_blocker"))
			if layers.is_empty(): return "Select a Derailer."
			var ready: Array = layers.filter(func(u): return u.lay_mine_blocker().is_empty())
			if ready.is_empty(): return layers[0].lay_mine_blocker()
			var cell = game.ground.get_tile_at_position(point)
			if cell == null or not game.ground.can_traverse(cell,ready[0].mobility_layer(),ready[0]._owner_key()): return "A mine goes on open ground the Derailer can reach."
			return ""
		"launch_balloon":
			var keep = _keep()
			return keep.balloon_refusal(point) if keep != null else "Select a Keep."
		"found_keep":
			var keep = _keep()
			return keep.pavilion_refusal(point) if keep != null else "Select a Keep."
	return ""

func _selected() -> Array:
	return get_tree().get_nodes_in_group("units").filter(func(u): return u.team == "player" and u.is_selected)
func _casters() -> Array:
	return _selected().filter(func(u): return u.get("can_heal") and u.get("spell_rules") != null and u.has_method("spell_blocker"))
func _keep():
	var keep = game.selected_building
	return keep if is_instance_valid(keep) and keep.is_in_group("keeps") and keep.team == "player" else null

func _place_ring(ghost: Node3D, point: Vector3, radius: float) -> void:
	ghost.global_position = Vector3(point.x,LIFT,point.z)
	for part in ["Area","Rim"]:
		var mesh: Node3D = ghost.get_node_or_null(part)
		if mesh != null: mesh.scale = Vector3(radius,1,radius)
func _place_spell(ghost: Node3D, command: String, point: Vector3) -> void:
	var casters := _casters()
	var rules: SpellRules = casters[0].spell_rules if not casters.is_empty() else DEFAULT_SPELLS
	var radius: float = {"mist": rules.mist_radius, "slow": rules.slow_radius, "stimulus": rules.stimulus_radius}[command]
	_place_ring(ghost,point,radius)
func _place_mine(ghost: Node3D, point: Vector3) -> void:
	var rules: MineRules = DEFAULT_MINES
	for unit in _selected():
		if unit.has_method("lay_mine_blocker") and unit.get("mine_rules") != null: rules = unit.mine_rules; break
	_place_ring(ghost,point,rules.trigger_radius)
## The Keep's footprint where the Sky-Pavilion would found it, snapped to cells as a plan is, with the new Keep's
## range round it.
func _place_keep(ghost: Node3D, point: Vector3) -> void:
	var network = game.get_node("DepotNetwork")
	var size: Vector2i = network.plan_spec(&"keep").size
	var start: Vector2i = network.footprint_start(point,size)
	ghost.global_position = game.ground.tile_to_world(start)+Vector3(size.x*0.5-0.5,LIFT,size.y*0.5-0.5)
	ghost.get_node("Footprint").scale = Vector3(size.x,1,size.y)
	var keep = _keep()
	var radius: float = keep.rules.construction_radius if keep != null and keep.get("rules") != null else 35.0
	ghost.get_node("Rim").scale = Vector3(radius,1,radius)
## Swaps the surface material rather than setting material_override, which makes Godot 4.7 log "Parameter material
## is null" for these meshes.
func _tint(ghost: Node3D, refused: bool) -> void:
	for part in ghost.get_children():
		if not part is MeshInstance3D or part.name == "Body": continue
		var want: Material = part.get_meta(&"own_material",null)
		if refused: want = refused_rim if part.mesh is TorusMesh else refused_area
		if part.get_surface_override_material(0) != want: part.set_surface_override_material(0,want)
