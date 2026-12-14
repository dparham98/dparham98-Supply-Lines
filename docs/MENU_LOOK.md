# The menu's look: Command Glass

On 2026-12-12 the owner asked for the menu not to be the HUD re-proportioned, and four skins were offered: Rail Yard,
Brass & Glass, Field Map and Command Glass (`docs/images/menu_skins_overview.jpg` shows them beside the old look). On
2026-12-13 they chose **Command Glass**, and asked for the player to be able to change its teal to the Cyborgs' rustic
red or to gold. The other three skins were removed; they are in the history of the branch that offered them
(`claude/menu-background-skins-1797033224`, commit f3049b9).

Command Glass is dark tinted glass with two corners cut away, thin luminous edges and bright corner brackets, and
squared technical capitals (Rajdhani): a command console's tactical display. It is the look of the main menu and the
loading screen, and of the Hotkeys, Gameplay and volume panels when the menu opens them (asked for on 2026-12-13).
The HUD, the pause menu and the end screen keep the game's own look, and so do those panels in the pause menu.

## The colour

The Options screen's **INTERFACE** row chooses the menu's colour: **Teal** (the default), **Cyborg red** or **Gold**
(docs/SETTINGS.md, Interface). The menu changes at once, and the loading screen opens in it. The glass, its edges, the
titles, the text, the tile glow and each screen's main action all take the colour. A faction card's frame keeps its
faction's colour in every one (red for the Cyborgs, blue for the Knights); only the neutral frame, round an opponent
not found yet, takes the menu's.

`docs/images/menu_look_colours.jpg` shows the front screen, VS AI and Options in each colour.

## How it works

- Each colour is a folder of `assets/ui/menu_look/`: `teal/`, `red/`, `gold/`. Each holds the same files: `look.tres`
  (a `MenuLook`, `scripts/ui/menu_look.gd`: the palette and every part by role), `theme.tres` (buttons, lists, fields,
  pop-ups and tooltips), a style for each role in `styles/` (menu_panel, panel, list_panel, list_focus,
  list_selected, key_badge, tile_backing, tile_focus, card_backing, bar_back, bar_fill, and primary_normal, _hover,
  _pressed, _disabled for each screen's main action), `tile_glow.tres`, and the frames: `tile_frame.png` and
  `card_frame_neutral.png`, `_cyborgs.png`, `_knights.png`. The fonts are shared: `display_font.tres`,
  `title_font.tres` and `body_font.tres` (Rajdhani, in `assets/fonts/rajdhani/` with its licence).
- **The scenes are saved in teal**, so the editor shows the menu as the game does: `scenes/ui/main_menu.tscn`,
  `faction_card.tscn` and `loading_screen.tscn` use the teal files and colours, and the tiles' and cards' frames are
  `scenes/ui/menu_frame.tscn` (`scripts/ui/menu_frame.gd`: one nine-patch; a card's frame picks its faction's).
- **`MenuLook.recolour(root, colour)`** changes a screen to a colour: each file from one colour's folder for the
  same file from the other's, and each colour of one palette (accent, accent_lit, text, muted, rule, glow,
  primary_text) for the same one of the other's, its alpha kept. No two colours share a palette colour, so a screen
  can always be told from its colours, and changed back. The main menu calls it when it opens and when the setting
  changes; the loading screen when it opens.
- **The shared panels** (`hotkey_settings.tscn`, `preferences_panel.tscn`, `volume_settings.tscn`) are saved in the
  game's look, for the pause menu. When the main menu opens, `MenuLook.adopt(panel, teal)` gives each the look: the
  menu's theme for the HUD's, a look style of the same size for each of its own (`ADOPTED`: hotkeys_panel,
  preferences_panel, hotkeys_list, key_button, key_chosen...), the look's font, and the palette for the game's gold,
  cream and grey. They are then in the look's files, so `recolour` changes them with the rest. The Hotkeys panel's
  code colours (changed keys, its key names and faction headings) follow through `recoloured()`; clashes stay red,
  and the command card's empty slots keep the in-game card's look.

## How it is made

- `scripts/tools/make_menu_look_art.py` draws the frames in each colour: thin edges round a cut-cornered square, with
  glowing brackets at the corners, drawn four times larger and scaled down. Needs Pillow.
- `scripts/tools/build_menu_look.gd` makes everything else from the teal values in it. Red and gold are teal with each
  colour turned to another hue, one for the dark glass (burgundy, bronze) and one for the bright edges and text (rust
  red, gold). Red's brights are also deepened, so they read as rust, not pink (`HUES`). Run it after the art has been imported:

  ```
  python3 scripts/tools/make_menu_look_art.py
  godot --headless --path . --import
  godot --headless --path . --script res://scripts/tools/build_menu_look.gd
  ```

  To change the look, change the values there and run it again: the scenes use the files, so they follow. A new style
  in the scenes must point at a file in `assets/ui/menu_look/teal/`, and a new colour must be one of the palette's, for
  the other colours to reach it.
- A new colour is a hue in `HUES`, a line in `make_menu_look_art.py`'s `COLOURS`, and its id and name in
  `GameSettings.MENU_COLOURS` and `MENU_COLOUR_NAMES`, then an item in Options' Menu colour list.

## Checks

`tests/menu_look_test.gd` (headless, with a settings file of its own):
- every colour has its theme, fonts, a style for every role, its frames and glow, and no palette colour of another;
- the menu's scenes are saved in teal, with no HUD theme, style or gold left;
- choosing each colour on the Options screen makes the whole menu that colour at once: panels, tiles' frames and
  titles, the screens' titles and rules, Start match, the faction card's frames and the tile glow; it is saved and
  read back; and teal again puts back the teal files;
- the Hotkeys, Gameplay and volume panels have the menu's theme and look styles in the menu, none of the game's
  gold, and change colour with it; opened on their own (as the pause menu does) they keep the game's look;
- the loading screen opens in the colour chosen.

`tests/main_menu_test.gd` checks a faction card shows its faction's frame.
