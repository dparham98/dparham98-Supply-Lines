# Arthurian Chapterhouse

[Chapterhouse.blend](Chapterhouse.blend) is the Knights' Chapterhouse, now shown as the Academy. It trains Round Table Marines, Grail Sentinels and Questing Marines. Since 2026-12-13 it is Gemini's Art Deco Academy (`build/photorealistic/`), which kept the layout, names and clip timings of the owner's Arthurian-Academy model of 2026-11-29. That model had replaced the Marine armory yard, which had itself replaced PR #143's fortified chapel-barracks. The file, the collection, the exports and the game scenes keep the `chapterhouse` name.

An open teaching hall stands at the back of the 6 x 6 m plot. Its pocket doors open onto a paved parade court. Inside, a tactical instruction table stands against the rear briefing wall. A cantilevered glass command gallery runs across the front, with "ACADEMY" lettered on its brow. Above it, a blade canopy shelters the entry. The roof has a team-colored enamel field with a gilded dragon in flight. Behind the dragon, a sweep of north-light studio windows rises toward the back. Two low glazed wings flank the court: a simulation wing to the west and a taller tactics wing to the east. Each has folded sunshades and team-colored stripes. Observation classrooms line the rear facade. In the court, a sword stand on the east side and two kite shields on the west frame inlaid rank marks. The door panels, roof field, wing stripes and shields take the owner's team color, and the amber light flutes glow in it (`team_color_glow`).

The gate faces Blender −Y and Godot +Z, toward the RTS camera, so `scenes/models/chapterhouse_model.tscn` uses the model unturned. The plinth fills 5.76 x 5.74 m of the 6 x 6 footprint and stands on the ground at 0. The dragon's wingtips reach 3.94 m.

| Clip | Length | Action |
| --- | --- | --- |
| Idle | 4 s, looping | The entry lamps pulse; the rest stands still. |
| Build | 4.17 s | Scrubbed by construction progress. The plinth rises first, then the hall, wings, studio and classrooms, and then the doors. The gallery and canopy settle on next, then the court's arms. The dragon and the lettering come last. |
| Print | 3 s | The pocket doors slide apart into the side bays. They are fully open from 1.75 s to 2.17 s, so they are open at 1.85 s, when the trained unit steps out (`print_spawn_seconds`). They are closed again by 3 s. |
| Die | 2.67 s | The parts slip apart, and the roof pieces tip and slump. Then the whole building sinks below grade. The separate `chapterhouse_death_fx` collection plays its `Death` clip (`Flash_Spire`, flying sparks, girders, glass, roof plates and rubble) alongside. Since Gemini's update of 2026-12-13 the fire, smoke, embers and scorch come from the game's volumetric shaders (`scripts/components/depot_destruction_vfx.gd`, preset `academy`), as on the Depot. |

The 16 objects are `plinth`, `Teaching_hall`, `Command_gallery`, `Sky_canopy`, `Northlight_studio`, `portal_door_L` and `portal_door_R`, `Entry_lamps`, `West_simulation_wing`, `East_tactics_wing`, `Rear_learning_gallery`, `Academy_fascia_lettering`, `Roof_Dragon_in_Flight`, `Court_Formation_Marks_and_Honors`, and the scaffolds `build_scaffold_E` and `build_scaffold_W`, which only show during Build. All are top-level in the `chapterhouse` collection; there is no root empty. `scripts/components/production_rig.gd` plays the four clips through `Rig/AnimationPlayer` and needs no node names. The armory yard's `chapterhouse_root` hierarchy is gone.

### Source and export

Gemini's scripts in `build/photorealistic/` rebuild the model and its clips (`build_photorealistic_academy.py`, with `stage_and_materials.py`, `academy_court_and_wings.py`, `academy_roof_and_dragon.py`, `animate_photorealistic_academy.py` and `geom_utils.py`); the saved file is the working copy. It holds about 76,000 triangles. The export thins it for the game camera to about 17,000 (the death effect from 65,000 to 25,000), paints it with the painterly bake and writes both game files. Run from this folder with Blender 4.5:

```text
blender -b Chapterhouse.blend --python-exit-code 1 -P build/export_chapterhouse.py -- --to-assets
```

Without `--to-assets` the files go to `export/` for checking; `--full-detail` skips the thinning and `--no-bake` the painterly bake. `blender -b Chapterhouse.blend -P build/render_review.py` renders the turnaround and clip sheets into `Blender/Previews/Chapterhouse`. Re-run `scripts/tools/render_hud_images.gd -- chapterhouse` and then `scripts/tools/make_knights_command_cards.gd` after a change to refresh the HUD render, portrait and Build cards (docs/HUD_RENDERS.md).

[Turnaround](../../Previews/Chapterhouse/turnaround.png) · [Training clip](../../Previews/Chapterhouse/clip_print.png)
