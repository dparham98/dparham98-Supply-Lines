# Painterly Texturing Pilot

Branch: `art/texturing-pilot` (based on `main` `a023df9`, containing PR #208 Knights Marines and PR #210 Two Lakes Terrain3D).

## Goal & Pilot Lineup

Supply Lines mixes flat-shaded models and bespoke multi-texture assets against the painted ground tiles ([`docs/GROUND_TILES.md`](GROUND_TILES.md), [`docs/TERRAIN3D.md`](TERRAIN3D.md)). This pilot validates one shared Blender-to-glTF painterly bake recipe (`Blender/lib/painterly_bake.py`) across four representative models rendered in-engine on Terrain3D grass beside untouched **Tank** (`tank.glb`) and **Keep** (`keep.glb`):

| Role | Faction | Asset | Source `.blend` | Notes |
| :--- | :--- | :--- | :--- | :--- |
| Pilot unit | Cyborgs | Deforester (`assets/models/units/infantry.glb`) | `Blender/Characters/Infantry/Astra_Cyborg/source/Cyborg_Infantry.blend` | Skinned multi-part unit (`body` + `pistol_rig`, `chainsaw_rig`, `chainsaw_teeth_rig`, `eye_lens_rig`). Picked over `Tank` because [`tank.glb`](TANK_TRACKS.md) has a vertex-order track table constraint. |
| Pilot building | Cyborgs | Barracks (`assets/models/buildings/barracks.glb`) | `Blender/Buildings/Barracks/Barracks.blend` | Untextured faceted industrial structure (`18` materials, `84` primitives). |
| Pilot unit | Knights | Round Table Marine (`assets/models/units/round_table_marine.glb`) | `Blender/Characters/RoundTableMarine/RoundTableMarine.blend` | Newly finalized Knights infantry from PR #208 (`38` materials, `51` primitives). |
| Pilot building | Knights | Forge (`assets/models/buildings/forge.glb`) | `Blender/Buildings/Forge/Forge.blend` | Untextured Knights smithy (`27` materials, `77` primitives) sharing `Keep`'s timber/stone/slate palette while `Keep` is already textured. |
| Reference unit | Cyborgs | Tank (`assets/models/units/tank.glb`) | — | Untouched existing textured unit for side-by-side play-zoom judgement. |
| Reference building | Knights | Keep (`assets/models/buildings/keep.glb`) | — | Untouched existing textured building for side-by-side play-zoom judgement. |

---

## Scope & Explicit Deferrals

- **Shared `team_paint_*.tres` unchanged in this PR:** All six `assets/materials/units/team_paint_*.tres` files and `assets/textures/units/` remain untouched. Brushwork `team_paint` belongs in its own dedicated PR so this pilot evaluates the per-model bake recipe cleanly.
- **Overweight textured models deferred to Batch 1:** Bringing already-textured outliers (**Forester Maiden** at 16 MB / 13 images and **Farm** at 9 MB) down to the shared budget is scoped as Batch 1 right after pilot approval.
- **"One material per model" consolidation scope:** Each pilot model collapses all opaque non-team, non-emissive surfaces into a single `<prefix>_painted_pbr` material. `team_color`, emissive/transparent VFX slots (`bar_hot`, `frg_ember`, `Warm_Visor`, `Muzzle flash`, optic lenses), and the unbaked Barracks wolf emblem (`roof_fang` / `tank_fang`) stay separate slots so gameplay effects and sharp decals remain intact.
- **Consistent Godot image extraction:** Switched `assets/models/units/infantry.glb.import` from `gltf/embedded_image_handling=2` to `gltf/embedded_image_handling=1` (Extract Textures, matching `barracks.glb.import`, `forge.glb.import`, `round_table_marine.glb.import`, and 75 of 77 GLBs in `assets/models/`). All four pilot models now consistently extract `<model>_painted_{albedo.jpg,orm.png,normal.jpg}` + `.import` beside the `.glb`.

---

## Shared Recipe (`Blender/lib/painterly_bake.py`)

`painterly_bake.bake_model(...)` runs non-destructively inside each asset's `export_*.py` right before `bpy.ops.export_scene.gltf(...)` (pass `--no-bake` to bypass baking):

1. **Non-destructive `.blend` preservation:** Baking executes in memory on bind-pose/frame-0 geometry without saving back to any `.blend` file, and `finally:` restores original shader node graphs so excluded sibling objects (`*_death_fx`, `print_figure`) export untouched.
2. **Welded-proxy unwrap (`BakeAtlas`):** Welds split vertices purely on a temporary unwrap proxy (`remove_doubles` `dist=2e-4`), unwraps with `smart_project` (`66°`, `island_margin=0.0005`), packs with `uv.pack_islands` (`shape_method="CONCAVE"`, `rotate_method="ANY"`, `margin=0.001`), copies UVs back onto `BakeAtlas`, and removes obsolete unused UV layers when preserved materials on a mesh do not sample textures so `BakeAtlas` stays `TEXCOORD_0`.
3. **Play-zoom painterly shader & relief (`Cycles CPU`, `samples=32`):**
   - Two-scale seamless procedural brushwork (`broad`, `metal`, `stone`, directional oak `wood`, and Cyborg vertical `grime`) with cool shadows `(0.84, 0.90, 1.09)` and warm highlights `(1.15, 1.07, 0.89)`.
   - Macro stone/slate block variation on Knights stone and oak rings on Forge timber (`wood` category), plus subtle oil/soot drip streaks and restrained dark-fabric/steel dry-brush fold highlights on Cyborg surfaces.
   - Exposed convex edge wear combining `ShaderNodeBevel` (`clamp((1 - dot(N, bevelN)) * 7, 0, 1)`) and `Geometry.Pointiness`, masked out of deep crevices (`ao > 0.45`) and broken up by brushwork.
   - Deep cool-indigo `ShaderNodeAmbientOcclusion` (`ao_min = 0.20..0.28`, `ao_darken = 0.85..0.92`) plus a ground-to-crown gradient that darkens the lower walls and leaves upward faces at the material's own value.
   - **Value keeping:** wear is a multiple of the surface's own colour with only a small fixed lift, so a dark model stays dark (see *Third pass* below).
   - **Signal paint:** strongly saturated non-metal colours (`bar_hazard`, `bar_oxblood`) use a `signal` profile with no grime and almost no wear, so stripes and emblem panels stay one clean colour.
   - Continuous world-space `ShaderNodeBump` (`Distance` capped at `0.016 * tile_meters`, `0.0` on skin) baked in a 5th `NORMAL` (`normal_space="TANGENT"`, `margin >= 4`) pass.
4. **Packed atlases & ORM budget:**
   - **Albedo (`painted_albedo`):** sRGB JPEG (`quality=85`), `1024 × 1024` for buildings and `512 × 512` for units.
   - **ORM (`painted_orm`):** half the albedo's size (`512` / `256`), Non-Color Sub-filtered PNG (`R=AO`, `G=Roughness`, `B=Metallic` wired through `glTF Material Output`), smoothed with two separable `[1, 2, 1]/4` passes and 8-step quantization on AO & Roughness (`16`-step on Metallic) so every ORM map stays well under Albedo size.
   - **Normal (`painted_normal`):** half the albedo's size (`512` / `256`), Non-Color tangent-space JPEG (`quality=88`) padded to neutral `(0.5, 0.5, 1.0)` outside UV islands.

### Barracks Wolf Emblem Fix

`roof_fang` and `tank_fang` in `Barracks.blend` hold coplanar `sensor_red` eye faces at the exact plane of `bar_black` (`z = 3.232` on `roof_fang`, `x = -2.99` on `tank_fang`). `export_barracks.py` keeps both emblem objects outside `bake_objs` so `bar_black` and emissive `sensor_red` retain razor-sharp detail, and nudges vertices exclusive to `sensor_red` faces by `+0.002 m` along face normals in memory before glTF export to prevent Z-fighting.

---

## Third pass: value keeping

The second pass made the change visible but turned the Barracks pale grey, faded its red emblem panel to pink and
its hazard stripes to cream, and spent 1024 px on units that are about 30 px tall on screen. The third pass changes
`painterly_bake.py` only (constants `TOP_LIFT_SCALE`, `EDGE_GAIN`, `EDGE_POWER`, `EDGE_SCALE`, `EDGE_ADD`, and the
new `signal` profile) and the two unit exporters' `resolution`:

- Edge wear was a fixed brightness added to every surface near an edge, which is four times the value of dark
  steel. It is now mostly a multiple of the surface's own colour, on a narrower band.
- Upward faces, which are most of what the game camera sees, were lifted 16 to 20 per cent. They are now lifted
  about 5.
- Hazard yellow and the emblem's oxblood red take no grime and almost no wear.
- Units bake at 512 px. In the render they are indistinguishable from the 1024 px bake.

Mean brightness of each model in the close render (main, second pass, third pass): Barracks `0.261 / 0.307 / 0.252`,
Forge `0.489 / 0.546 / 0.484`. Left to right below: main, second pass, third pass.

![Barracks](images/texturing_pilot/barracks_before_pass2_pass3.png)
![Forge](images/texturing_pilot/forge_before_pass2_pass3.png)
![Deforester and Round Table Marine](images/texturing_pilot/units_before_pass2_pass3.png)

At play zoom, with the untouched Tank and Keep:

![Play zoom](images/texturing_pilot/playzoom.png)

What the third pass does not solve: the units still change very little at play zoom. A 512 px bake cannot show
brushwork on a 30 px figure; only the larger shading (coat folds, armour plates) reads. The Round Table Marine is
5.8 MB because of its 89,000 vertices, not its textures.

---

## Batch 1: six more buildings

Decided after the pilot: the bake goes on **buildings and vehicles only**. Infantry change too little at play zoom
to be worth it, so no further infantry are baked. The pilot's Deforester and Round Table Marine went back to their
flat models once the batches landed ([Infantry returned to flat](#infantry-returned-to-flat-2026-12-03)).

Batch 1 is the Academy (`chapterhouse`), Dragon Yard, Foundry, Generator, Tank Factory and Temple of Science. Each
exporter now calls `painterly_bake.bake_collection(collection, prefix, faction)`, which bakes every mesh of the
collection and leaves out, with their own materials:

- emblems (objects named `*_fang`), which stay flat decals;
- parts scaled to nothing on frame 0 (smoke puffs, sparks, parts that only appear in a clip);
- parts made only of glowing or see-through materials, and all glass and lens materials.

The Barracks and Forge exporters use the same call now. Three things changed in the recipe for every building:

- **Coplanar inlays are lifted 2 mm** (`lift_coplanar_inlays`). The Temple's marble floor lies exactly on a brass
  slab. As two materials they drew in a fixed order and the marble showed; in one material they fight for the same
  depth and the floor came out brass. The same step also ends the old shimmer where such faces met.
- **Less baked shade under roofs** (`HEIGHT_WEIGHT`, `AO_DARKEN_SCALE`): the game already shades a covered floor
  with the Sun's shadow and ambient occlusion.
- **Cleaner white enamel** (`enamel_ivory` `color_amp` 0.38 to 0.26), for the Academy's porcelain.

| Model | `main` | Baked | Materials |
| :--- | :---: | :---: | :---: |
| `barracks.glb` | 1,050 KB | 1,854 KB | 18 -> 9 |
| `forge.glb` | 1,068 KB | 1,831 KB | 27 -> 9 |
| `chapterhouse.glb` | 793 KB | 1,442 KB | 13 -> 7 |
| `dragon_yard.glb` | 580 KB | 1,152 KB | 24 -> 9 |
| `foundry.glb` | 965 KB | 1,645 KB | 19 -> 10 |
| `generator.glb` | 712 KB | 1,307 KB | 21 -> 11 |
| `tank_factory.glb` | 1,329 KB | 2,201 KB | 19 -> 13 |
| `temple_of_science.glb` | 713 KB | 1,386 KB | 16 -> 8 |

(Sizes and counts as re-exported in batch 2, with the wider atlas gaps and separate hazard paint described below.)

`main` above, baked below (Academy, Dragon Yard, Foundry; then Generator, Tank Factory, Temple of Science):

![Batch 1, first row](images/texturing_pilot/batch1_row1_before_after.jpg)
![Batch 1, second row](images/texturing_pilot/batch1_row2_before_after.jpg)

Render a line-up of any models with `godot --path . --script res://scripts/tools/render_model_lineup.gd -- <tag>
<name> [<name> ...]` (it needs a window). `tests/painted_buildings_test.gd` checks the six models.

The Barracks and Forge numbers in the telemetry table below are from the third pass, before the changes above.

## Batch 2: the mines, the Air Balloon and the Knights train car

Baked: Iron Mine, Portal Mine, Air Balloon and the Knights train's car. Each of the four exporters was first checked
to reproduce the committed GLB unbaked. The Portal Mine had no exporter that could run without rebuilding the model;
`Blender/Buildings/PortalMine/build/export_portal_mine.py` opens the working file and exports it with the build
script's settings. The two vehicles bake at 512 px with shorter shade and wear distances
(`ao_distance=0.7, bevel_radius=0.04, tile_meters=0.9`).

| Model | `main` | Baked | Materials |
| :--- | :---: | :---: | :---: |
| `iron_mine.glb` | 597 KB | 1,102 KB | 17 -> 5 |
| `portal_mine.glb` | 846 KB | 1,585 KB | 24 -> 8 |
| `air_balloon.glb` | 347 KB | 563 KB | 10 -> 4 |
| `knights_train_cargo.glb` | 363 KB | 594 KB | 15 -> 8 |

Two faults showed on the mines at play zoom and were fixed in the shared recipe, so the eight earlier buildings
were re-exported too:

- **Colour bleed between atlas patches.** The atlas packed its patches a pixel or two apart. From the game's camera
  a building is drawn from the atlas several mip levels down, where that gap is gone: the Portal Mine's rocks gained
  yellow edges from a neighbouring railing patch. `ISLAND_GAP` now keeps 0.25 % of the atlas width (2.5 px at 1024)
  between patches, filled with each patch's own colour. A wider gap is worse, not better: at 0.8 % a model with
  thousands of small patches used 3 % of its atlas and thin railings fell between pixels and went black.
- **Hazard stripes smeared to one dull line.** Each stripe is a face too small to survive in the atlas at that
  distance. Materials named `*hazard*` now keep their own flat material, as glass does. They took no grime anyway.
  This costs one material on the models that have hazard paint.

`main` left, baked right (Portal Mine, enlarged from the play-zoom render):

![Portal Mine stripes](images/texturing_pilot/batch2_portal_stripes.png)

`main` above, baked below (Iron Mine, Portal Mine, Air Balloon), then the train car, `main` left:

![Batch 2](images/texturing_pilot/batch2_row1_before_after.jpg)
![Knights train car](images/texturing_pilot/batch2_train_before_after.png)

The vehicles change little at this distance, as infantry do: the gain is mostly fewer materials.
`tests/painted_buildings_test.gd` covers the four models as well.

## Batch 3: the Depot, its truck, the Cargo truck, the Drone and the Maglev train

These five had no exporter the bake could be added to. Each now has one, and each was first checked to reproduce
the committed file unbaked.

| Model | How it is exported | Unbaked check |
| :--- | :--- | :--- |
| Cargo truck | new `Blender/Vehicles/CargoTruck/build/export_cargo_truck.py` | byte-identical |
| Drone | new `Blender/Vehicles/Drone/build/export_drone.py` | same nodes and meshes, clips equal to 2e-7 |
| Maglev train | `Astra_Streamliner/source/export_streamliner.py`, which now bakes and writes UVs when run as a script (`-- --no-bake` for the flat file, `-- --to-assets` to copy it into the game) | byte-identical |
| Depot, Depot truck | new `Blender/lib/rebake_glb.py`, run on the flat `.glb` from `main` | node transforms and clips identical |

Since 2026-12-13 Gemini's Depot is baked by `Blender/Buildings/Depot/build/export_depot.py` instead (docs/DEPOT_MODEL.md), which uses `rebake_glb.py`'s functions with the meshes of `Depot.blend` and no `albedo_gain`. The commands below made the earlier files.

The Depot's two files hold clips assembled from three working files, so there is nothing to export them from.
`rebake_glb.py` reads the `.glb`, bakes it in Blender and writes it back, taking **only the meshes and materials**
from Blender. Every node's resting transform and every clip is copied from the file that was read, value for
value: a clip read into Blender and written out again comes back resampled, with extra channels and a different
resting pose. Run it on the flat file, never on one that is already baked (in Git Bash, so `>` keeps the bytes):

```bash
git show main:assets/models/buildings/depot.glb > depot_flat.glb
blender --background --factory-startup --python Blender/lib/rebake_glb.py -- depot_flat.glb depot cyborg --out assets/models/buildings/depot.glb albedo_gain=0.8
git show main:assets/models/units/depot_truck.glb > depot_truck_flat.glb
blender --background --factory-startup --python Blender/lib/rebake_glb.py -- depot_truck_flat.glb depot_truck cyborg --out assets/models/units/depot_truck.glb resolution=512 ao_distance=0.7 bevel_radius=0.04 tile_meters=0.9 albedo_gain=0.73
```

**Holding the value (`albedo_gain`).** These models are near-black steel made of many small panels. Wear lightens
every edge, so they came out 10 to 14 % lighter on screen than on `main`. `bake_model` takes an `albedo_gain`
that scales the baked colour; it is set per model so the render matches `main` (measured on the line-up: Depot
0.363 -> 0.362, trailer 0.292 -> 0.285, Cargo truck 0.279 -> 0.279, train 0.295 -> 0.300, and the Drone
0.240 -> 0.238 with no gain). The default is 1.0, so earlier models are unchanged.

The Drone's "Oxide red" stays its own material: the game repaints it in the team colour.

| Model | `main` | Baked | Materials |
| :--- | :---: | :---: | :---: |
| `depot.glb` | 850 KB | 1,429 KB | 10 -> 8 |
| `depot_truck.glb` | 645 KB | 873 KB | 10 -> 6 |
| `cargo_truck.glb` | 276 KB | 450 KB | 8 -> 5 |
| `drone.glb` | 1,162 KB | 1,683 KB | 13 -> 9 |
| `maglev_train_cargo.glb` | 327 KB | 593 KB | 12 -> 7 |

`main` above, baked below (Depot, Depot truck, Cargo truck), then Drone and train, `main` left:

![Batch 3](images/texturing_pilot/batch3_row1_before_after.jpg)
![Drone and train](images/texturing_pilot/batch3_drone_train_before_after.png)

Known limits: the Depot's tarp reads greyer than the brown on `main`. The death effects
(`depot_death_fx`, `depot_truck_death_fx`, `drone_death_fx`) are separate files with flat stand-ins and were not
baked, so a dying Depot, truck or Drone switches from painted to flat parts. Shade is baked with the parts at rest,
so it does not follow parts that move in a clip.

### Not baked

- **Construction sites**: instanced scaffolding meshes, seen for seconds; left flat on purpose.
- Keep, Farm, House, Tank, Motorcycle and the other models that already carry textures are untouched.

---

## Infantry returned to flat (2026-12-03)

The four PRs landed together after the owner's play-test (#213, #215, #217, #218). The owner then had the pilot's two
infantry returned to flat, to match the buildings-and-vehicles-only rule:
- `infantry.glb` (the Deforester) and `round_table_marine.glb` are back as they were on `main` before the pilot
  (`c7f0922`), with their Blender export copies;
- `infantry.glb.import` is back too, with `gltf/embedded_image_handling=2`;
- the six `*_painted_*` images of each unit are gone;
- their exporters (`export_character.py`, `export_round_table_marine.py`) no longer call the bake.

`tests/texturing_pilot_test.gd` now checks that both stay flat. The unit comparison images above stay as the pilot's
record. The shared recipe is unchanged; the buildings and vehicles keep their bakes.

---

## GLB Telemetry (Before -> After)

Baseline `Before` measurements come from `main` (`a023df9`); `After` measurements are verified against the exported GLB binaries and `PAINTERLY_BAKE` output:

| Asset | File Size | Meshes | Primitives | Materials | Images (Count & Sizes) | Resolution | `BakeAtlas` UV Fill |
| :--- | :--- | :---: | :---: | :---: | :--- | :--- | :---: |
| `barracks.glb` | `1,050.3 KB -> 1,739.1 KB` | `22 -> 22` | `84 -> 32` | `18 -> 8` | `0 -> 3` (`albedo 212.8 KB`, `orm 150.7 KB`, `normal 36.4 KB`) | `1024` alb / `512` ORM & nrm | `63.6%` |
| `forge.glb` | `1,068.5 KB -> 1,779.6 KB` | `29 -> 29` | `77 -> 36` | `27 -> 9` | `0 -> 3` (`albedo 266.0 KB`, `orm 148.7 KB`, `normal 41.2 KB`) | `1024` alb / `512` ORM & nrm | `65.4%` |
| `infantry.glb` (back to Before since 2026-12-03) | `2,112.4 KB -> 2,276.4 KB` | `6 -> 6` | `37 -> 10` | `28 -> 6` | `1 -> 3` (`albedo 62.1 KB`, `orm 55.0 KB`, `normal 15.6 KB`) | `512` alb / `256` ORM & nrm | `65.4%` |
| `round_table_marine.glb` (back to Before since 2026-12-03) | `4,924.7 KB -> 5,836.9 KB` | `5 -> 5` | `51 -> 9` | `38 -> 4` | `0 -> 3` (`albedo 106.8 KB`, `orm 61.6 KB`, `normal 11.4 KB`) | `512` alb / `256` ORM & nrm | `55.1%` |

*(Unchanged companion VFX exports: `barracks_death_fx.glb` and `forge_death_fx.glb` remain untouched.)*

---

## Rebuild & Render Commands

Run from the repository root (`blender` = Blender 4.5, `godot` = Godot 4.7.2 console binary):

```powershell
# 1. Re-export pilot GLBs non-destructively from Blender source files
blender --background --python-exit-code 1 Blender\Buildings\Barracks\Barracks.blend --python Blender\Buildings\Barracks\build\export_barracks.py -- --skip-death-fx
blender --background --python-exit-code 1 Blender\Buildings\Forge\Forge.blend --python Blender\Buildings\Forge\build\export_forge.py -- --skip-death-fx
# (The Deforester and Round Table Marine are no longer baked: see "Infantry returned to flat".)

# 2. Reimport extracted textures + GLBs and capture showcase renders into user://test_output/
godot --headless --path . --import --quit
godot --path . --script res://scripts/tools/render_texturing_pilot.gd -- after
```

---

## Verification

All checks below ran after the final GLB exports and Godot reimport on `art/texturing-pilot` (`a023df9` base):

- **Main scene startup:**
  - `godot --headless --path . --quit-after 120` -> `EXIT=0`
- **Dedicated pilot regression test:**
  - `godot --headless --path . -s tests/texturing_pilot_test.gd` -> `TEXTURING_PILOT_TEST_PASSED`, `EXIT=0` (verifies `*_painted_pbr` albedo/roughness/AO/normal textures, GLB material caps, `orm_bytes < albedo_bytes`, Barracks `roof_fang` `bar_black` + emissive `sensor_red`, `TeamPaint.apply`, required animations/sockets, and unmodified `team_paint_*.tres`).
- **Model, team paint, portrait, economy, and map headless tests (all `EXIT=0`):**
  - `godot --headless --path . -s tests/infantry_model_test.gd` -> `INFANTRY_MODEL_TEST_PASSED`
  - `godot --headless --path . -s tests/barracks_model_test.gd` -> `BARRACKS_MODEL_TEST_PASSED`
  - `godot --headless --path . -s tests/round_table_fire_test.gd` -> `ROUND_TABLE_FIRE_TEST_PASSED`
  - `godot --headless --path . -s tests/team_paint_test.gd` -> `TEAM_PAINT_CHECKS_PASSED`
  - `godot --headless --path . -s tests/unit_ground_disc_test.gd` -> `UNIT_GROUND_DISC_TEST_PASSED`
  - `godot --headless --path . -s tests/knights_economy_test.gd` -> `KNIGHTS_ECONOMY_TEST_PASSED`
  - `godot --headless --path . -s tests/unit_portraits_test.gd` -> `UNIT_PORTRAITS_TEST_PASSED`
  - `godot --headless --path . -s tests/scene_setup_test.gd` -> `SCENE_SETUP_CHECKS_PASSED`
  - `godot --headless --path . -s tests/two_lakes_map_test.gd` -> `TWO_LAKES_MAP_TEST_PASSED`
- **Rendered Forward+ model runtime checks (all `EXIT=0`):**
  - `godot --path . -s tests/upgrade_buildings_runtime_check.gd` -> `UPGRADE_BUILDINGS_RUNTIME_CHECK_PASSED`
  - `godot --path . -s tests/barracks_model_runtime_check.gd` -> `BARRACKS_MODEL_RUNTIME_CHECK_PASSED`
  - `godot --path . -s tests/infantry_model_runtime_check.gd` -> `INFANTRY_MODEL_RUNTIME_CHECK_PASSED`
