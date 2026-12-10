# Replays

The owner asked on 2026-12-10 for game replays with a replay screen like StarCraft II's. Every match played from the main menu is recorded and saved when it ends. The main menu's **Replays** screen lists the saved ones (docs/MAIN_MENU.md), and **Watch** opens one in the replay viewer.

Only Two Lakes has a viewer (`scenes/replay/lakes_replay.tscn`), so only its matches can be watched. The **Save replays** preference turns recording off (docs/SETTINGS.md, Gameplay).

## The viewer

It is laid out as StarCraft II's replay screen:

- **The top bar:** each player's name, faction and start in their colour, with their five stocks, their workers and their army. Between them sit the clock and the map with the replay's name.
- **Observer panels**, under the bar, one at a time:
  - **Resources (R):** each side's stocks and their total;
  - **Army (A):** each side's workers, fighting units, vehicles, the army's health, buildings, and buildings going up;
  - **Units (U):** every kind of unit with its count;
  - **Production (D):** what each Depot, Keep and production building is making, with its progress and queue, and the buildings going up with theirs;
  - **Units lost (L):** the units and buildings each side has lost, then each kind lost.

  A tab's key or button shows its panel; the same key again hides it.
- **Vision**, top right: **Everyone** (the default) shows the whole map. **West** or **East** shows only what that side saw, under its fog of war, with the minimap shaded to match. **V** steps through them. Shots that side couldn't see aren't drawn.
- **The minimap**, bottom left: every unit and building in its side's colour, the chosen unit ringed, and the view outlined. Click or drag on it to move the view.
- **The selected unit**, bottom middle: click a unit or building to see its picture, owner, health and what it is doing (moving, working, fighting, building with its progress, carrying). **Follow (F)** keeps the camera on it. Esc lets it go.
- **Playback**, bottom right:
  - the **timeline**, with the time played and the replay's length; drag it to go anywhere;
  - **Restart**, **back 10 s** (comma), **Play/Pause** (P), **forward 10 s** (full stop);
  - **Slower** (−) and **Faster** (+), from ¼× to 8×, with the speed shown between them;
  - **Leave replay**.
- **The menu:** Esc (with nothing selected) or F10 opens Resume, Watch from the start, and Leave replay, which goes back to the Replays screen.
- **The camera** is the match's: the arrow keys and the screen's edge pan, the wheel and Page Up and Page Down zoom, O shows the whole map, and F5 to F8 keep camera locations (docs/CAMERA_RIG.md). The replay starts on the view the match started on.

The units are seen as they were. They move, turn, work, fight, carry, die and build with their own models and animations; buildings rise as they did; shots fly as the unit's own projectile or a tracer; and forests fall where they were cut.

## What is recorded

A recorder (`scripts/replay/replay_recorder.gd`) joins each match the menu starts (`MatchSetup.apply`). It writes down:

- **Every quarter second:** each unit, building, construction site, pile, crate, rail, train, balloon and mine. That is its kind, position, facing, health, what it is doing, what it carries, and its team. Only what changed is written, with everything again every ten seconds, so a seek is quick. New things, things gone, deaths and shots are noted too.
- **Every second:** each side's stocks, and what each production building is making.
- **Forest cells** as they are felled.
- **The header:** the map, mode, players and factions, date, length and result.

It is saved, compressed, in `user://replays` as `<map> <date> <time>.slreplay`, four seconds after a side wins, or when the match is left. Saving takes a few milliseconds and doesn't stall the match. A match shorter than five seconds isn't kept. A nine-minute AI match was about 840 KB.

## Not included

- **Only menu matches** are recorded. A map run straight from the Godot editor, a test of a map from the map editor (docs/MAP_EDITOR.md), or a headless test isn't.
- **Trees felled later stay down** when the replay goes back: a felled forest can't grow back yet.
- **No sound or speech** plays in a replay yet, and no messages.
- **Hidden stocks:** the stocks are each side's Depots and Keeps; what a worker carries isn't counted until it is delivered.
- **Only Two Lakes** can be watched. A replay saved by a newer version of the game, or on a map this one lacks, says so on the Replays screen.
- **No sharing:** replays aren't uploaded or shared online; **Open folder** shows where they are.

## Code

- **`scripts/replay/replay_file.gd`:** the file format: a header, then the body, each a `store_var` in one zstd-compressed file, with `VERSION`. It also lists, reads, renames and removes replays, and names and clocks them. The Replays screen reads only the headers. `folder` is `user://replays` unless a test sets its own.
- **`scripts/replay/replay_recorder.gd`:** the recorder. Each entity is a kind (its scene, name, picture, role and groups) and a row of eight numbers per sample: position, facing, health, most health, flags and one more. The flags hold motion, carrying, cargo kind, hatches, hidden and team; the last number is a site's progress or a pile's or crate's amount. A unit's shots come from `unit_agent.gd`'s `shots_fired` and `last_shot`.
- **`scripts/replay/replay_viewer.gd`:** the viewer scene's root. It reads a replay, runs its frames to the clock, and moves stand-ins between samples. Playback runs on `Engine.time_scale`, and pausing pauses the tree. It seeks from the last full frame. It answers the panels: `stats_now()`, `census()` and `losses()`.
- **`scripts/replay/replay_actor.gd`:** a stand-in. It takes the Visuals of the kind's own scene: the model, team marker and ground disc, painted in its team's colours. A construction site is the plan's grid and fence with the building's model rising. A crate or pile is the real one. It poses its model with the model's own animation calls, and plays its death.
- **`scripts/replay/replay_hud.gd`, `replay_minimap.gd` and `replay_glyph.gd`:** the viewer's interface, minimap and button glyphs.
- **The scenes:** `scenes/replay/lakes_replay.tscn` is Two Lakes' terrain, lighting, fog, camera and the interface (`scenes/replay/replay_hud.tscn`), all saved in place; only the stand-ins are made as the replay plays.
- **`MatchSetup`:** `watch_replay(path)` opens a replay's viewer behind the loading screen, and the menu opens on Replays after it. `MAPS` names each map's viewer.

## Checks

`tests/replay_test.gd` records into a folder of its own and checks:

- names, free names and clocks;
- with Save replays off, a menu match isn't recorded;
- with it on, a minute of an AI match on Two Lakes is recorded: a frame each quarter second, stats each second, a full frame every ten seconds, both sides, and a scene and role for every kind;
- ending the match saves one replay, whose header names the map, mode, length and players, and which reads back;
- the Replays screen lists it with its players and length, shows its details, refuses an empty name and renames it;
- the viewer opens it and plays, names the players and the replay, and goes to 0:30, where every stand-in stands where the frames put it;
- comma and full stop skip, + and − change the speed, P plays and pauses, a seek past the end stops there, and Play from the end starts again;
- each observer panel's key shows it, the Units panel has a slot per kind, and the same key hides it;
- V shows West's vision without hiding West's own, and Everyone shows everything;
- selecting a unit shows it, F follows it, Esc lets it go and then opens the menu, and Resume closes it;
- leaving puts the speed and pause back;
- a broken file shows a problem, Watch refuses it, and the list skips it;
- Delete asks, naming the replay, keeps it on Keep, and removes it on Delete.

Needs a human play-test for the viewer's feel, and a look at a long, busy replay at 8×.
