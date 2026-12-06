# Rally points

Asked for on 2026-11-18: buildings send the units they make to a rally point.

## Setting one

- **Set:** select your Barracks, Tank Factory, Depot or another building that trains units, with no units selected,
  and right-click the ground or the minimap.
- **Still being built:** a construction site of such a building takes a rally point the same way, and the finished
  building keeps it (2026-12-03).
- **Several buildings:** with buildings of any types selected (Shift-click, a box, or a control group), one right-click
  sets the same rally point on every one of them that trains units (2026-12-03).
- **Add stops:** Shift-right-click adds a stop after the last one, up to 8. A new unit goes through them in order, like Shift-queued orders.
- **Gather:** a right-click on a forest or another resource makes it a gather stop. Units that gather (Infantry) gather there; other units just drive to it.
- **Clear:** a right-click on the building (or site) itself clears its rally points. New units then wait by the exit, as before.
- **Show:** with the building selected, its rally path is drawn as a green dashed line from the building, with a flag
  at each stop; with several selected, each one's path shows.

## Which units

- **Barracks and Tank Factory:** everything they make.
- **Depot:** its Cargo vehicles, Depot trucks and the free construction Infantry of a new Depot. Trains stay on their track.
- **Keep, Academy, Dragon Yard:** the units they train.
- **No rally:** buildings that train no units. The Temple of Science, Foundry and Forge only research, so a right-click
  with one selected does nothing.

A unit made with a rally point starts on it straight away. An order you give it replaces the rally orders.

**The side it leaves by:** a unit made with a rally point comes out on the side of the building facing its first stop
(asked for on 2026-12-06): the free cell round the building nearest the stop, so a rally to the north-east sends it out
by that corner. Without a rally it leaves by the middle of the south side, else east, west or north, as before.
Flyers still lift off the roof, a Depot truck still rolls off its assembly strip, and trains stay on their track.

## Code and checks

- `scripts/production/rally.gd`: which buildings take a rally (`takes`), adding stops, sending a new unit along them,
  and the path to draw.
- `rally_points` on `production_building.gd` (with `makes_units`), `depot.gd` and `construction_plan.gd`, which hands
  them to the finished building; `plan_spec` in `depot_network.gd` says whether a site's building makes units.
- `rally_building`, `rallied_buildings` and `set_rally` in `skirmish.gd`.
- `rally_paths` in `map_overlay.gd`.
- `scripts/production/production_exit.gd`: `find_cell` and `first_free` take the first stop (`Rally.first_point`) and
  pick the free cell nearest it; the Barracks, Tank Factory, Academy and Dragon Yard, the Keep, and the Depot's Cargo
  vehicles and construction Infantry use it.
- `tests/rally_autofell_test.gd` (headless):
  - setting a stop, adding one with Shift, and the drawn path;
  - a new Infantry following both stops, and leaving by the side facing the first;
  - the exit facing a rally to the north, west, south or south-east, and the middle of a side with no rally;
  - a forest stop that gathers;
  - a right-click with units selected still ordering them;
  - clearing the rally;
  - a Depot's cargo vehicle using it;
  - a Temple of Science taking none;
  - a Tank Factory site taking one, and the finished factory keeping it for its first unit;
  - a Barracks, Tank Factory, Temple and Depot selected together sharing one rally (not the Temple).
- `tests/inspect_select_test.gd` (headless) covers Shift-click across types and box selection of buildings.
- `tests/rally_runtime_check.gd` (rendered) saves `rally_barracks` and `fell_autocast` in `rally_work/`.
