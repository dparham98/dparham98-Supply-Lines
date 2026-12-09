# Attack and armour upgrades

Item 11 of the balance handoff (`docs/BALANCE_IMPLEMENTATION_HANDOFF.md` on the balance branch), 2026-11-25. Every number is a play-test starting point.

## Buildings

| Building | Side | Cost | Size | Researches |
| --- | --- | --- | --- | --- |
| **Foundry** (F on the Build page; O until 2026-12-03) | Cyborgs | 150 E / 80 I, built as any Cyborg building | 6 × 6 | Infantry Weapons, Infantry Armour, Vehicle Weapons, Vehicle Armour |
| **Forge** (O on the Build page) | Knights | 60 W / 80 I, from a covering Keep's stock, else on site | 6 × 6 | Arms, Mail |

Both work as the Temple of Science does (`docs/TEMPLE_OF_SCIENCE.md`, `scripts/buildings/temple_of_science.gd`):
- a research is paid when it starts, from a friendly stockpile whose range covers the building;
- Cancel gives the cost back;
- one research at a time per building;
- a finished level holds for the whole side.

**Who pays:** the Foundry pays in Energy and Iron from a Depot. The Forge pays in Food, Iron and Coal from a Keep (Coal since Round 3, `docs/ROUND3_KNIGHTS_COAL.md`). Its Stoke Brazier (Z) researches 1.6x as fast for 1 Coal every 4 s.

**Models:** each has its own model, with Idle, Research, Build and Die clips: the Foundry's works hall (docs/FOUNDRY_MODEL.md) and the Forge's open smithy (docs/FORGE_MODEL.md). While a level is being researched the building plays its Research loop. The selection icon, portrait and Build card are their own too.

## Levels

Each line has three levels, researched in order. Level n needs level n−1 first.

| Level | Foundry pays | Forge pays | Time |
| --- | --- | --- | --- |
| I | 100 E / 150 I | 100 F / 150 I / 75 C | 60 s |
| II | 150 E / 250 I | 150 F / 250 I / 150 C | 90 s |
| III | 200 E / 350 I | 200 F / 350 I / 225 C | 120 s |

Each level is its own research, `assets/research/upgrades/<line>_<n>.tres` (for example `infantry_weapons_2`). `ResearchStats` gained `food_cost`, `line` and `level`.

## Effects

`scripts/research/upgrades.gd` (`Upgrades`):
- **Attack:** each level adds the weapon's own bonus (`with_attack`; Round 3, `docs/ROUND3_UNIT_STATS.md`). The bonus is `attack_upgrade_bonus`, `heavy_upgrade_bonus` for heavy damage, or `second_upgrade_bonus` for a second weapon, on the unit's stats; each defaults to 1. With two levels a Grenadier's 20 becomes 24 and its 40 becomes 48. It applies in `CombatResolver.splash_damage`, so it covers splash and heavy damage too. (Until Round 3 each level added 10% of the base damage, at least 1.)
- **Armour:** each level takes 1 off every hit the unit takes, never below 1 (`after_armour`). It applies in `unit_agent.take_damage`, so it covers every source of damage.

**Which units a line covers:**
- **Cyborgs:** vehicles (anything with fuel, `EngineeringWork.is_vehicle`) get the Vehicle lines; everything else gets the Infantry lines.
- **Knights:** Arms and Mail cover every unit.

Buildings get no upgrades.

## HUD

The side plaque at the top right shows the side's level in each line whatever is selected (docs/HUD_EXTRAS.md). The Foundry's and Forge's card shows one tile per line (Q, W, E, R), each offering the line's next level with its cost and time. When the line is done the tile is greyed out. The details line shows each line's level, such as "Infantry Weapons 1/3". Each line has its own card (`sl_upgrade_<line>.png`, from `Blender/UI/UpgradeCards/render_upgrade_cards.py`). A weapons card shows the weapon with a rising gold chevron, an armour card shows a plate or a shield, and the Forge's cards are drawn in the Knights' silver and blue.

**A selected unit's card** (Gemini's Round 3 audit, 2026-11-30) shows its damage as it hits now:
- **Damage**, **Vs armour**, a second weapon and the Bastion's roof gun include the side's attack upgrades, as `CombatResolver` deals them. A Bastion with Vehicle Weapons I shows 38 / 3.0s and 55 / 3.0s.
- **The abilities line names the lines researched**, by their research names, and what each armour level takes off a hit: "Vehicle Weapons I · Vehicle Armour II (−2 a hit)" (`Upgrades.summary`). An inspected enemy unit shows its own side's upgrades.

## Checks

`tests/upgrades_test.gd` (headless) covers:
- the Foundry's and Forge's plan specs and Build page tiles;
- the order of levels, the costs and times, and the refund on Cancel;
- the Foundry card's tiles;
- attack and armour numbers per level, and that infantry and vehicle lines stay apart;
- a real hit through the resolver;
- the Forge paid by a Keep in Food and Iron, its card and Arms and Mail on a Round Table Marine.

## Not done

- **AI:** the Cyborg AI builds a Foundry last and researches its lines; the Knights AI builds a Forge once its Chapterhouses stand and researches Arms and Mail (`docs/ENEMY_AI.md`, `docs/KNIGHTS_AI.md`). `tests/ai_upgrades_test.gd` checks both.
