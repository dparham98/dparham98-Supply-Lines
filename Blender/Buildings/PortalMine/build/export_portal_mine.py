"""Exports the Portal Mine's game file from PortalMine.blend, as build_portal_mine.py does at its end, without
rebuilding the model. Nothing is saved back to the .blend.

  blender PortalMine.blend --background --python export_portal_mine.py

glTF Binary, +Y up, modifiers applied, animations as NLA tracks with constant channels kept, no cameras or lights.
"""
import bpy, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "assets", "models"))
LIB = os.path.normpath(os.path.join(HERE, "..", "..", "..", "lib"))
if LIB not in sys.path:
    sys.path.insert(0, LIB)
import painterly_bake

for child in bpy.context.view_layer.layer_collection.children:
    child.exclude = False
bpy.context.view_layer.update()
bpy.context.scene.frame_set(0)
# The painted material (docs/TEXTURING_PILOT.md) is baked in memory here; --no-bake exports the flat materials.
if "--no-bake" not in sys.argv:
    painterly_bake.bake_collection("portal_mine", "portal_mine", "cyborg")
bpy.ops.object.select_all(action='DESELECT')
objects = list(bpy.data.collections["portal_mine"].all_objects)
for ob in objects:
    ob.hide_set(False)
    ob.select_set(True)
bpy.context.view_layer.objects.active = objects[0]
target = os.path.join(ASSETS, "buildings", "portal_mine.glb")
bpy.ops.export_scene.gltf(filepath=target, export_format='GLB', use_selection=True, export_yup=True,
                          export_apply=True, export_cameras=False, export_lights=False, export_extras=False,
                          export_animations=True, export_animation_mode='NLA_TRACKS',
                          export_force_sampling=True, export_optimize_animation_size=False,
                          export_optimize_animation_keep_anim_object=True)
print("EXPORTED", target, len(objects), "objects", os.path.getsize(target), "bytes")
