# Fell

The playtest of 2026-11-17 asked for a way to clear trees with Infantry without carrying the wood home. Since 2026-12-11 the forest is felled in stands of 2 × 2 cells (docs/FOREST_STANDS.md): where this page says a tree or cell, a whole stand falls.

- **The command:** Fell (F) on the Infantry card, and on any unit that can gather. Click a spot, or drag a box, on the map; the minimap takes a click.
- **A click:** the workers fell a roughly straight lane to the spot: the unbroken trees on the grid line from the worker to it, between the spot and the open ground on the worker's side. A spot on a coal seam, a lake or open ground walled in by trees gets the lane up to its edge. Then they fell the stand clicked, and nothing round it.
- **A box:** dragging circles every stand whose middle is inside the box on screen, and the workers fell exactly those, nearest first (docs/FOREST_STANDS.md). A stand with no walk to it gets a lane of its own.
- **No path search:** the lane is the grid line, not the fewest trees, so it is cheap to work out again after each tree. A worker that cannot walk to the lane's first tree cuts every tree on the line instead; if that fails too, the cell is given up and the worker stops with "Trees unreachable" at the end.
- **The wood** is left where it falls: they carry nothing, keep any load they already have, and never walk to a Depot. They stop with the state "Felled", or "Trees unreachable" if a cell they gave up still stands.

## Many workers

The play-test of 2026-12-06 found that a Fell order for many workers stalled the game for a moment, and that some of them stopped work while trees were left.

- **Waiting for room:** a one-cell lane has room at its end for only a few workers. A worker that cannot walk to its tree while others on its side are felling or gathering within reach of it waits for room ("Waiting to fell"). It picks again a second later (`FELL_WAIT_SECONDS`) plus its next turn, instead of giving the trees up. It gives a tree up, as above, only when nobody is at work there.
- **Spreading out:** in a box, and in the patch round a clicked spot, a worker takes the nearest tree that no other worker is felling or making for. When every tree is taken, it takes the nearest one.
- **Taking turns:** the order itself picks no trees. Workers sent together pick their trees and look for their way in turn, over `FELL_TURNS` (16) turns `FELL_TURN_SECONDS` (1/60 s) apart: a turn a frame at 60 frames a second, so 80 workers pick 5 a frame. The nearest tree is found ring by ring outward from the worker, not by reading the whole box. The same turns spread out the workers that look again later: those that found no room together, and those stopped on their way by others ("Waiting for route"), each plan again on a turn of their own rather than all in one frame.
- **A box found empty:** the workers sent to a box share one list of its stands, and a felled stand is struck off it for all of them, so once the box is clear the list is empty and they stop without looking through it. (Until 2026-12-11 the first to find a box empty noted it on the ground, `fell_cleared`.)
- **Measured** on Two Lakes, before and after:

  | Order | Before | After |
  | --- | --- | --- |
  | 40 workers, 16-cell box: the order's frame, then the next | 7.8 ms, then 17.8 ms | 0.4 ms, then 3.3 ms |
  | 40 workers, 16-cell box: the worst frame of the job | 17.8 ms | 5.4 ms |
  | 40 workers, 16-cell box: workers ending "Trees unreachable" | 39 (the box was cleared) | none |
  | 20 workers, one spot: workers stopping while the spot still stood | 12 to 18 | none |
- **Second pass:** the play-test of that build found Fell "still a little slow sometimes". The order itself took 0.4 to 0.8 ms. In the drawn game, frames in which workers picked trees or trees fell cost under 1 ms more than the frames between, and 40 workers felling cost a frame about what 40 walking did. What was left was frames in which many workers searched at once, and a worker that could stand still for good:
  - **Just out of reach:** a worker that stopped part-way across a cell for one tree could be just out of reach of the next while the cell's centre was in reach. It planned an empty walk every half second and stood "To fell" for good. It now walks to the centre (docs/PATHING.md).
  - **Turns:** the turns were 1/30 s apart, so at 60 frames a second every other frame took two. They are now 1/60 s apart, and waits and stopped walks take turns too (above).
  - **The last tree:** every worker sent to a box searched the whole box in the frame its last tree fell. The box is now noted as empty once.
  - **Measured** headless on Two Lakes at 60 frames a second, the workers' own work in a frame, before and after:

    | Order | Before | After |
    | --- | --- | --- |
    | 80 workers, 20-cell box: heaviest frame while they pick their first trees | 10.4 ms | 5.6 ms |
    | 80 workers, 20-cell box: heaviest frame of the job | 10.5 ms | 5.9 ms |
    | 80 workers, 20-cell box: frames over 8 ms | 9 | 0 |
    | 40 workers, 30-cell box: frames over 4 ms | 14 | 5 |
    | 40 workers, one spot: workers standing "To fell" for good | 1 | none |
    | Nine boxes and spots on Two Lakes and Balanced: game time to finish them all | 774 s | 748 s |
- **Queueing:** Shift queues Fell like the other orders.
- **Nothing to fell:** a click with no trees on the line or round the spot says "Nothing to fell: the way there is already open."; an empty box says "No trees to fell in that box." Both keep the command waiting.

## Autocast

Asked for on 2026-11-18.

- **Switching it:** right-click the Fell card to switch autocast on or off for the selected Infantry. When it is on for all of them, the card shows **AUTO**. It is off by default.
- **What they do:** an Infantry with autocast on, left idle with no orders, fells the Forest within `autocast_fell_radius_cells` (4) of the spot where it was left, one stand at a time, nearest first. A stand it cannot walk to gets a Fell lane, which stays inside that circle. As with Fell, it keeps no wood.
- **Staying put:** it works round that spot, not round wherever felling takes it, so it does not wander into a forest. When the circle is clear it stays idle.
- **Moving it:** an order moves the spot. When the unit is next left idle, it fells round the new place.
- **Unreachable trees:** after one it cannot reach, it waits 10 seconds before trying again.
- **Enemies first:** an idle unit with an enemy in range fights rather than fells.

## Provisional

- A click fells only the stand clicked (2 × 2 m) at the end of its lane, which keeps lane cuts narrow while clearing a small pocket at the target.
- The axe card (`assets/ui/command_cards/sl_fell.png`) is a stand-in drawn in code by a scratch script, not final art.

## Code and checks

- The lane: `scripts/terrain/fell_lane.gd`. `command_fell`, `_fell_target`, `_next_fell` and `_fell` in `scripts/gameplay/unit_agent.gd`; `order_fell`, `order_fell_box`, `fell_box_stands` and the Fell drag in `scripts/gameplay/skirmish.gd`.
- `tests/fell_test.gd` (headless): the patch is cleared, no wood is kept, the worker never walks home, a deep cell and a seam get lanes, a box is cleared, the messages, and the card and the F key.
- Many workers: `_fell_crowded`, `_fell_taken`, `_fell_delay`, `_fell_turn`, `FELL_TURNS` and the shared `_fell_stands` list in `unit_agent.gd`; the walk to a cell's centre in `_route_to_standing`. `tests/fell_crowd_test.gd` (headless, Two Lakes) checks them with 20 workers:
  - the order picks no trees, and the first frame only a turn's worth;
  - sent to one spot, no worker stops while it stands, some wait for room, workers that begin to wait in one frame look again on different turns, and all end "Felled";
  - sent to a box, each picks within its turn, they pick at least 15 different trees and clear it, all "Felled", and the box is noted as cleared.
- `tests/fell_test.gd` also puts a worker off its cell's centre, just out of reach of a tree, and checks it walks in and fells it.
- Autocast: `fell_autocast`, `set_fell_autocast` and `_auto_fell` in `unit_agent.gd`; `autocast_fell_radius_cells` in `harvesting_rules.gd`; `toggle_fell_autocast` in `skirmish_hud.gd`; the `Fell/Auto` badge in `skirmish_hud.tscn`. `tests/rally_autofell_test.gd` checks it.
