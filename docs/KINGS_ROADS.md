# King's Roads

The last part of item 7 of the Round 3 balance handoff (2026-11-25), for the Knights. The rest of item 7 is in `docs/ROUND3_SKY_PAVILION.md` and `docs/ROUND3_TROOP_TRAINS.md`. The owner said to go ahead on 2026-11-29 ("continue with the round 3 proposals").

A King's Road is a 3 m Sovereign Marquetry timber-parquet road the Knights lay over open land. Their own ground units go faster on it, and their routes take it.

## Laying a road

**Build → Road (D)** is on the Knights' Build page only. The Cyborgs' Depot tile, also on D, is never shown on the same page.

1. **Click where the road starts.** The click snaps to the nearest open land within 10 m, so a click on a Keep starts the road beside it.
2. **Move to where it ends.** The planned road follows the cursor over open land, drawn green when it can be laid and red when it can't. The guide in the bottom panel shows its length, its Wood cost and what is wrong.
3. **Click to lay it.**

Other keys:
- **Shift-click** lays the road and starts the next one from its end.
- **Backspace** takes back the start.
- **Esc** or right-click stops.

**Where it goes.** The road takes the shortest path over open land: grass, desert or cleared forest. It avoids buildings, Farm fields, Depot aprons and mine fronts. Units standing in the way don't count, and it may cross track. The path is pulled into straight runs, each 3 m wide over open land. Along a building's wall a run may lie closer, and only its open cells become road.

**What it costs.** 1 Wood for each 2 m of new road, measured corner to corner. A stretch over road the side already has is free; a road wholly over existing road is refused.

**Who pays.** A friendly Keep holding the Wood pays, the nearest to the start first. It must be one of these:
- a Keep whose range (26.25 m) covers either end;
- a Keep whose range reaches any part of the road network an end joins.

The second rule lets a road run on far past the Keep, a stretch at a time, with Shift-click. A Keep pinned on the Build page (Pin) is the only one that pays. A pinned Depot or truck is passed over, since it holds no Wood for roads.

**Refused when:**
- both ends aren't land the side has explored;
- no Keep's range reaches an end or the road it joins;
- no Keep in reach holds the Wood.

**Nothing is built on a road.** A building's footprint may not include a road cell (`TerrainGrid.is_footprint_valid`), and neither may a Farm's field. Rails may cross roads.

## On the road

These apply to the side's own ground units (not Dragons or balloons):

| Unit | Off the road | On its side's road |
| --- | --- | --- |
| Most ground units | their speed | 1.3 × their speed: a Round Table Marine goes 4.0 → 5.2 m/s |
| Hearth-Wain | 5.5 m/s | 7.5 m/s (`UnitStats.road_speed`) |

The other side's units gain nothing, so an enemy Marine still walks 4.0 m/s on the road. Slow and Stimulus multiply in as before.

**The unit card.** While a unit stands on its side's road, the Speed on its card is its road speed with "· road" after it, such as "5.2 · road" for a Round Table Marine; off the road it is its own speed again (asked for in the play-test of 2026-12-10). Slow and Stimulus don't show there.

**Routes.** The side's units plan trips that start and end within about 24 m of its roads on a route grid of their own. On that grid a road cell costs 0.75 of an ordinary cell. The grid raises the cost of every cell off the road rather than lowering the road's, so the route search's straight-line estimate never overestimates, and it finds the quickest route. Trips elsewhere use the usual ground grid, which is cheaper to search.

While a unit walks:
- **Off the road:** its straight runs end where its route gets on the road.
- **On the road:** its runs keep to the road and end where its route leaves it.

So a unit stays on a bending road rather than cutting the corner.

In the test, a Marine walking from beside one end of a 60 m road to beside the other takes it: 11.8 s, against 13.8 s for an enemy Marine walking straight.

## Numbers

In `assets/economy/knights_rules.tres`, group Roads:

| Field | Value | Meaning |
| --- | --- | --- |
| `road_wood_per_metre` | 0.5 | Wood a metre of new road |
| `road_width` | 3 | Cells across |
| `road_speed_scale` | 1.3 | Speed on the side's road, for units with no `road_speed` |
| `road_path_weight` | 0.75 | A road cell's share of the usual route cost |

The Hearth-Wain's 7.5 m/s is `road_speed` in `assets/units/hearth_wain.tres`. 0, the default, means "movement speed × `road_speed_scale`".

## How it is built

- **`scenes/gameplay/road_network.tscn`** (`scripts/economy/road_network.gd`, `RoadNetwork`) is placed in every map with a SpellPreview: Two Lakes, Balanced, First Contact, the Arthurian skirmish and the mine-site and Ubermech exercises.
  - It plans roads (`route`, `cost_of`, `refusal`, `payer_for`) and lays them (`lay`).
  - Its `click()` and `follow()` drive the Road tool.
  - `build(from, to, team)` lays a road without the HUD, for tests and other players.
  - Laid roads are kept under `Laid`, and the plan under `Preview`.
- **`scenes/gameplay/road_segment.tscn`** is one straight run: a 3 m Sovereign Marquetry timber-parquet strip with a circular 16-ray Art Deco sunburst roundel at each end, so runs meet at any angle without a gap or z-fighting.
  - `assets/materials/roads/kings_road.tres` (`assets/shaders/kings_road_strip.gdshader`) draws 45° bleached ivory-ash and warm honey-oak chevron planks bounded by charred-ebony curb rails, brushed-brass joinery pins, and a recessed team-colored luminous centerline conduit. `RoadSegment.set_span()` sets per-instance `span_length` so chevrons stay unstretched at any run length.
  - `assets/materials/roads/kings_road_joint.tres` (`assets/shaders/kings_road_joint.gdshader`) draws the world-compass-aligned 16-ray wooden sunburst medallion and central domed team-color cabochon slightly above the strip. `RoadSegment.set_team()` tints the centerline and cabochons from `TeamPaint.paint_for(team)`.
  - The plan uses the same piece, showing only its strip, tinted green or red.
- **`TerrainGrid`** (`scripts/terrain/terrain_grid.gd`):
  - A road cell's `road` feature holds its team.
  - `lay_road()` marks the cells and builds the team's route grid on its first road (16 ms on the 500 m map).
  - `road_route()` finds the open-land path, on a grid of open land built the first time a road is planned.
  - `_sync_navigation()` keeps both grids up to date.
  - `actor_path(..., team)` picks the team's grid for trips near its roads.
  - `segment_open(..., road_team)` checks a lane stays on the road.
- **Units:** `unit_agent.road_scale()` multiplies into the step in `_walk`. `_aim_ahead()` keeps lanes to the road. `_plan()`, its re-plan and `InteractionApproach` pass the unit's team to `actor_path`.
- **HUD:**
  - The `Road` tile in `skirmish_hud.tscn`, after Rail, uses the `build_road` action (D in `project.godot` and `scripts/tools/setup_command_actions.gd`).
  - Its card, `sl_build_road.png`, is rendered from `scenes/models/road_card_view.tscn` by `render_hud_images.gd` (entry `road`). Its cobalt copy is in `command_cards/knights/`.
  - The guide's LAY ROAD mode shows the steps "Click the start", "Move to the end" and "Click to lay it".
- **`skirmish.gd`** handles the tool:
  - `placing_road` is part of `armed()` and `cancel_armed()`, and Esc and right-click cancel it.
  - Mouse motion sets the cursor, a left click calls `RoadNetwork.click`, and Backspace drops the start.
  - The map overlay shows the build pointer.

## Checks

- **New:** `tests/kings_roads_test.gd` (headless, in the suite):
  - **Laying:** a road between two Keeps 60 m apart costs 1 Wood for each 2 m and is paid by the Keep holding the Wood. It covers the open land within 1.5 m of its line. It is the player's alone, is drawn with the saved segment, is free to lay again, and refuses buildings.
  - **Speeds:** on the road a friendly Marine walks 5.2 m/s, an enemy one 4.0 m/s, and a Hearth-Wain goes 7.5 m/s. Their cards show "5.2 · road", "4.0" and "7.5 · road", and the Marine's shows "4.0" off the road.
  - **Routes:** from beside the road the player's route keeps to it and the enemy's doesn't, and the friendly Marine arrives sooner.
  - **Payment:** a road run on 70 m out from the Keep is paid by it. A road no Keep reaches is refused, and so is one whose Keep is short of Wood.
  - **HUD:** the Road tile (D, cobalt card, tooltip) arms the tool. Two clicks lay a road, with Shift going on from its end, and Esc drops it. The guide shows LAY ROAD. A Cyborg player has no Road tile.
  - **Fog:** on Two Lakes, a road into unexplored land is refused.
- **Updated:** `tests/command_cards_test.gd` counts 87 tiles.

## Not done

- **AI:** the Knights AI doesn't lay roads.
- **Fog:** an enemy's roads would show through fog. Only the Knights lay roads, and the AI plays the Cyborgs only.
- **Forest-walkers:** units that walk through forest plan on the forest grid, which has no road weighting. They still go faster on the road.
- **Lasting:** roads can't be destroyed or removed.
