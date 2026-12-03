"""Exports the Barracks' game files from Barracks.blend. Nothing is saved back to the .blend.

  blender Barracks.blend --background --python export_barracks.py

glTF Binary, +Y up, modifiers applied, animations as NLA tracks, no cameras or lights. The bay door
faces -Y in Blender, which is +Z in Godot, toward the game's camera.
"""
import bpy, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "assets", "models"))
LIB = os.path.normpath(os.path.join(HERE, "..", "..", "..", "lib"))
if LIB not in sys.path:
    sys.path.insert(0, LIB)
import painterly_bake

lc = bpy.context.view_layer.layer_collection.children
for child in lc:
    child.exclude = False
bpy.context.view_layer.update()
bpy.context.scene.frame_set(0)


def export(collection, path, animations):
    bpy.ops.object.select_all(action='DESELECT')
    objects = list(bpy.data.collections[collection].all_objects)
    for ob in objects:
        ob.hide_set(False)
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    target = os.path.join(ASSETS, path)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=target, export_format='GLB', use_selection=True, export_yup=True,
                              export_apply=True, export_cameras=False, export_lights=False, export_extras=False,
                              export_animations=animations, export_animation_mode='NLA_TRACKS',
                              export_force_sampling=True, export_optimize_animation_size=False,
                              export_materials='EXPORT', export_image_format='AUTO')
    print("EXPORTED", path, len(objects), "objects", os.path.getsize(target), "bytes")


# The painted material (docs/TEXTURING_PILOT.md) is baked in memory here; --no-bake exports the flat materials.
# The wolf emblems (roof_fang, tank_fang) stay flat decals, and the figure on the print bed is not baked.
if "--no-bake" not in sys.argv:
    painterly_bake.bake_collection("barracks", "barracks", "cyborg", skip={"print_figure"}, tile_meters=1.6)
else:
    painterly_bake.offset_coplanar_faces(("roof_fang", "tank_fang"))

export("barracks", os.path.join("buildings", "barracks.glb"), True)
if "--skip-death-fx" not in sys.argv:
    export("barracks_death_fx", os.path.join("effects", "barracks_death_fx.glb"), True)
