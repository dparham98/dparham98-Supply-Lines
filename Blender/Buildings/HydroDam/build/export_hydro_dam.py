"""Exports the Hydro Dam's game files from HydroDam.blend. Nothing is saved back to the .blend.

  blender Blender/Buildings/HydroDam/HydroDam.blend --background --python-exit-code 1 --python Blender/Buildings/HydroDam/build/export_hydro_dam.py

glTF Binary, +Y up, modifiers applied, animations as NLA tracks, no cameras or lights:
  hydro_dam          -> assets/models/buildings/hydro_dam.glb (Idle, Run, Build, Die)
  hydro_dam_death_fx -> assets/models/effects/hydro_dam_death_fx.glb (Death)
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
        export_materials="EXPORT",
        export_image_format="AUTO",
    )
    print("EXPORTED", path, len(objects), "objects", os.path.getsize(target), "bytes")


if "--no-bake" not in sys.argv:
    fx_skip = {
        "dam_fang",
        "water_reservoir",
        "water_tailrace",
        "water_chute_1",
        "water_chute_2",
        "water_chute_3",
        *(f"spray_{i}" for i in range(1, 7)),
    }
    painterly_bake.bake_collection(
        "hydro_dam",
        "hydro_dam",
        "cyborg",
        skip=fx_skip,
        tile_meters=1.3,
    )

export("hydro_dam", os.path.join("buildings", "hydro_dam.glb"))
if "--skip-death-fx" not in sys.argv:
    export("hydro_dam_death_fx", os.path.join("effects", "hydro_dam_death_fx.glb"))
