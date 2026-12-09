# HUD phase 3: command queue

Phase 3 of the approved HUD plan, on branch `feature/command-queue` from main `94a4717`. These are new controls, not recovered design.

## Controls

- **Shift-right-click** adds the right-click order to each selected unit's queue. This uses the same choice of attack, gather, deliver, repair, capture or move as a plain right-click.
- **Shift-click with an armed card command** (Move, Attack, Gather, Repair, Capture) queues it and keeps the command armed for more targets while Shift is held. A plain click or Esc ends it.
- **Letting go of Shift** after queuing puts the command away, and the pointer is plain again (play-test of 2026-12-06). If the mouse button is still down then, the command is put away when the button comes up. A Fell drag finished after Shift is let go still gives its box, as a plain order. Shift pressed and let go with nothing queued leaves the command armed. The same goes for worksites placed with Shift from a truck's Worksite page. Roads, where Shift-click lays a stretch and goes on, and rail stay armed until Esc or a right-click.
- **Deployments** queue too (asked for on 2026-12-06):
  - **A Depot truck's Deploy** Shift-clicked on a site goes behind its orders, and it makes the Depot when it gets there.
  - **Deploy supplies** (Cargo vehicles and trains) and **Pitch Hearth** (the Hearth-Wain), pressed or keyed with Shift held, go behind the vehicle's orders. It deploys where they leave it. With nothing queued it deploys at once, as without Shift.
  - Orders queued after a deploy wait while the vehicle stands deployed, and run once it packs up.
- A **plain order** (right-click, card command, Deliver) replaces the queue.
- **Stop** and **Drop materials** clear the queue.
- Queuing on an idle unit starts the order at once.

## Rules

- `UnitAgent.order_queue` holds `{kind, target, point}` entries. When the unit's order becomes idle, the next entry starts in the same frame.
- When each order counts as finished:

  | Order | Finished when |
  | --- | --- |
  | Move | the unit arrives, or no route exists |
  | Attack | the target dies or can no longer be hit |
  | Repair | the building reaches full health, or the target is lost |
  | Capture | the building is captured, or the target is lost |
  | Deliver | the cargo is unloaded (unless it resumes a gather) |
  | Gather | a trip is delivered, when orders are queued behind it |
  | Mine iron (train) | a load is unloaded at the Depot, when orders are queued behind it |

- **Gather hands over after a trip** (2026-12-03). With nothing queued behind it, a gather loops between the source
  and the drop-off while the source lasts, as before. With orders queued behind it, the worker finishes the trip it
  is on, delivers the load, and goes on to the next order. This holds for every gatherer (Deforesters, Forester
  Maidens and Farmers; delivering to a crate or a selected Cargo vehicle too) and for a mining train. Until then the
  queue waited for the whole source to run out, so nothing queued behind an Iron Mine ever ran. A Farmer on a
  raided Farm with orders queued goes on to them rather than waiting by the Farm.
- Entries whose target is gone, or that the unit refuses, are skipped.
- **Out of fuel** pauses the queue without dropping it. It resumes once the vehicle has refuelled.
- Assigning a supply route clears a Cargo vehicle's or Train's queue. Repeating routes never go idle.

**Code:** `_gather_on()` in `unit_agent.gd` decides after each delivery (`_return_cargo`, `_deliver_to_crate`);
the train's `unloading` stage in `train.gd` does the same. `command_mine` no longer clears the queue: a plain order
has cleared it already, and one started from the queue keeps the orders behind it.
`tests/temple_of_science_test.gd` checks a train with a move queued behind its mining.

## Queue path

- A selected unit's orders show as a yellow dashed line on the ground. It runs from the unit through its current destination and then each queued destination in order. It replaced the numbered disc markers on 2026-11-15.
- It is drawn for selected player units with an order, including a single order with nothing queued, which shows the line to its destination. The line shortens as the queue advances and goes when the unit is idle or deselected.
- The HUD's map overlay draws it (`queue_lines()` in `map_overlay.gd`), in screen space beside the dashed Cargo route lines, so it is drawn over models and stays visible. The old `WaypointMarkers` node and `waypoint_marker.tscn` are removed.

## Fix included

- An idle or manually driven Cargo vehicle or Train ticked fuel twice per frame (once itself, once in `UnitAgent`), so it refuelled at double the configured rate. `_skip_fuel_tick` now prevents the second tick.
- A regression check measures 5 coal per second; it read 10 per second before the fix.

## Validation

- `tests/command_queue_test.gd` (headless) checks:
  - starting immediately when idle, Shift-right-click through `issue_order`, order sequencing, reaching each waypoint, and finishing;
  - plain replacement and Stop;
  - attack finishing on a kill, freed targets being skipped, and a gather handing over to the queued order after one
    delivered trip (and looping when nothing is queued);
  - Shift card orders staying armed;
  - out of fuel pausing and then resuming;
  - a route assignment clearing the queue;
  - the dashed path's points, a path for a single order, and no path for an idle or stopped unit;
  - the Cargo refuel rate.
- `tests/deploy_queue_test.gd` (headless) checks a Cargo vehicle and a Depot truck. The vehicle gets a move, a Shift Deploy supplies, then a move. It deploys where the first move leaves it, and the second move waits until it packs up. With nothing queued, Shift-Deploy deploys at once. The truck gets a move, then Deploy Shift-clicked on a site, and makes the Depot. The code is the `deploy_supplies` entry in `run_order()` and `_start_next_order()` (`unit_agent.gd`), and the Deploy supplies button in `skirmish_hud.gd`.
- `tests/queue_cursor_test.gd` (headless) sends real Shift and mouse events through `Input`. It checks that Shift-clicks keep Move armed, that letting go of Shift puts it away and keeps the queue, and that Shift alone does not. It also checks Shift let go with the button down, and a Fell drag queued with Shift or finished after Shift is let go. The code is `_queued_armed` and `_end_queued_arming()` in `skirmish.gd`.
- `tests/command_queue_runtime_check.gd` (rendered) uses a real selection click and three real Shift-right-clicks. Its screenshots are `queue_path` and `queue_progress`.
- Needs a human playtest.
