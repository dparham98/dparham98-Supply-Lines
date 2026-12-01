# HUD console: five bays and a 4 × 4 grid

Asked for on 2026-12-01 ("Let's do 7"), item 7 of the HUD suggestions in the round 3 audit. The bottom panel becomes
a console of five bays, the Depot, storage and production panels move down into it from the top corners, and the
command card grows to 4 × 4 so the Build page fits on the same grid. The owner chose:
- **Letter keys stay.** Every tile keeps its letter key, and B still opens the Build page (`docs/HUD_HOTKEYS.md`).
- **A new painted frame.** Each faction gets a new full-width frame with the bay dividers painted in, made from its
  current frame art by a tool.

## The bays

Left to right in `Bottom/Body/Row` (`scenes/ui/skirmish_hud.tscn`), with x measured in the 1600 × 900 picture
(`docs/HUD_SCALING.md`):

| Bay | Node | x | Holds |
|---|---|---|---|
| 1 | `MapColumn` | 30–238 | the minimap |
| 2 | `Info`, `Context` | 260–832 | the selection: name, health, bars and notes (`Info`, 288), then its stats (`Context`, 262) |
| 3 | `Logistics` | 854–1140 | storage, energy and production power (286) |
| 4 | `Ornament` | 1162–1340 | the portrait frame |
| 5 | `Commands` | 1362–1570 | the command grid, or the Build page (208) |

- **The gaps** between bays are 22 units (the row's separation, 18 before). A painted pilaster stands in the middle of
  each gap between bays, at x 249, 843, 1151 and 1351. `Info` and `Context` share bay 2, so no pilaster stands between
  them.
- **A group** (portraits showing) widens `Info` to 572, so its portraits fill bay 2 (`INFO_WIDTH`,
  `GROUP_INFO_WIDTH` in `skirmish_hud.gd`).
  - **A group of units:** its summary and stats (`Context`) sit in bay 3, and the logistics bay hides (`unit_group`).
  - **A group of your buildings** (double-click your Barracks): the logistics bay keeps bay 3 and the stats hide,
    since power and the Depot's settings apply to all of them. The building's own stats show again once one is
    selected.
- **The placement guide** (`Guide`) is 572 wide, filling bay 2 while you lay rail or place a building.

## The logistics bay

`Logistics` holds three sections, which were floating panels at the top of the screen until now:

| You select | The bay shows |
|---|---|
| your Depot, a Generator using it, or an Iron Mine or plan in its range | its storage, then its energy banking and Generator sliders |
| your production building with a power slider (`max_power` above 1) | its Depot's or Keep's storage, then Production speed |
| your Keep | its storage |
| a unit, or another side's building | nothing; the frame shows an empty bay |
| a group of units | the group's summary and stats instead |
| a group of your buildings | as for the first of them, in place of the stats |

- **Which Depot:** the one in context, as before (`context_depot`, `docs/DEPOT_PANELS.md`).
- **Energy or power, not both.** With a production building selected, the power section takes the place of the energy
  section; select the Depot to see its energy.
- **No cards.** The sections have no background of their own (`bay_section`, an empty style); the frame draws the bay.
- **Made to fit 210 units of height:**
  - the energy section has no title, since the storage head above it names the Depot;
  - each slider sits on its label's row;
  - the banking bar is 6 units tall;
  - notes are one line, ending in "…" if longer, with the whole note in the hint;
  - "Coal kept for vehicles" is now "Coal kept".
- **Spectating** hides the energy and power sections, as before.
- **The alert feed** keeps the top right, 12 units from the top (`FEED_TOP`). It no longer moves down under a storage
  panel.

## The command grid

- **4 × 4.** `Commands/Main` is 196 × 196, with sixteen dimmed slots (`Main/Slots/Slot0`–`Slot15`). Every command
  keeps its slot in `SLOTS`. Cancel plan moves from slot 11 to slot 15, the bottom right, where Back sits on the Build
  page.
- **The Build page uses the same grid.** `Commands/BuildMenu` has its own sixteen dimmed slots.
  - `place_build_tiles` fills the grid from the top left with the tiles shown.
  - Pin (P) and Back (Esc) keep slots 14 and 15 (`BUILD_FIXED`).
  - The Cyborgs have 12 tiles on First Contact and 13 on Two Lakes, which adds the Hydro Dam. The Knights have 12.
  - Fourteen tiles fit before Pin.
- **The payer line** has moved from above the tiles to the selection column's state line, under "Construction plans":
  - "Pays: Auto (nearest)";
  - "Pays: Depot 2 only";
  - "Pays: pin lost · plans wait";
  - on a truck's Worksite page, "Delivers: exact materials".
  - Its explanation is in the column's hint, after the page's own (`bank_line`, `bank_hint`).

## The frames

`scripts/tools/make_console_frames.gd` paints both frames from the existing art.

| Frame | Faction | Source |
|---|---|---|
| `assets/ui/hud_console_frame.png` | Cyborgs | `hud_frame.png` |
| `assets/ui/knights_hud_console_frame.png` | Knights | `knights_hud_frame.png` |

Each frame is 1604 × 309, made in three steps:
1. **The old frame,** stretched as `HudFrame` used to stretch it: two halves, each nine-patched. It is now baked once
   at full width, so crest, corners and bottom ornament keep their shape.
2. **Each pilaster's shaft,** 11 columns wide, from one row of the frame's own side trim: dark edges round gold
   flutes for the Cyborgs, and dark, gold and ivory for the Knights.
3. **Its caps,** from the ornament in the middle of the bottom border, shrunk to fit the gap:
   - the bronze fan for the Cyborgs;
   - the gold keystone for the Knights;
   - one hangs upside down under the header strip, and one stands upright at the foot.

`HudFrame/Left` and `HudFrame/Right` each show half of the frame, unstretched. The 440 × 147 frames stay as the
tool's source (`docs/HUD_LAYOUT.md`).

Rerun the tool after changing the frame art or the bays' widths, and update `PILLARS` to match the gaps:

```
Godot --headless --path . -s scripts/tools/make_console_frames.gd
Godot --headless --path . --import
```

## Checks

`tests/hud_console_test.gd` (headless) checks:
- **The frames:** both images exist at 1604 × 309, with each pilaster painted and the panel clear between them.
- **Cyborgs, on First Contact:**
  - the console frame;
  - the three sections under `Logistics`;
  - the feed at the top;
  - the sixteen slots and `SLOTS` within them, with Cancel plan at 15.
- **The bays:** each state stays inside its bays:
  - a unit;
  - a Depot (storage and energy);
  - a Barracks (storage and power);
  - two Barracks (portraits across bay 2, power in bay 3, no stats);
  - a group of units (`Info` 572, `Context` in bay 3, no logistics).
- **The Build page:** 12 tiles on First Contact, and 13 on Two Lakes in the order Depot, Generator, Hydro Dam,
  Barracks.
- **Knights, on their map:**
  - their frame and slot style;
  - a Keep showing storage only;
  - an army selection;
  - a 12-tile Build page.
- **Every Build page:** Pin and Back at the bottom right, and the payer line in the state line.

**Updated tests:**

| Test | What changed |
|---|---|
| `compact_grid_test` | the Build page on the grid |
| `bottom_hud_test`, `truck_worksites_test` | the payer line |
| `generator_limits_test` | slider paths, the bay, the feed |
| `production_power_test` | the panel's path |
| `main_menu_test` | the frame paths |

**Rendered checks,** at 1600 × 900:
- `depot_panels_runtime_check`: the sections fit the bay, between the selection and the portrait;
- `production_power_runtime_check`: the power section sits inside the bottom HUD, clear of the storage.

## Play-test

1. **A Depot:** select it. Its storage and energy fill bay 3, the sliders work, and hovering a cut-off note shows all
   of it.
2. **A Barracks:** select it and raise its power. Storage and Production speed show in bay 3.
3. **A Keep (Knights):** select it. Bay 3 shows its storage only.
4. **Groups:**
   - Box-select some units. The portraits run across bay 2 and the group's stats sit in bay 3.
   - Double-click a Barracks with others on screen. The portraits run across bay 2, and power in bay 3 applies to all
     of them.
5. **The Build page:** press B.
   - The tiles fill the grid, with Pin and Back at the bottom right.
   - The selection column reads "Pays: Auto (nearest)".
   - Pin a Depot, and it reads "Pays: Depot … only".
6. **A Cargo truck's Worksite page** reads "Delivers: exact materials".
7. **A construction plan:** its Cancel tile is at the bottom right, and X still cancels it.
8. **Alerts:** they show at the top right, and nothing covers them.
9. **Both frames:** play once as each faction.
