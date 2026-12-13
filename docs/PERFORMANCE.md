# Big-battle performance

Two Lakes is meant for up to six players, so a few hundred units on the map at once will be normal. A stress test on 2026-11-19 put that load on the game: a full economy, production, three trains and waves of 280 units (140 a side) meeting in open ground. Nothing broke (no crash, hang, script error or leak), but the frame rate fell far too low. This page records where the time went, what has been changed, and what is still to do.

## Where a frame went

Measured in a 250–300 unit fight with the camera on it, before the changes below:

| Part | Time a frame | Why |
|---|---|---|
| Unit scripts | 20–40 ms | Every armed unit asked every unit on the map for a target, every frame. Lane checks sampled every 0.25 m. |
| Map overlay and minimap | about 22 ms | For every actor, every frame, the overlay searched its whole model for meshes, for hover and again for every health bar. A cache of hidden labels emptied itself once past 512 actors. The minimap redrew every felled cell and track piece every frame. |
| Drawing | 20–30 ms | About 25,000–32,000 draw calls. Each unit is many meshes, one draw call per material on each, drawn again for each of the sun's 4 shadow cascades (out to 340 m). |
| Death and impact effects | grows through a fight | Each death effect is 54–202 animated pieces for 4–6 seconds. Fifty deaths put thousands of animated meshes on the map. |

Draw calls a unit makes in each pass (main view or one shadow cascade):

| Unit | Surfaces | Distinct materials |
|---|---|---|
| Tank | 144 | 18 |
| Motorcycle | 98 | 16 |
| Scout | 88 | 17 |
| Drone | 72 | 14 |
| Grenadier | 69 | 20 |
| Infantry | 33 | 28 |
| Cargo truck | 36 | 9 |

## What changed

- **Targets** (`docs/COMBAT_BATCH.md`, Targeting in big battles):
  - Units look only among units near them (`scripts/combat/unit_grid.gd`).
  - A unit with nothing in its sights looks round every 0.2 s, not every frame.
- **Lanes** (`docs/PATHING.md`): each line is walked cell by cell (`terrain_grid.gd` `segment_open`), not sampled every 0.25 m.
- **Units' own upkeep:**
  - A unit's claim name is built once.
  - Its labels are written only when what they show changes.
  - A model with no BackLoad is not searched for one every frame.
- **Picking meshes** (`selection_bounds.gd`):
  - Each actor's list of pickable meshes is kept for about a second.
  - It is looked for again at once when a child is added to or taken from Visuals, or when a kept mesh leaves the tree.
  - Whether each mesh is shown, and where, is still read every time.
- **Map overlay** (`map_overlay.gd`):
  - Hover is found again when the pointer moves, and otherwise every 6 frames.
  - Bars and icons are worked out only for actors on or near the screen (160 px margin).
  - The hidden-label record no longer empties itself.
- **Shadows:** the Sun's four shadow cascades cost 5–10 ms a frame more than two when zoomed out to the overview, on an RTX 5070 Ti. The menu's Shadows setting chooses High (four), Medium (two), Low or Off (`SETTINGS.md`).
- **The start of a match:** first-time loads and shader compiles are done behind the loading screen, so the first 30 s of play had no frame over 33 ms (`LOADING_SCREEN.md`).
- **Minimap** (`tactical_minimap.gd`): drawn again every 0.1 s. Since 2026-11-29 the camera's outline is on a layer of its own that follows every frame, so panning no longer redraws the map (`HUD_PERFORMANCE.md`).
- **Effects nobody can see** (`skirmish.gd` `in_view`):
  - A unit dying more than a fifth of a screen beyond the edge leaves no corpse to play out its death.
  - A shell bursting there shows no burst.
  - Without a window (the headless checks), everything counts as seen.
- **Death clips in a crowd** (added 2026-11-22): at most 12 unit death clips play at once (`unit_agent.gd` `DEATH_CLIPS_MAX`). A unit dying while 12 are playing goes at once, as an off-screen death does. Buildings are not counted or capped.

## Measured

| Test | Before | After |
|---|---|---|
| Headless, 300-unit fight, fixed 1/30 s step | 6–10 fps | 30–34 fps |
| With the window, camera centred on a 250–300 unit fight | 11–13 fps | 14–17 fps |
| With the window, second wave (about 330 units) | 7–8 fps | 25–31 fps |

## Measured again on 2026-11-22

After fog of war, the Ubermech and the new infantry model reached main, a battle-only test (`battle_stress.gd`, kept in the session scratchpad): Two Lakes, no economy or enemy AI, 20 of each of the 7 unit types a side (280 units), then a second wave 30 s later, camera centred on the fight, vsync off, an RTX 5070 Ti. Figures are frames a second at about 280 units, and the mean from 10 s on.

| Build | Rendered, at 280 units | Rendered, mean | Headless (1/30 s step), mean |
|---|---|---|---|
| main (8716fa7) | 4 | 10.3 | 36.4 |
| This branch before the death clip cap | 10–14 | 11.8 (one wave) | 57.0 |
| This branch with the cap | 14 | 16.8 (one wave) | |

Where a rendered frame goes on this branch at about 270 units:

- **Unit scripts:** about 22 ms (`unit_agent` `_process`), with 35 ms for all scripts.
- **Engine work for the unit models:** about 45 ms. Hiding every unit's Visuals took a frame's process time from about 90 to 45 ms and doubled the frame rate. Freezing the animations saved little, so the cost is the models' many nodes (transforms) rather than the clips.
- **Drawing:** 20–30 ms of render CPU for about 29,000 draw calls. With unit shadows off, it is about 10,000 draw calls and 12 ms.

Pieces per unit model now (each MeshInstance3D is a transform to update and at least one draw call per pass):

| Unit | Mesh pieces | Surfaces |
|---|---|---|
| Tank | 59 | 144 |
| Motorcycle | 38 | 98 |
| Scout | 25 | 113 |
| Deforester (infantry) | 24 | 55 |
| Grenadier | 18 | 69 |
| Drone | 15 | 72 |
| Ubermech | 2 | 14 |

The Ubermech, one skinned mesh, shows what the others could be.

## Merged models

Added 2026-11-22, starting with the Tank.

- **Why.** Each piece of a unit model is a node the engine moves every frame the unit moves, and at least one draw call per pass. Most of a model's pieces never move on their own, so they can be one mesh with the part they ride on.
- **The tool.** `scripts/tools/merge_model_parts.gd` reads a model scene and writes a merged one.
  - Each entry in its `MODELS` names the pieces to keep as their own nodes: the ones a script or a death clip moves, hides, recolours or looks up by name.
  - Every other piece is folded into the kept piece it hangs from, one surface per material. `team_color` surfaces keep their material, so team paint still finds them.
  - Muzzle-flash scenes inside the model stay as they are.
  - The meshes go to `assets/models/units/merged/` and the scene to `scenes/models/<id>_model_merged.tscn`.
  - The source model scene, the GLB and the Blender files are not changed. **Run the tool again after any change to the model:**
    `Godot --headless --path . --script res://scripts/tools/merge_model_parts.gd -- tank`
- **The Tank.** `scenes/gameplay/tank.tscn` now uses `tank_model_merged.tscn`.
  - It went from 59 pieces and 144 surfaces to 20 pieces and 52 surfaces.
  - Kept as their own pieces: the hull, turret, barrel mount and barrel, the roof hatch and roof gun, the driver's hatch, the tracks, road wheels, return rollers, sprockets and idlers, and the three neon lamps.
  - Folded in: the aprons, skirts, axle caps, headlamp housings, rear deck and turret ring into the hull; the visor, optics, service housing, vents and shoulder plates into the turret; the muzzle brake into the barrel; the roof gun's bearing into the hatch; its barrel into the roof gun.
- **Looks.** Rendered from four sides in both teams' paint, the merged Tank matches the original pixel for pixel.
- **Measured.** About 200 Tanks fighting, camera on them: 21.5 fps unmerged, 30.9 fps merged (mean from 10 s on).

## Model detail budgets

Added 2026-12-13 with the Model detail setting (`SETTINGS.md`).

- **The tool.** `scripts/tools/crowd_benchmark.gd` measures what the models cost to draw at each Model detail level. Run it with a window on the machine to be measured:
  `Godot --path . --script res://scripts/tools/crowd_benchmark.gd`
  - It puts model crowds on Two Lakes near the player's start, playing their move clips, and times 5 s at each level after a warm-up.
  - Only the models are spawned: no unit scripts, economy or AI.
  - Arguments after `--` pick scenarios and levels, for example `-- deforesters high,ultra`.
  - It uses the saved Shadows and smoothing settings and prints them; nothing is saved.
  - Results print as `BENCH` lines and go to `crowd_benchmark.json` under the test output folder.
  - Close the game first: another window on the same GPU moved its figures by up to a quarter.
- **Scenarios:**
  - `map`: the map alone.
  - `deforesters`: 80 Deforesters.
  - `army`: 80 mixed units (20 Deforesters, 10 Scouts, 10 Tanks, 20 Round Table Marines, 10 Forester Maidens, 10 Warhounds).
  - `buildings`: the Keep, Dragon Yard, Hydro Dam, Chapterhouse, Barracks, Tank Factory, Depot and Foundry.
- **Budgets,** on the reference machine (RTX 5070 Ti, 1600 × 900):
  - A crowd runs at 45 fps or more on Ultra and 60 fps or more on High, Medium and Low.
  - Video memory stays within 2 GB.
  - The lower levels share High's floor. They only draw fewer triangles, so a crowd held back by draw calls runs no faster on them.
  - A scenario under its budget prints `MISS`.

Measured on 2026-12-13 with the Deforester's simpler versions (PR #286), shadows High, MSAA 4×, two runs:

| Scenario | Ultra | High | Medium | Low | Triangles, Ultra / High | Draw calls | Video memory |
|---|---|---|---|---|---|---|---|
| Map only | 242–252 fps | 224–247 | 238–247 | 221–227 | 20.7 M / 1.6 M | 850 | 553 MB |
| 80 Deforesters | 76 | 111–112 | 106–112 | 111–112 | 94 M / 30 M | 1,330 | 1,394 MB |
| Mixed army of 80 | 53–55 | 52–55 **MISS** | 54–55 **MISS** | 54 **MISS** | 55 M / 10 M | 10,700 | 875 MB |
| Eight buildings | 179–197 | 175–190 | 181–189 | 170–182 | 21 M / 1.8 M | 1,965 | 596 MB |

- **The mixed army misses at every level, and Model detail cannot fix it.** It makes about 10,700 draw calls a frame while the GPU takes under 5 ms below Ultra: the cost is the number of model pieces and materials, not triangles. The fix is the merging below.
- **Ultra draws about 12 times the triangles** on the map's scenery and the buildings, but the frame rate barely moves there.
- **The Deforesters gain most below Ultra:** 76 fps whole, about 111 with their simpler versions.
- Video memory stays well within budget. Most of it (about 840 MB) is the Deforester's full-resolution model.

## Still to do

The remaining cost is mostly the unit models: their pieces, and drawing them.

- **Merge the other models** with `merge_model_parts.gd` (the mixed army misses its Model detail budget on draw calls): the Motorcycle (38 pieces), Scout (25), Deforester (24), Grenadier (18) and Drone (15). The skinned figures need their own handling: their pieces follow bones. Each needs its kept pieces worked out and a check that it looks the same.
- **Fewer materials:** the merged Tank still has 52 surfaces, one per material in each kept piece. Fewer, shared materials (a texture atlas) would cut that further, but that is work on the Blender files.
- **Shadows:**
  - The sun's shadows reach 340 m with 4 cascades, and units off screen are drawn into them.
  - Fewer cascades or a shorter reach would cut drawing a lot, but it changes the look. A graphics-quality setting may be the right home for it.
- **Unit scripts:** walking is still the largest per-unit cost. A simulation step slower than the frame (units deciding 10–20 times a second, with their models moved smoothly in between) would cut it further. Godot's own physics interpolation was tried and made things worse at this node count (about 18,000 nodes), so it would need to be hand-written.
