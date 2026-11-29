# Arthurian Chapterhouse

[Chapterhouse.blend](Chapterhouse.blend) is the Knights' Marine armory yard. It trains Round Table Marines, Grail Sentinels and Questing Marines. An armored guardroom with a viewing gallery stands at the back of the 6 x 6 m plot. Its double doors open onto a sandstone training forecourt. The forecourt holds an upright sword stand with two kite shields on the left and two marine rifle cradles on the right. The enamel roof carries two dragon charges, and a dragon crest hangs over the gate. A faceted range-control booth with a shuttered ready signal sits on the ridge. Squad standards, roof fields and shields take the owner's team color. It replaced PR #143's fortified chapel-barracks on 2026-11-29.

The gate faces Blender −Y and Godot +Z, toward the RTS camera, so `scenes/models/chapterhouse_model.tscn` uses the model unturned. The plinth fills 5.7 x 5.73 m of the 6 x 6 footprint, and the booth reaches 4.61 m.

| Clip | Length | Action |
| --- | --- | --- |
| Idle | 4 s, looping | The standards sway, and the ready signal and the hearth glow behind the gate pulse. |
| Build | 4.17 s | Scrubbed by construction progress. The forecourt, guardroom, arms and gate rise first. The doors and hearth glow appear, the roof settles on, and then the signal and standards appear. |
| Print | 3 s | The doors swing outward. They are open at 1.85 s, when the trained unit steps out (`print_spawn_seconds`), and closed again by 3 s. |
| Die | 2.67 s | The building breaks up and sinks below grade. The separate `chapterhouse_death_fx` collection plays its `Death` clip (`Flash_Spire`) alongside. |

The node names (`plinth`, `nave_walls`, `armory_rack`, `portal_frame` with `portal_door_L/R` and `portal_hearth_glow`, `roof` with `belfry_beacon`, `banner_front_L/R`) and the four clips are the ones `scripts/components/production_rig.gd` plays.

### Source and export

Run these commands from this folder with Blender 4.5. The first two rebuild the editable model. `build_chapterhouse.py` draws its parts from the `chapter_*.py` modules beside it. The third command writes the game exports into the project's asset folders.

```text
blender -b --factory-startup --python-exit-code 1 -P build/build_chapterhouse.py
blender -b Chapterhouse.blend --python-exit-code 1 -P build/animate_chapterhouse.py
blender -b Chapterhouse.blend --python-exit-code 1 -P build/export_chapterhouse.py -- --to-assets
```

Without `-- --to-assets` the exporter writes [chapterhouse.glb](export/chapterhouse.glb) and [chapterhouse_death_fx.glb](export/chapterhouse_death_fx.glb) here and checks them by reimporting. `blender -b Chapterhouse.blend -P build/render_review.py` renders the turnaround and clip sheets into `Blender/Previews/Chapterhouse`. `blender -b -P build/render_architecture.py -- <glb> <folder> front,training,rts` renders studio plates from an exported GLB (the other shots are `reverse`, `east`, `armory` and `heraldry`; add `--draft` for a quick pass). Re-run `scripts/tools/render_hud_images.gd -- chapterhouse` after a change to refresh the HUD render, portrait and Build card (docs/HUD_RENDERS.md).

[Turnaround](../../Previews/Chapterhouse/turnaround.png) · [Training clip](../../Previews/Chapterhouse/clip_print.png)
