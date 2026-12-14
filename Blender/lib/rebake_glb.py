"""Bakes the painted material (docs/TEXTURING_PILOT.md) onto a game file that has no single working file to export
from: the Depot and its truck, whose clips were assembled from three .blend files. The .glb itself is read, baked
and written back. Only the meshes and materials come from Blender: every node's resting transform and every
clip is copied from the file that was read, value for value, because a clip read into Blender and written out
again comes back resampled, with extra channels and a different resting pose.

  blender --background --factory-startup --python Blender/lib/rebake_glb.py -- <file.glb> <prefix> <faction>
      [--no-bake] [--out <other.glb>] [name=value ...]

`name=value` pairs go to painterly_bake.bake_collection (resolution=512 tile_meters=0.9 ...). --no-bake only reads
and writes the file, to check that the round trip keeps it. Run it on the flat file from `main`: a file that is
already baked would be baked twice.

read_glb, write_glb and keep_nodes_and_clips can be imported (Blender/Buildings/Depot/build/export_depot.py).
"""
import bpy, json, os, struct, sys, tempfile
from mathutils import Quaternion, Vector

LIB = os.path.dirname(os.path.abspath(__file__))
if LIB not in sys.path:
    sys.path.insert(0, LIB)
import painterly_bake

def read_glb(path):
    data = open(path, "rb").read()
    json_len = struct.unpack("<I", data[12:16])[0]
    doc = json.loads(data[20:20 + json_len])
    start = 20 + json_len
    binary = b""
    if start < len(data):
        bin_len = struct.unpack("<I", data[start:start + 4])[0]
        binary = data[start + 8:start + 8 + bin_len]
    return doc, binary


def write_glb(path, doc, binary):
    text = json.dumps(doc, separators=(",", ":")).encode("utf-8")
    text += b" " * (-len(text) % 4)
    binary += bytes(1) * (-len(binary) % 4)
    with open(path, "wb") as out_file:
        out_file.write(struct.pack("<III", 0x46546C67, 2, 28 + len(text) + len(binary)))
        out_file.write(struct.pack("<II", len(text), 0x4E4F534A) + text)
        out_file.write(struct.pack("<II", len(binary), 0x004E4942) + binary)


def keep_nodes_and_clips(original, original_bin, baked, baked_bin):
    """Gives the baked file the read file's node transforms and clips, unchanged."""
    by_name = {node["name"]: index for index, node in enumerate(baked["nodes"])}
    for node in original["nodes"]:
        new = baked["nodes"][by_name[node["name"]]]
        for key in ("translation", "rotation", "scale", "matrix"):
            new.pop(key, None)
            if key in node:
                new[key] = node[key]
    binary = bytearray(baked_bin)
    views, accessors = {}, {}
    def accessor(index):
        if index not in accessors:
            entry = dict(original["accessors"][index])
            view_index = entry["bufferView"]
            if view_index not in views:
                view = dict(original["bufferViews"][view_index])
                begin = view.get("byteOffset", 0)
                binary.extend(bytes(1) * (-len(binary) % 4))
                view["byteOffset"] = len(binary)
                view["buffer"] = 0
                binary.extend(original_bin[begin:begin + view["byteLength"]])
                baked["bufferViews"].append(view)
                views[view_index] = len(baked["bufferViews"]) - 1
            entry["bufferView"] = views[view_index]
            baked["accessors"].append(entry)
            accessors[index] = len(baked["accessors"]) - 1
        return accessors[index]
    clips = []
    for clip in original.get("animations", []):
        samplers = [dict(sampler, input=accessor(sampler["input"]), output=accessor(sampler["output"]))
                    for sampler in clip["samplers"]]
        channels = []
        for channel in clip["channels"]:
            target = dict(channel["target"])
            target["node"] = by_name[original["nodes"][target["node"]]["name"]]
            channels.append(dict(channel, target=target))
        clips.append(dict(clip, samplers=samplers, channels=channels))
    if clips:
        baked["animations"] = clips
    binary.extend(bytes(1) * (-len(binary) % 4))
    baked["buffers"][0]["byteLength"] = len(binary)
    return baked, bytes(binary)


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    flags = {a for a in args if a.startswith("--")}
    out = args[args.index("--out") + 1] if "--out" in args else None
    plain = [a for a in args if not a.startswith("--") and a != out and "=" not in a]
    options = {}
    for pair in (a for a in args if "=" in a and not a.startswith("--") and a != out):
        key, value = pair.split("=", 1)
        options[key] = float(value) if "." in value else int(value)
    source, prefix, faction = plain
    target = out or source

    original, original_bin = read_glb(source)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=source, merge_vertices=True)
    scene = bpy.context.scene
    collection = bpy.data.collections.new("model")
    scene.collection.children.link(collection)
    for ob in list(scene.objects):
        for user in list(ob.users_collection):
            user.objects.unlink(ob)
        collection.objects.link(ob)
    # The parts are posed as the file rests (each node's own transform, turned from glTF's +Y up to Blender's +Z up),
    # not on any frame of a clip, and the clips Blender read are dropped: the read file's are used.
    for node in original["nodes"]:
        ob = scene.objects[node["name"]]
        ob.animation_data_clear()
        x, y, z = node.get("translation", (0.0, 0.0, 0.0))
        ob.location = Vector((x, -z, y))
        x, y, z, w = node.get("rotation", (0.0, 0.0, 0.0, 1.0))
        ob.rotation_mode = "QUATERNION"
        ob.rotation_quaternion = Quaternion((w, x, -z, y))
        x, y, z = node.get("scale", (1.0, 1.0, 1.0))
        ob.scale = Vector((x, z, y))
    bpy.context.view_layer.update()

    if "--no-bake" not in flags:
        painterly_bake.bake_collection(collection.name, prefix, faction, **options)

    bpy.ops.object.select_all(action='DESELECT')
    for ob in scene.objects:
        ob.hide_set(False)
        ob.select_set(True)
    meshes_only = os.path.join(tempfile.mkdtemp(), "meshes.glb")
    bpy.ops.export_scene.gltf(filepath=meshes_only, export_format='GLB', use_selection=True, export_yup=True,
                              export_apply=True, export_cameras=False, export_lights=False, export_extras=False,
                              export_animations=False)
    baked, baked_bin = read_glb(meshes_only)
    write_glb(target, *keep_nodes_and_clips(original, original_bin, baked, baked_bin))
    print("EXPORTED", target, len(scene.objects), "objects", os.path.getsize(target), "bytes")


if __name__ == "__main__":
    main()
