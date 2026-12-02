# HUD readouts: map extras, hub pills and group mode

Asked for on 2026-12-01 ("Let's do 5 and 6"), item 5 of the HUD suggestions in the round 3 audit. The production
queue display, item 6, is in docs/PRODUCTION_QUEUE.md.

## On the map (`scripts/ui/map_overlay.gd`)
- **Badges over units.** A row of small round badges over a unit's bars says what is on it now:
  - a gold double chevron for a Stimulus;
  - an amber cracked shield for Sundering Lances;
  - a blue chain for a Slow;
  - a teal leaf for Forest Camouflage while it hides the unit.
  - Another side's units show theirs only while you can see them, and never their camouflage.
  - The icons are `assets/ui/icons/stimulus.svg`, `sunder.svg`, `slow.svg` and `camouflage.svg` (`STATUS_BADGES`). `unit_agent.gd` gained `slowed()` to match `stimulated()` and `sundered()`.
- **The Stimulus mark.** A Grail Sentinel's mana bar has a light mark at a Stimulus's cost (35 of 200 mana), so you
  can see at a glance whether it can cast one.
- **The raw-material ceiling mark.** A Depot's Iron, Wood and Coal stop at 1,400 of its 2,000 storage
  (`DepotRules.raw_material_ceiling`). Its storage bars mark how far they can go:
  - the bar over a hovered or selected Depot;
  - the Depot storage panel at the top right;
  - the storage in the selection column.
  - The bar shows Energy first, so the mark sits at Energy's share plus 1,400 (`MapOverlay.tick_at`). A Keep's ceiling is its whole store, so its bars have no mark.
- **The payer line.** With one of your construction plans selected, a faint dashed gold line runs from it to the
  Depot, Keep or Hearth-Wain that pays for it (its `payer`), with a small ring at the payer. Finished buildings had one
  too, to their `assigned_depot`, until the play-test of 2026-12-01: the owner didn't care for it, so it was dropped.

## Hub pills (`HubRibbon`, top left)
- **A pill for each hub.** Each of your Keeps, Depots and pitched Hearth-Wains gets a pill, in that order. It shows
  the hub's picture and how full its storage is ("72%"); a Hearth-Wain's shows its Food.
- **The pill's edge:**
  - gold while the hub is selected;
  - red while it is under attack;
  - amber when its storage is nearly full (90%), or a Depot's Iron, Wood and Coal are at their ceiling;
  - bronze otherwise.
- **The hint** names the hub and says what the edge means.
- **Clicking:** a click selects the hub alone, and a double click also takes the camera to it.
- **Placement:** the ribbon takes the top left corner; the housing plaque is at the top right since the play-test of
  2026-12-01 (docs/HUD_CONSOLE.md). The play-test, Depot and production panels stack under the ribbon. It is hidden
  while spectating.
- Hubs come and go, so the pills are drawn by one saved node, `scripts/ui/pill_row.gd`. It draws the pills and
  reports clicks. No nodes are made at runtime.

## A group of units
- **Type pills.** With two or more types selected, a row of pills replaces the name line over the portraits: one per
  type, each its picture and "×N".
  - The type the command card shows has a gold edge.
  - Click a pill (or press Tab) to put that type on the card. Ctrl-click keeps only that type; Shift-click removes it.
  - The pills take the name line's place, so the bottom panel keeps its height.
- **Under-bars.** Under each portrait's health bar, a thin bar shows a Grail Sentinel's mana in blue, or a vehicle's
  fuel. Fuel is green, or amber when low or empty.
- **The summary,** at the top of the Context column, over the outlined unit's stats:
  - how many units, and the housing they take on a Knights side;
  - the casts the group's Sentinels hold between them: "Casts ready · Stimulus 3 · Mist 3", plus Slow once it is
    researched;
  - how many are wounded or low on fuel, or "All at full health".
  - It also says how many units the portraits can't show (more than 33).

## Checks
- **Test:** `tests/hud_readouts_test.gd`:
  - **Badges:** a stimulated Marine and a slowed enemy wear their badges; an unseen enemy wears none.
  - **Marks:** the Sentinel's Stimulus mark is at 35 / 200. A Keep has no ceiling mark. A Depot's mark comes after its
    Energy, on the map and in the storage panel.
  - **Payer line:** a House plan's line ends at the Keep it is pinned to; the Academy and the Keep have none.
  - **Hub pills:**
    - the Keep's pill is at the top left, the housing plaque at the top right, the ribbon sized to its pills;
    - clicking it selects the Keep alone, and its edge goes gold;
    - its edge is red under attack;
    - the ribbon is hidden while spectating;
    - a Depot at its ceiling is amber, and its hint says why.
  - **A group of Sentinel, Marine and Forester:**
    - three type pills in place of the name line;
    - the three units and their housing, with the Sentinel's casts;
    - the Sentinel's mana under its portrait, and no under-bar on the Marine;
    - clicking the Marine's pill puts the Marine on the card;
    - a wounded unit is counted.
  - **Other selections:** one type shows the name line again; one unit shows no summary. A Cyborg group's summary has
    no housing, and its truck's fuel shows under its portrait.
- **Layout:** `hud_scaling_test`, `hud_steady_layout_test`, `compact_grid_test` and `unit_portraits_test` still pass.
  The bottom panel keeps its height with a mixed group.
