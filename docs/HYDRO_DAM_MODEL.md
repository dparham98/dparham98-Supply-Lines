# Cyborg Hydro Dam model (Concept B — Yangtze Surge-Lift Bastion)

Modeled off China's Three Gorges Dam in the Cyborg Brutalist Dieselpunk military-cybernetics visual identity (`Blender/Buildings/HydroDam/HydroDam.blend`). Replaces the earlier box placeholder on the `4 × 4` m shoreline footprint (`assets/buildings/hydro_dam.tres`).

## Model & Effects

- **Footprint & Facing:** `4 × 4` m shoreline base (`X ±1.93`, `Y ±1.93` in Blender). Downstream 3-bay spillway & exposed horizontal turbine face `-Y` in Blender (`+Z` in Godot). At spawn (`scripts/economy/hydro_dam.gd`), `_face_nearest_water()` snaps `$Visuals.rotation.y` to the nearest 90° cardinal heading pointing toward the closest shoreline water tile.
- **Architecture:**
  - Left-flank towering concrete & riveted-gunmetal Vertical Surge-Lift twin-pillar hoist tower crowned by high-voltage ceramic insulators, copper busbars, crimson telemetry lights, and an embossed jet-black Cyborg Wolf-Fang (`dam_fang`) on a canted `team_color` shield.
  - Right 3-bay stepped concrete gravity spillway wall with battered steel-nosed piers, animated radial Tainter floodgates (`gate_1..gate_3`), recessed wet concrete ogee chutes, and upper retaining reservoir walls.
  - Base open-front dark-olive armored turbine bunker with safety-yellow hazard trim, thick copper power feeder conduits, and an exposed horizontal spinning copper-wound hydroelectric turbine rotor (`turbine_rotor`).
- **High-Detail Animated Water Shaders:**
  - `water_chute_1..3` (`assets/shaders/hydro_dam_cascade.gdshader`, `assets/materials/buildings/hydro_dam_cascade.tres`): curved 3D ogee/ski-jump waterfall sheets with flowing UV rapids, crest/pier/plunge aeration foam, wave normal maps, and surge vertex displacement.
  - `water_reservoir` & `water_tailrace` (`assets/shaders/hydro_dam_pool.gdshader`, `assets/materials/buildings/hydro_dam_reservoir.tres`, `assets/materials/buildings/hydro_dam_pool.tres`): upper tranquil headpond & lower churning tailwater basin with bay-aligned expanding foam boil rings and capillary ripples harmonized with `map_water.gdshader`.
  - `spray_1..6` (`assets/shaders/hydro_dam_spray.gdshader`, `assets/materials/buildings/hydro_dam_spray.tres`): soft Fresnel-faded billowing plunge-pool mist plumes driven by `scripts/components/hydro_dam_rig.gd` (`show_running(on)`).
- **Clips (`assets/models/buildings/hydro_dam.glb` & `assets/models/effects/hydro_dam_death_fx.glb`):**
  - `Idle` (2.0 s loop): floodgates lowered, turbine stopped, calm water, spray hidden.
  - `Run` (2.0 s loop): gates open, copper turbine rotor spinning 360°, counterweight surge oscillation, boiling plunge sprays.
  - `Build` (3.0 s scrubbed): staged rise of plinth, spillway, surge tower, Wolf-Fang, turbine bunker, gates, and filling water.
  - `Die` (2.2 s) + `Death` FX (`scenes/models/hydro_dam_death_fx.tscn`): structural dam breach — fractured spillway pitching forward, toppling surge tower, blown floodgates, spinning loose turbine rotor, breached whitewater surge wave & vertical water geysers, smoke, and tumbling concrete/steel debris.

## Rebuilding

```bash
blender --background --python-exit-code 1 --python Blender/Buildings/HydroDam/build/build_hydro_dam.py
blender Blender/Buildings/HydroDam/HydroDam.blend --background --python-exit-code 1 --python Blender/Buildings/HydroDam/build/animate_hydro_dam.py
blender Blender/Buildings/HydroDam/HydroDam.blend --background --python-exit-code 1 --python Blender/Buildings/HydroDam/build/export_hydro_dam.py
Godot --path . --headless --import --quit
Godot --path . --script res://scripts/tools/render_hud_images.gd -- hydro_dam
```
