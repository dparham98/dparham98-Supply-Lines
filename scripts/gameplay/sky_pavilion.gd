extends "res://scripts/gameplay/air_balloon.gd"
## The chartered Sky-Pavilion (docs/ROUND3_SKY_PAVILION.md): a Keep's Found Keep (P) sends one to land it has explored.
## It lifts off the Keep's rooftop dock and cruises at `pavilion_cruise_height` straight to the site, carrying a Keep's
## founding frame with the rest of the Keep's Wood and Iron lashed in front of it. Over the site it swings its fans
## up and its pylons down (the model's Land clip) and comes down onto its legs. Standing there it lowers the frame
## to the ground on its winches (Deliver). If the site is still good Keep land, that frame becomes a Keep site that
## is already part built (DepotNetwork.found_keep_site, `pavilion_site_built`), with the loose Wood and Iron as piles
## where they rode, for a Forester Maiden to finish. If the site is blocked by then, it sets down 50 Wood and 50
## Iron as crates. It brings no Maiden, and its housing is freed when it touches down. Then it lets go, winds in
## its hooks and flies off (Depart). Shot down in the air, it drops nothing. Like the balloon it takes no orders.
const WOOD_CRATES := 2
const IRON_CRATES := 2
## Whether it has begun to swing its pylons down over the site.
var unfolding := false
## Whether it stands on its legs lowering its cargo, and how long that still takes.
var delivering := false
var _deliver_left := 0.0
func _ready() -> void:
	super._ready()
	add_to_group("sky_pavilions")
func cruise_height() -> float:
	return RULES.pavilion_cruise_height
func _fly() -> void:
	super._fly()
	state = "Flying to found a Keep"
func cargo_text() -> String:
	return "a Keep's frame"
func _process(delta: float) -> void:
	if launched and not landed and not _dead and not unfolding and _arrived():
		unfolding = true
		_play(&"Land")
	super._process(delta)
	if delivering and not _dead:
		state = "Lowering the Keep's frame"
		_deliver_left -= delta
		if _deliver_left <= 0.0: _set_down()
## Touchdown: it is no longer a unit in the air (its housing is freed and nothing aims at it), and it starts to
## lower its cargo. The site is set down when the cargo reaches the ground.
func _land() -> void:
	landed = true
	delivering = true
	remove_from_group("units")
	remove_from_group("enemies")
	# A moment short of the clip's end, so the model never goes back to its hover with the cargo clamped.
	_deliver_left = maxf(0.0,_play(&"Deliver")-0.06)
## Plays one of the model's clips and returns its length (0 without one).
func _play(clip: StringName) -> float:
	var model := get_node_or_null("Visuals/Model")
	var player: AnimationPlayer = model.get("player") if model != null else null
	if player == null or not player.has_animation(clip): return 0.0
	model.play_action(clip)
	return player.get_animation(clip).length
func _set_down() -> void:
	delivering = false
	var model := get_node_or_null("Visuals/Model") as Node3D
	var placed := model.global_transform if model != null else global_transform
	var site: Node3D = game.get_node("DepotNetwork").found_keep_site(destination,team,RULES.pavilion_site_built,placed)
	if site != null:
		game.notify("Sky-Pavilion set down a Keep's frame, part built. Send a Forester Maiden to finish it.",team)
	else:
		for i in range(WOOD_CRATES+IRON_CRATES):
			var free = CrateYard.free_cell(get_tree(),global_position,0,8)
			if free != null: CrateYard.spawn(get_tree(),free,&"wood" if i < WOOD_CRATES else &"iron",ResourceStockpile.CRATE,team,&"arthurian_knights")
		game.notify("The Sky-Pavilion's site was blocked: it set down %d Wood and %d Iron." % [WOOD_CRATES*ResourceStockpile.CRATE,IRON_CRATES*ResourceStockpile.CRATE],team)
	_depart()
	queue_free()
## Leaves the model behind to play its Depart clip: the cargo is the site now, and the craft lets go, winds in its
## hooks and flies off. The model frees itself when the clip ends.
func _depart() -> void:
	var model := get_node_or_null("Visuals/Model") as Node3D
	var player: AnimationPlayer = model.get("player") if model != null else null
	if player == null or not player.has_animation(&"Depart"): return
	var placed := model.global_transform
	model.get_parent().remove_child(model)
	game.add_child(model)
	model.global_transform = placed
	# Nothing hides it in the fog once it is no unit: it stays as the viewer saw it when it set down.
	model.visible = visible
	model.set_process(false)
	model.set_meta(&"not_selectable",true)
	player.speed_scale = 1.0
	player.animation_finished.connect(func(_clip: StringName) -> void: model.queue_free())
	player.play(&"Depart",0.0)
	# The clip's first frame still shows the cargo (the pose the model is painted in).
	player.seek(1.0/24.0,true)
