# Camera rig

Open scenes/camera/rts_camera.tscn and select CameraRig, the root node. All tuning controls are here. In the world scene, selecting the CameraRig instance lets you override settings for that map.

The hierarchy is CameraRig (ground focus) > YawPivot (rotation) > PitchPivot (tilt) > Camera (orthographic projection). Keep the rig parent untransformed. Change exported settings instead of manually moving its child camera.

| Control | Action |
| --- | --- |
| Arrow keys / screen edges | Pan relative to the camera |
| Shift | Faster pan |
| Middle mouse drag | Grab the ground |
| Mouse wheel / Page Up, Page Down | Smooth zoom toward cursor |
| Space | Focus your headquarters, centred above the HUD |
| Home | Frame selected player units |
| O | Fit whole map / return to previous view |
| F5 to F8 | Jump to camera location 1 to 4, smoothly |
| Ctrl + F5 to F8 | Save the view as camera location 1 to 4 |

Every key in the table but Shift and the mouse can be rebound on the Hotkeys screen's Camera list, with a second key each (docs/CUSTOM_HOTKEYS.md). Camera locations are StarCraft II's: Ctrl with a location's key saves the view (its focus, zoom, yaw and pitch) in `locations`, and the key alone goes back to it; one not yet saved leaves the view and says how to save it on the message bar. The saved locations last for the match. `location_used` tells the HUD.

The Gameplay preferences (docs/SETTINGS.md, Gameplay) set the rig on a map loaded from the menu, and at once while it runs: scroll speed (50–200% of the map's Pan Speed, kept as `saved_pan_speed` meta), edge scrolling on or off, Confine Cursor, and whether the wheel zooms toward the cursor or the middle of the view.

Starting View chooses HQ, authored ground position, or whole map. HQ is the player's own headquarters (`game.depot`, else the first of the player's in the headquarters group), centred in the part of the window the HUD leaves uncovered (`uncovered_offset`); the start view is centred again as the HUD reports its height, until it is moved. Default Zoom sets runtime scale; Editor Preview > Preview Zoom controls the saved/editor preview independently. Pitch and Yaw apply to both. There is no rotate key: Q and E belong to command cards. The rig keeps its yaw for Starting View and overview. Movement and Zoom And Orbit control speed, smoothing, zoom limits and optional edge pan. Actions can be remapped under Project Settings > Input Map (camera_*); A and right click retain unit commands.

Map Bounds is an X/Z rectangle. Constrain View To Map clamps the visible ground footprint, including rotation and aspect ratio. When the view is larger than the map, that axis centers. This also limits cursor anchoring near boundaries. Screen Bottom Inset is the height in pixels of HUD covering the bottom of the window; the clamp keeps only the uncovered part inside the map, so the southern edge scrolls up to the top of the panel instead of stopping behind it. The skirmish HUD sets it to its bottom panel's height each frame, and the overview fits the map above the panel. Screen Left, Top and Right Inset do the same for the other sides: the map editor sets all four from the part of its window between its docks, menus and status bar (docs/MAP_EDITOR.md), so every edge comes up to the panel beside it, the overview fits the map between them, and a change to the panels fits the overview again. Overview fits the whole map at any window aspect ratio and can exceed the ordinary manual zoom limit. Edge or keyboard navigation leaves overview and smoothly returns to the default navigation zoom so the map can move. O restores the view saved before entering it; navigating away from overview starts a new view.

UI blocks wheel/drag starts, but not edge panning: the strip at the window's edge pans over the HUD exactly as it does over the world. An owned drag releases even over UI, and losing window focus cancels it. Keyboard movement remains available while the pointer is over the legend.

Ground targeting assumes a flat Y=0 map. Elevated terrain, collision-aware camera movement and perspective projection are not supported. The rig is orthographic; see the official [Camera3D reference](https://docs.godotengine.org/en/4.3/classes/class_camera3d.html).

tests/camera_test.gd covers zoom anchoring and limits, rotated bounds, pan frame-rate consistency, rotation release, drag release/focus loss, aspect-ratio fitting, overview restoration, HQ and selection framing, camera locations (Ctrl+F5 saves, F5 comes back, an empty F6 leaves the view) and Page Up and Page Down zoom. Full map rendering and selection/navigation are checked by terrain_test.gd. tests/camera_side_inset_test.gd checks the four insets: each edge reaches its panel, `uncovered_offset` centres a point between them, and the overview shows the whole map between them. These are automated checks, not a manual usability certification.

Edge panning works as in most RTS games. It starts only when the cursor reaches the Edge Margin strip (3 px) at the window's edge, and the sides touched set the direction, so eight directions in all. Confine Cursor holds the cursor inside the window while it has focus, so it stops at the edge, in windowed play as well as fullscreen; Alt-Tab and the pause menu release it, and F11 or Alt+Enter switches fullscreen (docs/WINDOW_CONTROLS.md). Test scripts add scenes without making them the current scene, so they never capture the cursor. Reaching an edge otherwise acts like holding its arrow key, including identical speed, acceleration, stopping response, Shift boost and normalized diagonal movement. Both use Pan Speed and Pan Response; there are no separate edge speed or braking settings. Keyboard takes precedence over edges. tests/edge_pan_test.gd compares edge and arrow movement, including release and Shift at a rotated view.
