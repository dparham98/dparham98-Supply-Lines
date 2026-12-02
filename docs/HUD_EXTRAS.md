# HUD extras

Asked for on 2026-12-01: "Do it all, then I will review which ones I like or not after". These are the parts of the
round 3 HUD report not built by items 1 to 7 (`docs/HUD_CONSOLE.md` and the docs it links). Each is its own commit, so
any of them can be dropped after the play-test. `tests/hud_extras_test.gd` (headless) checks them, a function each.

## 1. The side plaque

The housing plaque at the top right, beside the storage panel (`HousingPanel`, docs/HUD_CONSOLE.md), becomes the side
plaque: figures for your whole side, whatever is selected.
- **Knights:** housing as before, then the side's **Arms** and **Mail** levels.
- **Cyborgs:** their **net energy** in place of housing, then **Infantry** and **Vehicle** Weapons and Armour levels,
  each pair after a small infantry or tank picture.
  - Net energy is what every Generator and Hydro Dam of your side banks now, a second ("+16.0 E/s"; "0 E/s" when
    nothing burns). Each Depot's panel still shows its own.
- **Levels** are a sword (Weapons) and a shield (Armour), each with its level as I, II or III, or a dim "–" before
  the first (`Upgrades.level`, docs/UPGRADES.md).
- **The hint** says what each figure is: the housing rules or where the energy comes from, then each line's level
  out of 3 and where it is researched (Forge or Foundry).
- It is hidden while spectating. Before, a Cyborg side had no plaque.
- New icons: `assets/ui/icons/weapons.svg` and `armour.svg`.

**Code:** `update_housing`, `update_side_tiers` and `update_net_energy` in `scripts/gameplay/skirmish_hud.gd`; the
`Energy`, `Infantry` and `Vehicles` rows are saved nodes under `HousingPanel/Row` in `scenes/ui/skirmish_hud.tscn`.

**Checks:** the Cyborgs' plaque shows no housing, "0 E/s", then a Generator's rate; levels read "–" until researched,
then II, –, –, I for Infantry Weapons II and Vehicle Armour I; the hint names the Foundry; a spectator sees none. The
Knights' plaque shows housing, Arms I and Mail III, no energy and no vehicle line, and a hint naming the Forge.
`playtest_fixes_nov29_test` now expects the plaque to stay, with energy in place of housing, for a side with no Keep.

## 2. Hub pills: coal and trucks

The hub pills at the top left (`HubRibbon`, docs/HUD_READOUTS.md) warn of two more things.
- **Short of Coal:** a red coal lump after a hub's figure while something it pays for is short of Coal:
  - a Generator assigned to it waits for coal fuel, or for coal the Depot keeps for vehicles;
  - a Stoke Brazier it pays for has no Coal to burn;
  - a queue it pays for (its own included) waits for Coal.

  The hint says which ("Short of Coal: 2 Generators waiting for coal, 1 brazier unlit"). The lump goes once the coal
  is back.
- **Deployed Cargo trucks:** each deployed Cargo truck gets a pill after the Hearth-Wains, with how full its hold is
  and "deployed" in the hint. A click selects it, a double click goes there. Packed, it has no pill. Trains and
  Depot trucks have none.

**Code:** `player_hubs`, `hub_pill` and `coal_shortage` in `scripts/gameplay/skirmish_hud.gd`; the optional `badge`
(drawn in `badge_tint`) in `scripts/ui/pill_row.gd`.

**Checks:** a Depot with coal has no lump; with its Generator set to Coal and no coal, its pill has the lump, is wider
and its hint says "1 Generator waiting for coal"; with coal back the lump goes. A packed truck has no pill; deployed it
is the last hub, its hint says "deployed", and clicking its pill selects it.

## Play-test

1. **The side plaque:** play once as each side. The Cyborgs see their energy rise as Generators start; both sides see
   a level appear after a Foundry or Forge research.
2. **Hub pills:** set a Generator to Coal with none in its Depot: a red lump on the Depot's pill, gone when coal
   arrives. Deploy a Cargo truck: it gets a pill; pack it and the pill goes.
