# Resource icons

Asked for on 2026-11-30, item 4 of the HUD suggestions in the round 3 audit: resource icons in the game's own
colours, with any resource the player is short of marked red.

The first version put a row of small chips on each command tile. At the play-test of 2026-12-01 the owner found them
too small to read: "I think those should instead be on the cost that displays when hovered, and also they can be how
housing and keep/depot storage are displayed at the top of the screen." So the icons are now in three places, and the
tiles carry none.

## The icons

`assets/ui/icons/res_<resource>.svg`: a wheat ear (Food), sawn logs (Wood), a lightning bolt (Energy), a cast iron
ingot (Iron), broken lumps of black coal (Coal) and a house (housing). The five resources were redrawn on 2026-12-10
as shaded emotes, in place of flat silhouettes (the old log read as a green capsule and the coal as a copper gem).
They are drawn in pale neutral tones, lightest where a tint should catch, and tinted when drawn; the coal keeps a
black core and takes its copper along its broken edges. The replay viewer draws them untinted. The house is still a
white filled shape.

`assets/ui/icons/emotes/res_<resource>.svg` are the same five drawings in their own full colours (amber bolt, blue
steel ingot, brown logs, black coal, gold wheat), for places that draw an icon untinted and large. Nothing uses them
yet.

- **Resources** take their colour from the map overlay (`map_overlay.gd` `RESOURCE_COLORS`), as on crates and
  storage bars. `map_overlay.gd` `RESOURCE_ICONS` holds the five.
- **Housing** has no resource colour, so it takes the light blue of move orders (`cost_line.gd` `HOUSING_COLOR`).

They are imported at twice their size with mipmaps, so they stay sharp at any window size.

## The hint over a priced tile

Hovering a priced tile shows its price as icons with amounts, between the tile's name and the rest of its hint:

> **Train Round Table Marine [T]**
> [wheat] 65  [ingot] 25  [house] 2
> Needs 20 more food; 2 more housing …

- **Which tiles:** units, the Depot's trucks and train, the Keep's units and coal train, and research and upgrades.
  These are all the tiles `show_production` fills.
- **Order:** as the price is worded: Food, Wood, Energy, Iron, Coal, then housing for a Knights unit that takes it.
- **Short:** a part the payer can't cover is red, icon and amount (the map overlay's warning red). Housing is red when
  the side has no room for the unit. The tile is still darkened as before.
- **The words:** the price's words ("65 F · 25 I · 2 housing") are taken out of the hint's text, since the icons say
  it. "from Keep" or "needs …" stays, as "From Keep" or "Needs …". The tile's own tooltip text is unchanged.
- **The Build page's tiles** have no icons. A plan is paid as it is built, so nothing there is short when it is chosen.

## The housing plaque

The plaque at the top right, beside the storage panel (docs/PLAYTEST_FIXES_NOV29.md, moved from the top left on 2026-12-01, docs/HUD_CONSOLE.md) is the house icon and "23 / 44", in place of
"HOUSING 23 / 44". The icon is light blue, and turns amber with the count when the side is full.

## Storage

- **The stock plates:** the plate above each of your Depots and Keeps (docs/DEPOT_STOCK_PLATE.md) shows each
  resource's icon in its colour, then the amount, in place of a colour swatch and a letter ("E 0 · I 500 · W 350 …"). A Keep's plate leaves out
  Energy, which a Keep never holds, as its storage panel already did.
- **The storage panels:** the Keep or Depot storage panel at the top right (docs/DEPOT_PANELS.md), and the storage in
  the selection column with a Depot selected, list each resource as its icon and the amount ("[ingot] 500") in place
  of a colour square and its name ("Iron 500"). Hovering one names it.

## Code

- **`scripts/ui/cost_line.gd`** is the `Tip/Body/Cost` node in `scenes/ui/skirmish_hud.tscn`. It draws
  [icon, amount] for each part of a price, red where short, and sizes itself to them. It redraws only when the parts
  change.
- **The Tip** is `Tip/Body` with three children: `Text` (the hint, or a priced tile's first line), `Cost` and `More`
  (the rest of a priced tile's hint).
- **`skirmish_hud.gd`:**
  - `show_production` puts each priced tile's parts in `tile_costs` (cleared each frame with the card);
  - `tip_parts(control, text)` splits a hint into head, icons and rest;
  - `update_tip` shows the three;
  - `update_housing` sets the plaque's count and colours.
- **`map_overlay.gd` `draw_readout`** draws the icons on the stock plates.
- **The storage legends** (`StoragePanel/Storage/Legend` and `Info/Storage/Legend`) are saved `Icon` and `Amount`
  nodes; `show_storage` sets the amounts.
- **`Shortfall.short_kinds(payer, price)`** names the resources the payer is short of. `Shortfall.missing` words the
  same list, so the red icons and the "needs ..." line always agree.

## Checks

`tests/resource_icons_test.gd`:
- **Keep:** with Food and Iron to spare but no housing, the Forester Maiden's price is its icons with only housing red.
  With no Food, Food is red too. Tiles with no price have none, and the card holds no icons of its own.
- **The plaque:** the house icon and "used / cap", the icon amber when full.
- **Storage panel:** the Keep's shows Iron as its icon and "500", named in its hint.
- **Academy:** a Marine's price is Food 65, Iron 25 and housing 2 in that order, red as the Keep and housing allow.
  Its hint splits into the name, the icons and "Needs …" without the price's words. Hovered, the Tip shows the three.
  A hint with no price (the plaque's) shows no icons.
- **Refused:** the feed alerts of docs/SHORTFALL_WARNINGS.md.
- **Depot:** the Depot truck's Energy is red with no energy and not once it's paid for. Its costs go when the Depot is
  unselected. The readout has an icon for each resource.
- Every resource and housing has an icon and a colour.

`tests/playtest_fixes_nov29_test.gd` checks the plaque's count and colours as the side fills and empties.
