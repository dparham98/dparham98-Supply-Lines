"""Exports the Depot's and the Depot Truck's game files with the meshes of Depot.blend. Nothing is saved back.

  blender Depot.blend --background --python-exit-code 1 --python build/export_depot.py -- depot --to-assets
  blender Depot.blend --background --python-exit-code 1 --python build/export_depot.py -- depot_truck --to-assets

Without --to-assets the files go to Blender/Buildings/Depot/export/ for checking.

The two game files hold clips assembled from three working files (docs/DEPOT_MODEL.md), so they are not exported
whole. Each run reads the game file it replaces and keeps every node's resting transform and every clip it does
not remake, value for value (Blender/lib/rebake_glb.py); only the meshes and materials come from Depot.blend's
`depot_warehouse` collection, whose 64 parts carry the same names.

- `depot`: assets/models/buildings/depot.glb. The fold-out, `deploy` (frames 1-240, 10 s), is taken from Depot.blend,
  where Gemini re-timed it for its parts; `tractor_exit` (from Depot_tractor_exit.blend) is kept.
- `depot_truck`: assets/models/units/depot_truck.glb, the folded truck. Its 37 parts are posed as the file rests
  before baking, and `assemble` (from Depot_truck_assemble.blend) is kept.

The parts are Gemini's photoreal Depot (build/photorealistic/, about 228,000 triangles). Before baking they are thinned
for the game camera (`reduce_for_game`): flat faces merged, then each part collapsed to a share of its triangles.
Pass --full-detail to skip it, --no-bake to export the flat materials.
"""
import math
import os
import sys
import tempfile

import bpy
from mathutils import Matrix, Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".."))
LIB = os.path.join(REPO, "Blender", "lib")
if LIB not in sys.path:
    sys.path.insert(0, LIB)
import painterly_bake
from rebake_glb import keep_nodes_and_clips, read_glb, write_glb

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
TARGET = next(a for a in ARGS if not a.startswith("--"))
GAME_FILES = {
    "depot": os.path.join(REPO, "assets", "models", "buildings", "depot.glb"),
    "depot_truck": os.path.join(REPO, "assets", "models", "units", "depot_truck.glb"),
}
# painterly_bake options per file, as docs/TEXTURING_PILOT.md baked them (without the albedo gains, which held the
# old near-black model's value).
BAKE = {
    "depot": {},
    "depot_truck": {"resolution": 512, "ao_distance": 0.7, "bevel_radius": 0.04, "tile_meters": 0.9},
}
SOURCE = GAME_FILES[TARGET]
OUT = SOURCE if "--to-assets" in ARGS else os.path.join(HERE, "..", "export", TARGET + ".glb")
COLLECTION = "depot_warehouse"
SHARE = 0.12
SMALL = 400
DEPLOY_FRAMES = (1, 240)
# glTF's +Y up to Blender's +Z up.
Y_UP = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def triangles(objects):
    graph = bpy.context.evaluated_depsgraph_get()
    total = 0
    for ob in objects:
        if ob.type == "MESH":
            mesh = ob.evaluated_get(graph).to_mesh()
            mesh.calc_loop_triangles()
            total += len(mesh.loop_triangles)
            ob.evaluated_get(graph).to_mesh_clear()
    return total


def reduce_for_game(objects):
    before = triangles(objects)
    for ob in objects:
        if ob.type != "MESH" or len(ob.data.polygons) * 2 < SMALL:
            continue
        if ob.data.users > 1:
            ob.data = ob.data.copy()
        dissolve = ob.modifiers.new("game_planar", "DECIMATE")
        dissolve.decimate_type = "DISSOLVE"
        dissolve.angle_limit = math.radians(2)
        dissolve.delimit = {"MATERIAL", "UV"}
        collapse = ob.modifiers.new("game_collapse", "DECIMATE")
        collapse.ratio = SHARE
        collapse.use_collapse_triangulate = True
        with bpy.context.temp_override(object=ob, active_object=ob):
            for name in (dissolve.name, collapse.name):
                bpy.ops.object.modifier_apply(modifier=name)
    print("REDUCED", TARGET, before, "->", triangles(objects), "triangles")


def rest_like(original, objects):
    """Poses the parts as the game file rests (each node's own transform), with their clips cleared."""
    nodes = original["nodes"]
    parent = {child: index for index, node in enumerate(nodes) for child in node.get("children", [])}

    def local(node):
        t = node.get("translation", (0.0, 0.0, 0.0))
        r = node.get("rotation", (0.0, 0.0, 0.0, 1.0))
        s = node.get("scale", (1.0, 1.0, 1.0))
        return (Matrix.Translation(Vector(t)) @ Quaternion((r[3], r[0], r[1], r[2])).to_matrix().to_4x4()
                @ Matrix.Diagonal((*s, 1.0)))

    def world(index):
        own = local(nodes[index])
        return world(parent[index]) @ own if index in parent else own

    def depth(index):
        return depth(parent[index]) + 1 if index in parent else 0

    for ob in objects:
        ob.animation_data_clear()
    for index in sorted(range(len(nodes)), key=depth):
        bpy.data.objects[nodes[index]["name"]].matrix_world = Y_UP @ world(index) @ Y_UP.inverted()
    bpy.context.view_layer.update()


original, original_bin = read_glb(SOURCE)
names = {node["name"] for node in original["nodes"]}
scene = bpy.context.scene
for child in bpy.context.view_layer.layer_collection.children:
    child.exclude = False
objects = [ob for ob in bpy.data.collections[COLLECTION].all_objects if ob.name in names]
missing = names - {ob.name for ob in objects}
if missing:
    raise RuntimeError(f"Depot.blend has no parts named {sorted(missing)}")
# The parts this file uses, in a collection of their own for the bake.
part_set = bpy.data.collections.new(TARGET + "_parts")
scene.collection.children.link(part_set)
for ob in objects:
    part_set.objects.link(ob)

remake_deploy = TARGET == "depot"
if remake_deploy:
    scene.frame_set(DEPLOY_FRAMES[1])  # the finished warehouse, as depot.glb rests
else:
    rest_like(original, objects)
if "--full-detail" not in ARGS:
    reduce_for_game(objects)
if "--no-bake" not in ARGS:
    painterly_bake.bake_collection(part_set.name, TARGET, "cyborg", **BAKE[TARGET])

bpy.ops.object.select_all(action="DESELECT")
for ob in objects:
    ob.hide_set(False)
    ob.select_set(True)
bpy.context.view_layer.objects.active = objects[0]
scene.frame_start, scene.frame_end = DEPLOY_FRAMES
meshes = os.path.join(tempfile.mkdtemp(), TARGET + ".glb")
bpy.ops.export_scene.gltf(filepath=meshes, export_format="GLB", use_selection=True, export_yup=True,
                          export_apply=True, export_cameras=False, export_lights=False, export_extras=False,
                          export_animations=remake_deploy, export_animation_mode="ACTIVE_ACTIONS",
                          export_frame_range=True, export_force_sampling=True,
                          export_optimize_animation_size=False)
baked, baked_bin = read_glb(meshes)
deploy = None
if remake_deploy:
    if len(baked.get("animations", [])) != 1:
        raise RuntimeError(f"Expected one fold-out clip from Depot.blend, got {len(baked.get('animations', []))}")
    deploy = dict(baked["animations"][0], name="deploy")
# The read file's own fold-out is left behind, so its samples are not carried along unused.
kept = dict(original, animations=[clip for clip in original.get("animations", []) if deploy is None or clip["name"] != "deploy"])
doc, binary = keep_nodes_and_clips(kept, original_bin, baked, baked_bin)
if deploy is not None:
    doc["animations"] = [deploy] + doc.get("animations", [])
os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
write_glb(OUT, doc, binary)
print("EXPORTED", OUT, len(objects), "objects", [clip["name"] for clip in doc.get("animations", [])],
      os.path.getsize(OUT), "bytes")
