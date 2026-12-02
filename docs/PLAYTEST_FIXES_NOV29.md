# Play-test fixes, 2026-11-29 (on main)

Asked for while playing the Round 3 Knights exercise. The causes are on main: the unarmed Grail Sentinel (PR #167), the Azure Dragon's model (PR #140), the Forge's model and Knights housing. So these fixes sit on main, apart from the Round 3 stack.

## Grail Sentinels take Attack orders

- **What was wrong:** a group with Grail Sentinels in it could not be sent to attack.
  - The Sentinel is unarmed, so its card had no Attack. When a Sentinel was the group's shown unit, A did nothing.
  - An attack order (right-click on an enemy, or A) was silently refused by every Sentinel in the group, so they stayed behind.
- **Now:**
  - The Sentinel's card has Attack. Its tooltip says it doesn't fire.
  - Ordered to attack a unit or building, an unarmed healer attack-moves to where the target stands. On the way it heals the most hurt friend within its heal range by itself, then walks on: this is the attack-move healing it already had.
  - Attack on open ground was already attack-move.
  - A forced Attack (A on a friend) sends it there the same way. It never fires.
- **Code:**
  - `unit_agent.gd` `command_attack`: a unit with no weapon that can heal goes to `command_attack_move`.
  - `skirmish_hud.gd`: shows the Attack card for `can_heal` units, with the tooltip.

## Life bars stay over the unit

- **What was wrong:** a unit's life bar sat on the top edge of its model's on-screen box. A Dragon's long body and its breath moved that box as it turned, so its bar jumped about, by 77 px on a quarter turn.
- **Now:**
  - A unit's bars and pop-ups hang at a fixed height over its origin: the top of its model, measured once (`selection_bounds.gd` `model_top`, kept on the unit until its Visuals change).
  - Buildings and crates keep the box top.
- **Code:** `map_overlay.gd` `top_of`.

## Shots at a Dragon land on it

- **What was wrong:** the Azure Dragon's breath meshes (three fire cones and six plumes) are always shown, shrunk to nothing by their bones until it breathes. Their boxes still reach about 8 m ahead of its head.
  - Aiming and picking measure a unit from its meshes' boxes. So the biggest part of the Dragon was its unseen breath.
  - Round Table Marines aimed at it, and their hits burst in the air about 4 m ahead of its head. Cyborg rounds ended short the same way.
  - A click in front of its head picked it.
- **Now:** the nine breath meshes are tagged `not_selectable` in `scenes/models/azure_dragon_model.tscn`. Aiming, hit points, picking, the hover outline and bars all use its real body.

## A Forge's bar holds still over its smoke

- **What was wrong:** once damaged, the Forge's health bar jumped up and down.
  - A building's bar sits on the top of its on-screen box. The Forge's chimney smoke (eight puffs) rises up to 2.5 m above its roof and starts again, and the puffs counted as part of the building, so the bar rode up with them and dropped back.
  - The Foundry's smoke (nine puffs, up to 2 m) and the Energy Generator's chimney puffs (three, up to 1.5 m) did the same.
  - A probe of every building and vehicle model found no other moving part rising above its model's top while it works.
- **Now:** those puffs are tagged `not_selectable` in `forge_model.tscn`, `foundry_model.tscn` and `generator_model.tscn`. The bar, the hover outline and picking use the building itself.

## Housing shows at the top left (now the top right)

- **What was wrong:** a Knights side's housing is shared by all its Keeps and Houses, but it only showed on a Keep's or a House's panel, so you had to select one to see it.
- **Now:**
  - A plaque at the top left of the screen shows the housing icon and `used / room` for your side (`HOUSING used / room` until 2026-12-01, docs/RESOURCE_ICONS.md), whatever is selected or with nothing selected. That corner was empty unless a Depot or production building was selected; their panels, and an exercise's play-test panel, now stack under the plaque. Since the play-test of 2026-12-01 the plaque sits at the top right instead, over the storage panel and the alert feed, and the hub pills have the top left (docs/HUD_CONSOLE.md).
  - It is amber when full, and its tooltip then says to build a House inside a Keep's range.
  - The tooltip gives the rules: each Keep gives 10, each House inside a Keep's range 8; Forester and Warhound take 1, Marines and Sentinel 2, Azure Dragon 4; units in training count too.
  - Hidden for a side with no Keep (Cyborgs) and while spectating. It refreshes four times a second.
- **Code:**
  - `scenes/ui/skirmish_hud.tscn`: the saved `HousingPanel` and its `Text`.
  - `skirmish_hud.gd` `update_housing`: fills it from `KnightHousing.used` and `cap`. `stack_top` places the panels under it.

## Checks

`tests/playtest_fixes_nov29_test.gd` (headless) checks:
- the Sentinel's Attack card, alone and in a group;
- a Sentinel sent at an enemy with a Marine: it heals a hurt Marine on the way and walks on to the enemy;
- a forced Attack;
- a Dragon's bar not moving as it turns or shows its breath;
- shots at a Dragon ending on its body, and a click in front of its head missing it;
- the Forge's, Foundry's and Generator's bars holding still while their smoke rises, the smoke left out of their bodies;
- the housing plaque: at the top right (the top left until 2026-12-01), the play-test panel under the hub pills, shown with nothing selected, amber when full, following units in and out, refreshed every quarter second, hidden while spectating or with no Keep.

`tests/mist_slow_test.gd` was updated: an Attack on the Sentinel now attack-moves it, and its card shows Attack.
