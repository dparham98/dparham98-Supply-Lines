# Selection portraits and Shift-drag

These changes come from the playtest of main at 8ee9b55 (2026-11-15).

## Shift-drag adds to the selection

- With units selected, hold Shift and drag a box: the boxed units join the selection and the ones already selected stay. Shift-click on a unit still adds or removes that one unit.
- This was already meant to work, but any key event during a drag cancelled the box. Holding Shift repeats its key event, so the box was dropped before the mouse was released.
- `selection_manager.gd` now ignores Shift, Ctrl, Alt and Meta, and key repeats, while a box is being dragged. Any other key, or another mouse button, still cancels it.

## Portraits of every selected unit

- With more than one unit selected, the bottom Info column shows one portrait per unit instead of the first unit's health, bars and details.
  - The name reads "N units selected", replacing "Infantry · +N selected".
  - The state line says which unit the card and stats show; its portrait is outlined.
- **Portraits:**
  - Each one shows the unit's icon and a health bar, always green (play-test of 2026-12-10; it used to turn amber below 60% and red below 30%).
  - Its health as a number sits in the top-left corner (`HealthText`, since the playtest of 2026-11-17).
  - They are grouped by type. Spell casters come first (the Grail Sentinel), then cargo vehicles (Cargo vehicles, Hearth-Wains, trains), then the rest; within each, the order the types were first selected (asked for on 2026-12-06).
  - The outlined unit is the primary, whose command card shows: the first of the first type, so a caster's card, else a cargo vehicle's, wins over the others; or the first of the type Tab stepped to (`docs/HUD_HOTKEYS.md`).
  - There are 33 authored slots (`Info/Portraits/P1`–`P33`, 11 by 3). A larger selection says how many more are not shown.
- **Clicks:**
  - Click: only that unit.
  - Shift-click: remove that unit.
  - Ctrl-click: only that unit's type.
  - Ctrl+Shift-click: remove that type.
- The tooltip names the unit, its health and its state.
- **On the map,** every selected unit and building shows its health as a number beside its health bar (`health_text` in `scripts/ui/map_overlay.gd`).
- **The header type strip (`Infantry ×9`, …) is gone.**
  - With five or more types it overflowed the header and pushed the Restart button off screen.
  - The portraits show the same breakdown, and Ctrl-click narrows by type as the strip did.

## Checks

- `tests/selection_portraits_test.gd` (headless) checks:
  - Shift held and repeating during a drag keeps the box, and the Shift-box adds a unit to an existing selection;
  - another key still cancels a drag;
  - one portrait per unit, the count in the name, health and details hidden;
  - the outlined first portrait, icons, health colours and tooltips;
  - Shift-click removes a unit, and a click keeps only one.
- `tests/card_priority_test.gd` (headless) checks that a Cargo vehicle takes the card from a Deforester and a Tank, and a Grail Sentinel from Marines and a Hearth-Wain, with the Hearth-Wain next; that their portraits come first and Tab steps on in that order; and that a type picked with Tab keeps the card.
- `tests/selection_portraits_runtime_check.gd` (rendered) selects 26 mixed units and checks that the portraits fit inside the Info column. It saves `selection_portraits.png`.
- `hud_layout_test` checks that the strip is gone and that Ctrl-click and Ctrl+Shift-click work on types. `hud_layout_runtime_check` narrows to the Tank with a real click on its portrait.
