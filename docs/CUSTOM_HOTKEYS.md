# Custom hotkeys

The owner asked on 2026-12-03 for custom hotkeys in the menu that the player can save. On 2026-12-10 they asked for the Hotkeys menu to be redone in StarCraft II's style, with the camera keys in it. The main menu's Options screen and the pause menu each have a **Hotkeys…** button. It opens the Hotkeys screen in the menu's place; **Done** or Esc comes back.

## The screen

It is laid out as StarCraft II's Hotkeys screen:

- **Profiles, across the top.**
  - **Standard** is every default and can't change.
  - The first key changed on Standard starts a profile of the player's own, **Custom**, and the screen says so.
  - **New…** starts a profile, named by the player, with the keys in use.
  - **Rename…** and **Delete…** work on the profile in use. Delete asks first, naming it, and Standard takes its place.
  - A name needs 1 to 24 characters, no brackets or quotes, and can't be Standard or one in use.
- **Categories, on the left.**
  - **General:** Open the Build page, and the keys no one can change (Esc, Tab, Shift, Ctrl, Alt, Enter and Backspace, F10 and F11, the mouse), greyed with what each does.
  - **Camera:** pan up, down, left and right; zoom in and out (Page Up and Page Down, with the wheel); Overview; Focus HQ; Focus selection; and the four camera locations (F5 to F8, docs/CAMERA_RIG.md).
  - **Control groups:** 1 to 9.
  - **Each faction:** the Cyborgs and the Arthurian Knights, each with its units, buildings and pages (the Build page, the Load page, the crate page, the balloon manifest). There are 34 cards in all, read from the HUD itself.
- **Commands, in the middle.** The category's commands, each with its picture, its **Hotkey** and its **Alternate**.
  - Click a key, or press Enter on a row, then press the new key. The cell says *Press a key…* while it listens.
  - Right-click a row to put its default back.
- **The command card, on the right**, for a unit, building or page: its tiles where the HUD puts them on the 4 × 4 grid, each with its key, and the Knights' card in their own slots.
  - Click a tile, then press its new key. Right-click a tile to put its default back.
- **The chosen command**, under the card: its key and alternate as buttons to rebind, **Clear** for the alternate, **Reset** for its default, and its default key. It also notes what Ctrl does for the camera locations and control groups, any clash, and which keys that work everywhere share its key.
- **Alternates:** each command can take a second key, as StarCraft II's do. Both keys work it.
- **Kept at once:** a new key is saved in its profile as soon as it is pressed, and works at once, in the menu and in a match. A changed key shows in amber. **Reset all keys** puts every key in the profile back.
- **Keys the game keeps:** Esc, Tab, Shift, Ctrl, Alt, the system key, Caps Lock, Enter, Backspace, F10 and F11 can't be given to a command. Pressing one while the screen listens says what it does, and the screen goes on listening. Esc stops listening and leaves the key, and so does a click elsewhere.

### Clashes

A clash shows in red, on the rows, the tiles and the category:

- two tiles on one card on the same key, which then works only one of them;
- two keys that work everywhere (General, Camera, Control groups) on the same key.

Many tiles share a key on purpose. Their cards never show together: F is Fell, Deforester, Foundry, Farm, Focus Depot and Food. A tile on the key of something that works everywhere is noted, not marked. While its card shows, the key works the tile. The Build header's B is off while the Build page shows, so the Build page's tiles can share it.

## In a match

- **Every tile follows:** the HUD's key badges, tile hints and the Build and Focus selection header buttons show the new key as soon as it is set, including from the pause menu mid-match. An alternate works the tile too; the badge shows the main key.
- **Clashes show red:** if two tiles shown together end up on one key, both badges turn red.
- **Ctrl still saves:** a control group's key recalls it, and Ctrl with that key saves it, whatever the key is. The same goes for the camera locations.
- **Shift still queues:** a command key pressed with Shift held works its tile and queues, as before (docs/MINIMAP_ORDERS.md).

## Not included

- **The Iron Mine tile** keeps I. Esc's Back and Cancel tiles keep Esc. Both are listed on their cards as fixed, as Iron Mines can't be built while they are permanent (docs/PERMANENT_IRON_MINES.md).
- **Modifiers** can't be part of a key, so Shift+Q is Q.
- **Mouse buttons and the wheel** can't be rebound.
- **Sharing profiles:** there is no import or export of a profile yet.
- **Text that names a key:** a few hints and notices still say the default letter, such as the Build page's *(B → K)* line and the main menu's note on the Knights.

## Code

- **`scripts/ui/hotkey_list.gd`:**
  - `LISTS` holds the General, Camera and Control groups lists, and `NAMES` names every action the screen can rebind (104);
  - also the reserved keys with what each does, the fixed keys General shows, and the notes under some keys.
- **`scripts/ui/hotkey_cards.gd`:** each faction's cards, as the screen draws them: name, group, picture, and each tile's slot, action, card art and name.
  - It is written by `scripts/tools/build_hotkey_cards.gd`, which shows every card on a live HUD through `scripts/tools/card_sweep.gd` and keeps what it reads.
  - Run it again after a card changes; `tests/hotkey_factions_test.gd` fails while the saved cards and the HUD differ:

    ```
    Godot --headless --path . --script res://scripts/tools/build_hotkey_cards.gd
    ```

- **`GameSettings`** (`scripts/gameplay/game_settings.gd`):
  - keeps `profile`, the one in use, and `profiles`, the player's own by name;
  - `hotkeys` and `alternates` are the profile in use's keys moved off their default, and its second keys;
  - saves them in `user://settings.cfg` under `[hotkeys]`: `profile`, and `profiles` = {name: {action: [key, alternate]}}. Keys are saved by name ("K", "Space"), or by number for a key whose name doesn't read back;
  - on load, ignores an unlisted action, a reserved key, a name that isn't a key, a key at its default, an alternate on the key itself, and a profile whose name isn't valid;
  - keys saved before profiles, one line each under `[input]`, become the profile Custom, and the old lines go on the next save.
- **The Input Map:** `set_hotkey()` and `set_alternate()` put the action's key events on its keys, so every `Shortcut`, `is_action_pressed()` and HUD badge reading the action follows.
  - `default_key()` reads the key `project.godot` saves, so the defaults stay in one place (`scripts/tools/setup_command_actions.gd` and `setup_camera_actions.gd`).
  - `reset_hotkey()` and `reset_hotkeys()` put defaults back.
  - `new_profile()`, `rename_profile()`, `delete_profile()` and `use_profile()` manage the profiles.
  - `hotkeys_changed` tells the HUD and the screen.
- **When the keys apply:** at start, when GameSettings loads. A test runs as a script of its own (`-s`) and keeps the project's keys, so a player's rebound keys never break the checks on the same machine.
- **The screen:** `scenes/ui/hotkey_settings.tscn` is saved with every panel, list and the 16 tiles in place; `scripts/ui/hotkey_settings.gd` fills the lists and the card, listens for keys and works out clashes. The scene is instanced in `scenes/ui/main_menu.tscn` and in the pause menu in `scenes/ui/skirmish_hud.tscn`.
- **The HUD:** `skirmish_hud.gd`:
  - `refresh_hotkeys()` sets the badges and header labels at start and on `hotkeys_changed`;
  - `mark_key_clashes()` turns a panel's clashing badges red, and runs only while some key is rebound.

## Checks

`tests/hotkey_settings_test.gd` (headless) checks:

- **GameSettings:**
  - every listed action is in the Input Map with a key, and works everywhere (listed once) or is on a card;
  - the camera locations start on F5 to F8 and the zoom on Page Up and Page Down;
  - the first key changed on Standard starts Custom, is set in the Input Map, saved by name and read back;
  - reserved keys, unlisted actions and an unchanged key are refused, and a key back on its default leaves the profile;
  - an alternate works with the key, is saved, is refused on the key itself, and goes when taken as the key;
  - profiles: bad names refused, a new one starts with the keys in use, each keeps its own, Standard is every default, a key set on Standard starts Custom 2, rename and delete;
  - junk in the file is ignored, and `[input]` lines become Custom.
- **The main menu's screen:**
  - its categories and a category for every saved card;
  - Camera's keys and the Ctrl note;
  - listening on the key button, Tab refused, F9 taken and Custom started;
  - an alternate set and cleared;
  - Overview on F9 clashing with a camera location, in red, with Camera marked, then put back;
  - Esc stopping listening, and General's fixed keys;
  - the Deforester card: Move and Stop where the HUD puts them, a tile clicked and rebound onto Move's key, both badges red and every card with both marked, a right-click putting it back, and a key set elsewhere showing;
  - New…, a refused name, Rename… and Delete… with Esc closing the name row;
  - choosing a profile, Reset all, and the Options summary after Esc.
- **In a match:**
  - every tile and header action with a key is listed, but for the Iron Mine and Esc tiles;
  - the badge, hint and Build header follow a new key, the new key and its alternate work the tile while the old one doesn't;
  - two tiles on one key turn red, and Reset clears them;
  - the wheel over the pause menu, its Hotkeys screen or its Gameplay preferences never zooms the map;
  - the pause menu opens the screen, a key set on a card there reaches the HUD, and Esc comes back to the still-paused menu; the same for the Gameplay preferences.

`tests/hotkey_factions_test.gd` (headless) shows every card the way `card_sweep.gd` does:

- **Cyborgs (First Contact):** each unit, a Train with a rider, the Depot and its crate page, a Barracks, Tank Factory, Temple of Science, Foundry and Generator, a truck's Load page and the Build page; and Two Lakes' Build page, which has the Hydro Dam.
- **Knights (Arthurian):** each unit, a Hearth-Wain, a Knights train with a rider, the Keep and its balloon manifest, the Academy, a Dragon Yard, Forge, Farm and House, the Hearth-Wain's Load page and the Build page.

For every tile shown with a key, it checks that the action is on the screen, and that a new key shows on the tile's badge and the default again after a reset. It also checks that:

- the header buttons follow a new key;
- a rebound key works a tile from the keyboard on each side: the Depot truck on J, and the Forester Maiden's Move on J;
- the cards saved in `hotkey_cards.gd` are the ones the HUD shows, tile for tile;
- every listed action is shown on some tile or works everywhere.

Needs a human play-test for the screen's feel.
