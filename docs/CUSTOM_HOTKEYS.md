# Custom hotkeys

The owner asked on 2026-12-03 for custom hotkeys in the menu that the player can save. The main menu's SETTINGS row and the pause menu each have a **Hotkeys…** button. It opens the Hotkeys panel in the menu's place; **Done** or Esc comes back.

## The panel

- **The rows:** one for every key a command tile, Build page tile, Load or crate page tile, header button, camera control or control group reads: 97 actions, under ten headings in two columns. Each row shows the action's name and the key it is on.
- **Scrolling:** the list is longer than the panel. The mouse wheel over it, or its scroll bar, runs it down to the last rows. A key reached with the arrow keys scrolls into view.
- **Each faction's keys:** the Cyborgs' and the Knights' production and Build page tiles have rows of their own, under their own headings, so each side's can be set apart. Unit commands (Move, Stop, Attack and the rest), the vehicle and building tiles and the Load and crate pages are one row each, shared by both sides.
- **Rebinding:** click a key (or focus it and press Enter), then press the new key. The row says *Press a key…* while it listens. Esc stops listening and leaves the key; so does a click anywhere.
- **Kept at once:** a new key is saved as soon as it is pressed and works at once, in the menu and in a match. A rebound key shows in amber, and its hint names the default.
- **Back to the default:** right-click a key to put its default back. **Reset all keys** puts every key back.
- **Keys the game keeps:** Esc, Tab, Shift, Ctrl, Alt, the system key, Caps Lock, Enter, Backspace, F10 and F11 can't be given to an action. Pressing one while the panel listens says what it does, and the panel goes on listening. The panel's *Fixed* line lists them, with the mouse controls, which can't be rebound either.
- **Shared keys:** many actions share a key on purpose, because their tiles are on different cards or pages and never show together (F is Fell, Deforester, Foundry, Farm, Focus Depot and Food). After a rebind the panel names the other actions on that key. It doesn't refuse a key that another action uses.

## In a match

- **Every tile follows:** the HUD's key badges, tile hints and the Build and Focus selection header buttons show the new key as soon as it is set, including from the pause menu mid-match.
- **Clashes show red:** if two tiles shown together end up on one key, both badges turn red. The key then presses only one of them, so rebind one. Only rebound keys can cause this: the default keys are chosen so that tiles shown together never share one.
- **Ctrl still saves groups:** a control group's key recalls it, and Ctrl with that key saves it, whatever the key is.
- **Shift still queues:** a command key pressed with Shift held works its tile and queues, as before (docs/MINIMAP_ORDERS.md).

## Not included

- **The Iron Mine tile** keeps I and isn't listed, as Iron Mines can't be built while they are permanent (docs/PERMANENT_IRON_MINES.md). Neither are Esc's Back and Cancel tiles.
- **Second keys:** each action has one key. Modifiers can't be part of a key, so Shift+Q is Q.
- **Mouse buttons and the wheel** can't be rebound.
- **Text that names a key:** a few hints and notices still say the default letter, such as the Build page's *(B → K)* line and the main menu's note on the Knights.

## Code

- **`scripts/ui/hotkey_list.gd`:** the panel's columns, headings and rows (action and name), and the reserved keys with what each does.
- **`GameSettings`** (`scripts/gameplay/game_settings.gd`):
  - keeps `hotkeys`, action → physical keycode, for the keys moved off their default;
  - saves them in `user://settings.cfg` under `[input]`, by name ("K", "Space"), or by number for a key whose name doesn't read back;
  - on load, ignores an unlisted action, a reserved key, a name that isn't a key and a key at its default.
- **The Input Map:** `set_hotkey()` swaps the action's key event for a copy on the new key, so every `Shortcut`, `is_action_pressed()` and HUD badge reading the action follows. `default_key()` reads the key `project.godot` saves, so the defaults stay in one place (`scripts/tools/setup_command_actions.gd`). `reset_hotkey()` and `reset_hotkeys()` put defaults back. `hotkeys_changed` tells the HUD and the panel.
- **When the keys apply:** at start, when GameSettings loads. A test runs as a script of its own (`-s`) and keeps the project's keys, so a player's rebound keys never break the checks on the same machine.
- **The panel's scene:** `scenes/ui/hotkey_settings.tscn` is written by `scripts/tools/build_hotkey_settings.gd` from the list. Run it again after the list changes:

  ```
  Godot --headless --path . --script res://scripts/tools/build_hotkey_settings.gd
  ```

  `scripts/ui/hotkey_settings.gd` listens for keys and shows them. The scene is instanced in `scenes/ui/main_menu.tscn` and in the pause menu in `scenes/ui/skirmish_hud.tscn`.
- **The HUD:** `skirmish_hud.gd` `refresh_hotkeys()` sets the badges and header labels at start and on `hotkeys_changed`. `mark_key_clashes()` turns a panel's clashing badges red, and runs only while some key is rebound.

## Checks

`tests/hotkey_settings_test.gd` (headless) checks:

- every listed action is in the Input Map with a key, and listed once;
- the list runs past the panel's foot, the wheel over it scrolls it to the last row of each column, and a focused key scrolls into view;
- a rebound key is set in the Input Map, saved by name and read back;
- reserved keys, unlisted actions and an unchanged key are refused, and a key back on its default leaves the file;
- junk lines in the file are ignored, and Reset puts every key back;
- the main menu's panel:
  - has a row per action showing its key;
  - listens on a click, refuses Tab and goes on listening, takes Q, and names the actions sharing it;
  - stops listening on Esc, puts a default back on a right-click and resets all;
  - follows a key set elsewhere, and closes back to the menu on Esc;
- in a match:
  - every tile and header action with a key is listed (but the Iron Mine and Esc tiles);
  - the badge, hint and Build header follow a new key, and the new key works its tile while the old one doesn't;
  - two tiles on one key turn red, and Reset clears them;
  - the wheel over the pause menu or its Hotkeys panel never zooms the map;
  - the pause menu opens the panel, a key set there reaches the HUD, and Esc comes back to the still-paused menu.

`tests/hotkey_factions_test.gd` (headless) shows every card in a Cyborg match and a Knights match:

- **Cyborgs (First Contact):** each unit, a Train with a rider, the header buttons, the Depot and its crate page, a Barracks, Tank Factory, Temple of Science, Foundry and Generator, the Build page and a truck's Load page; and Two Lakes' Build page, which has the Hydro Dam.
- **Knights (Arthurian):** each unit, a Hearth-Wain, a Knights train with a rider, the Keep and its balloon manifest, the Academy, a Dragon Yard, Forge, Farm and House, the Build page and the Hearth-Wain's Load page.

For every tile shown with a key it checks:

- the action has a row in the panel;
- a new key shows on the tile's badge, and the default again after a reset.

It also checks that:

- a rebound key works a tile from the keyboard on each side: the Depot truck on J, and the Forester Maiden's Move on J;
- every listed action is shown on some tile, except the camera and control group keys, which have none.

Needs a human play-test for the panel's feel.
