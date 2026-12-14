# Plan: straight track and turn disks

Status: plan, 2026-12-13. Nothing here is built yet.

This replaces today's rail laying (docs/RAIL_PLANNING.md). Today the player picks two buildings and the game searches
a lattice for a path of fixed straights, 90-degree curves and forks. In the new system:

- The player draws the line as straights between waypoints.
- A turn disk sits at every corner and every junction.

The browser prototype settled the rules. Its source is kept beside this plan as `docs/rail_disks_prototype.html`;
open it in a browser to try them.

## The rules the prototype settled

### Drawing

- **Starting.** A line starts on a building, a disk, a line end or a straight. Never on open ground.
- **Corners.** Each click on open ground places a corner, a turn disk, and the track runs straight to it from the last
  point. The player rounds every corner themselves; the game never adds corners or routes round anything.
- **Joining lays it.** Clicking a building, disk, line end or straight joins the line there. That one click lays the
  track and pays for it. There is no ending on open ground and no separate confirm.
- **Buildings.** Hovering anywhere over a building snaps to its rail port. It connects with one straight from the last
  corner, or the ghost turns red with the reason.
- **Joining makes a disk.** A line end or a straight that a new line joins becomes a disk. Branching off a straight
  drops a disk on it and splits it in two.
- **Keys.**
  - Backspace undoes the last corner.
  - Esc or right-click cancels, and nothing is paid.
  - Holding Shift snaps the direction to 22.5-degree steps.
- **The cursor label** shows the leg's length and the turn angle, with "glide" or "STOP AND TURN". On a join it shows
  the plan's iron and "CLICK TO LAY", or "NOT ENOUGH IRON" in red.

### What blocks a leg

The ghost turns red and names the reason:

- trees, water, buildings or the map's edge under the track bed;
- a disk with no room: obstacles, another disk or line end closer than a disk's width, or other track under it;
- crossing or touching other track;
- a leg shorter than a disk's width;
- two tracks leaving one disk closer than 30 degrees.

### Trains

- **Shallow turns** (up to a set angle, 45 degrees in the prototype): the train glides through on an arc inside the
  disk, slowed so it keeps within a sideways acceleration.
- **Sharp turns:** the train brakes to a stop on the disk's centre. The disk's deck turns with the train at a set rate,
  then the train sets off.
- **Turning back.** A disk can turn a train right round, so a train can turn back at any disk.
- **Line ends** are buffer stops. A train backs out of them; trains already drive backwards on a return trip
  (`train_consist.gd`).
- **Routing.** A train takes the quickest route. The time each disk stop costs counts against a route.

### Cost

- 2 iron a metre of straight, as today (`RailRules.rail_iron_cost`).
- A guessed 25 iron for each new disk.

## Decisions to make before building

1. **Disk size.** The prototype used 12 m across, about one cargo car's length (10 m), so a car can turn on it.
   - Smaller disks fit in more places.
   - Below the car's length, a car overhangs while it turns.
2. **Glide limit and turning speed.** 45 degrees and 90 degrees a second felt right in the prototype. Both go in
   `RailRules` for balance.
3. **Disk cost.** 25 iron is a guess.
4. **Where each building's rail port is**, and whether a line must arrive from a particular side. The plan below
   allows any direction, as the prototype did.
5. **Derailers on disks.** Can a disk be broken, or only straights? The plan below lets a Derailer break either.

## How it fits the game

Today's rail code is `scripts/rails/`:

| File | Lines | What it does |
| --- | --- | --- |
| `rail_network.gd` | 1,412 | Pieces, joins, lines, planning, laying, upkeep, wrecks. |
| `rail_router.gd` | 409 | The lattice search. |
| `track_piece.gd` | 132 | One straight, curve or fork. |
| `train.gd` | 523 | A train's position, routes and driving. |
| `train_consist.gd` | 82 | Places the cars on the line. |
| `rail_anchor.gd`, `track_wreck.gd`, `knight_rail.gd`, `railhead.gd` | 14–61 each | Joining picks, wrecks, the Knights' rail, Forward Railheads. |

Outside `scripts/rails/`, these call into the rail system:

- the AI (`enemy_player.gd`, the Rail section);
- `depot_network.gd`, `depot.gd` and `keep.gd`;
- `skirmish.gd` and `skirmish_hud.gd`;
- `unit_agent.gd` (boarding trains, Derailers);
- `tactical_minimap.gd`.

No map has track laid in it, so nothing needs converting.

### 1. The track graph (replaces pieces, lattice and forks)

A new `RailGraph`, held by the RailNetwork node, owns:

- **Nodes**, each one of:
  - a **disk** (two or more straights meet);
  - a **line end** (one straight; a buffer stop);
  - a **building's port** (an end or a disk sitting on a building's rail port).
- **Spans:** one straight between two nodes, with its owner and the Depot that paid for it.

Lines (joined spans), the Depots connected to each, power and upkeep work as today, computed over the graph instead
of over piece ends.

**Scenes.** All are saved scenes with visual slots, as the project rules require:

- `rail_span.tscn`: the track bed for one straight. It repeats a 4 m module along the span with a MultiMesh, cutting
  the last module to length, so the sleepers never stretch. One draw call per span.
- `turn_disk.tscn`: a fixed base and a deck that turns.
- `buffer_stop.tscn`.
- A wreck scene for each of the three.

**Ground.** Spans mark the tiles under their bed and disks the tiles in their circle, so buildings keep off. This is
the same tile marking as `cells_for` and `ground_clear` today.

**Removed:**

- `rail_router.gd`, the lattice classes, `RailAnchor`, the join window;
- forks and switches (`route_lane`, `set_route`);
- reversing at forks (`REVERSE_ROOM` legs).

A disk does a fork's job: the deck turns to whichever straight the train takes next.

### 2. Trains

- **Position.** A train's position becomes a span or a disk and a distance, instead of a piece, lane and distance.
- **Routing.** The route is a search over (node, the span arrived by), costing travel time plus each disk's stop. The
  network is a few dozen nodes, so the search costs next to nothing.
- **Driving.** A route is driven as runs and turns:
  - a **run** is straights joined by glide arcs, given to `train_consist.place()` as the sampled centre line it takes
    today;
  - a **turn** is a stop on a disk while its deck turns.

  Speed caps on arcs and braking to each stop work as in the prototype.
- **Unchanged:** stopping at Depots, Keeps, Iron Mines and Railheads; supply routes; Mining Trains; troop trains;
  coal fuel; energy draw.
  - The one change: a train stops at the building's port instead of anywhere within `depot_reach`.
- **Every train is one car today** (`car_paths` is only `Car1`). A train of several cars could only glide, or would
  need a disk as long as the train. Leave that until longer trains exist.

### 3. Building rail ports

- **Where:** each building trains stop at (Depot, Keep, Iron Mine, Forward Railhead) gets a `RailPort` marker in its
  saved scene, just outside its footprint.
- **Used for:**
  - where a line joins the building;
  - where trains stop;
  - what "this line is connected to this Depot" means for power and supply.
- **Railhead placement:** a Forward Railhead still has to stand beside friendly track (`track_beside`). Its port
  then sits on that track.

### 4. The player's rail tool

The Rail tile (R) arms drawing as in the prototype:

- **Snapping, in priority order:** disk, line end, building, straight, open ground.
- **Ghosts:** each straight and each disk that will be built. Valid legs show green, the leg that fails red with its
  reason.
- **The label** shows the same text as the prototype.
- **Checks:** legs are checked against the real ground tiles (buildable land, trees, water, buildings) and against
  laid track. Every check is a walk along one straight, so it costs next to nothing; there is no search and no
  frame budget.
- **Paying:** as today, a Depot (or a Keep, once the Knights have a Dragon Yard, `KnightRail`) with the iron pays at
  the click.
- **Rebuilding a wreck:** clicking a wreck rebuilds it, as now.
- **Keys:** the HUD key rules don't change. While drawing, Esc, Backspace and right-click go to the rail tool first.

### 5. The AI

The AI can't draw, so it gets its own planner (the player gets none).

- **The search:** an any-angle search over the ground tiles (Theta*). It returns a path of straight legs with
  corners, linking a building's port to a building's port or a disk.
- **Corners:** each corner becomes a disk.
- **When a disk won't fit:** the corner's tile is blocked and the search runs again. Corners closer than a disk's
  width are merged.
- **Laying:** the result goes through the same checks and laying as the player's track.
- **The AI's calls:**
  - `begin_link`, `advance_link`, `unfit_moves`, `link_cost` and `lay_link` are replaced with the new planner.
  - Its saving for track (`wants.rail`) stays.

### 6. Derailers and wrecks

- **What a mine breaks:** the 8 m of straight under it, or the disk.
  - A broken stretch of straight splits its span. The wreck sits between two new line ends.
  - A broken disk leaves its straights as line ends.
- **Rebuilding:** clicking the wreck rebuilds it as before. A rebuilt straight joins its two spans back into one.
- **Trains:** a train on the broken track derails as today (`DERAIL_SLEW`, `DERAIL_ROLL`).

### 7. Minimap and HUD

- `tactical_minimap.gd` draws spans as lines and disks as dots, in friendly or enemy colours as now.
- The Knights' and Cyborgs' rail command cards keep their places.
- Two cards were for the old pieces: the rotate card (`sl_rail_rotate`) and the cycle-piece card
  (`sl_rail_cycle_piece`).
  - The prototype has no piece to rotate or cycle, so both go.
  - The fork/join card can stay as the join hint.

## Art

For each faction (Knights, Cyborgs), all from Gemini's new kits (`KnightsRails.blend`, `CyborgRails.blend`) except
the disk:

- **Straight module:** Gemini's 4 m straight, exported with its ends cut flush so it tiles.
- **Buffer stop:** Gemini's buffer stop.
- **Turn disk (new, to brief):**
  - a base ring and a deck that turns, carrying a short length of the faction's track;
  - 12 m across, or whatever size is chosen in decision 1;
  - the deck as its own node so the game can turn it;
  - a Die clip, matching the other buildings' deaths.
- **Wrecks:** broken versions of the straight module and the disk.

Gemini's curves, S-curve, switches and crossing go unused. The current maglev pieces and their wrecks are removed at
the end.

## Order of work

Each step is its own PR. Main stays playable throughout:

- The new system grows beside the old one in an exercise scene until step 3.
- Step 3 switches skirmish over.
- The old code goes in step 6.

1. **Graph, spans, disks and trains** in `scenes/maps/rail_disks_exercise.tscn`, with placeholder meshes.
   - Tests: laying, joining, splitting, routes and train driving (glide, stop, turn back at a disk, back out of an
     end).
2. **The player's rail tool and building ports**, in the exercise scene. Then a play-test of the feel in the real
   game.
3. **Switch skirmish over:**
   - all four maps;
   - Depots, Keeps, Iron Mines and Forward Railheads;
   - supply routes, Mining Trains, troop trains, coal, power and upkeep;
   - the minimap.

   Then a play-test.
4. **The AI's planner**, then an AI-against-AI check on Two Lakes.
5. **Derailers and wrecks** on the new track.
6. **Art and clean-up:**
   - bring in the faction straights, buffer stops and disks;
   - remove the old pieces, `rail_router.gd`, the fork code and their tests;
   - rewrite docs/RAIL_PLANNING.md, docs/MAGLEV_TRACKS.md and docs/DERAILER.md for the new track.

### Tests

Today's rail tests are:

- `rail_planning_test`, `rail_join_test`, `rail_link_lines_test`, `rail_plan_layable_test`, `rail_plan_speed_test`;
- `rail_fork_power_test`, `rail_keys_test`, `rail_batch_test`, `train_line_test`;
- `knights_rail_test`, `ai_knights_rail_test`, `derailer_test`, `knights_train_tile_test`;
- `sky_pavilion_roads_troop_train_test`;
- the `rail_*_runtime_check` scripts.

What happens to them:

- **Removed:** tests of the lattice, forks and the join window go with that code.
- **Rewritten for the new track:** tests of lines, power, Knights payment, supply, Derailers and troop trains.
- **New:** tests of each drawing rule listed above (every refusal reason, joins becoming disks, iron and laying on
  the join) and of train turning.

## Risks

- **Disks take room.** A 12 m disk needs open ground. The prototype showed thick forests leave few places for one.
  The disk size decision and the Two Lakes play-test will show whether the maps need more open ground near mines.
- **Turning stops slow trains.** That's intended: a zig-zag line is cheaper to lay but slower to run. Supply balance
  (`docs/ECONOMY_REPORT.md`) may need a look after the play-test.
- **The AI planner is the one piece of search left.** It runs only for the AI, a few times a game, and can be spread
  over frames as today's link search is.
