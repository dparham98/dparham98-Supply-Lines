# Narrator

Spoken warnings for the player, in the voice of the faction you play: a female voice for the Cyborgs and a Knights
herald for the Arthurian Knights. Only your own side is told: never the AI's doings, and nothing while spectating.

## Lines

| Warning | When | Cyborgs | Knights | Cooldown |
| --- | --- | --- | --- | --- |
| `base_attacked` | a building of yours is hit by the other side, where the camera isn't looking | "Our base is under attack" | Knights' "under attack" | 30 s |
| `units_attacked` | a unit of yours is hit by the other side, where the camera isn't looking | "Our units are taking fire" | "Knights under attack" | 30 s |
| `storage_full` | a Depot (Cyborgs) or Keep (Knights) of yours fills up | "Depot at maximum capacity" | "Keep full" | 60 s |
| `generator_stopped` | a Generator of yours that was burning runs out of fuel | "Generator is no longer producing energy" | — | 30 s |
| `housing_needed` | a unit is refused for want of housing | — | "Require additional housing" | 8 s |
| `research_complete` | research or an upgrade finishes at your Temple of Science, Foundry or Forge | "Upgrade complete" | "Upgrade complete" | none |

The wording is from the clip names and Windows speech recognition, not checked by ear. The Knights burn no fuel for
Energy, so they have no Generator line, and the Cyborgs have no housing to run short of.

- **Attacks** follow other RTS narrators: a fight the camera shows needs no announcing, so a hit inside the camera's
  view is not told and does not start the cooldown. Every damage path reports its hits
  (`CombatResolver.strike`/`strike_at`, rounds in `aux_bullet.gd`, mines in `land_mine.gd`) through `Narrator.hit`.
- **A full store** is told once when it fills, then again only after it has dropped below 90% of its capacity and
  filled up again. Full means no room left, counting crate slots a vehicle has spoken for.
- **A Generator** is told when it was burning at the last look and now has nothing to burn (the coal kept for
  vehicles counts as none). One paused by you, held at its Depot's Energy ceiling, stopped by a full Depot (which has
  its own line) or one that never had fuel is not told.
- **Housing** is told with the "Not enough housing" alert (`Shortfall.feed`), so clicking a tile again at once does
  not repeat it.
- One line plays at a time; up to two wait behind it, and more are dropped. The narrator pauses with the game.

## Where it lives

- The clips: `assets/audio/narrator/*.mp3`, mono 44.1 kHz, used as delivered.
- Each faction's lines: `assets/audio/narrator/cyborgs_voice.tres` and `knights_voice.tres` (`NarratorVoice`,
  `scripts/ui/narrator_voice.gd`). Swap a clip in the Inspector; leave a line empty to keep that faction quiet for it.
- The player: the `Narrator` node (an `AudioStreamPlayer`, `scripts/ui/narrator.gd`) saved in
  `scenes/ui/skirmish_hud.tscn`, with `voices` keyed by the faction ids of the main menu (`&"cyborgs"`,
  `&"arthurian_knights"`). `attacks_off_screen_only` turns the camera rule off. The faction is the player's from the
  match the menu set up; a map run straight from the editor plays as the Cyborgs.

## Checks

`tests/narrator_test.gd` (headless): both voices' lines; on First Contact, an attack on screen is quiet and one off
it is told once per cooldown, hits on the other side or by your own side are not, a Depot filling, nearly emptying
and filling again, a Generator burning its last wood and one switched off, research at a Temple, and a spectated match
staying silent; on the Arthurian start, a Forester refused for housing, a full Keep and attacks in the Knights' voice.
