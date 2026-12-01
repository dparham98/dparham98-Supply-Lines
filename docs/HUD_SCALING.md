# HUD scaling

Asked for on 2026-11-30, item 3 of the HUD suggestions in the round 3 audit: a fixed portrait frame, and one layout
scaled to every window, so the portrait frame keeps the proportions of the owner's reference picture (frame 178 × 210,
portrait 172 × 204, columns packed tight).

Changed after the play-test of 2026-12-01. The owner: "The HUD should have the same proportions for all players like
in a normal RTS. … The game should just be 16x9 … for all resolutions, and the HUD with the same proportions to the
screen." So:
- **The game is one 16:9 picture.** Every window shows the same 1600 × 900 interface units, scaled evenly to fit.
- **No Interface size setting.** The first version had one on the main menu (80% to 125%). It is gone: the HUD is the
  same share of the picture for everyone.
- **A big group no longer pushes the panel off the screen.** In the first version a 1280 × 900 window was 1280 units
  across, and 14 selected units (11 portraits a row) pushed the command card and Menu button past the right edge and
  squeezed the minimap. 1600 units fit the widest group the portraits show (three rows of 11).

## What was wrong before

The project had no stretch mode, so one interface unit was one window pixel:
- **The HUD shrank on bigger screens.** At 3840 × 2160 the bottom panel was 272 pixels tall, an eighth of the screen.
- **The portrait frame took the spare width.** The columns had fixed widths, and the frame took the rest. The frame
  went from 178 wide at 1280 to 818 at 1920, so a portrait looked like a different picture in each window.
- **At 1280 × 900 the panel ran 12 px off the right edge.** The selection column held 300 units of text.

## Scaling

`project.godot` lays the game out for 1600 × 900 and scales it to the window, keeping 16:9
(`window/size/viewport_width = 1600`, `viewport_height = 900`, `window/stretch/mode = canvas_items`,
`window/stretch/aspect = keep`):
- **The scale** is `min(window width / 1600, window height / 900)`, the same across and down.
- **A window that isn't 16:9** shows the picture centred, with black bars at the top and bottom (a taller window) or
  at the sides (a wider one). The 3D view is inside the picture too, so no player sees more of the map than another.
- **The 3D view** is drawn at the window's full resolution inside the picture.
- **2D** is drawn at the window's resolution too, so text and frames stay sharp; only their size is scaled.
- **The window** opens at 1600 × 900. F11 or Alt+Enter switches to full screen (docs/WINDOW_CONTROLS.md).

| Window | Scale | Picture in the window | Bars |
|---|---|---|---|
| 1600 × 900 | 1.00 | 1600 × 900 | none |
| 1920 × 1080 | 1.20 | 1920 × 1080 | none |
| 2560 × 1440 | 1.60 | 2560 × 1440 | none |
| 3840 × 2160 | 2.40 | 3840 × 2160 | none |
| 1280 × 720 | 0.80 | 1280 × 720 | none |
| 1280 × 900 | 0.80 | 1280 × 720 | 90 px top and bottom |
| 1920 × 1200 (16:10) | 1.20 | 1920 × 1080 | 60 px top and bottom |
| 2560 × 1080 (21:9) | 1.20 | 1920 × 1080 | 320 px each side |

**Nothing else had to change for the mouse:**
- Godot hands the game the pointer in interface units, the bars taken off.
- `Camera3D` projects and unprojects in interface units too.

So clicks, the selection box, health bars and the minimap all line up as before.

## The bottom panel

The columns keep the widths of the reference picture (`scenes/ui/skirmish_hud.tscn`):

| Column | Width |
|---|---|
| Minimap (`MapColumn`) | 208, after 30 of padding |
| Selection (`Info`) | 288; 572 for a group's portraits, filling the selection bay |
| Stats (`Context`) | 262 |
| Logistics (`Logistics`) | 286: storage, energy, production power |
| Portrait frame (`Ornament`) | at least 178 |
| Command card (`Commands`) | 208, a 4 × 4 grid |

The columns are 22 apart, with a pilaster painted in each gap between bays (docs/HUD_CONSOLE.md).

- **The portrait** is 172 × 204 at the right of `Ornament`, beside the command card
  (`Ornament/Portrait`, `custom_maximum_size`).
- **The frame** is drawn 178 wide behind it (`hud_ornament.gd` `frame_width`).
- **The spare width** (about 320 units left of the frame) is now the logistics bay (docs/HUD_CONSOLE.md). A group's
  stats move into it.
- **Long stat values** end in an ellipsis rather than widening the stats column (`V1`–`V6`). The longest today, the
  Azure Dragon's "160 F · 60 I · 25 C · 4 housing", fits.
- **Most portraits are renders** shown whole (`HUD_RENDERS.md`), so a wide one such as the Dragon's or the Depot's
  has bands above and below it.
- **The composed portraits** fill the frame (`UNIT_PORTRAITS.md`).

## How other RTS games do it

- **One layout, scaled:** the console (minimap, selection, portrait, command card) is laid out once and scaled with
  the screen, so its parts keep their shapes and the same share of the screen.
- **One shape of view:** StarCraft II, for one, shows ultrawide screens with bars at the sides, so no player sees more
  of the map.
- **A UI scale setting:** some add one (Age of Empires IV). The owner chose not to: the HUD is the same for everyone.

The portrait in particular is fixed: a frame that changes shape changes the picture.

## Code

- `project.godot` `[display]`: the 1600 × 900 layout, the stretch mode and aspect.
- `scripts/ui/hud_ornament.gd`: the frame at the right of the `Ornament` column.

## Checks

`tests/hud_scaling_test.gd` (headless) checks:
- **The settings:** 1600 × 900, `canvas_items`, `keep`, and no Interface size.
- **The picture in each window of the table:** always 1600 × 900 units, scaled evenly, centred between the bars.
- **The bottom panel, on First Contact,** in 1600 × 900, 1280 × 900, 1920 × 1080 and 2560 × 1080 windows. Each with a
  unit, the Depot, a group, 33 units (three full rows of portraits), the Build page and an Azure Dragon:
  - 272 units tall across the whole width;
  - the minimap whole;
  - the portrait 172 × 204 beside the command card;
  - the command card inside the edge;
  - the Dragon's stats shown in full.
- **Clicks:** a click in window pixels selects the unit under it at 1920 × 1080, and in the letterboxed 1280 × 900 and
  pillarboxed 2560 × 1080 windows.

`tests/hud_steady_layout_test.gd` checks the portrait stays 172 × 204 on Two Lakes in every state.
