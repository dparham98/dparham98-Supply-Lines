extends SceneTree
## The narrator (docs/NARRATOR.md): each faction's lines are saved in the HUD scene, and each warning is said in the
## player's faction's voice when it happens, once per cooldown, never for the other side or a spectated match, and
## pings the minimap where it happened.
## First Contact for the Cyborgs, the Arthurian start for the Knights.
const CYBORG_LINES := {
	&"base_attacked": "cyborgs_base_under_attack.mp3",
	&"units_attacked": "cyborgs_units_taking_fire.mp3",
	&"storage_full": "cyborgs_depot_full.mp3",
	&"generator_stopped": "cyborgs_generator_stopped.mp3",
	&"research_complete": "cyborgs_upgrade_complete.mp3",
}
const KNIGHT_LINES := {
	&"base_attacked": "knights_base_under_attack.mp3",
	&"units_attacked": "knights_under_attack.mp3",
	&"storage_full": "knights_keep_full.mp3",
	&"housing_needed": "knights_housing_needed.mp3",
	&"research_complete": "knights_upgrade_complete.mp3",
}
var view: Control
func _initialize() -> void: call_deferred("run")
func check(ok: bool, message: String) -> bool:
	if not ok:
		push_error(message)
		quit(1)
	return ok
func run() -> void:
	if not await cyborgs(): return
	if not await knights(): return
	print("NARRATOR_TEST_PASSED")
	quit(0)

func load_map(path: String) -> Node:
	var game = load(path).instantiate()
	root.add_child(game)
	for frame in range(3): await process_frame
	for name in ["EnemyPlayer","KnightsPlayer","PlayerAI"]:
		var ai = game.get_node_or_null(name)
		if ai != null: ai.process_mode = Node.PROCESS_MODE_DISABLED
	game.set_process(false)
	game.get_node("Interface").set_process(false)
	return game

## The narrator in the map's HUD, looked at by hand from here on.
func narrator_of(game: Node) -> Narrator:
	var narrator = game.get_node_or_null("Interface/Narrator")
	if narrator == null or not narrator is Narrator: return null
	narrator.set_process(false)
	view = game.get_node("Interface/Bottom/Body/Row/MapColumn/Map/View")
	if not narrator.warned.is_connected(view.ping): return null
	return narrator

## Whether the last thing said was `line`, in `file`, with the minimap pinging it (at `at`, when given); stops it so
## the next line plays at once.
func said(narrator: Narrator, before: int, line: StringName, file: String, at = null) -> bool:
	var ok := narrator.said.size() == before+1 and narrator.said[-1] == line and narrator.stream != null and narrator.stream.resource_path.get_file() == file
	ok = ok and not view.pings.is_empty() and view.pings[-1].line == line and view.warning_icons.get(line) is Texture2D
	if at is Vector3: ok = ok and view.pings[-1].point.is_equal_approx(at)
	narrator.stop()
	return ok

func voice_lines(narrator: Narrator, faction: StringName, lines: Dictionary) -> bool:
	var voice := narrator.voices.get(faction) as NarratorVoice
	if not check(voice != null,"The narrator has no %s voice" % faction): return false
	for line in Narrator.LINES:
		var stream := voice.line(line)
		if lines.has(line):
			if not check(stream is AudioStreamMP3 and stream.resource_path.get_file() == lines[line],"%s %s should be %s, not %s" % [faction,line,lines[line],stream.resource_path if stream != null else "nothing"]): return false
			if not check(not stream.loop and stream.get_length() > 1.0 and stream.get_length() < 4.0,"%s %s should be a short line that plays once" % [faction,line]): return false
		elif not check(stream == null,"%s should have no %s line" % [faction,line]): return false
	return true

func cyborgs() -> bool:
	var game = await load_map("res://scenes/maps/resource_skirmish.tscn")
	var narrator := narrator_of(game)
	if not check(narrator != null,"The HUD scene should hold the Narrator, its warnings connected to the minimap's pings"): return false
	if not check(narrator.process_mode == Node.PROCESS_MODE_PAUSABLE,"The narrator should fall silent with the game paused"): return false
	if not voice_lines(narrator,&"cyborgs",CYBORG_LINES) or not voice_lines(narrator,&"arthurian_knights",KNIGHT_LINES): return false
	if not check(narrator.faction() == &"cyborgs","First Contact is a Cyborg start"): return false
	var depot = game.get_node("Entities/Buildings/Depot")
	var infantry = game.get_node("Entities/Units/Infantry")
	var hostile = game.get_node("Entities/Units/Hostile")
	hostile.set_process(false); hostile.set_physics_process(false)
	infantry.set_process(false); infantry.set_physics_process(false)

	# Attacks: a fight the camera shows is not announced; one it doesn't is, once per cooldown.
	var count := narrator.said.size()
	if not check(narrator.on_screen(depot.global_position) and not narrator.on_screen(Vector3(-5000,0,-5000)),"The camera should start on the Depot"): return false
	CombatResolver.strike(hostile,depot,true)
	if not check(narrator.said.size() == count and view.pings.is_empty(),"An attack on screen should not be announced or pinged"): return false
	narrator.attacks_off_screen_only = false
	CombatResolver.strike(hostile,depot,true)
	if not check(said(narrator,count,Narrator.BASE_ATTACKED,"cyborgs_base_under_attack.mp3",depot.global_position),"A hit on the Depot should be 'base under attack', pinged at the Depot: %s" % [narrator.said]): return false
	# The ping draws: a ring closing in, then the badge.
	view.queue_redraw()
	await process_frame
	if not check(view.pings.size() == 1,"The ping should still show"): return false
	CombatResolver.strike(hostile,depot,true)
	if not check(narrator.said.size() == count+1,"The same warning should wait out its cooldown"): return false
	count = narrator.said.size()
	CombatResolver.strike(hostile,infantry,true)
	if not check(said(narrator,count,Narrator.UNITS_ATTACKED,"cyborgs_units_taking_fire.mp3"),"A hit on a unit should be 'units taking fire': %s" % [narrator.said]): return false
	narrator.forget()
	count = narrator.said.size()
	CombatResolver.strike(infantry,hostile,true)
	Narrator.hit(depot,"player")
	if not check(narrator.said.size() == count,"Hits on the other side, or by your own, are not warnings"): return false
	# Mines and rounds report their hits too.
	Narrator.hit(infantry,"enemy")
	if not check(said(narrator,count,Narrator.UNITS_ATTACKED,"cyborgs_units_taking_fire.mp3"),"A reported hit should warn"): return false

	# A Depot that fills up: told once while it stays full. Spent from and filled up again, it is told again, at most
	# once a minute (the line's cooldown); filled again inside the minute, it is told when the minute is up.
	narrator.forget()
	narrator.look()
	count = narrator.said.size()
	var stock: ResourceStockpile = depot.stockpile
	stock.set_amount(&"iron",stock.amount(&"iron")+stock.space())
	narrator.look()
	if not check(said(narrator,count,Narrator.STORAGE_FULL,"cyborgs_depot_full.mp3"),"A full Depot should be told: %s" % [narrator.said]): return false
	narrator.forget()
	narrator.look()
	if not check(narrator.said.size() == count+1,"A store that stays full should not be told again"): return false
	narrator.say(Narrator.STORAGE_FULL,depot.global_position)
	count = narrator.said.size()
	stock.withdraw(&"iron",ResourceStockpile.CRATE)
	narrator.look()
	stock.set_amount(&"iron",stock.amount(&"iron")+stock.space())
	narrator.look()
	if not check(narrator.said.size() == count,"A store filled again inside the minute should wait for it"): return false
	narrator.forget()
	narrator.look()
	if not check(said(narrator,count,Narrator.STORAGE_FULL,"cyborgs_depot_full.mp3"),"A store spent from and filled again should be told again once the minute is up: %s" % [narrator.said]): return false
	narrator.forget()
	narrator.look()
	if not check(narrator.said.size() == count+1,"Told again, it should wait for room to be made again"): return false
	stock.withdraw(&"iron",stock.capacity/2)

	# A Generator that burns its last wood; paused by the player it is not told.
	var generator = load("res://scenes/gameplay/energy_generator.tscn").instantiate()
	generator.team = "player"
	generator.position = depot.global_position+Vector3(10,0,0)
	game.get_node("Entities/Buildings").add_child(generator)
	await process_frame
	generator.set_process(false)
	if not check(generator.assign_source(depot),"The test Generator should take fuel from the Depot"): return false
	for kind in [&"wood",&"coal"]: stock.set_amount(kind,0)
	stock.set_amount(&"wood",2)
	generator.set_fuel_preference("wood")
	narrator.forget()
	narrator.look()
	count = narrator.said.size()
	generator._process(0.1)
	narrator.look()
	if not check(generator.active() and narrator.said.size() == count,"A burning Generator says nothing"): return false
	generator._process(1000.0)
	narrator.look()
	if not check(not generator.active() and said(narrator,count,Narrator.GENERATOR_STOPPED,"cyborgs_generator_stopped.mp3",generator.global_position),"A Generator out of wood should be told: %s, %s" % [generator.state,narrator.said]): return false
	narrator.forget()
	stock.set_amount(&"wood",2)
	generator._process(0.1)
	narrator.look()
	generator.enabled = false
	generator._process(0.1)
	narrator.look()
	if not check(narrator.said.size() == count+1,"A Generator switched off is not told"): return false
	# One stopped at its Depot's Energy cap (the panel's ceiling) is told too, and not again until the Depot's Energy
	# has dropped below 90% of the cap.
	generator.enabled = true
	generator.reset_cycle()
	stock.set_amount(&"energy",0)
	depot.set_energy_ceiling(100)
	stock.set_amount(&"wood",50)
	narrator.forget()
	count = narrator.said.size()
	generator._process(0.1)
	narrator.look()
	generator._process(1000.0)
	narrator.look()
	if not check(Narrator.at_cap(generator) and depot.wood > 0 and said(narrator,count,Narrator.GENERATOR_STOPPED,"cyborgs_generator_stopped.mp3"),"A Generator at its Depot's Energy cap should be told: %s, %s E, %s" % [generator.state,depot.energy,narrator.said]): return false
	narrator.forget()
	stock.set_amount(&"energy",95)
	generator._process(0.1)
	narrator.look()
	generator._process(1000.0)
	narrator.look()
	if not check(Narrator.at_cap(generator) and narrator.said.size() == count+1,"Topping up to the cap again should not be told again"): return false
	stock.set_amount(&"energy",50)
	narrator.look()
	generator._process(1000.0)
	narrator.look()
	if not check(said(narrator,count+1,Narrator.GENERATOR_STOPPED,"cyborgs_generator_stopped.mp3"),"Reaching the cap again after the Energy dropped back should be told: %s" % [narrator.said]): return false
	depot.set_energy_ceiling(depot.storage_capacity)

	# Research finished at a Temple of Science.
	var network = game.get_node("DepotNetwork")
	var plan: Node3D = null
	for r in range(14,40,3):
		for offset in [Vector3(r,0,0),Vector3(-r,0,0),Vector3(0,0,r),Vector3(0,0,-r)]:
			plan = network.queue_plan(depot.global_position+offset,&"temple_of_science",depot,true,false)
			if plan != null: break
		if plan != null: break
	if not check(plan != null,"No Temple site found near the Depot"): return false
	stock.set_amount(&"iron",500); stock.set_amount(&"energy",500)
	var temple = plan.complete_from_stock()
	if not check(is_instance_valid(temple) and temple.is_in_group("research_buildings"),"The Temple plan did not finish"): return false
	temple.set_process(false)
	if not check(temple.request_research(Research.MINING_TRAINS),"The Temple refused Mining Trains: %s" % game.message): return false
	count = narrator.said.size()
	temple._process(1000.0)
	if not check(Research.has(temple,"player",Research.MINING_TRAINS) and said(narrator,count,Narrator.RESEARCH_COMPLETE,"cyborgs_upgrade_complete.mp3",temple.global_position),"Finished research should be 'upgrade complete': %s" % [narrator.said]): return false
	# The Cyborgs have no housing line; a spectated match says nothing.
	if not check(not narrator.say(Narrator.HOUSING_NEEDED,Vector3.ZERO),"The Cyborgs have no housing line"): return false
	narrator.forget()
	game.spectating = true
	if not check(not narrator.say(Narrator.BASE_ATTACKED,Vector3.ZERO),"A spectated match should be silent"): return false
	game.queue_free()
	await process_frame
	return true

func knights() -> bool:
	var game = await load_map("res://scenes/maps/arthurian_skirmish.tscn")
	# Played from the menu a Knights start sets the faction (MatchSetup.apply); run straight, the map is set here.
	game.factions.player = &"arthurian_knights"
	var narrator := narrator_of(game)
	if not check(narrator != null and narrator.faction() == &"arthurian_knights","The Knights start should speak for the Knights"): return false
	var keep = game.get_node("Entities/Buildings/Keep")
	# The Arthurian start is over its housing (13 / 10): a Forester is refused, and told aloud.
	keep.stockpile.set_amount(&"food",500); keep.stockpile.set_amount(&"iron",500)
	var count := narrator.said.size()
	if not check(not keep.request_forester(),"The Forester should be refused for housing"): return false
	if not check(said(narrator,count,Narrator.HOUSING_NEEDED,"knights_housing_needed.mp3",keep.global_position),"A unit refused for housing should be 'require additional housing': %s" % [narrator.said]): return false
	keep.request_forester()
	if not check(narrator.said.size() == count+1,"Clicking again at once should not repeat it"): return false
	# A full Keep, in the Knights' voice.
	narrator.look()
	count = narrator.said.size()
	var stock: ResourceStockpile = keep.stockpile
	stock.set_amount(&"wood",stock.amount(&"wood")+stock.space())
	narrator.look()
	if not check(said(narrator,count,Narrator.STORAGE_FULL,"knights_keep_full.mp3"),"A full Keep should be 'keep full': %s" % [narrator.said]): return false
	# Attacks in the Knights' voice; no Generator line.
	narrator.attacks_off_screen_only = false
	count = narrator.said.size()
	Narrator.hit(keep,"enemy")
	if not check(said(narrator,count,Narrator.BASE_ATTACKED,"knights_base_under_attack.mp3"),"A hit on the Keep should be the Knights' warning"): return false
	var forester = game.get_node("Entities/Units").get_children().filter(func(u): return u.get("team") == "player" and u.is_in_group("units"))[0]
	Narrator.hit(forester,"enemy")
	if not check(said(narrator,count+1,Narrator.UNITS_ATTACKED,"knights_under_attack.mp3"),"A hit on a Knight should be 'knights under attack'"): return false
	if not check(not narrator.say(Narrator.GENERATOR_STOPPED,Vector3.ZERO),"The Knights have no Generator line"): return false
	game.queue_free()
	await process_frame
	return true
