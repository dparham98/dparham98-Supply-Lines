# Forward Railhead model

The **Forward Railhead** (`scenes/gameplay/railhead.tscn`) is the shared `4 × 4 m` trackside train stop used by both the Cyborgs and the Arthurian Knights (`docs/ROUND3_TROOP_TRAINS.md`). It replaces the placeholder BoxMesh scene with a dedicated painterly-textured "Field Freight Halt & Jib-Crane" model that reads cleanly beside Maglev tracks, Depots, and Keeps for either faction.

## Design & Layout

- **Footprint & Orientation:** Fits strictly inside the `4 × 4 m` grid footprint (`X ∈ [-1.95, +1.95]`, `Y ∈ [-1.98, +1.95]` in Blender; `Z = 0` ground base, peak height `4.03 m` at the signal mast finial). Front boarding steps face `-Y` in Blender (`+Z` in Godot, toward the RTS camera).
- **Chamfered Stone & Concrete Plinth (`plinth`):** Stepped octagonal-corner stone base (`0.44 m` high) with dressed stone kerb coping blocks, recessed concrete deck paving slabs, recessed 3-step front boarding stairs, steel tie-down mooring cleats, and an iron drainage grate.
- **Open Freight Shelter (`shelter_frame`, `canopy`):** Back-left riveted dark-steel H-column frame with warm-oak diagonal knee braces, rafters, and purlins supporting a sloped standing-seam corrugated **`team_color`** metal canopy (`team_color` + `team_color_shadow` underside/valleys) framed by riveted iron eaves fascia.
- **Staged Cargo (`cargo_crates`, `cargo_bales`):** Stacked olive-drab and oak slatted timber crates with iron corner straps under the shelter, plus three leather-strapped olive-canvas military freight bales on the front-left apron directly beneath the jib crane hook.
- **Swivelling Jib Crane (`crane_base` → `crane_turret` → `crane_boom` → `crane_hook`):** Bolted iron pedestal and slewing winch gearbox with a trussed jib boom, top steel pulley sheave, hoist cable, and forged cargo hook.
- **Lattice Signal Mast (`signal_mast` → `signal_lantern`, `pennant`):** Tapered 4-leg open-lattice riveted iron tower standing on the right flank, carrying an emissive cyan caged station lantern (`rhd_signal_glass`, echoing Maglev track lamps) and a fluttering swallow-tailed **`team_color`** pennant.

## Clips & In-Game Hooks

Authored at `24 fps` as per-object NLA tracks starting on frame `0` (frame `0` rest pose is the finished halt), played by `scripts/components/generator_rig.gd` on `scenes/models/railhead_model.tscn`:

| Clip | Length | Loop | Behaviour |
| --- | --- | --- | --- |
| `Idle` | `4.0 s` (96 f) | Loop (`loop_mode = 1`) | Pennant flutters gently; lantern and hanging crane hook sway softly in the breeze. |
| `Run` | `4.0 s` (96 f) | Loop (`loop_mode = 1`) | Played by `scripts/rails/railhead.gd` whenever a friendly train is docked (`not trains_here().is_empty()`): the jib crane swivels `26°`, luffs slightly, and hoists its hook up and down while the pennant and lantern stir. |
| `Build` | `4.2 s` (100 f) | Once | Scrubbed `0..1` by `scripts/economy/construction_plan.gd` (`show_construction`): plinth rises → steel shelter frame & signal mast erect → corrugated canopy lowers onto the rafters → jib crane, lantern & pennant mount → crates and canvas bales populate the deck. |
| `Die` | `2.7 s` (64 f) | Once | Detached by `railhead.gd` (`_leave_wreck()`) on destruction: shelter & canopy collapse onto the pad, lattice mast topples outward, crane slumps, cargo scatters, and the wreck sinks `5 m` out of sight before freeing itself. |
| `Death` (`railhead_death_fx`) | `2.7 s` (64 f) | Once | Exported separately to `assets/models/effects/railhead_death_fx.glb` and instanced via `scenes/models/railhead_death_fx.tscn` (`Flash_Railhead`, `fx_fire_0..5`, `fx_smoke_0..7`, `fx_debris_0..11`). |

## Painterly Bake

`export_railhead.py` calls `Blender/lib/painterly_bake.py` (`bake_collection("railhead", "railhead", "cyborg")`) in memory before glTF export, leaving `Railhead.blend` as an editable multi-material source file:

- **Baked material (`railhead_painted_pbr`):** Consolidates 11 opaque stone, concrete, dark steel, trim steel, brass, timber, canvas, and leather materials into one `1024 px` atlas (`uv_fill = 49.4%`) extracted by Godot (`gltf/embedded_image_handling=1`) as:
  - `assets/models/buildings/railhead_painted_albedo.jpg` (~289 KB)
  - `assets/models/buildings/railhead_painted_orm.png` (~165 KB, half-res AO/Roughness/Metallic)
  - `assets/models/buildings/railhead_painted_normal.jpg` (~45 KB)
- **Preserved materials (3):** `team_color` and `team_color_shadow` (live-painted blue/red by `TeamPaint.apply`) plus emissive `rhd_signal_glass` (station lantern core).

## Files & Rebuild Commands

- **Blender source & scripts:** `Blender/Buildings/Railhead/Railhead.blend` (`build/build_railhead.py`, `build/animate_railhead.py`, `build/export_railhead.py`). Reuses `Blender/Buildings/Foundry/build/building_kit.py` and `render_review.py`.
- **Game exports:** `assets/models/buildings/railhead.glb` (+ extracted `railhead_painted_*` maps), `assets/models/effects/railhead_death_fx.glb`.
- **Godot scenes & scripts:** `scenes/models/railhead_model.tscn`, `scenes/models/railhead_death_fx.tscn`, `scenes/gameplay/railhead.tscn`, `scripts/rails/railhead.gd`.
- **HUD art:** `assets/ui/renders/railhead.png`, `assets/ui/portraits/railhead.png`, `assets/ui/command_cards/sl_build_railhead.png`, `assets/ui/command_cards/knights/sl_build_railhead.png`.

Rebuild from the repository root:

```powershell
blender --background --python-exit-code 1 --python Blender\Buildings\Railhead\build\build_railhead.py
blender Blender\Buildings\Railhead\Railhead.blend --background --python-exit-code 1 --python Blender\Buildings\Railhead\build\animate_railhead.py
blender Blender\Buildings\Railhead\Railhead.blend --background --python-exit-code 1 --python Blender\Buildings\Railhead\build\export_railhead.py
# Optional review sheets (Blender\Previews\Railhead\):
blender Blender\Buildings\Railhead\Railhead.blend --background --python-exit-code 1 --python Blender\Buildings\Foundry\build\render_review.py -- Blender\Previews\Railhead railhead turnaround Idle Run Build Die
# Godot import & HUD cards:
Godot --headless --path . --import --quit
Godot --path . --script res://scripts/tools/render_hud_images.gd -- railhead
Godot --headless --path . -s scripts/tools/make_knights_command_cards.gd
Godot --headless --path . --import --quit
```

## Verification

- `tests/railhead_model_test.gd` (headless): verifies clips, loop modes, frame-0 start keys, baked textures, `TeamPaint.apply` player/enemy overrides, `Build` progress scrubbing on construction plans, `4 × 4 m` footprint bounds, `Idle`/`Run` crane swivel, and destruction wreck + `RailheadDeathFx` cleanup.
- `tests/railhead_model_runtime_check.gd` (rendered Forward+ on `scenes/maps/lakes_skirmish.tscn`): captures construction site, play-zoom and close-up beside live Maglev track, working crane (`Run`), enemy-red paint, and mid-collapse destruction shots, plus selection picking.
