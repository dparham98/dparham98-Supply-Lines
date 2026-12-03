"""Exports the Drone from Drone.blend. Nothing is saved back to the .blend.

  blender Drone.blend --background --python export_drone.py

glTF Binary, +Y up, modifiers applied, the per-object NLA tracks Rest, Run and Die merged into one clip each,
no cameras or lights: collection drone -> assets/models/units/drone.glb. The crash (collection drone_death_fx,
assets/models/effects/drone_death_fx.glb) is not exported here.
"""
import bpy, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "assets", "models"))
LIB = os.path.normpath(os.path.join(HERE, "..", "..", "..", "lib"))
if LIB not in sys.path:
    sys.path.insert(0, LIB)
import painterly_bake

for child in bpy.context.view_layer.layer_collection.children:
    child.exclude = child.name != "drone"
bpy.context.view_layer.update()
bpy.context.scene.frame_set(0)
# The painted material (docs/TEXTURING_PILOT.md) is baked in memory here; --no-bake exports the flat materials.
# A vehicle is small on screen, so its maps are 512 px and its brushwork finer than a building's.
# "Oxide red" stays its own material: the game repaints it in the team colour (drone_model.tscn, team_materials).
if "--no-bake" not in sys.argv:
    painterly_bake.bake_collection("drone", "drone", "cyborg", preserve_materials={"Oxide red"},
                                   resolution=512, ao_distance=0.7, bevel_radius=0.04, tile_meters=0.9)
bpy.ops.object.select_all(action='DESELECT')
objects = list(bpy.data.collections["drone"].all_objects)
for ob in objects:
    ob.hide_set(False)
    ob.select_set(True)
bpy.context.view_layer.objects.active = objects[0]
target = os.path.join(ASSETS, "units", "drone.glb")
bpy.ops.export_scene.gltf(filepath=target, export_format='GLB', use_selection=True, export_yup=True,
                          export_apply=True, export_cameras=False, export_lights=False, export_extras=False,
                          export_animations=True, export_animation_mode='NLA_TRACKS',
                          export_force_sampling=True, export_optimize_animation_size=False)
print("EXPORTED", target, len(objects), "objects", os.path.getsize(target), "bytes")
