"""Exports the Hydro Dam's game files from HydroDam.blend. Nothing is saved back to the .blend.

  blender Blender/Buildings/HydroDam/HydroDam.blend --background --python-exit-code 1 --python Blender/Buildings/HydroDam/build/export_hydro_dam.py

Before baking, the Yangtze dam's dense meshes (about 200,000 triangles) are thinned for the game camera to about
35,000 (`reduce_for_game`): flat faces merged, then collapsed to a share per part. Pass --full-detail to skip it.

glTF Binary, +Y up, modifiers applied, animations as NLA tracks, no cameras or lights:
  hydro_dam          -> assets/models/buildings/hydro_dam.glb (Idle, Run, Build, Die)
  hydro_dam_death_fx -> assets/models/effects/hydro_dam_death_fx.glb (Death)
"""
import bpy
import math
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

# Share of its triangles each part keeps (`reduce_for_game`). Parts not named keep ARCHITECTURE; the small moving parts
# keep all of theirs.
ARCHITECTURE = 0.2
KEEP = {"gate_1", "gate_2", "gate_3", "dam_fang", "turbine_rotor"}
SHARES = {
    **{name: 0.10 for name in ("water_chute_1", "water_chute_2", "water_chute_3", "water_tailrace", "water_reservoir")},
    **{f"spray_{i}": 0.08 for i in range(1, 7)},
}


def triangles(collection):
    graph = bpy.context.evaluated_depsgraph_get()
    total = 0
    for ob in bpy.data.collections[collection].all_objects:
        if ob.type != "MESH":
            continue
        mesh = ob.evaluated_get(graph).to_mesh()
        mesh.calc_loop_triangles()
        total += len(mesh.loop_triangles)
        ob.evaluated_get(graph).to_mesh_clear()
    return total


def reduce_for_game(collection):
    before = triangles(collection)
    for ob in bpy.data.collections[collection].all_objects:
        if ob.type != "MESH" or ob.name in KEEP:
            continue
        if ob.data.users > 1:
            ob.data = ob.data.copy()
        if ob.name not in SHARES:
            planar = ob.modifiers.new("game_planar", "DECIMATE")
            planar.decimate_type = "DISSOLVE"
            planar.angle_limit = math.radians(2)
            planar.delimit = {"MATERIAL", "UV"}
        collapse = ob.modifiers.new("game_collapse", "DECIMATE")
        collapse.ratio = SHARES.get(ob.name, ARCHITECTURE)
        collapse.use_collapse_triangulate = True
        with bpy.context.temp_override(object=ob, active_object=ob):
            for name in ("game_planar", "game_collapse"):
                if name in ob.modifiers:
                    bpy.ops.object.modifier_apply(modifier=name)
    print("REDUCED", collection, before, "->", triangles(collection), "triangles")


if "--full-detail" not in sys.argv:
    reduce_for_game("hydro_dam")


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
