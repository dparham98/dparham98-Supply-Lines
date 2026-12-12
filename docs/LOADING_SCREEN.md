# Loading screen

The owner's note from 2026-11-29: add a loading screen, even if the start takes a little longer, so that the start is smooth.

## What it does

**Start match** on the menu, and **Restart** in the pause menu or the HUD, now show a loading screen. It has the menu's look, over the menu background's poster (the clip is off, docs/MAIN_MENU.md): the title, the match ("Two Lakes · You (Cyborgs) vs 1 AI (Cyborgs)"), a bar and a line saying what it's doing. The match begins only once the slow first-time work is done behind it:

1. **Loading the map:** the map's files load on a worker thread, so the screen keeps drawing. Before, the menu froze for the whole load. On a Restart, the old match is paused behind the screen meanwhile.
2. **Building the map:** the map is built. This is one long frame, behind the screen.
3. **Warming up:** the new match is held paused while the screen:
   - reads every building either side can place (`DepotNetwork.warm_plan_specs`). That loads each building's scene, its model and the units it trains, and compiles their shaders.
   - opens the Build page and closes it again, so its tiles' art is loaded and drawn;
   - shows the whole-map overview (Space) for a few frames and goes back;
   - waits until the renderer has compiled no shader pipeline for 20 frames in a row. It holds at least 30 frames and never more than 8 s.
4. **Starting:** the match unpauses on its first real frame, and the screen fades out over 0.35 s.

Until the match starts, the screen takes every key and click, so nothing reaches the paused match behind it.

**Dropped mid-load** (`MatchSetup.to_menu()` or another start while the screen is up), the screen first takes the map
it began loading, waiting for it on the main thread (`LoadingScreen.settle()`), and only then does the next scene
load. A background load left running would build the map's unit models while the menu loads the same ones for its
faction cards. Godot 4.7 with Terrain3D does not survive two loads building one scene at once: a CI run logged broken
meshes, and repeating the drop and a reload of Two Lakes crashed in Terrain3D within a few rounds, on main as well.
The game itself can't drop a load, since the screen takes every key, but tests do.

## Why these steps

Each was measured stalling the first time it happened in a match:
- **The first Build page:** 305–552 ms. It loaded every building scene and compiled 40–56 shader pipelines.
- **Each side's first Chapterhouse and Dragon Yard:** 139 ms and 109 ms, when the building scene first loaded during a match. They compiled 30 and 10 pipelines.
- **The first zoom-out to the overview:** 54–114 ms.

Units, shots and effects showed no first-use stall worth warming. Their scenes load with the buildings that make them.

**The same check with the loading screen:** a 10-minute match of the Knights AI against the Cyborg AI was run again at 3× speed.
- **Covered:** the first Chapterhouse and the first Dragon Yard no longer stall.
- **Left:** two compile stalls once the first tanks fight, of 52 ms and 70 ms, for 10 and 1 surface pipelines. The warm-up doesn't cover those yet. The run without the screen had one of them too, 93 ms.

## Measured

Measured on Two Lakes against the Cyborg AI at 1920 × 1080, in the debug build on an RTX 5070 Ti with vsync off. The opening was scripted for 30 s: select your units, open and close the Build page, zoom out to the overview and back, pan to the East start and home.

| | Before | With the loading screen |
|---|---|---|
| Start match to play | 3.2–3.4 s, the menu frozen | 3.9–4.3 s, the screen drawing |
| … of which loading on a worker thread | none | 2.0–2.2 s |
| … building the map | in the frozen menu | 1.0–1.5 s, one frame |
| … warming up | none | 0.5–0.8 s |
| Frames over 33 ms in the first 30 s of play | 2 | 0 |
| Worst frame in the first 30 s | 306 ms (Knights), 552 ms (Cyborgs) | 21 ms, 22 ms |
| Memory once playing | 441–442 MB | 442–444 MB |
| Video memory once playing | 396–397 MB | 402–403 MB |

The scenes it reads stay loaded for the match (`DepotNetwork._facts` keeps them). Opening the Build page did that before as well.

## Notes

- **One worker thread:** Godot 4.7.2 can also load with sub-threads, but with this project that failed to parse many scenes and the map never loaded. So the map loads on one worker thread (`load_threaded_request(path, "PackedScene", false)`). If the request fails, the map loads on the main thread instead.
- **The playtest panel:** the map's playtest panel unpauses the game when it's built. So the screen pauses the match after the map is built, not before.
- **Last child of the root:** the screen moves itself there once the map is built, so its `_input` sees each key before the match does.
- **Maps run directly:** a map run straight from the editor (F6), or started by a test without the menu, loads as before, with no loading screen.

## Code

- `scenes/ui/loading_screen.tscn` and `scripts/ui/loading_screen.gd`: the screen and its steps. `report` records how long each step took.
- `scripts/gameplay/match_setup.gd`:
  - `start()` and `restart()` show the screen;
  - `loading` is true until the match begins, when `match_ready` is emitted;
  - `to_menu()` drops a screen that's still up.
- `scripts/economy/depot_network.gd`: `PLAN_KINDS` and `warm_plan_specs()`.
- `scripts/camera/rts_camera.gd`: `current_view()` and `overview_view()`, for the overview step.
- The pause menu's and the HUD's Restart call `MatchSetup.restart()`.

## Checks

- `tests/loading_screen_test.gd` (headless) checks:
  - Start match shows the screen over everything;
  - the map is built behind it and held paused while every building is read;
  - the Build page is opened and closed again, and keys stop at the screen;
  - the match then starts unpaused and the screen fades and goes;
  - both Restarts load again behind the screen;
  - going back to the menu mid-load drops the screen and leaves nothing loading in the background.
- `main_menu_test`, `shortfall_warnings_test` and `hud_steady_layout_test` start their matches through the menu, so they now wait for `MatchSetup.loading` to clear.
