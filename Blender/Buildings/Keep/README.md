# Arthurian Keep

The [editable Keep](Keep.blend) is the headquarters for the Knights settlement. Founding one costs 50 Wood and 50 Iron. It is an Art Deco bastion in travertine and brushed gold. Light flutes line the four fluted corner towers, the gatehouse and the roof. A winged-sword emblem sits over the armoured gatehouse. A stepped cobalt-enamel roof rises to a glazed observatory cupola, and the cupola carries the balloon dock and its four mooring clamps. In the game the light flutes glow in the owner's team colour. The cobalt-enamel roof stays the same for every side.

The gatehouse faces Blender −Y and Godot +Z. It serves the Forester Maidens and Warhounds trained inside. The supply crates stand at the receiving bay on the side.

| Animation | Visible action |
| --- | --- |
| Idle | The Keep stands ready with the gate closed. |
| Build | The structure assembles from the plinth up, with scaffolds around it. |
| Train | The gate lifts for the departing unit and closes behind it. |
| LaunchBalloon | The clamps release and reset around the rooftop dock. |
| Die | The structure collapses with a separate, synchronized Death effect (`keep_death_fx`). Since Gemini's update of 2026-12-13 that effect follows the Depot's pattern: a blast star (`Flash_Cupola`), flying sparks, masonry, girders, roof and glass shards and rubble, with no mesh fire or smoke. The fire, smoke, embers and scorch come from the game's volumetric shaders (`scripts/components/depot_destruction_vfx.gd`, preset `keep`): the fireball bursts from the cupola top and the flames burn on the roof of the wreck, since the walls stand until it sinks. |

### Source and export

The model is built by `build/photorealistic/build_photorealistic_keep.py`. Run its `build_all()` inside Blender 4.5, then save Keep.blend (compressed). Gemini's update of 2026-12-13 was rebuilt this way after restoring two fixes its copy of `animate_photorealistic_keep.py` had lost: the scaffolds wait at ground level outside Build, and the gate lifts 1.85 m so a Forester clears it. It builds the `keep` and `keep_death_fx` collections and all five clips.

Run these commands from this folder. The first writes the game exports into the project's asset folders. The export thins the model for the game camera, from about 205,000 triangles to about 37,000 (its death effect goes from 10,800 to 7,500). It exports the light flutes' material (`Amber_Light_Flute` in the .blend) as `team_color_glow` and bakes the painterly textures. Pass `--full-detail` to skip the thinning.

```text
blender -b Keep.blend --python-exit-code 1 -P build/export_keep.py -- --to-assets
blender -b Keep.blend --python-exit-code 1 -P build/export_keep.py
blender -b --factory-startup --python-exit-code 1 -P build/check_keep.py
```

The second and third commands check a fresh export in `export/`: the clips, footprint, gate, clamps, build and collapse. To render the studio views and clip sheets, run `blender -b Keep.blend -P build/render_review.py`.

[Design reference](../../References/ArthurianCivilian/Keep_ArtDeco_concept.png) · [Turnaround](../../Previews/Keep/turnaround.png) · [Concept comparison](../../Previews/Keep/concept_comparison.png)
