# Unit portraits

Asked for on 2026-11-18, starting with the Infantry.

- **Where:** the selected unit's or building's portrait fills the framed panel left of the command card (`Ornament`). With several units selected, it shows the unit whose card and stats are shown. Anything with no portrait keeps the emblem.
- **Files:** a portrait is `assets/ui/portraits/<id>.png`; `update_portrait` in `skirmish_hud.gd` finds it by the id from `icon_name`.
- **The frame** is 172 × 204 interface units in every window (`Ornament/Portrait` `custom_maximum_size`, docs/HUD_SCALING.md). It never grows with the panel, whatever is selected or open (`HUD_PERFORMANCE.md`). Until 2026-11-30 its width grew with the window: 172 at 1280 wide, 332 at 1440.
- **Renders:** most portraits are renders of the models (`HUD_RENDERS.md`), shown whole and centred.
- **The Deforester and Derailer** have portraits composed for the frame. The 720 × 408 [Infantry portrait](../assets/ui/portraits/infantry.png) shows the playable cyborg in its Rest pose. The [Derailer portrait](../assets/ui/portraits/motorcycle.png) shows the helmeted rider in the riding pose. Both keep the full head in the central 172 × 204 region, which is what the frame shows. The HUD selects these through `COMPOSED_PORTRAITS`. Ordinary card regeneration preserves them.
  - The [full-resolution render](../assets/ui/portraits/source/infantry_model.png) and the [original concept painting](../assets/ui/portraits/source/infantry_source.png) are kept in the source folder, which Godot does not import (`.gdignore`).
  - Rebuild it from the playable GLB from the project root with Blender 4.5:

```text
blender -b --factory-startup -P Blender/Characters/Infantry/Astra_Cyborg/source/render_hud_portrait.py
blender -b --factory-startup -P Blender/Characters/Infantry/Astra_Cyborg/source/render_hud_portrait.py -- --unit motorcycle
```

The Grail Sentinel uses an 860 × 1000 transparent bust. The HUD fits the entire portrait into the panel at every width so the raised cup, shield and halo stay in view. Render it again from the anticipation pose in its Mist animation with Blender:

```text
blender -b Blender/Characters/GrailSentinel/GrailSentinel.blend -P Blender/Characters/GrailSentinel/render_sentinel.py -- portrait assets/ui/portraits/grail_sentinel.png
```

The Round Table Marine and Questing Marine also use 860 × 1000 transparent Blender studio busts (`assets/ui/portraits/round_table_marine.png` and `assets/ui/portraits/questing_marine.png`), exported alongside their GLBs:

```text
blender -b Blender/Characters/RoundTableMarine/RoundTableMarine.blend -P Blender/Characters/RoundTableMarine/export_round_table_marine.py
blender -b Blender/Characters/QuestingMarine/QuestingMarine.blend -P Blender/Characters/QuestingMarine/export_questing_marine.py
```

## The Deforester's animated portrait

Asked for on 2026-12-01: the Deforester's portrait cycles through three clips, spending most of its time on idle.

- **Clips:** idle, revving (the chainsaw comes up into the bottom of the frame and goes back down) and talking, each 30 frames at 10 fps (3 s), laid out six across in one 2160 × 2135 sheet per clip in `assets/ui/portraits/clips`. The sheets import VRAM-compressed with mipmaps (about 6 MB each).
- **Remade on 2026-12-03** from 720 × 1280 videos in `assets/ui/portraits/source/clips/infantry` (made from `source/clips/infantry_anchor.png`), packed with `scripts/tools/pack_portrait_clips.py` as below. Every clip now starts and ends on the idle pose. The first clips, from the GIFs still kept in `source/clips`, ended revving with the saw raised.
- **Resource:** `assets/ui/portraits/infantry_clips.tres` (`PortraitClips`, `scripts/ui/portrait_clips.gd`) names the sheets and the timing. Idle runs 3 to 5 times, then revving or talking plays once, never the same one twice running, then idle again. Idle takes about 80% of the time. Each switch fades over 0.1 s, as the clips meet on the same pose (0.2 s for the first clips).
- **Player:** `Ornament/Portrait/Clip` (`scripts/ui/portrait_clip_player.gd`) draws the clip over the still portrait, covering the frame. `update_portrait` gives it `<id>_clips.tres` where one exists, so another unit gets one by adding that file. It keeps playing when another Deforester is shown, and stops while hidden.
- **Rebuild the sheets and resource** (this reproduces the files byte for byte; `--crop-y-frac 0.031` starts the crop 40 px down the video):

```text
python scripts/tools/pack_portrait_clips.py --id infantry --idle assets/ui/portraits/source/clips/infantry/infantry_idle.mp4 --special revving=assets/ui/portraits/source/clips/infantry/infantry_revving.mp4 --special talking=assets/ui/portraits/source/clips/infantry/infantry_talking.mp4 --crop-y-frac 0.031
```

`tests/portrait_clips_test.gd` checks that a selected Deforester, Round Table Marine or Azure Dragon plays its clips over the frame. Over ten simulated minutes it checks that idle takes 70–90% of the time, that both other clips play with a fade at every switch and idle between them, and that a Derailer or a Depot shows none.

## The Round Table Marine's animated portrait

- **Clips:** `idle`, `talking`, and `rifle` (hefting and checking the rifle), each 30 frames at 10 fps (3 s) on a `9:16` Two Lakes & Keep backdrop (`assets/ui/portraits/source/clips/round_table_marine/anchor.png`), generated with identical first and last frames so loops and transitions match seamlessly (`blend_seconds = 0.1`).
- **Resource:** `assets/ui/portraits/round_table_marine_clips.tres` references `round_table_marine_idle.webp`, `round_table_marine_talking.webp`, and `round_table_marine_rifle.webp` in `assets/ui/portraits/clips` (2160 × 2135 VRAM-compressed sheets of 360 × 427 frames).
- **Pack new unit clips** from MP4/GIF loops with `scripts/tools/pack_portrait_clips.py`:

```text
python scripts/tools/pack_portrait_clips.py --id round_table_marine --idle assets/ui/portraits/source/clips/round_table_marine/round_table_marine_idle.mp4 --special talking=assets/ui/portraits/source/clips/round_table_marine/round_table_marine_talking.mp4 --special rifle=assets/ui/portraits/source/clips/round_table_marine/round_table_marine_rifle.mp4 --crop-y-frac 0.16 --blend 0.1
```

## The Azure Dragon's animated portrait

Added on 2026-12-03, made the same way as the Marine's.

- **Clips:** `idle`, `roar` (the jaws open on a fire glow) and `wings` (the wings spread), each 30 frames at 10 fps (3 s), the rider on the Dragon against a mountain and pine backdrop (`assets/ui/portraits/source/clips/azure_dragon/anchor.png`). Each starts and ends on the same frame (`blend_seconds = 0.1`).
- **Resource:** `assets/ui/portraits/azure_dragon_clips.tres` names `azure_dragon_idle.webp`, `azure_dragon_roar.webp` and `azure_dragon_wings.webp` in `assets/ui/portraits/clips` (2160 × 2135 VRAM-compressed sheets of 360 × 427 frames). The Dragon's portrait id is `azure_dragon`, so the HUD finds it by name.
- **Rebuild** (byte for byte):

```text
python scripts/tools/pack_portrait_clips.py --id azure_dragon --idle assets/ui/portraits/source/clips/azure_dragon/azure_dragon_idle.mp4 --special roar=assets/ui/portraits/source/clips/azure_dragon/azure_dragon_roar.mp4 --special wings=assets/ui/portraits/source/clips/azure_dragon/azure_dragon_wings.mp4 --crop-y-frac 0.16
```

`tests/unit_portraits_test.gd` checks that a selected Deforester's portrait covers the frame with its whole helmet at narrow and wide windows, that a Depot's render shows whole and centred, and that nothing selected shows none.
