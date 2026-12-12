# Main menu, match setup and pause menu

Asked for on 2026-11-22:

- a menu screen where you pick 0 or 1 AI opponents, or spectate a game between two AIs;
- a menu that prepares the game for choosing a faction;
- a pause menu in the HUD.

Built on the enemy AI (docs/ENEMY_AI.md), which plays either side.

Asked for on 2026-12-09: a StarCraft-style front screen that leads to every way to play and the game settings: VS AI,
an online ladder, and custom games where a player joins or creates a lobby. While queuing, your side shows your
faction's unit, the Ubermech or a Marine, and this can be seen before any online matchmaking exists. (Until
2026-12-11 the Cyborgs showed the Deforester, and the Marine's flourish was a shot.)

Asked for on 2026-12-10: the Hotkeys menu redone in StarCraft II's style with the camera keys (docs/CUSTOM_HOTKEYS.md),
preferences the player can save (docs/SETTINGS.md, Gameplay), and replays with a StarCraft II-like replay viewer
(docs/REPLAYS.md).

## The background

Asked for on 2026-12-12: a different background, since the first map (First Contact's picture, `source_map.png`)
shouldn't be anywhere in the game, ready for the animation (a GIF or a looped video) that will replace it.

The menu and the loading screen are drawn over `scenes/ui/menu_background.tscn`: a clip that loops (its **Video**,
a VideoStreamPlayer) over its first frame (its **Poster**), dimmed by a shade and a vignette so the menu reads over
it. `scripts/ui/menu_background.gd` scales the clip to cover the screen in its own shape and starts it, muted. The
loading screen shows only the poster: building a match stalls the game for a moment, and a stalled clip would
stutter.

**The clip is a placeholder:** 30 seconds of slow pushes and drifts over three views of Two Lakes, cross-fading from
one to the next and from the last back to the first, so it loops without a cut
(`assets/ui/menu/menu_background.ogv`, 1280×720 at 24 frames a second, and `menu_background_poster.jpg`). The views
are rendered by `scripts/tools/render_menu_background.gd` and made into the clip by
`scripts/tools/make_menu_background_loop.py`; both say how to run them. A real flight round the map would look
better, but this container renders the whole map at about 15 seconds a frame.

**Putting in the final animation:**

1. Godot plays Ogg Theora video (`.ogv`), not GIFs or MP4s. Convert the animation with ffmpeg, for example
   `ffmpeg -i animation.gif -c:v libtheora -q:v 7 -an menu_background.ogv` (or from a video file the same way). A
   clip that should loop must end where it starts.
2. Save its first frame as the poster, for example `ffmpeg -i menu_background.ogv -frames:v 1 poster.jpg`.
3. Replace `assets/ui/menu/menu_background.ogv` and `menu_background_poster.jpg` with them (or give the Video and
   Poster nodes of `menu_background.tscn` the new files). If the animation isn't 16:9, set the scene's
   `video_aspect` to its width over its height.

The HUD's minimap still starts from `source_map.png`: it is First Contact's own minimap, which Two Lakes and the
balanced map replace with theirs, and First Contact isn't offered in the menu.

## The front screen

The game opens on `scenes/ui/main_menu.tscn` (the project's main scene, so **F5** opens the menu). Two Lakes still
runs straight from its scene with **F6**, playing as saved: you against the East AI.

The front screen is the title over six framed tiles, after StarCraft's menu hotspots (five in an exported game, which
has no map editor). Each tile has a render, a line
on what it opens and its key. Pointing at a tile or focusing it lights it: the glow behind comes up, the art lifts and
the title brightens (`scripts/ui/menu_tile.gd`). The frames are the HUD's art-deco frame, `assets/ui/hud_frame.png`,
drawn by `scenes/ui/deco_frame.tscn` in two nine-patch halves so the corners and the emblem keep their shape at any
size. Four skins that would give the menu a look of its own instead are offered in docs/MENU_SKINS.md.

| Tile | Key | Opens |
| --- | --- | --- |
| VS AI | V | A match against the computer, the sandbox, or two AIs to watch (below). |
| Ranked ladder | L | The 1 v 1 queue (a preview: see below). |
| Custom games | C | The list of lobbies to join, and Create game to host one. |
| Replays | R | The saved replays, to watch, rename or delete (docs/REPLAYS.md). |
| Options | O | Graphics…, Gameplay…, Hotkeys… and the volumes. |
| Map editor | E | The map editor on Two Lakes (docs/MAP_EDITOR.md). Only in a run from the Godot editor: the editor writes the project's own files, which an exported game can't. |

**Exit** closes the game. A line at the bottom says the online services aren't connected yet.

Every other screen has its title and a line under it at the top, Back at the bottom left and its main action at the
bottom right. **Back** or **Esc** returns: to the front screen, or from a lobby to the list of games. Returning to the
front focuses the tile that was used.

**Map editor:** the owner asked on 2026-12-10 for the map editor (from its own branch) to be part of this menu. Its
tile sits beside Options. The editor's Exit (or File > Exit to Main Menu) comes back to the front screen with the Map
editor tile focused. Its Test Map plays the map in the sandbox; leaving that test (the pause menu's **Back to
editor**) goes back to the editor, not the menu, and the test isn't recorded as a replay (`MatchSetup.test_map`).

**Your unit:** VS AI, the ladder and the lobby show your faction's unit on a pedestal in a card
(`scenes/ui/faction_card.tscn`, which holds `scenes/ui/faction_preview.tscn`):

- **The Cyborgs** show the Ubermech (`scenes/models/ubermech_model.tscn`, at 0.4 scale so it stands on the
  pedestal) in the Cyborgs' frame, with a red ring and rim light.
- **The Arthurian Knights** show the Round Table Marine (`scenes/models/round_table_marine_model.tscn`) in the
  Knights' frame (`knights_hud_frame.png`), with a blue ring and rim light.
- The unit sways slowly on its turntable, and dragging it with the left button turns it.
- Every 7 seconds, and when the faction is chosen, it shows off:
  - The Ubermech takes turns firing its laser and its six-pod volley, with the beam, rounds and smoke it has in a
    match. They go into the preview's `Shots` node (`scripts/ui/preview_shots.gd`), scaled as the Ubermech is.
  - The Marine inspects his carbine (his `Inspect` clip, 3.4 s): from his rest pose, the carbine held across the
    body, he lifts it to port arms, turns it to look over one side and then the other, and lowers it again. The clip
    ends on the rest pose, so he goes back to holding position without a jump. It is authored in Blender by
    `Blender/Characters/RoundTableMarine/animate_round_table_marine_inspect.py` and exported with his other clips.
- **Random**, and an opponent not found yet, show the two units in turn as dark silhouettes under a question mark.
- Under the unit the card names the faction only (CYBORGS, ARTHURIAN KNIGHTS), not its unit. A smaller line under
  the name appears only for a status: the ladder opponent's "Not searching" or "Searching…", and Random's "Picked
  when the match starts".

Both models are saved in the preview scene, with its lights, camera and pedestal, in its own 3D world, and the script
only chooses which shows. A preview draws only while it is on screen.

## VS AI

**Match:** one of three, on Two Lakes:

| Choice | What you get |
| --- | --- |
| Play against 1 AI (the default) | You take the West start; the AI takes the East, with the same rules and fog. |
| Play with no opponent (sandbox) | You take the West start alone. The East start's Depot and units are cleared and its AI is off. Neither side can win. |
| Spectate: AI against AI | An AI plays each start. You see the whole map with no fog and can click anything to inspect it, but give no orders. |

**Factions:** a faction for each side; the Cyborgs are chosen to start with. With no opponent, only your faction
shows. Spectating, the rows are the West AI and the East AI.

- **Arthurian Knights** (docs/ARTHURIAN_KNIGHTS.md; selectable from 2026-11-23) can be chosen on either row. Since
  2026-11-24 an AI side can be the Knights: the Knights AI (docs/KNIGHTS_AI.md) plays them, and a Knights East start
  gets the Keep and two Forester Maidens as the West does. A faction an AI cannot play would still show as
  "· You only" and be locked on an AI's row.
- **The Knights' start:** the West start's Cyborg Depot, Deforester and Cargo truck are replaced by a Keep on the
  same spot, two Forester Maidens and a 25 Food crate. The start is saved as `scenes/maps/starts/knights_start.tscn`
  (positions from the start marker). The Keep keeps its own stock: 150 iron, 150 wood, 300 Food. The rest of Two
  Lakes, the mines and the East start are unchanged.
- **Food:** a Knights player makes Food from Farms (docs/KNIGHTS_ECONOMY.md).

**Your card** shows your faction's unit, or the West AI's while spectating. The map's picture and a line on it sit
beside the choices.

**Start match** (Start watching, when spectating) loads the map behind the loading screen, which warms the match up
before it starts (docs/LOADING_SCREEN.md). Restart, in the pause menu or the HUD, loads the match again behind the
same screen.

**Coming back:** leaving a match opens the menu on the screen it was started from (VS AI, the ladder or the lobby), as
it was left: the match, the factions, the ladder's faction and the lobby's name and slots
(`MatchSetup.menu_state`).

## The ranked ladder (a preview)

There is no ladder server yet. The screen is built as it will be used, so it can be seen and tried now:

- **Your side:** your card, and Cyborgs, Knights or Random under it. The card shows the faction chosen.
- **The opponent's side:** a card with the unknown opponent, standing still until you search.
- **Find match** starts the search. The clock in the middle counts up and the status says it is searching. Your
  faction is locked, and the opponent's silhouettes turn over. No opponent is ever found, and the screen says so.
- **Cancel search**, Esc, Back or Practice vs AI stops the search. With a search running, the first Esc stops it and
  the second goes back.
- **Practice vs AI** plays the computer on Two Lakes now, as your queued faction (Random picks one). The computer's
  faction is picked at random, as an opponent's would be on the ladder.
- The middle column names the queue (Ranked 1 v 1) and its map pool (Two Lakes).

## Custom games (a preview)

**The list of games** has columns for the game, its host, map and players, and a panel that shows the selected
lobby. Until custom games are online no lobby is listed. The empty list says so and offers **Create game**, and
**Join game** stays off. `show_lobbies()` fills the list: each lobby is a Dictionary of name, host, map and players.

**Create game** hosts a lobby:

- **Game name:** the name other players would see.
- **Map:** Two Lakes, with its picture.
- **Players:** slot 1 is you on the West start, with your faction. Slot 2, the East start, is one of:

  | Slot 2 | Start game |
  | --- | --- |
  | Computer (the default), with its faction | Plays against the computer, as VS AI. |
  | Open | Off. The lobby waits for a player to join, which no one can until custom games are online. |
  | Closed | Plays alone, as the sandbox. |

- **Your card** shows your faction's unit beside the slots.
- **Cancel** (Esc) goes back to the list.

## Replays

The Replays screen lists every saved replay, newest first: its name, players, length, result and date. Choosing one
shows its details on the right; there it can be renamed, or deleted after a confirm that names it. **Watch** (Enter
or a double-click) opens it in the replay viewer behind the loading screen, and leaving the viewer comes back here.
**Open folder** shows the replays' folder. With none saved yet, the screen says so and offers VS AI. See
docs/REPLAYS.md for the recording and the viewer.

## Options

**Graphics…**, **Gameplay…** and **Hotkeys…** open their panels in the menu's place, and their Done or Esc comes
back. Each button has a line beside it: the graphics preset, the gameplay preferences in a few words, and the hotkey
profile with how many keys it changes. Under them are the Master, Music and Voice volumes.

- **Graphics:** the Shadows choice (High, Medium, Low or Off) and the rest are saved at once and set on the map when
  a match loads (docs/SETTINGS.md).
- **Gameplay:** scroll speed, edge scrolling, the cursor, zoom, health bars, tooltip delay and whether replays are
  saved, kept at once (docs/SETTINGS.md, Gameplay).
- **Hotkeys:** profiles of keys in StarCraft II's style, saved as soon as they are set, and in force at once
  (docs/CUSTOM_HOTKEYS.md).

**The menu remembers:** the last choices made on it (VS AI's mode and factions, the ladder's faction, the custom game's
settings) are kept in the settings file, so it opens on them the next time the game runs (docs/SETTINGS.md).

**Code:**

- `scripts/ui/main_menu.gd` drives the menu. Its screens are the children of `Center`, shown one at a time by
  `show_screen()`. The Graphics, Gameplay and Hotkeys panels hide `Center` while they are open.
- `scripts/ui/faction_card.gd` and `scripts/ui/faction_preview.gd` are the cards and their units;
  `scripts/ui/deco_frame.gd` picks a card's frame; `scripts/ui/menu_tile.gd` lights the front screen's tiles.
- `scripts/gameplay/match_setup.gd` is the `MatchSetup` autoload. It keeps the choice across scene changes and
  restarts, and `menu_state`, what the menu showed when the match started. When the map loads, the skirmish calls
  `MatchSetup.apply`.
- A map run straight from its scene, or from a test, is not `configured`, and plays exactly as saved.

**Factions:** `MatchSetup.FACTIONS` lists them, with `playable` and `ai` (whether an AI can play it). `start()`
refuses a side that can't be played by whoever plays it. Each side's choice is set on the game as `game.factions`
("player" and "enemy" to an id). `MatchSetup.apply` swaps in the Knights' start (`_knights_start`), placing each piece at the West start before it enters the map so the Keep claims its own footprint there (`docs/SHORTFALL_WARNINGS.md`). The Build page
still offers both factions' buildings.

## Spectating

- **The West AI:** Two Lakes has a second copy of the enemy AI, `PlayerAI`, set to play the West start (`team =
  "player"`, `opponent = "enemy"`). It is saved switched off (`process_mode` Disabled), and spectating switches it
  on. Each AI still plays under its own side's fog.
- **The view:** the fog's `viewer` is set to "spectator", a name on neither side, so nothing is hidden and the map
  isn't dimmed.
- **Read-only:** `game.spectating` keeps the HUD read-only:
  - no command buttons, no Build button, no Depot or production sliders;
  - right-clicks on the map and minimap give no orders.

  Selecting and inspecting work as usual.
- **The winner:** the header says which AI won, "WEST AI WINS" or "EAST AI WINS", once the other has nothing left.

## The pause menu

Under its buttons, AUDIO has the Master, Music and Voice sliders, the same as the main menu's (docs/SETTINGS.md). Below them, **Hotkeys…** opens the Hotkeys screen and **Gameplay…** the gameplay preferences in the menu's place, and their Done or Esc comes back to the menu (docs/CUSTOM_HOTKEYS.md, docs/SETTINGS.md). A preference changed there reaches the match at once.

**Opening it:**

- **Esc** opens it, as does the HUD's **Menu (Esc)** button beside Restart.
- If a command or placement is armed, Esc cancels that first, as before. The next Esc opens the menu.
- The playtest panel's spawning also keeps its own Esc.

**While it is open:**

- The game is paused.
- The menu takes every click, key and turn of the mouse wheel, so the wheel never zooms the map behind it. Esc closes it. F11 and Alt+Enter still switch fullscreen, and the cursor is free to leave the window while the menu is open (docs/WINDOW_CONTROLS.md).
- Enter, Space and the arrow keys work its buttons.
- It shows the match: the map, who plays and their factions.

**Its buttons:**

- **Resume (Esc).** A game that was already paused from the playtest panel stays paused.
- **Restart match:** the same match again.
- **Main menu.**
- **Surrender:** asks once more, then concedes the match, and the defeat banner follows (docs/END_SCREEN.md). Only in an undecided match against an AI.
- **Quit game.**

**Code:** `scripts/ui/pause_menu.gd`. The `PauseMenu` node is saved in `scenes/ui/skirmish_hud.tscn`.

## Checks

`tests/main_menu_test.gd` (headless) checks:

- the background loops a muted clip over its poster, covering the screen in its own shape, and nothing in the menu
  shows the first map's picture (`tests/loading_screen_test.gd` checks the loading screen shows the poster with the
  clip off);
- the menu opens on its front screen, each tile and the L key open their screens, and Esc and Back come back to the
  front, focusing the tile;
- the Map editor tile (key E) opens the map editor, and its Exit comes back to the front screen with the tile focused;
  the editor's Test Map starts the sandbox with the pause menu's Back to editor, records no replay, and leaving it
  opens the editor again;
- your card shows the Ubermech for the Cyborgs and the Round Table Marine for the Knights, in the Knights' frame; the
  Marine's flourish plays his Inspect clip, which raises the carbine midway and ends on his rest pose, and the
  Ubermech's fires its laser and then its pod volley into the preview; the card names the faction only, with no
  unit name under it; spectating, the card is the West AI's;
- the ladder shows your faction's unit against an unknown opponent, and both units as silhouettes for Random; Find
  match runs the clock, locks the faction and turns over the opponent's silhouettes; Esc stops the search, then goes
  back; leaving stops it too;
- custom games list no lobbies and show the empty list; a listed lobby shows as a row and in the panel, but can't be
  joined; a hosted lobby waits on an open slot, starts with a closed one, and its card shows your faction;
- a lobby with a closed slot starts the sandbox as the chosen faction, and Practice vs AI the queued faction against
  the computer; after each, the menu opens on the screen it was started from, as it was left;
- the menu is the main scene and lists the factions; the Knights are open on both rows, including yours while
  spectating, and a match against the Knights puts a Keep at the East start played by the Knights AI;
- the rows follow the mode;
- Start match loads Two Lakes with the East AI on and the West AI off;
- Esc pauses into the pause menu, keys stop there, and Esc resumes; an armed command takes Esc first;
- the Menu button opens the menu, and Resume keeps an earlier pause;
- Main menu goes back to the menu, which remembers the match;
- the sandbox clears the East start and leaves its AI off;
- spectating runs both AIs, has no fog, gives the HUD no commands, ignores right-click orders, sets the West AI's
  workers going, and names the winner;
- the Knights against the AI put a Keep on the West start with two Forester Maidens, remove the Cyborg start, and
  leave the East AI playing.

A 14-minute spectated game was run headless (`--fixed-fps 30`). Both AIs built up and fought, and the West won,
with no script errors.
