# Supply Lines — start here

The game opens on a StarCraft-style front screen (press **F5**) whose tiles lead to VS AI, the ranked ladder, custom games, replays and the options. VS AI plays Two Lakes, the six-start map, against one AI, with no opponent, or two AIs to spectate, with each side's faction. The ladder queue shows your faction's unit (the Ubermech or the Round Table Marine) on your side and can be tried now, though no ladder server exists yet. Custom games host a lobby against the computer ([docs/MAIN_MENU.md](docs/MAIN_MENU.md)). The menu plays a looping clip behind it, a placeholder for the final animation, and four skins for its own look (not the HUD's) can be compared in `scenes/ui/menu_skin_gallery.tscn` ([docs/MENU_SKINS.md](docs/MENU_SKINS.md)). The match loads behind a loading screen that warms it up, so play starts smoothly ([docs/LOADING_SCREEN.md](docs/LOADING_SCREEN.md)), and the menu's Shadows setting is kept between runs ([docs/SETTINGS.md](docs/SETTINGS.md)). The game is one 16:9 picture in any window, so the HUD is the same share of the screen for every player ([docs/HUD_SCALING.md](docs/HUD_SCALING.md)). Its bottom console has five bays: the minimap, the selection, a bay kept free for later, the portrait and a 4 × 4 command grid that also holds the Build page ([docs/HUD_CONSOLE.md](docs/HUD_CONSOLE.md)). Pills at the top left show your Keeps and Depots, badges over units show Stimulus, Slow and the like, and a selected group sums up its units, casts and wounded ([docs/HUD_READOUTS.md](docs/HUD_READOUTS.md)). The side plaque at the top right shows your upgrade levels (and the Cyborgs' net energy), hub pills warn of coal, the queue says how its head job goes and the portrait counts the group ([docs/HUD_EXTRAS.md](docs/HUD_EXTRAS.md)). A narrator in your faction's voice warns of attacks you can't see, full storage, a Generator out of fuel, too little housing and finished upgrades ([docs/NARRATOR.md](docs/NARRATOR.md)). A Cyborg player hears the Cyborgs' playlist of three tracks ([docs/MUSIC.md](docs/MUSIC.md)), and the main and pause menus set the Master, Music and Voice volumes ([docs/SETTINGS.md](docs/SETTINGS.md)) and rebind the hotkeys in StarCraft II-style profiles, camera keys and camera locations included ([docs/CUSTOM_HOTKEYS.md](docs/CUSTOM_HOTKEYS.md)), and set gameplay preferences such as scroll speed and health bars, all saved for next time ([docs/SETTINGS.md](docs/SETTINGS.md)). Each match from the menu is recorded, and the Replays screen plays it back in a StarCraft II-like replay viewer with observer panels and each side's vision ([docs/REPLAYS.md](docs/REPLAYS.md)). When a match ends, a VICTORY or DEFEAT banner leads to a StarCraft-style score screen with both sides' units, buildings, resources and graphs ([docs/END_SCREEN.md](docs/END_SCREEN.md)). Esc in a match opens the pause menu. See [docs/TWO_LAKES_MAP.md](docs/TWO_LAKES_MAP.md). The balanced two-player map with coal, **scenes/maps/balanced_skirmish.tscn**, is still playable with **F6** on its scene ([layout and coal rules](docs/BALANCED_MAP.md)).

Latest engineering batch: [wood harvesting, capturable iron mines and local building repair](docs/ENGINEERING_BATCH.md). Open **scenes/maps/engineering_exercise.tscn** and press **F6** for a damaged-building test.

Latest building/production batch: [Barracks, Tank Factory, original Depot cost and free construction infantry](docs/PRODUCTION_BATCH.md); production queues of five and the energy power setting are in [docs/PRODUCTION_POWER.md](docs/PRODUCTION_POWER.md); a queued job is paid for when it starts, and the panel shows the queue as pictures you can click to take a job out ([docs/PRODUCTION_QUEUE.md](docs/PRODUCTION_QUEUE.md)); rally points in [docs/RALLY_POINTS.md](docs/RALLY_POINTS.md).

Implementation priority: [explicit original design backlog](docs/EXPLICIT_DESIGN_BACKLOG.md). This separates confirmed requirements from tentative abilities and prototype decisions.

The bottom selection HUD, minimap and infantry Build menu are described in [BOTTOM_HUD.md](docs/BOTTOM_HUD.md).

For Milestone 3 power and cargo deliveries, open **scenes/maps/supply_routes.tscn** and press **F6**. See [supply exercise and editable rules](docs/MILESTONE_3.md). F5 retains the original skirmish.

**Authoritative source:** GitHub repository dparham98/dparham98-Supply-Lines. **Primary local Windows checkout:** C:\Dev\Supply-Lines for Godot editor, rendering and gameplay acceptance. Cloud development uses fresh clones, feature branches and pull requests; the OneDrive project is an older preserved copy. CI/headless tests do not replace human visual/input verification.

Start a match from the main menu (**F5**), or press **F6** on **scenes/maps/lakes_skirmish.tscn** to play Two Lakes as saved ([layout](docs/TWO_LAKES_MAP.md)): build up against an enemy player on the East start ([docs/ENEMY_AI.md](docs/ENEMY_AI.md)) under fog of war ([docs/FOG_OF_WAR.md](docs/FOG_OF_WAR.md)), and beat it. The original First Contact map, **scenes/maps/resource_skirmish.tscn**, is still playable with **F6**. [Play instructions and edit guide](docs/FIRST_CONTACT.md).

The map editor changes Two Lakes, in a layout after StarCraft II's terrain editor: brush its tiles and textures over the ground as the game draws it, mirror strokes to the other side, cut mine sites and set their mines' iron, draw dam channels, keep versions to come back to, then save, bake and test it. Open it from the main menu's **Map editor** tile in a run from the Godot editor, or press **F6** on **scenes/editor/map_editor.tscn** ([docs/MAP_EDITOR.md](docs/MAP_EDITOR.md)).

Open **scenes/maps/supply_lines_world.tscn** for the preserved terrain/legacy combat review. Terrain, trees, mountains, ore, lighting and actor models are saved scenes and are visible without running the game. If the 3D view is too close, select Terrain and press F to frame it, or use the CameraRig camera preview for the saved central-lake view.

## Where to edit

| I want to… | Open this scene |
| --- | --- |
| Arrange the map, units and buildings | scenes/maps/supply_lines_world.tscn |
| Change terrain materials or prop assets | scenes/maps/terrain.tscn |
| Change the tree, mountain or ore model | scenes/terrain/tree.tscn, mountain.tscn, ore_deposit.tscn |
| Replace the infantry appearance | scenes/units/infantry.tscn |
| Replace enemy appearance | scenes/units/enemy.tscn |
| Replace HQ appearance | scenes/buildings/headquarters.tscn |
| Adjust sun and ambient lighting | scenes/maps/lighting.tscn |
| Adjust the RTS camera | scenes/camera/rts_camera.tscn |
| Edit the terrain legend and help | scenes/ui/terrain_hud.tscn |

## Main scene layout

```
SupplyLinesWorld
  Terrain
    Ground                 surface, terrain rules and ground collision
    Landmarks              saved scenery; open the scene to inspect batches
      Forests
      Mountains
      OreDeposits
  Lighting                 Sun and AmbientSky
  CameraRig                RTS camera
  Entities
    Buildings              Headquarters instance
    Units                  Infantry and Enemy instances
  Interface                terrain legend and readout
```

Godot shows reusable instances as collapsed branches. Use the scene icon beside an instance to open its original scene, or double-click the scene file. Usually edit the original actor/terrain scene rather than enabling Editable Children everywhere.

## Plug in a unit or building model

1. Put a GLB/model and its textures in assets/models/units or assets/models/buildings. Create a small wrapper scene around it if its size/pivot needs adjustment.
2. Open the infantry/enemy/headquarters scene. Select **Visuals**.
3. Drag the model scene onto **Model Scene** in the Inspector. It previews in the editor. **Refresh model preview** reloads the slot.
4. Adjust the Visuals position/scale/rotation to fit the gameplay size. Keep the actor root at ground level; imported models should have a feet/base pivot, +Y up, -Z forward, and meter units. Do not scale the actor root to resize a model.
5. Save. All instances inherit this appearance. Gameplay stats remain on the actor root, independent from its model. The HQ's Grid Size is the reserved footprint; it does not automatically resize from imported geometry.

The present cubes are explicitly named placeholders. This setup does not import the Blender infantry automatically or add an animation controller; those can be connected to Visuals later. Author actor positions by moving instances in the world. At runtime invalid land/building positions move to nearby valid terrain. Nested organizational parent nodes should stay at identity transforms; the current movement controller assumes an untransformed Units/Buildings container.

## Plug in terrain props

1. Open terrain.tscn and select its root **Terrain**.
2. Assign **Tree Scene**, **Mountain Scene**, or **Ore Scene**. Defaults are the small reusable scenes in scenes/terrain.
3. Click **Rebuild terrain scenery**, then save the scene to keep changed slot assignments. The saved terrain_landmarks.tscn is regenerated and previews immediately in the edited terrain instance. Reopen another map tab if it still shows an old cached preview.
4. Treat terrain_landmarks.tscn as generated scenery: manually changing individual batches there will be replaced by the next rebuild. Edit the source prop scenes or asset slots instead.

The baker uses static MeshInstance3D parts from the assigned scene and preserves their local transforms/materials. It batches them for efficiency; animation, skinning, physics bodies, scripts and lights inside a prop scene are not baked. Use normalized, ground-pivot prop scenes; the default tree is about 3.5 units tall, mountain 5, and ore rock 1.2. Large/animated landmark buildings should be placed as ordinary scene instances instead. Changing prop appearance does not change the map's terrain categories or navigation.

## Folder guide

- scenes: things you can open and arrange in Godot.
- assets/models: imported art, arranged by units/buildings/terrain.
- assets/materials, assets/meshes, assets/shaders: reusable rendering resources.
- assets/maps: preserved source_map.png, generated surface/category data and old tile-library reference.
- scripts: gameplay, camera, UI, reusable model-slot component and terrain editor tools.
- tests: terrain/navigation and saved-scene/asset-slot regression checks.
- docs: implementation and maintenance notes.

Camera.tscn at the root is a small compatibility entry that instances the main world; the project starts on the main menu, scenes/ui/main_menu.tscn. SelectionManager is one autoload, and MatchSetup holds the match the menu chose, with no duplicate scene copy. Unit selection supports point/box selection and a team-colour marker under each selected unit (docs/TEAM_MARKERS.md). Clicking an enemy unit shows its stats; double-click selects your buildings of one type together (docs/SELECTION_INSPECT.md). Camera controls: arrows/edges pan, Shift faster, middle-drag grab terrain, wheel or Page Up/Page Down zoom toward cursor, Space HQ, Home selected units, O overview/return, F5–F8 camera locations (Ctrl with the key saves one). Select the CameraRig root to tune the Inspector settings. See docs/CAMERA_RIG.md. Godot editor F means frame selection. In game, command card buttons have letter hotkeys (docs/HUD_HOTKEYS.md), and F10 opens the development-only playtest panel (docs/PLAYTEST_TOOLS.md). The Tank Factory's Derailer (formerly the Motorcycle) spikes a piece of rail so the next train onto it derails (docs/DERAILER.md). While laying rail or placing a building, a guide in the bottom panel shows the steps or the placement colours (docs/PLACEMENT_GUIDE.md). Your Depots always show their stock above them (docs/DEPOT_STOCK_PLATE.md).

The rebuild and refresh controls use Godot's supported [Inspector tool buttons](https://docs.godotengine.org/en/4.6/tutorials/scripting/gdscript/gdscript_exports.html#export-tool-button).

Combat values, moving fire and splash: [combat batch](docs/COMBAT_BATCH.md).
How units answer a hit: an idle unit fights back at what it sees and runs from what it can't, and idle allies join in ([aggro](docs/AGGRO.md)).
Big-battle performance, what was measured and what is still to do: [performance](docs/PERFORMANCE.md).

Tank: the [Bastion](docs/BASTION_TANK.md), with a 10–30 m main gun and a roof gun for anything within 10 m.
Scout/Tank/Drone terrain abilities and editor exercise: [terrain abilities](docs/TERRAIN_ABILITIES.md).

Sculpted mountains: [mountains](docs/MOUNTAINS.md).
Grass, desert, water and forest tiles: [ground tiles](docs/GROUND_TILES.md).
Depot rails and explicit train supply routes: [rail batch and editor exercise](docs/RAIL_BATCH.md).

Research: the [Temple of Science](docs/TEMPLE_OF_SCIENCE.md) researches Mining Trains, which lets your maglev trains dig iron at a mine joined by track and bring it to a Depot. Try it on **scenes/maps/temple_exercise.tscn**. A Depot researches [Expanded Storage](docs/DEPOT_STORAGE.md) for itself: 1,000 more storage at that Depot only.

Orders: Move onto a unit, or right-click one of your own, and the selected units [follow](docs/FOLLOW.md) it until given another order.

Latest economy plan and proposed balance: [economy plan](docs/ECONOMY_PLAN.md). [Depot production correction](docs/DEPOT_PRODUCTION_CORRECTION.md).

Bounded storage, coal transport and the capacity test scene: [storage foundation](docs/STORAGE_BATCH.md).

Shared buildable iron mines and every-tile forestry: [harvesting batch](docs/HARVESTING_BATCH.md). Iron Mines are now part of the map and cannot be built or destroyed: [permanent Iron Mines](docs/PERMANENT_IRON_MINES.md).

Mobile supply deployment, Infantry delivery and physical material piles: [guide and exercise](docs/MOBILE_SUPPLY.md).

Wood/coal-powered generators: [rules and editor exercise](docs/GENERATOR_BATCH.md).

Coal deposits, the balanced map and per-map terrain data: [balanced map](docs/BALANCED_MAP.md).

Warnings that fade, rendered HUD pictures, plans that need sight and the Deforester: [HUD polish](docs/HUD_POLISH.md), [HUD renders](docs/HUD_RENDERS.md).
