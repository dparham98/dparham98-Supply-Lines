"""Exports the Forge's game files from Forge.blend. Nothing is saved back to the .blend.

  blender Forge.blend --background --python export_forge.py

glTF Binary, +Y up, modifiers applied, animations as NLA tracks, no cameras or lights:
  forge          -> assets/models/buildings/forge.glb (Idle, Research, Build, Die)
  forge_death_fx -> assets/models/effects/forge_death_fx.glb (Death)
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


def export(collection, path):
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
                              export_animations=True, export_animation_mode='NLA_TRACKS',
                              export_force_sampling=True, export_optimize_animation_size=False,
                              export_materials='EXPORT', export_image_format='AUTO')
    print("EXPORTED", path, len(objects), "objects", os.path.getsize(target), "bytes")


if "--no-bake" not in sys.argv:
    fx_skip = {"quench_steam", "anvil_sparks", "anvil_billet", "hearth_fire", *(f"smoke_{i}" for i in range(1, 9))}
    bake_objs = [
        ob for ob in bpy.data.collections["forge"].all_objects
        if ob.type == "MESH" and ob.name not in fx_skip
    ]
    painterly_bake.bake_model(
        bake_objs,
        "forge",
        faction="knights",
        resolution=1024,
        ao_distance=1.35,
        bevel_radius=0.09,
        tile_meters=1.4,
        exclude_ao_objects=fx_skip,
        samples=32,
    )

export("forge", os.path.join("buildings", "forge.glb"))
if "--skip-death-fx" not in sys.argv:
    export("forge_death_fx", os.path.join("effects", "forge_death_fx.glb"))
