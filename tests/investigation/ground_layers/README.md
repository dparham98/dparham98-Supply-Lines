# Layered ground prototype (2026-11-30)

A look trial, not a feature: one 128 m patch round the West start of Two Lakes drawn with six painted ground layers
instead of grass and sand. Gameplay is untouched. Nothing here is in the game; the `.gdignore` keeps Godot from
importing it.

| File | What it is |
| --- | --- |
| `build_layers.py` | Writes six tileable layers (grass, dry grass, dirt, packed earth, scree, meadow), each 1024 px over 8 m with its height in alpha and a normal map, and paints the patch's control maps from `terrain_cells.bin`. Needs numpy, scipy and Pillow. All procedural: no outside art. |
| `terrain_surface.patch` | The change to `assets/shaders/terrain_surface.gdshader`, against `main` at `a035dbd`: a `layer_region`, two texture arrays, two control maps, and a blend where each layer competes by paint plus its own height. With `layer_region` left at zero the shader draws as before. |
| `ground_layers_shots.gd` | Renders the patch off and on from four views. |
| `shots/` | Before and after, the six layers, and the paint map. |

To rerun, in a scratch checkout of `main`: apply the patch, copy the two scripts into `prototype/`, run
`python3 prototype/build_layers.py assets/maps/lakes/terrain_cells.bin`, then the shots script with `GROUND_SHOTS`
set to an output folder.

The shots were rendered with software OpenGL (Godot's Compatibility renderer), not the game's Forward+ renderer. The
black lake bed and the flat lighting in them are that renderer, not the prototype.
