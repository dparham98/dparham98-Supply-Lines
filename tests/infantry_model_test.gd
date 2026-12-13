extends SceneTree
# Headless: the Infantry's rigged model (assets/models/units/infantry.glb via scenes/models/infantry_model.tscn)
# faces -Z, stands 1.8 m on the ground, carries Rest/Run/Hack/Shoot clips, and the unit agent drives
# them: a step plays Run at the unit's pace, gathering plays Hack with the saw teeth running, a shot
# plays Shoot once with a muzzle flash and light, and returns to Rest. Impact and damage arrive in the same tick.
const Bounds = preload("res://scripts/units/selection_bounds.gd")
var game: Node3D
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
func actor(id: String, team: String, point: Vector3) -> Node3D:
	var unit = load("res://scenes/gameplay/"+id+".tscn").instantiate()
	unit.team = team
	game.get_node("Entities/Units").add_child(unit)
	unit.set_process(false)
	for cell in unit._claimed.duplicate(): unit._release(cell)
	unit.global_position = point
	return unit
func step(unit: Node3D, model: Node3D, frames: int) -> void:
	for i in range(frames):
		unit._process(1.0/60)
		model._process(1.0/60)
		if model.player: model.player.advance(1.0/60)
func run() -> void:
	game = load("res://scenes/maps/resource_skirmish.tscn").instantiate()
	root.add_child(game)
	await process_frame
	game.set_process(false)
	for node in get_nodes_in_group("units"): node.set_process(false)
	var origin := Vector3(180,0,180)
	var unit := actor("infantry","player",origin)
	await process_frame
	var model = unit.get_node("Visuals/Model")
	if not check(model.scene_file_path == "res://scenes/models/infantry_model.tscn" and model.has_method("set_motion"),"Infantry does not use the animated model"): return
	var player: AnimationPlayer = model.player
	if not check(player != null and player.has_animation("Rest") and player.has_animation("Run") and player.has_animation("Hack") and player.has_animation("Shoot"),"Infantry clips missing: %s" % [player.get_animation_list() if player else []]): return
	for looping in ["Rest","Run","Hack","Build","Carry","CarryIdle","Rev"]:
		if not check(player.get_animation(looping).loop_mode == Animation.LOOP_LINEAR,"%s should loop" % looping): return
	if not check(player.get_animation("Shoot").loop_mode == Animation.LOOP_NONE,"Shoot should play once"): return
	if not check(model.skeleton != null and model.skeleton.get_bone_count() == 65,"Infantry skeleton missing"): return
	if not check(absf(player.get_animation("Shoot").length-14.0/24.0) < 0.04,"Shoot should have its held lead-in: %.3f s" % player.get_animation("Shoot").length): return
	var flash_bone: int = model.skeleton.find_bone("flash")
	if not check(flash_bone >= 0 and model.flash_light != null,"Muzzle flash bone or light missing"): return
	for clip in ["Rest","Run","Hack"]:
		player.play(clip); player.seek(0.1,true); model.skeleton.force_update_all_bone_transforms()
		if not check(model.skeleton.get_bone_pose_scale(flash_bone).x < 0.05,"%s should keep the flash shut" % clip): return
	# One skinned body, two surfaces including the shared team paint. The full body is kept whole for Ultra model detail,
	# with simpler versions generated on import for the other levels (docs/SETTINGS.md).
	var meshes := Bounds.meshes(unit)
	if not check(meshes.size() == 1,"Expected a single skinned body"): return
	var body := meshes[0]
	var tris := 0
	for i in body.mesh.get_surface_count():
		tris += body.mesh.surface_get_arrays(i)[Mesh.ARRAY_INDEX].size()/3
	if not check(body.skin != null and body.mesh.get_surface_count() == 2 and tris >= 306432 and body.get_active_material(0) is ShaderMaterial,"Full body bake missing or reduced: %d" % tris): return
	var body_lods: Array = RenderingServer.mesh_get_surface(body.mesh.get_rid(),0).get("lods",[])
	if not check(body_lods.size() > 0,"The Deforester's body should have simpler versions for lower model detail"): return
	var low := INF; var high := -INF; var left := INF; var right := -INF
	for mesh in meshes:
		for i in range(8):
			var p: Vector3 = unit.global_transform.affine_inverse()*(mesh.global_transform*mesh.get_aabb().get_endpoint(i))
			low = minf(low,p.y); high = maxf(high,p.y); left = minf(left,p.x); right = maxf(right,p.x)
	if not check(absf(low) < 0.05 and high > 1.6 and high < 2.0 and right-left < 1.4,"Infantry size wrong: y %.2f..%.2f x %.2f..%.2f" % [low,high,left,right]): return
	if not check(model.muzzle_position().z < unit.global_position.z,"Deforester should face -Z"): return
	unit.state = "Constructing"
	unit._animate()
	model._process(0.01)
	if not check(model.current_clip() == &"Build","Constructing needs the welding clip"): return
	unit.state = "Idle"
	# Idle before any report.
	step(unit,model,3)
	if not check(model.motion() == &"idle" and model.current_clip() == &"Rest" and player.is_playing(),"Idle should play Rest, got %s" % model.current_clip()): return
	# Walking plays Run at the unit's pace.
	unit.command_move(origin+Vector3(6,0,0))
	step(unit,model,30)
	if not check(unit.global_position != origin,"Infantry did not move"): return
	if not check(model.motion() == &"run" and model.current_clip() == &"Run","Walking should play Run, got %s/%s" % [model.motion(),model.current_clip()]): return
	if not check(is_equal_approx(player.speed_scale,unit.move_speed/model.run_reference_speed),"Run pace should follow move speed: %.2f" % player.speed_scale): return
	# Gathering plays Hack and runs the saw teeth.
	unit._stop_route(); unit.order = "idle"
	unit.state = "Gathering"; unit._work_timer = 0.0; unit._animate(); model._process(1.0/60)
	if not check(model.current_clip() == &"Hack","Gathering should play Hack, got %s" % model.current_clip()): return
	# One full-bodied blow per extraction, at very nearly the speed it was animated.
	if not check(is_equal_approx(unit.harvest_interval,1.2),"Gather cycle should be 1.2 s, got %.2f" % unit.harvest_interval): return
	if not check(is_equal_approx(player.speed_scale,player.get_animation("Hack").length/unit.harvest_interval) and absf(player.speed_scale-1.0) < 0.05,"Hack pace should fit one swing per cycle: %.2f" % player.speed_scale): return
	if not check(player.current_animation_position < 0.05,"Hack should restart with the work cycle"): return
	var tooth: int = model.skeleton.find_bone("link_01")
	if tooth < 0: tooth = model.skeleton.find_bone("link.01")
	if not check(tooth >= 0,"Missing moving teeth"): return
	var start_link: Vector3 = model.skeleton.get_bone_pose_position(tooth)
	for i in 15: player.advance(1.0/60)
	if not check(model.skeleton.get_bone_pose_position(tooth).distance_to(start_link) > 0.1,"Chain failed to travel"): return
	unit.state = "Idle"; unit._animate(); model._process(1.0/60)
	if not check(model.current_clip() == &"Rest","Teeth should stop and Rest resume when idle"): return
	# A shot plays Shoot once from the pistol, then Rest returns.
	# 2 m ahead of where the walk stopped, whatever the walking speed.
	var foe := actor("hostile","enemy",Vector3(unit.global_position.x+2,origin.y,origin.z))
	await process_frame
	var health_before: int = foe.health
	# Let Rest settle: at twice the walking pace the blend out of Run still swings the arm a second later.
	for i in range(60):
		model._process(1.0/60)
		player.advance(1.0/60)
	var muzzle: Vector3 = model.muzzle_position()
	if not check(muzzle.y > 0.5 and muzzle.y < 1.3 and Vector2(muzzle.x-unit.global_position.x,muzzle.z-unit.global_position.z).length() < 0.8,"Muzzle should be at the pistol: %s" % (muzzle-unit.global_position)): return
	step(unit,model,1)
	if not check(foe.health < health_before,"Infantry did not fire"): return
	if not check(model.acting() and model.current_clip() == &"Shoot","A shot should play Shoot, got %s" % model.current_clip()): return
	# Flash, target sparks and damage occur together.
	if not check(model.skeleton.get_bone_pose_scale(flash_bone).x > 0.5 and model.flash_light.visible and model.flash_light.light_energy > 0.5,"The shot should light the muzzle flash (scale %.2f)" % model.skeleton.get_bone_pose_scale(flash_bone).x): return
	var bullets := game.get_children().filter(func(n): return n.get_script() == preload("res://scripts/gameplay/projectile.gd"))
	if not check(bullets.is_empty(),"The Deforester must not fire a traveling round"): return
	var hits := game.get_children().filter(func(n): return n.scene_file_path == "res://scenes/gameplay/round_table_impact.tscn")
	if not check(hits.size() == 1 and hits[0].global_position.distance_to(foe.global_position+Vector3.UP) < 1.2,"Expected immediate sparks on target"): return
	# The gun line, not the face, runs through the target: the pistol sits beside the body, so the body turns past it.
	step(unit,model,6)
	var gun_from: Vector3 = model.muzzle_position(); var gun_dir: Vector3 = model.gun_direction()
	gun_from.y = 0; gun_dir.y = 0; gun_dir = gun_dir.normalized()
	var to_foe: Vector3 = Vector3(foe.global_position.x,0,foe.global_position.z)-gun_from
	var miss: float = (to_foe-gun_dir*to_foe.dot(gun_dir)).length()
	if not check(model.has_gun_line() and to_foe.dot(gun_dir) > 0 and miss < 0.25,"Gun line misses the target by %.2f m (dir %s)" % [miss,gun_dir]): return
	var barrel: Vector3 = (model.skeleton.global_transform.basis*model.skeleton.get_bone_global_pose(flash_bone).basis.y).normalized()
	if not check(barrel.dot(model.gun_direction()) > 0.995,"Gun line should follow the barrel, dot %.4f" % barrel.dot(model.gun_direction())): return
	var face_yaw: float = atan2(-(foe.global_position.x-unit.global_position.x),-(foe.global_position.z-unit.global_position.z))
	if not check(absf(angle_difference(unit.get_node("Visuals").rotation.y,face_yaw)) > deg_to_rad(2),"Body should turn past the face line so the offset gun lines up"): return
	# Between shots the gun stays up on the target; the next shot is a recoil from that pose, not from Rest.
	step(unit,model,45)
	if not check(not model.acting() and model.motion() == &"aim" and player.assigned_animation == "Shoot" and not player.is_playing(),"Gun should hold its aim between shots (motion %s, clip %s)" % [model.motion(),player.assigned_animation]): return
	var held: Vector3 = model.muzzle_position()
	if not check(held.y > 0.95,"Held aim should keep the pistol raised, muzzle y %.2f" % held.y): return
	if not check(model.skeleton.get_bone_pose_scale(flash_bone).x < 0.05 and not model.flash_light.visible,"Flash should be out between shots"): return
	var health_mid: int = foe.health
	for i in range(90):
		step(unit,model,1)
		if foe.health < health_mid: break
	if not check(foe.health < health_mid and model.acting() and player.is_playing() and player.current_animation == "Shoot","Second shot should play the recoil from the held pose"): return
	foe.free()
	await process_frame
	step(unit,model,45)
	if not check(not model.acting() and model.motion() == &"idle" and model.current_clip() == &"Rest","Rest should return once the target is gone, got %s" % model.current_clip()): return
	if not check(model.muzzle_position().y < 0.9,"Pistol should drop at Rest"): return
	print("INFANTRY_MODEL_TEST_PASSED"); quit()
