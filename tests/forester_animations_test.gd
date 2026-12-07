extends SceneTree
## Verifies Forester Maiden animation selection and kit visibility across Farm development,
## building construction, non-food gathering, and carrying (forester_animator.gd).

func check(ok: bool, message: String) -> bool:
	if not ok:
		push_error(message)
		quit(1)
	return ok

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	root.size = Vector2i(1280, 900)
	var game: Node3D = load("res://scenes/maps/arthurian_skirmish.tscn").instantiate()
	root.add_child(game)
	await process_frame

	var forester: Node3D = null
	for u in get_nodes_in_group("units"):
		var s = u.get("unit_stats")
		if s != null and s.unit_id == &"forester_maiden":
			forester = u
			break
	if not check(forester != null, "Missing ForesterMaiden in arthurian_skirmish"): return
	forester.set_process(false)

	var anim: Node = forester.get_node("Visuals/Model")
	var player: AnimationPlayer = anim.player
	if not check(player != null, "ForesterMaiden missing AnimationPlayer"): return

	var sunhat := anim.find_child("Sunhat", true, false) as MeshInstance3D
	var kerchief := anim.find_child("Kerchief", true, false) as MeshInstance3D
	var cultivator := anim.find_child("FarmingTool", true, false) as MeshInstance3D
	var hammer := anim.find_child("BuildingHammer", true, false) as MeshInstance3D
	var axe := anim.find_child("WoodcuttingAxe", true, false) as MeshInstance3D
	var load_mesh := anim.find_child("MaterialLoad", true, false) as MeshInstance3D
	var basket := anim.find_child("FoodBasket", true, false) as MeshInstance3D
	if not check(sunhat != null and kerchief != null and cultivator != null and hammer != null and axe != null and load_mesh != null and basket != null, "Missing Forester kit meshes"):
		return

	var dummy_plan := Node3D.new()
	dummy_plan.set_meta("kind", &"farm")
	# Use a minimal object with a `kind` property matching ConstructionPlan.
	var plan_script := GDScript.new()
	plan_script.source_code = "extends Node3D\nvar kind := &\"farm\"\n"
	plan_script.reload()
	dummy_plan.set_script(plan_script)
	root.add_child(dummy_plan)

	# 1. Constructing a Farm: Till + Sunhat + FarmingTool (developing the field)
	forester.order = "construct"
	forester.order_target = dummy_plan
	forester.state = "Constructing"
	forester.cargo = 0
	anim.set_motion(&"work", 1.0)
	anim._process(0.0)
	if not check(player.assigned_animation == &"Till", "Farm construction should play Till, got %s" % player.assigned_animation): return
	if not check(sunhat.visible and cultivator.visible, "Farm construction should show Sunhat and FarmingTool"): return
	if not check(not kerchief.visible and not hammer.visible and not basket.visible, "Farm construction should hide Kerchief, Hammer, and Basket"): return

	# 2. Constructing a House: Build + Kerchief + BuildingHammer
	dummy_plan.kind = &"house"
	anim.set_motion(&"work", 1.0)
	anim._process(0.0)
	if not check(player.assigned_animation == &"Build", "House construction should play Build, got %s" % player.assigned_animation): return
	if not check(kerchief.visible and hammer.visible, "House construction should show Kerchief and BuildingHammer"): return
	if not check(not sunhat.visible and not cultivator.visible, "House construction should hide Sunhat and FarmingTool"): return

	# 3. Gathering non-wood materials: Gather + bare gloved hands (no phantom log bundle)
	var pile := Node3D.new()
	var pile_script := GDScript.new()
	pile_script.source_code = "extends Node3D\nvar resource_kind := &\"iron\"\n"
	pile_script.reload()
	pile.set_script(pile_script)
	pile.add_to_group("material_piles")
	root.add_child(pile)
	forester.order = "gather"
	forester.order_target = pile
	forester.source = pile
	forester.state = "Gathering"
	forester.cargo = 0
	anim.set_motion(&"work", 1.5)
	anim._process(0.0)
	if not check(player.assigned_animation == &"Gather", "Gathering pile should play Gather, got %s" % player.assigned_animation): return
	if not check(not load_mesh.visible and not axe.visible and not hammer.visible and not cultivator.visible, "Gathering should use bare hands"): return

	# 4. Carrying non-food materials: Carry + MaterialLoad
	forester.order = "return"
	forester.cargo = 12
	forester.cargo_kind = &"iron"
	anim.set_motion(&"run", 1.0)
	anim._process(0.0)
	if not check(player.assigned_animation == &"Carry", "Carrying iron should play Carry, got %s" % player.assigned_animation): return
	if not check(load_mesh.visible and kerchief.visible, "Carrying should show MaterialLoad and Kerchief"): return

	print("FORESTER_ANIMATIONS_TEST_PASSED")
	quit(0)
