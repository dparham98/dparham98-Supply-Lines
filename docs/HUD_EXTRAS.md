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

## Play-test

1. **The side plaque:** play once as each side. The Cyborgs see their energy rise as Generators start; both sides see
   a level appear after a Foundry or Forge research.
