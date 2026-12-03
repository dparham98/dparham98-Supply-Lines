# Ground marks

On a map whose ground is a Terrain3D node (Two Lakes, [TERRAIN3D.md](TERRAIN3D.md)), play leaves marks on the ground:

- **Scorch** where a tank shell, a grenade round, a rail spike or a land mine bursts: a charred middle with singed ground round it.
- **Wear** where units travel. A vehicle (an armoured unit or a truck) wears two lines, one under each tread; a walker wears a faint single line. One pass only dulls the grass. A route used again and again wears to bare earth.
- **Packed earth** under each building and about 2 m out from its walls.

They last for the match. They are drawing only: nothing in the game reads them, and they change no cell.

## Only what the player sees

A mark is made only if the fog of war's viewer can see the place at that moment. A battle or a march out of sight leaves nothing, so the ground never gives away what the other side did in the fog. The cost is that ground the player scouts later is clean even if a fight happened there.

## How it is built

`GroundMarks` is a node in the saved terrain scene (`scenes/maps/lakes_terrain.tscn`), with `scripts/terrain/ground_marks.gd`. It keeps one texture over the map, two pixels to the metre: red is scorch, green wear, blue packed earth. `assets/shaders/terrain3d_ground.gdshader` draws it on the level ground (not on the rock or the lakes' beds), breaking the edge of every mark with a little noise. Grass and forest floor wear to earth; ground that is bare already only darkens.

- Shots call it through the `ground_marks` group when they land (`scorch_radius` on `scripts/gameplay/projectile.gd`, set on the shell, grenade and spike scenes; `scripts/gameplay/land_mine.gd` for mines). On a map without the node the call reaches nothing.
- It looks at where the units and trucks are five times a second and wears the ground between each one's last place and its present one. Flyers wear nothing.
- It looks for new buildings once a second and packs the earth under the cells each one holds.

A map without a Terrain3D ground has no `GroundMarks` node and no marks.

## Settings

On the `GroundMarks` node: `tread_wear` and `foot_wear` (wear for each pass), `wear_limit`, `tread_offset`, `apron_margin`. On the projectile scenes: `scorch_radius` (0 leaves no mark). On the ground's material: `scorch_color` and `worn_color`.

## Checks

`tests/ground_marks_test.gd` (headless): packed earth under the Depot and not under the unseen enemy start, scorch in sight and none out of sight or in the air, a landing tank shell's mark, two tread lines under a tank, less wear from infantry, no tracks from a tank out of sight, and wear building to its limit.
