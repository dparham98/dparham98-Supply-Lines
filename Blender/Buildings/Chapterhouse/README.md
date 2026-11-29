# Arthurian Chapterhouse

[Chapterhouse.blend](Chapterhouse.blend) is the Knights' Chapterhouse, now shown as the Academy. It trains Round Table Marines, Grail Sentinels and Questing Marines. It was built from the owner's Arthurian-Academy outputs on 2026-11-29 and replaced the Marine armory yard of that morning, which had itself replaced PR #143's fortified chapel-barracks. The file, the collection, the exports and the game scenes keep the `chapterhouse` name.

An open teaching hall stands at the back of the 6 x 6 m plot. Its pocket doors open onto a paved parade court. Inside, a tactical instruction table stands against the rear briefing wall. A cantilevered glass command gallery runs across the front, with "ACADEMY" lettered on its brow. Above it, a blade canopy shelters the entry. The roof has a team-colored enamel field with a gilded dragon in flight. Behind the dragon, a sweep of north-light studio windows rises toward the back. Two low glazed wings flank the court: a simulation wing to the west and a taller tactics wing to the east. Each has folded sunshades and team-colored stripes. Observation classrooms line the rear facade. In the court, a sword stand on the east side and two kite shields on the west frame inlaid rank marks. The door panels, roof field, wing stripes and shields take the owner's team color.

The gate faces Blender −Y and Godot +Z, toward the RTS camera, so `scenes/models/chapterhouse_model.tscn` uses the model unturned. The plinth fills 5.76 x 5.74 m of the 6 x 6 footprint and stands on the ground at 0. The dragon's wingtips reach 3.92 m.

| Clip | Length | Action |
| --- | --- | --- |
| Idle | 4 s, looping | The entry lamps pulse; the rest stands still. |
| Build | 4.17 s | Scrubbed by construction progress. The plinth rises first, then the hall, wings, studio and classrooms, and then the doors. The gallery and canopy settle on next, then the court's arms. The dragon and the lettering come last. |
| Print | 3 s | The pocket doors slide apart into the side bays. They are fully open from 1.75 s to 2.17 s, so they are open at 1.85 s, when the trained unit steps out (`print_spawn_seconds`). They are closed again by 3 s. |
| Die | 2.67 s | The parts slip apart, and the roof pieces tip and slump. Then the whole building sinks below grade. The separate `chapterhouse_death_fx` collection plays its `Death` clip (`Flash_Spire`) alongside. |

The 14 objects are `plinth`, `Teaching_hall`, `Command_gallery`, `Sky_canopy`, `Northlight_studio`, `portal_door_L` and `portal_door_R`, `Entry_lamps`, `West_simulation_wing`, `East_tactics_wing`, `Rear_learning_gallery`, `Academy_fascia_lettering`, `Roof_Dragon_in_Flight` and `Court_Formation_Marks_and_Honors`. All are top-level in the `chapterhouse` collection; there is no root empty. `scripts/components/production_rig.gd` plays the four clips through `Rig/AnimationPlayer` and needs no node names. The armory yard's `chapterhouse_root` hierarchy is gone.

### Source and export

Run these commands from this folder with Blender 4.5. The first command rebuilds everything. It builds the model, animates it, saves `Chapterhouse.blend` and writes [chapterhouse.glb](export/chapterhouse.glb) here. It also imports the shared [chapterhouse_death_fx.glb](export/chapterhouse_death_fx.glb) into an excluded `chapterhouse_death_fx` collection. `build_chapterhouse.py` draws the dragon and the court's arms from `academy_herald.py`; add `-- --bare` to leave them out. The second command re-exports from the saved file and copies the export into `assets/models/buildings/chapterhouse.glb`.

```text
blender -b --factory-startup --python-exit-code 1 -P build/build_chapterhouse.py
blender -b Chapterhouse.blend --python-exit-code 1 -P build/export_chapterhouse.py -- --to-assets
```

`animate_chapterhouse.py` rebakes the clips on the saved file on its own (`blender -b Chapterhouse.blend -P build/animate_chapterhouse.py`). The death effect is unchanged since PR #143, and the Academy scripts do not export it. `assets/models/effects/chapterhouse_death_fx.glb` is the same file as the copy here. `blender -b Chapterhouse.blend -P build/render_review.py` renders the turnaround and clip sheets into `Blender/Previews/Chapterhouse`. Re-run `scripts/tools/render_hud_images.gd -- chapterhouse` after a change to refresh the HUD render, portrait and Build card (docs/HUD_RENDERS.md).

[Turnaround](../../Previews/Chapterhouse/turnaround.png) · [Training clip](../../Previews/Chapterhouse/clip_print.png)
