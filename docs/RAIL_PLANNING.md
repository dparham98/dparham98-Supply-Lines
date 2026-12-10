# Rail planning

From the playtest of main at 9eaed10 (2026-11-15). Track is planned first and laid all at once, and laid lines pay an energy upkeep. Since the playtest of PRs #88 and #89 together (2026-11-17), the player doesn't plan track piece by piece: they pick two buildings and the game suggests the track between them.

## Connecting two buildings

Rail starts from the Build page's Rail tile (R).

| Action | What it does |
| --- | --- |
| Click a building | The first click picks where the track starts; the second picks where it goes, and the game suggests the track. A click after that starts again. A click lands on a building when it is inside the building's ring. |
| Move the mouse | Once both buildings are picked, the track follows the cursor with no button held. It is found again through the point under the cursor, adding pieces as needed. Over either picked building's ring it is the shortest track; over the track itself it keeps its shape. Where no open path passes the cursor, the track keeps its last shape and the label says "NO PATH THROUGH HERE". |
| Left click | With a track suggested, lays it where it is. |
| Backspace | Takes back the second pick and its track, or the first pick when there is no second. |
| Enter | Lays the suggested track, as a click does. |
| Esc, or leaving track laying any other way | Drops the picks and the track. Nothing was paid. |
| Click a wreck | With no track suggested, rebuilds a piece a Derailer broke (`docs/DERAILER.md`, Rebuilding). |

While track laying is armed, Enter and Backspace go to it before the Build page's tiles. Other Build page keys work as usual, so R or G start the Rail tile or a Generator plan again.

- **The suggested track** is the shortest open path, in track length, made of straights and 90-degree curves. It starts touching the first building's ring and ends once it touches the second's.
  - It needs open buildable land, clear of laid track and of buildings.
  - It doesn't need to be in any Depot's range.
  - When there is no open path, the game says so. Pick another building.
  - **No search where none can succeed** (2026-11-19, after rail laying lagged): before searching, the open ground round each pick and the cursor point is flooded, up to 4000 cells (1200 for the cursor point). A flood that runs out first is a closed pocket, walled in by trees, water or buildings. When it does not hold the other end, no track can join them, and the game says so at once instead of searching. Track needs a chain of open cells, so this never turns down a path that exists. A Two Lakes mine walled in by its trees took 2 s to turn down before; now it is instant.
- **Colour:**
  - The suggested track is green when a Depot can pay for it, and red when none has the iron.
  - Rings are amber, and green for the picked buildings and any the track touches.
- **The cursor label** shows the next step, then the track's pieces and iron, and either "CLICK LAYS IT" or "NOT ENOUGH IRON".
- **Following the cursor** (second playtest of 2026-11-17, which found press-and-drag unintuitive) pulls the track through one point, the one under the cursor. It is the shortest open track that passes within a lattice step (2.4 m) of that point. It is found again when the cursor has moved 1.2 m. The search runs about 6 ms a frame (`FOLLOW_SLICE_USEC`), so a long route does not hold the frame up; the track takes its new shape when the search is done, and the cursor is read again. A search through a point gives up after 15000 states (`via_expansions`), keeping the last shape: on Two Lakes no open path through a point needed more than about 10500. The cursor is read from mouse motion, so the track waits still while the mouse is over the HUD.

## Trains on a Depot with several lines

When the Depot's Train tile is pressed and more than one separate line of track reaches the Depot's ring, the train is not queued at once. The tile waits for a click on one of those lines (Esc or a right-click cancels), then queues the train and prints it on that line. With one line, or none, it queues at once as before. If the chosen line no longer reaches the Depot by the time the train is ready, it is printed on any line that does. The chosen lines are kept beside the production queue (`Depot.train_lines`), so cancelling a train drops its line.
- **Joining existing track:** see *Joining track* below. Track suggested between two buildings still runs beside other lines rather than joining them.

## Joining track

Asked for on 2026-11-18: build new track from existing track, with the existing line kept as it was.

**Picking track.** While connecting, either pick can be laid track instead of a building: click on the track itself, within its width. A click beside it, inside a building's ring, still picks the building.

**Where the new track joins.** It joins the clicked line within 30 m of the click (`JOIN_WINDOW`), in one of two ways:

- **At a free end** of the line: the new track carries on from it.
- **At a fork:** a fork (switch) takes the place of three straights in a row (14.4 m).
  - Its entry and straight exit lie exactly where the straights were, so the line keeps running as it did, to the same places.
  - The new track leaves by the fork's branch.
  - Forks only go on straight runs, so a curve or an existing fork can't be split.

**Choosing the join.** Every free end and every fork site in the window, each fork either way round and to either side, is a possible start (or finish). The search picks the one that gives the shortest track. So the fork slides along the line, flips and swaps sides as the cursor moves, with the line, the new destination and the cursor all fixed.

**Picks.**

- Track to a building: a branch or an extension.
- A building to track: the same, joined at the far end.
- Track to track: a link between lines, or between two points of one line at least 10 m apart. A link between lines needs no building of its own.

**While planned:**

- the fork's ghost shows in place of the hidden straights;
- the plan costs only what the fork adds to them, plus the new pieces;
- Esc or Backspace shows the straights again.

**When laid:** the straights go and the fork goes in, keeping their owner. Trains hear of the change once, when the fork is in. A train standing on the old straights is moved onto the fork's straight lane in the same place.

Track laid off the search lattice, for example authored by hand in a map, can't be joined. The click then says so.

### Lines in step

Asked for on 2026-12-06: pick two lines of track and join them. Picking two lines often found no path, even with open ground between them.

- **Why:** the moves keep a line in one of four lattice classes.
  - A straight moves two steps, so x and z each stay even or odd.
  - A curve moves five steps ahead and five aside, so it flips both as the heading turns to the other axis.
  - So a line and its branches keep one class (`class_of` in `rail_router.gd`: x and z, each flipped while heading along x).
  - No track can join lines of different classes. Before this, track between two buildings started in whichever class gave the shortest track, so two lines were in step only about one time in four.
- **Now:** track between two buildings keeps to one class (`CLASS`), for the player and the AI alike.
  - A start of another class costs 12 m more (`OFF_CLASS_COST`).
  - So a line leaves the class only where keeping it would take that much more track, as through a narrow gap. Such a line, or track laid by hand, can still be out of step with the rest.
- **Joining track:** a search to a line starts only in the classes of that line's joins.
  - When none can, the click says the two are "laid out of step with each other", and no search runs.
  - Two lines picked where both have joins in step get the track between them, as with any other pick. It joins at a free end or a fork on each.
  - Lines from one Depot can still fence each other off; then there is no open path, as before.

## Trains reverse at forks

A fork's branch only leads one way along the line: a train off the branch comes out through the fork's entry. To go the other way, a train runs on past the entry until it is clear of the fork, stops, and backs into the other lane. It does the same coming the other way, from the straight exit onto the branch, so every part of a line can be reached whichever way its forks face.

- **Clearance:** a train reverses only where there is at least 24 m (`REVERSE_ROOM`) of track straight on past the fork's entry, longer than any train.
- **Routes:** the route search (`_search`) allows the reversal, and the chain marks it (`reverse`).
- **Starting on a fork:** a train standing on either lane of a fork can reverse the same way. It runs out through the entry, then backs into the other lane. Before 2026-11-22 it could not: a train stopped on a fork could not reach the fork's other lane or anything beyond it, so its orders and supply routes were refused.
- **Legs:** the line is built in legs. The first ends 24 m past the fork, and its `then` is the next leg, back into the other lane.
- **Driving:** the train finishes one leg and starts the next, driving backwards as it does at the end of a trip (docs/MAGLEV_TRACKS.md). `RailNetwork.travel` measures a line over all its legs.

## Ready for derailing

The Derailer breaks a piece of track, derailing a train on it and leaving a wreck the owner can rebuild (`docs/DERAILER.md`). These are the parts later derailing builds on:

- **Train position:** each train knows the piece, lane and distance it is on (`Train.piece`, `lane`, `along`). These are updated every frame from its line's spans (`RailNetwork.locate`). Each leg's `spans` list every piece and lane the train will cross, in order.
- **Switches:** each fork has a switch (`route_lane`), set by the train's run as each leg starts (`set_route`). A reversal is its own leg, so a switch is never thrown under a train mid-leg by its own run.
- **Curves:** every piece knows its geometry. A curve's radius is `curve_radius × world_scale` (12 m), so a speed limit per curve can be read from it.
- **Hooks for later:**
  - a switch thrown, or a piece removed under a train (a piece a Derailer breaks derails it; any other removal stops the train and puts it back on the nearest track);
  - running into a fork from an exit while its switch is set to the other lane;
  - speed on a curve;
  - damaged track.

  Each can be checked in `Train._walk`, which knows the span under the train each frame.
- **Known gap:** two trains on one line set the same switches as their legs start, and nothing yet stops one from resetting a switch the other is crossing. That is where a switch-under-a-train derailment, or a block signal, would go.

### How the path is found

`scripts/rails/rail_router.gd` searches a lattice of half a straight's length (2.4 m). A state is a lattice point and one of four headings.

- **Moves from a state:**
  - a straight: two steps ahead;
  - a curve either way: five steps ahead and five aside, since the curve's radius is two and a half straights.
- **Search:** A* by track length, with the straight-line distance to the second ring as the estimate, up to 60,000 states.
- **Dragging:** with a point to pass through, each state also records whether the track has passed it yet, and the estimate runs by way of the point until it has. The result is the shortest track through the point overall, not just the shortest way to reach it.
- **Open land:** each move's cells are worked out once for each alignment of the lattice against the 1 m cell grid. Each cell is read with the network's own rule the first time a move needs it.
- **Pieces that can't be laid:** a tile centre exactly on a piece's edge can round either way, so a move's cells, worked out once per alignment, can differ by a tile from the laid piece's own. A found path is checked piece by piece against the laid piece's cells (`RailNetwork.unfit_moves`); the moves that fail are forbidden (`rail_router.gd`, `forbidden`) and the search runs again, up to five times, as for the enemy player's track (docs/ENEMY_AI.md). Before this, such a piece was suggested and then left out when the track was laid, leaving a gap ("1 could not be laid").
- **Speed:** a link to the starter mine takes about 20 ms. A path across the whole balanced map, 66 pieces, takes about half a second.

## Preview size

The playtest of PRs #88 and #89 together (2026-11-16) showed planned pieces drawn far too long, so they seemed to overlap or leave gaps when they were in fact joined. The track models are saved at 0.6 scale, the same as the laid track's model, but setting a model's global transform reset that to 1. The cursor preview on main had the same fault; it went unnoticed because each click laid the piece at once. The preview and the planned pieces now keep the saved scale (`model_scale`), so they are drawn at exactly the size the track is laid.

## Targets

The plan can be laid only when it connects two targets. The laid track it joins counts as part of the plan, so extending a line that already reaches a Depot needs only one more target.

The targets are:

- friendly Depots;
- mines (any Iron Mine; mines are being redesigned as caves elsewhere);
- unfinished build sites, of any kind except rail. The playtest asked for sites that only have materials on them; for now any site counts, as agreed.

**Connecting** doesn't mean ending there. While track is laid, every target shows a ring: amber, turning green once it is picked or the track touches it. Track connects as soon as its edge touches the ring; it doesn't have to be inside it.

- **A Depot's ring** is half its range (`depot_reach_fraction` 0.5 in `RailRules`): 13.125 m at the 26.25 m range, the same as a deployed Cargo truck's range. Trains are built, load and unload anywhere on track touching it, so a train can always be built on track that connects to a Depot. Ground units still use the Depot's 8.5 m loading distance.
- **A mine's or build site's ring** is half its footprint plus `connect_reach` (4 m) in `RailRules`.
- "Touches" means the track's centre line comes within the ring's radius plus half the track's width (1.5 m). Train stops use the same rule.

## Payment

When Enter lays the plan, one Depot pays all its iron, and energy if `rail_energy_cost` is set. The payer is the first of these that can afford it:

1. the pinned payer, if Pin is set;
2. the Depot among the plan's targets nearest its first piece;
3. the nearest friendly Depot anywhere.

If a piece can't be laid when the plan is committed (for example, a building went up there since), its iron goes back to the payer.

## Lines with no Depot

A line with no Depot on it, such as one from a mine to a build site, belongs to the side whose Depot paid for it. Its ends can be extended. It has no power and pays no upkeep until a Depot joins it.

## Upkeep

Every line with a Depot pays a small energy upkeep from its Depots, the fullest first. It is charged every half second.

- **Idle:** `upkeep_per_100m` (0.1 E/s) for every 100 m of track.
- **In use:** each train running on the line adds the idle amount again (`upkeep_per_running_train`, 1.0).

So a 100 m line costs 0.1 E/s idle and 0.3 E/s with two trains running. This is on top of the energy trains already draw per metre travelled. Upkeep a Depot can't pay is dropped, not owed.

## Code

- **Connecting:** `target_at`, `pick_at`, `pick_target`, `suggest_route`, `drop_route` and `route_status` in `scripts/rails/rail_network.gd`.
- **Joining track:**
  - `RailAnchor` (`scripts/rails/rail_anchor.gd`);
  - lines in step: `class_of`, `CLASS`, `OFF_CLASS_COST` and `ring_starts(…, prefer_class)` in `rail_router.gd`; `route_out_of_step` in `rail_network.gd`;
  - `join_candidates`, `_straight_run`, `_joins_fit` and `_set_plan` in `rail_network.gd`;
  - `route`, `ring_starts` and `lattice_point` in `rail_router.gd`.
- **Reversing:** `_room_past`, `_runs_past` and `travel` in `rail_network.gd`; `line` builds the legs, and `Train._walk` follows `then`. Following the cursor is `follow_cursor`, `near_plan` and `drag_route`; `skirmish.gd` sets `RailNetwork.cursor` from mouse motion and lays the track on a click (`lay_route`). The path search is `scripts/rails/rail_router.gd`.
- **Trains' lines:** `depot_lines`, `depot_line_at` and `spawn_stop` in `rail_network.gd`; `queue_train` in `skirmish_hud.gd`; the `train_line` command in `skirmish.gd`; `Depot.request_train(line)`.
- **The plan:** `pending`, `plan_targets`, `plan_payer`, `plan_blocker` and `commit_plan` in `rail_network.gd`. `plan_piece`, `plan_refusal` and `unplan_last` still plan single pieces for tests and tools; the player no longer uses them.
- **Rings:** `show_target_rings` and `depot_reach`, with the saved ring scene `scenes/ui/rail_target_ring.tscn`.
- **Train stops:** `stop_on` uses the Depot's rail ring; `Train.stop_reach` lets a train load anywhere on it.
- **Upkeep:** `upkeep_rate` and `charge_upkeep`, in `rail_network.gd`.
- **Keys:** `_input` and `_rail_key` in `scripts/gameplay/skirmish.gd`. Clearing `placing_rail` drops the picks and the plan.

## Tests

- **`tests/rail_planning_test.gd`** (headless, balanced map) checks that:
  - a seven-piece plan reaching past the Depot's range lays and pays nothing;
  - one target is refused, with a reason;
  - every target has a ring while laying, and the connected Depot's is green at half its range;
  - a build site is the second target, Enter lays every piece and charges the Depot once, and a train can be built on the new track;
  - track beyond the range is friendly and powered;
  - idle upkeep follows the line's length and is paid from the Depot, and a running train doubles it;
  - mines are targets;
  - track touching a Depot's ring connects, and track clear of it doesn't;
  - a click inside a ring picks that building, and the second pick suggests one joined line touching both rings;
  - pulling the track through a point gives one joined line still touching both rings, a point no path passes keeps the last shape, the cursor over a picked building gives the shortest path back, and the cursor on the track keeps its shape;
  - the track is red when no Depot can pay and green when one can, and it lays and is paid for;
  - leaving track laying drops the plan and the rings.
- **`tests/rail_keys_test.gd`** picks two Depots by real clicks, and checks Backspace on each pick and Enter, with the Build page open.
- **`tests/rail_runtime_check.gd`** (rendered) picks the Depot and a build site, shows the suggested track (`rail_plan`), moves the mouse so the track follows it (`rail_drag`), lays it with a left click and runs a train load at the larger ring.
- **`tests/rail_join_test.gd`** (headless, balanced map) checks:
  - a click on track picks it, and one off it picks the building;
  - a branch to a site beside a line leaves from a fork in place of three straights, which are hidden while planned and shown again when the plan is dropped;
  - the plan pays only what the fork adds, and keeps its fork as it follows the cursor;
  - once laid, the fork replaces the straights and joins the line on all three ends, and the line, fork and branch are one line;
  - the line still runs end to end, and trains can run both ways between the line and the branch;
  - a train drives from the Depot to the end of the branch and back, reversing at the fork where it faces away;
  - track beyond the line's free end carries on from it, on the same line.
- **`tests/rail_link_lines_test.gd`** (headless, First Contact) checks:
  - every suggested piece of each line is laid;
  - every move keeps the lattice class;
  - a line from the Depot and a line between two build sites 40 m beside it are both of the planner's class;
  - a click on each suggests the track between them, and once laid the two lines and the link are one line;
  - a line of another class, laid by hand, is turned down at once with the out-of-step message.
- **`tests/rail_plan_layable_test.gd`** (headless, Two Lakes) links two build sites north-east of the West start whose shortest track used to hold a straight touching the mountain. It checks that every suggested piece can be laid and all are, both when suggested at once and when the cursor's search finds it a slice a frame, and that no forbidden move is left on the router afterwards.
- **`tests/rail_join_runtime_check.gd`** (rendered) saves the planned fork and branch (`rail_join_plan`) and the laid one (`rail_join_laid`).
- **`tests/train_line_test.gd`** queues trains at a Depot with one line, then two: it checks the click on a line, the refusal off the lines, and that each train is printed on its chosen line.
