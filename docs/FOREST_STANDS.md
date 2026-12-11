# Forest stands

The play-test of 2026-12-11 found forest tiles "messy and small", which made felling complicated. A forest tile is
now a **stand**: the Forest cells of one 2 × 2 m block of the grid. A stand is cut, felled, selected and drawn as one.

## What a stand is

- **The block:** the map's cells are still 1 m, and pathing, building and the drawn ground still use them. A stand
  is the Forest cells of the 2 × 2 block a cell falls in (`TerrainGrid.stand_of`, `STAND_CELLS`). Blocks start at
  even cells, so they line up with the tree clumps most maps already draw two cells to a side (`ForestStateVisuals`).
  At a forest's edge a stand may have only one to three cells.
- **Its wood:** `forest_wood_per_tile` (20) for each of its Forest cells, so a full stand holds 80. Wood per square
  metre, and so the map's total, is as before. `forest_amount(cell)` reads the stand's wood from any of its cells, and
  `harvest_forest` takes from it. `forest_reserves` is keyed by stand.
- **Falling:** when its last wood is taken, every cell of the stand opens at once (`clear_forest`). A vehicle that
  crushes forest, or a replay clearing a cell, clears the whole stand too.
- **Its handle:** one `forest_harvest_source` per stand, in the `forest_cells` group, standing at the stand's middle
  (`stand_center`). Its `cell` is the stand's anchor (`stand_anchor`): its first Forest cell, row by row. Every
  cell of the stand answers with the same handle, so workers gathering or felling it stand round the one middle.
- **The card:** a selected forest tile reads "Tile 2 × 2 m", its wood out of the stand's full amount, and "This wood:
  N tiles" counts stands.

## Felling

- **A click** fells the lane of trees to the clicked spot (docs/FELL.md) and the stand clicked, nothing round it.
  `fell_radius_cells` is gone.
- **A box:** with Fell armed, dragging a box puts a white circle under every stand whose middle is inside the box on
  screen, as units are box-selected, and updates as the box changes (`fell_box_stands`, `fell_drag_stands`). On
  release exactly those stands are ordered.
- **The list:** a box order hands every worker the one list of stands (their anchors). A worker takes the nearest
  stand no other worker is felling or making for, and a felled stand is struck off the list for all of them, so the
  list empties as the job is done. This replaces the cached `fell_cleared` boxes. Autocast fells one stand at a time.
- **A worker's orders on the map:** while a worker of yours is selected, every stand it is ordered to fell, now and in
  its queued Fell orders, has a green circle on the ground (`fell_marks`, `map_overlay.gd` `draw_fell_stands`).
- **Hovering** a forest tile circles its stand in white; a selected one is circled in amber.

## Art

The circles are placeholders drawn by the map overlay: a dark-edged ring, faintly filled, a little inside the 2 m
block (`STAND_RADIUS`). No new assets.

## Tests

`tests/forest_stands_test.gd`: a stand's cells share one amount and handle at the middle, and fall together; a box
on screen orders exactly the stands whose middles are inside it; workers share the list and strike off felled stands;
a selected worker's `fell_marks` names its current and queued stands. `tests/fell_test.gd` covers the click (the
stand clicked and nothing round it), lanes, coal seams and boxes as before.
