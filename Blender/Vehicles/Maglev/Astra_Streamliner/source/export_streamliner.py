"""Export the editable train in the open Blender file. Run as a background script.

  blender Industrial_Streamliner.blend --background --python export_streamliner.py [-- --no-bake] [-- --to-assets]

Run that way it bakes the painted material (docs/TEXTURING_PILOT.md) in memory first; --no-bake exports the flat
materials, and --to-assets also copies the result to assets/models/units/maglev_train_cargo.glb. Nothing is saved
back to the .blend. Called from another script, export_train() does not bake unless asked.
"""
import bpy
import shutil
import sys
from pathlib import Path


def bake_painted(parts):
    """Bakes the parts about to be exported into one painted material. It changes their meshes, so it is only
    for a background run that is not saved."""
    lib = str(Path(__file__).resolve().parents[4] / "lib")
    if lib not in sys.path:
        sys.path.insert(0, lib)
    import painterly_bake
    group = bpy.data.collections.new("streamliner_bake")
    bpy.context.scene.collection.children.link(group)
    for part in parts:
        if part.type == 'MESH':
            group.objects.link(part)
    # A vehicle is small on screen, so its maps are 512 px and its brushwork finer than a building's.
    painterly_bake.bake_collection(group.name, "maglev_train", "cyborg", resolution=512, ao_distance=0.7,
                                   bevel_radius=0.04, tile_meters=0.9, albedo_gain=0.9)
    for part in list(group.objects):
        group.objects.unlink(part)
    bpy.data.collections.remove(group)


def batch_static_parts(root):
    """Evaluate fixed parts into one body mesh; keep articulated nodes and datums live.

    Joining temporary copies lets Blender combine identical material slots across
    pieces. The source keeps every editable panel, mask island and bevel modifier.
    """
    graph = bpy.context.evaluated_depsgraph_get()
    fixed = sorted((obj for obj in root.children if obj.type=='MESH' and
                    obj.name not in {'sled_cargo_rear','sled_cargo_front','cargo_car_indicator'}),
                   key=lambda obj: obj.name)
    copies = {}
    for obj in fixed:
        mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(graph),depsgraph=graph)
        duplicate = bpy.data.objects.new("Export " + obj.name,mesh)
        bpy.context.scene.collection.objects.link(duplicate)
        duplicate.parent = root
        duplicate.matrix_world = obj.matrix_world.copy()
        duplicate.select_set(True)
        copies[obj.name] = duplicate
    body = copies['cargo_body']
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.join()
    return body,set(fixed)


def export_train(destination, bake=False):
    root = bpy.data.objects["train_cargo_root"]
    original = bpy.data.objects['cargo_body']
    selected = list(bpy.context.selected_objects)
    active = bpy.context.view_layer.objects.active
    bpy.ops.object.select_all(action='DESELECT')
    fixed = set()
    combined = None
    try:
        if 'cargo_car_indicator' in bpy.data.objects:
            combined,fixed = batch_static_parts(root)
            original.name = "Editable cargo midsection"
            combined.name = 'cargo_body'
            combined.data.name = "Streamliner fixed shell"
        root.select_set(True)
        for part in root.children_recursive:
            part.select_set(part not in fixed)
        bpy.context.view_layer.objects.active = root
        if bake:
            bake_painted([part for part in root.children_recursive if part not in fixed])
            root.select_set(True)
            for part in root.children_recursive:
                part.select_set(part not in fixed)
            bpy.context.view_layer.objects.active = root
        destination.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.export_scene.gltf(
            filepath=str(destination), export_format='GLB', use_selection=True,
            export_yup=True, export_apply=True, export_animations=False,
            export_cameras=False, export_lights=False, export_texcoords=bake,
            export_tangents=False, export_extras=False,
        )
    finally:
        if combined:
            mesh = combined.data
            bpy.data.objects.remove(combined,do_unlink=True)
            bpy.data.meshes.remove(mesh)
            original.name = 'cargo_body'
        bpy.ops.object.select_all(action='DESELECT')
        for part in selected:
            part.select_set(True)
        bpy.context.view_layer.objects.active = active


if __name__ == "__main__":
    exported = Path(__file__).resolve().parents[1] / "export" / "maglev_train_cargo.glb"
    export_train(exported, bake="--no-bake" not in sys.argv)
    if "--to-assets" in sys.argv:
        game_file = Path(__file__).resolve().parents[5] / "assets" / "models" / "units" / "maglev_train_cargo.glb"
        shutil.copyfile(exported, game_file)
        print("COPIED", game_file)
