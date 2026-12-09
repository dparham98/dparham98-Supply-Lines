extends SceneTree
## Verifies Forester Maiden animation selection and kit visibility across Farm development,
## building construction, wood chopping, iron/coal mining, loose-pile gathering, and
## material-specific carrying (Wood, Iron, Coal).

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
	var hoe := anim.find_child("FarmingTool", true, false) as MeshInstance3D
	var pick := anim.find_child("MiningPick", true, false) as MeshInstance3D
	var hammer := anim.find_child("BuildingHammer", true, false) as MeshInstance3D
	var axe := anim.find_child("WoodcuttingAxe", true, false) as MeshInstance3D
	var wood_load := anim.find_child("MaterialLoad", true, false) as MeshInstance3D
	var iron_load := anim.find_child("IronLoad", true, false) as MeshInstance3D
	var coal_load := anim.find_child("CoalLoad", true, false) as MeshInstance3D
	var basket := anim.find_child("FoodBasket", true, false) as MeshInstance3D
	if not check(sunhat != null and kerchief != null and hoe != null and pick != null and hammer != null and axe != null and wood_load != null and iron_load != null and coal_load != null and basket != null, "Missing Forester kit meshes"):
		return

	var plan_script := GDScript.new()
	plan_script.source_code = "extends Node3D\nvar kind := &\"farm\"\n"
	plan_script.reload()
	var dummy_plan := Node3D.new()
	dummy_plan.set_script(plan_script)
	root.add_child(dummy_plan)

	# 1. Constructing a Farm: Till + Sunhat + FarmingTool (broad field hoe)
	forester.order = "construct"
	forester.order_target = dummy_plan
	forester.state = "Constructing"
	forester.cargo = 0
	anim.set_motion(&"work", 1.0)
	anim._process(0.0)
	if not check(player.assigned_animation == &"Till", "Farm construction should play Till, got %s" % player.assigned_animation): return
	if not check(sunhat.visible and hoe.visible, "Farm construction should show Sunhat and FarmingTool"): return
	if not check(not kerchief.visible and not hammer.visible and not pick.visible and not axe.visible and not basket.visible, "Farm construction should hide other tools"): return

	# 2. Constructing a House: Build + Kerchief + BuildingHammer (framing hammer)
	dummy_plan.kind = &"house"
	anim.set_motion(&"work", 1.0)
	anim._process(0.0)
	if not check(player.assigned_animation == &"Build", "House construction should play Build, got %s" % player.assigned_animation): return
	if not check(kerchief.visible and hammer.visible, "House construction should show Kerchief and BuildingHammer"): return
	if not check(not sunhat.visible and not hoe.visible and not pick.visible, "House construction should hide Farm/Mine tools"): return

	# 3. Mining an Iron deposit: Mine + MiningPick
	var src_script := GDScript.new()
	src_script.source_code = "extends Node3D\nvar resource_kind := &\"iron\"\n"
	src_script.reload()
	var mine_node := Node3D.new()
	mine_node.set_script(src_script)
	root.add_child(mine_node)
	forester.order = "gather"
	forester.order_target = mine_node
	forester.source = mine_node
	forester.state = "Gathering"
	forester.cargo = 0
	anim.set_motion(&"work", 1.5)
	anim._process(0.0)
	if not check(player.assigned_animation == &"Mine", "Mining iron should play Mine, got %s" % player.assigned_animation): return
	if not check(pick.visible and not axe.visible and not hammer.visible and not hoe.visible, "Mining should show MiningPick only"): return

	# 4. Mining Coal seam: Mine + MiningPick
	mine_node.resource_kind = &"coal"
	anim.set_motion(&"work", 1.5)
	anim._process(0.0)
	if not check(player.assigned_animation == &"Mine" and pick.visible, "Mining coal should play Mine with MiningPick"): return

	# 5. Chopping standing Wood: Chop + WoodcuttingAxe
	mine_node.resource_kind = &"wood"
	anim.set_motion(&"work", 1.5)
	anim._process(0.0)
	if not check(player.assigned_animation == &"Chop" and axe.visible and not pick.visible, "Chopping wood should play Chop with WoodcuttingAxe"): return

	# 6. Gathering from a loose pile: Gather + bare gloved hands
	var pile := Node3D.new()
	pile.set_script(src_script)
	pile.resource_kind = &"iron"
	pile.add_to_group("material_piles")
	root.add_child(pile)
	forester.order_target = pile
	forester.source = pile
	anim.set_motion(&"work", 1.5)
	anim._process(0.0)
	if not check(player.assigned_animation == &"Gather", "Gathering pile should play Gather, got %s" % player.assigned_animation): return
	if not check(not wood_load.visible and not iron_load.visible and not coal_load.visible and not axe.visible and not pick.visible and not hammer.visible and not hoe.visible, "Gathering loose pile should use bare hands"): return

	# 7. Carrying distinct materials: Iron -> IronLoad, Coal -> CoalLoad, Wood -> MaterialLoad
	forester.order = "return"
	forester.cargo = 12
	forester.cargo_kind = &"iron"
	anim.set_motion(&"run", 1.0)
	anim._process(0.0)
	if not check(player.assigned_animation == &"Carry" and iron_load.visible and not wood_load.visible and not coal_load.visible, "Carrying iron should show IronLoad"): return

	forester.cargo_kind = &"coal"
	anim._process(0.0)
	if not check(player.assigned_animation == &"Carry" and coal_load.visible and not iron_load.visible and not wood_load.visible, "Carrying coal should show CoalLoad"): return

	forester.cargo_kind = &"wood"
	anim._process(0.0)
	if not check(player.assigned_animation == &"Carry" and wood_load.visible and not iron_load.visible and not coal_load.visible, "Carrying wood should show MaterialLoad"): return

	print("FORESTER_ANIMATIONS_TEST_PASSED")
	quit(0)
