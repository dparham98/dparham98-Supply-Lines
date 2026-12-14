# Foundry model

Refurbished on branch `art/cyborg-ring-crucible-foundry` as **The Ring-Crucible Smelter**, strictly matching the Cyborg faction's brutalist dieselpunk military-cybernetic identity (Barracks, Tank Factory, Depot, Generator) while establishing an unmistakable circular/radial RTS top-down silhouette distinct from the rectangular Barracks and Tank Factory. It researches the Cyborgs' Infantry and Vehicle weapon and armour upgrade lines (`docs/UPGRADES.md`).

## The model

Since 2026-12-13 the model is Gemini's photoreal rebuild (`Blender/Buildings/Foundry/build/photorealistic/`), with the same parts, names, footprint and clip timings: about 43,000 triangles in `Foundry.blend`, thinned at export to about 15,000.

- **Size.** True scale in metres. The chamfered concrete-and-steel plinth fills `5.90 × 5.90 m` of the `6 × 6` footprint. The twin rear exhaust stacks reach `4.86 m`.
- **Facing.** The front hazard-striped armor-slab roller conveyor faces `-Y` in Blender (`+Z` in Godot, toward the default RTS camera).
- **Budget.** About 15,000 triangles after `export_foundry.py`'s `reduce_for_game` (flat faces merged, then each architectural part collapsed to 30%; the molten metal, arcs and smoke keep all of theirs), baked at export via `painterly_bake.py` (`cyborg` faction profile) into `foundry_painted_pbr` (albedo, ORM, normal) while preserving `team_color`, the embossed black-and-crimson Cyborg Wolf-Fang emblem (`hall_fang`), emissive molten/arc/optic slots, and `fdy_smoke`.

The parts (object names in `foundry.glb`):

- `plinth`: chamfered concrete-and-steel base with black-and-yellow hazard curbing, drainage grilles, steel maintenance steps, corner anchor bollards, and stacked rolled tank-armor plates.
- `crucible_ring` and `crucible_melt`: massive central riveted gunmetal smelting cauldron ringed with copper induction bands and structural ribs, holding a bubbling molten-iron bath with floating dark slag crust.
- `arm_1_base`/`arm_1_upper`/`arm_1_fore` through `arm_3_*`: three radial 2-joint articulated cybernetic electric-arc electrode arms carrying stacked white ceramic high-voltage insulators, copper power busbars, glowing crimson rotary joint optics, `team_color` shoulder armor plates, and 3-prong electric-arc claws plunging over the cauldron (`arc_sparks_1..3` burst under each claw during `Research`).
- `conveyor_chute`, `slab_1`, and `slab_2`: front hazard-striped discharge hood and 7-roller steel conveyor ejecting freshly cast glowing armor slabs.
- `blockhouse`, `hall_fang`, `stack_1`, and `stack_2`: rear-left weathered olive-charcoal armored exhaust bunker with glowing orange heat louvers, copper conduits, a canted `team_color` roof shield bearing the embossed black Cyborg Wolf-Fang emblem (`Drone.blend` `faction_fang` with `sensor_red` eye), and two detachable finned exhaust stacks venting `smoke_1`..`smoke_9` (`metadata/not_selectable = true` in `foundry_model.tscn`).

`foundry_death_fx.glb` follows the Depot's pattern since Gemini's update: `Flash_Foundry` (a 14-point blast star at the cauldron), flying sparks, thrown plates and rubble, with no mesh fire or smoke. The fire, smoke, embers and scorch come from the game's volumetric shaders (`scripts/components/depot_destruction_vfx.gd`, preset `foundry`, on `foundry_death_fx.tscn`).

## Clips (24 fps)

| Clip | Length | Use |
|---|---|---|
| Idle | 4 s loop | Gentle hydraulic breathing on all three 2-joint cybernetic electrode arms, simmering molten cauldron swell, and thin smoke from the twin exhaust stacks. |
| Research | 4 s loop | Plays while an upgrade is researched. All three 2-joint arms perform a staggered wind-up, forceful plunge into the molten iron cauldron, and electric-arc spark burst (`arc_sparks_1..3`), heaving the molten bath while freshly cast glowing armor slabs roll continuously down the front conveyor and heavy smoke rises from both stacks. |
| Build | 4.2 s | Scrubbed by construction progress: chamfered plinth, central crucible ring, rear blockhouse & Cyborg Fang, conveyor chute, twin stacks, electrode arm bases, upper booms and forearms unfolding into position, molten fill, and slabs. |
| Die | 2.7 s | Catastrophic cauldron meltdown: core flash and volcanic molten geyser erupt straight out of the ruptured tilting cauldron, all three cybernetic arms undergo staggered hydraulic recoil whips and catastrophic outward blowout, the rear blockhouse buckles as both exhaust stacks snap off and topple opposite ways, glowing molten slag floods the concrete pad with flying armor plates and smoke plumes, and the wreck sinks 5 m from 1.8 s. `foundry_death_fx` plays `Death` on the same timeline. |

`Idle` and `Research` loop through `_subresources` in `foundry.glb.import`.

## In the game

- `scenes/models/foundry_model.tscn` instances `foundry.glb` as `Rig` and runs `scripts/components/research_rig.gd`. `show_research(active)` blends between `Idle` and `Research`.
- `TeamPaint.apply` repaints every `team_color` surface: the canted roof Fang shield, the three electrode pylon shoulder armor plates, and the upper stack identification bands.
- `scenes/gameplay/foundry.tscn` takes the model in its `Visuals` slot.
- Selection icon: `assets/ui/renders/foundry.png`. Portrait: `assets/ui/portraits/foundry.png`. Build card: `sl_build_foundry.png`. All come from `render_hud_images.gd -- foundry`.

## Rebuilding

```
blender --background --python Blender/Buildings/Foundry/build/photorealistic/build_photorealistic_foundry.py
blender Blender/Buildings/Foundry/Foundry.blend --background --python Blender/Buildings/Foundry/build/export_foundry.py
Godot --path . --script res://scripts/tools/render_hud_images.gd -- foundry
```

Gemini's `build_photorealistic_foundry.py` builds and animates the model with the other scripts in `photorealistic/`; the saved `Foundry.blend` is the working copy. `building_kit.py` stays in `build/` for the Forge, which shares it.
