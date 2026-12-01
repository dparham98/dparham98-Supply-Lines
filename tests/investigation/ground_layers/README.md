# Layered ground prototype (2026-11-30)

A look trial, not a feature: one 128 m patch round the West start of Two Lakes drawn with six painted ground layers
instead of grass and sand. Gameplay is untouched. Nothing here is in the game; the `.gdignore` keeps Godot from
importing it.

| File | What it is |
| --- | --- |
| `build_layers.py` | Writes six tileable layers (grass, dry grass, dirt, rock slab, scree, meadow), each 1024 px over 8 m with its height in alpha and a normal map, and paints the patch's control maps from `terrain_cells.bin`. Needs numpy, scipy and Pillow. All procedural: no outside art. |
| `terrain_surface.patch` | The change to `assets/shaders/terrain_surface.gdshader`, against `main` at `a035dbd`: a `layer_region`, two texture arrays, two control maps, and a blend where each layer competes by paint plus its own height. With `layer_region` left at zero the shader draws as before. |
| `ground_layers_shots.gd` | Renders the patch off and on from four views. |
| `shots/` | Before and after, the six layers, and the paint map. |

To rerun, in a scratch checkout of `main`: apply the patch, copy the two scripts into `prototype/`, run
`python3 prototype/build_layers.py assets/maps/lakes/terrain_cells.bin`, then the shots script with `GROUND_SHOTS`
set to an output folder.

The shots were rendered with software OpenGL (Godot's Compatibility renderer), not the game's Forward+ renderer. The
black lake bed and the flat lighting in them are that renderer, not the prototype.

## Second pass: painted, and judged by how units read

The owner asked for a painted, slightly exaggerated look, a clean start (no worn tracks), and unit readability first.
The layers are now flat tones with soft edges. `ground_layers_shots.gd` stands one of each unit on the grass and
renders with and without them, so the difference can be measured in the middle of the line-up:

| Ground | Busyness (brightness spread within 20 px) | Unit against ground | Ratio |
| --- | --- | --- | --- |
| Now | 0.069 | 0.262 | 3.8 |
| Painted, shapes 0.7 to 2.8 m, four strong tones | 0.060 | 0.251 | 4.2 |
| Painted, shapes 1.6 to 5.5 m, three close tones | 0.019 | 0.258 | 14.0 |

The busy version was rejected: its shapes were the size of a foot soldier. The rule that came out of it is that
ground shapes should be larger than the smallest unit and closer in tone to each other than any unit is to the ground.

## Third pass: unit aids, team colours, sparse scenery

`unit_aids_shots.gd` (with `unit_aids.gdshader` and `unit_outline.gdshader`) stands one of each unit from both sides
on the painted patch and renders: a soft dark disc under each unit, a thin dark outline, both, four other player
colours, four selection-ring colours, and the terrain kit scattered sparsely by the paint map. Grass and dry grass
now carry faint blade strokes and dirt a grain.

What the renders showed:

- Green paint on grass is the readability problem. Blue, gold and white all stand off it; red already does.
- The outline at 0.035 turned foot soldiers into black blobs. At 0.014 it helps vehicles and does little for infantry.
- The disc is a mild help everywhere and costs nothing in clarity.
- Kit pieces at life size are dark specks from the play camera. In clumps of three to five at over twice life size
  they read as flowers, tufts and stones. White flower clumps are as bright as a Knight in white armour.

## Fourth pass: exaggerated grass, and how the small Cyborg units read

`build_layers.py` now also writes three bolder grass layers (`0_grass_bold`, `_bolder`, `_tufts`): tufts of three to
five fat tapered blades painted into the texture, so they cost no polygons. `GRASS=bold AIDS_ONLY=grass` on
`unit_aids_shots.gd` renders one with blue units and the disc.

| Grass | Busyness | Unit against ground | Ratio |
| --- | --- | --- | --- |
| A faint | 0.027 | 0.205 | 7.6 |
| B bold | 0.036 | 0.252 | 7.0 |
| C bolder, denser | 0.042 | 0.256 | 6.2 |
| D few big tufts | 0.041 | 0.257 | 6.3 |

Team paint visible from the close camera, in pixels: Deforester 241, Grenadier 377, Scout 314, against 1,539 for a
Round Table Marine and 1,603 for a Grail Sentinel.
