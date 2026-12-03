# Narrator

Spoken warnings for the player, in the voice of the faction you play: a female voice for the Cyborgs and a Knights
herald for the Arthurian Knights. Only your own side is told: never the AI's doings, and nothing while spectating.
Each warning said also pings the minimap where it happened.

## Lines

| Warning | When | Cyborgs | Knights | Cooldown |
| --- | --- | --- | --- | --- |
| `base_attacked` | a building of yours is hit by the other side, where the camera isn't looking | "Our base is under attack" | Knights' "under attack" | 30 s |
| `units_attacked` | a unit of yours is hit by the other side, where the camera isn't looking | "Our units are taking fire" | "Knights under attack" | 30 s |
| `storage_full` | a Depot (Cyborgs) or Keep (Knights) of yours fills up | "Depot at maximum capacity" | "Keep full" | 60 s |
| `generator_stopped` | a Generator of yours that was burning runs out of fuel or reaches its Depot's Energy cap | "Generator is no longer producing energy" | — | 30 s |
| `housing_needed` | a unit is refused for want of housing | — | "Require additional housing" | 8 s |
| `research_complete` | research or an upgrade finishes at your Temple of Science, Foundry or Forge | "Upgrade complete" | "Upgrade complete" | none |

The wording is from the clip names and Windows speech recognition, not checked by ear. The Knights burn no fuel for
Energy, so they have no Generator line, and the Cyborgs have no housing to run short of.

- **Attacks** follow other RTS narrators: a fight the camera shows needs no announcing, so a hit inside the camera's
  view is not told and does not start the cooldown. Every damage path reports its hits
  (`CombatResolver.strike`/`strike_at`, rounds in `aux_bullet.gd`, mines in `land_mine.gd`) through `Narrator.hit`.
- **A full store** is told when it fills, and not again while it stays full. Once anything is taken out of it and it
  fills back up, it is told again, at most once a minute (the line's cooldown). Filled again inside the minute, it
  is told when the minute is up, if it is still full. Full means no room left, counting crate slots a vehicle has
  spoken for. Until 2026-12-03 a store had to drop below 90% before it could be told again; a 2,000 Depot that is
  spent from while deliveries top it up rarely does, so on play-test the line was heard only the first time.
- **A Generator** is told when it was burning at the last look and now has stopped, either because it has nothing to
  burn (the coal kept for vehicles counts as none) or because its Depot has reached its Energy cap (the Depot panel's
  ceiling, 600 E unless you move it; at No ceiling, the Depot's storage). At the cap it is told again only after the
  Depot's Energy has dropped below 90% of the cap and the Generator has burned back up to it, so spending a little
  and topping up doesn't repeat it. One paused by you, stopped by a full Depot (which has its own line) or one that
  never burned is not told.
- **Housing** is told with the "Not enough housing" alert (`Shortfall.feed`), so clicking a tile again at once does
  not repeat it.
- One line plays at a time; up to two wait behind it, and more are dropped. The narrator pauses with the game.
- It plays on the Voice bus, which raises the clips 5 dB behind a limiter (they are left as delivered). The Voice
  slider in the main and pause menus sets its volume (docs/SETTINGS.md).

## Minimap ping

Every line said pings the minimap where it happened (`scripts/ui/minimap_view.gd`, drawn every frame over the map).
A ring closes in on the spot for about half a second. Then the warning's icon shows there on a dark disc, ringed in its
colour and beating, with a ripple running out from it each second. It fades out after 4 s. Up to six pings show at once.

| Warning | Icon | Colour |
| --- | --- | --- |
| Base under attack | building (`depot.svg`) | red |
| Units under attack | soldier (`infantry.svg`) | red |
| Storage full | crate (`crate.svg`) | amber |
| Generator stopped | bolt (`generator.svg`) | amber |
| Housing | house (`res_housing.svg`) | amber |
| Research done | up chevrons (`stimulus.svg`) | green |

A line held back by its cooldown, or an attack the camera shows, gets no ping either. The alert feed's own short red
pulse (docs/HUD_POLISH.md) still shows for its entries.

## Where it lives

- The clips: `assets/audio/narrator/*.mp3`, mono 44.1 kHz, used as delivered.
- Each faction's lines: `assets/audio/narrator/cyborgs_voice.tres` and `knights_voice.tres` (`NarratorVoice`,
  `scripts/ui/narrator_voice.gd`). Swap a clip in the Inspector; leave a line empty to keep that faction quiet for it.
- The player: the `Narrator` node (an `AudioStreamPlayer`, `scripts/ui/narrator.gd`) saved in
  `scenes/ui/skirmish_hud.tscn`, with `voices` keyed by the faction ids of the main menu (`&"cyborgs"`,
  `&"arthurian_knights"`). `attacks_off_screen_only` turns the camera rule off. The faction is the player's from the
  match the menu set up; a map run straight from the editor plays as the Cyborgs.
- The ping: the Narrator's `warned(line, at)` signal is connected in the HUD scene to `ping` on the minimap's `View`
  node, whose `warning_icons` holds each line's icon.

## Checks

`tests/narrator_test.gd` (headless): both voices' lines; on First Contact, an attack on screen is quiet and one off
it is told once per cooldown, hits on the other side or by your own side are not, a Depot filling (not told again while
full), spent from and filling again (told once the minute is up), a Generator burning its last wood, one switched off, and one reaching its Depot's Energy cap (once
until the Energy drops back), research at a Temple, and a spectated match staying silent; on the Arthurian start, a
Forester refused for housing, a full Keep and attacks in the Knights' voice. Each warning said is pinged on the
minimap at its place.
