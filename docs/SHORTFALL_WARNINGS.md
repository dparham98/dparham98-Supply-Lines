# Shortfall warnings

Asked for by the owner on 2026-11-29, after a Knights play-test: "Whenever they attempt to build something that they can't, the game should issue a warning for what is missing. This will be for all unit constructions. It will also trigger for when workers are trying to build, but only when they have to stop progress due to lack of resources." It applies to both factions.

## Refused units

Every refused unit order says what is missing in the message line, for the Cyborgs and the Knights alike:

> Can't train a Round Table Marine: Keep needs 20 more food and 5 more iron; 2 more housing (13 / 14 used): build a House inside a Keep's range.

- **Resources:** the stockpile that would pay, and how much more of each resource it needs. For a production building that is the covering stockpile it would draw on (`ProductionBuilding.payer_for`, else its assigned one). For a Keep or Depot it is that Keep or Depot.
- **Housing:** for a Knights unit that takes housing, how much more the side needs and its housing now.
- **Other reasons:** a full queue, or no friendly stockpile covering the building.

All reasons are told at once, so a unit short of both Food and housing names both.

This covers:
- Barracks, Tank Factory, Academy, Dragon Yard and every other production building (`production_building.gd` `request_unit`);
- the Keep's Forester Maiden, Warhound, Sky-Pavilion and coal train (`keep.gd`);
- the Depot's Depot truck, Cargo vehicle and train (`depot.gd` `_can_queue`).

The HUD tiles no longer add a message of their own on a refusal. Before, the Keep's tiles covered the housing warning with "Keep lacks Food or queue space."

All the warnings are worded in one place, `scripts/economy/shortfall.gd` (`Shortfall`). The tiles' "needs ..." line is worded there too, so the tile and the warning match.

A tile's hint also shows its price as resource icons, with what the payer is short of in red (docs/RESOURCE_ICONS.md).

## In the alert feed

Asked for at the play-test of 2026-12-01: "there isn't a warning at the right of the screen like there is for lost units when I try to buy something I require more resources for."

A purchase refused for want of resources or housing also goes in the alert feed at the top right, where a lost unit is told:

> Not enough Food and housing

- **What it names:** the resources the payer is short of, then housing (`Shortfall.feed_text`). The full warning, with the amounts, stays in the message line.
- **Look:** amber, with the cost icon, like a builders' stall. Clicking it moves the camera to the building.
- **Not repeated:** the same line from the same building shows at most once every 10 s (`ALERT_REPEAT_SECONDS`), so clicking a tile again doesn't fill the feed.
- **Which purchases:** units at production buildings, the Keep's units and coal train, the Depot's vehicles and train, and research and upgrades that no stockpile in range can pay (`Shortfall.feed`).
- **Not told:** a refusal for a full queue or for no covering Depot or Keep (the message line still says so), an AI's refusals, and a spectated side's.

## Housing in the cost

A Knights unit's tile shows the housing it takes as part of its cost, for example "45 F · 1 housing" for a Forester Maiden or "… · 2 housing" for a Round Table Marine (`skirmish_hud.gd` `show_production`).

## Builders that stop

When builders on a site have to stop for want of resources, the player is warned once for that stall, both in the message line and as an alert in the feed. Clicking the alert jumps to the site.

> House site: builders stopped, needs 40 more wood brought to the site.

- **What counts as a stall:**
  - the next material isn't on the site, or in the Keep's stock for a Knights site;
  - no covering stockpile can pay the labour (Energy, or Food for the Knights).
- **What says what's missing:** the latched payer, or the nearest stockpile covering the site.
- **What doesn't warn:** a site waiting for its footprint to clear or for spacing.
- **When it warns again:** the next time the site stops, after it has gone on (`construction_plan.gd` `stall_told`).

Feed alerts of this kind ("short") use the cost icon in amber.

## Also fixed in this change

- **Knights start on Two Lakes** (`match_setup.gd` `_knights_start`). The Keep and the Forester Maidens were added to the map before being moved to the West start. The Keep claims its footprint, and a unit its cell, when it enters the map, so the claims stayed at the start scene's origin. The Keep at the West start blocked nothing, and units walked through it. Each piece is now placed before it is added.
- **Camera start** (`rts_camera.gd` `focus_hq`):
  - **The right side's base:** the camera started on the first headquarters in the map. On a Knights start that was the enemy's Depot, since the player's Keep is added after it. It now starts on the player's own headquarters (`game.depot`).
  - **Centred above the HUD:** the base is centred in the part of the window the HUD leaves uncovered, not in the middle of the whole window. The view is centred again as the HUD reports its height, until the player moves it. Space (focus headquarters) also centres above the HUD.

## Checks

`tests/shortfall_warnings_test.gd` (headless):
- **Knights:** a Forester refused for housing, and a Warhound refused for Food and housing, say so. The Forester and Marine tiles show 1 and 2 housing. A Marine at the Academy short of Food names the Keep. A full queue is told.
- **Builders:** a House site with no Wood warns once, in the line and the feed, not every tick. After it goes on with Wood and stops again, it warns again.
- **Cyborgs:** a Depot truck and a Cargo vehicle refused for Energy say how much more.
- **Knights start on Two Lakes:** all 100 cells under the Keep block units, the Forester Maidens start beside it, and the camera starts on it.

`tests/resource_icons_test.gd` checks the feed: a Marine refused for Food and housing says "Not enough Food and housing" once however often it is clicked, and goes to the Academy; a Forester refused for housing and a Depot truck refused for Energy say so; a spectated side's refusals stay out of the feed.

`tests/hud_polish_test.gd` now expects a Barracks short of Energy to say "Can't train a …" and how much more Energy it needs.

Measured in a 1920 × 1080 window: the base now lands at the middle of the uncovered view (960, 404) on the Arthurian skirmish and on Two Lakes for both factions. Before, it was at the window's middle (960, 540), and a Knights start on Two Lakes opened on the East start.
