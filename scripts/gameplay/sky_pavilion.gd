extends "res://scripts/gameplay/air_balloon.gd"
## The chartered Sky-Pavilion (docs/ROUND3_SKY_PAVILION.md): a Keep's Found Keep (P) sends one to land it has explored.
## It lifts off the Keep's rooftop dock and cruises at `pavilion_cruise_height` straight to the site. Over the site it
## swings its pylons down (the model's Land clip) and comes down. If the site is still good Keep land it sets down a
## Keep site that is already part built (DepotNetwork.found_keep_site, `pavilion_site_built`), with the rest of the
## Keep's Wood and Iron on it, for a Forester Maiden to finish. If the site is blocked by then, it sets down 50 Wood
## and 50 Iron as crates. It brings no Maiden, and its housing is freed. Then the empty wyvern climbs away (the
## model's Depart clip). Shot down, it drops nothing. Like the balloon it takes no orders.
const WOOD_CRATES := 2
const IRON_CRATES := 2
## Whether it has begun to swing its pylons down over the site.
var unfolding := false
func _ready() -> void:
	super._ready()
	add_to_group("sky_pavilions")
func cruise_height() -> float:
	return RULES.pavilion_cruise_height
func _fly() -> void:
	super._fly()
	state = "Flying to found a Keep"
func cargo_text() -> String:
	return "a Keep"
func _process(delta: float) -> void:
	if launched and not landed and not _dead and not unfolding and _arrived():
		unfolding = true
		var model := get_node_or_null("Visuals/Model")
		if model != null and model.has_method("play_action"): model.play_action(&"Land")
	super._process(delta)
func _land() -> void:
	landed = true
	var site: Node3D = game.get_node("DepotNetwork").found_keep_site(destination,team,RULES.pavilion_site_built)
	if site != null:
		game.notify("Sky-Pavilion set down a Keep site, part built. Send a Forester Maiden to finish it.",team)
	else:
		for i in range(WOOD_CRATES+IRON_CRATES):
			var free = CrateYard.free_cell(get_tree(),global_position,0,8)
			if free != null: CrateYard.spawn(get_tree(),free,&"wood" if i < WOOD_CRATES else &"iron",ResourceStockpile.CRATE,team,&"arthurian_knights")
		game.notify("The Sky-Pavilion's site was blocked: it set down %d Wood and %d Iron." % [WOOD_CRATES*ResourceStockpile.CRATE,IRON_CRATES*ResourceStockpile.CRATE],team)
	remove_from_group("units")
	remove_from_group("enemies")
	_depart()
	queue_free()
## Leaves the model behind to play its Depart clip: the crown and pylons are gone into the site and the empty wyvern
## climbs away. The model frees itself when the clip ends.
func _depart() -> void:
	var model := get_node_or_null("Visuals/Model") as Node3D
	var player: AnimationPlayer = model.get("player") if model != null else null
	if player == null or not player.has_animation(&"Depart"): return
	var placed := model.global_transform
	model.get_parent().remove_child(model)
	game.add_child(model)
	model.global_transform = placed
	model.set_process(false)
	model.set_meta(&"not_selectable",true)
	player.speed_scale = 1.0
	player.animation_finished.connect(func(_clip: StringName) -> void: model.queue_free())
	player.play(&"Depart",0.0)
	# The clip's first frame still shows the cargo (the pose the model is painted on).
	player.seek(1.0/24.0,true)
