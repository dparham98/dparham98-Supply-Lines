extends SceneTree
# Rendered Forward+ check on Two Lakes (ubermech_exercise.tscn): captures the upgraded Ubermech
# high-angle PodVolley siege barrage across close-up launch, mid-flight arcing trails, staggered
# impacts, and RTS play-zoom framing. Saves ubermech_barrage_*.png.
const TestOutput = preload("res://tests/test_output.gd")
const ROUND_PATH := "res://scenes/gameplay/ubermech_pod_round.tscn"
const DT := 1.0/60.0

var rig: Node
func _initialize() -> void: call_deferred("run")
func check(ok: bool, msg: String) -> bool:
	if ok: return true
	push_error(msg); quit(1); return false

func snap(at: Vector3, distance: float, name: String) -> void:
	rig.focus_position(at,distance)
	for _i in range(150): rig.advance_camera(DT)
	for _i in range(2): await process_frame
	await RenderingServer.frame_post_draw
	TestOutput.save_png(self,root.get_texture().get_image(),name+".png")

func run() -> void:
	root.size = Vector2i(1280,900)
	var game: Node3D = load("res://scenes/maps/ubermech_exercise.tscn").instantiate()
	root.add_child(game)
	for _i in range(5): await process_frame
	game.set_process(false)
	var ai = game.get_node_or_null("EnemyPlayer")
	if ai != null: ai.set_process(false)
	for group in ["units","depots","production_buildings","energy_generators","farms","houses","mines"]:
		for n in get_nodes_in_group(group): n.set_process(false)
	for fog in get_nodes_in_group("fog_of_war"): fog.free()
	game.get_node("Interface").visible = false
	rig = game.get_node("CameraRig")
	rig.set_process(false)
	rig.min_zoom = 4.0

	var mech: Node3D = game.get_node("Entities/Units/Ubermech")
	var enemy: Node3D = game.get_node("Entities/Units/EnemyUbermech")
	var model: Node3D = mech.get_node("Visuals/Model")
	# Place target 25 m east-southeast of player Ubermech across open grass for a dramatic side-angled barrage.
	enemy.global_position = mech.global_position+Vector3(23.0,0.0,10.0)
	enemy.visible = true
	enemy.health = 9999
	mech.fuel = mech.fuel_rules.reserve_capacity
	mech._cooldown = 0.0
	model.set_process(false)
	model.player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL

	mech.command_attack(enemy)
	# Step until the Ubermech turns and launches its first pod rocket (frame 12 = 0.40 s).
	var launched := false
	for _t in range(240):
		mech._process(DT)
		model._process(DT)
		model.player.advance(DT)
		for c in game.get_children():
			if c.scene_file_path == ROUND_PATH:
				launched = true
				break
		if launched: break
	if not check(launched,"Ubermech did not fire PodVolley"): return

	var step_sim := func(steps: int) -> void:
		for _s in range(steps):
			model._process(DT)
			model.player.advance(DT)
			for c in game.get_children():
				if c.scene_file_path == ROUND_PATH:
					c._process(DT)
			await process_frame

	# 1. Close-up right as port 2 fires: heavy crouch, +25 deg pod, launch flash & rocket emerging!
	await step_sim.call(10)
	await snap(mech.global_position+Vector3(1.4,2.4,0.6),10.5,"ubermech_barrage_close")

	# 2. Mid-salvo arcing shot: all 6 curved rockets + smoke trails fanning across the sky!
	await step_sim.call(36)
	var mid := mech.global_position.lerp(enemy.global_position,0.45)+Vector3(0,2.8,0)
	await snap(mid,26.0,"ubermech_barrage_arc")

	# 3. Play-zoom full 25 m siege view right as first rockets dive & explode around the enemy!
	await step_sim.call(26)
	await snap(mid,32.0,"ubermech_barrage_playzoom")

	# 4. Impact close-up as staggered rockets slam into the target with fiery bursts!
	await step_sim.call(14)
	await snap(enemy.global_position+Vector3(0,1.6,0),13.5,"ubermech_barrage_impact")

	game.free()
	print("UBERMECH_POD_VOLLEY_RUNTIME_CHECK_PASSED")
	quit(TestOutput.exit_code())
