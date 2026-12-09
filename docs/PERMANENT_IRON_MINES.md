# Permanent Iron Mines

Asked for on 2026-12-03: Iron Mines can no longer be built or destroyed. That freed A on the Build page, so the
Build page's keys changed as well.

## Rules

- **Part of the map.** Every iron field and mine site on the shipped maps has an Iron Mine from the start. None can
  be planned, built or rebuilt: the Build page has no Iron Mine tile, the Worksite page drops it too, and a plan
  for one is refused with "Iron Mines are part of the map…".
- **Cannot be destroyed.** No damage reaches an Iron Mine: not shots, not splash, not forced fire (the Attack card no
  longer takes one as a target). It shows no health anywhere (asked for on 2026-12-06): no health bar over it on the
  map, even selected or with Alt held, none on its label or hover card, and its panel says *Part of the map* where the
  health would be, and that it cannot be destroyed.
- **Still shared.** Any side gathers from it, as before (docs/HARVESTING_BATCH.md). The Gather card on bare ore
  near a mine gathers at that mine.
- **Coal Mines are unchanged.** They are the same building on a coal seam (docs/COAL_MINES.md): still built from the
  Build page, still destroyed.

## Maps

- **Two Lakes** (the main map) already had a mine on each of its 20 mine sites.
- **Balanced** had starter mines on the two start fields only. Mines now stand on the safe and exposed expansion
  fields too (`Mine01`–`Mine04`).
- **First Contact** (`resource_skirmish.tscn`) and the Arthurian test map (`arthurian_skirmish.tscn`) had one mine on
  nine fields. Mines now stand on the other eight (`Mine01`–`Mine08`).
- On an ore field a mine used to hold only its 2 × 2 footprint's iron (1,000), and more were built for the rest. With
  no more building, each ore-field mine holds its whole field's iron through `site_reserve` (for example 10,500 for
  a Balanced start, 7,500 for an expansion). Mine sites keep their Round 3 tiers.

## Keys

| Build page tile | Before | Now |
| --- | --- | --- |
| Foundry (Cyborgs) | O | **F** |
| Academy (Knights; the `Chapterhouse` node) | H | **A** |
| House (Knights) | U | **E** |
| Iron Mine (hidden while mines are permanent) | A | I |

The Knights' Farm keeps F: the Foundry is the Cyborgs', so the two are never on one page. The Forge keeps O.

## Code and checks

- `permanent_iron_mines` on `EngineeringRules` (`assets/economy/engineering_rules.tres`), on by default. Off brings
  back the Iron Mine tile, plans and damage; the checks that build or destroy Iron Mines switch it off.
- `iron_mine.gd`: `permanent()` (an iron mine while the rule holds); `take_damage` ignores damage then.
- `CombatResolver.lasting()` keeps `can_hit` and `can_force` off it.
- `depot_network.gd`: `queue_plan` and `construct_production` refuse `iron_mine` (`PERMANENT_NOTICE`).
- `skirmish_hud.gd`: `refresh_global_menu` hides the Mine tile; the mine panel's wording, and no health bar.
- `map_overlay.gd`: `seen_health()` gives null for it, as for a thing without health, so no bar or hover-card health.
- `skirmish.gd`: the Attack card skips it; the Gather card on ore takes the nearest mine (`iron_mine_near`).
- Keys in `project.godot` and `scripts/tools/setup_command_actions.gd`.
- `tests/permanent_iron_mines_test.gd` (headless): every iron field on the four maps has a mine holding its iron;
  no tile, plan or build; no damage or targeting; no health on its panel, over it or on the hover card; a Coal Mine
  still placed and destroyed; the rule switched off, which brings its health back; the Build page keys.
