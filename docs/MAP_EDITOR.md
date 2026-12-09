# Map editor

Asked for on 2026-12-09: a map editor in the style of StarCraft II's, for the tiles Two Lakes is made of, with
brushes for tiles and for textures.

## Opening it

- From the main menu: **Map editor**, beside Quit. The button shows only in a run from the Godot editor, because the
  editor writes the project's own files and bakes with the editor's executable; an exported game can do neither.
- Or open `scenes/editor/map_editor.tscn` and press **F6**.

It opens Two Lakes from `assets/maps/lakes/layout.png` (the cells) and `assets/maps/lakes/paint.png` (brushed
textures, when there are any), and shows the ground as the game draws it, in the map's own light.

## The screen

| Part | What it holds |
| --- | --- |
| Top bar | The map's name (with "unsaved" after a change), Undo, Redo, the mirror, Tile colours, Save, Save and bake, Play and Main menu. |
| Palette (left) | Tiles or Textures, the tools, the brush's settings and a line on what the left and right buttons will do. |
| Map (right) | The minimap: the tiles in their layout colours, with the camera's view outlined. Click or drag on it to look there. |
| Problems (right) | What is wrong with the map as it stands. Click one to look at it. |
| Bake (right) | How the last bake went, and its log. |
| Status bar | The cell under the pointer, its tile and the textures it shows; then what the editor is doing, or the map's make-up. |

## Tiles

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
| 7 | Mine site | The notch in the rock where an iron mine stands. |

- **Brush (B):** paints the tile under a round or square brush, 1 m to 80 m across. Mine sites are left alone by
  the brush and the fill, so a stray stroke cannot break one.
- **Fill (F):** fills the connected patch of one kind of ground under the pointer, like a paint bucket.
- **Mine site:** a stamp, not a brush. A click cuts a whole 4 × 3 site into the ground with the rock it needs behind
  and beside it and two rows of open ground in front, so it is sound as `MapLayout.mine_site_errors` checks. The
  site faces south, west, north or east (**R** turns it). Two Lakes has no site facing north: the game looks north,
  so the mine's door would be hidden behind its rock, and the Problems list says so. Right-click a site to fill it
  in with rock. A site that would overlap another or spoil one beside it is refused, with the reason in the status
  bar.
- **Right-click** with the brush or the fill picks up the tile under the pointer.

## Textures

Textures change only how the ground looks. The bake still works out every point's textures from the tiles (grass in
drifts, sand and cracked earth in the desert, scree at the foot of rock and so on; [TERRAIN3D.md](TERRAIN3D.md));
brushed paint is laid over that. The twelve are Terrain3D's: Grass, Flowering grass, Forest floor, Sand, Stony sand,
Cracked earth, Cliff, Scree, Dirt, Snow, Coal and Stone.

- **Strength:** how much one stroke lays on. Hold the brush still to lay on more.
- **Softness:** how sharp the brush's edge is: low fades from the middle out, high is even to the edge.
- **Wipe paint** takes brushed paint off, back to what the bake works out.
- **Right-click** picks up the texture under the pointer.
- Each point holds at most two brushed textures: a third brushed over them replaces the weaker. Paint covers the
  ground's own colour in proportion, keeping a quarter of its light and shade. It is laid at the ground's
  half-metre resolution.

Tab switches between Tiles and Textures.

## Mirror

Two Lakes is mirrored left to right, so both starts have the same to hand ([TWO_LAKES_MAP.md](TWO_LAKES_MAP.md)).
The mirror (**M**) makes every stroke on the other side too: **Mirror left to right** reflects it across the middle
line, as Two Lakes is drawn; **Mirror turned** copies it half a turn round the map's centre. Mine sites, fills and
paint are mirrored the same way.

## Moving round

The camera is the game's: the wheel zooms to the pointer, the middle button drags the ground, the arrows pan (Shift
faster), Q and E turn, and O shows the whole map. Ctrl+wheel, or [ and ], sizes the brush.

| Keys | Does |
| --- | --- |
| 1 to 7 | A tile |
| Tab | Tiles or Textures |
| B, F | Brush, Fill |
| [ ] or Ctrl+wheel | Brush size |
| R | Turn the mine site |
| M | Mirror |
| G | Tile colours over the ground |
| Ctrl+Z, Ctrl+Shift+Z or Ctrl+Y | Undo, Redo (100 strokes; a stroke is one press of the button) |
| Ctrl+S | Save |
| Ctrl+B | Save and bake |

## The live view

Every stroke shows at once in the tile colours and on the minimap. The ground itself (heights, banks, textures and
colour) follows a moment later: `scripts/editor/terrain_preview.gd` bakes just the changed patch and what it reaches,
on a background thread, with the same code as the real bake (`scripts/tools/terrain3d_baker.gd`), and writes it into
Terrain3D in memory. A patch of a few cells takes about a second; the status bar says when the ground is catching
up. Trees grow on forest tiles as you brush them (`scripts/editor/forest_preview.gd`), and the lakes show as a flat
stand-in for the water.

When the editor opens a map that was saved but not baked, it first brings the whole ground up to date with the
saved tiles and paint (a minute or two), so what you see is what you saved.

## Problems

The list is checked again after each stroke:

- a mine site that is broken (the map cannot be baked until it is cut again or filled in);
- a mine site facing north;
- a mine site with no mine in `scenes/maps/lakes_skirmish.tscn`, or a mine there that no longer stands on a site;
- a dam channel (`dam_channels` on the terrain scene's `Ground`) that is no longer all water;
- a start marker that no longer stands on open ground.

The editor changes only the map's tiles and paint. Mines, starts and dam channels are saved in the scenes: move or
add them there, in the Godot editor, after changing the map.

## Saving, baking and playing

- **Save** (Ctrl+S) writes `layout.png` and `paint.png` into the map's folder (`paint.png` is removed when no paint
  is left). The game still plays the map as last baked.
- **Save and bake** (Ctrl+B) saves, then runs the map tools one after the other, each in a Godot process of its own
  (`scripts/editor/map_bake.gd`), as listed in [TWO_LAKES_MAP.md](TWO_LAKES_MAP.md): the map data, the ground blend,
  the Terrain3D ground (with the paint), the water, an import, the trees and shore dressing, the minimap, and a last
  import. It takes a few minutes; the Bake panel shows each step, and **Show the bake's log** what the tools
  printed. A broken mine site stops it before anything is written.
- **Play** starts the baked map with no opponent (the main menu's sandbox).

After a bake the map's files change in the working copy. Run the checks
(`tests/two_lakes_map_test.gd` asserts the shipped map: twenty sites, the mirror, the ways) and commit them as for
any map change. `scripts/tools/draw_lakes_layout.gd` draws Two Lakes from scratch: running it again replaces
whatever the editor saved.

## Files

| File | What it is |
| --- | --- |
| `scenes/editor/map_editor.tscn` | The editor: the ground, the tile colours, the brush's outline, the camera and the panels. |
| `scripts/editor/map_editor.gd` | The palette, the pointer and keys, the readouts. |
| `scripts/editor/map_document.gd` | The map being edited: cells, paint, brushes, mine sites, the mirror, history, problems and saving. `MAPS` lists the maps it can open. |
| `scripts/editor/terrain_preview.gd` | Brings the Terrain3D ground up to date, a patch at a time. |
| `scripts/editor/forest_preview.gd`, `tile_overlay.gd` | The trees, and the tile colours cast over the ground. |
| `scripts/editor/map_bake.gd` | Save and bake: the tools, in order. |
| `scripts/tools/terrain3d_baker.gd` | The Terrain3D bake, whole or a patch at a time, with the paint. `build_terrain3d_map.gd` runs it for the whole map. |
| `assets/maps/<map>/paint.png` | The brushed textures: 2048 px, one to each Terrain3D pixel. Red and green are the two textures, blue the second's share, alpha how much paint lies there. Read by the bake as it is (`importer="skip"`). |
| `tests/map_editor_test.gd` | Headless: brushes, the mirror, sites, undo and saving (to `user://`), a patch of the ground baked again gives the shipped ground exactly, and the editor opens, brushes water and sinks the ground. |

## Limits

- One map: Two Lakes. Another goes into `MapDocument.MAPS` with its folder, scenes and Crossing.
- The size of the map is fixed at 500 m.
- The trees in the live view stand where the bake plants them, but are not the same trees; reeds, lily pads and shore
  rocks come only with a bake.
- The water is a flat stand-in until a bake shapes it to the new shore.
- Mines, starts and dam channels are not moved with the ground (see Problems).
- Baking needs the Godot editor's executable and, for the minimap, a window.
