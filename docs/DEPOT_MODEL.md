# Depot model

The Depot uses the authored tarp warehouse with its tractor unit. The working file is `Blender/Buildings/Depot/Depot.blend`, and only its `depot_warehouse` collection is exported. `assets/models/buildings/depot.glb` rests on the finished warehouse (frame 240) and carries the fold-out as `deploy` and the tractor pull-out as `tractor_exit`, from `Depot_tractor_exit.blend`.

Since 2026-12-13 the parts are Gemini's photoreal Depot (`Blender/Buildings/Depot/build/photorealistic/`): the same 64 parts with the same names and resting places, new meshes and finishes, and a re-timed fold-out. Gemini put the new meshes into all three working files. The game files are made by `Blender/Buildings/Depot/build/export_depot.py`, which keeps the assembled files' node transforms and the clips it does not remake (`tractor_exit`, `assemble`) value for value, and takes the meshes from `Depot.blend`, thinned for the game camera (about 228,000 triangles to 29,800 for the Depot and 23,200 for the truck) and painted with the painterly bake. The Depot's `deploy` is taken from `Depot.blend` (frames 1-240), where Gemini re-timed it. Run from the repo root with Blender 4.5:

```text
blender Blender/Buildings/Depot/Depot.blend --background --python-exit-code 1 --python Blender/Buildings/Depot/build/export_depot.py -- depot --to-assets
blender Blender/Buildings/Depot/Depot.blend --background --python-exit-code 1 --python Blender/Buildings/Depot/build/export_depot.py -- depot_truck --to-assets
```

Each run reads the game file it replaces, so it can be re-run on its own output. Then refresh the HUD images with `scripts/tools/render_hud_images.gd -- depot truck depot_storage` and `scripts/tools/make_knights_command_cards.gd`.

- `scenes/models/depot_model.tscn` places the model at world scale 0.6, the same as the vehicles. It turns the model with the tractor facing east, and centres the tent on the Depot.
- At that scale the tent is about 10 m by 9.3 m and 6.3 m tall, so the Depot footprint is 10 by 10 tiles (`footprint` in `scripts/gameplay/depot.gd`). Depot Trucks need that much empty buildable land to deploy. The tractor and ramp stand outside the footprint, so units can cross them and they do not block building.
- The tractor and ramp carry the `not_selectable` metadata, so selection outlines and clicks use the tent only.
- `dropoff_range` is now 8.5 m. As before, it reaches every cell around the footprint, including the corners.
- Crates are set down from the footprint's shorter side outward.
- Team colour on the tarp and tractor is left as authored; the Depot had no team colouring before this.
- The previous prototype stays at `scenes/models/depot_prototype.tscn` and is no longer used by the Depot.
- Check: `tests/depot_model_runtime_check.gd` (the tent is on the ground, inside the footprint and pickable; the tractor is not pickable).

## Depot Truck and crates

The same Blender file supplies the truck and the crate.

- **Truck:** `assets/models/units/depot_truck.glb` is frame 1 of the file, without the parts still scaled to nothing. `scenes/models/depot_truck_model.tscn` places it at world scale 0.6, about 15.3 m by 3.1 m, centred on the unit. All eight wheels roll and the front two steer through `vehicle_rig.gd`. Its team marker, which shows when it is selected, is sized to that length. Units still path as one tile, so this long model can overlap things when turning.
- **Crate:** `assets/models/props/supply_crate.glb` is one of the authored crates, used by `scenes/gameplay/supply_crate.tscn`. It is at scale 0.4, not 0.6, because each crate has to fit its one tile. The coloured resource band sits on its middle strap.
- **Deploy:** a deployed Depot faces east, like the map's Depots and those Infantry build, whichever way the truck faces (`DepotNetwork.deploy_yaw`). It used to take the truck's heading rounded to 90 degrees; the playtest of 2026-11-17 asked for east. `scripts/components/depot_rig.gd` moves the closed truck from where it stood onto the site in 1.2 s (`line_up_seconds`), then plays `deploy`, which takes 10 s. Footprints are square, so the heading does not change which tiles are used. Depots built by infantry or authored on maps skip the fold-out and face east as before.
- **The Depot works from the start of the fold-out.** Deploying was already instant, and that has not changed.
- Parts at zero scale are left out of selection (`scripts/units/selection_bounds.gd`).

## Depot Truck production

A Depot Truck takes the length of both clips, about 14.2 s. Other Depot jobs still take `print_seconds`.

- The tractor backs out and parks beside the Depot (`tractor_exit`, 6.25 s). The trailer is then built behind it (`assemble`, 7.9 s, from `Depot_truck_assemble.blend`, stored on `depot_truck.glb`).
- Depot progress poses the clips directly (`show_truck` in `depot_rig.gd`).
- `TruckAssembly` in `depot_model.tscn` is placed where `tractor_exit` ends. The finished truck replaces it on the same spot, and the Depot then has no tractor. One appears at home when the next truck starts.
- Before starting, all the ground in `truck_side`, about 15 m by 3 m beside the Depot, must be free. If not, the job waits with "Exit blocked · waiting". Those tiles are reserved during the build, so units path around them. Terrain counts, so a Depot built against forest or water on that side cannot build trucks.
- **No building on the truck strip.** A playtest found that a building placed on `truck_side` stalled every truck build there for good. Each Depot now reserves the strip (4 by 16 tiles at the authored size) as unbuildable for as long as it stands, stored on each tile as `apron`.
  - Depot, Generator, Barracks, Tank Factory and Iron Mine placement and plans all refuse it, and say why: "Keep the strip beside a Depot clear: Depot Trucks are built there." The placement preview says "keep the Depot Truck strip clear".
  - A new Depot, built, planned or deployed, also needs its own strip free of buildings, plans and other Depots' strips. A Depot plan's strip is held for it, so no other plan can go there while it waits.
  - `DepotNetwork.strip_cells` predicts the strip from the Depot scene for a given heading: east for every Depot, deployed ones included.
  - Units still cross it, and rail can still be laid on it. Units are not set down on it: Depot and production building exits skip it.
  - An idle unit of the Depot's side standing on the strip when a truck is waiting is sent to the nearest open ground.
  - It is freed when the Depot is removed. Check: `tests/depot_apron_test.gd`.
  - Terrain is not checked at placement: a Depot against forest or water on that side still can't build trucks until the forest is cut.
- A truck will not start until the Depot has finished unfolding.
- The Cancel tile on a Depot cancels the job in progress for a full refund. A job waiting to be paid for refunds nothing, since it was never paid ([PRODUCTION_QUEUE.md](PRODUCTION_QUEUE.md)). A truck plays its animation backwards at `cancel_speed`, 2x by default, and the tractor ends at home.
- Capturing the Depot cancels the queue without a refund, as before, and resets the tractor to home.
- `depot_truck_drive.blend` is not used. `vehicle_rig.gd` rolls the wheels from real ground speed.
- Checks: `tests/depot_truck_model_test.gd` and `tests/depot_truck_model_runtime_check.gd`.

## Destruction

A destroyed Depot or Depot Truck is gone at once, so it cannot be selected or targeted, and its model stays behind as a wreck that plays its death and removes itself, as the other buildings and units do.

- **Depot (6 s):**
  - The stored crates go up (0.35 s): a fireball bursts out through the roof, which heaves up on the blast.
  - Both roof halves sag in about their eaves and drop onto the floor; the ridge and rafters crash down after them.
  - The front end wall falls in, and the back one topples out over the ramp. The outer floor wings tip down, and the eave rails come down onto them.
  - The top crate of each stack is thrown clear and lands beside the Depot; the rest jolt askew. Shreds of tarp flutter down.
  - The stock and the fallen canvas burn under a column of smoke and embers, over a scorched patch of ground. The roof burns down to its frame.
  - The tractor's lights go out. The wreck sinks out of sight from 4.3 s.
- **Depot Truck (5 s):**
  - The tractor's fuel goes up (0.3 s), with a fireball out of the top of the cab.
  - The tractor bucks nose high and comes down slewed and nose first, with both front wheels thrown off to lie flat beside it.
  - The trailer jackknifes, then rolls over onto its side. Panels are thrown off the tractor.
  - The tractor and then the trailer's load burn, with smoke and an oil pool. The wreck sinks out of sight from 3.6 s.
- **How it is made:**
  - `depot.glb` and `depot_truck.glb` hold clips assembled from three working files (`export_depot.py` keeps them), so a death is not added to them. Instead, as with the Tank's deaths, each death is an effect file holding stand-ins named `Drive_<part>`, nested as the parts are.
  - Their rest pose is the part's own: the finished warehouse (frame 240) for the Depot, the closed truck (frame 1) for the truck. `scripts/components/driven_death.gd` copies their keyed transforms onto the real parts each frame, so a death starts exactly where the model stands.
  - `Drive_Scorch`'s scale is how burnt the model looks, through `assets/materials/tank_scorch.tres` over every mesh.
  - Sharp flying sparks, tarp shreds, and thrown panels come from the death GLBs (`depot_death_fx.glb`, `depot_truck_death_fx.glb`), while fireballs, flickering flame tongues, billowing smoke columns, rising embers, and feathered ground scorch/oil marks are rendered by `scripts/components/depot_destruction_vfx.gd` (`VolumetricVfx`, driven deterministically from `driven_death.gd`'s animation clock using `assets/shaders/volumetric_smoke.gdshader`, `volumetric_fire.gdshader`, and `soft_scorch.gdshader`).
- **Files:**
  - Effect scenes: `assets/models/effects/depot_death_fx.glb` and `depot_truck_death_fx.glb`, wrapped by `scenes/models/depot_death_fx.tscn` and `depot_truck_death_fx.tscn`.
  - Hooks: `death_scene` on `depot_rig.gd` and `vehicle_rig.gd`. The cargo truck has none, so it is unchanged.
  - Working files: `Blender/Buildings/Depot/DepotDeath.blend` and `DepotTruckDeath.blend`, built by `Blender/Buildings/Depot/build/build_depot_death.py` from `Depot.blend`, which it only reads. Gemini rebuilt both with its parts on 2026-12-13, with a star-shaped blast core in place of the round one. Each death has its own file because both sets of stand-ins are named after the same parts.
- **What stops when the Depot dies:**
  - The fold-out, the tractor pulling out and the truck being built all stop where they are, and a truck half built disappears.
  - The tractor is not moved by the death (`held_parts`), since it may be away building a truck; it goes down with the wreck where it stands.
  - Only the Depot's own parts are driven (`parts_path`), not the truck being built, which has parts of the same names.
- **Checks:**
  - `tests/depot_death_test.gd` (headless):
    - Each wreck stays behind and is removed from selection and targeting.
    - Every driven part starts on its own pose.
    - The Depot: the ridge and roof fall, and the tractor stays put.
    - The truck: the trailer rolls over and a front wheel is thrown.
    - Both are scorched, sink and remove themselves.
  - `tests/depot_death_runtime_check.gd` (rendered): shots of each death held at the blast, the collapse, the burning and the sinking.
