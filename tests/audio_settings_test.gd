extends SceneTree
# Headless: music and volume (docs/MUSIC.md, docs/SETTINGS.md Audio). The audio buses with the Voice boost and the
# output guard limiters, the volumes saved and read back
# and set on the buses, the sliders in the main menu and the pause menu, the narrator on the Voice bus, and the
# Cyborgs' theme looping through a Cyborg match (a Knights match has none yet). It uses a settings file of its own, so
# the player's is never touched.
const TEST_SETTINGS := "user://audio_settings_test.cfg"
const THEME := "res://assets/audio/music/cyborgs_theme.ogg"
var settings: Node
func _initialize() -> void: call_deferred("run")
func finish(code: int) -> void:
	if settings != null:
		settings.path = settings.PATH
		settings.load_settings()
		settings.apply_volumes()
	DirAccess.remove_absolute(ProjectSettings.globalize_path(TEST_SETTINGS))
	quit(code)
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); finish(1); return false
func bus_db(bus: String) -> float:
	return AudioServer.get_bus_volume_db(AudioServer.get_bus_index(bus))
func run() -> void:
	settings = root.get_node_or_null("GameSettings")
	if not check(settings != null,"GameSettings should be an autoload"): return
	settings.path = TEST_SETTINGS
	DirAccess.remove_absolute(ProjectSettings.globalize_path(TEST_SETTINGS))
	settings.load_settings()
	settings.apply_volumes()
	# The buses: Master, then Music and Voice into it.
	for bus in ["Music","Voice"]:
		var index := AudioServer.get_bus_index(bus)
		if not check(index > 0 and AudioServer.get_bus_send(index) == &"Master","The %s bus should send to Master" % bus): return
	# The voice lines are raised behind a limiter, and the output can't clip.
	var boost = AudioServer.get_bus_effect(AudioServer.get_bus_index("Voice"),0) if AudioServer.get_bus_effect_count(AudioServer.get_bus_index("Voice")) > 0 else null
	if not check(boost is AudioEffectHardLimiter and boost.pre_gain_db >= 3.0 and boost.ceiling_db < 0.0,"The Voice bus should raise the lines behind a hard limiter"): return
	var guard = AudioServer.get_bus_effect(0,AudioServer.get_bus_effect_count(0)-1) if AudioServer.get_bus_effect_count(0) > 0 else null
	if not check(guard is AudioEffectHardLimiter and is_zero_approx(guard.pre_gain_db) and guard.ceiling_db < 0.0,"The Master bus should end in a guard limiter"): return
	# Every volume starts full; a volume is snapped, heard at once, saved and read back; 0 mutes.
	for bus in settings.VOLUME_BUSES:
		if not check(settings.volume(bus) == 100 and is_zero_approx(bus_db(bus)),"%s should start at 100%%" % bus): return
	if not check(settings.set_volume("Music",52) and settings.volume("Music") == 50,"A volume should snap to steps of 5"): return
	if not check(is_equal_approx(bus_db("Music"),linear_to_db(0.25)),"50%% should be a quarter of the power (-12 dB): %s" % bus_db("Music")): return
	if not check(not settings.set_volume("Music",50) and not settings.set_volume("Nonsense",50),"An unchanged volume or unknown bus sets nothing"): return
	settings.set_volume("Voice",0)
	if not check(AudioServer.is_bus_mute(AudioServer.get_bus_index("Voice")),"0%% should mute the bus"): return
	settings.volumes = {}
	settings.load_settings()
	if not check(settings.volume("Music") == 50 and settings.volume("Voice") == 0 and settings.volume("Master") == 100,"Volumes should be read back on the next run"): return
	settings.set_volume("Voice",100)
	if not check(not AudioServer.is_bus_mute(AudioServer.get_bus_index("Voice")),"Turning a bus up again should unmute it"): return

	# The main menu's sliders show and set the volumes.
	var menu = load("res://scenes/ui/main_menu.tscn").instantiate()
	root.add_child(menu)
	await process_frame
	var volume = menu.get_node_or_null("%Volume")
	if not check(volume != null and volume.visible,"The main menu should show the volume sliders"): return
	if not check(volume.slider("Music").value == 50 and volume.get_node("MusicRow/MusicValue").text == "50%","The Music slider should show 50%"): return
	volume.slider("Master").value = 80
	if not check(settings.volume("Master") == 80 and volume.get_node("MasterRow/MasterValue").text == "80%","Moving a slider should set the volume"): return
	volume.slider("Voice").value = 0
	if not check(volume.get_node("VoiceRow/VoiceValue").text == "Off","A slider at 0 reads Off"): return
	settings.set_volume("Voice",100)
	menu.queue_free()
	await process_frame

	# A Cyborg match: the theme loops from its second pass (the intro plays once), at full level on the Music bus (the Music
	# slider sets it), the narrator on the Voice bus; the pause menu has the sliders too.
	var game = load("res://scenes/maps/resource_skirmish.tscn").instantiate()
	root.add_child(game)
	for frame in range(3): await process_frame
	var music = game.get_node_or_null("Interface/Music")
	if not check(music != null and music.bus == &"Music","The HUD should hold the Music player on the Music bus"): return
	if not check(music.stream != null and music.stream.resource_path == THEME and music.playing,"A Cyborg match should play the Cyborgs' theme: %s" % [music.stream]): return
	var theme: AudioStreamOggVorbis = music.stream
	if not check(theme.loop and is_equal_approx(theme.loop_offset,72.0) and absf(theme.get_length()-136.0) < 0.01,"The theme should loop back to 72 s, its second pass, from its 136 s end"): return
	if not check(is_zero_approx(music.volume_db),"The theme plays at its own full level; the Music slider turns it down: %s" % music.volume_db): return
	if not check(game.get_node("Interface/Narrator").bus == &"Voice","The narrator should be on the Voice bus"): return
	var paused_volume = game.get_node_or_null("Interface/PauseMenu/Center/Panel/Body/Volume")
	if not check(paused_volume != null and paused_volume.slider("Master").value == 80,"The pause menu should show the volume sliders"): return
	# The Knights have no theme yet: their match is quiet.
	game.factions.player = &"arthurian_knights"
	music.start()
	if not check(not music.playing and music.stream == null,"A Knights match should play no theme"): return
	game.factions.player = &"cyborgs"
	music.start()
	if not check(music.playing and music.stream == theme,"Back to the Cyborgs, the theme plays again"): return
	game.queue_free()
	await process_frame
	print("AUDIO_SETTINGS_TEST_PASSED")
	finish(0)
