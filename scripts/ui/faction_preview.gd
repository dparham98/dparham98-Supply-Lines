extends SubViewportContainer
## A faction's unit on a pedestal, for the side being set up in the main menu (docs/MAIN_MENU.md): the Cyborgs show
## the Ubermech and the Arthurian Knights the Round Table Marine. Both models are saved in
## scenes/ui/faction_preview.tscn; this only chooses which one shows, colours the ring and the rim light, sways the
## turntable and plays a flourish now and then: the Ubermech fires its laser or its pod volley (into `%Shots`), the
## Marine inspects his carbine (his Inspect clip) and goes back to holding it at rest. `random` and `unknown` (an
## opponent not found yet) cycle the two models as dark silhouettes. Dragging with the left button turns the model.
const RANDOM := &"random"
const UNKNOWN := &"unknown"
## The model each faction shows and its accent colour. A faction missing here shows the Ubermech.
const FACTIONS := {
	&"cyborgs": {model = "Ubermech", accent = Color(1,0.34,0.22)},
	&"arthurian_knights": {model = "Marine", accent = Color(0.4,0.64,1)},
}
const MODELS: Array[String] = ["Ubermech","Marine"]
const SILHOUETTE := Color(0.05,0.05,0.06)
## The Marine's flourish: looking his carbine over (Blender/Characters/RoundTableMarine/animate_round_table_marine_inspect.py).
const INSPECT := &"Inspect"
## How far ahead of the Ubermech its flourish shots land, in its own (unscaled) metres.
const SHOT_REACH := 14.0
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
## The model on show: "Ubermech" or "Marine".
var shown := "Ubermech"
var _time := 0.0
var _turn := 0.0
var _dragging := false
var _next_flourish := 1.2
var _flourishes := 0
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
		_shot_in = -1.0
	shown = model_name
	for each in MODELS: model(each).visible = each == model_name
## The unit shows off: the Ubermech alternates its laser and its pod volley; the Marine looks his carbine over and
## holds it at rest again (the clip ends on his rest pose).
func flourish() -> void:
	_next_flourish = flourish_every
	if cycling() or still or not is_inside_tree(): return
	var animator := model()
	if animator == null: return
	_flourishes += 1
	if shown == "Marine":
		animator.play_action(INSPECT)
		return
	animator.use_weapon(0 if _flourishes % 2 == 1 else 1)
	animator.play_action(&"shoot")
	_shot_in = animator.shot_lead()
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
	if _shot_in >= 0.0:
		_shot_in -= delta
		if _shot_in < 0.0: _fire()
## The Ubermech's shot goes off: the laser or the volley, as in a match (ubermech_animator.gd), into `%Shots`,
## landing ahead of it along its gun.
func _fire() -> void:
	var mech := model("Ubermech")
	if mech == null or shown != "Ubermech": return
	var ahead: Vector3 = mech.gun_direction()
	ahead.y = 0.0
	if ahead.length_squared() < 0.0001: ahead = mech.global_transform.basis.z
	var end: Vector3 = mech.global_position+ahead.normalized()*SHOT_REACH*%Shots.scale.x
	mech.show_weapon_shot(%Shots,end,"player")
func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		_dragging = event.pressed
		accept_event()
	elif event is InputEventMouseMotion and _dragging:
		_turn += event.relative.x*0.012
		accept_event()
