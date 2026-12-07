# Pathing, turning and ranges

## Smooth paths

Routes are still found on the 1 m grid with A* (`terrain_grid.gd` `actor_path`, diagonals only past open corners). Units no longer walk them cell centre to cell centre. `unit_agent.gd` `_walk` instead heads for the farthest route cell it can reach in a straight, clear lane:

- **The aim:** of the next 32 route cells (`AIM_LOOKAHEAD`), the last one first, then a halving search for the farthest one reachable in a straight lane. A lane is clear when every cell under the line, and 0.35 m either side of it (`LANE_HALF_WIDTH`), is open to the unit. This keeps runs off building corners and out of diagonal gaps.
- **Lane checks:** each of the three lines (the centre and either side) is walked cell by cell across the grid (`terrain_grid.gd` `segment_open`), so every cell it crosses is looked at once. This replaced sampling every 0.25 m, which looked at each cell several times and could step over the corner of one; in a battle of a few hundred units that sampling took most of the frame. The unit's claim name (`_owner_key`) is also built once rather than on every call.
- **Re-aiming:** the aim is chosen again each time the unit crosses into a new cell, and when it reaches the aim. On open ground a unit within 32 cells of its goal walks one straight line to it. Longer routes bend gently toward the goal.
- **Fallback:** when even the next cell is out of a straight lane (something moved into it, or a unit stopped off centre beside an obstacle), the unit plans again from its own cell and goes back through that cell's centre first. If there is no route, it waits half a second and its order plans again.
- **Cells held:** a unit claims each cell as it crosses into it and lets go of the one it left, so it holds exactly the cell it stands in. If the next cell is taken by then, it stops at the edge, waits half a second and plans again, as before.
- **The end:** the route's last cell is reached exactly on its centre, including goals on an interaction radius.
- **Already on the cell:** a unit sent to stand within reach of something (`_route_to_standing`) may already be on the nearest cell to stand on, but stopped part-way across it and just out of reach. It walks to that cell's centre. It used to plan the same empty walk every half second and stand there for good. This was found with Fell on 2026-12-06; gathering, building and deliveries use the same walk.
- **King's Roads** (`docs/KINGS_ROADS.md`): for a side with roads, a unit off its road aims no further than where its route gets on, and one on the road aims no further than where its route leaves it, with the lane's centre kept on road cells (`segment_open(..., road_team)`). Trips near the side's roads are planned on its own road grid (`actor_path(..., team)`).
- **Kept:** `_moving_to` is the cell being headed for, so the order loop, cargo trucks and the Train (which has its own rail walk) are unchanged. Fuel, forest clearing and moving fire work as before.

## Turning

A travelling unit turns its body toward the way it is going at its turn rate, rather than snapping:

- At full speed within 20 degrees of the heading, slowing in proportion beyond that, and turning on the spot at 90 degrees or more.
- **Turn rates** (degrees a second): `turn_rate` on `UnitStats` (`assets/units/*.tres`), or on the scene for units without stats.

| Unit | Turn rate |
|---|---|
| Infantry, Grenadier, Scout | 540 |
| Drone | 270 |
| Motorcycle | 240 |
| Übermech | 120 |
| Depot Truck, Cargo Truck | 120 (on the scene) |
| Tank | 90 |
| Hostile (no stats) | 360 |

- Shooting still faces the target at once, and gathering still faces the source.

## Attack approach

An attack order now plans toward the nearest open cell to the target (`_route_toward`) and stops as soon as the target is in range. Before, it searched rings of cells at the edge of the range, which became costly with the longer ranges and could pick a cell on the far side. Repair, construction and capture keep their ring search over their short reaches.

## Ranges and vision

Attack ranges were far short of what fits the map: the camera sits 95 m out, and a 5 m rifle shot was nearly point blank. At the user's request they were scaled up about 3x (a first pass at 4x was tuned down before play). Vision was scaled with the 4x pass and kept when ranges came down, so it is 2 to 5 times the range; Scout and Drone see farthest. Vision is still a number on the HUD only; there is no fog of war or spotting.

| Unit | Range (was) | Vision (was) |
|---|---|---|
| Infantry | 15 (5) | 30 (7) |
| Grenadier | 18 (6) | 32 (5) |
| Scout | 10 (3) | 50 (8) |
| Motorcycle | 12 (3) | 30 (7) |
| Tank | 30 (10) | 52 (7) |
| Übermech | 20 (6) | 36 (8) |
| Drone | unspecified | 60 (9) |
| Hostile (scene value) | 15 (10) | none |

- The Tank shell flies at 40 m/s (was 20) and the grenade at 20 m/s (was 11), so their flights stay under a second at the new ranges. Damage still lands when the shot is fired.
- Splash radius (3) and the Depot's radii are unchanged.

## Checks

`tests/smooth_path_test.gd` (headless):

- An Infantry run of 20 cells east and 7 south stays within 5 cm of the straight line, ends on the goal cell's centre and faces along the run.
- The unit holds exactly its own cell every frame.
- A Tank facing away never turns faster than 90 degrees a second, pivots on the spot for about a second without moving, then drives on.
- A unit standing on the line is gone around, never through.
- `tests/battle_lookup_test.gd`: a unit on a lane closes it, one beside it doesn't, its own cell doesn't close it for itself, and a lane off the map is closed. Over 600 random short lanes the walk passes nothing a sampling every 2 cm finds closed.

## Searches that cannot succeed

Reported in play on 2026-11-19: the game froze in a big fight, and once when a Barracks rally point got crowded.

- **Cause.** A route search that cannot reach its goal floods every cell it can reach before it gives up. Each failed search took 12 to 20 ms; a long route that succeeds takes about 3 ms. Units stand on their cells, so a crowd round a rally point or a target walls in the free cells left between them. Every unit headed there planned toward one of those cells, failed, and tried again within a second.
- **Measured.** In a headless run, 80 units streamed to one rally point. Over its busiest 5 seconds, route search took 1,864 ms, 162 searches failed, and the slowest frame was 351 ms.
- **Fix.** Before searching, `actor_path` checks whether the goal or the start lies in a pocket of fewer than 256 open cells (`POCKET_CELLS`) that does not hold the other (`TerrainGrid.sealed`). If it does, the search is skipped. Diagonal steps pass only open corners, so side neighbours alone decide what is joined.
- **After the fix,** the same run took 66 ms of route search over the same 5 seconds, every failure was caught by the check, and the slowest frame was 27 ms.
- **Not covered.** A goal in a pocket larger than 256 cells that is still cut off, such as a clearing ringed by forest, is still searched in full.
- **Check:** `tests/route_pocket_test.gd`.
