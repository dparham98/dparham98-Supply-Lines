class_name NarratorVoice
extends Resource
## One faction's narrator lines (docs/NARRATOR.md). A line left empty is never said for that faction: the Knights
## burn no fuel for Energy, so they have no Generator line, and the Cyborgs have no housing to run short of.

## A building of yours hit by the other side.
@export var base_attacked: AudioStream
## A unit of yours hit by the other side.
@export var units_attacked: AudioStream
## A Depot (Cyborgs) or Keep (Knights) of yours that can take no more.
@export var storage_full: AudioStream
## A Generator of yours that was burning and has run out of fuel.
@export var generator_stopped: AudioStream
## A unit refused for want of housing.
@export var housing_needed: AudioStream
## Research or an upgrade finished at your Temple of Science, Foundry or Forge.
@export var research_complete: AudioStream

## The stream for `line` (one of Narrator's line names), or null.
func line(id: StringName) -> AudioStream:
	return get(id) as AudioStream
