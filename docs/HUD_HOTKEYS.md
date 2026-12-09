# HUD phase 1: hotkeys and selection

Phase 1 of the HUD plan (hotkeys, queuing and HUD modernization), approved on 2026-10-28 with the recommended defaults. Branch `feature/hud-commands`, stacked on `feature/vehicle-fuel`. These are new controls, not recovered design.

## How hotkeys work

- Each command button in `scenes/ui/skirmish_hud.tscn` (command card and cargo Supply panel) has an authored `Shortcut` holding an `InputEventAction`. The keys themselves live in the Input Map (`project.godot`), saved by `scripts/tools/setup_command_actions.gd`, so they can be rebound in one place.
- Godot only fires a shortcut for a button that is visible and enabled. A key therefore does exactly what clicking its button would do, and nothing when the button is hidden. That is why actions in different cards can share a key.
- The HUD adds the key to the button label, for example `Stop [S]`. Tooltips also list it.
- Typing in a text field, such as the route amount boxes, doesn't trigger shortcuts.
- The player can rebind the keys from the main menu or the pause menu (docs/CUSTOM_HOTKEYS.md, 2026-12-03). The table below gives the defaults.

## Keys

The current keys, as set on 2026-11-15. `scripts/tools/setup_command_actions.gd` and `setup_camera_actions.gd` save them to the Input Map.

| Card or page | Keys |
| --- | --- |
| Infantry and combat units | M Move (click a unit to follow it, `docs/FOLLOW.md`) · S Stop · A Attack · G Gather · F Fell (`docs/FELL.md`) · V Deliver · X Drop materials · R Repair · C Capture · R Derail · E Lay mine · Q Buy mine (Derailer, `docs/DERAILER.md`, `docs/MINES.md`; changed 2026-11-25) · Q Mist, W Slow (Grail Sentinel, `docs/MIST_AND_SLOW.md`) · T Auto-refuel (vehicles) · right-click a friendly train at a station to board it (foot units, `docs/ROUND3_TROOP_TRAINS.md`) |
| Cargo truck / Train | M Move · S Stop · T Auto-refuel · D Deploy/Pack supplies · E Load · V Unload · C Trips · W Worksite (not Trains) · U Disembark (Trains with riders, `docs/ROUND3_TROOP_TRAINS.md`) |
| Depot truck | M Move · S Stop · T Auto-refuel · D Deploy |
| Depot | D Depot truck · V Cargo vehicle · T Train · C Make crates · S Expanded Storage (docs/DEPOT_STORAGE.md) · X Cancel production (the Generator settings are sliders on the Depot panel, docs/DEPOT_PANELS.md) |
| Keep | F Forester Maiden · W Warhound · L Launch balloon, which opens its manifest (docs/AIR_BALLOON.md) · P Found Keep (Sky-Pavilion, `docs/ROUND3_SKY_PAVILION.md`) · C Make crates · X Cancel production |
| Production building | F Infantry · S Scout · G Grenadier · T Tank · C Derailer · D Drone · Q Übermech |
| Temple of Science | R Mining Trains · N Minelaying (`docs/MINES.md`) · X Cancel research |
| Generator | R Pause/Resume · W Burn wood · C Burn coal · E Burn either · F Focus Depot |
| Foundry / Forge (`docs/UPGRADES.md`) | Q, W, E, R: the next level of each upgrade line (Foundry: Infantry Weapons, Infantry Armour, Vehicle Weapons, Vehicle Armour; Forge: Arms, Mail) · X Cancel research |
| Construction plan | X Cancel plan |
| Build page (B) and Worksite page | D Depot · G Generator · H Hydro Dam (Build page only, on maps with dam channels; `docs/ROUND3_CYBORG_ECONOMY.md`) · B Barracks · T Tank Factory · S Temple · F Foundry (docs/UPGRADES.md; O until 2026-12-03) · C Coal Mine · R Rail · L Railhead (both sides, Build page only; `docs/ROUND3_TROOP_TRAINS.md`) · P Pin payer (Build page only) · Esc Back. Knights: K Keep · A Academy · F Farm · E House (docs/KNIGHTS_ECONOMY.md; H and U until 2026-12-03) · Y Dragon Yard, then R Rail (docs/KNIGHTS_RAIL.md) · D Road (King's Roads, `docs/KINGS_ROADS.md`; the Cyborg Depot tile, also D, is never on the same page) · O Forge (docs/UPGRADES.md). Iron Mines are part of the map and have no tile (docs/PERMANENT_IRON_MINES.md); the tile's action keeps I for when the rule is off |
| Dragon Yard | D Azure Dragon · H Hearth-Wain (`docs/ROUND3_HEARTH_WAIN.md`) · T Train (docs/KNIGHTS_RAIL.md) |
| Hearth-Wain | the Cargo truck's keys, with D Pitch Hearth / Pack up the Hearth and no Worksite (`docs/ROUND3_HEARTH_WAIN.md`) |
| Chapterhouse, Dragon Yard, Forge | Z Stoke Brazier (`docs/ROUND3_KNIGHTS_COAL.md`) |
| Laying rail (`docs/RAIL_PLANNING.md`) | click two buildings to connect · the suggested track follows the cursor · click or Enter lays it · Backspace takes back the last pick · Esc stop |
| Load page | A Iron · E Energy · W Wood · C Coal · F Food (Knights, and any train) · X Clear · Esc Cancel. Shift fills free slots. As the Keep's balloon manifest it has no Energy |
| Make crates page | A Iron · E Energy · W Wood · C Coal · Esc Cancel. Shift makes five |

Right-click one of your own units to make the selected units follow it (`docs/FOLLOW.md`). Right-click the Fell card to switch autocast Fell (`docs/FELL.md`). With a building selected and no units, right-click sets its rally point (`docs/RALLY_POINTS.md`).

Camera: arrows pan (Shift for fast), wheel zooms, **O** overview, **Space** focus HQ, **Home** focus selection, hold **Alt** to show every health bar. There is no rotate key. Space is read before the HUD, so a HUD button that still has focus after a click never takes it as a press. A focused text field or dropdown, or an open popup or dialog, keeps Space instead. **F10** opens the playtest tools.

## Selection

- **Shift-click** a unit to add it to the selection or remove it. Shift-click on empty ground keeps the selection. Shift-click on a building selects the building as usual.
- **Shift-drag** adds the boxed units. Shift may be pressed before or during the drag (`docs/SELECTION_PORTRAITS.md`).
- **Portraits** of a multiple selection: click keeps one unit, Shift-click removes it, Ctrl-click keeps its type, Ctrl+Shift-click removes its type.
- **Double-click** or **Ctrl-click** a unit to select every friendly unit of the same type that is on screen (Ctrl-click asked for on 2026-11-22). On a building, both select your buildings of its type on screen.
- **Ctrl+Shift-click** a unit to add every friendly unit of its type on screen to the selection; that type becomes the primary.
- **Tab** steps the primary through the types of a mixed selection, in portrait order, and **Shift+Tab** steps back (2026-11-22). The primary is the unit whose command card and stats show and whose portrait is outlined: the first selected unit of its type. Each new selection or recalled group starts from its first type: a spell caster's, else a cargo vehicle's, else the first selected (docs/SELECTION_PORTRAITS.md). With one type selected, or a command or placement armed, Tab does nothing. Tab is read before the HUD, so a focused button never takes it.
- **Ctrl+1–9** saves the selected units as a group. **1–9** recalls it. Pressing the same number again within 0.4 s centres the camera on the group. Dead units drop out of groups, and recalling an empty group leaves the selection alone. The groups also show as tabs above the console: click one to recall it, right-click one to save the selection to it (docs/CONTROL_GROUP_BAR.md).

## Not included

- Build menu buttons (Depot, Generator, structures) have no keys yet.
- Mixed selections show the primary type's card only; Tab changes which.
- The Supply panel still replaces the command card. Merging them is part of the Phase 4 layout work.
- Command queuing (Phase 3) and playtest tools (Phase 2).

## Validation

- `tests/hud_hotkeys_test.gd` (headless) checks:
  - the Input Map keys, the camera key moves, and that every button shortcut has a key;
  - no duplicate keys on the Infantry, Tank, Cargo or Depot cards;
  - key labels;
  - M arming Move and S stopping a unit;
  - a hidden button's key doing nothing, T on the Tank card and the Supply panel, and a focused text field blocking D;
  - Shift toggle and add, double-click and Ctrl-click same-type selection, Ctrl+Shift-click adding a type, and control group save, recall and pruning;
  - Tab and Shift+Tab stepping the primary through three types in portrait order, the outline and card following it, and Tab doing nothing with one type.
- `tests/hud_hotkeys_runtime_check.gd` (rendered) uses real window clicks and key presses. Its screenshots are `infantry_keys`, `group_recalled` and `tank_keys`.
- Needs a human playtest for feel and key choices.
- All 29 headless suites passed through `ci/run_headless_checks.sh` on Windows, and every rendered check passed except the known `mobile_supply_runtime_check` failure that predates this branch.
- In one batch run, `fuel_runtime_check` and `hud_hotkeys_runtime_check` each failed once on their first synthetic click. Both then passed 12 out of 12 re-runs, so this looks like the real cursor interfering with the window, not a code failure. Treat a single failure there as a reason to re-run, not as proof.
