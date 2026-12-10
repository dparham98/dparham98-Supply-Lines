# Two Lakes

Two Lakes is a 500 x 500 m map for up to six players, playable as `scenes/maps/lakes_skirmish.tscn`. It is the game's main scene since 2026-11-17: **F5** runs it. The balanced map (`BALANCED_MAP.md`) was the main scene before and is still playable with **F6** on its scene. The design was agreed in conversation on 2026-11-15 and 16.

![layout](images/two_lakes_layout.png)

## The idea

The goal of a game is to take the middle and entrench there, and so out-produce the other side. The map is built to make that the natural thing to fight over, while the ways round the middle are open from the first minute.

- **The Crossing.** The middle is a neck of forest between two small lakes, on the straight line between west and east. It is shut at first: Scouts slip through, a Tank cuts a road by driving in, Infantry fell their way in. Water closes both its flanks, so whoever holds it has two mouths to guard, each about 58 m wide.
- **What it holds.** Everything that matters late, within about 40 m:
  - the Iron Crag on the north shore, with twin mines facing south into the Crossing, and a gate mine inside each mouth that faces in, at the other side's;
  - the mother seam of coal at the very middle, the largest field on the map, and a field inside each mouth;
  - five places for a dam (two on the north lake, three on the south), against one at each start's own lake.
- **The lane opens.** The Crag stands on the north shore only. No rock divides the Crossing; once the trees are felled the straight road is open from end to end.
- **The ways round.** The central lakes are small, so the ways round their outer shores are short and open. The early game is fought there. In each field a pair of mines stand in facing mountains either side of the centre line, each looking at its partner, with coal between them walled by the rock. The pairs split each field into an inner pass (by the lake) and an outer pass (by the map's edge).
- **Every start has the same to hand:** a mine in the mountain just north of it, a wood with a small coal field a few trees in, and a lake of its own behind forest, with a second coal field and a place for a dam. An expansion mine stands on the way out of each.
- **Mirrored, not turned.** The east is the west mirrored left to right. The game looks north, so a mine that faced north would be hidden behind its mountain; a mirror keeps every mine facing the same way for both sides. No mine faces north. The north (grass) and the south (desert) differ in their arrangement and are balanced by measurement, not by shape.
- **Forest for Scouts.** Belts of forest along the west and east edges join the starts' woods, and woods and copses are scattered over the open ground, so a Scout can cross much of the map under cover.

## Measured

`scripts/tools/draw_lakes_layout.gd` prints these each time it draws the layout, and writes them on the picture. Lengths are as a unit walks them, in straight lines over open ground; times are for Infantry at 2 m/s.

| Way, on open ground with nothing felled | Length | Longer than straight | On foot | Tightest place |
| --- | --- | --- | --- | --- |
| West to East | 414 m | 13% | 3:27 | 24 m |
| North-west to North-east | 313 m | 2% | 2:36 | 38 m |
| South-west to South-east | 306 m | 2% | 2:32 | 30 m |
| A corner start to the opposite middle start | about 373 m | 1% | 3:06 | 24 m |
| Between neighbours on one side | 171 to 176 m | 3 to 11% | about 1:27 | 24 m |

| From each start | Distance | Trees to fell first |
| --- | --- | --- |
| Home mine | 16 m | 0 |
| Lake coal (1,000) | 44 to 62 m | 5 to 6 |
| Its lake's water | | 7 to 10 |
| Expansion mine | 83 to 87 m | 0 |

These are measured from where each start's Depot stands. On West and East that is 8 m north of the layout's start point, after the playtest of 2026-11-17 asked for the start to be a little closer to its mine; the other four starts' markers are where the layout puts them. Trees to a coal seam are counted until a builder can touch a 2 x 2 mine footprint on it.

**Coal balance (2026-11-19, for testing).** A start has no coal beside its Depot. Its nearest coal is its lake seam (1,000), 5 to 6 trees inside the wood: Gemini's thinner belts round coal. Gemini also moved a 500-coal starter seam inside each Depot's range behind two trees; the playtest of 2026-11-19 found that made coal too easy to reach (a mine is worked from a few metres away, so a finished one needed no felling at all), and those six seams were taken out. Before this the starter seams were 28 to 29 m out behind 3 trees, and the lake seams 9 to 10 trees in.

- **Into the Crossing from the West start:** the mouth is 114 m away (0:57 on foot, 0:38 by truck). Trees to fell before reaching the gate mine 22, the coal inside the mouth 23, the Crag's mines 27, the mother seam 45, and right through to the other side 54.
- **From a corner start** the mouth is about 193 m (1:36).
- **The pass mines** are about 150 m from the nearest start on their own side and 163 m from the other side's, with nothing to fell. The coal between them is 7 trees in from the yard, to a mine footprint.
- **Totals:** 20 mine sites (6 home, 6 expansion, 4 pass, 2 gate, 2 Crag). Since Round 3 their iron is tiered by each mine's `site_reserve`: home 2,250, expansion 3,500, pass and gate 5,000, Crag 8,000 (`docs/ROUND3_CYBORG_ECONOMY.md`; the terrain still holds 7,500 a site, and the mine sets its tier when the map loads); 11 coal fields holding 20,100 (lake 6,000, pass 4,200, mouth 4,000, mother seam 5,900); 11 places for a dam.
- **Ground:** grass 39%, forest 20%, desert 16%, mountain 16%, water 9%.

## Files

| File | What it is |
| --- | --- |
| `scripts/tools/draw_lakes_layout.gd` | Draws `assets/maps/lakes/layout.png` from scratch, measures it and writes `docs/images/two_lakes_layout.png`. Running it again overwrites hand edits to the layout. |
| `scenes/editor/map_editor.tscn` | The map editor ([MAP_EDITOR.md](MAP_EDITOR.md)): brushes `layout.png`'s tiles and paints textures into `paint.png`, sets the mines' iron and draws the dam channels in the scenes, and runs the rebuild below as Save and Bake. Versions of the map, the original among them, are kept in `assets/maps/lakes/versions/`. |
| `assets/maps/lakes/` | The layout, the files built from it, the water's surface mesh, and in `terrain3d/` the Terrain3D ground: height, painted textures and colour ([TERRAIN3D.md](TERRAIN3D.md)). |
| `scenes/maps/lakes_terrain.tscn`, `lakes_terrain_landmarks.tscn` | The terrain and its saved scenery. |
| `scenes/maps/lakes_skirmish.tscn` | The playable scene. Every one of the 20 mine sites has its mine from the start (they are shared, so any side's Infantry can work them). The player holds the West start; the enemy player holds the East start with the same Depot, Infantry and Cargo truck (ENEMY_AI.md). The other four starts are markers under `Sites`. |
| `tests/two_lakes_map_test.gd` | Headless: the mirror, the mine sites, the coal, the built home mines, and that the open way goes round a lake while the straight road is shut by forest. |
| `tests/two_lakes_runtime_check.gd` | Rendered: the whole map, the West start, the Crossing, the Crag and a pass, and the frame rate. |

Rebuild after changing the layout tool or editing `layout.png` (skip the first line to keep hand edits; the map editor's Save and Bake runs the rest, with the minimap):

```bash
godot --path . --script res://scripts/tools/draw_lakes_layout.gd
godot --headless --path . --script res://scripts/tools/build_map_data.gd -- --map=res://assets/maps/lakes
godot --headless --path . --script res://scripts/tools/build_ground_blend_map.gd -- --cells=res://assets/maps/lakes/terrain_cells.bin --output=res://assets/maps/lakes/ground_blend.png
godot --headless --path . --script res://scripts/tools/build_terrain3d_map.gd -- --map=res://assets/maps/lakes --scene=res://scenes/maps/lakes_skirmish.tscn --crossing=70
godot --headless --path . --script res://scripts/tools/build_water_basin.gd -- --cells=res://assets/maps/lakes/terrain_cells.bin --basin=res://assets/maps/lakes/water_basin.res --surface=res://assets/maps/lakes/water_surface.res --material=res://assets/maps/lakes/map_water.tres
godot --headless --path . --import
godot --headless --path . --script res://scripts/tools/rebuild_terrain_scenery.gd -- --terrain=res://scenes/maps/lakes_terrain.tscn
godot --headless --path . --script res://tests/two_lakes_map_test.gd
```

The map's `terrain_data.png` and `ground_blend.png` must stay uncompressed (`detect_3d/compress_to=0` in their `.import` files), as on the other maps.

## How it is drawn

- **The ground is a Terrain3D node** since 2026-12-01 ([TERRAIN3D.md](TERRAIN3D.md)): one sculpted surface for the open ground, the rock and the lakes' beds, with mountains carrying on round the map. It is baked from the cells and is art only.
- **Its own light.** `scenes/maps/lakes_lighting.tscn` is this map's copy of the shared `lighting.tscn`: a warmer, stronger sun (1.75 against 1.45), a brighter and cooler sky fill, and a little more exposure, contrast and colour. The other maps keep the shared scene. The nodes keep their names, so the Shadows setting finds the Sun as before.
- **Motion.** The forest's tops sway in gusts that cross the wood as waves (`wind_sway` 0.12 m on the terrain scene; the other maps leave it at 0), and slow cloud shadows drift over the whole view (`CloudShadows` in `lakes_lighting.tscn`, `assets/shaders/cloud_shadows.gdshader`). Both are drawing only.
- **Ground that reacts to play.** Shells and mines scorch the ground, treads and feet wear lines into it, and buildings stand on packed earth, only where the player can see at the time ([GROUND_MARKS.md](GROUND_MARKS.md)). Drawing only.
- **A minimap of the real ground.** The minimap's picture is `assets/maps/lakes/minimap.png`, rendered from straight above the terrain scene in the map's own light by `scripts/tools/render_minimap.gd` (it needs a window; forest cells are shaded so the woods stand out from the grass). `layout.png` is still the source the cells are built from. Render it again after anything that changes how the ground looks.
- **Its own water.** `assets/maps/lakes/map_water.tres` sets the shared water shader for this map: three colours by depth (clear green shallows, blue, and dark blue where the bed is deepest), a web of light on the bed in the shallows, a pale waterline under the foam, and glints on the open water. The balanced map keeps the shared material, where these are off.
- **Worn ground.** A track runs from each start to its mine, and from the West and East starts towards the Crossing; the ground is trampled at the Crossing's mouths and stained with iron round the Crag ([TERRAIN3D.md](TERRAIN3D.md)).
- **Mines stand from the start**, so the rock round each cut is shaped to meet one: about 4.7 m high at the cut's back, where the mine's own rock collar ends, falling to 1.7 m at its mouth and rising again away from the cut (`SITE_BACK`, `SITE_MOUTH`, `SITE_SLOPE` in `scripts/tools/build_mountain_mesh.gd`).
- **Coal lies in the ground.** No lumps stand on it: the terrain's `coal_scene` slot is empty, and the ground shader draws each Coal cell as black, broken rock with a dull shine. A cell that is dug out is drawn as bare earth, as before.

## Not settled

- **Dams:** each place for one is drawn as a channel 8 cells wide between a lake and a small bay. Since Round 3 the Cyborgs build a Hydro Dam across one (`docs/ROUND3_CYBORG_ECONOMY.md`); the eleven channels are `dam_channels` on the TerrainGrid in `scenes/maps/lakes_terrain.tscn`. Forest walls most of them: only the two outer north channels and the two inner north ones have open ground for a Depot within range, so the rest need felling first.
- **The middle may not be worth enough in a two-player game,** where each side has three starts' worth of safe mines, coal and dam places on its own half. Making the Crag's sites richer than ordinary ones would be a rule change, not a map change.
- **The Crossing may be too easy to hold:** two mouths of 58 m against a Tank's 30 m range. Only play will tell.
- **Mines that face east or west** (the pass and gate mines) are partly hidden by their mountain from the game's camera. Each stands at the south end of its face, where the rock in front is lowest.
- **Only two starts are in play.** The scene has no way yet to choose starts or add players.
- **Frame rate** at 1280 x 900 on the development machine (2026-11-16): 392 frames a second at the West start, 169 over the Crossing, 56 with the whole map in view (15.9 million triangles, mostly forest tiles).
