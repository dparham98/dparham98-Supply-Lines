"""Exports the Foundry's game files from Foundry.blend. Nothing is saved back to the .blend.

  blender Foundry.blend --background --python export_foundry.py

The model is Gemini's photoreal Foundry (build/photorealistic/, about 43,000 triangles). Before baking it is thinned
for the game camera (`reduce_for_game`): flat faces merged, then each part collapsed to a share of its triangles.
Pass --full-detail to skip it, --no-bake for flat PBR, --skip-death-fx to leave the death effect alone.

glTF Binary, +Y up, modifiers applied, animations as NLA tracks, no cameras or lights:
  foundry          -> assets/models/buildings/foundry.glb (Idle, Research, Build, Die)
  foundry_death_fx -> assets/models/effects/foundry_death_fx.glb (Death)
"""
import math
import os
import sys

import bpy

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


# Share of its triangles each architectural part keeps. The effect parts (molten metal, arcs, smoke) and parts under
# SMALL triangles keep all of theirs.
ARCHITECTURE = 0.3
SMALL = 400
FX_PARTS = {"crucible_melt", "arc_sparks_1", "arc_sparks_2", "arc_sparks_3", *(f"smoke_{i}" for i in range(1, 10))}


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


def reduce_for_game(collection, share):
    before = triangles(collection)
    for ob in bpy.data.collections[collection].all_objects:
        if ob.type != "MESH" or ob.name in FX_PARTS or len(ob.data.polygons) * 2 < SMALL:
            continue
        if ob.data.users > 1:
            ob.data = ob.data.copy()
        dissolve = ob.modifiers.new("game_planar", "DECIMATE")
        dissolve.decimate_type = "DISSOLVE"
        dissolve.angle_limit = math.radians(2)
        dissolve.delimit = {"MATERIAL", "UV"}
        collapse = ob.modifiers.new("game_collapse", "DECIMATE")
        collapse.ratio = share
        collapse.use_collapse_triangulate = True
        with bpy.context.temp_override(object=ob, active_object=ob):
            for name in (dissolve.name, collapse.name):
                bpy.ops.object.modifier_apply(modifier=name)
    print("REDUCED", collection, before, "->", triangles(collection), "triangles")


if "--full-detail" not in sys.argv:
    reduce_for_game("foundry", ARCHITECTURE)

# The painted material (docs/TEXTURING_PILOT.md) is baked in memory here; --no-bake exports flat PBR.
if "--no-bake" not in sys.argv:
    fx_skip = FX_PARTS | {"hall_fang"}
    painterly_bake.bake_collection(
        "foundry",
        "foundry",
        "cyborg",
        skip=fx_skip,
        tile_meters=1.4,
    )

# Gemini's molten metal and slag are procedural (noise through a colour ramp), which glTF cannot carry: they would
# export plain white. After the bake has painted them into the baked parts, the parts that keep them (the cauldron's
# melt, the death effect's drops and rubble) get the ramps' middle colours as flat values, the glow lowered so the game's bloom keeps it orange.
FLAT = {
    "Molten_Iron_Bath": {"Base Color": (0.9, 0.18, 0.01, 1.0), "Emission Color": (0.9, 0.18, 0.01, 1.0),
                         "Emission Strength": 1.6, "Roughness": 0.35},
    "Slag_Crust": {"Base Color": (0.05, 0.04, 0.035, 1.0), "Roughness": 0.85},
}
for name, values in FLAT.items():
    material = bpy.data.materials.get(name)
    if material is None or not material.use_nodes:
        continue
    bsdf = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    for socket, value in values.items():
        for link in list(bsdf.inputs[socket].links):
            material.node_tree.links.remove(link)
        bsdf.inputs[socket].default_value = value
    for link in list(bsdf.inputs["Normal"].links):
        material.node_tree.links.remove(link)

export("foundry", os.path.join("buildings", "foundry.glb"))
if "--skip-death-fx" not in sys.argv:
    export("foundry_death_fx", os.path.join("effects", "foundry_death_fx.glb"))
