"""Exports the Forward Railhead's game files from Railhead.blend. Nothing is saved back to the .blend.

  blender Railhead.blend --background --python-exit-code 1 --python export_railhead.py

glTF Binary, +Y up, modifiers applied, animations as NLA tracks, no cameras or lights:
  railhead          -> assets/models/buildings/railhead.glb (Idle, Run, Build, Die)
  railhead_death_fx -> assets/models/effects/railhead_death_fx.glb (Death)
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
    bpy.ops.object.select_all(action="DESELECT")
    objects = list(bpy.data.collections[collection].all_objects)
    for ob in objects:
        ob.hide_set(False)
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    target = os.path.join(ASSETS, path)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=target,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_cameras=False,
        export_lights=False,
        export_extras=False,
        export_animations=True,
        export_animation_mode="NLA_TRACKS",
        export_force_sampling=True,
        export_optimize_animation_size=False,
    )
    print("EXPORTED", path, len(objects), "objects", os.path.getsize(target), "bytes")


# The painted material (docs/TEXTURING_PILOT.md) is baked in memory here; --no-bake exports the flat materials.
if "--no-bake" not in sys.argv:
    painterly_bake.bake_collection("railhead", "railhead", "cyborg")
export("railhead", os.path.join("buildings", "railhead.glb"))
if "--skip-death-fx" not in sys.argv:
    export("railhead_death_fx", os.path.join("effects", "railhead_death_fx.glb"))
