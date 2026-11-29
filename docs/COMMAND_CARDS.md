# Command card art

The 82 ruby and gold cards in `assets/ui/command_cards/` come from the `supply-lines-command-cards-v1` pack. Each is an opaque 128 px PNG with no text, imported lossless with no mipmaps. The small tinted glyphs in `assets/ui/icons/` stay in use for stats, portraits, alerts and other small graphics.

## Where they are used

- All 36 square tiles use cards: the command grid, the global build page and the Cancel button on the pick prompt. They are assigned in `scenes/ui/skirmish_hud.tscn`.
- Each tile uses the `CommandCard` theme variation in `assets/ui/supply_lines_theme.tres`. It draws the card edge to edge at the 46 px tile size, without changing other buttons.
- The other cards (header, selection strip, alerts, crate panel, dropdowns, rail hints, F10 panel) are in the folder but not assigned. Those controls have text labels or dynamic content and are not square tiles.

## Art that follows state

`set_card()` in `scripts/gameplay/skirmish_hud.gd` swaps the image:

| Button | Images |
| --- | --- |
| Auto-refuel | On or off, showing the current setting |
| Trips | Once, all or repeat, showing the current setting |
| Deploy/Pack up supplies | The action the button will take |
| Generator Pause/Resume | The action the button will take |
| Pin/Unpin payer | The action the button will take |

## Button states

Cards are opaque, so states use the image colour instead of the background: hover brightens, pressed and disabled darken. A tile that cannot be afforded is also darkened, and its tooltip still says what is missing. Unaffordable and disabled tiles look similar, but the card is still clickable.

`tests/command_cards_test.gd` covers assignment, fit and the state swaps. Nobody has judged the look or the small-size readability in play.

## HUD colours

The HUD palette matches the supplied HUD reference: olive-black panels, bronze borders, gold accents, a crimson message strip and cream text. Health stays green. Energy is now cream everywhere it appears as a resource. Team colours, the other resource colours and world markers (selection box, Depot range ring, order pings) did not change.

## Knights cards

A Knights player's HUD has the cobalt, ivory and gold frame, so its cards are cobalt too (asked for after the Round 3 play-test, 2026-11-29).

- `assets/ui/command_cards/knights/` holds a copy of every card with the ruby ground (#4a0d20) turned cobalt (#162c56). The gold border, glyphs and renders are unchanged. Where ruby blends into gold at a diagonal edge, the blend keeps its share of gold.
- `scripts/tools/make_knights_command_cards.gd` makes the copies. It changes only pixels on the ruby-to-gold blend, so a render's own reds (a mine's band, the Derail slash) stay. Rerun it after adding or changing a card, then run `--import`:
  - `Godot --headless --path . -s scripts/tools/make_knights_command_cards.gd`
  - `Godot --headless --path . --import`
- In a Knights match, `use_knights_cards()` in `skirmish_hud.gd` swaps every command tile (grid, build page, pick prompt) to its copy when the HUD opens, and gives the empty slots `assets/ui/knights_slot_empty.tres` (navy). `set_card()` picks the copy too. A card with no copy keeps its ruby art.
- Cyborg matches keep the ruby cards.
- `tests/knights_command_cards_test.gd` checks every card has its copy, the colours, and both matches.
