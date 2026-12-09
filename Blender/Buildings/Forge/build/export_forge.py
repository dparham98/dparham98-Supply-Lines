"""Exports the Forge's game files from Forge.blend. Nothing is saved back to the .blend.

  blender Forge.blend --background --python export_forge.py

glTF Binary, +Y up, modifiers applied, animations as NLA tracks, no cameras or lights:
  forge          -> assets/models/buildings/forge.glb (Idle, Research, Build, Die)
  forge_death_fx -> assets/models/effects/forge_death_fx.glb (Death)
"""
import bpy
import os
import sys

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
    bpy.ops.export_scene.gltf(
        filepath=target,
        export_format='GLB',
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_cameras=False,
        export_lights=False,
        export_extras=False,
        export_animations=True,
        export_animation_mode='NLA_TRACKS',
        export_force_sampling=True,
        export_optimize_animation_size=False,
        export_materials='EXPORT',
        export_image_format='AUTO',
    )
    print("EXPORTED", path, len(objects), "objects", os.path.getsize(target), "bytes")


# The painted material (docs/TEXTURING_PILOT.md) is baked in memory here; --no-bake exports flat PBR.
if "--no-bake" not in sys.argv:
    fx_skip = {"brazier_fire", "chimney_glow", *(f"smoke_{i}" for i in range(1, 9))}
    painterly_bake.bake_collection(
        "forge",
        "forge",
        "knights",
        skip=fx_skip,
        preserve_materials={"team_color_glow"},
        tile_meters=1.4,
    )

export("forge", os.path.join("buildings", "forge.glb"))
if "--skip-death-fx" not in sys.argv:
    export("forge_death_fx", os.path.join("effects", "forge_death_fx.glb"))
