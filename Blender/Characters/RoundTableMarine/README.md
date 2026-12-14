# Round Table Marine

Open [RoundTableMarine.blend](RoundTableMarine.blend) in Blender 4.5. Press F12 for the lakeside portrait. The skin, iris and Two Lakes background are packed. The Keep in the backdrop comes from the game's building model. The mountain, trees and lake are a portrait set in Blender. The photos used for sculpting are not stored in the file.

[Front and back](previews/Turnaround.png) · [Front](previews/Harness.png) · [Back](previews/Reverse.png) · [Portrait](previews/Portrait.png) · [Face](previews/Performance.png) · [Front face](previews/FrontFace.png) · [Three-quarter view](previews/ThreeQuarter.png) · [Profile](previews/Profile.png) · [Inspection](previews/Portrait_Inspect.png) · [Portrait reel](previews/Portraits.mp4) · [Previously installed HUD](previews/HUD.png)

This design pass is staged in Blender. The preview reel shows the new sculpt and harness. HUD.png records the prior installed game art. The gameplay GLB and portrait sheets are separate outputs.

The fitted sabatons, tabard, hip plates and gauntlets use the existing limb bones. The Armor object's Fitted replacements modifier hides superseded trim, footwear and tabard geometry. Its original geometry remains editable. The Forging vector attribute stores rest positions for the surface finish so the grain travels with the plates.

## Posing and dialogue

Select Marine_Rig, enable viewport overlays and enter Pose Mode. Isolate the Expression bone collection for the face. The rig has 58 bones, including 18 facial controls. Change takes in the Dope Sheet's Action Editor at 24 fps. The lids follow downward gaze slightly. No clip contains a blink.

| Action | Frames | Performance |
| --- | --- | --- |
| Rest | 0–72 | Breathing and a glance |
| Portrait_Command | 0–72 | Silent line timed to “By my oath, my lord” |
| Portrait_Inspect | 0–72 | Glance down, lift the prop, inspect and return |
| Portrait_Listen | 0–48 | Eyes lead a head turn |
| Portrait_Nod | 0–36 | Brief smile and nod |
| Run | 0–20 | Original running action |
| Shoot | 0–10 | Original action |

To retime the line, start with the jaw rotation. Translate lip, lip.lower and smile.L/R for upper lip, lower lip and corner shapes. The lips come together on the B and M markers. The lower lip inherits the jaw pose. Rotate the tongue from base to tip, with small translations for contact on TH, L and D. Pose markers are in Portrait_Command. The teeth and gums have rigid upper and lower groups. Only the lower arch follows the jaw. The paired eyes rotate independently. The brows, lids and cheeks use translations.

For background on these techniques, see [Autodesk's guide to teeth and gums](https://download.autodesk.com/global/docs/softimage2014/en_us/userguide/files/face_modeling_ModelingtheTeethandGums.htm), [Animation Mentor's dialogue walkthrough](https://www.animationmentor.com/blog/tutorial-how-to-animate-believable-lip-sync-for-dialogue-scenes/) and [Reallusion's viseme controls](https://manual.reallusion.com/Character-Creator-5/Content/ENU/5.0/06-Facial-Profile-Editor/Setting-Lipsync-Movement-Data.htm).

## Rendering and packaging

Run from the repository root with Blender 4.5, Python 3 and FFmpeg on the path. Use a fresh frame directory for each revision. The render script skips existing frames to support resuming an interrupted render.

~~~powershell
$unit = 'Blender/Characters/RoundTableMarine'
$frames = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
blender -b "$unit/RoundTableMarine.blend" --python-exit-code 1 -P "$unit/build/review.py" -- check
blender -b "$unit/RoundTableMarine.blend" --python-exit-code 1 -P "$unit/build/review.py" -- motion "$frames" still
blender -b "$unit/RoundTableMarine.blend" --python-exit-code 1 -P "$unit/build/studio.py" -- studio large face front back angles "$unit/previews"
blender -b "$unit/RoundTableMarine.blend" --python-exit-code 1 -P "$unit/build/studio.py" -- studio large proof "$unit/previews"
python "$unit/build/pack.py" "$frames" --preview
~~~

The first three actions share their neutral start and end. The source videos and review reel use frames 0–71. The --preview option updates only the reel. Omitting it also updates the [HUD clip assets](../../../docs/UNIT_PORTRAITS.md) at 10 fps as well as the matching still. The world model GLB is exported separately.

## Face and hair

The current head has a finer, straight bridge, smaller lips, a fair clean-shaven complexion and a swept-back dark blond crop with tapered sideburns. The visible hair is in 03 • Alden, apart from the short nape locks built into the original Sallet mesh. Those locks use the same hair palette. The scalp is fitted to the helmet in bind space.

For a face-only rebuild, edit alden.py, groom.py and complexion.py. Run complexion.py from Blender's factory startup if changing the skin texture. Run portrait.py on the working file with `-- likeness` to test the sculpt, eyes and groom in memory with the existing animation keys, dental meshes and camera setup. Adding `save` overwrites the working file. The plain `-- save` mode also replaces the portrait performances and lighting.

## Construction history

The saved file is the preferred starting point for manual edits. To recreate the current design from its parameters, run build/refine.py in background Blender on the working blend. By default that rebuild stays in memory. Passing -- save overwrites the working file. It regenerates the contents of the Pendragon, Harness, Sallet and Alden collections apart from the three original meshes, then rebuilds the five portrait actions and portrait lighting. Keep manual changes separate before running a rebuild. The scripts in build are also available for rebuilding. Running lakes.py from factory startup renders Lakes.png. Running portrait.py on the current rig with -- save reconstructs the face, portrait lighting and actions, replacing edits to those parts. The procedural inputs should be edited first if you use this route.

The working blend is directly editable. The construction scripts document the upgrade from the original Marine at commit c5808ab10ca0111e1bfafab2c6c65b136c376995 (source blend Git blob 89289bc655beb7c73b2cf9676a01c481a50c974d). Only use build/build.py on that original input. Passing -- save replaces the working blend, including any later manual edits. The earlier upgrade_round_table_marine.py belongs to the previous model.

The included head_cage.npz comes from the project's Deforester anatomical source. It contains the head and upper neck from Dan Ulrich's *Body Male – Realistic* in Blender Studio's [Human Base Meshes v1.4.1](https://mirror.blender.org/demo/asset-bundles/human-base-meshes/human-base-meshes-bundle-v1.4.1.zip), [CC0](https://creativecommons.org/publicdomain/zero/1.0/). The Marine has his own sculpt, expression weights, clean-shaven skin and hazel iris. The UV rasterizer in build/complexion.py derives from the project's Deforester paint utility. Running complexion.py in background Blender regenerates Alden.png and Slate.png beside it. The packed images in the working file are independent of those copies.
