# Play-test fixes, 2026-11-29 (on main)

Asked for while playing the Round 3 Knights exercise. The causes are on main: the unarmed Grail Sentinel (PR #167) and the Azure Dragon's model (PR #140). So these fixes sit on main, apart from the Round 3 stack.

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

## Checks

`tests/playtest_fixes_nov29_test.gd` (headless) checks:
- the Sentinel's Attack card, alone and in a group;
- a Sentinel sent at an enemy with a Marine: it heals a hurt Marine on the way and walks on to the enemy;
- a forced Attack;
- a Dragon's bar not moving as it turns or shows its breath;
- shots at a Dragon ending on its body, and a click in front of its head missing it.

`tests/mist_slow_test.gd` was updated: an Attack on the Sentinel now attack-moves it, and its card shows Attack.
