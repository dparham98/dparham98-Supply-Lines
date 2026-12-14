"""Exports the Academy's game files from Chapterhouse.blend. Nothing is saved back to Chapterhouse.blend.

  blender Chapterhouse.blend --background --python-exit-code 1 --python build/export_chapterhouse.py -- --to-assets

Without --to-assets the files go to Blender/Buildings/Chapterhouse/export/ for checking.

The model is Gemini's Art Deco Academy (build/photorealistic/, about 76,000 triangles). Before baking it is thinned
for the game camera (`reduce_for_game`): flat faces merged, then each part collapsed to a share of its triangles. The
death effect is thinned the same way. Pass --full-detail to skip it. The amber light flutes are the owner's colour:
their material is exported as team_color_glow, which scripts/components/team_paint.gd paints as a glow in the side's
colour.

glTF Binary, +Y up, modifiers applied, animations as NLA tracks, no cameras or lights:
  chapterhouse          -> buildings/chapterhouse.glb (Idle, Build, Print, Die; production_rig.gd)
  chapterhouse_death_fx -> effects/chapterhouse_death_fx.glb (Death)
The front gate faces -Y in Blender, which becomes +Z in Godot toward the default camera.
"""
import math
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if "--to-assets" in ARGS:
    OUT = os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "assets", "models"))
    MODEL_OUT = os.path.join(OUT, "buildings", "chapterhouse.glb")
    FX_OUT = os.path.join(OUT, "effects", "chapterhouse_death_fx.glb")
else:
    OUT = os.path.normpath(os.path.join(HERE, "..", "export"))
    MODEL_OUT = os.path.join(OUT, "chapterhouse.glb")
    FX_OUT = os.path.join(OUT, "chapterhouse_death_fx.glb")
LIB = os.path.normpath(os.path.join(HERE, "..", "..", "..", "lib"))
if LIB not in sys.path:
    sys.path.insert(0, LIB)
import painterly_bake

for child in bpy.context.view_layer.layer_collection.children:
    child.exclude = False
for ob in bpy.data.objects:
    if ob.animation_data:
        for track in ob.animation_data.nla_tracks:
            track.mute = False
bpy.context.view_layer.update()
bpy.context.scene.frame_set(0)

TEAM_MATERIAL = "Amber_Light_Flute"
# Share of its triangles each part keeps. The doors, and parts under SMALL triangles (embers, rubble chips, which
# collapse into invalid meshes), keep all of theirs.
ARCHITECTURE = 0.22
FX_SHARE = 0.35
SMALL = 400
KEEP_WHOLE = {"portal_door_L", "portal_door_R"}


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


def reduce_for_game(collection, share, planar):
    before = triangles(collection)
    for ob in bpy.data.collections[collection].all_objects:
        if ob.type != "MESH" or ob.name in KEEP_WHOLE or len(ob.data.polygons) * 2 < SMALL:
            continue
        if ob.data.users > 1:
            ob.data = ob.data.copy()
        names = []
        if planar:
            dissolve = ob.modifiers.new("game_planar", "DECIMATE")
            dissolve.decimate_type = "DISSOLVE"
            dissolve.angle_limit = math.radians(2)
            dissolve.delimit = {"MATERIAL", "UV"}
            names.append(dissolve.name)
        collapse = ob.modifiers.new("game_collapse", "DECIMATE")
        collapse.ratio = share
        collapse.use_collapse_triangulate = True
        names.append(collapse.name)
        with bpy.context.temp_override(object=ob, active_object=ob):
            for name in names:
                bpy.ops.object.modifier_apply(modifier=name)
    print("REDUCED", collection, before, "->", triangles(collection), "triangles")


def export(collection, target):
    bpy.ops.object.select_all(action="DESELECT")
    objects = list(bpy.data.collections[collection].all_objects)
    for ob in objects:
        ob.hide_set(False)
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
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
        export_optimize_animation_keep_anim_object=True,
    )
    print("EXPORTED", target, len(objects), "objects", os.path.getsize(target), "bytes")


team = bpy.data.materials.get(TEAM_MATERIAL)
if team is None:
    raise RuntimeError(f"Missing material '{TEAM_MATERIAL}' in Chapterhouse.blend")
team.name = "team_color_glow"

if "--full-detail" not in ARGS:
    reduce_for_game("chapterhouse", ARCHITECTURE, planar=True)
    reduce_for_game("chapterhouse_death_fx", FX_SHARE, planar=False)

if "--no-bake" not in ARGS:
    painterly_bake.bake_collection("chapterhouse", "chapterhouse", "knights")

export("chapterhouse", MODEL_OUT)
export("chapterhouse_death_fx", FX_OUT)
