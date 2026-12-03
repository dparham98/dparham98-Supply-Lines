extends SceneTree
# Headless: music and volume (docs/MUSIC.md, docs/SETTINGS.md Audio). The audio buses with the Voice boost and the
# output guard limiters, the volumes saved and read back
# and set on the buses, the sliders in the main menu and the pause menu, the narrator on the Voice bus, and the
# Cyborgs' three tracks in turn through a Cyborg match (a Knights match has none yet). It uses a settings file of its
# own, so the player's is never touched.
const TEST_SETTINGS := "user://audio_settings_test.cfg"
## The Cyborgs' tracks in playing order: file, where its loop starts, its length (s).
const TRACKS := [
	["res://assets/audio/music/cyborgs_theme.ogg",72.0,136.0],
	["res://assets/audio/music/cyborgs_theme_2.ogg",120.0,226.667],
	["res://assets/audio/music/cyborgs_main_to_assault.ogg",8.0,168.0],
]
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

	# A Cyborg match: each track plays once (its intro, then its loop) and the next starts at the end of its file, at full
	# level on the Music bus (the Music slider sets it); the narrator on the Voice bus; the pause menu has the sliders too.
	var game = load("res://scenes/maps/resource_skirmish.tscn").instantiate()
	root.add_child(game)
	for frame in range(3): await process_frame
	var music = game.get_node_or_null("Interface/Music")
	if not check(music != null and music.bus == &"Music","The HUD should hold the Music player on the Music bus"): return
	if not check(music.stream is AudioStreamPolyphonic and music.stream.polyphony >= 2 and music.playing,"A Cyborg match should play the music on two voices of a polyphonic stream: %s" % [music.stream]): return
	if not check(music.tracks.size() == TRACKS.size() and music.track == 0 and music.voice != -1,"A Cyborg match should start on its first track: %s" % [music.tracks]): return
	for i in TRACKS.size():
		var track: AudioStreamOggVorbis = music.tracks[i]
		if not check(track != null and track.resource_path == TRACKS[i][0],"Track %d should be %s" % [i,TRACKS[i][0]]): return
		# Each loops from its loop start, so it keeps playing as it fades out under the next track.
		if not check(track.loop and is_equal_approx(track.loop_offset,TRACKS[i][1]) and absf(track.get_length()-TRACKS[i][2]) < 0.01,"%s should loop back to %s s from its %s s end" % TRACKS[i]): return
	if not check(is_zero_approx(music.volume_db),"The theme plays at its own full level; the Music slider turns it down: %s" % music.volume_db): return
	# At the end of a file the next track starts on a voice of its own and the old one fades out under it, then stops;
	# after the last track the first comes round again.
	for i in TRACKS.size():
		var old_voice: int = music.voice
		music.elapsed = TRACKS[i][2]-0.001
		await process_frame
		await process_frame
		var next := (i+1) % TRACKS.size()
		if not check(music.track == next and music.voice != -1 and music.voice != old_voice,"After track %d ends, track %d should start: %d" % [i,next,music.track]): return
		if not check(music.fading.has(old_voice) and music.fading[old_voice] > 0.0 and music.fading[old_voice] <= music.fade_seconds,"Track %d should fade out under the next" % i): return
		music.fade(music.fade_seconds)
		if not check(music.fading.is_empty(),"Track %d should stop once faded out" % i): return
	if not check(music.track == 0,"The tracks should go round again from the first"): return
	# The pause menu stops the game, not the music, and the tracks keep their real time through it.
	game.get_tree().paused = true
	var before: float = music.elapsed
	await process_frame
	await process_frame
	var kept_time: bool = music.can_process() and music.elapsed > before
	game.get_tree().paused = false
	if not check(kept_time,"The music should keep time through the pause menu"): return
	if not check(game.get_node("Interface/Narrator").bus == &"Voice","The narrator should be on the Voice bus"): return
	var paused_volume = game.get_node_or_null("Interface/PauseMenu/Center/Panel/Body/Volume")
	if not check(paused_volume != null and paused_volume.slider("Master").value == 80,"The pause menu should show the volume sliders"): return
	# The Knights have no theme yet: their match is quiet.
	game.factions.player = &"arthurian_knights"
	music.start()
	if not check(not music.playing and music.tracks.is_empty(),"A Knights match should play no music"): return
	game.factions.player = &"cyborgs"
	music.start()
	if not check(music.playing and music.track == 0 and music.tracks.size() == TRACKS.size(),"Back to the Cyborgs, the first track plays again"): return
	game.queue_free()
	await process_frame
	print("AUDIO_SETTINGS_TEST_PASSED")
	finish(0)
