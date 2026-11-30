# HUD performance

The owner's play-test notes from 2026-11-29:
- **Portrait:** the portrait should be a fixed size always. Opening the build menu changed it.
- **Lag:** opening the build menu caused lag, and the HUD seemed to cost a lot generally. This is a top priority.

## How other RTS games keep a HUD cheap

Most real-time strategy games use a fixed console frame like this one: minimap, selection info, portrait and command card. What keeps them cheap is how they update it:
- **Layout:** the frame never changes size. Every page of commands, the build page included, goes in the same grid of buttons, and only the buttons' pictures change. When there are more buildings than buttons, the build page has more than one page.
- **Updates:** the panels change when something they show changes, not every frame.
- **Portrait:** the portrait has a fixed size.
- **Minimap:** the map is drawn a few times a second, and the camera's outline follows every frame.

This HUD worked the other way: each frame it worked out every panel afresh and wrote every value back. Those writes cost little in themselves. The cost was writes that made Godot lay a panel out again, or build something, even when nothing had changed. The fixes below stop those writes.

## What was wrong, and what changed

- **The Build page built buildings every frame:**
  - **Cause:** to read a building's size and costs, `DepotNetwork.plan_spec` built a whole Depot, Keep or production building and threw it away. That was about 16 ms each. The Build page asks for every kind it offers each frame, so the game ran at about 7 fps while it was open.
  - **Fix:** what a building scene tells `plan_spec` (its footprint, its stats resource and its model) is now read once and kept (`_scene_facts`). The stats resource is the shared one, so cost changes still show.
  - **Placement too:** placing a Depot built one every frame as well; it now uses the kept footprint.
- **The panel grew on the Build page:** the Cyborgs' Build page has 13 tiles in 4 rows. With the payer line above them that was 7 px taller than the panel, so the whole bottom panel grew. The portrait, the camera's bottom edge and everything else moved with it.
  - **Fix:** the Build page's rows are 2 px apart instead of 4, so 4 rows and the payer line fit. The panel stays 272 px tall.
- **The portrait** is now at most 360 × 204 (`Ornament/Portrait` `custom_maximum_size`), so it can't grow even if the panel does. In windows narrower than about 1500 px it narrows, as before (`UNIT_PORTRAITS.md`).
- **Panels laid out again every frame:**
  - **Cause:** each frame the HUD hid every info and context section, every bar and the state line, then showed again the ones that apply. Each hide and show made Godot lay those columns out again, even when the end result was the same.
  - **Fix:** what's wanted is now gathered while the frame is worked out and set once, only where it changed (`_stage`, `_set_state`, `set_icon`). The Keep's storage ceiling row did the same and now shows or hides once.
- **Restyling every frame:**
  - **Cause:** the alert feed, the production and research tiles and the fuel tile set their icon colours every frame. Each theme colour that's set notifies the button, which lays it out again. Each multi-select portrait's health bar colour was also set every frame, which redraws the bar.
  - **Fix:** they are set only when they differ (`tint`, `untint`).
- **Hover:** while the pointer moves, the map overlay looks for what's under it. That was a ray test against every mesh of every unit, building and resource each frame.
  - **Fix:** a quick screen-distance test now skips anything well away from the pointer first (`SelectionBounds.near_pointer`). It uses a sphere round the model that is measured once a second.
- **The minimap** was drawn whole every frame while the camera moved, just to move the view outline.
  - **Fix:** the map is now drawn 10 times a second. The outline, the alert pulses and the frame are on a light layer of their own (`Map/View`, `minimap_view.gd`) that's drawn every frame.
- **The hover card** was laid out again every frame while the pointer rested on something. It is now sized again only when what it shows changes.

## Measured

All measured at 1920 × 1080 in the debug build, on an RTX 5070 Ti, with vsync off.

**Opening the Build page** on Two Lakes, at the start, with the game held still:

| | Before | After |
|---|---|---|
| A frame with the Build page open | 139–145 ms (7 fps) | 3.3–3.6 ms |
| The HUD script's own time | 145–148 ms | 0.24–0.31 ms |
| Bottom panel, Cyborg Build page | 279 px | 272 px |

- **First open:** opening the Build page for the first time in a match took 0.3–0.5 s once, for the first reads and the tiles' art. The loading screen now does that before play starts (`LOADING_SCREEN.md`).

**A busy match.** Knights against Cyborgs, both played by the AI, held still after 6 minutes of play: about 65 units, 20 of yours selected, the camera on your army and the pointer circling over the map.

| | Before | After |
|---|---|---|
| Whole frame | 18.1 and 20.6 ms in two runs | 16.7 ms |
| Hover test | 1.9 ms | 1.0 ms |
| HUD script, and the layout it causes | 3.0–3.5 ms | 2.1 ms |
| Columns laid out again each frame | Info, Context, bars and stats, every frame | none |
| Minimap while the camera pans | drawn whole every frame (2.1–2.9 ms) | drawn whole 10 times a second, outline every frame |

- **Still to do:** drawing the bottom panel's controls costs about 2 ms a frame. The map overlay's bars and outlines cost 2–3 ms with the pointer moving. Most of a busy frame is still the 3D scene: the units' models, their animation and the shadows (`PERFORMANCE.md`).

## Checks

`tests/hud_steady_layout_test.gd` (headless) runs on Two Lakes for both factions in a 1920 × 1080 window. It checks:
- The bottom panel stays 272 px tall, and the portrait 360 × 204, in each of these states, each with and without the Build page open: nothing selected, a unit, the base, a group, and a production building. A truck's Worksite page is checked too.
- The Build page costs under 20 ms a frame. Before this change it cost about 100 ms even headless.
- With 20 units selected and nothing changing, the info and context columns aren't laid out again, and the feed's buttons aren't restyled.
- Panning the camera redraws the whole minimap no more than 10 times a second, and its view outline every frame.
- The hover test skips a unit 900 px from the pointer.

Run against the code before this change, it fails on:
- 100 column layouts in 20 frames;
- a Build page frame of about 100 ms;
- the Cyborgs' 279 px panel.
