extends AudioStreamPlayer
## Each faction's music (docs/MUSIC.md), for the faction the player plays (or, spectating, the West start's). The node
## is saved in the HUD scene on the Music bus, with a polyphonic stream and each faction's tracks set there; nothing
## here builds nodes at runtime. A faction with none, the Knights for now, plays no music.
##
## A faction's tracks play in turn and round again. Each plays once, its intro and then its loop; at the end of its
## file the next one starts, and the old one, carrying on from its loop start (every track loops by its import
## settings), fades out under it. Godot's AudioStreamPlaylist does the same but leaves a bad sample at every change,
## so the changes are made here on two voices of one AudioStreamPolyphonic.

## Each faction's tracks in playing order, by the faction ids of MatchSetup: &"cyborgs", &"arthurian_knights".
@export var themes: Dictionary = {}
## How long the old track takes to fade out under the next.
@export var fade_seconds := 1.5
## The longest step one frame may add to a track's time: a hitch only makes a change late, and a late change just
## hears a little more of the old track's loop.
const LONGEST_STEP := 0.5

## The player's faction's tracks, the one in front (an index) and its voice.
var tracks: Array = []
var track := -1
var voice := -1
## How long the track in front has played, in real seconds: the pause menu stops game time, not the music.
var elapsed := 0.0
## Voices fading out: voice -> seconds left.
var fading := {}
var _last_usec := 0

func _ready() -> void:
	# The match sets each side's faction in the map's own _ready (MatchSetup.apply), after this one.
	start.call_deferred()

## The tracks of the player's faction, in order (empty when it has none).
func theme() -> Array:
	var game := get_tree().get_first_node_in_group("skirmish") if is_inside_tree() else null
	if game == null: return []
	var list = themes.get(game.factions.get("player",&"cyborgs"),[])
	return list if list is Array else []

## Plays the player's faction's tracks from the first, or stops when it has none. `at` starts the first track that far
## in, in seconds (checks use it to hear a change without waiting).
func start(at := 0.0) -> void:
	stop()
	tracks = theme()
	track = -1
	voice = -1
	fading.clear()
	if tracks.is_empty(): return
	play()
	advance(at)

## Starts the next track (`at` seconds in) and fades out the one in front.
func advance(at := 0.0) -> void:
	var voices := get_stream_playback() as AudioStreamPlaybackPolyphonic
	if voices == null or tracks.is_empty(): return
	if voice != -1: fading[voice] = fade_seconds
	track = (track+1) % tracks.size()
	voice = voices.play_stream(tracks[track],at,0.0,1.0,AudioServer.PLAYBACK_TYPE_DEFAULT,bus)
	elapsed = at
	_last_usec = Time.get_ticks_usec()

func _process(_delta: float) -> void:
	if not playing or track < 0: return
	var now := Time.get_ticks_usec()
	var step := minf((now-_last_usec)/1000000.0,LONGEST_STEP)
	_last_usec = now
	elapsed += step
	if elapsed >= (tracks[track] as AudioStream).get_length(): advance()
	fade(step)

## Turns the fading voices down by `step` seconds' worth, and stops those that are silent.
func fade(step: float) -> void:
	var voices := get_stream_playback() as AudioStreamPlaybackPolyphonic
	if voices == null: return
	for id in fading.keys():
		fading[id] -= step
		if fading[id] <= 0.0:
			voices.stop_stream(id)
			fading.erase(id)
		else:
			voices.set_stream_volume(id,linear_to_db(fading[id]/fade_seconds))
