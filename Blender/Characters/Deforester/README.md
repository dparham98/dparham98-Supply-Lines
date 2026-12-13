# Deforester

Open [Deforester.blend](Deforester.blend) in Blender 4.5.3 or later. This is the editable art master for the new design. The game uses its full-detail export as Infantry. [Two Lakes](previews/TwoLakes.png) · [HUD reel](previews/HUD.mp4) · [Loaded walk](previews/Carry.png) · [Oil effect](previews/Oil.png)

[Full figure](previews/Deforester.png) · [Face](previews/Portrait.png) · [Rear](previews/Rear.png) · [Team colors](previews/Teams.png) · [Action reel](previews/Actions.mp4)

## Play and edit

The file opens on **Rest** with the Deforester armature selected. Pick an action from the Action Editor along the bottom, set the scene end to its last frame and press Space. All clips start on frame 0 at 24 fps. Use F12 to render the current pose. The camera, lights and backdrop are hidden from the modeling viewport.

| Action | End | Performance |
| --- | ---: | --- |
| Rest | 72 | Breathing and a sideways glance |
| Shoot | 14 | Aimed pose with one flash on frame 3 and a recoil beat |
| Rev | 48 | Two throttle pulses with one full circuit of the chain |
| Build | 64 | Crouch, deploy the welding attachment and work two seams on frames 10–25 and 39–53 |
| Hack | 30 | Felling swing with moving teeth |
| Run | 20 | Running in place |
| Carry | 24 | Walking with a loaded back harness |
| CarryIdle | 72 | Braced breathing while stationary |
| Die | 100 | Fall and settle with timed oil and electrical effects |

Turn on viewport overlays and use Pose Mode to edit the skeleton. The **Body**, **Arms**, **Legs**, **Coat** and **Equipment** bone collections hold the main controls. Reveal **Effects** and **Chain** for flash, arc and individual link keys. The feet use baked IK, so the joints have ordinary editable transform curves. The face has a fixed expression. The skin and iris textures are packed. See the [anatomical source and texture notes](build/portrait_data/README.md).

The material `team_color` is shared by the helmet stripe, shoulder plates, arm markings and back panel. Change its Principled BSDF Base Color to recolor all six meshes. The optic and its small red light are independent. The team comparison uses Blender studio lighting, the Two Lakes 50° camera pitch and simulated 1080p zoom levels.

## Game build

The ground pivot sits between the feet. The character faces −Y, Z up. The 55 editable meshes become a single skinned body with 306,432 triangles after render modifiers. The two surfaces are the baked body and the team's paint. The game's three optional cargo props attach to the chest. The impact and oil effects only spawn on demand. Keep the Godot animation optimizer and geometry compression off for this asset. Optimizing the animation removes the brief flash, and compression would round the UV2 finish data. Godot generates its simpler versions (LOD) on import, for every Model detail level below Ultra.

From the repository root, run these commands against the saved file. The exporter works in memory and does not save over the master. It bakes face-corner color and material properties into the GLB. The shader reads UV2 for roughness, metal, texture selection and emission. If the facial maps change, copy windburn.png and iris.png to assets/models/units/deforester_face.png and deforester_eye.png respectively.

```powershell
$unit = 'Blender/Characters/Deforester'
$b = 'C:/Program Files/Blender Foundation/Blender 4.5/blender.exe'
foreach ($job in 'export_game','oil','hud') {
    & $b -b --factory-startup "$unit/Deforester.blend" --python-exit-code 1 -P "$unit/build/$job.py"
    if ($LASTEXITCODE) { throw $job }
}
& "$unit/build/pack_hud.ps1"
```

The HUD renderer uses the playable hydro dam and a separate stand of spruce. It poses the eyelids and jaw for closeups. `build/mouth.py` adds the dental arches and tongue during portrait rendering. The upper teeth follow the head while the lower teeth and tongue move with the jaw. The tongue tip has a separate lift. These parts stay out of the battlefield mesh. To revise speech after a full HUD render, append `-- talking-only` to the Blender invocation for `hud.py`, then rerun `pack_hud.ps1`. The packer checks identical start and end frames across all three loops. Godot imports the sheets through the existing Infantry portrait resource.

## Check and reproduce

Run in PowerShell from the Supply Lines checkout. The checks reopen the saved file and verify weights, textures, clip ranges, loop seams, effect timing, chain motion, ground clearance and trouser intersections with the coat. The preview scripts use Blender, FFmpeg and Windows system fonts.

```powershell
$unit = 'Blender/Characters/Deforester'
$b = 'C:/Program Files/Blender Foundation/Blender 4.5/blender.exe'
$frames = Join-Path $env:TEMP 'DeforesterReview'
& $b -b --factory-startup "$unit/Deforester.blend" --python-exit-code 1 -P "$unit/build/check.py"
& $b -b --factory-startup "$unit/Deforester.blend" -P "$unit/build/render.py" -- final
& $b -b --factory-startup "$unit/Deforester.blend" -P "$unit/build/render.py" -- teams $frames
& "$unit/build/teams.ps1" -Frames $frames
& $b -b --factory-startup "$unit/Deforester.blend" -P "$unit/build/render.py" -- clips $frames
& "$unit/build/reel.ps1" -Frames $frames
```

To regenerate the master from the modeling scripts, run the command below separately. It overwrites hand edits in Deforester.blend.

```powershell
& $b -b --factory-startup --python-exit-code 1 -P "$unit/build/build_deforester.py"
```
