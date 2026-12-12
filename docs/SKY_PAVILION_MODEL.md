# Sky-Pavilion model

Asked for on 2026-12-10, in the Knights' Arthurian Art Deco Dragon-Fantasy Sci-Fi identity. The Sky-Pavilion (`docs/ROUND3_SKY_PAVILION.md`) is a wyvern skycrane: a small rigid airship with no gasbag that carries a folded Keep. Before this it borrowed the Air Balloon's model at 1.4x.

## The design

- **Why this shape.** From the game camera the Supply Balloon is a round disc. The pavilion is a long winged kite with a dragon prow, so the two are told apart at a glance and the pavilion shows its heading.
- **Hull.** A short, deep dark-obsidian spindle with gold shoulder and belt rails, gold louvers on the flanks and the Starfire Wyvern Express's stepped gold spine crest.
- **Prow.** The train's obsidian-and-gold dragon head at three quarters the size, with amber eyes and throat, behind a pearl-ivory collar.
- **Wings.** Two fixed, swept dragon wings in `team_color_glow` on gold spars, with a scalloped trailing edge.
- **Team colour.** A `team_color` saddle on the hull's back, the wing caps, the tail lantern's crown, the crown's enamel cap, its two rolled standards and a band on each pylon.
- **Lift.** Amber lift lanterns under the wing roots and under the hull (`lift_glow`), and a gilded hexagonal tail lantern.
- **Cargo.** The Keep's pearl-ivory ziggurat crown with amber lancets, held by four gold mooring claws. Its four corner pylons hang from hinge arms at the corners.

Size, in true metres at scale 1: 7.0 across the wings, 7.9 long and 4.1 tall with the pylons down. About 9,400 triangles. Painted material `sky_pavilion_painted_pbr` at 512 px; `team_color`, `team_color_glow` and the amber emissives stay as their own materials.

## Nodes and clips

`pavilion_root` > `airframe_root` > `hull` (with `wing_L`, `wing_R`, `lift_glow`, `tail_lantern`) and `crown` (with `pylon_FL`, `pylon_FR`, `pylon_BL`, `pylon_BR`). The prow faces -Y in Blender; the model scene turns it to face -Z.

| Clip | Length | What it shows |
|---|---|---|
| `Rest` | 3 s loop | Hovering, the four pylons swung down as legs. |
| `Run` | 1.5 s loop | Flying nose down, the pylons folded along the crown's sides like tucked talons. |
| `Land` | 2.5 s, once | Over its site it flares, and the pylons swing down one after another and settle. Ends in `Rest`'s pose. |
| `Depart` | 2.75 s, once | The crown and pylons are gone from the second frame, and the empty wyvern climbs away ahead and shrinks to nothing. |
| `Die` | 2.3 s | It banks, folds its wings and plunges. |

`sky_pavilion.gd` plays `Land` when it arrives over its site, then `Rest` carries on while it sinks to the ground. When the site is set down, the script moves the model out of the unit and plays `Depart` on it alone; the model frees itself when the clip ends. `Depart`'s first frame still shows the cargo, because the exporter paints the model on frame 0, so the game starts it one frame in. `Rest` and `Run` loop (set in `sky_pavilion.glb.import`). `sky_pavilion_death_fx.glb` holds `Death` (`Flash_Hull`, three fires, twelve pieces of plate, ivory and gold, nine puffs of smoke).

## In the game

- `scenes/models/sky_pavilion_model.tscn` holds the rig on `character_animator.gd`, with `scenes/models/sky_pavilion_death_fx.tscn` as its death effect.
- `scenes/gameplay/sky_pavilion.tscn` takes the model in its `Visuals` slot at scale 1. Its team marker grew from 3.2 m to 5 m.
- Selection icon `assets/ui/renders/sky_pavilion.png`, portrait `assets/ui/portraits/sky_pavilion.png`, and the Found Keep tile `sl_produce_sky_pavilion.png` with its cobalt copy in `command_cards/knights/`.
- Rendered check: `tests/sky_pavilion_runtime_check.gd` shoots the lift-off, the flight with its card, the pylons swinging down, the wyvern leaving the half-built Keep site, and the site selected.

## Rebuilding

```
blender --background --python Blender/Vehicles/SkyPavilion/build/build_sky_pavilion.py
blender Blender/Vehicles/SkyPavilion/SkyPavilion.blend --background --python Blender/Vehicles/SkyPavilion/build/animate_sky_pavilion.py
blender Blender/Vehicles/SkyPavilion/SkyPavilion.blend --background --python Blender/Vehicles/SkyPavilion/build/export_sky_pavilion.py
blender Blender/Vehicles/SkyPavilion/SkyPavilion.blend --background --python Blender/Buildings/Foundry/build/render_review.py -- Blender/Previews/SkyPavilion sky_pavilion turnaround Rest Run Land Depart Die
Godot --path . --script res://scripts/tools/render_hud_images.gd -- sky_pavilion
Godot --headless --path . -s scripts/tools/make_knights_command_cards.gd
```

## Not done

- **Crown on the site.** The site shows the Keep's own Build clip at half way, not the pavilion's crown and pylons.
- **Not played.** Nobody has played with the new model yet.
