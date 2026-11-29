# Sentinel mana and the Academy

Asked for after the Round 3 play-test (2026-11-29): "Sentinels need mana bars. The 'medical reserve' can just be called mana, and have its own bar on the HUD as well." In the same message: the Chapterhouse is renamed the Academy.

## Mana

A Grail Sentinel's healing reserve is now called **mana** everywhere the player reads it. How it works hasn't changed:
- A Sentinel carries up to 200 mana (`med_reserve_capacity`).
- Healing spends one mana per HP. Mist, Slow and Stimulus cost their spell's mana.
- Mana refills on or beside a working Farm, from a pitched Hearth-Wain's Food, or from a Food crate nearby. A Keep doesn't refill it.

What shows:
- **HUD:** a Mana row in the selected unit's bars, under Fuel and Cargo. It has a blue bar and "mana / most". It shows for a Grail Sentinel only, and replaces the old "Medical reserve" note.
- **Over the unit:** a thin blue bar under the health bar. It shows whenever the Sentinel isn't full, and also while it is selected or hovered. It shows only for your own Sentinels; an enemy's mana stays hidden, as its cargo and fuel do.
- **Text:** "Out of mana · refill at a working Farm, Hearth-Wain or Food crate"; "Needs 40 mana (12 / 200)."; "Mist cast · 160 / 200 mana". The Heal, Mist, Slow and Stimulus tooltips, the Farm and Hearth-Wain details, and the spell ghosts' refusals (docs/SPELL_PREVIEWS.md) all say mana.

The code keeps its names (`med_reserve`, `med_reserve_capacity`, `spell_keep`) so saves, tests and the AI don't change.

Where it lives:
- `scenes/ui/skirmish_hud.tscn`: the saved `ManaLabel`, `Mana` and `ManaValue` nodes in `Bars`, and the `mana_fill` style.
- `scripts/gameplay/skirmish_hud.gd` `update_bars`: fills the row.
- `scripts/ui/map_overlay.gd`: `status_for` sets `entry.mana` and `_draw` draws the bar in `MANA` blue.

## The Academy

The Chapterhouse is shown as the **Academy**: its `display_name`, so its card, build tile, plan, "built" message and HUD title, and the label over it. Built ones are named Academy, Academy2 and so on, and the Arthurian skirmish's standing one is `Entities/Buildings/Academy`. The map hints say Academy.

Its id stays `chapterhouse`, and so do its files (`chapterhouse.tscn`, `chapterhouse.tres`, `chapterhouse_model.tscn`), the HUD's `Chapterhouse` build button node and the `build_chapterhouse` action. Its new model is on the art pass (PR #172, `Blender/Buildings/Chapterhouse/README.md`).

## Checks

`tests/sentinel_mana_test.gd` (headless) checks:
- the Mana row for a selected Sentinel, its values and blue fill, following the Sentinel to empty, and none for a Marine;
- the bar over the unit when not full, selected or hovered, none when full and unselected, and none for a Marine or an enemy Sentinel;
- "mana" in the refusal, the out-of-mana state, the Heal tooltip and the spell cards;
- the Academy's name on its stats, plan, built node and HUD title, with its id unchanged.

`arthurian_faction_test`, `mist_slow_test` and `spell_preview_test` now look for the new words. Four tests use the Academy's new node path.
