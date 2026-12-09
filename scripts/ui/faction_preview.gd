extends SubViewportContainer
## A faction's unit on a pedestal, for the side being set up in the main menu (docs/MAIN_MENU.md): the Cyborgs show
## the Deforester and the Arthurian Knights the Round Table Marine. Both models are saved in
## scenes/ui/faction_preview.tscn; this only chooses which one shows, colours the ring and the rim light, sways the
## turntable and plays a flourish now and then (the Deforester revs its chainsaw or fires its pistol, the Marine fires
## a shot). `random` and `unknown` (an opponent not found yet) cycle the two models as dark silhouettes. Dragging with
## the left button turns the model.
const MuzzleFlash := preload("res://scenes/models/round_table_muzzle_fx.tscn")
const RANDOM := &"random"
const UNKNOWN := &"unknown"
## The model each faction shows and its accent colour. A faction missing here shows the Deforester.
const FACTIONS := {
	&"cyborgs": {model = "Deforester", accent = Color(1,0.34,0.22)},
	&"arthurian_knights": {model = "Marine", accent = Color(0.4,0.64,1)},
}
const MODELS: Array[String] = ["Deforester","Marine"]
const SILHOUETTE := Color(0.05,0.05,0.06)
const MARINE_SOCKET := "Rig/Marine_Rig/Skeleton3D/MuzzleSocket"
## A faction id from MatchSetup.FACTIONS, or `random` or `unknown`.
@export var faction: StringName = &"cyborgs": set = set_faction
## Degrees the model is turned from facing the camera: positive looks to the right of the screen.
@export_range(-90,90,1) var facing_degrees := 25.0
## Degrees of the slow sway either side of `facing_degrees`, and the seconds a full sway takes.
@export_range(0,60,1) var sway_degrees := 14.0
@export_range(2,60,0.5) var sway_period := 10.0
## Seconds between flourishes while a faction stands.
@export_range(2,30,0.5) var flourish_every := 7.0
## Seconds each model shows while cycling (random, unknown).
@export_range(0.2,5,0.1) var cycle_every := 1.2
## Holds the model as it is: no sway, no cycling, no flourish (an opponent not being searched for).
@export var still := false
## The model on show: "Deforester" or "Marine".
var shown := "Deforester"
var _time := 0.0
var _turn := 0.0
var _dragging := false
var _next_flourish := 1.2
var _flourishes := 0
var _rev_left := 0.0
var _shot_in := -1.0
var _cycle_left := 0.0
@onready var turntable: Node3D = %Turntable
@onready var rim: OmniLight3D = %Rim
func _ready() -> void:
	_apply()
func set_faction(id: StringName) -> void:
	if id == faction: return
	faction = id
	if not is_node_ready(): return
	_apply()
	flourish()
## Random and an unknown opponent cycle the models as silhouettes.
func cycling() -> bool:
	return faction == RANDOM or faction == UNKNOWN
func accent() -> Color:
	return FACTIONS[faction].accent if FACTIONS.has(faction) else Color(0.85,0.69,0.4)
func model(model_name := shown) -> Node3D:
	return turntable.get_node_or_null(model_name) as Node3D
func _apply() -> void:
	if FACTIONS.has(faction): _show(FACTIONS[faction].model)
	else: _show(shown)
	_cycle_left = cycle_every
	self_modulate = SILHOUETTE if cycling() else Color.WHITE
	rim.light_color = accent()
	%GlowCyborgs.visible = faction == &"cyborgs"
	%GlowKnights.visible = faction == &"arthurian_knights"
func _show(model_name: String) -> void:
	if model_name != shown:
		_rev_left = 0.0
		_shot_in = -1.0
	shown = model_name
	for each in MODELS: model(each).visible = each == model_name
## The unit shows off: the Deforester alternates revving its chainsaw and firing its pistol; the Marine fires a shot.
func flourish() -> void:
	_next_flourish = flourish_every
	if cycling() or still or not is_inside_tree(): return
	var animator := model()
	if animator == null: return
	_flourishes += 1
	if shown == "Deforester" and _flourishes % 2 == 1:
		_rev_left = 2.4
		return
	animator.play_action(&"shoot")
	if shown == "Marine": _shot_in = animator.shot_lead()
func _process(delta: float) -> void:
	if not is_visible_in_tree() or still: return
	_time += delta
	var sway := sin(_time*TAU/sway_period)*deg_to_rad(sway_degrees)
	turntable.rotation.y = PI+deg_to_rad(facing_degrees)+sway+_turn
	if cycling():
		_cycle_left -= delta
		if _cycle_left <= 0.0:
			_cycle_left = cycle_every
			_show(MODELS[(MODELS.find(shown)+1)%MODELS.size()])
		return
	_next_flourish -= delta
	if _next_flourish <= 0.0: flourish()
	if _rev_left > 0.0:
		_rev_left -= delta
		# The work clip at its usual pace: two swings of the saw in 2.5 s, its teeth running.
		model().set_motion(&"work",2.5)
	if _shot_in >= 0.0:
		_shot_in -= delta
		if _shot_in < 0.0: _muzzle_flash()
## The Marine's muzzle flash, at the muzzle socket along the barrel, as round_table_marine.gd shows it in a match.
func _muzzle_flash() -> void:
	var marine := model("Marine")
	var socket := marine.get_node_or_null(MARINE_SOCKET) as BoneAttachment3D
	if socket == null: return
	var skeleton := socket.get_parent() as Skeleton3D
	socket.transform = skeleton.get_bone_global_pose(socket.get_bone_idx())
	var flash: Node3D = MuzzleFlash.instantiate()
	socket.add_child(flash)
	var forward: Vector3 = marine.gun_direction()
	if forward.length_squared() > 0.000001:
		flash.look_at(flash.global_position+forward,Vector3.RIGHT if absf(forward.y) > 0.99 else Vector3.UP)
func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		_dragging = event.pressed
		accept_event()
	elif event is InputEventMouseMotion and _dragging:
		_turn += event.relative.x*0.012
		accept_event()
