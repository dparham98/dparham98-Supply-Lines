# Terrain3D ground

Two Lakes draws its ground with the Terrain3D plugin (`addons/terrain_3d`, version 1.1.0) in place of the flat plane, the separate mountain mesh and the separate lake-bed mesh. It is art only. Terrain categories, pathfinding and building rules still come from `assets/maps/lakes/terrain_cells.bin` and the `Ground` node's 1 m grid, units and buildings still stand at height 0, and clicks still land on the `Ground` node's flat collision. The other maps are drawn as before.

## What is in the scene

`scenes/maps/lakes_terrain.tscn` holds a `Terrain3D` node beside `Ground`:

| Setting | Value | Why |
| --- | --- | --- |
| `data_directory` | `res://assets/maps/lakes/terrain3d` | Sixteen regions of 512 px, with `assets.tres` (the texture list) and `material.tres` beside them. |
| `vertex_spacing` | 0.5 m | Fine enough for a half-metre lake bank and for the walls of a mine's cut. Sixteen regions then reach 512 m from the middle each way: the 500 m map and 262 m of mountains round it. |
| `collision_mode` | Disabled | Nothing collides with the drawn ground. |
| `mesh_size`, `mesh_lods` | 64, 6 | The finest mesh covers what the camera sees at play zoom. |
| `free_editor_textures` | Off | Left on, Terrain3D frees its source textures once the game runs, and loading the texture list again in the background then waits on the main thread. A map loaded directly while a background load of it was still under way froze the game (`tests/loading_screen_test.gd` caught it). |

`Ground` keeps its script, its cells and its material (which still carries the match's cleared-cells mask for the forest tiles), but has no mesh. `scripts/terrain/terrain_assets.gd` points Terrain3D's finest mesh at the camera rig's focus, because the game's camera is orthographic and stands far back from what it looks at.

## How it is baked

Nothing is sculpted or painted by hand, and nothing is generated while the game runs. One tool writes everything from the cells:

```bash
godot --headless --path . --script res://scripts/tools/build_terrain3d_map.gd -- --map=res://assets/maps/lakes --scene=res://scenes/maps/lakes_skirmish.tscn --crossing=70
```

It takes about a minute. Hand edits made with Terrain3D's brushes are overwritten by the next run, so a change that should last belongs in the tool, or for textures in the map's paint layer (below). The bake itself is `scripts/tools/terrain3d_baker.gd`, which can also bake a patch of the map again: the map editor uses it for its live view ([MAP_EDITOR.md](MAP_EDITOR.md)).

- **Height.** Open ground (grass, desert, forest floor, coal, mine sites) is exactly 0. Mountain cells rise with the shape `scripts/tools/build_mountain_mesh.gd` gave the old mesh (ledges, an 11 m ceiling under Drone height, rock lowered round each mine's cut); the sums are shared through `scripts/tools/mountain_shape.gd`, so change the two together. A vertex on the edge of a mine site is the cut's floor, so the wall stands inside the rock and the mine fits as before. Water cells sink along the drawn shoreline of `scripts/tools/shore_field.gd`, which the reeds and lily pads already follow: a bank, a slow fall to 1.5 m over the first 5 m, then on down to 4.5 m by 30 m from the shore (`LAKE_DEPTH`, `LAKE_DEEP_AT`), so each lake is shallow round its edge and deep in its middle.
- **Round the map.** The map's own border is Mountain cells. Past the edge that rock carries on and climbs to about 45 m, so the whole-map view shows a valley among mountains instead of a square on a void. It is dimmed in the colour map so the playing field stands forward.
- **Textures.** Each point is painted with its two strongest textures and a blend between them (Terrain3D's control map): grass and flowering grass in drifts, sand, stony sand and cracked earth in the desert, moss and litter under and just outside the woods, grey scree in clumps at the foot of rock, dark cliff on steep rock, pale weathered stone with patches of rubble on its tops and shelves, snow above 8.7 m, worn earth at each mine's mouth, wet sand or mud at the waterline, and coal with pale spoil beside it. The desert and grass border and the forest edge wander with noise.
- **Worn ground.** With `--scene`, the tool reads the starts saved in the playable scene (the markers under `Sites`) and wears a track from each to its nearest mine. With `--crossing=70`, the two starts on the middle line also get a track towards the Crossing, with trampled ground where it meets the forest 70 m from the middle, and the bare ground round the middle is stained with iron and breaks into plates. The tracks are thin grass over pale earth. They are drawn only: they are not the Knights' roads and give no speed.
- **Paint.** When the map's folder has a `paint.png` (2048 px, one to each pixel of the ground), its brushed textures are laid over the worked-out ones: red and green name two textures, blue is the second's share and alpha how much paint lies there. The paint takes that share of the point's texture weights and draws the colour towards the texture's own tint, keeping a quarter of the light and shade, and dries a wet bank. The map editor's Textures brushes write it ([MAP_EDITOR.md](MAP_EDITOR.md)); without the file the bake is as before.
- **Colour.** The colour map carries what the old ground shader worked out for every pixel: light and dark patches on the grass, straw beside the desert, shade under the trees, in the rock's crevices and at its foot, light on its crests and the lips of its shelves, strata on its faces, a rust stain on mine sites, and the wet bank. It can only darken, so plain ground sits at 0.84 and light patches have room above it (`COLOUR_BASE`).

## Textures

`scripts/tools/build_terrain3d_textures.gd` packs twelve 512 px sets into `assets/textures/terrain3d` in the form Terrain3D reads (colour with height in alpha, normal with roughness in alpha), and writes their import settings. Nine come from the project's own ground tiles (`Blender/Terrain/ground_tiles/textures`), recoloured where needed (scree, dirt and coal are the desert tiles in other colours). The forest floor and the cliff are ambientCG's Ground037 and Rock023 (the pale stone of the rock's tops is the cliff again, lighter and greyer), which are CC0 (`Blender/Terrain/ground_tiles/ambientcg/LICENSE.txt`). Snow is drawn by the tool. Run it, then an import, after changing a source or a tint:

**One style.** The sources are of two kinds, the project's painted tiles and photographed scans, and side by side they look like two games. The tool therefore puts every texture through the same three steps. *Paint* smooths fine grain into flat strokes with their edges kept (a Kuwahara filter that wraps, so the texture still tiles): 4 px for the scans, 1 px for the painted tiles, and the scans' normal maps are smoothed to match. *Grade* moves each texture's spread of light and shade toward one value, within limits. *Tone* leans every texture's darks to the same cool colour and its lights to the same warm one. The settings are `PAINT`, `SPREAD`, `SPREAD_LIMITS`, `DARKS` and `LIGHTS` at the top of the tool. Changing them needs only the tool and an import, not a new bake of the map.

```bash
godot --headless --path . --script res://scripts/tools/build_terrain3d_textures.gd
godot --headless --path . --import
```

The order of the sets is the order of the `Tex` list in `terrain3d_baker.gd`.

## Cleared forest and dug coal

`assets/shaders/terrain3d_ground.gdshader` is Terrain3D's own shader with additions marked "Supply Lines": cells cleared during a match are drawn as churned earth from the match's mask, as the old ground shader drew them; fogged ground loses colour; and the marks play leaves are drawn from their texture ([GROUND_MARKS.md](GROUND_MARKS.md)). `scripts/terrain/terrain_grid.gd` gives the Terrain3D node its own copy of the material for the match and sets the mask on it. After a Terrain3D update, let the plugin write a fresh shader (turn the material's shader override off and on with the override slot empty) and put the marked parts back.

The same shader takes about a third of the colour out of ground in the fog of war (`fog_desaturate`), reading the viewer's shade that `scripts/gameplay/fog_of_war.gd` sets on the material; the fog's own pass over the screen then dims it ([FOG_OF_WAR.md](FOG_OF_WAR.md)). The mountains round the map take the fog of the map's edge.

`material.tres` is only written when it is missing, so settings tuned on it in the Inspector are kept.

## After the map's cells change

Two Lakes' full list is in [TWO_LAKES_MAP.md](TWO_LAKES_MAP.md). The Terrain3D bake replaces the mountain mesh step; `build_water_basin.gd` is still run for the water's surface, and Rebuild terrain scenery bakes neither a mountain mesh nor a bed for a terrain scene that has a `Terrain3D` node.

## Checks

- `tests/two_lakes_map_test.gd` (headless): the sixteen regions load, open ground is level, the lakes are sunk, and the map's rock stays under Drone height.
- `tests/two_lakes_runtime_check.gd` (rendered): the whole map, the West start, the Crossing, the Crag and a pass, and the frame rate.

Measured on 2026-12-01 at 1280 x 900 on the development machine: 342 frames a second at the West start (385 before), 165 over the Crossing (164), 52 with the whole map in view (54).

## Limits

- A blocking load of the map (`load()` or `change_scene_to_file`) freezes the game if a background load of the same map is still under way and the previous match has just been freed. The game never does this: a match always starts behind the loading screen, which polls. `tests/loading_screen_test.gd` waits for its dropped load before it loads the map directly.
- A height map cannot overhang, so the wall of a mine's cut is a half-metre slope with stretched texture; the mine's own rock collar covers it.
- Coal no longer glints: it is a painted texture, not the old shader's sparkle.
- The region files are about 29 MB in the repository.

## The minimap

`scripts/tools/render_minimap.gd` renders `assets/maps/lakes/minimap.png` from the terrain scene (run it without `--headless`, then import). It is a picture only; the minimap's markers, fog and orders are drawn over it as before. Run it again after a new bake, new textures or a change of light.
