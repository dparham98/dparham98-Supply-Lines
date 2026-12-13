extends Node3D
## A queued build (docs/SITE_CONSTRUCTION.md). Its materials must reach the site as piles or crates
## inside the footprint; Infantry ordered to construct build them in at their work pace while one
## covering stockpile pays the energy tick by tick. Rails keep the Depot-paid instant rule.
## While pending there is no terrain claim, collision body or resource reservation.
var kind: StringName
var spec: Dictionary
var start := Vector2i.ZERO
## The pinned energy payer, or the one latched when construction starts.
var payer: Node3D
var pinned := false
## The side the plan is for (docs/ENEMY_AI.md): only its stockpiles pay and the building is theirs.
var team := "player"
var state := "Waiting for materials on site"
var finished := false
var elapsed := 0.0
## Materials built in so far, by kind, and energy charged so far.
var added := {}
var energy_paid := 0
## Whether the player was warned that builders stopped here for want of resources (docs/SHORTFALL_WARNINGS.md).
## Cleared when the build goes on, so each stall is told once.
var stall_told := false
## Set down part built by a Sky-Pavilion (docs/ROUND3_SKY_PAVILION.md), with the rest of its materials on the site.
var set_down := false
## The founding frame a Sky-Pavilion leaves on its site (docs/SKY_PAVILION_MODEL.md): the saved model stood there.
@export var set_down_scene: PackedScene
## How much of the build was already in the frame when it was set down. The building's own model starts from
## nothing there and goes up over the rest of the work, round the frame.
var set_down_from := 0.0
## How close a vehicle or worker must get to the plan's centre to use the site.
var dropoff_range := 3.0
## Rally points set while it is still being built (docs/RALLY_POINTS.md); the finished building takes them.
var rally_points: Array[Dictionary] = []
const Rally = preload("res://scripts/production/rally.gd")
const TeamPaint = preload("res://scripts/components/team_paint.gd")
## Whether the building it becomes trains units (plan_spec's makes_units).
func makes_units() -> bool:
	return spec.get("makes_units",false)
const TINT_WAITING := Color(1,0.72,0.12,0.65)
const TINT_READY := Color(0.35,0.95,0.5,0.7)
const TINT_BUILDING := Color(0.45,0.8,1,0.7)
## The fenced site model for each square footprint size (docs/CONSTRUCTION_SITE_MODEL.md). Sizes without one
## (rails) show only the grid.
@export var site_scenes: Dictionary[int, PackedScene] = {}
## The grid's opacity while a site model stands round it, so the fence carries the look.
@export_range(0,1,0.05) var grid_opacity_with_site := 0.5
@onready var network = get_tree().get_first_node_in_group("skirmish").get_node("DepotNetwork")
func _ready() -> void:
	add_to_group("construction_plans")
	var size: Vector2i = spec.size
	$Visuals/Grid.scale = Vector3(size.x,1,size.y)
	$Visuals/Grid.position = Vector3(size.x*0.5-0.5-size.x/2,0.2,size.y*0.5-0.5-size.y/2)
	$Visuals/Grid.material_override = $Visuals/Grid.mesh.material.duplicate()
	$Visuals/Grid.material_override.set_shader_parameter("cells",Vector2(size))
	$Label.position = $Visuals/Grid.position+Vector3(0,1.5,0)
	dropoff_range = maxi(size.x,size.y)*0.5+2.5
	_add_site_fence()
	_add_site_model()
	# A mine site clears the ore rocks on its footprint so the pithead can be seen going up.
	if (kind == &"iron_mine" or kind == &"coal_mine") and network.game.ground.has_method("cover_ore"): network.game.ground.cover_ore(_ore_key(),_footprint_cells())
	refresh_label()
func _exit_tree() -> void:
	if (kind == &"iron_mine" or kind == &"coal_mine") and is_instance_valid(network) and is_instance_valid(network.game.ground) and network.game.ground.has_method("uncover_ore"): network.game.ground.uncover_ore(_ore_key())
func _ore_key() -> String:
	return "mine_plan_%s" % get_instance_id()
func _footprint_cells() -> Array[Vector2i]:
	var size: Vector2i = spec.size
	var cells: Array[Vector2i] = []
	for z in range(start.y,start.y+size.y):
		for x in range(start.x,start.x+size.x): cells.append(Vector2i(x,z))
	return cells
func _process(delta: float) -> void:
	elapsed += delta
	if elapsed < 0.25: return
	elapsed = 0
	if kind == &"rail": complete_from_stock(); return
	refresh_state()
## Material kinds and amounts the whole build needs.
func materials() -> Dictionary:
	var result := {}
	if spec.get("iron",0) > 0: result[&"iron"] = spec.iron
	if spec.get("wood",0) > 0: result[&"wood"] = spec.wood
	if spec.get("coal",0) > 0: result[&"coal"] = spec.coal
	return result
func needed(material: StringName) -> int:
	return maxi(0,materials().get(material,0)-added.get(material,0))
func all_added() -> bool:
	for material in materials():
		if needed(material) > 0: return false
	return true
func next_material() -> StringName:
	for material in materials():
		if needed(material) > 0: return material
	return &""
func footprint() -> Rect2i:
	return Rect2i(start,spec.size)
func inside(point: Vector3) -> bool:
	var cell = network.game.ground.get_tile_at_position(point)
	return cell != null and footprint().has_point(cell)
## Piles and crates inside the footprint that still hold something.
func site_stores() -> Array[Node3D]:
	return network.stores_inside(footprint())
## A Knights plan (spec "keep_stock") inside the range of one of its side's Keeps builds from that Keep's stock,
## with nothing carried (docs/KNIGHTS_ECONOMY.md); inside a pitched Hearth-Wain's range, from the Wain's hold
## (docs/ROUND3_HEARTH_WAIN.md), a Keep first. Outside both its materials must be on the site. Cyborg plans always
## need theirs on the site.
func stock_keep() -> Node3D:
	if not spec.get("keep_stock",false): return null
	for source in SupplySource.candidates(get_tree(),global_position,team):
		if (source.is_in_group("keeps") or source.is_in_group("hearth_wains")) and network.source_covers_plan(source,self): return source
	return null
func on_site(material: StringName) -> int:
	var total := 0
	for node in site_stores():
		if node.resource_kind == material: total += node.remaining
	var keep := stock_keep()
	if keep != null: total += keep.stockpile.amount(material)
	return total
## Whether the piles on the site hold everything the build still needs.
func materials_covered() -> bool:
	for material in materials():
		if on_site(material) < needed(material): return false
	return true
## What is still worth delivering: needed beyond what already lies on the site.
func shortfall(material: StringName) -> int:
	return maxi(0,needed(material)-on_site(material))
## Adds materials to the site: into a pile of that kind inside the footprint, or a new pile on a
## free footprint cell. Takes only the shortfall; returns what it took.
func receive(material: StringName, amount: int) -> int:
	var accepted := mini(amount,shortfall(material))
	if accepted <= 0: return 0
	pile_up(material,accepted)
	refresh_label()
	return accepted
## Puts `amount` of `material` on the site: onto a pile of that kind inside the footprint, or a new pile on a free
## footprint cell, or at `at` (a Marker3D, whose facing it takes) when one is given.
func pile_up(material: StringName, amount: int, at: Node3D = null) -> void:
	for node in site_stores():
		if node.is_in_group("material_piles") and node.resource_kind == material:
			node.add(amount)
			return
	var pile = network.game.pile_scene.instantiate()
	pile.material_kind = str(material); pile.amount = amount
	pile.position = pile_point() if at == null else Vector3(at.global_position.x,global_position.y,at.global_position.z)
	if at != null: pile.rotation.y = at.global_rotation.y
	network.game.get_node("Entities/Resources").add_child(pile,true)
## The footprint cell nearest the centre without a pile on it, else the centre.
func pile_point() -> Vector3:
	var ground = network.game.ground
	var taken := {}
	for node in site_stores():
		var cell = ground.get_tile_at_position(node.global_position)
		if cell != null: taken[cell] = true
	var best: Vector3 = global_position
	var best_distance := INF
	for x in range(start.x,start.x+spec.size.x):
		for z in range(start.y,start.y+spec.size.y):
			var cell := Vector2i(x,z)
			if taken.has(cell): continue
			var point: Vector3 = ground.tile_to_world(cell)
			var d := point.distance_squared_to(global_position)
			if d < best_distance: best = point; best_distance = d
	return best
## Takes materials from the site's piles and crates; returns what it got.
func take(material: StringName, amount: int) -> int:
	var got := 0
	for node in site_stores():
		if got >= amount: break
		if node.resource_kind == material: got += node.extract(amount-got)
	var keep := stock_keep()
	if got < amount and keep != null: got += keep.stockpile.withdraw(material,amount-got)
	return got
## Primary labor resource spent tick-by-tick by the covering stockpile (Food for Knights, Energy for Cyborgs).
func labor_kind() -> StringName:
	return &"food" if spec.get("food",0) > 0 else &"energy"
func labor_cost() -> int:
	return int(spec.get("food",0)) if spec.get("food",0) > 0 else int(spec.get("energy",0))
## Energy (or Food) owed once `step` more materials are built in: the share that keeps pace with
## the materials, so the last step settles the whole cost.
func energy_due(step: int) -> int:
	var total := 0
	var done := 0
	for material in materials():
		total += materials()[material]
		done += added.get(material,0)
	var cost := labor_cost()
	if total == 0: return cost-energy_paid
	return maxi(0,ceili(cost*float(done+step)/total)-energy_paid)
## One construction tick by a worker: builds in up to `amount` materials from the site and charges
## the labor share. Returns "" on progress, else the reason it waited (also set as the state).
func work(_unit: Node3D, amount: int) -> String:
	if finished: return "Built"
	if not network.plan_terrain_valid(start,spec.size,kind,self):
		state = "Waiting for footprint to clear"; refresh_label(); return state
	if not network.plan_spacing_ok(self):
		state = spacing_state(); refresh_label(); return state
	var material := next_material()
	var step := mini(amount,needed(material)) if not material.is_empty() else 0
	if step > 0 and on_site(material) < step:
		_warn_stall("%d more %s brought to the site" % [shortfall(material),material])
		state = "Waiting for %s on site" % material; refresh_label(); return state
	var due := energy_due(step)
	var source := energy_payer(due)
	var pay_kind := labor_kind()
	if due > 0 and source == null:
		_warn_stall(_labor_shortfall(due))
		state = "Waiting for %s from %s" % [str(pay_kind),payer.name if is_instance_valid(payer) else "a covering stockpile"]; refresh_label(); return state
	if due > 0:
		var paid: bool = source.spend_resources({pay_kind: due}) if pay_kind == &"food" else source.spend_local(due,0)
		if not paid:
			_warn_stall("%s couldn't pay %d %s" % [source.name,due,pay_kind])
			state = "Waiting for "+str(pay_kind); refresh_label(); return state
		energy_paid += due
	stall_told = false
	if step > 0:
		take(material,step)
		added[material] = added.get(material,0)+step
	state = "Constructing · %d%%" % progress_percent()
	refresh_label()
	if all_added() and energy_paid >= labor_cost(): finish()
	return ""
## Tells the player, once a stall, that this site's builders stopped for want of resources and what is missing
## (docs/SHORTFALL_WARNINGS.md): in the message line and as an alert in the feed, which jumps to the site.
func _warn_stall(missing: String) -> void:
	if stall_told or team != "player": return
	stall_told = true
	var game = get_tree().get_first_node_in_group("skirmish")
	if game == null: return
	var text := "%s site: builders stopped, needs %s." % [spec.title,missing]
	game.notify(text)
	if game.has_method("alert"): game.alert(text,global_position,"","short")
## What the site's labour (Energy, or Food for the Knights) is short of: from its latched payer, or the nearest
## stockpile covering it.
func _labor_shortfall(due: int) -> String:
	var pay_kind := labor_kind()
	var near: Node = payer if is_instance_valid(payer) else null
	var owed := due
	if near == null:
		var options := SupplySource.candidates(get_tree(),global_position,team)
		if not options.is_empty(): near = options[0]
		# A payer is latched only once it holds the whole labour still owed.
		owed = labor_cost()-energy_paid
	var short := Shortfall.payer_reason(near,{pay_kind: owed}) if near != null and network.source_covers_plan(near,self) else ""
	if not short.is_empty(): return short
	return "a %s whose range covers it, with %d %s" % ["Keep or Depot" if pay_kind == &"food" else "Depot",owed,pay_kind]
func progress_percent() -> int:
	return int(100.0*progress_fraction())
## Share of the build done, 0..1: materials built in and labor paid.
func progress_fraction() -> float:
	var total := labor_cost()
	var done := energy_paid
	for material in materials():
		total += materials()[material]; done += added.get(material,0)
	return 1.0 if total == 0 else float(done)/total
## How far up the building's model stands: the work done, or on a set-down site the work done since it was set down.
func shown_fraction() -> float:
	if not set_down: return progress_fraction()
	return clampf((progress_fraction()-set_down_from)/(1.0-set_down_from),0.0,1.0)
## A building model with a construction clip stands on the site and goes up with the work
## (docs/BARRACKS_MODEL.md). It is the building's own saved model scene; others show only the grid.
func _add_site_model() -> void:
	var scene: PackedScene = spec.get("model")
	if scene == null: return
	var model := scene.instantiate()
	if not model.has_method("show_construction"):
		model.free()
		return
	model.name = "Model"
	model.position = Vector3($Visuals/Grid.position.x,0,$Visuals/Grid.position.z)
	$Visuals.add_child(model)
## Makes this the site a Sky-Pavilion set down: `built` of the work is already in the founding frame, which stands
## where the pavilion lowered it (`placed`, its model's place and facing). The frame came by air, so there is no
## fence round it. Returns the frame, whose WoodPile and IronPile markers are where the loose materials rode.
func stand_set_down(built: float, placed: Transform3D) -> Node3D:
	set_down = true
	set_down_from = clampf(built,0.0,0.95)
	var fence := get_node_or_null("Visuals/Site")
	if fence != null: fence.free()
	# The frame's apron and the piles on it are ankle high: the grid lies under them, not over.
	$Visuals/Grid.position.y = 0.03
	if set_down_scene == null: return null
	var frame := set_down_scene.instantiate() as Node3D
	frame.name = "SetDown"
	$Visuals.add_child(frame)
	frame.global_transform = Transform3D(placed.basis.orthonormalized(),Vector3(placed.origin.x,global_position.y,placed.origin.z))
	TeamPaint.apply(frame,team)
	return frame
## The fence, lamps and site board round the footprint: the saved site scene for this footprint size.
func _add_site_fence() -> void:
	var size: Vector2i = spec.size
	if size.x != size.y or not site_scenes.has(size.x): return
	var site := site_scenes[size.x].instantiate()
	site.name = "Site"
	site.position = Vector3($Visuals/Grid.position.x,0,$Visuals/Grid.position.z)
	$Visuals.add_child(site)
## The site's state as the grid tint and lamps show it: waiting, ready or building.
func site_state() -> StringName:
	if state.begins_with("Constructing"): return &"building"
	if materials_covered(): return &"ready"
	return &"waiting"
## The stockpile paying energy: the pinned one, or the first covering one able to pay the whole
## remaining energy, latched so one payer sees the build through.
func energy_payer(due: int) -> Node3D:
	# A site that owes nothing still takes a covering payer: a finished Generator is assigned to it.
	var cost := labor_cost()
	if pinned or is_instance_valid(payer):
		return payer if network.plan_energy_source_valid(self,payer,due) else null
	for source in SupplySource.candidates(get_tree(),global_position,team):
		if network.plan_energy_source_valid(self,source,cost-energy_paid):
			payer = source
			return source
	return null
## Periodic state refresh while nobody is working on the site.
func refresh_state() -> void:
	if finished or state.begins_with("Constructing"): return
	var cost := labor_cost()
	var pay_kind := labor_kind()
	if not network.plan_terrain_valid(start,spec.size,kind,self): state = "Waiting for footprint to clear"
	elif not network.plan_spacing_ok(self): state = spacing_state()
	elif not materials_covered(): state = "Waiting for materials on site"
	elif cost > energy_paid and energy_payer(energy_due(0)) == null:
		state = "Waiting for %s · needs a %s whose range covers its centre, with %d %s" % [str(pay_kind),"Keep or Depot" if pay_kind == &"food" else "Depot",cost-energy_paid,"F" if pay_kind == &"food" else "E"]
	# The Knights' sites (any a Knights side plans) are built by workers; only the Cyborgs have Deforesters.
	else: state = "Materials on site · order %s to construct" % ("workers" if kind in [&"keep",&"chapterhouse",&"forge",&"dragon_yard"] or SupplySource.knights(get_tree(),team) else "Deforesters")
	refresh_label()
func finish() -> Node3D:
	var building = network.finish_plan(self)
	if building == null: return null
	finished = true
	remove_from_group("construction_plans")
	network.clear_site(self)
	_hand_over(building)
	if network.game.selected_building == self:
		network.game.selected_building = building if kind != &"rail" else null
		if kind in [&"depot",&"keep"]: network.select_depot(building)
	network.game.notify("%s built." % spec.title,team)
	queue_free()
	return building
## Control groups holding this plan hold the finished building instead (rail pieces leave the group), and the
## building takes the plan's rally points.
func _hand_over(building: Node3D) -> void:
	if not rally_points.is_empty() and Rally.takes(building): building.rally_points = rally_points.duplicate()
	var manager = get_node_or_null("/root/SelectionManager")
	if manager != null: manager.replace_member(self,building if kind != &"rail" else null)
## Instant completion paid in full from one covering stockpile: the rail rule, and the shortcut the
## tests and playtest tools use to stand buildings up. Buildings in play go through work().
func complete_from_stock() -> Node3D:
	if finished: return null
	if not network.plan_terrain_valid(start,spec.size,kind,self):
		state = "Waiting for footprint to clear"; refresh_label(); return null
	if not network.plan_spacing_ok(self):
		state = spacing_state(); refresh_label(); return null
	var source = network.plan_payer(self)
	if source == null:
		state = "Waiting for %s %s coverage / funds" % ["pinned" if pinned else "friendly",SupplySource.store_name(get_tree(),team)]
		refresh_label(); return null
	var building = network.complete_plan(self,source)
	if building != null:
		finished = true
		remove_from_group("construction_plans")
		network.clear_site(self)
		_hand_over(building)
		if network.game.selected_building == self:
			network.game.selected_building = building if kind != &"rail" else null
			if kind in [&"depot",&"keep"]: network.select_depot(building)
		network.game.notify("%s built from %s local stock." % [spec.title,source.name],team)
		queue_free()
	return building
## A Depot site now too close to a friendly Depot, for example one captured nearby: it waits, and can be cancelled.
func spacing_state() -> String:
	return "Blocked · a new %s must stand %s" % ["Keep" if kind == &"keep" else "Depot",network.spacing_reason(team)]
## Site line for labels and panels, for example "Iron on site 25/45 · built 0/45".
func site_text() -> String:
	var parts: PackedStringArray = []
	for material in materials():
		parts.append("%s on site %d/%d · built %d/%d" % [str(material).capitalize(),on_site(material),needed(material),added.get(material,0),materials()[material]])
	return " · ".join(parts) if not parts.is_empty() else "No materials needed"
func _cost_summary() -> String:
	var parts := PackedStringArray()
	if spec.get("energy",0) > 0: parts.append("%d E" % spec.energy)
	if spec.get("food",0) > 0: parts.append("%d F" % spec.food)
	if spec.get("wood",0) > 0: parts.append("%d W" % spec.wood)
	if spec.get("iron",0) > 0: parts.append("%d I" % spec.iron)
	if spec.get("coal",0) > 0: parts.append("%d C" % spec.coal)
	return " / ".join(parts) if not parts.is_empty() else "0 I"
func refresh_label() -> void:
	if kind == &"rail":
		$Label.text = "PLAN · %s · %d E / %d I\n%s" % [spec.title,spec.energy,spec.iron,state]
		return
	var cost_line := "%d E / %d I" % [spec.energy,spec.iron] if spec.get("food",0) == 0 and spec.get("wood",0) == 0 else _cost_summary()
	$Label.text = "%s · %s · %s\n%s\n%s" % ["SKY-PAVILION SITE" if set_down else "PLAN",spec.title,cost_line,site_text(),state]
	var model := get_node_or_null("Visuals/Model")
	if model != null: model.show_construction(shown_fraction())
	var shown := site_state()
	var tint := TINT_WAITING
	if shown == &"building": tint = TINT_BUILDING
	elif shown == &"ready": tint = TINT_READY
	var site := get_node_or_null("Visuals/Site")
	if site != null:
		site.show_state(shown)
		site.show_progress(progress_fraction())
	var grid_tint := tint
	if site != null: grid_tint.a *= grid_opacity_with_site
	$Visuals/Grid.material_override.set_shader_parameter("tint",grid_tint)
	$Label.modulate = Color(tint.r,tint.g,tint.b,1)
## Cancelling leaves the site's materials where they are (docs/SITE_CONSTRUCTION.md): the piles and crates on it stay,
## and what was already built in goes back onto the site as piles. The Energy or Food paid for the work is spent.
func cancel() -> void:
	if finished: return
	finished = true
	remove_from_group("construction_plans")
	if network.game.selected_building == self: network.game.selected_building = null
	if is_inside_tree():
		for material in added:
			if added[material] > 0: pile_up(material,added[material])
	added.clear()
	network.game.notify("Construction plan cancelled. Its materials stay on the site as piles.",team)
	queue_free()
