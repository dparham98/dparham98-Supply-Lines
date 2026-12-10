# Map editor

Asked for on 2026-12-09: a map editor in the style of StarCraft II's, for the tiles Two Lakes is made of, with
brushes for tiles and for textures. Its screen was then laid out after StarCraft II's terrain editor (the Galaxy
Editor's Terrain module), for ease of use: menus and a toolbar along the top, the Terrain Palette on the left, the
minimap on the right and a status bar along the foot, in a dark theme.

## Opening it

- From the main menu: the **Map editor** tile (key **E**), beside Options (docs/MAIN_MENU.md). The tile shows only in
  a run from the Godot editor, because the editor writes the project's own files and bakes with the editor's
  executable; an exported game can do neither. Exit comes back to the menu's front screen.
- Or open `scenes/editor/map_editor.tscn` and press **F6**.

It opens Two Lakes from `assets/maps/lakes/layout.png` (the cells), `assets/maps/lakes/paint.png` (brushed
textures, when there are any), the mines in `scenes/maps/lakes_skirmish.tscn` and the dam channels in
`scenes/maps/lakes_terrain.tscn`, and shows the ground as the game draws it, in the map's own light.

![The map editor, on the Textures layer, with the mirror on](images/map_editor.jpg)

## The screen

| Part | What it holds |
| --- | --- |
| Menu bar | **File** (Save, Save and Bake, Save Version, Open Version, Test Map, Bake Log, Exit), **Edit** (Undo, Redo, the mirror, Delete Dam Channel), **View** (Tile Colours, Grid, Labels), **Terrain** (the layers, the tools, the brush's shape, size and strength, Turn Mine Site) and **Help** (Keyboard Shortcuts). Every entry shows its shortcut. On the right: the map, its scene and "unsaved changes" after a change. |
| Toolbar | Save, Save and Bake; Open Version, Save Version; Undo, Redo; **Test Map**; the four layers (Tiles, Textures, Mines, Regions); the mirror; Tile Colours, Grid and Labels; Keyboard Shortcuts and Exit. |
| Terrain Palette (left) | The tools (Paint, Fill, Erase, Pick), the brush (shape, size, strength, falloff), the mine site stamp when it is chosen, the layer's items, and a line on what a click does. |
| Minimap (right) | The tiles in their layout colours, the starts, the dam channels and the camera's view. Click or drag on it to look there. |
| Map Problems (right) | What is wrong with the map as it stands, and what saving will do to the mines. Click a problem to look at it. |
| Bake (right) | How the bake is going or went, with a bar while it runs, and its log. |
| Status bar | X, Y and Z under the pointer (metres from the map's north-west corner, and the ground's height), its tile, what it looks like (or the mine's iron, or the dam channel); what the editor is doing, or the map's make-up; the brush and the mirror. |

The window's title carries the map's name, with a * while there are unsaved changes. Pointing at a control for a
moment shows its tooltip: what it is, its shortcut, and a line on what it does. (The project turns Godot's own
tooltips off, so the editor draws its own: `scripts/editor/editor_tip.gd`.)

## Layers and tools

Like StarCraft II's terrain layers, the editor works on one layer at a time: **Ctrl+1** to **Ctrl+4**, the toolbar,
or **Tab** to go round them. The tools are **Paint** (B), **Fill** (F), **Erase** (E) and **Pick** (I); a tool that
does nothing on a layer is greyed out. **Right-click** always picks up what is under the pointer, with any tool. The
keys 1 to 9, 0, - and = choose the layer's items, in the palette's order.

### Tiles

Tiles are what the game plays on: where units walk, what stops them and what can be gathered. They are the colours
of `layout.png` (`scripts/tools/map_layout.gd`), and only the seven Two Lakes uses are offered (it has no ore
fields).

| Key | Tile | In the game |
| --- | --- | --- |
| 1 | Grass | Open ground. |
| 2 | Desert | Open ground, sandy. |
| 3 | Forest | Trees: slow to walk through; wood is cut here. |
| 4 | Water | The lakes. Nothing crosses but on a dam. |
| 5 | Mountain | Rock no unit crosses. |
| 6 | Coal | A coal seam to dig. |
| 7 | Mine Site | The notch in the rock where an iron mine stands. |

- **Paint** brushes the tile on, under a round, square or diamond brush (**S** goes round the shapes) from 1 m to
  80 m across (**[** and **]**, or Ctrl+wheel). Mine sites are left alone by the brush and the fill, so a stray
  stroke cannot break one.
- **Fill** fills the connected patch of one kind of ground under the pointer, like a paint bucket.
- **Mine Site** is a stamp, not a brush. A click cuts a whole 4 × 3 site into the ground with the rock it needs
  behind and beside it and two rows of open ground in front, so it is sound as `MapLayout.mine_site_errors` checks.
  The site opens to the south, west, north or east (**R** turns it). Two Lakes has no site opening north: the game
  looks north, so the mine's door would be hidden behind its rock, and Map Problems says so. **Its mine** sets the
  iron of the mine the new site gets. A site that would overlap another or spoil one beside it is refused, with the
  reason in the status bar.
- **Erase** on the Tiles layer fills a mine site in with rock; it takes the site's mine away when saved.

### Textures

Textures change only how the ground looks. The bake still works out every point's textures from the tiles (grass in
drifts, sand and cracked earth in the desert, scree at the foot of rock and so on; [TERRAIN3D.md](TERRAIN3D.md));
brushed paint is laid over that. The palette shows the twelve Terrain3D textures as pictures: Grass, Flowering
Grass, Forest Floor, Sand, Stony Sand, Cracked Earth, Cliff, Scree, Dirt, Snow, Coal and Stone (keys 1 to 9, 0, -
and =).

- **Strength** (Shift+[ and Shift+], or Shift+wheel): how much one stroke lays on. Hold the brush still to lay on
  more.
- **Falloff**: how far in from its edge the brush fades: none paints evenly to the edge, all fades from the middle.
  The brush's outline shows a fainter line where the fade begins.
- **Erase** wipes brushed paint off, back to what the bake works out.
- Each point holds at most two brushed textures: a third brushed over them replaces the weaker. Paint covers the
  ground's own colour in proportion, keeping a quarter of its light and shade. It is laid at the ground's
  half-metre resolution.

### Mines

Every mine site holds one iron mine (`scenes/gameplay/site_mine.tscn`) in the playable scene, and the mine's iron
(`site_reserve`) is its tier ([TWO_LAKES_MAP.md](TWO_LAKES_MAP.md)):

| Key | Tier | Iron |
| --- | --- | --- |
| 1 | Home | 2,250 |
| 2 | Expansion | 3,500 |
| 3 | Pass or gate | 5,000 |
| 4 | Crag | 8,000 |

On the Mines layer a click on a site gives its mine the chosen tier (and the mirrored site's mine too, with the
mirror on); right-click picks a mine's tier up. With **Labels** on, each site shows its mine's iron in the tier's
colour. Saving brings the playable scene's mines into line with the sites: a new site gets a new `MineNN` in its
middle, a mine whose site was filled in is taken away, and every mine's `site_reserve` is written. Map Problems says
beforehand what saving will add and take away. A mine with no `site_reserve` holds its site's own 7,500 and shows as
such until a tier is given to it.

### Regions

The Regions layer holds the dam channels: the stretches of water across which a Hydro Dam can be built
(`dam_channels` on the terrain scene's `Ground`). They are drawn on the ground in blue, and listed in the palette.

- **Paint**: drag across the water to draw a channel (at least 2 cells each way; Escape stops). Channels cannot
  overlap. Clicking a channel chooses it.
- **Erase**, or **Delete** with one chosen: takes a channel away, with its mirror.
- **Pick**, or a click in the list: chooses a channel; the list's click also looks at it.

A channel that is not all water is a problem: no dam could be built across it. Saving writes the channels into
`scenes/maps/lakes_terrain.tscn`.

## Mirror

Two Lakes is mirrored left to right, so both starts have the same to hand ([TWO_LAKES_MAP.md](TWO_LAKES_MAP.md)).
The mirror (**M**, or the toolbar) makes every change on the other side too: **Mirror Left to Right** reflects it
across the middle line, as Two Lakes is drawn; **Mirror Turned** copies it half a turn round the map's centre. Tiles,
fills, mine sites, mines' iron, paint and dam channels are all mirrored.

## Moving round

The camera is the game's: the wheel zooms to the pointer, the middle button drags the ground, the arrows pan (Shift
faster), and O shows the whole map. The minimap moves the view too. The camera counts the palette, the side panels,
the menus and the status bar as covering the window, as the game counts its HUD (docs/CAMERA_RIG.md): each edge of
the map comes up to the panel beside it, 10 m past the last cell, so the cells along the edges can be zoomed in on
and brushed, and O fits the whole map between the panels. A point looked at from the minimap, Map Problems or the
channel list lands in the middle of that part of the window.

The editor draws at most 60 frames a second, and 15 while its window is in the background: at the overview the whole
map's forest is on screen, and an uncapped editor would keep the graphics card and a core busy. It puts the game's
own frame rate back when it closes. Zoomed out past 160 m (the camera's size), the trees cast no shadows: at the overview they
were most of what the editor drew (16.8 million triangles in 4,000 draw calls, against 6.4 million in 1,100 without
them), for shadows too small there to see. Zoom in and they come back (`shadow_zoom` on the Forest node).

**G** shows the grid of cells round the pointer,
**P** the tile colours over the ground, and **L** the labels (starts, mines' iron and dam channels).

**F1** (Help > Keyboard Shortcuts) lists every shortcut; the menus are where they are set
(`MENUS` in `scripts/editor/map_editor.gd`).

| Keys | Does |
| --- | --- |
| Ctrl+1 to Ctrl+4, Tab | The Tiles, Textures, Mines and Regions layers; the next layer |
| B, F, E, I | Paint, Fill, Erase, Pick |
| 1 to 9, 0, -, = | The layer's items |
| Right-click | Pick up what is under the pointer |
| S | The brush's shape: round, square, diamond |
| [ ] or Ctrl+wheel | Brush size |
| Shift+[ Shift+] or Shift+wheel | Brush strength |
| R | Turn the mine site |
| M | Mirror |
| P, G, L | Tile colours, grid, labels |
| Delete | Delete the chosen dam channel |
| Ctrl+Z; Ctrl+Y or Ctrl+Shift+Z | Undo; Redo (100 steps; a stroke is one press of the button) |
| Ctrl+S | Save |
| Ctrl+B | Save and Bake |
| Ctrl+Shift+S | Save Version |
| Ctrl+O | Open Version (Delete, in it, deletes the chosen version) |
| Ctrl+F9 | Test Map |
| Ctrl+Q | Exit to the main menu |
| F1 | Keyboard Shortcuts |

## The live view

Every stroke shows at once in the tile colours and on the minimap. The ground itself (heights, banks, textures and
colour) follows a moment later: `scripts/editor/terrain_preview.gd` bakes just the changed patch and what it reaches,
on a background thread, with the same code as the real bake (`scripts/tools/terrain3d_baker.gd`), and writes it into
Terrain3D in memory. A patch of a few cells takes about a second; the status bar says when the ground is catching
up. Trees grow on forest tiles as you brush them (`scripts/editor/forest_preview.gd`), and the lakes show as a flat
stand-in for the water.

When the editor opens a map that was saved but not baked, it first brings the whole ground up to date with the
saved tiles and paint (a minute or two), so what you see is what you saved.

## Map Problems

The list is checked again after each change:

- a mine site that is broken (the map cannot be baked until it is cut again or filled in);
- a mine site opening north;
- a dam channel that is not all water;
- a start marker that no longer stands on open ground.

Below the list, what saving will do to the mines ("Saving adds 2 mines and takes away 2 mines.").

The starts are saved in the playable scene: move them there, in the Godot editor, after changing the map.

## Saving, baking and testing

- **Save** (Ctrl+S) writes `layout.png` and `paint.png` into the map's folder (`paint.png` is removed when no paint
  is left), the mines into `scenes/maps/lakes_skirmish.tscn` and the dam channels into
  `scenes/maps/lakes_terrain.tscn`. A scene is written only when something in it changed. The game still plays the
  map as last baked.
- **Save and Bake** (Ctrl+B) saves, then runs the map tools one after the other, each in a Godot process of its own
  (`scripts/editor/map_bake.gd`), as listed in [TWO_LAKES_MAP.md](TWO_LAKES_MAP.md): the map data, the ground blend,
  the Terrain3D ground (with the paint), the water, an import, the trees and shore dressing, the minimap, and a last
  import. It takes a few minutes; the Bake panel shows each step, and **Bake Log** what the tools printed. A broken
  mine site stops it before anything is written. While a bake runs the map can be brushed but not saved, and
  the editor cannot be left.
- **Test Map** (Ctrl+F9) starts the baked map with no opponent (the main menu's sandbox). It asks for a bake first
  when there are changes the game would not see. The pause menu's **Back to editor** (its Main menu button in a test)
  leaves the test and opens the editor again (`MatchSetup.test_map`). A test isn't recorded as a replay.

## Versions

A version is a copy of the map, kept under a name, to come back to. It holds the tiles, the texture paint, the
mines' iron and the dam channels as they were in the editor when it was saved, saved to the map or not. The starts
are not part of it: they stay where the playable scene has them.

- **Save Version** (File menu or toolbar, Ctrl+Shift+S) asks for a name, "Version 1" and so on to begin with, and a
  note if you want one. A name already in use is pointed out, and saving replaces that version. The map itself
  doesn't change.
- **Open Version** (Ctrl+O) lists the versions, the newest first, with the date each was saved. The chosen one
  shows its tiles in their colours, its note and its make-up. **Open Version** (or a double-click) brings it into
  the editor in place of what is there, as one change: Ctrl+Z takes it back. The map's files change only when you
  then Save; Save and Bake makes it the map the game plays.
- **Delete Version…** (or Delete, in the list) deletes the chosen version's folder, after asking. The map, in the
  editor and in its files, stays as it is.

Two Lakes comes with one version, **Original Two Lakes**: the map as the game came with it, to start again from.

Versions are kept in `assets/maps/lakes/versions/`, a folder each, named after the version: `layout.png` (the
tiles, as the map's own layout is kept), `paint.png` when it has paint, and `version.cfg` (its name, note, when it
was saved and its make-up, the mines' iron by site, and the dam channels). The folder holds a `.gdignore`, so Godot
does not import them. They are ordinary project files: commit the ones worth keeping, so they are in Git with the
rest; deleting a committed version shows as a deletion to commit or undo.

## After a bake

After a bake the map's files change in the working copy. Run the checks
(`tests/two_lakes_map_test.gd` asserts the shipped map: twenty sites, the mirror, the ways) and commit them as for
any map change. Baked from an unchanged map, the map data, the ground, the ground blend and the water come out
byte for byte as they were; `scenes/maps/lakes_terrain_landmarks.tscn` comes back with new node ids and the last
digit of a few numbers changed, which can be thrown away (`git checkout` the file), and the minimap is drawn afresh. `scripts/tools/draw_lakes_layout.gd` draws Two Lakes from scratch: running it again replaces
whatever the editor saved.

## Files

| File | What it is |
| --- | --- |
| `scenes/editor/map_editor.tscn` | The editor: the ground, the tile colours, the brush's outline, the grid, the markers, the camera, and the screen's menus, toolbar, docks and dialogs. |
| `assets/ui/editor/editor_theme.tres` | The editor's dark theme: slate panels, light grey text, blue for what is chosen. |
| `assets/ui/editor/icons/` | The toolbar's and palette's icons: white line drawings, 24 px, tinted by the theme. |
| `scripts/editor/map_editor.gd` | The menus and their shortcuts (`MENUS`), the layers, tools and palette, the pointer and keys, the readouts. |
| `scripts/editor/map_document.gd` | The map being edited: cells, paint, brushes and their shapes, mine sites and their mines' iron, dam channels, the mirror, history, problems, saving and versions. `MAPS` lists the maps it can open, with where their versions are kept. |
| `scripts/editor/terrain_preview.gd` | Brings the Terrain3D ground up to date, a patch at a time. |
| `scripts/editor/forest_preview.gd`, `tile_overlay.gd` | The trees, and the tile colours cast over the ground. |
| `scripts/editor/map_markers.gd`, `cursor_grid.gd`, `editor_tip.gd` | The labels and dam channels on the ground, the grid round the pointer, and the tooltips. |
| `scripts/editor/map_bake.gd` | Save and Bake: the tools, in order. |
| `scripts/tools/terrain3d_baker.gd` | The Terrain3D bake, whole or a patch at a time, with the paint. `build_terrain3d_map.gd` runs it for the whole map. |
| `assets/maps/<map>/paint.png` | The brushed textures: 2048 px, one to each Terrain3D pixel. Red and green are the two textures, blue the second's share, alpha how much paint lies there. Read by the bake as it is (`importer="skip"`). |
| `assets/maps/<map>/versions/` | The map's versions, a folder each (see Versions). Not imported (`.gdignore`). |
| `tests/map_editor_test.gd` | Headless: brushes and their shapes, the mirror, sites, mines' iron, dam channels, undo, saving and versions (to a copy in `user://`), a patch of the ground baked again gives the shipped ground exactly, and the editor opens, answers its menus' shortcuts, brushes water and sinks the ground, sets a mine's iron, draws a dam channel, and saves, opens and deletes a version. |

## Limits

- One map: Two Lakes. Another goes into `MapDocument.MAPS` with its folder, scenes and Crossing.
- The size of the map is fixed at 500 m.
- The trees in the live view stand where the bake plants them, but are not the same trees; reeds, lily pads and shore
  rocks come only with a bake.
- The water is a flat stand-in until a bake shapes it to the new shore.
- The starts are not moved with the ground (see Map Problems).
- The camera does not turn: the game's camera always looks north.
- Baking needs the Godot editor's executable and, for the minimap, a window.
