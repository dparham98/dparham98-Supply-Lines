extends SceneTree
# Headless: the main menu, the match it sets up, and the pause menu (docs/MAIN_MENU.md). The game opens on the menu;
# the factions list the Cyborgs and the Arthurian Knights, open on both rows (the Knights AI, docs/KNIGHTS_AI.md). Start match loads Two Lakes against the East
# AI. Esc pauses into the pause menu, which holds the keyboard until Esc resumes, and an armed command takes Esc
# first. The sandbox clears the East start and switches its AI off. Spectating switches on the West AI, lifts the
# fog for the view and leaves the HUD only inspecting. The pause menu's Main menu goes back to the menu. Choosing the
# Knights puts a Keep and two Forester Maidens at the West start in place of the Cyborg start.
# The menu's background is a looping clip (a placeholder over Two Lakes), never the first map's picture.
# The menu opens on its front screen, whose tiles (and their keys) open VS AI, the ladder, custom games and the options;
# Esc goes back. Your side's card shows the Ubermech for the Cyborgs (firing its laser and pod volley) and the Round Table Marine for the Knights (inspecting his carbine). The
# ladder searches without finding anyone, its faction locked while it does, and Practice vs AI plays the queued faction.
# Custom games list no lobbies; a hosted lobby waits on an open slot and starts with the computer or a closed slot, and
# the menu opens on the screen a match was started from.
var setup: Node
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
func check_hud_frame(game: Node, texture_path: String) -> bool:
	for side in ["Left", "Right"]:
		var panel: NinePatchRect = game.get_node("Interface/HudFrame/" + side)
		if not check(panel.texture != null and panel.texture.resource_path == texture_path, "%s HUD panel should use %s" % [side, texture_path]): return false
	return true
func key(node: Node, code: Key, unhandled := true) -> InputEventKey:
	var event := InputEventKey.new()
	event.keycode = code
	event.physical_keycode = code
	event.pressed = true
	if unhandled: node._unhandled_input(event)
	else: node._input(event)
	return event
## Starts a match from the menu's own controls and waits for the map.
func start_from_menu(menu: Control, mode_button: String) -> Node:
	menu.get_node("%"+mode_button).button_pressed = true
	if not menu.start(): return null
	return await wait_for_map()
## Waits for a match that has been started to load.
func wait_for_map() -> Node:
	# The match loads, builds and warms up behind the loading screen (docs/LOADING_SCREEN.md).
	for frame in range(1200):
		await process_frame
		if not setup.loading and current_scene != null and current_scene.is_in_group("skirmish") and current_scene.is_node_ready(): break
	for frame in range(3): await process_frame
	return current_scene if current_scene != null and current_scene.is_in_group("skirmish") else null
func open_menu() -> Control:
	change_scene_to_file(ProjectSettings.get_setting("application/run/main_scene"))
	return await menu_opened()
func menu_opened() -> Control:
	for frame in range(10):
		await process_frame
		if current_scene != null and current_scene.name == "MainMenu": break
	return current_scene as Control
func select(option: OptionButton, index: int) -> void:
	option.select(index)
	option.item_selected.emit(index)
## The background: a muted clip that loops over its poster, covering the screen, and not the first map's picture
## anywhere in the menu (docs/MAIN_MENU.md, The background).
func check_background(menu: Control) -> bool:
	var background: Control = menu.get_node("%Background")
	var video: VideoStreamPlayer = background.get_node("%Video")
	if not check(video.stream is VideoStreamTheora and video.loop and video.volume_db <= -60.0,"The menu's background loops a muted clip"): return false
	if not check(background.playing(),"The clip plays behind the front screen"): return false
	if not check(background.get_node("%Poster").texture != null,"A poster shows under the clip"): return false
	if not check(video.size.x >= background.size.x-1 and video.size.y >= background.size.y-1 and is_equal_approx(video.size.x/video.size.y,background.video_aspect),"The clip covers the screen in its own shape: %s on %s" % [video.size,background.size]): return false
	for node in menu.find_children("*","TextureRect",true,false):
		if not check(node.texture == null or node.texture.resource_path != "res://assets/maps/source_map.png","No part of the menu shows the first map: %s" % node.get_path()): return false
	return true
## The front screen and the screens its tiles open, each one's card, the ladder's search and the lobbies.
func check_screens(menu: Control) -> bool:
	if not check(menu.screen == "Front" and menu.get_node("%Front").visible and not menu.get_node("%Skirmish").visible,"The menu opens on its front screen"): return false
	for target in menu.TILES:
		var tile: Button = menu.get_node("%"+menu.TILES[target])
		tile.pressed.emit()
		if not check(menu.screen == target and menu.get_node("%"+target).visible and not menu.get_node("%Front").visible,"%s should open %s" % [tile.name,target]): return false
		key(menu,KEY_ESCAPE)
		if not check(menu.screen == "Front" and menu.get_node("%Front").visible and tile.has_focus(),"Esc should go back from %s to the front, on its tile" % target): return false
	# A tile's key opens it too.
	var l := InputEventKey.new()
	l.keycode = KEY_L; l.physical_keycode = KEY_L; l.pressed = true
	root.push_input(l)
	if not check(menu.screen == "Ladder","L should open the ladder"): return false
	menu.get_node("%LadderBack").pressed.emit()
	if not check(menu.screen == "Front","Back should return to the front"): return false
	# VS AI: your card shows your faction's unit, in its frame.
	menu.get_node("%VsAITile").pressed.emit()
	var card: Control = menu.get_node("%SkirmishCard")
	var preview: Control = card.preview()
	if not check(preview.shown == "Ubermech" and preview.model("Ubermech").is_visible_in_tree() and not preview.model("Marine").visible,"The Cyborgs' card shows the Ubermech"): return false
	# The card names the faction only, not its unit.
	if not check(card.get_node("%FactionName").text == "CYBORGS" and not card.get_node("%Detail").visible,"The card should name only the faction: '%s'" % card.get_node("%Detail").text): return false
	select(menu.get_node("%PlayerFaction"),1)
	if not check(preview.shown == "Marine" and preview.model("Marine").is_visible_in_tree() and not preview.model("Ubermech").visible and card.get_node("%Frame").shown() == card.get_node("%Frame").knights_frame,"The Knights' card shows the Round Table Marine, in the Knights' frame"): return false
	# Its flourish: the Marine looks his carbine over, and the clip ends on his rest pose, where he holds.
	preview.flourish()
	var marine: Node3D = preview.model()
	if not check(marine.acting() and marine.current_clip() == preview.INSPECT,"The Marine should inspect his carbine: %s" % marine.current_clip()): return false
	var inspect: Animation = marine.player.get_animation(preview.INSPECT)
	if not check(inspect.length > 2.0 and not marine.player.has_animation(&"Rest"),"The Inspect clip should be a few seconds long, back to the rest pose"): return false
	var skeleton: Skeleton3D = marine.skeleton
	var hand := skeleton.find_bone("hand.R")
	marine.player.seek(inspect.length,true)
	var ends_at: Transform3D = skeleton.get_bone_global_pose(hand)
	var rest: Transform3D = skeleton.get_bone_global_rest(hand)
	if not check(ends_at.origin.distance_to(rest.origin) < 0.001 and ends_at.basis.get_rotation_quaternion().angle_to(rest.basis.get_rotation_quaternion()) < 0.01,"The Inspect clip should end on the rest pose"): return false
	marine.player.seek(1.0,true)
	if not check(skeleton.get_bone_global_pose(hand).origin.y > rest.origin.y+0.03,"Midway the carbine should be raised"): return false
	select(menu.get_node("%PlayerFaction"),0)
	if not check(preview.shown == "Ubermech" and card.get_node("%Frame").shown() == card.get_node("%Frame").cyborgs_frame,"Back to the Cyborgs, the Ubermech"): return false
	# Chosen, the Ubermech fires: its laser, then its pod volley, into the preview's Shots.
	var shots: Node3D = preview.get_node("%Shots")
	if not check(preview.model().acting(),"Chosen, the Ubermech should fire"): return false
	preview._process(0.5)
	if not check(shots.get_child_count() >= 1,"The Ubermech's laser should show in the preview"): return false
	var before: int = shots.get_child_count()
	preview.flourish()
	preview._process(0.5)
	if not check(shots.get_child_count() > before,"The Ubermech's pod volley should show in the preview"): return false
	menu.get_node("%ModeSpectate").button_pressed = true
	if not check(card.side == "WEST AI","Spectating, the card is the West AI's"): return false
	menu.get_node("%ModeAI").button_pressed = true
	key(menu,KEY_ESCAPE)
	# The ladder: your unit on your side, the opponent unknown.
	menu.get_node("%LadderTile").pressed.emit()
	var you: Control = menu.get_node("%LadderYou")
	var them: Control = menu.get_node("%LadderOpponent")
	if not check(you.preview().shown == "Ubermech" and you.preview().model("Ubermech").is_visible_in_tree() and them.preview().cycling() and them.get_node("%Unknown").visible,"Queuing as the Cyborgs shows the Ubermech against an unknown opponent"): return false
	if not check(not you.get_node("%Detail").visible and them.get_node("%Detail").visible and them.get_node("%Detail").text == "Not searching","Your card names only your faction; the opponent's says it isn't being searched for"): return false
	menu.get_node("%LadderKnights").button_pressed = true
	if not check(menu.ladder_faction == &"arthurian_knights" and you.preview().shown == "Marine" and you.preview().model("Marine").is_visible_in_tree(),"Queuing as the Knights shows the Round Table Marine"): return false
	menu.get_node("%LadderRandom").button_pressed = true
	if not check(you.preview().cycling() and you.get_node("%Unknown").visible and you.get_node("%FactionName").text == "RANDOM","Random shows both units as silhouettes"): return false
	menu.get_node("%LadderKnights").button_pressed = true
	# Find match: the clock runs, the faction is locked, the opponent's silhouettes turn over; none is found.
	if not check(them.preview().still and not menu.searching,"Before searching, the opponent stands still"): return false
	menu.get_node("%FindMatch").pressed.emit()
	if not check(menu.searching and menu.get_node("%LadderCyborgs").disabled and menu.get_node("%FindMatch").text == "Cancel search" and not them.preview().still,"Find match should search, the faction locked"): return false
	menu._process(2.5)
	if not check(menu.get_node("%QueueTime").text == "0:02" and menu.get_node("%QueueStatus").text.begins_with("Searching"),"The queue clock should run: %s" % menu.get_node("%QueueTime").text): return false
	var shown_before: String = them.preview().shown
	them.preview()._process(them.preview().cycle_every+0.1)
	if not check(them.preview().shown != shown_before,"The unknown opponent's silhouette should turn over while searching"): return false
	key(menu,KEY_ESCAPE)
	if not check(not menu.searching and menu.screen == "Ladder" and not menu.get_node("%LadderCyborgs").disabled and menu.get_node("%QueueTime").text == "0:00","Esc should stop the search first"): return false
	menu.set_searching(true)
	key(menu,KEY_ESCAPE)
	key(menu,KEY_ESCAPE)
	if not check(menu.screen == "Front" and not menu.searching,"A second Esc leaves the ladder"): return false
	# Custom games: no lobbies are listed; a listed one shows its details but can't be joined yet.
	menu.get_node("%CustomTile").pressed.emit()
	if not check(menu.get_node("%LobbiesEmpty").visible and not menu.get_node("%Lobbies").visible and menu.get_node("%JoinGame").disabled,"No lobbies: the empty state shows"): return false
	var listed: Array[Dictionary] = [{name = "Lake test", host = "Someone", map = "Two Lakes", players = "1/2"}]
	menu.show_lobbies(listed)
	var lobbies: Tree = menu.get_node("%Lobbies")
	if not check(lobbies.visible and not menu.get_node("%LobbiesEmpty").visible and lobbies.get_root().get_child_count() == 1,"A listed lobby shows as a row"): return false
	lobbies.get_root().get_first_child().select(0)
	menu._show_lobby()
	if not check(menu.get_node("%DetailName").text == "Lake test" and menu.get_node("%JoinGame").disabled,"Selecting a lobby shows it; joining waits for the online service"): return false
	menu.show_lobbies([] as Array[Dictionary])
	# Hosting: an open slot waits for a player; Computer and Closed can start.
	menu.get_node("%CreateFromEmpty").pressed.emit()
	if not check(menu.screen == "Lobby" and menu.get_node("%SlotType").selected == 0 and not menu.get_node("%LobbyStart").disabled,"Create game hosts a lobby, the computer in the other slot"): return false
	select(menu.get_node("%SlotType"),1)
	if not check(menu.get_node("%LobbyStart").disabled and not menu.start_lobby() and not setup.configured and menu.get_node("%SlotWaiting").visible and not menu.get_node("%SlotFaction").visible,"An open slot waits for a player"): return false
	select(menu.get_node("%SlotType"),2)
	if not check(not menu.get_node("%LobbyStart").disabled and menu.get_node("%SlotWaiting").text == "—","A closed slot can start"): return false
	select(menu.get_node("%SlotType"),0)
	select(menu.get_node("%HostFaction"),1)
	if not check(menu.get_node("%LobbyCard").preview().shown == "Marine","The lobby's card shows your faction's unit"): return false
	select(menu.get_node("%HostFaction"),0)
	key(menu,KEY_ESCAPE)
	if not check(menu.screen == "Custom","Esc in the lobby goes back to the list"): return false
	key(menu,KEY_ESCAPE)
	return check(menu.screen == "Front","and Esc again to the front")
func team_nodes(team: String) -> int:
	var count := 0
	for group in ["units","selectable_buildings","construction_plans"]:
		for node in get_nodes_in_group(group):
			if node.get("team") == team and not node.is_queued_for_deletion(): count += 1
	return count
func run() -> void:
	root.size = Vector2i(1280,900)
	setup = root.get_node_or_null("MatchSetup")
	if not check(setup != null and not setup.configured,"MatchSetup should be an autoload, unset at start"): return
	# The game opens on the menu.
	if not check(ProjectSettings.get_setting("application/run/main_scene") == "res://scenes/ui/main_menu.tscn","The main scene should be the menu"): return
	var menu := await open_menu()
	if not check(menu != null and menu.name == "MainMenu","The menu should open"): return
	if not check(menu.mode == "ai" and menu.get_node("%ModeAI").button_pressed,"The menu starts on one AI opponent"): return
	if not check_background(menu): return
	if not await check_screens(menu): return
	# The factions: Cyborgs first, chosen; the Knights open on both rows, since the Knights AI plays them.
	for name in ["PlayerFaction","EnemyFaction"]:
		var option: OptionButton = menu.get_node("%"+name)
		if not check(option.item_count == menu.FACTION_ORDER.size() and option.get_item_text(0) == "Cyborgs" and option.selected == 0,"%s lists the Cyborgs first, chosen" % name): return
	var mine: OptionButton = menu.get_node("%PlayerFaction")
	var theirs: OptionButton = menu.get_node("%EnemyFaction")
	if not check(mine.get_item_text(1) == "Arthurian Knights" and not mine.is_item_disabled(1),"You can choose the Knights: %s" % mine.get_item_text(1)): return
	if not check(theirs.get_item_text(1) == "Arthurian Knights" and not theirs.is_item_disabled(1),"The AI's row offers the Knights: %s" % theirs.get_item_text(1)): return
	if not check(setup.ai_playable(&"arthurian_knights") and setup.ai_playable(&"cyborgs"),"An AI side can be either faction"): return
	if not check(not setup.start("ai",&"no_such_faction"),"An unknown faction cannot be started"): return
	# Spectating, the West AI can be the Knights too, and the choice stays.
	mine.select(1)
	menu.get_node("%ModeSpectate").button_pressed = true
	if not check(not mine.is_item_disabled(1) and mine.selected == 1,"Spectating, the West AI can be the Knights"): return
	menu.get_node("%ModeAI").button_pressed = true
	mine.select(0)
	if not check(not mine.is_item_disabled(1) and mine.get_item_text(1) == "Arthurian Knights","Back to one AI, the Knights are still open"): return
	# The rows follow the mode.
	menu.get_node("%ModeSandbox").button_pressed = true
	if not check(menu.mode == "sandbox" and not menu.get_node("%EnemyRow").visible,"No opponent hides the opponent's faction"): return
	menu.get_node("%ModeSpectate").button_pressed = true
	if not check(menu.get_node("%PlayerSide").text == "West AI" and menu.get_node("%EnemySide").text == "East AI" and menu.get_node("%EnemyRow").visible,"Spectating names both AIs"): return
	# One AI opponent: Two Lakes with the East AI on and the West AI off.
	var game: Node = await start_from_menu(menu,"ModeAI")
	if not check(game != null and game.scene_file_path == setup.map_path(),"Start match should load Two Lakes"): return
	if not check(setup.configured and setup.mode == "ai" and setup.ai_opponents() == 1 and game.factions.player == &"cyborgs" and game.factions.enemy == &"cyborgs","The match is set up for one AI, Cyborgs both sides"): return
	if not check(game.enemy_player() != null and game.enemy_player().can_process() and game.player_ai() == null and not game.spectating,"The East AI plays; the West AI stays off"): return
	if not check(team_nodes("enemy") > 0 and game.fog_of_war().viewer == "player","The East start stands, under fog"): return
	# Pause menu: Esc opens it and pauses; keys stop there; Esc again resumes.
	var hud: CanvasLayer = game.get_node("Interface")
	var pause: Control = hud.get_node("PauseMenu")
	if not check(not pause.visible and not paused,"The pause menu starts closed"): return
	key(pause,KEY_ESCAPE)
	if not check(pause.visible and paused,"Esc should open the pause menu and pause"): return
	if not check(pause.get_node("%Match").text == setup.summary() and setup.summary().contains("1 AI"),"The pause menu names the match: %s" % pause.get_node("%Match").text): return
	# B would open the Build page; with the menu open it reaches nothing.
	var b := InputEventKey.new()
	b.keycode = KEY_B; b.physical_keycode = KEY_B; b.pressed = true
	root.push_input(b)
	if not check(not hud.global_build_open and pause.visible,"Keys should stop at the open pause menu"): return
	var esc := InputEventKey.new()
	esc.keycode = KEY_ESCAPE; esc.physical_keycode = KEY_ESCAPE; esc.pressed = true
	root.push_input(esc)
	if not check(not pause.visible and not paused,"Esc again should resume"): return
	# An armed command takes Esc first.
	game.pending_unit_command = "move"
	key(pause,KEY_ESCAPE)
	if not check(not pause.visible,"With a command armed, Esc should not open the menu"): return
	game.pending_unit_command = ""
	# The Menu button opens it too, and a game paused before stays paused after.
	paused = true
	hud.get_node("Bottom/Body/Header/Menu").pressed.emit()
	if not check(pause.visible and paused,"The Menu button opens the pause menu"): return
	pause.get_node("%Resume").pressed.emit()
	if not check(not pause.visible and paused,"Resume keeps a game that was paused before paused"): return
	paused = false
	# Main menu goes back to the menu, which remembers the match.
	pause.open()
	pause.get_node("%MainMenu").pressed.emit()
	for frame in range(10):
		await process_frame
		if current_scene != null and current_scene.name == "MainMenu": break
	menu = current_scene as Control
	if not check(menu != null and menu.name == "MainMenu" and not paused,"Main menu should go back to the menu, unpaused"): return
	if not check(menu.mode == "ai","The menu remembers the last match"): return
	# Sandbox: no opponent; the East start is cleared and its AI is off.
	game = await start_from_menu(menu,"ModeSandbox")
	if not check(game != null and game.sandbox and setup.ai_opponents() == 0,"The sandbox should load"): return
	await process_frame
	if not check(not game.enemy_player().can_process() and game.player_ai() == null,"No AI plays in the sandbox"): return
	if not check(team_nodes("enemy") == 0 and team_nodes("player") > 0,"The East start is cleared, the West start stays: %d enemy" % team_nodes("enemy")): return
	# Spectate: both AIs on, no fog for the view, the HUD only inspects and right-clicks give no orders.
	setup.to_menu()
	for frame in range(10):
		await process_frame
		if current_scene != null and current_scene.name == "MainMenu": break
	game = await start_from_menu(current_scene,"ModeSpectate")
	if not check(game != null and game.spectating and setup.spectating(),"Spectating should load"): return
	var west: Node = game.player_ai()
	if not check(west != null and west.team == "player" and west.opponent == "enemy" and game.enemy_player().can_process(),"Both AIs should play"): return
	var fog: Node = game.fog_of_war()
	fog.update_now()
	if not check(fog.viewer == "spectator" and fog.shade_texture().get_image().get_pixel(10,10).a < 0.5,"The view has no fog"): return
	for node in get_nodes_in_group("units"):
		if node.team == "enemy" and not node.visible:
			check(false,"Every enemy unit should show to a spectator"); return
	hud = game.get_node("Interface")
	var worker: Node3D = get_nodes_in_group("units").filter(func(u): return u.team == "player" and u.can_gather)[0]
	worker.set_selected(true)
	hud._process(0)
	if not check(hud.desired_buttons.is_empty() and not hud.get_node("Bottom/Body/Header/GlobalBuild").visible,"The HUD should give a spectator no commands: %s" % [hud.desired_buttons]): return
	if not check(hud.hint_text.begins_with("Spectating"),"The hint says it is spectating"): return
	var before: String = worker.order
	var click := InputEventMouseButton.new()
	click.button_index = MOUSE_BUTTON_RIGHT
	click.pressed = true
	click.position = Vector2(640,300)
	game._unhandled_input(click)
	if not check(worker.order == before,"A right-click gives no order while spectating"): return
	worker.set_selected(false)
	# The West AI plays its side: a few decisions set its workers going.
	for round in range(3): west.think()
	if not check(west.workers.size() > 0 and west.workers.any(func(unit): return unit.order != "idle"),"The West AI should set its workers to work"): return
	# Losing its last building beats it, and the line names the winner.
	game._process(0)
	for node in get_nodes_in_group("selectable_buildings")+get_nodes_in_group("construction_plans"):
		if node.get("team") == west.team: node.free()
	game._process(0)
	if not check(game.outcome.begins_with("EAST AI WINS"),"The West AI beaten: %s" % game.outcome): return
	# The Knights against the AI: a Keep and two Forester Maidens at the West start, the Cyborg start gone, the East
	# AI as before.
	setup.to_menu()
	for frame in range(10):
		await process_frame
		if current_scene != null and current_scene.name == "MainMenu": break
	menu = current_scene as Control
	menu.get_node("%PlayerFaction").select(1)
	game = await start_from_menu(menu,"ModeAI")
	if not check(game != null and game.factions.player == &"arthurian_knights" and game.factions.enemy == &"cyborgs","The Knights match should load"): return
	if not check_hud_frame(game, "res://assets/ui/knights_hud_console_frame.png"): return
	await process_frame
	var keep: Node3D = game.depot
	var start_at: Vector3 = game.get_node("Sites/PlayerStart").global_position
	if not check(is_instance_valid(keep) and keep.is_in_group("keeps") and keep.team == "player" and keep.global_position.distance_to(start_at) < 0.1,"A Keep should stand on the West start"): return
	if not check(game.get_node("DepotNetwork").selected == keep and keep.food > 0,"The Keep is selected and holds Food"): return
	var mine_units := get_nodes_in_group("units").filter(func(u): return u.team == "player" and not u.is_queued_for_deletion())
	if not check(mine_units.size() == 2 and mine_units.all(func(u): return u.unit_stats != null and u.unit_stats.unit_id == &"forester_maiden"),"Your units should be two Forester Maidens: %s" % [mine_units.map(func(u): return u.name)]): return
	var player_depots := get_nodes_in_group("depots").filter(func(d): return d.team == "player" and not d.is_queued_for_deletion())
	if not check(player_depots == [keep],"The Cyborg Depot is gone: %s" % [player_depots.map(func(d): return d.name)]): return
	if not check(team_nodes("enemy") > 0 and game.enemy_player().can_process(),"The East AI still plays its Cyborg start"): return
	if not check(setup.summary().contains("You (Arthurian Knights)"),"The pause menu names your faction: %s" % setup.summary()): return
	# The Cyborgs against the Knights AI: a Keep and two Forester Maidens at the East start, played by the Knights AI.
	setup.to_menu()
	for frame in range(10):
		await process_frame
		if current_scene != null and current_scene.name == "MainMenu": break
	menu = current_scene as Control
	menu.get_node("%PlayerFaction").select(0)
	menu.get_node("%EnemyFaction").select(1)
	game = await start_from_menu(menu,"ModeAI")
	if not check(game != null and game.factions.enemy == &"arthurian_knights","The match against the Knights should load"): return
	if not check_hud_frame(game, "res://assets/ui/hud_console_frame.png"): return
	await process_frame
	var east_ai: Node = game.enemy_player()
	if not check(east_ai != null and str(east_ai.get_script().resource_path).ends_with("knights_player.gd") and east_ai.can_process(),"The Knights AI should play the East"): return
	var east_keep: Node3D = east_ai.home()
	if not check(is_instance_valid(east_keep) and east_keep.is_in_group("keeps") and east_keep.global_position.distance_to(game.get_node("Sites/EnemyStart").global_position) < 0.1,"A Keep should stand on the East start"): return
	var east_units := get_nodes_in_group("units").filter(func(u): return u.team == "enemy" and not u.is_queued_for_deletion())
	if not check(east_units.size() == 2 and east_units.all(func(u): return u.unit_stats != null and u.unit_stats.unit_id == &"forester_maiden"),"The East's units should be two Forester Maidens: %s" % [east_units.map(func(u): return u.name)]): return
	# A lobby with its other slot closed starts the sandbox, and the menu opens on the lobby again, as it was left.
	setup.to_menu()
	menu = await menu_opened()
	if not check(menu.screen == "Skirmish" and menu.get_node("%Skirmish").visible,"The menu opens on VS AI, where the match was started"): return
	menu.show_screen("Lobby")
	menu.get_node("%GameName").text = "Lake test"
	select(menu.get_node("%HostFaction"),1)
	select(menu.get_node("%SlotType"),2)
	if not check(menu.start_lobby(),"The lobby should start"): return
	game = await wait_for_map()
	if not check(game != null and game.sandbox and setup.mode == "sandbox" and game.factions.player == &"arthurian_knights","A closed slot plays the sandbox, as the Knights"): return
	setup.to_menu()
	menu = await menu_opened()
	if not check(menu.screen == "Lobby" and menu.get_node("%SlotType").selected == 2 and menu.get_node("%HostFaction").selected == 1 and menu.get_node("%GameName").text == "Lake test","The menu opens on the lobby as it was left"): return
	# Practice vs AI from the ladder: the queued faction against the computer, the search stopped.
	menu.show_screen("Ladder")
	menu.get_node("%LadderKnights").button_pressed = true
	menu.set_searching(true)
	if not check(menu.practice() and not menu.searching,"Practice vs AI should start, ending the search"): return
	game = await wait_for_map()
	if not check(game != null and setup.mode == "ai" and game.factions.player == &"arthurian_knights" and game.enemy_player().can_process(),"Practice plays the Knights against the computer"): return
	setup.to_menu()
	menu = await menu_opened()
	if not check(menu.screen == "Ladder" and menu.ladder_faction == &"arthurian_knights" and menu.get_node("%LadderKnights").button_pressed and not menu.searching,"The menu opens on the ladder, the Knights queued, not searching"): return
	setup.configured = false
	print("MAIN_MENU_TEST_PASSED")
	quit(0)
