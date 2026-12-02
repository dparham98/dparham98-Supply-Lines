# Round 3 play-test fixes

Asked for on 2026-11-29, after playing the Round 3 Knights exercise. These changes sit on top of the Round 3 stack: item 7's branch, with item 1 merged in.

## Keep storage: 2,000 in all

- **What was wrong:** Foresters stood at the Keep, holding their iron, once its Iron and Wood reached 1,400. That was item 4's Depot ceiling, which also applied to Keeps. The exercise Keep started at 1,200, so iron stopped after about 200.
- **Ceiling:** a Keep's ceiling is its whole store. It holds 2,000 of everything together: Food, Iron, Wood and Coal (`DepotRules.keep_storage_capacity`, `assets/economy/depot_rules.tres`).
  - At 2,000, every drop-off waits beside it until some is spent.
  - A Depot kept its 1,400 ceiling of Iron, Wood and Coal within its own storage until 2026-12-01; it has none now (docs/ROUND3_CYBORG_ECONOMY.md).
  - `depot.gd` has `raw_ceiling()` (0: none), `raw_ceiling_label()`, `holds_dropoff()` and `default_storage_capacity()`; `keep.gd` overrides `raw_ceiling()` and `default_storage_capacity()`.
  - The first fix (2,000 of Iron and Wood only, on a larger store) was changed on 2026-11-29, after the next play.
- **Message:** the holding worker's state names what is full, for example "Keep full: all resources at its 2000 ceiling · holding iron".
- **On screen:**
  - A Keep's storage panel reads its total against 2,000, for example "1,500 / 2,000", and adds "Full: drop-offs wait here until some is spent." once full.
  - The warning is a saved label in `scenes/ui/skirmish_hud.tscn` (`StoragePanel/Storage/Full`).
  - A Depot's panel had a **Ceiling** row under its bar ("Ceiling · Iron, Wood and Coal", "900 / 1,400", a thin bar) until its ceiling was dropped on 2026-12-01.
- **No Energy on a Keep:** a Keep's storage panel no longer lists Energy, and its crate page has no Energy crate.

## Warhounds hunt only Forester Maidens

- The Warhound attacks Forester Maidens and nothing else: no other unit and no building. This is `UnitStats.prey`, set to `[forester_maiden]` in `assets/units/warhound.tres`; empty means anything.
- `unit_agent.gd` `hunts()` decides it. `weapon_for` and `fires_at` refuse anything else, so the Warhound never picks it as a target, idle or attack-moving.
- An attack order on anything else makes it run to the target instead, with the notice "Warhounds attack only Forester Maidens."
- It still bites on the run (`docs/MELEE_PURSUIT.md`), which now matters against a Forester who runs.

## Forester Maidens run when attacked

This replaces "the Forester Maiden fights back" from item 2 (`docs/ROUND3_UNIT_STATS.md`).
- **When:** a Forester hit by a hostile on any order but an attack runs. That covers idle, gathering, felling, building, carrying, moving and farming. On an attack order she stands and fights.
- **Where:** to the Keep or pitched Hearth-Wain whose range she stands in, within 6 m of it (`farm_raid_shelter_distance`). With none, she runs `flee_distance` (16 m) straight away from what hit her.
- **After:** once nothing has hit her for `flee_seconds` (5 s), she goes back to the work she left, else stands idle. Hit again while she shelters, she runs on.
- The numbers are on `assets/units/forester_maiden.tres`. The code is `provoked_by`, `_flee_order` and `_flee_done` in `unit_agent.gd`. The retaliation code (`retaliate_seconds`, `_retaliates`) is gone.

## Repair: the Cyborgs repair every unit, the Knights don't repair

- **Knights:** Forester Maidens no longer repair (`can_repair = false` on `forester_maiden.tscn`). Keeps and Hearth-Wains pay for no repairs.
  - This drops item 1's Wood-and-Iron Keep repair (`repair_wood`).
  - Farms and Houses can't be repaired.
- **Cyborgs:** a Deforester repairs every unit of yours, not only vehicles: Deforesters, Grenadiers and Scouts too.
  - Right-click a damaged one, or use the Repair card.
  - The rate and cost are as for vehicles: 10 HP a second for 2 E and 1 I, from a Depot or deployed Cargo truck covering both. A unit never repairs itself.
- A Railhead is repaired from the Depot or deployed Cargo truck that covers it.
- The code is `EngineeringWork.repairable`, `pays_for_repair` and `payer_for`, plus `skirmish.gd` `pick_unit_to_repair`.

## Dragons keep their room

- **What was wrong:** every unit holds the single 1 m cell it stands in. A Dragon's model is about 3.6 m across, so Dragons packed into neighbouring cells walked into each other and stood inside each other.
- **Room:** `UnitStats.body_cells` (2 for the Azure Dragon) is the cells a big unit keeps clear round its own. It holds them while it stands idle or fires where it stands, and looks again every half second for cells its neighbours have left.
  - Other units then stop at least 3 m off and path round it.
  - It lets go of its room before it plans a route or moves, since claimed cells are closed to every route search.
- **Spread goals:** when two or more Dragons are sent to one point, by right-click or the Move card, `skirmish.gd` `spread_goals` gives each its own spot. The spots are on a grid 5 m apart round the point, nearest Dragon in the middle.
- Other units are unchanged.

## Groups settle where they're sent

- **What was wrong:** a group sent to a point all went to the point itself. A unit counts as there within 1.5 m of it, and only 9 cells lie that close.
  - The rest re-planned every half second to the open cell nearest the point, which kept changing as others arrived. They ran round each other and never stopped: in a test of 16, half were still "Waiting for route" after 30 s.
- **Now:** two or more units sent together, by right-click, Move or Attack on open ground (attack-move), each get their own cell round the point (`skirmish.gd` `spread_goals`).
  - Cells are taken nearest the point first, the unit nearest the point first.
  - Small units keep a free cell between them.
  - Big units (the Dragon's room) are placed first, 5 m apart.
- **Taken goals:** a unit already standing on the open cell nearest a goal that another unit holds stops there (`unit_agent.gd` `_settled_near`).
- **Result:** in the test, 16 Infantry settle in about 8 s, each on its own cell, and stay put.

## Hover shows the selection marker

- **What was wrong:** hovering a unit drew an ellipse sized from its whole model's screen box. On a Dragon that was huge.
- **Now:** hovering draws the rim of the unit's own selection marker, the rounded shape on the ground under it, at its size and facing. It is white for yours and red for others'. This is `map_overlay.gd` `marker_outline`; a unit without a marker keeps the old ellipse.
- **Play-log errors fixed:**
  - Hovering a just-built construction plan raised script errors: it had left the plans group but was still on screen. Now `is_plan()` handles it.
  - A hovered unit that was freed raised cursor errors. It is now dropped.

## Checks

`tests/round3_playtest_fixes_test.gd` (headless) covers:
- the Keep's 2,000 in all (Food and Coal counted), the Forester's message, the panel's / 2,000 and warning, the missing Energy, and a Depot with no ceiling and no warning;
- the Warhound leaving a Deforester alone, being refused one and biting a Forester;
- a Forester running to the Keep and going idle, and running from her mine and going back to it;
- the Dragon's room, spread goals, two Dragons arriving 5 m apart;
- the hover outline matching the marker;
- 16 Infantry sent to one point settling on their own cells and staying put, and a unit sent onto a held cell stopping beside it.

These tests were updated:
- `tests/stage3_bugfixes_test.gd`: no Knights repair; the Warhound ignores a Scout and runs down a Forester who runs.
- `tests/tiered_vision_and_dragon_test.gd`: the Forester runs rather than fighting back.
- `tests/vehicle_repair_test.gd`: a Deforester repairs a Deforester.
