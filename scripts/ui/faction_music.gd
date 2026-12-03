extends AudioStreamPlayer
## Each faction's theme (docs/MUSIC.md), looped through the match for the faction the player plays (or, spectating,
## the West start's). The node is saved in the HUD scene on the Music bus, its themes set there; nothing here builds
## audio at runtime. The Cyborgs have a theme; a faction with none, the Knights for now, plays no music.
## Each theme loops by its import settings: it plays its intro once, then repeats from its loop point.

## Each faction's theme, by the faction ids of MatchSetup: &"cyborgs", &"arthurian_knights".
@export var themes: Dictionary = {}

func _ready() -> void:
	# The match sets each side's faction in the map's own _ready (MatchSetup.apply), after this one.
	start.call_deferred()

## The theme of the player's faction, or null.
func theme() -> AudioStream:
	var game := get_tree().get_first_node_in_group("skirmish") if is_inside_tree() else null
	if game == null: return null
	return themes.get(game.factions.get("player",&"cyborgs")) as AudioStream

## Plays the player's faction's theme from the start, or stops when it has none.
func start() -> void:
	var clip := theme()
	if clip == null:
		stop()
		stream = null
		return
	if stream != clip or not playing:
		stream = clip
		play()
