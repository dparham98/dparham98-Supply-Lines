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
