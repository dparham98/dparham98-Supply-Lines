"""Exports the Cyborg armored streamliner car from MaglevTrain.blend. Nothing is saved back to the .blend.

  blender Blender/Vehicles/Maglev/MaglevTrain.blend --background --python-exit-code 1 --python Blender/Vehicles/Maglev/build/export_cyborg_train.py

glTF Binary, +Y up, modifiers applied, no animation, no cameras or lights:
  maglev_train -> assets/models/units/maglev_train_cargo.glb (root train_cargo_root)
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

if "--no-bake" not in sys.argv:
    bpy.context.scene.frame_set(0)
    painterly_bake.bake_collection(
        "maglev_train",
        "maglev_train",
        "cyborg",
        resolution=512,
        ao_distance=0.7,
        bevel_radius=0.04,
        tile_meters=0.9,
        albedo_gain=0.9,
    )

bpy.ops.object.select_all(action="DESELECT")
objects = list(bpy.data.collections["maglev_train"].all_objects)
for ob in objects:
    ob.hide_set(False)
    ob.select_set(True)
bpy.context.view_layer.objects.active = objects[0]
target = os.path.join(ASSETS, "units", "maglev_train_cargo.glb")
bpy.ops.export_scene.gltf(
    filepath=target,
    export_format="GLB",
    use_selection=True,
    export_yup=True,
    export_apply=True,
    export_cameras=False,
    export_lights=False,
    export_extras=False,
    export_animations=False,
)
print("EXPORTED", target, len(objects), "objects", os.path.getsize(target), "bytes")
