# Spell and placement ghosts

Asked for after the Round 3 play-test (2026-11-29): every spell, the Sentinel's included, and mine laying should show a ghost of the spell while you choose where to cast or place it.

Before, Deploy and building plans had a ghost (`ConstructionPreview`: the footprint and a range ring, green or red). Everything else that waits for a click on the map showed only an icon beside the pointer.

## What shows

While one of these is armed, its ghost follows the pointer over the map:

| Armed | Ghost | Size from |
| --- | --- | --- |
| Mist (Grail Sentinel) | pale blue-white circle | `SpellRules.mist_radius`, 8 m |
| Slow (Grail Sentinel) | violet circle | `SpellRules.slow_radius`, 5 m |
| Stimulus (Grail Sentinel) | gold circle | `SpellRules.stimulus_radius`, 5 m |
| Lay mine (Derailer) | the mine's spot and its orange trigger ring | `MineRules.trigger_radius`, 2 m |
| Launch balloon (Keep) | sky-blue circle where the crates come down | the ghost's `balloon_radius`, 3 m |
| Found Keep (Keep, Sky-Pavilion) | the Keep's footprint, snapped to cells as a plan is, and the new Keep's range | the Keep plan's footprint (10 × 10) and the Keep's `construction_radius` |

- Sizes come from the selected caster's rules, the same numbers the order uses.
- The ghost turns red where the click would be refused, and the reason shows under the pointer's icon. It uses the order's own checks:
  - the Sentinels' `spell_blocker`: no Slow research yet, or not enough reserve;
  - the Derailer's `lay_mine_blocker`, and open ground it can reach;
  - the Keep's `balloon_refusal`: no manifest or crates, too little stock, unexplored land, no open land for the crates;
  - the Keep's `pavilion_refusal`: unexplored land, or a site a Keep can't take.
- It hides over the HUD, and when the command is done or cancelled.
- The checks run when the ghost reaches another cell, and four times a second.

## Where it lives

- `scenes/gameplay/spell_preview.tscn`: every ghost, saved with its meshes and colours, and the shared red materials. Each map with a `ConstructionPreview` also has a `SpellPreview` beside it.
- `scripts/ui/spell_preview.gd`: places, sizes, shows and tints the ghosts from `game.pending_unit_command` and the ground under the pointer.
  - It tints by swapping each mesh's surface material, putting its saved one back after. Setting `material_override` on these meshes makes Godot 4.7 log "Parameter "material" is null".
- `scripts/ui/map_overlay.gd` `draw_armed`: the reason under the pointer's icon.

## Checks

`tests/spell_preview_test.gd` (headless) checks:
- each map with a construction ghost carries the spell ghost;
- Mist, Slow and Stimulus at their radii on the pointer, one ghost at a time;
- Slow red until researched, Mist red on an empty reserve and with no Sentinel;
- the mine's trigger ring, red before Minelaying and on the Keep;
- the balloon's circle, following the Keep's check: red without a manifest or on unexplored land;
- the Keep's footprint and range, red on top of the Keep and green on a site it accepts;
- no ghost for other commands, with no ground point, or once disarmed.
