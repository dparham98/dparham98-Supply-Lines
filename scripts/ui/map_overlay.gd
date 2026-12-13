extends Control
# Map status overlay (docs/UI_PHASE_C.md): one screen-space pass draws health bars, production
# progress, status icons, capture rings, carried cargo, route lines, queue paths and delivery pop-ups above
# actors, replacing their always-on text labels at runtime. Hold Alt to show everything.
const Bounds = preload("res://scripts/units/selection_bounds.gd")
## Health bars on every unit and building, not only the damaged, selected and hovered: the Health bars preference
## (docs/SETTINGS.md, Gameplay), set by GameSettings.
var always_health := false
const Cursor = preload("res://scripts/ui/game_cursor.gd")
const TEAM_COLORS := preload("res://scripts/units/team_colors.gd").COLORS
const RESOURCE_COLORS := {&"energy": Color(0.818,0.771,0.652), &"iron": Color(0.604,0.655,0.678), &"wood": Color(0.435,0.682,0.353), &"coal": Color(0.788,0.541,0.29), &"food": Color(0.9,0.72,0.24)}
## Each resource's icon (docs/RESOURCE_ICONS.md), drawn in its colour: a bolt, an ingot, a log, a coal lump, a wheat ear.
const RESOURCE_ICONS := {
	&"energy": preload("res://assets/ui/icons/res_energy.svg"),
	&"iron": preload("res://assets/ui/icons/res_iron.svg"),
	&"wood": preload("res://assets/ui/icons/res_wood.svg"),
	&"coal": preload("res://assets/ui/icons/res_coal.svg"),
	&"food": preload("res://assets/ui/icons/res_food.svg"),
}
const AMBER := Color(0.941,0.698,0.29)
## Badges over a unit for what is on it now (docs/HUD_READOUTS.md): the method that says so, the icon and its colour.
## A Stimulus, Sundering Lances, a Slow, and Forest Camouflage while it hides the unit.
const STATUS_BADGES := [[&"stimulated","stimulus",Color(1,0.84,0.35)],[&"sundered","sunder",Color(0.941,0.698,0.29)],[&"slowed","slow",Color(0.5,0.68,1)],[&"camouflaged","camouflage",Color(0.45,0.85,0.72)]]
const BADGE_ICONS := {
	"stimulus": preload("res://assets/ui/icons/stimulus.svg"),
	"sunder": preload("res://assets/ui/icons/sunder.svg"),
	"slow": preload("res://assets/ui/icons/slow.svg"),
	"camouflage": preload("res://assets/ui/icons/camouflage.svg"),
}
## A badge's size, the step between badges and how far over the health bar their row's centre sits.
const BADGE_SIZE := 12.0
const BADGE_STEP := 17.0
const BADGE_RISE := 16.0
## The mark on a Sentinel's mana bar where a Stimulus can be cast.
const TICK := Color(0.96,0.94,0.83)
## The dashed path through a selected unit's queued orders.
const QUEUE_COLOR := Color(1,0.82,0.25,0.9)
const RALLY_COLOR := Color(0.55,0.9,0.5,0.95)
const Rally = preload("res://scripts/production/rally.gd")
const RED := Color(0.89,0.35,0.31)
const TRACK := Color(0.055,0.09,0.114,0.85)
const STORAGE_WARNING := 0.9
const POPUP_SECONDS := 1.5
const PING_SECONDS := 0.6
const HIGHLIGHT_SECONDS := 0.8
const ORDER_COLORS := {"move": Color(0.498,0.827,0.902), "attack": Color(0.89,0.35,0.31), "attack_move": Color(0.89,0.35,0.31), "gather": Color(0.435,0.682,0.353), "fell": Color(0.435,0.682,0.353), "return": Color(0.941,0.698,0.29), "repair": Color(0.941,0.698,0.29), "heal": Color(0.37,0.82,0.54), "capture": Color(0.91,0.96,0.98), "construct": Color(0.941,0.698,0.29), "load": Color(0.498,0.827,0.902), "unload": Color(0.941,0.698,0.29), "deploy": Color(0.941,0.698,0.29), "launch_balloon": Color(0.941,0.698,0.29), "lay_mine": Color(0.89,0.35,0.31)}
## Icon shown beside the pointer while a command or placement is armed.
const ARMED_ICONS := {"move": "move", "attack": "attack", "gather": "gather", "fell": "gather", "repair": "repair", "heal": "repair", "capture": "capture", "construct": "build", "load": "load", "unload": "unload", "deploy": "deploy", "build": "build", "pin": "depot", "train_line": "train", "launch_balloon": "deliver", "lay_mine": "attack"}
var _armed_icons := {}
## Groups whose authored text labels this overlay replaces. Placement ghosts and waypoints keep theirs.
const LABELLED_GROUPS := ["units","selectable_buildings","resources","material_piles","supply_crates","iron_deposits","construction_plans"]
const CRATE_COLOR := Color(0.56,0.4,0.22)
const LABEL_NAMES := ["Status","Cargo","Label","Progress"]
@export var bar_width := 34.0
@export var icons: Dictionary = {}
@onready var game = get_tree().get_first_node_in_group("skirmish")
@onready var card: PanelContainer = get_parent().get_node("HoverCard")
var hovered: Node3D
var popups: Array[Dictionary] = []
var pings: Array[Dictionary] = []
var _labels_hidden := {}
var _labels_prune_at := 2048
## Hover is found again when the pointer moves, and otherwise every this many frames (units move under it).
const HOVER_EVERY := 6
var _hover_mouse := Vector2.INF
## What the hover card held when it was last sized: it is sized again only when that changes.
var _card_key := ""
var _hover_frame := -HOVER_EVERY
## How far off the screen an actor may stand and still have its bars drawn, in pixels: its top may be on screen.
const SCREEN_MARGIN := 160.0
func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Cursor.use("pointer")
	icons.merge(BADGE_ICONS)
	if game != null:
		game.resources_delivered.connect(_on_delivered)
		game.order_given.connect(_on_order)
func show_all() -> bool:
	return InputMap.has_action("map_show_all") and Input.is_action_pressed("map_show_all")
func _process(_delta: float) -> void:
	if game == null: return
	hide_actor_labels()
	var mouse := get_viewport().get_mouse_position()
	# What was under the pointer may have been freed since (a unit killed, a plan built).
	if not is_instance_valid(hovered): hovered = null
	if get_viewport().gui_get_hovered_control() != null: hovered = null; _hover_mouse = Vector2.INF
	elif mouse != _hover_mouse or Engine.get_process_frames()-_hover_frame >= HOVER_EVERY or (hovered != null and not is_instance_valid(hovered)):
		hovered = hover_target(mouse)
		_hover_mouse = mouse
		_hover_frame = Engine.get_process_frames()
	Cursor.use(Cursor.kind_for(hovered,game))
	update_hover_card(mouse)
	var now := Time.get_ticks_msec()/1000.0
	popups = popups.filter(func(p): return now-p.time < POPUP_SECONDS and is_instance_valid(p.node) and shown(p.node))
	pings = pings.filter(func(p): return now-p.time < HIGHLIGHT_SECONDS)
	queue_redraw()
# Runtime only: saved scenes keep their labels visible in the editor.
func hide_actor_labels() -> void:
	for group in LABELLED_GROUPS:
		for node in get_tree().get_nodes_in_group(group):
			if _labels_hidden.has(node.get_instance_id()): continue
			for label in LABEL_NAMES:
				if node.has_node(label) and node.get_node(label) is Label3D: node.get_node(label).visible = false
			_labels_hidden[node.get_instance_id()] = true
	# Forget actors that are gone; clearing everything instead had every label hidden again each frame once a
	# battle passed a few hundred actors.
	if _labels_hidden.size() > _labels_prune_at:
		for id in _labels_hidden.keys():
			if not is_instance_id_valid(id): _labels_hidden.erase(id)
		_labels_prune_at = maxi(2048,_labels_hidden.size()*2)
func hover_target(screen: Vector2) -> Node3D:
	var camera := get_viewport().get_camera_3d()
	if camera == null: return null
	var best: Node3D
	var distance := INF
	for group in LABELLED_GROUPS:
		for node in get_tree().get_nodes_in_group(group):
			if not Bounds.near_pointer(node,camera,screen): continue
			var d: float = Bounds.hit_distance(node,camera,screen)
			if d < distance: distance = d; best = node
	# Crates are small and sit right beside Depots: a hit on one wins over the larger box behind it.
	for crate in get_tree().get_nodes_in_group("supply_crates"):
		if Bounds.near_pointer(crate,camera,screen) and Bounds.hit_distance(crate,camera,screen) < INF: return crate
	# Nothing else under the pointer: a Coal or Forest cell answers with what it still holds (docs/CURSORS.md).
	if best == null: return terrain_source_at(screen)
	return best
## The Coal or Forest cell under a screen point, as its harvest handle, or null.
func terrain_source_at(screen: Vector2) -> Node3D:
	var camera := get_viewport().get_camera_3d()
	if camera == null or game == null: return null
	var point = Plane(Vector3.UP,0).intersects_ray(camera.project_ray_origin(screen),camera.project_ray_normal(screen))
	var cell = game.ground.get_tile_at_position(point) if point != null else null
	if cell == null: return null
	match game.ground.get_terrain(cell):
		6: return game.ground.coal_source(cell)
		3: return game.ground.forest_source(cell)
	return null
func is_selected(node: Node) -> bool:
	return node.get("is_selected") == true or node == game.selected_building or game.selected_buildings.has(node)
func team_color(node: Node) -> Color:
	return TEAM_COLORS.get(str(node.get("team")),TEAM_COLORS["neutral"])
# What to draw for one actor; tests read this instead of pixels.
func status_for(node: Node3D) -> Dictionary:
	var entry := {node = node, health = -1.0, health_color = HEALTH, health_text = "", mana = -1.0, mana_tick = -1.0, progress = -1.0, icons = [], badges = [], capture = -1.0, carry = {}, storage = {}, crate = {}, pips = [], readout = {}}
	# Crates on the map always show their fill; vehicles show one pip per crate slot.
	if node.is_in_group("supply_crates"):
		entry.crate = {color = RESOURCE_COLORS.get(node.resource_kind,CRATE_COLOR), ratio = float(node.amount)/node.CAPACITY}
		return entry
	if node.get("crates") is Array and node.has_method("crate_slots") and (not node.crates.is_empty() or node == hovered or is_selected(node)):
		for i in range(node.crate_slots()): entry.pips.append(RESOURCE_COLORS.get(node.crates[i].kind,CRATE_COLOR) if i < node.crates.size() else Color.TRANSPARENT)
	var health = seen_health(node)
	var max_health = node.get("max_health")
	if health != null and max_health != null and max_health > 0:
		var damaged: bool = health < max_health
		if damaged or always_health or is_selected(node) or node == hovered or show_all(): entry.health = float(health)/max_health
		# Selected actors also show their health as a number beside the bar.
		if is_selected(node): entry.health_text = str(health)
	if node.is_in_group("depots"):
		if node.queue > 0: entry.progress = node.progress/node.current_seconds()
		if node.capture_progress > 0: entry.capture = node.capture_progress/node.rules.capture_seconds
	elif node.is_in_group("research_buildings"):
		if node.researching != null: entry.progress = node.fraction()
	elif node.is_in_group("production_buildings"):
		if node.queue > 0: entry.progress = node.fraction()
		if node.exit_blocked: entry.icons.append(["cancel",AMBER])
	if node.is_in_group("energy_generators") and not node.enabled: entry.icons.append(["pause",AMBER])
	if node.is_in_group("mines") and seen_remaining(node) <= 0: entry.icons.append(["mine",TEAM_COLORS["neutral"]])
	var stockpile = node.get("stockpile")
	if stockpile is ResourceStockpile and (node.is_in_group("depots") or node.get("deployed") == true) and stockpile.capacity > 0 and stockpile.total() >= stockpile.capacity*STORAGE_WARNING:
		entry.icons.append(["depot",AMBER])
	# A shared mine attacked in the fog shows nothing until it is seen.
	if game.recently_attacked(node) and node.get("in_sight") != false: entry.icons.append(["attack",RED])
	if node.is_in_group("units"): add_badges(node,entry)
	# An enemy unit shows its health only: not what it carries or its fuel (docs/SELECTION_INSPECT.md).
	if node.is_in_group("units") and node.get("team") != "player": return entry
	# A Grail Sentinel's mana, under its health, whenever it isn't full, or selected or hovered (docs/SENTINEL_MANA.md).
	if node.get("can_heal") == true and node.get("med_reserve_capacity") != null and node.med_reserve_capacity > 0:
		if node.med_reserve < node.med_reserve_capacity or is_selected(node) or node == hovered or show_all(): entry.mana = float(node.med_reserve)/node.med_reserve_capacity
		# A mark where a Stimulus can be cast (docs/HUD_READOUTS.md).
		if node.has_method("spell_cost"): entry.mana_tick = float(node.spell_cost("stimulus"))/node.med_reserve_capacity
	if stockpile is ResourceStockpile and (node.is_in_group("depots") or node.get("is_cargo_vehicle") == true) and (node == hovered or is_selected(node) or show_all()):
		entry.storage = {stockpile = stockpile}
	# Your Depots always show what they hold above them (docs/DEPOT_STOCK_PLATE.md).
	if stockpile is ResourceStockpile and node.is_in_group("depots") and node.get("team") == "player":
		entry.readout = {stockpile = stockpile, keep = node.is_in_group("keeps")}
	if node.get("can_gather") == true and node.get("cargo") != null and node.cargo > 0:
		entry.carry = {color = RESOURCE_COLORS.get(node.cargo_kind,Color.WHITE), ratio = float(node.cargo)/maxi(1,node.carry_capacity)}
	if node.get("out_of_fuel") == true: entry.icons.append(["refuel",RED])
	elif node.has_method("fuel_low") and node.fuel_low(): entry.icons.append(["refuel",AMBER])
	return entry
## A unit's badges, in STATUS_BADGES order, drawn in a row centred over its bars. Another side's unit shows them only while you can see it, and never its
## camouflage.
func add_badges(node: Node3D, entry: Dictionary) -> void:
	var own: bool = node.get("team") == "player"
	if not shown(node): return
	for badge in STATUS_BADGES:
		if badge[0] == &"camouflaged" and not own: continue
		if node.has_method(badge[0]) and node.call(badge[0]): entry.badges.append([badge[1],badge[2]])
const READOUT_KINDS: Array[StringName] = [&"energy",&"iron",&"wood",&"coal"]
## The readout's icon side and the gap from an icon to its amount.
const READOUT_ICON := 14.0
const READOUT_ICON_GAP := 3.0
## A Depot's or Keep's stock as one line above it: each resource's icon in its colour and the amount, on a dark plate
## (docs/RESOURCE_ICONS.md). A Keep holds no Energy, so its plate leaves it out, as its storage panel does.
func draw_readout(stockpile: ResourceStockpile, centre: Vector2, font: Font, keep := false) -> void:
	var size := 13
	var parts: Array = []
	var width := 0.0
	var kinds := READOUT_KINDS.duplicate()
	if keep and stockpile.amount(&"energy") <= 0: kinds.erase(&"energy")
	if stockpile.amount(&"food") > 0: kinds.append(&"food")
	for kind in kinds:
		var text := str(stockpile.amount(kind))
		var w := font.get_string_size(text,HORIZONTAL_ALIGNMENT_LEFT,-1,size).x
		parts.append([kind,text,w])
		width += READOUT_ICON+READOUT_ICON_GAP+w
	width += 8*(parts.size()-1)+12
	var plate := Rect2(centre.x-width/2,centre.y-18,width,20)
	draw_rect(plate,Color(0.05,0.055,0.047,0.9))
	draw_rect(plate,Color(0.7,0.58,0.38,0.9),false,1)
	var x := plate.position.x+6
	for part in parts:
		draw_texture_rect(RESOURCE_ICONS[part[0]],Rect2(x,plate.position.y+3,READOUT_ICON,READOUT_ICON),false,RESOURCE_COLORS[part[0]])
		x += READOUT_ICON+READOUT_ICON_GAP
		draw_string(font,Vector2(x,plate.position.y+15),part[1],HORIZONTAL_ALIGNMENT_LEFT,-1,size,Color(0.96,0.94,0.83))
		x += part[2]+8
## A shared mine shows its health and reserves as the player last saw them, which in the fog may be out of date
## (docs/FOG_OF_WAR.md); anything else shows them as they are. A permanent Iron Mine has no health to show: null, as
## for a thing without health (docs/PERMANENT_IRON_MINES.md).
static func seen_health(node: Node) -> Variant:
	if node.has_method("permanent") and node.permanent(): return null
	return node.get("seen_health") if node.is_in_group("mines") else node.get("health")
static func seen_remaining(node: Node) -> int:
	return node.get("seen_remaining") if node.is_in_group("mines") else node.get("remaining")
## Whether the overlay may mark `node`: your own things always; anything else only while its model shows, so the
## other side's bars, icons and "+N" pop-ups stay hidden with it in fog of war, mist or camouflage
## (docs/FOG_OF_WAR.md), Alt's show-all included.
func shown(node: Node3D) -> bool:
	return node.get("team") == "player" or node.is_visible_in_tree()
## With a camera, only actors on or near the screen (SCREEN_MARGIN) are looked at.
func entries(camera: Camera3D = null) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var view := get_viewport_rect().grow(SCREEN_MARGIN)
	for group in ["units","selectable_buildings","supply_crates"]:
		for node in get_tree().get_nodes_in_group(group):
			if not shown(node): continue
			if camera != null and (camera.is_position_behind(node.global_position) or not view.has_point(camera.unproject_position(node.global_position))): continue
			var entry := status_for(node)
			if entry.health >= 0 or entry.mana >= 0 or entry.progress >= 0 or not entry.icons.is_empty() or not entry.badges.is_empty() or entry.capture >= 0 or not entry.carry.is_empty() or not entry.storage.is_empty() or not entry.crate.is_empty() or not entry.pips.is_empty() or not entry.readout.is_empty(): out.append(entry)
	return out
# Route lines for selected friendly vehicles on a supply route.
func route_lines() -> Array[Array]:
	var lines: Array[Array] = []
	for unit in get_tree().get_nodes_in_group("units"):
		if not unit.get("is_cargo_vehicle") or not unit.is_selected: continue
		if unit.route_active and is_instance_valid(unit.origin_depot) and is_instance_valid(unit.destination_depot):
			lines.append([unit.origin_depot.global_position,unit.destination_depot.global_position])
		else:
			var stops: Array = unit.shipment_stops()
			if not stops.is_empty(): lines.append([stops[0].point,stops[1].point])
	return lines
## A selected player unit's orders as one dashed path: from the unit through its current destination and
## each queued one (docs/COMMAND_QUEUE.md). An idle unit shows none.
func queue_lines() -> Array[Array]:
	var lines: Array[Array] = []
	for unit in get_tree().get_nodes_in_group("units"):
		if unit.team != "player" or not unit.is_selected: continue
		var points: Array = [unit.global_position]
		points.append_array(unit.waypoint_points())
		if points.size() >= 2: lines.append(points)
	return lines
## Your selected buildings' rally paths (docs/RALLY_POINTS.md), one per building that has one.
func rally_paths() -> Array:
	var paths: Array = []
	for building in game.rallied_buildings():
		if not building.rally_points.is_empty(): paths.append(Rally.path(building))
	return paths
func _on_delivered(target: Node3D, kind: StringName, amount: int) -> void:
	if not shown(target): return
	popups.append({node = target, text = "+%d %s" % [amount,str(kind)], color = RESOURCE_COLORS.get(kind,Color.WHITE), time = Time.get_ticks_msec()/1000.0})
# One ping per order: a group order emits once per unit, so repeats at the same spot are merged.
func _on_order(kind: String, point: Vector3, target: Node3D, queued: bool) -> void:
	var msec := Time.get_ticks_msec()
	var frame := Engine.get_process_frames()
	for ping in pings:
		if ping.frame == frame and ping.kind == kind and ping.queued == queued and ping.point.distance_to(point) < 0.5: return
	pings.append({kind = kind, point = point, target = target, queued = queued, time = msec/1000.0, msec = msec, frame = frame})
## Coal fields (docs/COAL_LOOK.md): a ring on the ground round each field with coal left, drawn over the trees,
## this many metres outside its outermost cell.
const COAL_RING_MARGIN := 1.5
const COAL_RING_COLOR := Color(0.788,0.541,0.29,0.85)
var _coal_rings: Array[Dictionary] = []
func coal_rings() -> Array[Dictionary]:
	if _coal_rings.is_empty() and game != null and game.ground != null:
		for field in game.ground.coal_fields:
			var radius := 0.0
			for cell in field.cells: radius = maxf(radius,game.ground.tile_to_world(cell).distance_to(field.center))
			_coal_rings.append({"field": field, "center": field.center, "radius": radius+COAL_RING_MARGIN})
	return _coal_rings.filter(func(ring): return game.ground.coal_field_remaining(ring.field) > 0)
## Outlines a resource cell's tile on the ground: amber when selected, white when only hovered. A forest stand
## gets a circle under it instead (docs/FOREST_STANDS.md).
func draw_tile(node: Node3D, camera: Camera3D, selected: bool) -> void:
	if node.is_in_group("forest_cells"):
		draw_stand_circle(node.global_position,camera,AMBER if selected else Color(1,1,1,0.85))
		return
	var half: float = game.ground.tile_size*0.5
	var corners := PackedVector2Array()
	for offset in [Vector3(-half,0,-half),Vector3(half,0,-half),Vector3(half,0,half),Vector3(-half,0,half),Vector3(-half,0,-half)]:
		var at: Vector3 = node.global_position+offset+Vector3.UP*0.05
		if camera.is_position_behind(at): return
		corners.append(camera.unproject_position(at))
	draw_polyline(corners,Color(0.06,0.05,0.04,0.7),4.0,true)
	draw_polyline(corners,AMBER if selected else Color(1,1,1,0.85),2.0,true)
## The circle drawn on the ground under a forest stand, in metres: a little inside its 2 x 2 m block.
const STAND_RADIUS := 0.9
const STAND_POINTS := 28
## Placeholder art until a proper marker is drawn: a dark-edged circle on the ground round a stand's middle, filled
## faintly with `fill`.
func draw_stand_circle(center: Vector3, camera: Camera3D, color: Color, fill := Color(0,0,0,0)) -> void:
	var points := PackedVector2Array()
	for i in range(STAND_POINTS+1):
		var at: Vector3 = center+Vector3(cos(i*TAU/STAND_POINTS),0.05,sin(i*TAU/STAND_POINTS))*Vector3(STAND_RADIUS,1,STAND_RADIUS)
		if camera.is_position_behind(at): return
		points.append(camera.unproject_position(at))
	if fill.a > 0: draw_colored_polygon(points.slice(0,STAND_POINTS),fill)
	draw_polyline(points,Color(0.06,0.05,0.04,0.7),3.5,true)
	draw_polyline(points,color,1.8,true)
## Fell (docs/FOREST_STANDS.md): every stand inside a Fell box being dragged gets a white circle, so the player sees
## exactly what the box takes; and every stand a selected worker of yours is ordered to fell, now or queued, gets a
## green one.
const FELL_MARK := Color(0.55,0.86,0.42)
func draw_fell_stands(camera: Camera3D) -> void:
	var ground = game.ground
	var marked := {}
	for unit in get_tree().get_nodes_in_group("units"):
		if unit.get("team") != "player" or not unit.get("is_selected") or not unit.has_method("fell_marks"): continue
		if unit.get("order") != "fell" and not unit.order_queue.any(func(entry): return entry.kind == "fell"): continue
		for stand in unit.fell_marks(): marked[stand] = true
	for stand in marked: draw_stand_circle(ground.stand_center(stand),camera,FELL_MARK,Color(FELL_MARK,0.22))
	if game.get("fell_dragging") and game.fell_drag_from.distance_to(game.fell_drag_to) >= game.FELL_DRAG:
		for stand in game.fell_drag_stands:
			if not marked.has(stand): draw_stand_circle(ground.stand_center(stand),camera,Color(1,1,1,0.9),Color(1,1,1,0.12))
func draw_coal_rings(camera: Camera3D) -> void:
	for ring in coal_rings():
		var points := PackedVector2Array()
		for i in range(49):
			var at: Vector3 = ring.center+Vector3(cos(i*TAU/48),0,sin(i*TAU/48))*ring.radius
			if camera.is_position_behind(at):
				points.clear()
				break
			points.append(camera.unproject_position(at))
		if points.is_empty(): continue
		draw_polyline(points,Color(0.08,0.06,0.05,0.6),4,true)
		draw_polyline(points,COAL_RING_COLOR,2,true)
# Unfilled ellipse outline (CanvasItem.draw_ellipse with filled off).
func draw_ring(center: Vector2, radius: Vector2, color: Color, width: float) -> void:
	draw_ellipse(center,radius.x,radius.y,color,false,width,true)
# Dashed footprint for unpaid construction plans.
func plan_outline(plan: Node3D, camera: Camera3D) -> PackedVector2Array:
	var size: Vector2i = plan.spec.size
	var a: Vector3 = game.ground.tile_to_world(plan.start)-Vector3(0.5,0,0.5)
	var b: Vector3 = game.ground.tile_to_world(plan.start+size-Vector2i.ONE)+Vector3(0.5,0,0.5)
	var corners := PackedVector2Array()
	for corner in [Vector3(a.x,0,a.z),Vector3(b.x,0,a.z),Vector3(b.x,0,b.z),Vector3(a.x,0,b.z),Vector3(a.x,0,a.z)]:
		if camera.is_position_behind(corner): return PackedVector2Array()
		corners.append(camera.unproject_position(corner))
	return corners
## Where an actor's bars and pop-ups sit: over its model. A unit's hang at a fixed height over its origin, the top of
## its model as first measured, so they don't jump as it animates or turns (a Dragon's long body and breath moved them).
func top_of(node: Node3D, camera: Camera3D) -> Vector2:
	if node.is_in_group("units"):
		var height: float = Bounds.model_top(node)
		if height > 0.0: return camera.unproject_position(node.global_position+Vector3.UP*height)
	var rect: Rect2 = Bounds.screen_rect(node,camera)
	if rect.size == Vector2.ZERO: return camera.unproject_position(node.global_position+Vector3.UP*2)
	return Vector2(rect.get_center().x,rect.position.y)
func _draw() -> void:
	var camera := get_viewport().get_camera_3d()
	if camera == null or game == null: return
	var font := get_theme_default_font()
	draw_coal_rings(camera)
	draw_fell_stands(camera)
	# The tile under the pointer when it is wood or coal, and the one selected to inspect.
	for node in [hovered,game.selected_building]:
		if is_instance_valid(node) and (node.is_in_group("forest_cells") or node.is_in_group("coal_cells")): draw_tile(node,camera,node == game.selected_building)
	for plan in get_tree().get_nodes_in_group("construction_plans"):
		if plan.team != "player": continue
		var corners := plan_outline(plan,camera)
		var ready: bool = plan.kind != &"rail" and plan.materials_covered()
		for i in range(corners.size()-1): draw_dashed_line(corners[i],corners[i+1],Color(0.45,0.95,0.55,0.9) if ready else Color(0.91,0.96,0.98,0.8),1.5,6)
	if is_instance_valid(hovered) and hovered.is_in_group("units") and not camera.is_position_behind(hovered.global_position):
		var color := Color(1,1,1,0.75) if hovered.team == "player" else Color(RED,0.85)
		var outline := marker_outline(hovered,camera)
		if not outline.is_empty(): draw_polyline(outline,color,1.5,true)
		else:
			var rect: Rect2 = Bounds.screen_rect(hovered,camera)
			draw_ring(Vector2(rect.get_center().x,rect.end.y),Vector2(maxf(12,rect.size.x*0.6),maxf(5,rect.size.x*0.22)),color,1.5)
	var now_pings := Time.get_ticks_msec()/1000.0
	for ping in pings:
		var age: float = now_pings-ping.time
		var color: Color = ORDER_COLORS.get(ping.kind,Color.WHITE)
		if is_instance_valid(ping.target) and not camera.is_position_behind(ping.target.global_position):
			var rect: Rect2 = Bounds.screen_rect(ping.target,camera).grow(4)
			color.a = 1.0-age/HIGHLIGHT_SECONDS
			var k := minf(10,rect.size.x/3)
			for c in [[rect.position,Vector2(1,1)],[Vector2(rect.end.x,rect.position.y),Vector2(-1,1)],[rect.end,Vector2(-1,-1)],[Vector2(rect.position.x,rect.end.y),Vector2(1,-1)]]:
				draw_line(c[0],c[0]+Vector2(k*c[1].x,0),color,2)
				draw_line(c[0],c[0]+Vector2(0,k*c[1].y),color,2)
		elif age < PING_SECONDS and not camera.is_position_behind(ping.point):
			var center := camera.unproject_position(ping.point)
			var t := age/PING_SECONDS
			color.a = 1.0-t
			draw_ring(center,Vector2(6+16*t,3+8*t),color,2)
			if not ping.queued: draw_ring(center,Vector2(3,1.5),color,2)
	for path in queue_lines():
		for i in range(path.size()-1):
			if camera.is_position_behind(path[i]) or camera.is_position_behind(path[i+1]): continue
			draw_dashed_line(camera.unproject_position(path[i]),camera.unproject_position(path[i+1]),QUEUE_COLOR,2,8)
	for rally in rally_paths():
		for i in range(rally.size()-1):
			if camera.is_position_behind(rally[i]) or camera.is_position_behind(rally[i+1]): continue
			draw_dashed_line(camera.unproject_position(rally[i]),camera.unproject_position(rally[i+1]),RALLY_COLOR,2,8)
		for i in range(1,rally.size()):
			if camera.is_position_behind(rally[i]): continue
			var foot := camera.unproject_position(rally[i])
			draw_ring(foot,Vector2(7,3.5),RALLY_COLOR,2)
			draw_line(foot,foot+Vector2(0,-24),RALLY_COLOR,2)
			draw_colored_polygon(PackedVector2Array([foot+Vector2(0,-24),foot+Vector2(13,-19),foot+Vector2(0,-14)]),RALLY_COLOR)
	for line in route_lines():
		if camera.is_position_behind(line[0]) or camera.is_position_behind(line[1]): continue
		var a := camera.unproject_position(line[0])
		var b := camera.unproject_position(line[1])
		draw_dashed_line(a,b,Color(0.91,0.96,0.98,0.85),2,10)
		var mid := (a+b)/2
		var dir := (b-a).normalized()
		var side := Vector2(-dir.y,dir.x)
		draw_polyline(PackedVector2Array([mid-dir*7+side*6,mid+dir*3,mid-dir*7-side*6]),Color(0.91,0.96,0.98),2)
	for entry in entries(camera):
		var node: Node3D = entry.node
		if camera.is_position_behind(node.global_position): continue
		var top := top_of(node,camera)
		var y := top.y-8
		var x := top.x-bar_width/2
		if entry.health >= 0:
			draw_rect(Rect2(x,y,bar_width,4),TRACK)
			draw_rect(Rect2(x,y,bar_width*clampf(entry.health,0,1),4),entry.health_color)
			if not entry.health_text.is_empty(): draw_string_outline(font,Vector2(x+bar_width+4,y+6),entry.health_text,HORIZONTAL_ALIGNMENT_LEFT,-1,11,3,Color(0.08,0.06,0.05))
			if not entry.health_text.is_empty(): draw_string(font,Vector2(x+bar_width+4,y+6),entry.health_text,HORIZONTAL_ALIGNMENT_LEFT,-1,11,Color(0.96,0.94,0.83))
			if show_all(): draw_string(font,Vector2(x,y-4),hud_name(node),HORIZONTAL_ALIGNMENT_LEFT,-1,11,Color(0.9,0.93,0.94))
		if entry.mana >= 0:
			var mana_y: float = y+5 if entry.health >= 0 else y
			draw_rect(Rect2(x,mana_y,bar_width,3),TRACK)
			draw_rect(Rect2(x,mana_y,bar_width*clampf(entry.mana,0,1),3),MANA)
			if entry.mana_tick > 0 and entry.mana_tick < 1:
				var tick_x := roundf(x+bar_width*entry.mana_tick)
				draw_line(Vector2(tick_x,mana_y-1),Vector2(tick_x,mana_y+4),TICK,1)
		if not entry.readout.is_empty(): draw_readout(entry.readout.stockpile,Vector2(top.x,y-(18 if entry.health >= 0 and show_all() else 8)),font,entry.readout.keep)
		if not entry.storage.is_empty():
			draw_storage(entry.storage.stockpile,Rect2(x,y+(10 if entry.progress >= 0 else 6),bar_width,4))
		if entry.progress >= 0:
			draw_rect(Rect2(x,y+6,bar_width,3),TRACK)
			draw_rect(Rect2(x,y+6,bar_width*clampf(entry.progress,0,1),3),Color(0.498,0.827,0.902))
		if not entry.crate.is_empty():
			# A short bar in the crate's resource colour, with a crate-brown end cap.
			var w := bar_width*0.4
			draw_rect(Rect2(top.x-w/2-5,y-1,5,5),CRATE_COLOR)
			draw_rect(Rect2(top.x-w/2+1,y,w,3),TRACK)
			draw_rect(Rect2(top.x-w/2+1,y,w*clampf(entry.crate.ratio,0,1),3),entry.crate.color)
		if not entry.pips.is_empty():
			for i in range(entry.pips.size()):
				var pip := Rect2(x+i*7,y-8,5,5)
				if entry.pips[i].a > 0: draw_rect(pip,entry.pips[i])
				draw_rect(pip,CRATE_COLOR,false,1)
		if not entry.carry.is_empty():
			draw_rect(Rect2(x,y-6,bar_width*0.5,3),TRACK)
			draw_rect(Rect2(x,y-6,bar_width*0.5*clampf(entry.carry.ratio,0,1),3),entry.carry.color)
		var ix := x+bar_width+3
		for icon in entry.icons:
			var texture: Texture2D = icons.get(icon[0])
			if texture != null:
				draw_circle(Vector2(ix+8,y+1),10,TRACK)
				draw_texture_rect(texture,Rect2(ix+1,y-6,14,14),false,icon[1])
			ix += 21
		# Badges over the unit, clear of its carry bar and crate pips (docs/HUD_READOUTS.md).
		for i in entry.badges.size():
			var badge: Array = entry.badges[i]
			var texture: Texture2D = icons.get(badge[0])
			var at := Vector2(top.x+(i-(entry.badges.size()-1)/2.0)*BADGE_STEP,y-BADGE_RISE)
			draw_circle(at,BADGE_SIZE/2+2,TRACK)
			if texture != null: draw_texture_rect(texture,Rect2(at-Vector2.ONE*BADGE_SIZE/2,Vector2.ONE*BADGE_SIZE),false,badge[1])
		if entry.capture >= 0:
			var center := camera.unproject_position(node.global_position)
			draw_arc(center,18,-PI/2,-PI/2+TAU*clampf(entry.capture,0,1),32,TEAM_COLORS.get(str(node.capture_team),AMBER),3)
	draw_armed(camera,font)
	var now := Time.get_ticks_msec()/1000.0
	for popup in popups:
		var age: float = (now-popup.time)/POPUP_SECONDS
		var at := top_of(popup.node,camera)-Vector2(0,14+24*age)
		var color: Color = popup.color
		color.a = 1.0-age
		draw_string(font,at-Vector2(20,0),popup.text,HORIZONTAL_ALIGNMENT_LEFT,-1,13,color)
# One bar split by resource against capacity, matching the HUD storage bar.
func draw_storage(stockpile: ResourceStockpile, rect: Rect2) -> void:
	draw_rect(rect,TRACK)
	var x := rect.position.x
	for kind in RESOURCE_COLORS:
		var width := rect.size.x*stockpile.amount(kind)/maxf(1,stockpile.capacity)
		if width > 0: draw_rect(Rect2(x,rect.position.y,width,rect.size.y),RESOURCE_COLORS[kind])
		x += width
func armed_kind() -> String:
	if not game.pending_unit_command.is_empty(): return game.pending_unit_command
	if game.placing_depot or game.placing_generator or game.placing_rail or game.get("placing_road") == true or not game.placing_structure.is_empty() or not game.global_plan_kind.is_empty(): return "build"
	return ""
func selected_truck() -> Node3D:
	for unit in get_tree().get_nodes_in_group("units"):
		if unit.team == "player" and unit.is_selected and unit.is_depot_truck: return unit
	return null
# Armed commands: an icon beside the pointer; Deploy also previews its footprint.
const REFUSED := Color(1,0.5,0.44)
## A Grail Sentinel's mana bar, as on its HUD row.
const MANA := Color(0.36,0.56,1)
## Every health bar, on any side's unit or building, at any health: the HUD's green (play-test of 2026-12-10).
const HEALTH := Color(0.364,0.674,0.469)
func draw_armed(camera: Camera3D, font: Font) -> void:
	var kind := armed_kind()
	if kind.is_empty(): return
	var mouse := get_viewport().get_mouse_position()
	if kind == "deploy":
		var point = Plane(Vector3.UP,0).intersects_ray(camera.project_ray_origin(mouse),camera.project_ray_normal(mouse))
		var truck := selected_truck()
		if point != null and truck != null:
			var network = game.get_node("DepotNetwork")
			var size: Vector2i = game.depot.footprint
			var start: Vector2i = network.footprint_start(point,size)
			var a: Vector3 = game.ground.tile_to_world(start)-Vector3(0.5,0,0.5)
			var b: Vector3 = game.ground.tile_to_world(start+size-Vector2i.ONE)+Vector3(0.5,0,0.5)
			var corners := PackedVector2Array()
			for c in [Vector3(a.x,0,a.z),Vector3(b.x,0,a.z),Vector3(b.x,0,b.z),Vector3(a.x,0,b.z)]: corners.append(camera.unproject_position(c))
			var ok: bool = network.can_deploy_at(truck,point)
			var fill := Color(0.37,0.82,0.54,0.22) if ok else Color(0.89,0.35,0.31,0.25)
			draw_colored_polygon(corners,fill)
			corners.append(corners[0])
			draw_polyline(corners,Color(fill,0.9),2)
	var icon_name: String = ARMED_ICONS.get(kind,"focus")
	if not _armed_icons.has(icon_name): _armed_icons[icon_name] = load("res://assets/ui/icons/%s.svg" % icon_name)
	var color: Color = ORDER_COLORS.get(kind,AMBER)
	var at := mouse+Vector2(16,14)
	draw_circle(at+Vector2(9,9),12,TRACK)
	draw_texture_rect(_armed_icons[icon_name],Rect2(at,Vector2(18,18)),false,color)
	draw_string(font,at+Vector2(24,14),kind.replace("_","-").capitalize(),HORIZONTAL_ALIGNMENT_LEFT,-1,12,color)
	# Where a spell's ghost is red, why (docs/SPELL_PREVIEWS.md).
	var ghost = game.get_node_or_null("SpellPreview")
	if ghost != null and ghost.visible and not ghost.refusal.is_empty():
		draw_string(font,at+Vector2(24,30),ghost.refusal,HORIZONTAL_ALIGNMENT_LEFT,320,12,REFUSED)
func hud_name(node: Node) -> String:
	if node.is_in_group("supply_crates"): return "Empty crate" if node.amount == 0 else "%s crate" % str(node.material_kind).capitalize()
	if node.is_in_group("material_piles"): return "%s pile" % str(node.material_kind).capitalize()
	if node.is_in_group("iron_deposits"): return "Iron deposit · build a mine to gather"
	if node.is_in_group("coal_cells"): return "Coal deposit · Deforesters dig it directly"
	if node.is_in_group("forest_cells"): return "Forest"
	if node.is_in_group("resources"): return str(node.get("resource_name")) if node.get("resource_name") != null else "Resource"
	if is_plan(node): return node.spec.title+" plan"
	return get_parent().object_name(node)
## A hovered unit's outline on screen: the rim of its selection marker (docs/TEAM_MARKERS.md), the rounded shape on the
## ground under it, at its size and facing, so hovering shows the same simple shape selecting does
## (docs/ROUND3_PLAYTEST_FIXES.md). Empty when it has no marker.
const OUTLINE_POINTS := 40
func marker_outline(unit: Node3D, camera: Camera3D) -> PackedVector2Array:
	var outline := PackedVector2Array()
	var marker := unit.get_node_or_null("Visuals/TeamMarker") as MeshInstance3D
	if marker == null or not marker.mesh is PlaneMesh: return outline
	var half = marker.get_instance_shader_parameter(&"half_size")
	if not half is Vector2: half = (marker.mesh as PlaneMesh).size*0.5
	var radius := minf(half.x,half.y)
	var straight := Vector2(half.x-radius,half.y-radius)
	for i in range(OUTLINE_POINTS+1):
		var angle := TAU*i/OUTLINE_POINTS
		var dir := Vector2(cos(angle),sin(angle))
		var local := Vector2(signf(dir.x)*straight.x,signf(dir.y)*straight.y)+dir*radius
		var world: Vector3 = marker.global_transform*Vector3(local.x,0,local.y)
		if camera.is_position_behind(world): return PackedVector2Array()
		outline.append(camera.unproject_position(world))
	return outline
## A construction plan, still standing or just finished (it leaves the plans group when built or cancelled).
func is_plan(node: Node) -> bool:
	return node.is_in_group("construction_plans") or node.has_method("materials_covered")
# Name, owner and health, plus remaining amounts or storage, beside the pointer.
func update_hover_card(mouse: Vector2) -> void:
	card.visible = is_instance_valid(hovered)
	if not card.visible: return
	var node := hovered
	card.get_node("Body/Name").text = hud_name(node)
	var line := ""
	var ratio := -1.0
	if node.is_in_group("supply_crates"):
		line = "%d / %d · not %s storage\nVehicles load it · workers fill or gather" % [node.amount,node.CAPACITY,SupplySource.store_name(get_tree(),"player")]
		ratio = float(node.amount)/node.CAPACITY
	elif node.is_in_group("coal_cells"):
		line = "%d left here · %d in this field" % [node.remaining,node.field_remaining()]
		ratio = float(node.remaining)/node.amount
	elif node.is_in_group("forest_cells"):
		line = "%d / %d wood on this tile · click for more" % [node.remaining,node.amount]
		ratio = float(node.remaining)/node.amount
	elif node.is_in_group("resources") or node.is_in_group("material_piles") or node.is_in_group("iron_deposits"):
		line = "%d left" % node.remaining
		if node.get("amount") != null and node.amount > 0: ratio = float(node.remaining)/node.amount
	elif is_plan(node):
		line = ("Unpaid · %d E · %d I · %s" % [node.spec.energy,node.spec.iron,node.state]) if node.kind == &"rail" else "%s\n%s" % [node.site_text(),node.state]
	else:
		var health = seen_health(node)
		line = "%s · health %d / %d" % [str(node.get("team")).capitalize(),health,node.max_health] if health != null else str(node.get("team")).capitalize()
		if node.is_in_group("mines"): line += " · %d iron left" % seen_remaining(node)
		var stockpile = node.get("stockpile")
		if stockpile is ResourceStockpile and (node.is_in_group("depots") or node.get("is_cargo_vehicle") == true):
			line += "\nStorage %d / %d" % [stockpile.total(),stockpile.capacity]
			if node.get("crates") is Array and not node.crates.is_empty(): line += " · %d/%d crates aboard" % [node.crates.size(),node.crate_slots()]
			elif node.is_in_group("depots") and not CrateYard.beside(node).is_empty(): line += " · %d crates beside" % CrateYard.beside(node).size()
			ratio = float(stockpile.total())/maxi(1,stockpile.capacity)
	card.get_node("Body/Line").text = line
	var health = seen_health(node)
	var max_health = node.get("max_health")
	card.get_node("Body/Health").visible = health != null and max_health != null and max_health > 0
	if card.get_node("Body/Health").visible: card.get_node("Body/Health").value = float(health)/max_health
	var stockpile = node.get("stockpile")
	var split: bool = stockpile is ResourceStockpile and (node.is_in_group("depots") or node.get("is_cargo_vehicle") == true)
	card.get_node("Body/Storage").visible = split
	if split:
		for kind in RESOURCE_COLORS:
			var segment: Control = card.get_node("Body/Storage/Segments/"+str(kind).capitalize())
			segment.visible = stockpile.amount(kind) > 0
			segment.size_flags_stretch_ratio = maxf(stockpile.amount(kind),0.001)
		card.get_node("Body/Storage/Segments/Free").size_flags_stretch_ratio = maxf(stockpile.space(),0.001)
		ratio = -1.0
	# Crates aboard a vehicle (with its free slots), or crates beside a Depot.
	var pips = card.get_node("Body/Crates")
	pips.visible = false
	if node.get("crates") is Array and node.has_method("crate_slots"):
		pips.visible = true; pips.show_crates(node.crates,node.crate_slots())
	elif node.is_in_group("depots") and not CrateYard.beside(node).is_empty():
		pips.visible = true; pips.show_crates(CrateYard.contents(CrateYard.beside(node)))
	card.get_node("Body/Meter").visible = ratio >= 0
	if ratio >= 0: card.get_node("Body/Meter").value = ratio
	# Sizing the card lays it out again; every frame, that was a steady cost while the pointer rested on anything.
	var shown_pips := 0
	if pips.visible:
		for pip in pips.get_children():
			if pip is Control and pip.visible: shown_pips += 1
	var key := "%s|%s|%s|%s|%s|%d" % [card.get_node("Body/Name").text,line,card.get_node("Body/Health").visible,split,card.get_node("Body/Meter").visible,shown_pips]
	if key != _card_key:
		_card_key = key
		card.reset_size()
	var pos := mouse+Vector2(18,18)
	# Keep the card above the bottom HUD.
	var limit := Vector2(get_viewport_rect().size.x,get_parent().get_node("Bottom").global_position.y)-card.size-Vector2(4,4)
	card.position = pos.clamp(Vector2.ZERO,limit)
