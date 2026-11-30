# Settings

The owner asked on 2026-11-29 for a shadow quality setting on the main menu, and on 2026-11-30 for an interface size
(docs/HUD_SCALING.md).

## Shadows

The main menu has a **Graphics** section with one choice, **Shadows**, and a line under it saying what the chosen level does. Only the Sun casts shadows (`scenes/maps/lighting.tscn`). The levels are:

| Level | The Sun's shadows |
|---|---|
| **High** (the default) | As the maps are lit: four cascades, a 4096 px shadow map, soft edges |
| **Medium** | Two cascades, the same map and edges |
| **Low** | Two cascades on a 2048 px map (a quarter of the memory), hard edges |
| **Off** | No sun shadows |

- **Saved at once:** the choice is saved the moment it's made, in `user://settings.cfg` (`[graphics] shadow_quality`). It's read back the next time the game runs.
- **Where it applies:** it's set on each map started from the menu, or restarted, as the map loads. A map run straight from the editor (F6), or by a test, keeps the Sun it was saved with.

### What each level costs

Measured with the GPU time for each frame. This is a busy Two Lakes match after 200 s of the Knights AI against the Cyborg AI, held still. It ran at 1920 × 1080 in the debug build on an RTX 5070 Ti, with vsync off, over three runs.

| View | High | Medium | Low | Off |
|---|---|---|---|---|
| Your base, default zoom | 4.4–5.5 ms | 4.3–5.4 ms | 4.2 ms | 2.9–3.6 ms |
| Whole-map overview (Space) | 19.9–25.5 ms | 14.7–15.6 ms | 15.0 ms | 10.0–12.9 ms |

- **Cascades are the cost.** Most of a level's cost is how many cascades it draws. Zoomed out, High's four cascades cost 5–10 ms more than Medium's two. At the overview on High this card manages 40–50 frames a second, and about 65 on Medium.
- **Medium looks almost the same as High** at the normal zoom. The far cascade is a little softer.
- **Low costs about the same as Medium** on this card. Its smaller map and hard edges save memory and texture reads, which matter more on weaker graphics cards. That is untested here.
- **Things tried and dropped for Low:**
  - **One cascade:** its coarse map lost most of the mountains' shadows to the Sun's normal bias, and it cost no less than Medium.
  - **A 200 m shadow distance:** it saved nothing.

## Interface size

The **Graphics** section also has **Interface size**: 80%, 90%, 100% (the default), 110% or 125%. It scales the menus
and the HUD on top of the window scale. It's saved at once (`[interface] ui_scale`) and applied straight away, also to
the menu. A size over 100% is held back to what keeps the bottom panel across the window, and the line under the choice
says so. docs/HUD_SCALING.md has the details.

## Code

- `scripts/gameplay/game_settings.gd` is the `GameSettings` autoload:
  - `shadow_quality`, `set_shadow_quality()` (saves), `load_settings()`;
  - `apply_shadows(scene, level)`. It sets the Sun's cascades and shadow, plus the renderer's sun shadow map size (`RenderingServer.directional_shadow_atlas_set_size`) and edge filter (`directional_soft_shadow_filter_set_quality`). High puts back what the map saved, kept on the Sun as `saved_shadow` meta.
- `MatchSetup.apply` calls `apply_shadows` for a menu match, before the loading screen warms up. So the right shaders are compiled before play (`LOADING_SCREEN.md`).
- `scripts/ui/main_menu.gd` and `scenes/ui/main_menu.tscn`: `%ShadowQuality` and `%ShadowNote`; `%InterfaceSize` and
  `%InterfaceNote`.
- The interface size: `ui_scale`, `set_ui_scale()` (saves and applies), `effective_ui_scale()` and `apply_ui_scale()`
  in `game_settings.gd` (docs/HUD_SCALING.md).

## Checks

`tests/loading_screen_test.gd` keeps its own settings file, so it never changes the player's. It checks:
- with no settings file, shadows are High;
- choosing Medium on the menu saves it and shows its note, and it's read back on the next load;
- a menu match gets two cascades on Medium, none on Off, and four on High (as saved);
- a map run directly keeps its saved Sun when Off is chosen.

`tests/hud_scaling_test.gd` checks the interface size, on a settings file of its own too (docs/HUD_SCALING.md).
