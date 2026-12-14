# Rail tile grid and track shape study

Status: study, 2026-12-14. `scripts/rails/rail_grid.gd` exists but is **not wired into the router yet**, and has no equivalence test against `RailNetwork.cells_for` / `ground_clear`. The lattice router is unchanged. The disk plan (`docs/RAIL_DISKS_PLAN.md`) is kept as history; this work optimises the lattice system instead.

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

## Suggested next steps

1. Keep the search piece at L4.8 and an odd radius; try W2.4 as the track bed's footprint width (the mesh can stay 3 m wide). L4.8 R12.0 W2.4 is no worse than today and, in this one run, about 15 % cheaper (timings are single runs).
2. Draw the track with smaller modules than the piece the search uses: a MultiMesh of short modules along a piece, cut to length, costs one draw call a piece whatever the module size. Search cost follows the search piece, not the module.
3. Wire `RailGrid` footprints into `cells_for`/`ground_clear`, so the search and laid piece agree and the retry loop can go; add an equivalence test against the current functions on Two Lakes.
4. Label connected open regions, so a walled-in or unreachable mine is turned down at once.
5. Replace the router's Dictionary states and Array heap with the flat arrays the study uses, then measure again before thinking about C++ or a worker thread.
