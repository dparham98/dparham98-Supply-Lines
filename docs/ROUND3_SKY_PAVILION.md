# Round 3: the Sky-Pavilion and the Supply Balloon's manifest

Part of item 7 of the Round 3 balance handoff (2026-11-25), for the Knights. Stacked on item 6 (`docs/ROUND3_HEARTH_WAIN.md`). The rest of item 7, troop cars, Railheads and Food on trains, is in `docs/ROUND3_TROOP_TRAINS.md`.

- **Sky-Pavilion:** a Keep's **Found Keep (P)** charters one. It flies to land the side has explored and sets down a part-built Keep site, which a Forester Maiden must finish. It brings no Maiden (changed 2026-12-10).
- **Supply Balloon:** the Keep's **Launch balloon (L)** now takes a manifest of up to 4 crates straight from the Keep's stock. It can fly to any land the side has explored.

**King's Roads** (Build → Road), the last of item 7, came later, once the owner said to go ahead: see `docs/KINGS_ROADS.md`.

## Sky-Pavilion

**Ordering it.** Select a Keep, press **Found Keep (P)**, then left-click the site.
- **The click:** it must be a site where a Keep could stand, on land the side has explored. It needn't be in sight now.
- **The order:** it then joins the Keep's queue, paying 50 Wood, 50 Iron and 45 Food from that Keep and taking 1 housing.
- **Prep:** after 15 s of prep the pavilion lifts off. Cancel production refunds it and forgets the site.
- **Shift-click:** queues another pavilion to another site.
- **Refusals** (`Keep.pavilion_refusal`), each told with a notice:
  - **Unexplored:** a corner of the 10 x 10 footprint is on land never explored: "Send the Sky-Pavilion to land you have explored."
  - **Bad land:** the footprint isn't open land clear of plans (`DepotNetwork.keep_site_refusal`).
  - **Too close:** it breaks the Depot spacing, 52.5 m from the side's other Keeps and Depots on Two Lakes.
  - **No housing:** the side has no housing to spare.
  - **Short of stock:** the Keep lacks the price.

**The flight.** It lifts off the Keep's rooftop dock (6 m) to `pavilion_cruise_height` (11 m) and flies straight to the site at 5.5 m/s on the air layer.
- **No orders:** like the balloon it takes no orders, and if stopped it carries on.
- **Shot down:** it has 80 health and any unit can shoot it. Shot down, it drops nothing and its housing is freed.
- **Over the site:** it swings its fans up and its four pylons down (the model's `Land` clip) and comes down onto its legs. Standing there it lowers its cargo to the ground on four winch cables, which takes 3.5 s (`Deliver`). The site is set down when the cargo is.

**The landing** (changed 2026-12-10; before, it stood a finished Keep and a free Forester Maiden).
- **Site still good:** it sets down a Keep build site (`DepotNetwork.found_keep_site`), labelled SKY-PAVILION SITE.
  - **Part built:** half of the Keep's 50 Wood and 50 Iron is already built in (`pavilion_site_built`, 0.5). It is the founding frame the pavilion carried: an oak and iron frame with the Keep's strongbox. The Keep's own model starts from nothing and goes up round it as the rest is built.
  - **The rest:** the other 25 Wood and 25 Iron lie as piles on the frame's apron, where they rode. Nothing more has to be carried there.
  - **No fence:** the site came by air, so it has no fence or lamps, only the grid.
  - **Finishing it:** order a Forester Maiden to construct it, as with any Keep site. Until then it is a plan: it has no range, stores nothing and can be cancelled, which leaves its materials as piles.
  - **The Keep:** finished, it is an empty Keep of the side (no Food, Wood or Iron).
- **Site taken:** if something has taken the site in the meantime, it sets down 2 Wood and 2 Iron crates (50 each) instead.
- **No Maiden:** neither landing gives a Forester Maiden, and the pavilion's housing is freed when it touches down, and from then nothing can target it. The Knights get no free unit from a Keep: one built from a plan gives none either (only a Cyborg Depot gives a Deforester).
- **Leaving:** it lets go, winds in its hooks, lifts off, folds its pylons and flies away (the model's `Depart` clip, 8 s). It is only for show.

**The HUD.**
- **Tile:** the Keep card's FoundKeep tile (slot 5, P, `command_found_keep`; it was on slot 3 under Make crates until 2026-12-06). It shows the price with what's short, and its tip explains the rest.
- **While flying:** the pavilion's card is titled SKY-PAVILION and says it is flying to found a Keep.
- **Art:** its icon, portrait and card are rendered from its own model (`render_hud_images.gd -- sky_pavilion`, `docs/SKY_PAVILION_MODEL.md`).

## Supply Balloon manifest

`docs/AIR_BALLOON.md` describes the balloon in full. What changed:
- **The manifest page:** Launch balloon (L) opens the Load page as the balloon's manifest.
  - **Choosing crates:** Iron (A), Wood (W), Coal (C) and Food (F) each add a crate of 25 from the Keep's stock, up to `balloon_crates` (4). Shift fills, right-click takes one off, and Clear (X) empties it.
  - **No Energy:** the page has no Energy tile.
  - **The panel:** it reads "Balloon manifest · N / 4 crates".
- **Launching:** the launch takes the manifest's crates and the balloon's 20 Wood from the Keep's stock. A Keep short of either refuses, naming what it lacks. The manifest stays set for the next balloon.
- **Empty manifest:** the balloon takes the full crates packed beside the Keep, as before.
- **The target:** any land the side has explored, in sight or not, with open land near it for the crates (it was: in sight now).
- **The tile:** it greys out only for a Keep that can't launch at all, so the page opens even with nothing set.

## Numbers

| What | Where | Value |
| --- | --- | --- |
| Sky-Pavilion price | `assets/units/sky_pavilion.tres` | 50 W / 50 I / 45 F |
| Prep | `assets/units/sky_pavilion.tres` | 15 s |
| Health, speed, sight | `assets/units/sky_pavilion.tres` | 80 / 5.5 m/s / 20 m |
| Mobility | `assets/units/sky_pavilion.tres` | the Drone's air layer |
| Housing | `assets/economy/knights_rules.tres` | 1 |
| Cruise height | `assets/economy/knights_rules.tres` | 11 m |
| Share of the site already built | `scripts/economy/knights_rules.gd` `pavilion_site_built` | 0.5 |
| Blocked-site crates | `scripts/gameplay/sky_pavilion.gd` | 2 Wood + 2 Iron of 25 |
| Balloon crates | `assets/economy/knights_rules.tres` | 4 of 25 |

## Files

- **Sky-Pavilion:**
  - `scripts/gameplay/sky_pavilion.gd` extends `air_balloon.gd`. `air_balloon.gd` now asks `cruise_height()`.
  - The unit scene is `scenes/gameplay/sky_pavilion.tscn`.
- **Keep:** `scripts/gameplay/keep.gd` has `pavilion_scene`, `pavilion_sites`, `pavilion_refusal(point)`, `request_pavilion(point)` and `_launch_pavilion()`, plus the balloon manifest (see `docs/AIR_BALLOON.md`).
- **Founding:** `scripts/economy/depot_network.gd` has `keep_site_refusal(point, team)` and `found_keep_site(point, team, built, placed)`. `found_keep(point, team)` stands a finished Keep at once and is left for tests. A set-down plan has `set_down` true (`construction_plan.gd`).
- **HUD:**
  - `skirmish_hud.gd`: the FoundKeep tile, the pavilion's card and the balloon manifest page (`balloon_keep()`, `_update_balloon_manifest`).
  - `skirmish.gd`: the armed `found_keep` click.

## Checks

`tests/sky_pavilion_roads_troop_train_test.gd` (headless, in the suite). The pavilion and balloon sections play on Two Lakes with the Knights at home and fog of war on.
- **Sky-Pavilion:**
  - its price, prep, health and housing;
  - unexplored land refused;
  - the tile arms the click;
  - a scout explores the site and leaves, and the site is taken while out of sight;
  - the Keep pays, and Cancel refunds;
  - it lifts off after 15 s from the dock, and takes no orders;
  - it lands, lowers its frame and sets down a half-built Keep site (the frame, no fence, the Keep's model not yet started) with 25 Wood and 25 Iron on the frame's apron, with no Maiden and its housing freed;
  - worked, the site becomes an empty Keep, still with no Maiden;
  - a Keep built from a plan gives no Maiden;
  - a second one finds its site taken by that Keep and sets down 2 Wood and 2 Iron crates and no Maiden.
- **Balloon manifest:**
  - the page and its tiles, the 4-crate cap and taking crates off;
  - unexplored land refused;
  - the stock paying 4 crates and the Wood;
  - the crates landing;
  - short of Coal refused;
  - falling back on crates beside the Keep.
- **Rendered:** `tests/air_balloon_runtime_check.gd` adds a shot of the manifest page.
- **Elsewhere:** `tests/command_cards_test.gd` counts 86 tiles.

## Not done

- **King's Roads:** built later, in `docs/KINGS_ROADS.md`.
- **Site preview:** the handoff's green/red Keep-site preview with the spacing ring isn't drawn while Found Keep is armed. A refused click says why.
- **AI:** the Knights AI neither charters pavilions nor sets balloon manifests.
- **Art:** rebuilt on 2026-12-12 as a tilt-fan skycrane, see `docs/SKY_PAVILION_MODEL.md`.
- **Price:** still 50 W / 50 I / 45 F, set when it gave a finished Keep and a Maiden. Not reviewed since it gives a half-built site.
- **Not played:** nobody has played any of this yet.
