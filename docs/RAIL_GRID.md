# Rail tile grid and track shape study

Status: 2026-12-14. Built and tested: cached tile footprints, connected regions, and the flat-array search (below). Not changed: the track scenes and art, forks, and who calls the router. The disk plan (`docs/RAIL_DISKS_PLAN.md`) is kept as history; this work optimises the lattice system instead.

## What the grid does

- One byte per tile (`open`: 1 track may be laid, 0 not, 2 not read yet), read lazily from the network's own ground rule and dropped at each search, as the router's `_clear` array is today.
- A piece's footprint depends only on its kind, its heading and where its start sits inside a tile, so it is worked out once per case and reused by the search, the plan and the laid piece. Today's search and laid piece can round a tile on a piece's edge differently, which is why plans need `unfit_moves` retries (`docs/RAIL_PLANNING.md`).
- Reading all of Two Lakes into the mask once takes about 0.4 s (one `ground_clear` call per tile), so a persistent mask kept in step with the ground is worth building; the lazy read is what the router does now.

## Baseline (`tests/rail_grid_baseline_bench.gd`, current router, Two Lakes, Depot to each mine)

| | |
| --- | --- |
| Reachable mines (16) | 125 to 730 ms each, 2000 to 13000 states, about 37 us a state |
| Unreachable mines (4: Mine09, 10, 11, 12) | each spends the whole 58071-state cap, 1.8 to 2.3 s, so the pocket flood does not turn them down |
| All 20 | 12.9 s |

An unreachable mine costing about 2 s is the worst case players meet. A connected-region label per tile would turn it down in constant time.

## Shape sweep (`tests/rail_asset_study.gd`)

Same open-tile mask, same 40 pairs (Depot to each mine, and each mine to its nearest other mine at least 20 m away), a search with flat arrays and a packed-array heap, 120000-state cap. "found" is the share of pairs with a path; 90 % is the ceiling here, because the same four mines have none. Straight length L, curve radius R (a quarter circle), track width W, metres.

Highlights (all 60 rows: `docs/rail_asset_study_results.txt`):

| Shape | found | states | ms a path |
| --- | --- | --- | --- |
| L3.6 R5.4 W3.0 | 90 % | 18800 | 303 |
| L3.6 R9.0 W3.0 | 90 % | 16500 | 323 |
| L4.8 R7.2 W3.0 | 90 % | 10100 | 171 |
| **L4.8 R12.0 W3.0 (today)** | 90 % | 8300 | 176 |
| L4.8 R12.0 W2.4 | 90 % | 8500 | 147 |
| L6.0 R15.0 W2.4 | 90 % | 5200 | 66 |
| L6.0 R15.0 W3.0 | 77 % | 6600 | 103 |
| L4.8 R12.0 W3.6 | 90 % | 8100 | 168 |
| L6.0 R12.0 W3.6 | 47 % | 9900 | 166 |
| L7.2, any R | 2 to 55 % | | |

What it shows:

1. **Cost goes with the piece length, roughly its inverse square.** L3.6 takes about twice the states of L4.8 and L6.0 about 0.6 times. Finding the path is not what smaller pieces buy: on this map they find no more paths than today's.
2. **Longer pieces lose paths.** L6.0 keeps the ceiling only with a narrow bed (W2.4) and a particular radius; L7.2 loses about half the pairs.
3. **A wider bed loses paths.** W3.6 costs up to 30 points of "found" (none at L3.6); W2.4 never did worse than W3.0 at the same L and R.
4. **The radius, in half-straights, should be odd.** R 3 or 5 half-straights (every L that has them: 5.4/9.0 at L3.6, 7.2/12.0 at L4.8, 9.0/15.0 at L6.0) finds more than R 4, 6 or 8, which stay at 55 to 80 %. A straight moves two half-straights and an even-radius curve moves an even amount, so the path stays on one lattice parity class and cannot reach goals in the other (the "lattice class" problem of `docs/RAIL_PLANNING.md`, Lines in step). An odd radius flips the class.
5. **Caveat on "stretch"** (path length over straight-line distance minus both rings): it is averaged over the pairs each shape found, so it can't be compared between shapes that found different pairs. Read it only at equal "found". The lakes make it about 2 for every shape.

Limits of the study: one map, 40 pairs, a goal reached when a piece's far end is inside the ring (the router checks along the piece), no forks, no joining to laid track. It says which shapes are worth trying in the real router, not that one is right.

## What was built (all in `scripts/rails/`, tested by `tests/rail_grid_test.gd` and the existing rail suites)

1. **Cached footprints** (`RailNetwork.cells_for`; the old rule stays as `cells_for_geometric`). A piece's tiles are looked up by kind, facing and where its start sits in a tile, so the search and the laid piece always agree and `unfit_moves` finds nothing. The bed's side edges are half-open, so a 3 m bed always covers 3 tiles across; before, a centre line on a tile edge took 4 tiles or 2 depending on float noise (498 of 960 pieces tested had such an edge tile). A lookup costs about 15-25 us against about 1100-2000 us.
2. **Connected regions** (`RailGrid`, used by the router's `_hopeless`). A bed always covers the 2x2 tiles round its centre line, so a centre line runs through corners where four open-terrain tiles meet. Two places with no chain of such corners between them can never be joined, and no search is run. It labels the map on a worker thread at load (about 0.45 s), joins forest cleared later, and only counts terrain, so it never turns down a path that exists. On Two Lakes it turns down exactly the four mines nothing reaches (Mine09-12), at about 3 ms each instead of 1.8-2.3 s.
3. **Flat-array search** (`RailRouter`): states, costs, parents and the open set are packed arrays stamped by search epoch, with the same heap order, so every route is the same as before (same pieces, same states expanded). Each state's tile, phase and the goal and cursor distances are worked out once for its three moves.

## Timings, Depot to each of the 20 Two Lakes mines (`tests/rail_grid_baseline_bench.gd`, one machine, single runs)

| | all 20 mines | farthest reachable mine (13317 states) |
| --- | --- | --- |
| Before | 12.9 s | 727 ms |
| Regions | 4.9 s | 608 ms |
| Flat arrays | 4.0 s | 480 ms |

A search now costs about 35 us a state. Measured on the farthest mine: the footprint check is about 18 us of that, the heap about 4 us, the tile and world maths about 1 us, and the rest is GDScript loop overhead. So the heap and the Dictionary states were not the cost; the footprint check is.

## Track shape in the real router (`tests/rail_shape_bench.gd`; shapes set in memory only, no scene changed)

| Shape (straight, radius, bed) | mines reached | iron a route | states a route | ms a mine | pieces a route |
| --- | --- | --- | --- | --- | --- |
| today 4.8 / 12.0 / 3.0 | 16 of 20 | 631 | 5856 | 186 | 37.7 |
| 4.8 / 12.0 / 2.4 | 16 | 623 | 5331 | 183 | 37.1 |
| **6.0 / 15.0 / 2.4** | 16 | 623 | 2916 | 133 | 29.2 |
| 6.0 / 15.0 / 3.0 | 16 | 636 | 3010 | 143 | 29.0 |
| 3.6 / 9.0 / 3.0 | 16 | 633 | 10400 | 285 | 48.2 |
| 4.8 / 7.2 / 3.0 | 14 | 629 | 7014 | 333 | 43.9 |

The mine count is the ceiling (the four unreachable mines); the iron a route costs hardly changes with the shape. A 6 m straight with a 15 m curve halves the states and takes about 30 % less time than today at the same reach; 3.6 m pieces cost half as much again for nothing; a tight 7.2 m curve loses mines the study had found. Changing the real track would also change the visible pieces, fork length (three straights), the trains' fit and the glb models, which is art and design scope, not done here.

## Next steps, in the order I'd take them

1. **Smaller modules for drawing, not for searching.** Keep the search piece (6 m with 15 m curves if the art can follow) and draw each as a MultiMesh of short modules cut to length: one draw call a piece whatever the module.
2. ~~**Bit-packed tile rows for the footprint check.**~~ Tried 2026-12-14 and **reverted**: the paths and state counts were identical and the router passed every rail suite, but the search was slower, not faster (all 20 mines 3.97 s to 4.89 s; the farthest mine 480 ms to 796 ms; today's shape 186 to 288 ms a mine in the shape bench). GDScript pays for each operation, and a curve's footprint is about 12 rows of masked word reads and compares, which costs more than the 30 to 70 plain tile reads it replaced. The loop is at its floor in GDScript; `tests/rail_grid_test.gd` keeps a check of the router's footprint test against the plain tile rule (18000 moves, clear and blocked) for whatever replaces it.
3. **A persistent open mask kept up to date by tile changes**, with the search run on a worker thread against a copy. This is what would take the search off the main thread, but it needs every writer of a tile's occupied, buildable, field or rail state to report it (`terrain_grid.gd`, the build code, `RailNetwork.register`), so it is a decision for you, not a quiet change. Laying already re-checks the real ground, so a stale mask could only waste a plan, not lay bad track.
4. **C++ for the footprint loop.** With the bit rows ruled out, this is the one part left that GDScript can't speed up: half of each state's 35 us. It is a small isolated function (a footprint's tile offsets and the open-tile array in, a yes or no out), which keeps the build cost of a GDExtension small, but it still adds a godot-cpp build for Windows, Linux and CI. Worth deciding after the shape and the persistent mask, since a 6 m piece halves the states and the mask enables a worker thread.

## Curves (`tests/rail_curve_study.gd`, 2026-12-14)

Asked: are there curve sets that cost less iron, or give the player more turns than today's single 90-degree curve (radius 12 m, 18.85 m long)? Trains have no cornering speed limit (`train.gd`), so a tight curve costs only the room it needs.

The study uses the same open-tile mask, 2.4 m half-step lattice, and the 32 pairs of reachable targets as the shape study, searching over 4 headings or 8. A 45-degree turn piece is an arc followed by a short straight so that its end lands on the lattice: with a lateral gain of `a` half-steps the radius is `a * 2.4 / (sqrt 2 - 1)`, and the piece moves `(b, b - a)` half-steps. The piece from a diagonal heading back to an axis heading is the same piece run backwards, so every end lands on the lattice. A diagonal straight moves one half-step each way (3.39 m).

| Curve set | pieces and headings | iron a route | against today | search ms a route |
| --- | --- | --- | --- | --- |
| today: 90 degrees, R 12.0 | 4 headings | 434 | | 51 |
| 90 degrees, R 7.2 | 4 headings | 424 | -2.3 % | 65 |
| 45 degrees, "big" R 11.6 (a 2, b 4; 11.1 m a piece) | 8 headings | 385 | **-11.3 %** | 65 |
| 45 degrees, "tight" R 5.8 (a 1, b 2; 5.6 m a piece) | 8 headings | 380 | -12.4 % | 85 |
| big 45 + 90 degrees R 12.0 | 8 headings | 385 | -11.4 % | 90 |
| tight 45 + 90 degrees R 12.0 | 8 headings | 380 | -12.6 % | 114 |

What it shows:

1. **A tighter 90-degree curve is not worth it**: 2 % less iron, and it loses two mines in the real router (shape bench, R 7.2).
2. **The saving is in the diagonals, not the radius.** Letting a line run at 45 degrees takes about 11 to 12 % off the iron of these routes, because a lattice of 90-degree turns has to stair-step across a diagonal.
3. **The big 45 set keeps today's feel** (radius about 12 m) for about 27 % more search time. The tight set saves one more point of iron for about 65 % more search time and a 5.8 m radius that a 10 m car on two sleds may not suit.
4. **Adding 90-degree curves to the 45 set buys nothing in iron** (380 against 380) and costs another 40 % of search time; two 45 pieces already turn 90 degrees.
5. **Turn choice for the player**: today's only turn is 90 degrees. The 45 sets give 45, 90 (two pieces, 22 m across for the big set) and 135-degree bends, and runs along either diagonal, which also suits following the cursor.

Limits: one map and 32 pairs; the study counts a bed on a tile edge as 4 tiles wide (the game now uses 3), the same for every set, so it ranks sets but is slightly pessimistic on narrow gaps; no forks, no joining to laid track, and path length is the only cost. Adopting 45-degree pieces is not a small change: new track art (a turn piece, a diagonal straight), forks that fit the new headings, the router's four headings, `class_of` (lines in step), `heading_of` and `ring_starts`, joining on a diagonal, and train and car placement on the new pieces.

## 8-heading router prototype (behind a switch)

`RailNetwork.eight_headings` (default `false`) makes the router search over 8 headings instead of 4. With it off the
router is unchanged (identical pieces and state counts, same speed). Set it in code (`rails.eight_headings = true`);
there is no UI yet. `rails.eight_curves` additionally keeps the 90° curves on axis headings.

New pieces (`track_piece.gd`): `diagonal` (half a straight times √2, 3.39 m), `turn45_left` / `turn45_right`
(`turn45_a` = 2, `turn45_b` = 4: an arc R 11.59 m plus a 1.99 m run, 11.09 m long, moving 4 by 2 half-straights so it
lands on the lattice). Their scenes (`scenes/gameplay/track_diagonal.tscn`, `track_turn45_*.tscn`) are placeholders
built from the straight model's chords; the transforms were checked (chord directions follow the tangent, ends match).

Measured by `tests/rail_eight_heading_test.gd` (Two Lakes, Depot to each mine, laid and joined head-on):
- the same 16 of 20 mines are reached; the other 4 are still turned down by the regions check;
- iron for those routes falls 10.8% (10090 → 8996), matching the curve study (about 11%);
- every plan is layable, joins head-on and is laid by `commit_plan`; switching back gives the four-heading plans.

Limits: no art or wreck model for the new kinds (wrecks fall back to the straight model); forks stay on axis
straights; `class_of` returns one class in this mode (no lattice-class filtering); enemy and knights' rail use the
router generically but are only tested with the switch off. Search cost is higher (the curve study measured +27%).

### Timing, 4 vs 8 headings (`tests/rail_eight_heading_bench.gd`, Depot to the 16 reachable mines, best of 3)

| Mode | Pieces | Iron | States | Time |
| --- | --- | --- | --- | --- |
| 4 headings (today) | 603 | 10090 | 93,697 | 3.52 s |
| 8 headings | 728 | 8996 (-10.8%) | 124,445 (+33%) | 3.93 s (+12%) |
| 8 headings + 90° curves | 724 | 9021 | 132,577 (+41%) | 4.69 s (+33%) |

Per state the 8-heading search is cheaper (about 31.5 µs against 37.6 µs), so +33% states costs only +12% time. The 90° curves add
nothing in 8-heading mode, so leave `eight_curves` off.

## Compact track shape (now the default)

The 6.0 m straight, 15 m curve radius and 2.4 m bed are the game's track shape. `track_piece.gd` defaults and the
`track_*.tscn` scenes carry it; the old 4.8 / 12 / 3.0 shape is in git history (before this commit). Art is placeholder:
the straight is the straight model scaled to width 0.8 and length 1.25; curves and the 45-degree pieces are overlapping
chords of the straight model; forks are the fork model scaled uniformly (so wider than the 2.4 m bed). The preview ghosts
(`RailPreview` in each map) and the wreck scene were rescaled to match, with the same approximation.

Measured on Two Lakes, Depot to the 16 reachable mines (the same 16 as before):

| Shape | Iron | States |
| --- | --- | --- |
| old 4.8 / 12 / 3.0 | 10090 | 93,697 |
| compact | 9972 (-1.2%) | 46,663 (-50%) |
| compact + 8 headings | 8940 (-11.4%) | 69,785 (-26%) |

Migration notes: `rail_exercise.tscn`'s track starts at x = 165.1 and steps 6.0 m; `temple_exercise.tscn` was rebuilt by
`scripts/tools/build_temple_exercise.gd`. Tests moved to the new numbers (piece lengths and prices, a bed that covers 2 or
3 tiles across, a 12 m ring touch of 0.6 m, longer link-line fixtures, cursor-follow loops until the search ends);
`rail_batch_test` and `rail_fork_power_test` open the rocks east and west of the fixture, which the 15 m curve and 18 m fork
now reach. All 75 other rail, train and exercise-map tests pass unchanged.

Pictures (Depot to Mine13, `tests/rail_shape_screenshots.gd`): `docs/images/rail_shape_standard.png` (old shape),
`rail_shape_compact.png`, `rail_shape_compact_8heading.png`.

## Rail playtest map

`scenes/maps/rail_playtest.tscn` (built by `scripts/tools/build_rail_playtest.gd`): Two Lakes with three player Depots
(20,000 iron, 5,000 energy, 400 wood and coal each), 34 pieces of track already laid from the West Depot to Mine07 and
Mine13, a train at the Depot and the enemy player off. Open it from the Godot editor (F6) or
`godot --path . scenes/maps/rail_playtest.tscn`. `scripts/tools/playtest_logger.gd` writes `playtest_logs/<map>_<time>.log`
(frame times each 5 s and every spike over 50 ms, track laid or removed, Depot stock, HUD messages) for review afterwards.
