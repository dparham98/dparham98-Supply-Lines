# Follow

Asked for on 2026-12-06: "the ability to move command a unit onto another unit, which would have the effect of making that unit follow the other one."

## How to give it

- **Move onto a unit.** Press Move (M), then click a unit instead of open ground. The unit can be one of yours, or an enemy you can see.
- **Right-click one of your own units.** The other selected units follow it.
  - Right-click on an enemy still attacks it.
- **Other orders still take priority.** Right-click keeps the order it gave before when there is one for that unit:
  - Deforesters repair a damaged vehicle.
  - Grail Sentinels heal the wounded.
  - Foot units board a train at a station.
  - Workers deliver to a deployed supply vehicle.
- **When nobody follows.**
  - A unit never follows itself. Right-clicking the only selected unit moves it to the ground under it, as before.
  - Rail trains never follow.
  - A click on the minimap only moves, because minimap clicks land near markers rather than on them.
- **Shift queues it**, like any other order.

## What the follower does

- **Keeps up.** It walks to the unit and stops within 3 m of it (`FOLLOW_REACH`). When the unit moves 2 m or more from where the follower last aimed (`FOLLOW_REPLAN`), it plans its way again, even mid-walk.
- **Defends itself while waiting** beside the unit, firing at enemies in range as an idle unit does. It does not chase them.
- **Goes on to queued orders.** With orders queued behind the follow, it goes on to the next one once it has caught up. Otherwise it follows until it is given another order.
- **Stops when the unit is lost.** The follow ends when the unit dies, boards a train, or, for an enemy, goes out of sight. The follower's state then reads "Follow ended · unit lost".
- **Shows on the map.** The order's line on the map runs to the followed unit, like the line for an attack.

Vehicles follow too. Cargo vehicles and Depot trucks run the follow through the same order code as foot units.

## Code

- `scripts/gameplay/unit_agent.gd`:
  - `command_follow` gives the order.
  - `_follow_order` and `_refollow` keep the unit following.
  - `_follow_valid` decides when the order ends.
  - The `"follow"` order kind is in `run_order`, `_start_next_order` and `_resume_entry`.
- `scripts/gameplay/skirmish.gd`:
  - `follow_pick` picks the unit to follow.
  - The armed Move click is in `issue_card_order`, and the right-click is in `issue_order`.
- The Move tile's hint in `scenes/ui/skirmish_hud.tscn` mentions following.

## Validation

`tests/follow_test.gd` (headless) checks:
- a follower keeping within reach over two walks;
- both clicks;
- a right-click on an enemy still attacking it;
- the minimap move;
- a queued move after catching up;
- the follow ending when its unit dies.
