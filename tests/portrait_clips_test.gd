extends SceneTree
# Headless: the animated portraits (docs/UNIT_PORTRAITS.md). Selected, the Deforester's clips play over the still
# portrait, covering the frame; over ten minutes the idle clip takes most of the time, both other clips play, never
# the same one twice running, each switch fades, and an idle clip always comes between them. The Round Table Marine,
# Azure Dragon and Ubermech play theirs too. A Derailer or a Depot shows no clip.
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
func run() -> void:
	var game: Node3D = load("res://scenes/maps/resource_skirmish.tscn").instantiate()
	root.add_child(game)
	for frame in range(3): await process_frame
	game.set_process(false)
	var hud = game.get_node("Interface")
	var portrait: TextureRect = hud.get_node("Bottom/Body/Row/Ornament/Portrait")
	var player: Control = portrait.get_node("Clip")
	var infantry: Node3D
	for unit in get_nodes_in_group("units"):
		unit.set_process(false); unit.set_selected(false)
		if infantry == null and unit.team == "player" and unit.unit_stats != null and unit.unit_stats.unit_id == &"infantry": infantry = unit
	if not check(infantry != null,"No Deforester"): return
	if not check(not player.visible,"Nothing selected: no clip"): return
	infantry.set_selected(true)
	game.selected_building = null
	for frame in range(3): await process_frame
	var clips: PortraitClips = player.clips
	if not check(portrait.visible and player.is_visible_in_tree() and clips != null and clips.resource_path == "res://assets/ui/portraits/infantry_clips.tres","A selected Deforester should play its clips"): return
	if not check(player.get_global_rect().is_equal_approx(portrait.get_global_rect()),"The clip should cover the portrait frame"): return
	if not check(clips.specials.size() == 2 and clips.idle.get_size() == Vector2(2160,2135) and clips.frame_size(clips.idle) == Vector2(360,427),"Three sheets of 30 frames, 360 x 427 each"): return
	for sheet in [clips.idle] + clips.specials:
		if not check(sheet.get_size() == clips.idle.get_size(),"Every sheet the same size"): return
	# Ten minutes, in steps of a 60 fps frame.
	player.set_process(false)
	var seconds := {0: 0.0, 1: 0.0, 2: 0.0}
	var played: Array[int] = [player.clip]
	var fades := 0
	var step := 1.0/60
	for i in range(int(600/step)):
		var before: int = player.clip
		player.advance(step)
		seconds[player.clip] += step
		if player.clip != before:
			played.append(player.clip)
			if player.fade >= 0.9 and player.faded == before: fades += 1
	var idle_share: float = seconds[0]/600.0
	print("idle %.0f%%, revving %.0f s, talking %.0f s, %d switches" % [idle_share*100,seconds[1],seconds[2],played.size()-1])
	if not check(idle_share >= 0.7 and idle_share <= 0.9,"The idle clip should take most of the time: %.2f" % idle_share): return
	if not check(seconds[1] > 0 and seconds[2] > 0,"Both other clips should play"): return
	if not check(fades == played.size()-1,"Every switch should fade: %d of %d" % [fades,played.size()-1]): return
	for i in range(1,played.size()):
		if not check((played[i] == 0) != (played[i-1] == 0),"Idle should come between other clips: %s" % str(played)): return
	for i in range(2,played.size()):
		if played[i] != 0 and not check(played[i] != played[i-2],"The same clip twice running: %s" % str(played)): return
	# Round Table Marine: three seamless sheets of 30 frames, 360 x 427 each.
	infantry.set_selected(false)
	var marine: Node3D = load("res://scenes/gameplay/round_table_marine.tscn").instantiate()
	marine.position = game.depot.global_position + Vector3(8,0,10)
	marine.team = "player"
	game.get_node("Entities/Units").add_child(marine)
	marine.set_process(false)
	marine.set_selected(true)
	for frame in range(3): await process_frame
	var marine_clips: PortraitClips = player.clips
	if not check(portrait.visible and player.is_visible_in_tree() and marine_clips != null and marine_clips.resource_path == "res://assets/ui/portraits/round_table_marine_clips.tres","A selected Round Table Marine should play its clips"): return
	if not check(player.get_global_rect().is_equal_approx(portrait.get_global_rect()),"The Marine's clip should cover the portrait frame"): return
	if not check(marine_clips.specials.size() == 2 and marine_clips.idle.get_size() == Vector2(2160,2135) and marine_clips.frame_size(marine_clips.idle) == Vector2(360,427),"Three Marine sheets of 30 frames, 360 x 427 each"): return
	for sheet in [marine_clips.idle] + marine_clips.specials:
		if not check(sheet.get_size() == marine_clips.idle.get_size(),"Every Marine sheet the same size"): return
	marine.set_selected(false)
	marine.queue_free()
	# Azure Dragon: three seamless sheets of 30 frames, 360 x 427 each.
	var dragon: Node3D = load("res://scenes/gameplay/azure_dragon.tscn").instantiate()
	dragon.position = game.depot.global_position + Vector3(12,0,10)
	dragon.team = "player"
	game.get_node("Entities/Units").add_child(dragon)
	dragon.set_process(false)
	dragon.set_selected(true)
	for frame in range(3): await process_frame
	var dragon_clips: PortraitClips = player.clips
	if not check(portrait.visible and player.is_visible_in_tree() and dragon_clips != null and dragon_clips.resource_path == "res://assets/ui/portraits/azure_dragon_clips.tres","A selected Azure Dragon should play its clips"): return
	if not check(player.get_global_rect().is_equal_approx(portrait.get_global_rect()),"The Dragon's clip should cover the portrait frame"): return
	if not check(dragon_clips.specials.size() == 2 and dragon_clips.idle.get_size() == Vector2(2160,2135) and dragon_clips.frame_size(dragon_clips.idle) == Vector2(360,427),"Three Dragon sheets of 30 frames, 360 x 427 each"): return
	for sheet in [dragon_clips.idle] + dragon_clips.specials:
		if not check(sheet.get_size() == dragon_clips.idle.get_size(),"Every Dragon sheet the same size"): return
	dragon.set_selected(false)
	dragon.queue_free()
	var mech: Node3D = load("res://scenes/gameplay/ubermech.tscn").instantiate()
	mech.position = game.depot.global_position + Vector3(10,0,12)
	mech.team = "player"
	game.get_node("Entities/Units").add_child(mech)
	mech.set_process(false)
	mech.set_selected(true)
	for frame in range(3): await process_frame
	var mech_clips: PortraitClips = player.clips
	if not check(player.is_visible_in_tree() and mech_clips != null and mech_clips.resource_path == "res://assets/ui/portraits/ubermech_clips.tres","Selecting an Ubermech should play its own clips"): return
	if not check(mech_clips.specials.size() == 2 and mech_clips.frames == 30 and mech_clips.fps == 10.0,"Ubermech idle, scan and talking each last three seconds"): return
	for sheet in [mech_clips.idle] + mech_clips.specials:
		if not check(sheet != null and mech_clips.frame_size(sheet) == Vector2(360,427),"Every Ubermech frame fits the portrait"): return
	mech.set_selected(false)
	mech.queue_free()
	# Others show no clip.
	var derailer: Node3D = load("res://scenes/gameplay/motorcycle.tscn").instantiate()
	derailer.position = game.depot.global_position + Vector3(10,0,12)
	derailer.team = "player"
	game.get_node("Entities/Units").add_child(derailer)
	derailer.set_selected(true)
	for frame in range(3): await process_frame
	if not check(portrait.visible and not player.visible and player.clips == null,"A Derailer shows its still portrait only"): return
	derailer.set_selected(false)
	game.selected_building = game.depot
	for frame in range(3): await process_frame
	if not check(portrait.visible and not player.visible,"A Depot shows no clip"): return
	print("PORTRAIT_CLIPS_TEST_PASSED")
	quit(0)
