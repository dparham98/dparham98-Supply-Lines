# HUD scaling

Asked for on 2026-11-30, item 3 of the HUD suggestions in the round 3 audit. The owner chose all three parts:
- a fixed portrait frame;
- one layout scaled to every window;
- an Interface size setting.

The reference is the default 1280 × 900 window: the portrait frame 178 × 210, the portrait 172 × 204, and the columns
packed tight. That window looks exactly as it did; every other window now looks like it.

## What was wrong

The project had no stretch mode, so one interface unit was one window pixel:
- **The HUD shrank on bigger screens.** At 3840 × 2160 the bottom panel was 272 pixels tall, an eighth of the screen.
- **The portrait frame took the spare width.** The columns had fixed widths, and the frame took the rest. The frame
  went from 178 wide at 1280 to 818 at 1920, so a portrait looked like a different picture in each window.
- **At 1280 × 900 the panel ran 12 px off the right edge.** The selection column held 300 units of text.

## Scaling

`project.godot` lays the interface out for 1280 × 900 and scales it to the window
(`window/stretch/mode = canvas_items`, `window/stretch/aspect = expand`):
- **The scale** is `min(window width / 1280, window height / 900)`. The HUD has the same proportions in every window.
- **The 3D view** is still drawn at the window's full resolution.
- **2D** is drawn at the window's resolution too, so text and frames stay sharp; only their size is scaled.
- **The extra length:** a window wider than 1280 × 900's shape gets more units across. A taller one gets more down.

| Window | Interface units | Scale |
|---|---|---|
| 1280 × 900 | 1280 × 900 | 1.00 |
| 1440 × 900 (16:10) | 1440 × 900 | 1.00 |
| 1366 × 768 (16:9) | 1601 × 900 | 0.85 |
| 1920 × 1080 (16:9) | 1600 × 900 | 1.20 |
| 2560 × 1440 (16:9) | 1600 × 900 | 1.60 |
| 3840 × 2160 (16:9) | 1600 × 900 | 2.40 |
| 2560 × 1080 (21:9) | 2133 × 900 | 1.20 |
| 1280 × 1024 (5:4) | 1280 × 1024 | 1.00 |

**Nothing else had to change for the mouse:**
- Godot hands the game the pointer in interface units.
- `Camera3D` projects and unprojects in interface units too.

So clicks, the selection box, health bars and the minimap all line up as before.

## The bottom panel

The columns keep their 1280 × 900 widths in every window (`scenes/ui/skirmish_hud.tscn`):

| Column | Width |
|---|---|
| Minimap (`MapColumn`) | 208, after 30 of padding |
| Selection (`Info`) | 288 |
| Stats (`Context`) | 262 |
| Portrait frame (`Ornament`) | at least 178 |
| Command card (`Commands`) | 212 |

- **The portrait** is 172 × 204 at the right of `Ornament`, beside the command card
  (`Ornament/Portrait`, `custom_maximum_size`).
- **The frame** is drawn 178 wide behind it (`hud_ornament.gd` `frame_width`).
- **Spare width:** in a window wider than 1280 × 900's shape, it is plain panel left of the frame, about 320 units at
  16:9. It is a place for later additions.
- **Long stat values** end in an ellipsis rather than widening the stats column (`V1`–`V6`). The longest today, the
  Azure Dragon's "160 F · 60 I · 25 C · 4 housing", fits.
- **Most portraits are renders** shown whole (`HUD_RENDERS.md`), so a wide one such as the Dragon's or the Depot's
  has bands above and below it.
- **The composed portraits** fill the frame (`UNIT_PORTRAITS.md`).

## Interface size

The main menu's **Graphics** section has **Interface size**: 80%, 90%, 100% (the default), 110% or 125%.
- **What it does:** it scales the whole interface on top of the window scale (`root.content_scale_factor`). Menus and
  the HUD alike.
- **Saved and applied at once:** it goes in `user://settings.cfg` (`[interface] ui_scale`), so the menu shows the new
  size straight away.
- **Held back where the panel wouldn't fit:** a size over 100% is held back to what keeps 1280 units across the window.
  - 125% fits a 16:9 or wider window: 1920 × 1080 gets 1280 × 720 units.
  - It is held to 112.5% at 1440 × 900.
  - Nothing over 100% fits at 1280 × 900.
  - The menu says when it is held back. Making the window wider, or full screen, shows the size chosen, as the window
    changes.
- **A short canvas:** 125% in 16:9 leaves 720 units of height, so the main menu shrinks to fit. Start match stays on
  the screen.
- **Smaller sizes** are never held back. 80% gives a 1920 × 1080 window 2000 × 1125 units.
- **Tests** keep 100% whatever the player chose, until a test sets a size itself.

## How other RTS games do it

Most real-time strategy games do the same:
- **One layout, scaled:** the console (minimap, selection, portrait, command card) is laid out once and scaled with
  the window's height, so its parts keep their shapes.
- **Wider screens:** they get more view, or more art at the sides, rather than wider panels.
- **A UI scale setting:** many add one for players who want the HUD bigger or smaller. Age of Empires IV is one
  example.

The portrait in particular is fixed: a frame that changes shape changes the picture.

## Code

- `project.godot` `[display]`: the stretch mode and aspect.
- `scripts/gameplay/game_settings.gd` (`GameSettings`):
  - `UI_SCALES`, `ui_scale` and `set_ui_scale()` (saves and applies);
  - `effective_ui_scale()` holds a size back;
  - `apply_ui_scale()` runs again whenever the window changes size.
- `scripts/ui/main_menu.gd` and `scenes/ui/main_menu.tscn`:
  - `%InterfaceSize` and `%InterfaceNote` (`interface_note()`);
  - `_fit_panel()` scales `Center` about its middle, because a container resets its children's scale.
- `scripts/ui/hud_ornament.gd`: the frame at the right of the `Ornament` column.

## Checks

`tests/hud_scaling_test.gd` keeps its own settings file. It checks:
- **Interface units:** the size for each window in the table, and 80% at 1920 × 1080.
- **Interface size:** 125% held back in each window, and back to 125% when the window grows again. A size is saved
  and read back, and a size off the list comes back as the nearest one.
- **The main menu:** its note says when the size is held back, and the menu fits 720 units of height.
- **The bottom panel, on First Contact:** at 1280 × 900, 1920 × 1080, 1366 × 768, 2560 × 1080 and 3840 × 2160, and
  at 125% and 80% at 1920 × 1080. Each with a unit, the Depot, a group, the Build page and an Azure Dragon:
  - 272 units tall across the whole width;
  - the minimap, selection and stats columns where they are at 1280 × 900;
  - the portrait 172 × 204 beside the command card;
  - the command card inside the edge;
  - the Dragon's stats shown in full.
- **Clicks:** a click in window pixels selects the unit under it at 1920 × 1080, at 2560 × 1440 at 125%, and at
  1280 × 900. Sending the same click without the scale misses, so the check is real.

`tests/hud_steady_layout_test.gd` checks the portrait stays 172 × 204 on Two Lakes in every state.

Rendered and looked at in 1280 × 900 and 1920 × 1080 windows, and at 1920 × 1080 at 125% and 80%:
- the menu;
- a unit, the Depot, the Build page, an Azure Dragon and a group;
- the pause menu.

1280 × 900 matches the owner's reference picture, and the other windows keep its proportions.
