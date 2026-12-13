# Arthurian Knights faction

The second faction, alongside the Cyborgs.

**Origin:** made on 2026-11-22 with another tool, directly in the local checkout, where it was left uncommitted. The
same day it was moved onto its own branch from main and merged onto main's newer code.

**Where it plays:**

- **Two Lakes, from the main menu:** choose Arthurian Knights for You, against the AI or with no opponent. Your West
  start becomes a Keep with two Forester Maidens (docs/MAIN_MENU.md). The Knights AI (docs/KNIGHTS_AI.md) can play either start.
- **The showcase map,** `scenes/maps/arthurian_skirmish.tscn` (open it and press F6).

## Visual identity

**Arthurian Art Deco Sci-Fi:** Knights buildings and vehicles pair neutral pearl-ivory monoliths, dark obsidian-slate armor (`Obsidian_Roof`, `Obsidian_Dark`), and brushed-gold Chrysler-Deco fluting/sunburst arches with bold `team_color` enamel panels and illuminated `team_color_glow` Art Deco chevrons, dragon-wing reliefs, and light flutes (no outwardly wooden medieval framing on new/redesigned buildings). Neutral tech lighting uses warm Sovereign Gold/Amber (`Visor_Amber`), reserving cool blue strictly for Player team color so mirror matches never clash. **Motif hierarchy:** civic/command buildings (such as the Keep) use the **Upright Sword & Sunburst** plus illuminated Art Deco wing reliefs, while military war machines carry sculpted geometric **Dragon Heads**.

## Buildings

| Building | What it does |
| --- | --- |
| Keep | The faction's base. It stores Food, Wood and Iron; trains Forester Maidens (F) and Warhounds (W); packs Food, Wood and Iron crates (C); launches an Air Balloon (L) that flies up to four crates, from its stock or packed beside it, to explored land (`docs/AIR_BALLOON.md`); and charters a Sky-Pavilion (P) that founds a new Keep on explored land (`docs/ROUND3_SKY_PAVILION.md`). It is a kind of Depot (`scripts/gameplay/keep.gd` extends `depot.gd`). |
| Chapterhouse | Trains Round Table Marines (R), Grail Sentinels (G) and Questing Marines (Q). Costs 40 Food, 30 Wood and 40 Iron. Azure Dragons come from the Dragon Yard since 2026-11-25 (docs/KNIGHTS_RAIL.md). |

**Founding a Keep:** Build (B) → Keep (K) plans a Keep anywhere on valid land.

- It needs 50 wood and 50 iron delivered to the site, and no payer or covering range.
- It keeps the Depot spacing.
- It has no Depot Truck strip.
- A Forester Maiden builds it.

**Or by air (Round 3):** a Keep's Found Keep (P) sends a Sky-Pavilion that sets down a part-built Keep site, for a Forester Maiden to finish, on land the side has explored (`docs/ROUND3_SKY_PAVILION.md`).

## Units

| Unit | Food | Iron | Health | Notes |
| --- | --- | --- | --- | --- |
| Forester Maiden | 45 | 0 | 45 | Worker: gathers and builds; fights back only (5 every 1.2 s at 2.4 m) |
| Warhound | 30 | 5 | 38 | Melee, 5 every 1 s at 3.2 m; detects at 15 m |
| Round Table Marine | 65 | 25 | 65 | Range 18 |
| Grail Sentinel | 75 | 20 | 75 | Unarmed. Heals allies within 9 m and casts Mist, Slow and Stimulus |
| Questing Marine | 75 | 35 | 65 | Range 21, sight 15 |
| Azure Dragon | 160 | 60 | 240 | Breath 32 every 2.4 s at 9 m; a giant, not armoured; its Breath_Light shows only while breathing |

Round Table Marines plant their boots and fire independently when a squad receives one attack order: taking up a target, each waits up to 0.3 s before its first shot, by its place among the Marines made in the match (`scripts/units/round_table_marine.gd`). Each half-second attack is one shot with a muzzle flash and sparks on the target, and applies one hit (PR #171).

PR #134's planted-stance model fired a three-round burst in a 3 s Shoot clip. The rebuilt model from PR #171 replaced it, and its own Shoot clip (one shot, 0.42 s) keeps the boots planted, so only #134's staggered start is carried into the game. #134's editable model, scripts and [squad-firing recording](../Blender/Characters/ArthurianMarines/preview/round_table_squad_fire.mp4) are kept in `Blender/Characters/ArthurianMarines`.

## Mechanics

**Food:** a new resource, alongside energy, iron, wood and coal. It is in stockpiles, crates, piles, the crate pips,
the map overlay and cargo. Units and buildings can now cost Food and Wood (`food_cost`, `wood_cost`).

**Labour:** a site's labour is paid in Food when its spec costs Food, else in energy (`labor_kind`, `labor_cost`).

**Who pays for production:** a production building picks its payer as on main: the one it has while that one can
pay, else the nearest covering one that can. A covering Keep counts. The check includes Food and Wood (`payer_for`).

**Healing (Heal, H):** the Grail Sentinel heals friendly units that aren't vehicles.

- **Healing:** 10 HP a second, at up to 9 m.
  - **Reserve:** it always heals from a carried reserve of 200 points, one point for one HP. There is no free regeneration.
  - **By itself:** idle or attack-moving with reserve left, it heals the most hurt friend within 9 m (lowest share of its health). After that, it carries on with the attack-move.
- **Refill:** since Round 3 a Keep never refills the reserve (`docs/ROUND3_HEARTH_WAIN.md`). It refills, whether or not it is healing:
  - on or within 3 m of a working Farm (the Living Draught): 15 points a 1.2 s beat, each Sentinel taking 1 Food off the Farm's next payout;
  - within 9 m of a pitched Hearth-Wain: 10 points for 1 of its Food, 12.5 points a second;
  - beside a Food crate: 8 points for 1 Food each second (5 before Round 3).
  - The crate refill is data on the Sentinel's scene (`med_refill_kind`, `med_refill_cost`, `med_refill_points`, `med_refill_interval`); a cost of 0 makes it free. The Farm and Wain refills are on `knights_rules.tres`.

These are item 6 of the balance handoff (2026-11-25). Before that it healed 5 HP a second at 7 m, only when ordered, with a 120-point reserve. Inside a Keep's range it was paid straight from the Keep's Food.

Item 6's battle check is `tests/knights_line_battle_sim.gd`. It isn't in the suite; run it with `--fixed-fps 30`.

The code is `scripts/economy/medical_work.gd`.

**Team paint:** team surfaces now also take a shadow paint (`team_color_shadow` and the three `*_shadow` materials) and an emissive team glow (`team_color_glow`, generated per side in `scripts/components/team_paint.gd`).

## Merged onto main

These are the conflicts with main's newer code, and how they were settled:

- **Plans keep their own team**, and still need sight. Keep plans keep the Depot spacing check.
- **Production pays from a picked payer:** `payer_for` also checks Food and Wood, and the message names a Keep when
  Food is short.
- **Labour that energy pays counts a deployed truck's coal** (`DepotNetwork.labor_stock`), as on main.
- **Wording:** main's Deforester wording, Temple of Science and Mining Trains are kept.
- **A site that owes no labour still takes a covering payer**, which a finished Generator is assigned to.
- **The HUD has ten more card tiles:** Keep, Chapterhouse, the Food crate, Heal and the six unit tiles
  (`tests/command_cards_test.gd` counts 62).

## Checks

`tests/arthurian_faction_test.gd` (headless) and `tests/arthurian_skirmish_runtime_check.gd` (rendered) were made
with the faction. The full headless suite runs on the branch.

## Wording: Keeps, never Depots

The Knights have Keeps (and pitched Hearth-Wains) and workers, never Depots, Cargo trucks or Deforesters (play-test of 2026-12-10: a Knights Railhead's placement said "No Depot range here"). Text a side sees names its own supply building through `SupplySource.store_name(tree, team)` ("Keep" or "Depot"); `SupplySource.knights()` reads the faction the menu started the match with, or, on a map loaded straight, whether the side owns a Keep or Knights units. The HUD's `store()`, `payers_text()` and `builders_text()` wrap it. This covers plan previews and spacing notices, production, Forge and site status lines, the build page, Pin, Load/Unload, worker orders, train and rail notices, and the crate hover card. The Knights' plan previews show their stock as Food, Iron, Wood and Coal, with no Energy. Saved tooltips shared by both sides say "workers" or "stockpile".

`tests/knights_no_depot_text_test.gd` plays the Knights on `arthurian_skirmish`. It selects their buildings inside and outside the Keep's range, their units and vehicles (Load, Unload, a misclick), the build page, Pin and each plan's preview. It reads every card, hint, state line, tile and notice, about 380 lines, and fails on any Depot, Cargo truck or Deforester.

## Next

All three items from the original report are now in: the Farm and House (Round 2), the Air Balloon (`docs/AIR_BALLOON.md`) and the Chapterhouse model. Since 2026-11-29 the building is shown as the Academy (`Blender/Buildings/Chapterhouse/README.md`), built from the owner's Arthurian-Academy outputs. It replaced the Marine armory yard, which had replaced the chapel-barracks of PR #143 earlier that day.
