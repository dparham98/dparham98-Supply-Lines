# Forge model

Redesigned on branch `art/art-deco-forge` as **The Arsenal Bastion**, matching the Arthurian Knights' **Arthurian Art Deco Sci-Fi** architectural identity (Keep, Wyrm-Chariot, Sovereign Crates, Sovereign Marquetry Roads) and Option B team-color discipline. This is the Knights' weapons, space-armor, and war-tech upgrade foundry (`docs/UPGRADES.md`, `docs/ROUND3_KNIGHTS_COAL.md`) researching Arms I–III, Mail I–III, Slow, Sundering Lances, and Forest Camouflage.

## The model

- **Size.** True scale in metres. The stepped obsidian-and-ivory plinth fills `5.96 × 5.96 m` of the `6 × 6` footprint. The left thermal blast-tower reaches `5.40 m`.
- **Facing.** The grand armored ordnance gate, coal Stoke Brazier alcove, and flanking guardian dragon statues face `-Y` in Blender (`+Z` in Godot, toward the default RTS camera).
- **Budget.** About 22,700 triangles, baked at export via `painterly_bake.py` into `forge_painted_pbr` (albedo, ORM, normal) while preserving `team_color`, `team_color_shadow`, `team_color_glow`, emissive furnace/fire materials (`frg_fire`, `frg_amber_glow`, `frg_core_hot`), and `frg_smoke` (8 materials total).
- **Asymmetric 3-Mass Silhouette.** Enclosed futuristic foundry & ordnance-sintering facility with zero medieval smithy shed/anvil tropes, clearly distinct from the symmetrical Keep and Chapterhouse at RTS play-zoom.

The parts (object names in `forge.glb`):

- `plinth`: stepped obsidian and pearl-ivory base, dark slate courtyard pavers, front stone steps, and a warm honey-oak & charred-ebony timber marquetry loading apron (honoring the 60 Wood cost).
- `blast_tower`: tall stepped obsidian-and-gold Art Deco thermal blast-tower on the left wing with flush skyscraper setback fins, glowing `team_color_glow` corner energy flutes, recessed molten-amber furnace louvers, and an integrated front-left octagonal coal **Stoke Brazier** cauldron.
- `hall_body`: enclosed stepped obsidian fabrication hall strapped with four fluted pearl-ivory Art Deco buttress ribs, Option B `team_color` roof and cornice chevron bands, upward-fanning golden Art Deco sunburst thermal louver windows, twin arched bronze coolant manifolds crossing the front terrace, and a recessed armored ordnance blast-door crowned by a winged space-knight visor crest.
- `reactor_turret`: right-wing hexagonal ballistics and armor-sintering bastion with inlaid `team_color` chevron facets and a crown of 8 obsidian-and-gold radiator fins.
- `reactor_core` and `reactor_pulse`: rotating gilded thermal-reactor core and orbiting 3-vane plasma-tempering crown inside the right turret.
- `tower_damper_L` / `tower_damper_R`: hinged Art Deco brass thermal exhaust dampers on the upper blast-tower.
- `dragon_statue_L` / `dragon_statue_R`: two sculpted bronze-and-gold Art Deco guardian dragon statues perched on stepped pearl-ivory/obsidian pedestals with `team_color` heraldic shield plaques flanking the front entrance.
- `ordnance_crates`: two miniature Sovereign Art Deco ordnance/armor crates on a timber loading pallet on the front-right apron.
- `brazier_fire`, `chimney_glow`, and `smoke_1`..`smoke_8`: multi-tongue coal brazier flames, chimney stack glow, and 8 smoke puffs (`smoke_1`..`smoke_8` carry `metadata/not_selectable = true` in `forge_model.tscn`).

`forge_death_fx.glb` holds `Flash_Forge`, `fx_fire_1..6`, `fx_smoke_1..8`, and `fx_debris_1..14` (obsidian, pearl-ivory, brass, and bronze chunks).

## Clips (24 fps)

| Clip | Length | Use |
|---|---|---|
| Idle | 4 s loop | Calm coal brazier embers, slow reactor core rotation, subtle chimney glow, and two light smoke puffs. |
| Research | 4 s loop | Plays while an upgrade is researched. The sintering reactor core spins and pulses with its 3-vane plasma crown, the blast-tower thermal dampers pump rhythmically, the coal brazier and chimney throat roar, and heavy smoke rises from the stack. |
| Build | 4.2 s | Scrubbed by construction progress: plinth, hall, blast-tower, hexagonal turret, reactor core lowering in, dampers, guardian dragon statues descending onto their pedestals, ordnance crates, and brazier ignition. |
| Die | 2.7 s | The hall, blast-tower, and hexagonal turret buckle, the reactor core and dampers blow outward, the guardian dragon statues topple, and the wreck sinks 5 m from 1.8 s. `forge_death_fx` plays `Death` on the same timeline. |

`Idle` and `Research` loop through `_subresources` in `forge.glb.import`.

## In the game

- `scenes/models/forge_model.tscn` instances `forge.glb` as `Rig` and runs `scripts/components/research_rig.gd`. `show_research(active)` blends between `Idle` and `Research`.
- `TeamPaint.apply` repaints `team_color` (cornice chevrons, roof inlays, turret panels, statue shield plaques, crate bands), `team_color_shadow`, and `team_color_glow` (blast-tower corner energy fins, visor/gate core, dragon chest diamonds, reactor crown vanes).
- `scenes/gameplay/forge.tscn` takes the model in its `Visuals` slot.
- Selection icon: `assets/ui/renders/forge.png`. Portrait: `assets/ui/portraits/forge.png`. Build & Brazier cards: `sl_build_forge.png`, `sl_stoke_brazier.png` (and their cobalt copies in `assets/ui/command_cards/knights/`). Generated by `render_hud_images.gd -- forge forge_brazier` + `make_knights_command_cards.gd`.

## Rebuilding

```
blender --background --python Blender/Buildings/Forge/build/build_forge.py
blender Blender/Buildings/Forge/Forge.blend --background --python Blender/Buildings/Forge/build/animate_forge.py
blender Blender/Buildings/Forge/Forge.blend --background --python Blender/Buildings/Forge/build/export_forge.py
Godot --path . --script res://scripts/tools/render_hud_images.gd -- forge forge_brazier
Godot --headless --path . --script res://scripts/tools/make_knights_command_cards.gd
```

Animation helpers come from `Blender/Buildings/Foundry/build/building_kit.py`. Set `SL_BUILDING_KIT` to use another copy.
