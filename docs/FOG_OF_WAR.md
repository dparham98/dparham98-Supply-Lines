# Fog of war

> **2026-12-03:** Iron Mines are now part of the map: none can be built or destroyed, and every iron field has one (docs/PERMANENT_IRON_MINES.md). What follows about building or destroying an Iron Mine holds only with `permanent_iron_mines` switched off. Coal Mines are unchanged.

Asked for on 2026-11-19, together with an enemy AI player, which is to follow the same rules. The user chose dim fog with no black shroud: the whole map always shows, dimmed outside your sight.

![The edge of the West start's sight on Two Lakes, with an enemy Tank just inside it](images/fog_enemy.png)

## Rules

- **Sight.** Each side sees round its own units and buildings.
  - A unit sees as far as its `vision` (`assets/units/*.tres`). Since Round 3 (`docs/ROUND3_UNIT_STATS.md`): Grenadier 14 m, Questing Marine 15 m, Tank 18 m, Round Table Marine 19 m, Deforester 20 m, Grail Sentinel 22 m, Ubermech and Forester 24 m, Derailer 26 m, Dragon 28 m, Drone 32 m, Scout 42 m, Warhound 44 m.
  - Units with no vision of their own, such as trucks and trains, see 20 m.
  - A Depot sees 36 m, other buildings 24 m, and a build site 12 m.
  - These are exports on `scenes/gameplay/fog_of_war.tscn`.
- **The map always shows.** Terrain, forests, lakes, mountains, coal and the shared mines are always drawn. Outside your sight they are dimmed, on the map and on the minimap.
- **Shared mines show as you last saw them** (play-test of 2026-12-02). Out of your sight a mine keeps the iron left, the health and the pithead (winding or at rest) you last saw. That holds on the map, the hover card, the selection panel and the minimap. Its damage and any attack on it don't show until you see it again.
  - The mines saved in the map are known to both sides from the start. A mine built during play stays hidden until you see it.
  - A mine destroyed out of your sight stays standing as last seen until you see its spot.
  - `iron_mine.gd` keeps `seen_remaining`, `seen_health` and `seen_working`, which follow the mine only while `in_sight`. `fog_of_war.gd` sets that on each update (`meet_mine`), and frees the `remembered_mines` models it sees. The overlay and HUD read `MapOverlay.seen_health` / `seen_remaining`.
- **The other side shows only in sight.** Enemy units, buildings, build sites, crates and track are hidden outside your sight, on the map and on the minimap. Nothing of theirs is remembered: a building you saw once disappears again when you no longer see it.
  - Hidden things can't be clicked or picked from the minimap.
  - The map overlay shows none of their health or work bars, icons or "+N" delivery pop-ups, not even with Alt held to show every bar (play-test of 2026-12-02; `map_overlay.gd`, `shown`).
  - Their shots are hidden too, unless they leave or land in your sight.
- **What each side has seen** stays recorded (`explored_by`). The enemy player sees by these rules ([ENEMY_AI.md](ENEMY_AI.md)).
- **Updates** run every 0.2 s on cells 2 m across.
- **Combat needs sight.** A unit fires only at what its side sees (`docs/SEE_TO_SHOOT.md`). The Grenadier and Questing Marine shoot further than they see, so they need a spotter.
- **Muzzle flash.** A unit that fires shows to the other side for 1.2 s in a 3 m disc where it stood (`muzzle_reveal_seconds`, `muzzle_reveal_radius`; `reveal_shot`).
  - The flash doesn't count as sight when a hit unit decides whether to fight back or run ([AGGRO.md](AGGRO.md)). `in_sight(team, point)` answers from a copy of the side's sight taken before the flashes are stamped.

## How it works

- `scenes/gameplay/fog_of_war.tscn` is saved into Two Lakes and the balanced map, beside the camera. The First Contact map, the terrain review world and the test maps have none, so they play as before.
- `scripts/gameplay/fog_of_war.gd` keeps one image per side:
  - Its alpha is 1 in fog and 0 in sight. Each update fills it and clears a disc round every unit and building, a row at a time (`Image.fill_rect`).
  - `visible_to(team, point)` and `explored_by(team, point)` answer for either side.
  - The node then shows or hides the other side's things for the viewer (`viewer`, "player").
- `assets/shaders/fog_of_war.gdshader` is one pass over the whole screen, drawn last. Since 2026-12-01 it mixes fogged ground towards a dark, cool haze (`fog_color`, `strength` 0.5) where it used to mix towards near black at 0.55, and fades the edge of sight over 3 m (`edge_metres`), which rounds off the steps of the 2 m cells. On a Terrain3D ground the ground also loses about a third of its colour in the fog ([TERRAIN3D.md](TERRAIN3D.md)).
  - It reads the scene's depth, finds the ground under each pixel, and darkens it by the fog image's alpha (`strength` 0.55, `fog_color`).
  - Ground on a mountainside is placed where it really is, so fog follows the slopes.
  - With no fog image (the editor), it draws nothing.
- `scripts/ui/tactical_minimap.gd` draws the same image over the minimap and skips hidden markers. `skirmish.gd` hides fogged shots (`show_shot`) and turns down minimap picks of hidden things (`pick_distance`).

## Checks

- `tests/fog_of_war_test.gd` (headless, Two Lakes):
  - each side sees its own start and not the other's;
  - the East start's enemies are hidden, while your units and the mines are not;
  - each unit's own vision applies (Tank against Infantry at 40 m);
  - ground once seen stays explored;
  - minimap picks of hidden enemies are turned down;
  - the overlay marks nothing of theirs in the fog, even with Alt's show-all, and pops up only your own delivery, while an enemy in sight still shows its bar;
  - fogged shots are hidden;
  - the shade is clear at the Depot and dark at the East start;
  - the East home mine keeps its last-seen iron, health and idle pithead while worked and damaged in the fog, shows no attack, and catches up once a Scout sees it;
  - destroyed in the fog, it leaves its model until seen; a mine built in the fog stays hidden until seen.
- `tests/fog_of_war_runtime_check.gd` (rendered):
  - ground in sight is not dimmed, and ground in fog is (about 0.63 of its brightness);
  - an enemy shows once inside sight;
  - it saves `fog_edge`, `fog_off`, `fog_enemy` and `fog_minimap`.

## Not done yet

- A smooth fade as units move; the edge moves in 2 m steps every 0.2 s.
- Fog on the First Contact and test maps.

## Plans need sight (2026-11-19)

- A plan from the Build page can only be placed where you see every cell of its site (`DepotNetwork.in_sight`).
- Out of sight, the preview is red and says so, and a click is refused with a note.
- A Cargo vehicle's Worksite can still place a site out of sight: the trucks drive out to it. See `HUD_POLISH.md`.
