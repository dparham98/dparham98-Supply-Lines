# Menu skins: options for the menu's look

Asked for on 2026-12-12: the menu shouldn't be the HUD re-proportioned (it used the HUD's art-deco frame and theme
everywhere), and the owner wanted to see options for its graphics and frames, across the menu screens there are.

Four skins are offered, each a complete look for the menu: frames round the front screen's tiles and the faction
cards (each faction's card in its own colour), panels, lists, buttons and each screen's main action, drop-downs, text
fields, key badges, fonts and colours. None is the game's look yet: they are options to choose from. The menu's
scenes are unchanged, still in the HUD's look, until one is chosen.

| Skin | The look |
| --- | --- |
| **Rail Yard** | Riveted gunmetal plate with chamfered corners and gussets, stencilled type (Big Shoulders Stencil) and safety amber, like the rail yards and depots of the game. Main actions are hazard-striped amber plates. |
| **Brass & Glass** | Polished brass bezels held by screws round panes of smoked glass, engraved capitals (Cinzel): a locomotive's gauges or a field instrument. Main actions are brass plates. |
| **Field Map** | Blueprint paper ruled in a grid, white rules with survey marks at the corners and a ruler along the tile frames, condensed draughtsman's capitals (Barlow Condensed) and red marker for the main actions: the planning table where supply lines are drawn. |
| **Command Glass** | Dark tinted glass with two corners cut away, thin luminous edges and bright brackets, squared technical capitals (Rajdhani): a command console's tactical display. |

Pictures of each on the front screen, VS AI, the ladder, Create game and Options are in `docs/images/menu_skin_*.jpg`
(`menu_skins_overview.jpg` puts the four front screens and the current one side by side).

## Seeing them in the game

Open `scenes/ui/menu_skin_gallery.tscn` and press **F6**. The real menu opens, as it is now; pick a skin in the top
right corner, or step through them with **Page Up** and **Page Down**. The menu works as usual under each, so every
screen can be visited, and the cards change frame with the faction.

The gallery lays a skin over the menu at run time (`scripts/ui/menu_skin_preview.gd`): it finds the menu's styles and
fonts by their ids in the scenes (panel, list_selected, display_font...), its gold, cream and grey by colour, each
screen's main action by name (Start, Find match, Create game, Start game, Watch replay), and gives the frames' two
nine-patch halves the skin's frame. It's a preview, not part of the game.

## Once one is chosen

The chosen skin will be saved into the menu's own scenes: the menu theme (no longer the HUD's) on `main_menu.tscn`,
its styles in place of the HUD-coloured ones, its frames on the tiles and on `faction_card.tscn`, and the same look
for the loading screen and, if wanted, the pause menu and the end screen. The other skins, the gallery and the
preview script then go, with the fonts no skin uses. Parts of two skins can be combined (Rail Yard's frames with
Command Glass's buttons, say), and any skin's colours, fonts or frame sizes changed first.

## How they are made

- `scripts/tools/make_menu_skin_art.py` draws every frame, panel, button and badge as a nine-patch PNG into
  `assets/ui/menu_skins/<skin>/`: the metal ones are lit as height fields (bevels, rivets, screw heads), the line ones
  drawn four times larger and scaled down. It is seeded, so a rerun draws the same pixels. Needs numpy, scipy and
  Pillow.
- `scripts/tools/build_menu_skins.gd` makes each skin, `assets/ui/menu_skins/<skin>/<skin>.tres` (a `MenuSkin`,
  `scripts/ui/menu_skin.gd`), from that art: the nine-patch margins, the flat styles, the fonts and colours, and a
  theme copied from the HUD's with the skin's controls. Run it after the art has been imported:

  ```
  python3 scripts/tools/make_menu_skin_art.py
  godot --headless --path . --import
  godot --headless --path . --script res://scripts/tools/build_menu_skins.gd
  ```

- The fonts are in `assets/fonts/`, each with its licence (the SIL Open Font License, which lets a game ship them).

## Checks

`tests/menu_skins_test.gd` (headless): each skin has a theme that restyles the buttons, both fonts, a description, a
style for every role the menu uses, and its own frames for the tiles and for each faction's card; the gallery opens on
the menu as it is (HUD frames); each skin then frames the tiles, colours their titles, marks each screen's main
action, restyles the panels, sets the titles' font and colour, frames each faction's card its own way (and an opponent
not found yet in the neutral frame), and backs the cards; the menu still changes screens under it; and Page Down from
the last skin returns to the menu as it is.
