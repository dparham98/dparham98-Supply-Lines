# Sky-Pavilion model

First built on 2026-12-10 as a wyvern carrying a Keep's crown. Rebuilt on 2026-12-12 so that every part has a job and what it leaves on the ground is what it was carrying. The rule it serves is in `docs/ROUND3_SKY_PAVILION.md`.

## What was wrong with the first one

- **It left more than it carried.** A 7 m craft set down a 10 m Keep with walls and towers half up.
- **Its cargo vanished.** The ivory crown and pylons it carried were not on the site afterwards.
- **Nothing held it up.** Flat glowing wings and lanterns, with no engines.
- **It shrank to nothing** 16 m from the site when it left.

## The design

A tilt-fan skycrane, still in the Knights' obsidian, gold and team colour.

- **Hull.** A smooth obsidian spindle with gold frames and rails, amber portholes, exhaust louvres, rungs to an amber-glazed cockpit, the train's gold spine, and the Starfire Wyvern Express's dragon head as a figurehead.
- **Lift.** Two short dragon wings with a real section and a scalloped trailing edge. Each carries a tilting ducted fan at its tip: up to hover, forward to fly. A third fan lies flat in a ring at the tail. A V tail steers it.
- **Team colour.** The saddle on its back, the enamel on the wings, bands on the fans, tail fins and pylons, and the crest on the cargo's strongbox.
- **Cradle.** Two cross beams under the belly with four winches, four latch clamps, and four cables with hooks.
- **Pylons.** Four landing pylons on outriggers. Each lies along the hull in flight, swings down, then runs a steel leg out of its sleeve to a three-clawed foot.
- **Cargo: a Keep's founding frame.** It is made of what a Keep costs, Wood and Iron:
  - an iron-shod oak sill and deck, four posts with knee braces and a ring beam with four lifting eyes;
  - the Keep's iron strongbox with the side's crest, sawn planks, bar iron, two barrels, a tool chest, a ladder, rope and a lantern;
  - an apron in front carrying the game's own material piles, lashed down: 25 Wood (three logs) and 25 Iron (four ingots).

Size, in true metres at scale 1: 8.2 across the fans, 8.9 long, 5.3 tall on its legs. About 21,400 triangles. Painted material `sky_pavilion_painted_pbr` at 512 px; `team_color`, the amber and lift emissives, the canopy glass and the piles' flat colours stay as their own materials.

## Nodes and clips

`pavilion_root` > `airframe_root` > `hull` > `wing_L`, `wing_R`, `nacelle_L/R` > `fan_L/R`, `fan_T`, `pylon_FL/FR/BL/BR` > `leg_*`, `clamp_*`, `cable_*`, `hook_*`; and `airframe_root` > `cargo`. The prow faces -Y in Blender; the model scene turns it to face -Z. Collection `sky_pavilion_site` holds `site_frame`: the same frame on the ground without the piles.

| Clip | Length | What it shows |
|---|---|---|
| `Rest` | 3 s loop | Hovering on three fans, pylons down, legs out, cargo clamped. |
| `Run` | 1.5 s loop | Flying nose down, wing fans tilted forward, pylons folded along the hull. |
| `Land` | 3.5 s, once | The fans swing up, it flares, each pylon swings down in turn and its leg runs out. Ends in `Rest`'s first frame. |
| `Deliver` | 3.5 s, once | From touchdown: the legs take the weight, the clamps open, the winches lower the frame 0.9 m to the ground, and the hull rises a little as the load comes off. |
| `Depart` | 8 s, once | The hooks let go and wind in, the clamps close, the fans run up, it lifts, runs its legs in, folds its pylons, tilts its fans and flies off. It ends 32 m up and 91 m away, shrinking only over its last second. |
| `Die` | 2.3 s | A fan fails, it rolls over and falls, and the cargo breaks loose. |

`sky_pavilion_death_fx.glb` holds `Death` (`Flash_Hull`, three fires, twelve pieces of plate, oak and gold, nine puffs of smoke).

## How the game plays the drop

1. **Over the site** `sky_pavilion.gd` plays `Land`; `Rest` carries on while it sinks at the balloon's rate.
2. **Touchdown** (feet on the ground): it stops being a unit, so its housing is freed and nothing targets it, and `Deliver` plays.
3. **Cargo on the ground:** `DepotNetwork.found_keep_site` makes the Keep site. `construction_plan.gd` `stand_set_down` stands `scenes/models/sky_pavilion_site_model.tscn` exactly where the craft's model stood, with no fence, and the Wood and Iron piles go on the scene's `WoodPile` and `IronPile` markers, turned the way the craft faced. So the frame and piles on the ground are where the cargo's were.
4. **Leaving:** the model is moved out of the unit and plays `Depart` alone, from its second frame (the first still shows the cargo, the pose the exporter paints). It frees itself when the clip ends.
5. **Building on:** the Keep's own model starts from nothing and goes up over the rest of the work (`shown_fraction`), so it rises round the frame and its walls close over it.

## In the game

- `scenes/models/sky_pavilion_model.tscn` holds the rig on `character_animator.gd`, with `scenes/models/sky_pavilion_death_fx.tscn` as its death effect.
- `scenes/gameplay/sky_pavilion.tscn` takes the model in its `Visuals` slot at scale 1, with an 8.4 m team marker.
- Selection icon `assets/ui/renders/sky_pavilion.png`, portrait `assets/ui/portraits/sky_pavilion.png`, and the Found Keep tile `sl_produce_sky_pavilion.png` with its cobalt copy in `command_cards/knights/`.
- Rendered check: `tests/sky_pavilion_runtime_check.gd` shoots the lift-off, the flight, the pylons coming down, the frame half way down its cables, the release, the departure, the site, and the Keep at 65% and 85%.

## Rebuilding

```
blender --background --python Blender/Vehicles/SkyPavilion/build/build_sky_pavilion.py
blender Blender/Vehicles/SkyPavilion/SkyPavilion.blend --background --python Blender/Vehicles/SkyPavilion/build/animate_sky_pavilion.py
blender Blender/Vehicles/SkyPavilion/SkyPavilion.blend --background --python Blender/Vehicles/SkyPavilion/build/export_sky_pavilion.py
blender Blender/Vehicles/SkyPavilion/SkyPavilion.blend --background --python Blender/Buildings/Foundry/build/render_review.py -- Blender/Previews/SkyPavilion sky_pavilion turnaround Rest Run Land Deliver Die
Godot --path . --script res://scripts/tools/render_hud_images.gd -- sky_pavilion
Godot --headless --path . -s scripts/tools/make_knights_command_cards.gd
```

## Known limits

- **"Hyper-realistic" here means engineering, not photography.** The detail is in the geometry and the mechanism; the surface is still the game's painted style, like the Knights' other vehicles.
- **Walls through the frame.** The Keep's Build clip raises its walls as one block, so for a moment the block's top cuts through the frame before it covers it. Every Keep site builds this way.
- **Blocked site.** If the site is taken by the time it lands, the frame it lowered is replaced by four crates.
- **Shot down low.** `Die` falls 13.5 m whatever its height, as before, so one shot down while landing sinks into the ground.
- **Leaving in fog.** The departing model is not a unit, so fog does not hide it as it flies off; it keeps the visibility it had when it set down.
- **Lift-off from the Keep.** It is wider than the Keep's roof dock it lifts from.
- **Not played.** Nobody has played with it yet.
