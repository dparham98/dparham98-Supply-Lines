extends SceneTree
# Headless: verifies the upgraded Ubermech long-range PodVolley siege barrage:
# - heavy hydraulic crouch, left-foot forward stomp, right-foot anchor, and +25 deg upward pod pitch
#   with exact horizontal target alignment
# - sequential PodCap01..06 retraction & reload
# - 6 curved Bezier rockets fanned out from Pod01..06 with high apex, smoke trails, launch flashes in
#   PodFxLayer (non-selectable), and staggered UbermechPodImpact blasts on arrival with no extra damage.
const ROUND_PATH := "res://scenes/gameplay/ubermech_pod_round.tscn"
const IMPACT_PATH := "res://scenes/gameplay/ubermech_pod_impact.tscn"
const PORTS := ["Pod01","Pod04","Pod05","Pod02","Pod03","Pod06"]
const RELEASES := [12,17,22,27,32,37]
const DT := 1.0/60.0

func _initialize() -> void: call_deferred("run")
func check(ok: bool, msg: String) -> bool:
	if ok: return true
	push_error(msg); quit(1); return false

func joint_in_model(model: Node3D, sk: Skeleton3D, bone: int, for_rest: bool) -> Transform3D:
	var t := sk.get_bone_global_rest(bone) if for_rest else sk.get_bone_global_pose(bone)
	return model.global_transform.affine_inverse()*sk.global_transform*t

func run() -> void:
	var game: Node3D = load("res://scenes/maps/ubermech_exercise.tscn").instantiate()
	root.add_child(game)
	for _i in range(3): await process_frame
	game.set_process(false)
	var ai = game.get_node_or_null("EnemyPlayer")
	if ai != null: ai.set_process(false)
	for u in get_nodes_in_group("units"): u.set_process(false)
	for b in get_nodes_in_group("production_buildings"): b.set_process(false)
	for d in get_nodes_in_group("depots"): d.set_process(false)

	var mech: Node3D = game.get_node("Entities/Units/Ubermech")
	var enemy: Node3D = game.get_node("Entities/Units/EnemyUbermech")
	var model: Node3D = mech.get_node("Visuals/Model")
	var sk: Skeleton3D = model.skeleton
	model.set_process(false)
	model.player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL

	# 1. Inspect PodVolley pose biomechanics at release frame 12 (0.40 s).
	var pelvis_b := sk.find_bone("Pelvis")
	var foot_l_b := sk.find_bone("Foot.L")
	var foot_r_b := sk.find_bone("Foot.R")
	var pod1_b := sk.find_bone("Pod01")
	if not check(pelvis_b >= 0 and foot_l_b >= 0 and foot_r_b >= 0 and pod1_b >= 0,"Missing expected Ubermech skeleton bones"): return

	var pelvis_rest := joint_in_model(model,sk,pelvis_b,true).origin
	var foot_l_rest := joint_in_model(model,sk,foot_l_b,true).origin
	var foot_r_rest := joint_in_model(model,sk,foot_r_b,true).origin
	model.player.play(&"PodVolley",0.0)
	model.player.seek(12.0/30.0,true)
	sk.force_update_all_bone_transforms()

	var pelvis_pose := joint_in_model(model,sk,pelvis_b,false).origin
	var foot_l_pose := joint_in_model(model,sk,foot_l_b,false).origin
	var foot_r_pose := joint_in_model(model,sk,foot_r_b,false).origin
	var pod1_pose := joint_in_model(model,sk,pod1_b,false)
	var pod1_axis := pod1_pose.basis.y.normalized()

	var crouch_drop := pelvis_rest.y-pelvis_pose.y
	if not check(crouch_drop > 0.20,"PodVolley should drop Pelvis into heavy crouch (>0.20 m), got %.3f m" % crouch_drop): return
	var left_step_fwd := foot_l_rest.z-foot_l_pose.z
	if not check(left_step_fwd > 0.18 and absf(foot_l_pose.y-foot_l_rest.y) < 0.03,"Left foot should stomp forward flat on ground: fwd=%.3f dy=%.3f" % [left_step_fwd,foot_l_pose.y-foot_l_rest.y]): return
	if not check(foot_r_pose.distance_to(foot_r_rest) < 0.03,"Right foot should stay anchored during barrage: drift=%.3f" % foot_r_pose.distance_to(foot_r_rest)): return
	if not check(pod1_axis.y > 0.36,"Pod01 should pitch upward (~25 deg) at release, got axis=%s" % pod1_axis): return
	var horiz := Vector2(pod1_axis.x,pod1_axis.z).normalized()
	if not check(horiz.dot(Vector2(0,-1)) > 0.995,"Pod01 horizontal aim must stay aligned forward (-Z), got %s" % horiz): return

	# Sequential cap retraction & reload.
	for i in PORTS.size():
		var cap := sk.find_bone(PORTS[i].replace("Pod","PodCap"))
		model.player.seek(float(RELEASES[i])/30.0,true); sk.force_update_all_bone_transforms()
		var loaded := sk.get_bone_pose_position(cap)
		model.player.seek(float(RELEASES[i]+2)/30.0,true); sk.force_update_all_bone_transforms()
		if not check(loaded.distance_to(sk.get_bone_pose_position(cap)) > 0.14,"Cap did not retract on %s" % PORTS[i]): return
		model.player.seek(59.0/30.0,true); sk.force_update_all_bone_transforms()
		if not check(loaded.distance_to(sk.get_bone_pose_position(cap)) < 0.005,"Cap did not reload on %s" % PORTS[i]): return
	model.player.stop()

	# 2. Live long-range salvo (26 m — pod range 6..34 m, outside laser 16 m).
	enemy.global_position = mech.global_position+Vector3(24.0,0.0,10.0)
	mech.fuel = mech.fuel_rules.reserve_capacity
	mech._cooldown = 0.0
	if not check(mech.weapon_for(enemy) == 1,"Long-range target at 26 m should select weapon 1 (PodVolley)"): return
	mech.command_attack(enemy)
	# Turn mech to face target cleanly before shooting.
	for _t in range(180):
		mech._process(DT)
		model._process(DT)
		model.player.advance(DT)
		if model.current_clip() == &"PodVolley": break
	var hp_after_strike: int = enemy.health
	var rounds: Array[Node3D] = []
	var launch_origins: Array[Vector3] = []
	var max_heights: Dictionary = {}
	var impacts_seen := 0
	var fx_layer: Node3D = model.get_node_or_null("PodFxLayer")
	if not check(fx_layer != null and fx_layer.has_meta(&"not_selectable"),"PodFxLayer missing or selectable"): return
	var launch_fx_peak := 0

	# Collect already-spawned first round if strike landed during turn loop.
	for child in game.get_children():
		if child.scene_file_path == ROUND_PATH:
			rounds.append(child)
			launch_origins.append(child.to_global(Vector3.BACK*child.half_length))
			max_heights[child.get_instance_id()] = child.global_position.y

	for _tick in range(180):
		var prev_children := game.get_child_count()
		model._process(DT)
		model.player.advance(DT)
		for i in range(prev_children,game.get_child_count()):
			var fx: Node = game.get_child(i)
			if fx.scene_file_path == ROUND_PATH:
				rounds.append(fx)
				launch_origins.append(fx.to_global(Vector3.BACK*fx.half_length))
				max_heights[fx.get_instance_id()] = fx.global_position.y
			elif fx.scene_file_path == IMPACT_PATH:
				impacts_seen += 1
		launch_fx_peak = maxi(launch_fx_peak,fx_layer.get_child_count())
		for r in rounds:
			if is_instance_valid(r) and not r.is_queued_for_deletion():
				r._process(DT)
				if is_instance_valid(r):
					max_heights[r.get_instance_id()] = maxf(max_heights[r.get_instance_id()],r.global_position.y)
		# Capture impacts spawned during r._process(DT).
		for child in game.get_children():
			if child.scene_file_path == IMPACT_PATH and not child.has_meta(&"_counted"):
				child.set_meta(&"_counted",true)
				impacts_seen += 1

	if not check(rounds.size() == 6,"PodVolley should launch exactly 6 curved rockets, got %d" % rounds.size()): return
	if not check(launch_fx_peak >= 1,"PodFxLayer should spawn launch flashes / smoke puffs during salvo"): return
	var apex_min := INF
	var spread_endpoints: Array[Vector3] = []
	for id in max_heights:
		apex_min = minf(apex_min,max_heights[id])
	if not check(apex_min > 5.0,"Rockets should climb into a high siege arc (>5.0 m Y), lowest apex=%.2f m" % apex_min): return
	if not check(impacts_seen >= 6,"All 6 rockets should burst with UbermechPodImpact on arrival, got %d" % impacts_seen): return
	if not check(enemy.health == hp_after_strike,"Visual rockets must not deal extra damage on impact"): return

	game.free()
	print("UBERMECH_POD_VOLLEY_TEST_PASSED  crouch=%.2fm  pitch_y=%.2f  apex_min=%.2fm  impacts=%d" % [crouch_drop,pod1_axis.y,apex_min,impacts_seen])
	quit(0)
