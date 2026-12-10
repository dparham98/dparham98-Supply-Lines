extends Node3D
## A replay's stand-in for one unit, building, construction site or prop (docs/REPLAYS.md). It is built from the real
## thing's own actor scene (`build`): the actor's Visuals (its Model slot, ground disc and team marker) are taken out
## before the actor enters the tree and the actor is freed unused, so no gameplay runs. Crates and piles, which choose
## their own look from what they hold, are built whole. A construction site shows its footprint grid, its fence and
## the building's model going up. The viewer (replay_viewer.gd) poses it every frame from the recorded rows.
## The properties below are the ones the fog of war and the models read from their actor.
const TeamPaint := preload("res://scripts/components/team_paint.gd")
const TeamColors := preload("res://scripts/units/team_colors.gd")
const Recorder := preload("res://scripts/replay/replay_recorder.gd")
const PLAN_SCENE := "res://scenes/gameplay/construction_plan.tscn"
## Seconds a death clip may take before its model is cleared away anyway.
const CORPSE_SECONDS := 15.0

var entity := -1
var kind: Dictionary = {}
var team := ""
var health := 1.0
var max_health := 1.0
var vision := 0.0
var cargo := 0
var cargo_kind: StringName = &""
var order := "idle"
var state := ""
var selected := false:
	set(value):
		selected = value
		if marker != null: marker.visible = value
var visuals: Node3D
var model: Node3D
var marker: GeometryInstance3D
## A crate or pile built whole.
var whole: Node3D
var _offset := Vector3.ZERO
var _from := Vector3.INF
var _from_yaw := 0.0
var _hatches := false
var _amount := -1.0
var _material := -1

## Builds the stand-in for `kind_` on `team_`'s side from its first `row`. `faction` is that side's, for a crate's
## shell.
func build(kind_: Dictionary, team_: String, faction: StringName, row: PackedFloat32Array) -> void:
	kind = kind_
	vision = kind.get("vision",0.0)
	var scene := load(kind.scene) as PackedScene
	if scene == null: return
	if kind.get("whole",false): _build_whole(scene,team_,faction,row)
	elif kind.role == "site": _build_site(scene)
	else: _build_visuals(scene)
	if not kind.get("whole",false):
		for group in kind.groups: add_to_group(group)
	set_team(team_)

func _build_visuals(scene: PackedScene) -> void:
	visuals = _take_visuals(scene.instantiate())
	if visuals == null: return
	_offset = visuals.position
	add_child(visuals)
	model = visuals.get_node_or_null("Model")
	marker = visuals.get_node_or_null("TeamMarker") as GeometryInstance3D
	if marker != null: marker.visible = selected

## The actor's Visuals, out of the actor, which is freed without ever entering the tree.
static func _take_visuals(actor: Node) -> Node3D:
	var found := actor.get_node_or_null("Visuals") as Node3D
	if found != null:
		actor.remove_child(found)
		_disown(found,actor)
	actor.free()
	return found

static func _disown(node: Node, actor: Node) -> void:
	if node.owner == actor: node.owner = null
	for child in node.get_children(): _disown(child,actor)

## A construction site: the plan scene's footprint grid, sized and shaded as the plan does it, its fence, and the
## building's model with its construction clip.
func _build_site(scene: PackedScene) -> void:
	visuals = _take_visuals(scene.instantiate())
	if visuals == null: return
	_offset = visuals.position
	add_child(visuals)
	var size: Vector2i = kind.get("size",Vector2i.ONE)
	var grid := visuals.get_node_or_null("Grid") as MeshInstance3D
	var middle := Vector3(size.x*0.5-0.5-size.x/2,0,size.y*0.5-0.5-size.y/2)
	if grid != null:
		grid.scale = Vector3(size.x,1,size.y)
		grid.position = middle+Vector3(0,0.2,0)
		if grid.mesh != null and grid.mesh.material is ShaderMaterial:
			grid.material_override = grid.mesh.material.duplicate()
			grid.material_override.set_shader_parameter("cells",Vector2(size))
	if kind.has("site"):
		var site := (load(kind.site) as PackedScene).instantiate()
		site.position = middle
		visuals.add_child(site)
	if kind.has("model"):
		var building := (load(kind.model) as PackedScene).instantiate()
		if building.has_method("show_construction"):
			building.name = "Model"
			building.position = middle
			visuals.add_child(building)
			model = building
		else: building.free()

func _build_whole(scene: PackedScene, team_: String, faction: StringName, row: PackedFloat32Array) -> void:
	whole = scene.instantiate()
	if whole.get("team") != null: whole.team = team_
	if whole.get("faction") != null: whole.faction = faction
	# A pile picks its model by its material as it enters the tree.
	var material := (int(row[6]) >> Recorder.KIND_SHIFT) & 7
	if material > 0: whole.material_kind = str(ResourceStockpile.KINDS[material-1])
	whole.amount = maxi(1,int(row[7])) if whole.is_in_group("material_piles") or whole.has_method("update_label") else int(row[7])
	visuals = whole.get_node_or_null("Visuals")
	if visuals != null: _offset = visuals.position
	add_child(whole)

func set_team(value: String) -> void:
	if value == team: return
	team = value
	if whole != null:
		if whole.get("team") != null: whole.team = value
		if whole.has_method("refresh"): whole.refresh()
		return
	if model != null: TeamPaint.apply(model,team)
	if marker != null: marker.set_instance_shader_parameter(&"team_color",TeamColors.of(team))

## Puts it where a row says, `at` being its Visuals' place in the world.
func place(at: Vector3, yaw: float) -> void:
	position = at-_offset
	if visuals != null and whole == null: visuals.rotation.y = yaw
	elif whole != null: rotation.y = yaw

## Poses it for this frame. `row` is the recorded state it is in (flags, health, extra); `delta` the game seconds
## since the last frame, 0 while paused.
func pose(row: PackedFloat32Array, delta: float) -> void:
	var flags := int(row[6])
	set_team(Recorder.TEAMS[clampi((flags >> Recorder.TEAM_SHIFT) & 3,0,2)])
	health = row[4]
	max_health = row[5]
	var material := (flags >> Recorder.KIND_SHIFT) & 7
	cargo = 1 if flags & Recorder.CARRYING else 0
	cargo_kind = ResourceStockpile.KINDS[material-1] if cargo > 0 and material > 0 else &""
	if visuals != null and whole == null: visuals.visible = not flags & Recorder.HIDDEN
	if whole != null: _show_contents(material,row[7])
	elif kind.role == "site":
		if model != null: model.show_construction(row[7])
	elif model != null and delta > 0.0: _animate(flags,row[7],delta)
	_from = global_position
	_from_yaw = visuals.rotation.y if visuals != null else 0.0

## Tells the model what this frame looked like, as the unit did: a vehicle its travel, hatches and load; a character
## its motion. A character recorded idle that moved runs.
func _animate(flags: int, extra: float, delta: float) -> void:
	var here := global_position
	var yaw: float = visuals.rotation.y
	var moved := _from != Vector3.INF and here.distance_to(_from) > 0.001
	if model.has_method("set_drive"):
		model.set_drive(here.distance_to(_from)/delta if moved else 0.0,angle_difference(_from_yaw,yaw) if moved else 0.0,delta)
		var hatches := bool(flags & Recorder.HATCHES)
		if hatches != _hatches:
			_hatches = hatches
			model.set_hatches(hatches)
		model.set_load(extra)
		return
	if not model.has_method("set_motion"): return
	var motion: StringName = Recorder.MOTIONS[clampi(flags & 7,0,Recorder.MOTIONS.size()-1)]
	var value := extra
	if motion == &"idle" and moved:
		motion = &"run"
		value = here.distance_to(_from)/delta
	model.set_motion(motion,value)

## A crate's or pile's material and amount, when they change.
func _show_contents(material: int, amount: float) -> void:
	if material == _material and amount == _amount: return
	_material = material
	_amount = amount
	var kind_name := str(ResourceStockpile.KINDS[material-1]) if material > 0 else ""
	if whole.has_method("refresh"):
		whole.material_kind = kind_name
		whole.amount = int(amount)
		whole.refresh()
	elif whole.has_method("update_label"):
		if kind_name != "": whole.material_kind = kind_name
		whole.remaining = int(amount)
		whole.update_label()

## A shot: a character plays its shot clip; a turret fires.
func shoot() -> void:
	if model == null: return
	if model.has_method("play_action"): model.play_action(&"shoot")
	elif model.has_method("fire"): model.fire()

## It died: a model with a death clip is left in `into` to play it out, then this stand-in goes.
func die(into: Node) -> void:
	if model != null and model.has_method("play_death") and (not model.has_method("has_death_clip") or model.has_death_clip()) and kind.role != "site":
		var keep := model.global_transform
		model.get_parent().remove_child(model)
		into.add_child(model)
		model.global_transform = keep
		model.play_death()
		var left := model
		get_tree().create_timer(CORPSE_SECONDS,false).timeout.connect(func() -> void: if is_instance_valid(left): left.queue_free())
		model = null
	queue_free()

## The world point a click picks it by, and how far round it counts, in metres.
func pick_point() -> Vector3:
	return global_position+Vector3.UP*1.2
func pick_radius() -> float:
	var size: Vector2i = kind.get("size",Vector2i.ZERO)
	if kind.role in ["building","site"]: return maxf(3.0,maxf(size.x,size.y)*0.6)
	return 1.4
