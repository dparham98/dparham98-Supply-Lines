# Deforester model and animation

The Cyborg faction's Infantry uses the [Deforester art master](../Blender/Characters/Deforester/README.md). The original Infantry unit identifier, training queue and save references stay in place. The [Astra Cyborg](../Blender/Characters/Infantry/Astra_Cyborg/README.md) is the earlier design.

## Character

`scenes/models/infantry_model.tscn` wraps `assets/models/units/infantry.glb`. The exported body is one skinned mesh with 306,432 triangles. Its first surface uses `assets/shaders/deforester.gdshader` for the baked finishes, face and eye textures, optic glow and animated effects. The second takes team paint. Keep geometry compression and animation optimization disabled for this import. Compression would round UV2, which selects each part's finish. The short flash relies on the original animation keys. Mesh LOD generation is on (2026-12-13): Godot draws a simpler version of the body once it would change the picture by less than a pixel ([SETTINGS.md](SETTINGS.md#model-detail-tried-and-removed)). At game zoom the simpler versions keep the team paint, trim and greatcoat; only the smallest gold specks go.

`scripts/components/deforester.gd` extends the shared character animator. The unit reports movement, work and load state. Unloaded units play Rest or Run. Carry and CarryIdle support [wood, iron and coal](INFANTRY_LOAD.md) with interchangeable props. Gathering and felling use Hack. Construction and repairs use Build. The faction preview also uses Rev. The [HUD](UNIT_PORTRAITS.md) plays separate rendered clips with a shared neutral pose.

## Combat and death

Infantry assigns an `instant_impact` scene. Shoot plays once and the target takes damage on the firing tick. A visible target gets an impact effect on its surface. Replays use the same presentation. Other units keep their existing projectile behavior.

The unit leaves gameplay immediately on death. Its detached visual plays Die over 100 frame intervals at 24 fps. The paired `scenes/models/infantry_death_fx.tscn` adds oil spray, spreading slick and sparks. Regenerate both exports together if the fall changes.

## Checks

Run `tests/infantry_model_test.gd`, `tests/infantry_load_test.gd`, `tests/cyborg_death_test.gd`, `tests/team_paint_test.gd` and `tests/portrait_clips_test.gd` headlessly. Run `tests/infantry_model_runtime_check.gd` with a renderer for pose and picking checks. Review frame time with large armies on target hardware before merging.
