# Inspecting enemies and selecting buildings together

Asked for in the playtest of 2026-11-18.

## Enemy units and buildings

- **A click on an enemy unit inspects it.** The bottom panel shows its type, team, health and stats (the stat grid
  and abilities line), and its team marker shows under it. Your units are deselected. Its side's upgrades show in
  its damage and on its abilities line (docs/UPGRADES.md).
- **Hidden on enemy units** (playtest of 2026-11-19): what they are doing, their order queue, fuel, cargo, a cargo
  truck's crates and route, and the nearest Depot. The marks over enemy units also leave out carried resources, fuel
  warnings and a cargo truck's storage; they show health only.
- **Enemy buildings** were already shown this way: health, team, storage and production state.
- **Read only:** the command card stays empty and the title reads "ENEMY UNIT · INSPECT". Right-click with nothing
  of yours selected gives no order; select your own units and right-click the enemy to attack it.
- A box drag still selects only your units. An inspected enemy that dies is no longer shown.
- **Code:** `pick_object` in `selection_manager.gd` picks enemy units (only visible ones); the inspected unit is held
  in `game.selected_building`, which `skirmish_hud.selected_object()` shows when no units of yours are selected.

## Several buildings

| Input | Effect |
| --- | --- |
| Double-click your building | Selects your buildings of that type on screen; the clicked one is first |
| Shift-click your building | Adds or removes it, whatever its type (while no units are selected) |
| Drag a box with none of your units in it | Selects your buildings in it, those that train units first; with Shift they join the selection |
| Click a portrait | Keeps only that building |
| Shift-click a portrait | Removes that building |
| Ctrl-click a portrait | Keeps only buildings of its type; with Shift too, removes them |
| Ctrl+number | Saves them all as a control group |

Construction sites count as buildings here: Shift-click adds one, a box takes them, and double-click on one selects
your sites of the same building.

With several of one type selected:

- The name reads "3 × Barracks" and a portrait shows each one, with its health.
- The card shows the first building's commands.
- **Production:** a produce button (and a Depot's truck and cargo buttons) queues at the selected building with the
  shortest queue, among those that can pay from a friendly Depot. Pressing it again spreads the work.
- **Applied to all:** the power slider, rally points (set and cleared), and generator pause and fuel.
- **First building only:** the Depot assignment, Make crates and trains.

With different types selected (2026-12-03), the title reads "4 BUILDINGS SELECTED" and a portrait shows each building
(a site's bar shows how far it is built). The card shows the first building, and its commands go to the selected
buildings of its type. A right-click sets one rally point for all of them that train units (docs/RALLY_POINTS.md).

**Code:**

- `game.selected_buildings` holds them; `selected_building` is the first.
- `game.select_buildings()` sets them, and every selected building shows its team marker.
- `skirmish_hud.same_buildings()` and `least_busy()` route the commands; `all_buildings()` lists every selected
  building and site for the portraits.
- `selection_manager.buildings_in()` finds the buildings in a box.

## Checks

`tests/inspect_select_test.gd` (headless) covers:

- an enemy unit inspected with no orders;
- double-click on three Barracks;
- production going to the shortest queue;
- power and rally applied to all;
- Shift-click to remove and add, and Shift-click adding a Depot to the Barracks with one rally for all four;
- control groups and portraits;
- a box with no units selecting the Barracks in it.
