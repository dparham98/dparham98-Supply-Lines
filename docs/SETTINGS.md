# Settings

The owner asked on 2026-11-29 for a shadow quality setting on the main menu.

## Graphics settings

The owner asked on 2026-12-01 for Graphics settings in the main menu. The menu's **Settings** row shows the preset in use and a **Graphics…** button, which opens a panel in place of the menu (Done or Esc closes it). Its **Hotkeys…** button beside it opens the Hotkeys panel (docs/CUSTOM_HOTKEYS.md).

| Choice | Levels (the first is the default) | What it does |
|---|---|---|
| **Preset** | Best, High, Medium, Low; Custom when the choices match none | Sets the quality choices below together |
| **Model detail** | Ultra, High, Medium, Low (High is the default) | How soon distant models switch to simpler versions. See below |
| **Shadows** | High, Medium, Low, Off | See below |
| **Edge smoothing** | Off, FXAA, MSAA 2×, MSAA 4× | Smooths the edges of models. MSAA is cleanest and dearest; FXAA is nearly free and softens the picture |
| **Render scale** | 100%, 85%, 70%, 50% | Share of the window's pixels the 3D scene is drawn at. The HUD stays sharp |
| **Ambient occlusion** | On, Off | The soft shade where units and buildings meet the ground |
| **Glow** | On, Off | Bloom on muzzle flashes, lamps and bright lights |
| **Scenery motion** | On, Off | Wind in the trees and cloud shadows (Two Lakes) |
| **Ground marks** | On, Off | Scorch, tread lines and packed earth ([GROUND_MARKS.md](GROUND_MARKS.md)) |
| **Vertical sync** | On, Off | Frames in step with the monitor |

- **The defaults are the game as it was:** every default is the picture the maps were saved with, which is the High preset. Best adds MSAA 4× and Ultra models. Medium is Medium shadows and models at 85% scale. Low is Low shadows and models at 70% scale with ambient occlusion, glow and scenery motion off.
- **Presets leave two alone:** vertical sync and ground marks are taste, not quality, so no preset changes them.
- **Saved at once, applied on the next match:** each choice is saved when made (`user://settings.cfg`, `[graphics]`) and set on a map as it loads from the menu or restarts. There is no way yet to change them during a match.
- **Costs are not measured.** Only the Shadows levels below have measured costs. What each preset gains on a weak card is untested.

In code, `GameSettings.CHOICES` lists every choice and its levels (`DEFAULT_CHOICES` names a default that isn't the first), `set_choice()` and `set_preset()` save, and `apply(scene)` sets them: the viewport's smoothing, scale and `mesh_lod_threshold`, the sky's ambient occlusion and glow (On puts back what the map saved), the cloud shadows and the terrain's `set_wind()`, the `GroundMarks` node's `set_enabled()`, and the window's vertical sync. `tests/graphics_settings_test.gd` covers it.

## Model detail

The owner asked on 2026-12-13 for model detail in the graphics settings, the highest level carrying the full-resolution models being made in Blender. Imports generate simpler versions of each model (`meshes/generate_lods`), and Godot draws a simpler one once it would differ from the whole model by fewer pixels than the viewport's `mesh_lod_threshold`:

| Level | Threshold | What it means |
|---|---|---|
| **Ultra** | 0 | Every model whole at any distance |
| **High** (the default) | 1 px | Godot's own threshold, the game as it was |
| **Medium** | 2 px | Simpler versions a little sooner |
| **Low** | 4 px | Simplest soonest |

- **Only models with simpler versions change.** A model imported with `generate_lods=false`, such as the Deforester (`docs/INFANTRY_MODEL.md`), is drawn whole at every level.
- **Measured on the Deforester:** with simpler versions generated, 80 of them on Two Lakes ran at 108 fps against 78 fps without, on the RTX 5070 Ti at 1600 × 900 (2026-12-13).
- **Still to come:** Ultra is to swap in each model's full-detail export where one exists, while the other levels keep the trimmed game export. That is a later change.

## Shadows

The panel's **Shadows** choice has a line under it saying what the chosen level does. Only the Sun casts shadows (`scenes/maps/lighting.tscn`). The levels are:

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

## Audio

Asked for on 2026-12-02 with the Cyborgs' theme (docs/MUSIC.md). The main menu, under SETTINGS, and the pause menu,
under its buttons, show the same three sliders (`scenes/ui/volume_settings.tscn`):

| Slider | Bus | What it covers |
| --- | --- | --- |
| Master | `Master` | everything the game plays |
| Music | `Music` | the faction music (the Cyborgs' playlist) |
| Voice | `Voice` | the narrator's warnings (docs/NARRATOR.md) |

- Each is 0–100% in steps of 5, 100% to begin with. A change is heard at once and kept in `settings.cfg`'s `[audio]`
  section for next time.
- A bus takes the square of its share, so the slider's middle sounds about half as loud rather than barely quieter:
  50% is −12 dB, 25% is −24 dB. 0% mutes the bus, and the slider reads Off.
- The buses are saved in `default_bus_layout.tres`: Music and Voice both send to Master.
- The Voice bus raises every line 5 dB through a hard limiter (`VoiceBoost`, ceiling −1 dB), ahead of the slider. The
  narrator's clips peak only 3–6 dB under full scale, so the limiter holds the peaks and the speech stays clean: a
  line plays about 4.5 dB louder.
- The Master bus ends in a hard limiter (`OutputGuard`, ceiling −0.5 dB), so music and a voice line together never
  clip the output.
- The owner found the first mix's music much quieter than the voices at full volume, then the louder theme's voices a
  little too quiet (2026-12-02). At full volume now, the theme (docs/MUSIC.md) is about 2.5 dB louder than the Cyborg
  narrator and level with the Knights'. Music at about 85% puts it level with the Cyborg voice.

## Gameplay

The owner asked on 2026-12-10 for a way to save certain preferences. The Options screen's **GAMEPLAY** row and the pause menu's **Gameplay…** button open the Gameplay panel (`scenes/ui/preferences_panel.tscn`) in the menu's place; Done or Esc comes back. The Options row sums it up ("Scrolling normal, health bars when damaged, replays saved.").

| Preference | Levels (the first is the default) | What it does |
|---|---|---|
| **Scroll speed** | 100%, then 50, 75, 125, 150, 200% on the slider | The camera's pan speed, arrow keys and edge alike, as a share of the map's own (docs/CAMERA_RIG.md) |
| **Edge scrolling** | On, Off | The cursor at the window's edge pans the camera |
| **Keep the cursor in the window** | On, Off | Confine Cursor: the cursor can't leave the window while it has focus |
| **Zoom toward the cursor** | On, Off | The wheel zooms toward the cursor, or toward the middle of the view |
| **Health bars** | Damaged and selected, Always | Bars on damaged, selected and hovered things, or on every unit and building. Alt shows them all either way |
| **Tile hints** | Normal (0.25 s), Quick, Slow, Off | How long the pointer rests on a tile before its hint shows |
| **Save replays** | On, Off | Each match played from the menu is saved for the Replays screen (docs/REPLAYS.md) |

- **Saved at once, in force at once:** each change is saved in `settings.cfg`'s `[gameplay]` section, only while off its default. It is set on every map loaded from the menu, and on the map it was changed in from the pause menu, at once.
- **A map run straight from the editor or a test** keeps the camera it was saved with.
- **Reset** puts every preference back.

### The menu remembers

The main menu keeps its last choices in `settings.cfg`'s `[menu]` section, so the next time the game opens it shows them again: VS AI's mode, your faction and the AI's, the ladder's faction, and the custom game's name, faction and open slot. They are saved when a match, a ladder search, a lobby or a replay starts from the menu. A test that runs on the player's own settings file neither reads nor writes them (`keeps_memory()`).

## Interface

Asked for on 2026-12-13, with the menu's look (docs/MENU_LOOK.md). The Options screen's **INTERFACE** row has a
**Menu colour** list: **Teal** (the default), **Cyborg red** or **Gold**. The main menu changes at once, and the
loading screen opens in it, and so do the Hotkeys and Gameplay panels opened from the menu. It is saved in
`settings.cfg`'s `[interface] menu_colour`. The HUD, the pause menu (its Hotkeys and Gameplay panels included) and
the end screen keep the game's own look.

## Code

- `scripts/gameplay/game_settings.gd` is the `GameSettings` autoload:
  - `shadow_quality`, `set_shadow_quality()` (saves), `load_settings()`;
  - `apply_shadows(scene, level)`. It sets the Sun's cascades and shadow, plus the renderer's sun shadow map size (`RenderingServer.directional_shadow_atlas_set_size`) and edge filter (`directional_soft_shadow_filter_set_quality`). High puts back what the map saved, kept on the Sun as `saved_shadow` meta.
- `MatchSetup.apply` calls `apply` (which calls `apply_shadows`) for a menu match, before the loading screen warms up. So the right shaders are compiled before play (`LOADING_SCREEN.md`).
- `scripts/ui/main_menu.gd` and `scenes/ui/main_menu.tscn`: `%ShadowQuality` and `%ShadowNote`.
- Gameplay: `GameSettings.PREFERENCES` lists each preference and its levels; `preference(key)`, `set_preference(key, level)` (saves, and sets the map it was last applied to), `reset_preferences()`, and `apply_preferences(scene)`. That sets the rig's `pan_speed` (its own speed times the scroll speed) and `edge_pan_enabled`, `confine_cursor` and `zoom_to_cursor` (`CAMERA_TOGGLES`: a preference can turn one off, but never on where the scene or a test has it off), the HUD's `tip_delay`, and each map overlay's `always_health`. `preferences_changed` tells the menus. The panel is `scripts/ui/preferences_panel.gd`. `remember(key, value)` and `remembered` keep the menu's choices.
- Menu colour: `GameSettings.MENU_COLOURS` (teal, red, gold) and `MENU_COLOUR_NAMES`, `menu_colour`, `set_menu_colour(colour)` (saves; `menu_colour_changed` tells the menu, which calls `MenuLook.recolour`). `tests/menu_look_test.gd` checks it with a settings file of its own.
- Volumes: `GameSettings.volume(bus)`, `set_volume(bus, level)` (snaps, applies, saves), `apply_volumes()` (at
  start-up and on every change), `volume_db(level)`. The sliders are `scripts/ui/volume_settings.gd`; the main menu's
  instance is `%Volume`, the pause menu's `PauseMenu/Center/Panel/Body/Volume`. `tests/audio_settings_test.gd`
  checks them with a settings file of its own.

## Checks

`tests/loading_screen_test.gd` keeps its own settings file, so it never changes the player's. It checks:
- with no settings file, shadows are High;
- choosing Medium on the menu saves it and shows its note, and it's read back on the next load;
- a menu match gets two cascades on Medium, none on Off, and four on High (as saved);
- a map run directly keeps its saved Sun when Off is chosen.

`tests/preferences_test.gd` keeps its own settings file. It checks:
- every preference starts on its default, refuses a level it doesn't have, is saved only off its default, and is read back; junk in the file is ignored;
- the main menu's Gameplay panel shows the defaults, its toggles, slider and lists set the preferences, Esc closes it and the Options summary follows;
- a match takes the scroll speed, edge scrolling, zoom, health bars and tooltip delay, follows a change made while it runs, and the pause menu's panel switches edge scrolling off at once;
- the menu's choices are saved under `[menu]` and a new menu opens on them, and a test on the player's own file keeps no menu memory.
