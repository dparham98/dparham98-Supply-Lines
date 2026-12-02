# HUD console: five bays and a 4 × 4 grid

Asked for on 2026-12-01 ("Let's do 7"), item 7 of the HUD suggestions in the round 3 audit. The bottom panel becomes
a console of five bays, and the command card grows to 4 × 4 so the Build page fits on the same grid. The owner chose:
- **Letter keys stay.** Every tile keeps its letter key, and B still opens the Build page (`docs/HUD_HOTKEYS.md`).
- **A new painted frame.** Each faction gets a new full-width frame with the bay dividers painted in, made from its
  current frame art by a tool.

## After the first play-test (2026-12-01)

The first version moved the Depot, storage and production panels into the third bay. The owner: "The logistics bay
information should still be at the top left and right like it was before. The housing indicator can go on the top
right. I may want to use the logistics bay space for something else later. I like the frames." So:
- **The corner panels are back as they were** (`docs/DEPOT_PANELS.md`, `docs/PRODUCTION_POWER.md`): the Depot's energy
  at the top left, the production power under it, the storage at the top right with the alert feed under it.
- **The third bay is kept free** for later, but for a group's stats (below).
- **The housing plaque** moved from the top left to the top right, over the storage panel and the feed (beside it
  since the second play-test, below). The hub pills (`docs/HUD_READOUTS.md`) now have the top left to themselves, with
  the play-test, Depot and production panels under them.
- **No payer line from finished buildings.** "I don't really care for barracks and other buildings having lines
  connecting them to their depot/keep." A construction plan kept its line, as its payer may be pinned, until the
  second play-test (below).
- **Cancelling a plan leaves its materials on the site.** What was already built in goes back onto the site as piles,
  as the piles and crates lying there already stayed (`docs/SITE_CONSTRUCTION.md`).

## After the second play-test (2026-12-01)

The owner: "unfinished buildings don't need the lines either. The housing can be beside the storage panel. There
doesn't need to be a non-energy storage ceiling for depots, and thus the tracker for that doesn't need to be there
either." Then a screenshot, in fullscreen, of the console with a Farm selected. So:
- **No payer lines at all.** A selected construction plan no longer draws one either (`MapOverlay` has no
  `payer_line`).
- **The housing plaque sits beside the storage panel:** at the top, to the left of the panel's corner (the panel is 300
  wide, 12 from the edge, with an 8 gap). The storage panel is back at the very top right, as on main. The plaque keeps
  its place while the storage panel is hidden, so selecting a Keep doesn't move it. The alert feed stacks under both.
- **No raw-material ceiling for a Depot,** and no tracker for it: the storage panel's Ceiling row and the mark on the
  storage bars are gone (docs/ROUND3_CYBORG_ECONOMY.md). A full Keep's warning stays, as its own label
  (`StoragePanel/Storage/Full`).
- **Long details no longer make the console taller.** The Farm's text wrapped to 8 lines in the 288-wide column, so
  the column grew to 249 and the console to 311, and the painted frame no longer fit it: the header line and its
  buttons sat on the frame's top border. `Info/Details` now fills what is left of the column and ends in an ellipsis
  when its text doesn't fit; the whole text is then its hint (`_tip_details`).

## The bays

Left to right in `Bottom/Body/Row` (`scenes/ui/skirmish_hud.tscn`), with x measured in the 1600 × 900 picture
(`docs/HUD_SCALING.md`):

| Bay | Node | x | Holds |
|---|---|---|---|
| 1 | `MapColumn` | 30–238 | the minimap |
| 2 | `Info`, `Context` | 260–832 | the selection: name, health, bars and notes (`Info`, 288), then its stats (`Context`, 262) |
| 3 | none | 854–1140 | free for later; a group's stats |
| 4 | `Ornament` | 1162–1340 | the portrait frame |
| 5 | `Commands` | 1362–1570 | the command grid, or the Build page (208) |

- **The gaps** between bays are 22 units (the row's separation, 18 before). A painted pilaster stands in the middle of
  each gap between bays, at x 249, 843, 1151 and 1351. `Info` and `Context` share bay 2, so no pilaster stands between
  them.
- **The third bay** is plain panel: `Ornament` stretches across it and draws the portrait frame at its right.
- **A group** (portraits showing), of units or of your buildings, widens `Info` to 572, so its portraits fill bay 2.
  Its stats (`Context`) then sit in bay 3 (`INFO_WIDTH`, `GROUP_INFO_WIDTH` in `skirmish_hud.gd`).
- **The placement guide** (`Guide`) is 572 wide, filling bay 2 while you lay rail or place a building.
- **The details** (`Info/Details`) fill what is left of `Info` under the health and bars. Text too long for them ends
  in an ellipsis, with the whole text as the hint, so the panel never grows past 272 (see the second play-test).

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
  - the Depot, storage and production panels at the top of the screen, and no logistics bay;
  - the sixteen slots and `SLOTS` within them, with Cancel plan at 15.
- **The bays:** each state stays inside its bays, and only a group's stats come into bay 3:
  - a unit;
  - a Depot (energy top left, storage top right, the feed under it);
  - a Barracks (power under the Depot panel);
  - two Barracks (portraits across bay 2, stats in bay 3, power still top left);
  - a group of units (`Info` 572, `Context` in bay 3).
- **The Build page:** 12 tiles on First Contact, and 13 on Two Lakes in the order Depot, Generator, Hydro Dam,
  Barracks.
- **Knights, on their map:**
  - their frame and slot style;
  - a Keep: its storage in the top right corner with the housing plaque beside it, the feed under both, the hub pills
    at the top left; the plaque keeps its place with nothing selected;
  - an army selection;
  - a Farm: the panel stays 272 tall, its text ends in an ellipsis inside it with the whole text as its hint, and a
    Keep's shorter text has no hint;
  - a 12-tile Build page.
- **Every Build page:** Pin and Back at the bottom right, and the payer line in the state line.

**Updated tests:**

| Test | What changed |
|---|---|
| `compact_grid_test` | the Build page on the grid |
| `bottom_hud_test`, `truck_worksites_test` | the payer line in the state line |
| `main_menu_test` | the frame paths |
| `hud_readouts_test` | no payer lines; no ceiling mark on the storage bars; a Depot's pill amber only when nearly full; the hub pills at the top left |
| `playtest_fixes_nov29_test` | the housing plaque at the top right, beside the storage panel |
| `site_construction_test` | cancel puts built-in iron back on the site |
| `cyborg_iron_and_dam_test` | a Depot takes Iron and Wood past 1,400, until its storage is full |
| `round3_playtest_fixes_test` | a full Keep's warning (`Storage/Full`); a Depot has no ceiling and no warning |

## Play-test

1. **A Depot:** its energy panel at the top left and storage at the top right, as before the console.
2. **A Barracks:** Production speed under the Depot panel. Double-click two Barracks: their portraits fill bay 2, and
   power applies to both.
3. **A Keep (Knights):** the Keep's storage in the top right corner, the housing plaque beside it, the hub pills at
   the top left. Deselect: the plaque stays where it was.
4. **A group of units:** portraits across bay 2, with the stats in bay 3.
5. **The Build page (B):**
   - the tiles sit on the grid, with Pin and Back at the bottom right;
   - the selection column reads "Pays: Auto (nearest)";
   - pin a Depot to see "Pays: … only".
6. **A construction plan:** its Cancel tile is at the bottom right, and X still cancels it. Cancel a part-built plan:
   all its iron is left on the site as a pile.
7. **No payer lines:** neither a selected plan nor a selected Barracks draws one.
8. **A Farm:** the console keeps its height; its text ends in "…", and hovering it shows the rest.
9. **A Depot's storage:** workers keep dropping Iron and Wood past 1,400, with no Ceiling row under its storage bar.
10. **Both frames:** play once as each faction.
