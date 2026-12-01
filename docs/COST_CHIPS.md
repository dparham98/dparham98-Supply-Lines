# Cost chips

Asked for on 2026-11-30, item 4 of the HUD suggestions in the round 3 audit: resource icons on the command tiles, in
the game's own colours, with any resource the player is short of marked red on the tile.

## What the tiles show

Every priced tile on the command card has a row of small chips along its bottom edge: one for each part of its price.
- **Which tiles:** units, the Depot's trucks and train, the Keep's units and coal train, and research and upgrades.
  These are all the tiles `show_production` fills.
- **Order:** the price is worded the same way, Food, Wood, Energy, Iron, Coal, then housing for a Knights unit that
  takes it.
- **Colours:** each resource's colour from the map overlay (`map_overlay.gd` `RESOURCE_COLORS`), as on its crates,
  plates and storage bar. Housing has no resource colour, so it takes the light blue of move orders.
- **Short:** a part the payer can't cover turns red (the map overlay's warning red), with a white icon. Housing is red
  when the side has no room for the unit. The tile is still darkened as before, and its tooltip still gives the
  amounts and what is missing (docs/SHORTFALL_WARNINGS.md).

So a darkened Azure Dragon tile with only its Coal chip red says Coal is what's holding it back, before it is hovered.

## Sizes

- **Icons only:** the tiles are 46 units square, so the chips carry no numbers. Four chips with amounts would not fit
  (the Azure Dragon's Food, Iron, Coal and housing). The amounts are in the tooltip, as before.
- **Chip size:** each chip is 10 units, with 1 between chips and 1 to the tile's edge. Four fit at full size; more
  would be made smaller.

The icons are `assets/ui/icons/res_<resource>.svg`: a wheat ear, a split log, a lightning bolt, an ingot, a coal lump
and a house. They are white filled shapes tinted when drawn. They are imported at twice their size with mipmaps, so
they stay sharp from 80% to 4K.

## Code

- **`scripts/ui/cost_chips.gd`** is the `CostChips` node, the last child of `Commands/Main` in
  `scenes/ui/skirmish_hud.tscn`. It lies over the tiles, ignores the mouse and draws the chips. It hides with the
  card (the Build page, map picking).
- **The HUD fills it each frame:**
  - `begin()` is called with the card;
  - `show_production` calls `put(tile, chips)`;
  - `commit(card)` runs once the tiles are shown and placed.

  It redraws only when what the chips show has changed (docs/HUD_PERFORMANCE.md).
- **`Shortfall.short_kinds(payer, price)`** names the resources the payer is short of. `Shortfall.missing` words the
  same list, so the chips and the "needs ..." line always agree.
- **The Build page's tiles** have no chips. A plan is paid as it is built, not when it is placed, so nothing there is
  short when it is chosen.

## Checks

`tests/cost_chips_test.gd`:
- **Keep:** with Food and Iron to spare but no housing, the Forester Maiden's tile shows its price with only housing
  red. With no Food, Food is red too.
- **Academy:** a Marine's tile shows Food, Iron and housing in that order, red as the Keep and housing allow. Its chips
  are drawn over its tile.
- **Untouched:** tiles with no price have no chips. Nothing is redrawn while nothing changes, and it is redrawn once
  when the Iron runs out. The chips hide with the card on the Build page.
- **Depot:** the Depot truck's Energy chip is red with no energy and not once it's paid for. The chips go when the
  Depot is unselected.
- **Sizes:** one to six chips fit inside a tile, up to four at full size, and every resource has an icon and a colour.

Rendered at 1920 × 1080 and looked at: the Keep short of Food and housing, the Academy, and the Depot with no energy.
