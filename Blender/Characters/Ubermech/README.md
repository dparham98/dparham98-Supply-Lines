# Ubermech

The Cyborg faction’s giant walker stands 5.16 m tall including its aerials. The shoulder cog, flanged field helmet, red optic, armored coat and mismatched forearms follow the [concept](source/concept.png). Shoulder, forearm and leg stripes take the owning side’s paint. The optic, reactor lights, emitter and six pod caps retain their red finish.

## In the game

Train the Ubermech at a Tank Factory or open the Ubermech exercise map. The [actor](../../../scenes/gameplay/ubermech.tscn) uses the saved [model scene](../../../scenes/models/ubermech_model.tscn). Movement drives the walk speed. See the [unit resource](../../../assets/units/ubermech.tres) for current balance values.

[Both weapons in Two Lakes](preview/two_lakes.png) · [Combat and walking reel](preview/ubermech_motion.mp4) · [Front](preview/ubermech.png) · [Back](preview/rear.png) · [Face](preview/portrait.png)

## Edit the model

Open [Ubermech.blend](source/Ubermech.blend) in Blender 4.5. The 929 editable parts are attached to **Ubermech Rig**, including the folded collar, sliding emitter band and six pod caps. The armor retains its editable chamfers and the surface maps are packed. Frame 0 is the neutral pose. Solo a track in the NLA Editor to inspect its animation at 30 fps.

| Track | Action |
| --- | --- |
| Rest | A two-second idle loop |
| Walk | A 36-frame stride at 3.10 m/s |
| Shoot | The mech lifts and braces the emitter. The laser leaves the recessed lens on Blender frame 13, followed by recoil and recovery over a 1.2-second clip. |
| PodVolley | High-angle siege barrage over a two-second clip: the walker stamps its left foot forward (`0.26 m`) into a heavy hydraulic crouch (`-0.26 m` pelvis drop), swings the right laser arm back as a counterweight, elevates the 6-tube pod to `+25°`, and releases ports 01, 04, 05, 02, 03 and 06 on Blender frames 13, 18, 23, 28, 33 and 38 with sequential recoil buildup, per-tube launch flashes (`ubermech_pod_launch_fx.tscn`), curved Bezier arcing rockets with continuous smoke contrails (`ubermech_pod_round.gd`), and staggered impact blasts (`ubermech_pod_impact.tscn`). Each chamber reloads and the walker steps smoothly back to rest before the clip ends. |

The [game GLB](../../../assets/models/units/ubermech.glb) combines the armor into one skinned mesh with 31 joints and 15 material surfaces. Its highest-detail mesh has 89,660 triangles. The Godot wrapper turns the glTF into the project’s −Z travel direction.

The [surface generator](source/patina.py) makes two albedo maps, a shared normal map and a shared metallic/roughness map for the nickel mask and blued steel. It uses a fixed seed. Mapped wear follows the fasteners and lens. If their locations change, update the matching coordinates in `maps()` before rebuilding.

From the character folder, run these commands to publish saved Blender edits and regenerate the studio views.

```text
blender -b source/Ubermech.blend -P source/build.py -- --publish-open
blender -b --factory-startup -P source/studio.py -- --views ubermech portrait rear
```

To reconstruct the editable Blender file and game mesh from the modeling scripts, use `blender -b --factory-startup -P source/build.py`.

## HUD performance

[Full-resolution mask](preview/Mask.png) · [Watch the three loops](preview/HUD.mp4) · [Two Lakes HUD](preview/UberHUD.png)

The game model and portrait share the same armored mask. `source/head.py` builds the cast cheeks, jaw, voice grille, ocular shutter and optic. The game keeps these pieces on the Head joint. Only the pre-rendered HUD moves the face independently. Keep the Mandible, Vocoder, Shutter, Gaze and Optic part prefixes when editing.

The [HUD renderer](source/hud.py) samples Rest and adds the facial and head motion in memory. Idle shifts the gaze and blinks. Talking pivots the lower assembly as the voice grille brightens. Scan turns the head and contracts the luminous aperture. The industrial yard is a portrait set. Each silent loop runs for three seconds at 10 fps with the same neutral image at both ends.

[Portrait lighting](source/photo.py) uses the CC0 City environment shipped with Blender 4.5 (Portland Landing Pad by Greg Zaal, Poly Haven). Its HDR reflections, transparent lens covers and glare are part of the rendered HUD. The battlefield model uses the opaque lens assembly and the packed material maps. Portrait renders do not save over the master.

From the repository root, after saving the Blender master, run

```powershell
$source = 'Blender/Characters/Ubermech/source'
blender -b --factory-startup "$source/Ubermech.blend" --python-exit-code 1 -P "$source/hud.py"
& "$source/pack_hud.ps1"
```

Blender renders 1080 × 1281 PNG frames into `.godot/ubermech_master`. Append `-- test` to the Blender command for four quick 360 × 427 samples in `.godot/ubermech_test`. The packer requires the full set. It verifies the endpoints, scales the still and each in-game frame to 360 × 427, and saves three lossless WebP sheets. The preview reel preserves the full resolution with a padding row for video encoding. The HUD loads [ubermech_clips.tres](../../../assets/ui/portraits/ubermech_clips.tres) on selection. Ordinary card renders preserve the composed portrait.

## Verify in Godot

After import, run the current checks with a headless Godot executable from the repository root.

```powershell
foreach ($test in 'portrait_clips_test','unit_portraits_test','ubermech_exercise_test','ubermech_pod_volley_test','team_paint_test') {
    godot --headless --script "tests/$test.gd"
    if ($LASTEXITCODE) { throw $test }
}
```

The earlier [standalone check](validation/check_ubermech.gd) and [recorded measurements](validation/game_checks.json) refer to an older unit balance and Two Lakes starting roster. The script expects a fixed EnemyUbermech node and a 120 HP unit.
