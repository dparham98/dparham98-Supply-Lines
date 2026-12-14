# Temple of Science model

Asked for on 2026-11-19. The look is an armoured temple combined with an observatory: columns, armour, brass and glow, an observatory dome and a glowing orb. There is no concept sheet. Since 2026-12-13 it is Gemini's detailed rebuild (`Blender/Buildings/TempleOfScience/build/photorealistic/`), which keeps the first model's layout, part names and size and adds construction scaffolds, clips and a death effect.

## The model

- **Size.** True scale in metres. The plinth fills 5.8 x 5.8 m of the 6 x 6 footprint. The orb's rings reach 6.6 m, just above the Depot, so the Temple reads as a landmark.
- **Facing.** In Blender the door faces -Y. In the game that is +Z, toward the default camera, as for the other buildings.
- **Budget.** Gemini's file holds about 122,000 triangles (the death effect 79,000). The export thins them for the game camera to about 23,000 (30,000) and paints the building with the painterly bake (docs/TEXTURING_PILOT.md).

The parts:

- **Plinth.** Three stepped, chamfered terraces with brass edges and hazard edging in front of the door. A `team_color` banner sits on each corner of the lowest terrace.
- **Drum.** The octagonal cella in riveted armour plates. Seven of its faces carry a tall cyan research slit in a brass frame. The front face holds the armoured double `door`, with a lit lintel above it.
- **Columns.** Eight armoured octagonal columns on the drum's corners, with brass bases, rings and capitals, and a cyan conduit strip down each.
- **Entablature.** The octagonal ring the columns carry, with a `team_color` frieze, brass studs and a brass cornice. Over the door is a gabled pediment with a `team_color` tympanum and the faction fang (`pediment_fang`, black, from the Drone).
- **Dome.** A brass collar and a `team_color` band, then a ribbed gunmetal observatory dome. A 30° shutter slit in the dome faces the camera. The `telescope` (pivot on its trunnion) tilts out through the slit.
- **Pylons.** Four sensor pylons with cyan tips stand on the top terrace.
- **Armillary.** A `mast` on the dome's crown carries the `Armillary` empty. Under it are `Orb` (material `tos_orb`, emissive), `RingA` and `RingB`.
- **Scaffolds.** `build_scaffold_01..04`, four steel-and-timber hoist towers, show only during Build.

## In the game

- `scenes/models/temple_of_science_model.tscn` puts the GLB under `Rig`, with `scripts/components/research_rig.gd` on its root, as for the Foundry and the Forge.
- **Clips** (24 fps): `Idle` (4 s, looping: one armillary ring and the orb turn, and the telescope nods), `Research` (4 s, looping, while `temple_of_science.gd` reports research under way: both rings turn and the telescope tilts further out; the orb no longer brightens, as the old script made it), `Build` (10 s, scrubbed by construction progress: the scaffolds rise, then the Temple goes up inside them) and `Die` (5.5 s).
- At death `scenes/models/temple_of_science_death_fx.tscn` plays the separate effect's `Death` clip: a plasma overload (`Flash_Plasma_Core`) with flying sparks, dome plates, glass, pipes and rubble. Since Gemini's update of 2026-12-13 the fire, smoke, embers and scorch come from the game's volumetric shaders (`scripts/components/depot_destruction_vfx.gd`, preset `temple`), as on the Depot.
- Team paint (`scripts/components/team_paint.gd`) repaints every surface whose material is `team_color`.

## Rebuilding

Gemini's `build/photorealistic/build_photorealistic_temple.py` rebuilds the model and its clips; the saved file is the working copy. Export it, then refresh the HUD images:

```
blender Blender/Buildings/TempleOfScience/TempleOfScience.blend --background --python-exit-code 1 --python Blender/Buildings/TempleOfScience/build/export_temple.py -- --to-assets
Godot --path . --script res://scripts/tools/render_hud_images.gd -- temple
Godot --headless --path . -s scripts/tools/make_knights_command_cards.gd
```

Without `--to-assets` the export goes to `Blender/Buildings/TempleOfScience/export/` for checking; `--full-detail` skips the thinning and `--no-bake` the painterly bake.

The HUD renderer views models from -Z, where units face. The Temple's door faces +Z, so its entry in `render_hud_images.gd` turns the view to 215° to show the front. Other buildings still use 35°, which shows their backs.
