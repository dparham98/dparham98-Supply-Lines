# Azure Dragon Neck-Base Rider & Scale Rework — Handoff for Claude

Branch: `art/azure-dragon-neck-saddle` (off `main` `5770b50`).

## What Changed

To make the mounted knight sit heroically and naturally on the winged dragon rather than perched awkwardly over the folded wings on the hindquarters:

1. **Scaled up the dragon chassis (`DRAGON_SCALE = 1.32`):**
   - Total `Rest` bounds: **2.60 m wide × ~6.5 m long × 3.56 m tall** (crown horns rise slightly above the `1.93 m` Round Table Marine's crest plume at `3.42 m`).
   - Fits comfortably inside the 3.3 m Dragon Yard pen front and the `3.6 × 3.6 m` `TeamMarker` (`scenes/gameplay/azure_dragon.tscn`), with `Status` at `Y = 4.2`.
   - `build_azure_dragon.py` falls back cleanly from the absent `Blender/Characters/ArthurianMarines/export/round_table_marine.glb` to `assets/models/units/round_table_marine.glb`.
2. **Moved war-saddle and rider forward to the neck base / withers:**
   - Sculpted a narrower neck-base saddle cradle (`SPINE_CONTROLS[4]` at `(0.00, -0.82, 1.80)`) forward of the wing shoulder joints (`wing_arm` rooted at `(±0.24, -0.05, 2.26)`).
   - Relocated `Dragon_War_Saddle_Seat`, `Dragon_Saddle_Skirt`, `Dragon_Girth_Straps`, and `Rider_Mount` to `(0.0, -0.82, 2.20)` parented/bound to **`chest`** instead of `spine.01`.
   - Stopped upper-neck dorsal spines cleanly ahead of the saddle pommel, tightened the chest peytral barding and heater shield to hug the forward brisket, shifted shoulder pauldrons slightly aft behind the stirrup heels, and widened the crown horn V-flare so horns frame the rider without clipping during `FireBreath`.
3. **Reposed the Round Table Marine (`mounted_knight.py`):**
   - Removed the old hindquarter `SADDLE_SHIFT` offset and blocky wooden pedestal (`PLACEMENT = (0.0, -0.82, 1.33)`, `Rider_Upper` at `(0.0, -0.806, 2.405)`).
   - Posed the marine in a forward cavalry crouch with downward-angled thighs hugging the neck-base saddle skirt, vertical shins into brass D-stirrups ahead of the shoulder pauldrons, contoured `Mounted_Knight_Saddle_Tree` bolsters, and shorter `Dragon_Reins` routed clear of neck scales into the rider's palms.
4. **Updated clips & HUD portrait:**
   - `Walk`: updated to `15` frames (`1–16` loop, `3.44 m` stride matching the `5.5 m/s` `run_reference_speed`), zero foot sliding/ground penetration (`[-0.0000, 0.0000] m`).
   - `FireBreath`: scaled `MUZZLE_POS`, preserved `BREATH_LENGTH = 7.50` / `3.3 m` cone width, reduced inhale neck recoil (`-6° / -3° / -7°`) and added rider brace (`-9.5°` inhale) for crown-horn clearance, and tuned blast aim so the `7.50 m` fire cone skims above ground (`Z = +0.236..+2.947 m` at frame 30).
   - Updated `assets/models/units/azure_dragon.glb` and re-rendered `assets/ui/portraits/azure_dragon.png` (`720 × 408` RGB) + all `Blender/Characters/AzureDragon/preview/*.png`.

## Already Verified in Blender

- `build_azure_dragon.py`: `Verified skinning on 119 meshes (25475 vertices), 0 unbound vertices.`
- `export_dragon.py --verify`: `Walk foot ground Z range across loop: [-0.0000, 0.0000] m`, `FireBreath start frame 0 Dragon_Fire_Cone_Outer bbox size: (0.0033, 0.0078, 0.0022)`, `peak frame 29: (3.547, 8.428, 2.711)`, `ALL GLB VERIFICATION CHECKS PASSED!`
- Exported GLB `Azure_Dragon_Rig` child indices for `Dragon_Fire_Cone_Core..Dragon_Fire_Plume_5` remain `19..27`, matching `scenes/models/azure_dragon_model.tscn` (`index="21".."29"` `metadata/not_selectable = true`).
- `assets/models/units/azure_dragon.glb` matches `Blender/Characters/AzureDragon/export/azure_dragon.glb` by SHA-256.

## Remaining Godot Integration Steps (Not Yet Run Here)

Godot CLI was not installed on the authoring environment where the Blender art was reworked. Before merging to `main`:

1. **Re-import the updated GLB and portrait in Godot 4.7.2** so `.godot/` caches and `.import` metadata update if needed (`C:/Dev/Tools/Godot_v4.7.2-stable_win64_console.exe --headless --import` or open in editor).
2. **Refresh the 256×256 selection icon and production command card:**
   ```powershell
   Godot --path . --script res://scripts/tools/render_hud_images.gd -- azure_dragon
   ```
   This updates `assets/ui/renders/azure_dragon.png` and `assets/ui/command_cards/sl_produce_azure_dragon.png` while preserving the Blender-rendered `assets/ui/portraits/azure_dragon.png` (`BLENDER_PORTRAITS` includes `"azure_dragon"`).
3. **Check `scenes/models/azure_dragon_model.tscn` & `scenes/gameplay/azure_dragon.tscn` in-engine:**
   - Confirm `Dragon_Fire_Cone_*` / `Dragon_Fire_Plume_*` `not_selectable` node indices `21..29` and `Breath_Light` work cleanly.
   - Visually check `Status` (`Y = 4.2`), `TeamMarker` (`3.6 × 3.6`), `Walk` speed sync at `5.5 m/s`, `FireBreath` cone reach, and `DragonYard` pen clearance in gameplay.
4. **Run headless regression checks:**
   - Specifically verify `tests/playtest_fixes_nov29_test.gd` (life bar height + `Dragon_Fire_*` non-selectability), `tests/arthurian_faction_test.gd`, `tests/tiered_vision_and_dragon_test.gd`, and full `ci/run_headless_checks.sh`.
