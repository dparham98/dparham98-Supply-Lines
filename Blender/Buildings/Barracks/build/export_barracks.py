"""Exports the Barracks' game files from Barracks.blend. Nothing is saved back to the .blend.

  blender Barracks.blend --background --python export_barracks.py

glTF Binary, +Y up, modifiers applied, animations as NLA tracks, no cameras or lights. The bay door
faces -Y in Blender, which is +Z in Godot, toward the game's camera.
"""
import bpy, bmesh, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "assets", "models"))
LIB = os.path.normpath(os.path.join(HERE, "..", "..", "..", "lib"))
if LIB not in sys.path:
    sys.path.insert(0, LIB)
import painterly_bake

lc = bpy.context.view_layer.layer_collection.children
for child in lc:
    child.exclude = False
bpy.context.view_layer.update()
bpy.context.scene.frame_set(0)


def _offset_coplanar_emblem_eyes(obj_names, mat_name="sensor_red", offset=0.002):
    """Nudge coplanar emissive wolf eyes slightly proud of bar_black to prevent Z-fighting."""
    for name in obj_names:
        ob = bpy.data.objects.get(name)
        if ob is None or ob.type != "MESH":
            continue
        mats = list(ob.data.materials)
        target_idx = next((i for i, m in enumerate(mats) if m and m.name == mat_name), None)
        if target_idx is None:
            continue
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bm.faces.ensure_lookup_table()
        target_verts = {}
        for f in bm.faces:
            if f.material_index != target_idx:
                continue
            for v in f.verts:
                # Only offset vertices exclusive to target material faces
                if v not in target_verts and all(lf.material_index == target_idx for lf in v.link_faces):
                    target_verts[v] = f.normal.copy()
        for v, nrm in target_verts.items():
            if nrm.length > 1e-4:
                v.co += nrm.normalized() * offset
        bm.to_mesh(ob.data)
        bm.free()
        ob.data.update()


def export(collection, path, animations):
    bpy.ops.object.select_all(action='DESELECT')
    objects = list(bpy.data.collections[collection].all_objects)
    for ob in objects:
        ob.hide_set(False)
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    target = os.path.join(ASSETS, path)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=target, export_format='GLB', use_selection=True, export_yup=True,
                              export_apply=True, export_cameras=False, export_lights=False, export_extras=False,
                              export_animations=animations, export_animation_mode='NLA_TRACKS',
                              export_force_sampling=True, export_optimize_animation_size=False,
                              export_materials='EXPORT', export_image_format='AUTO')
    print("EXPORTED", path, len(objects), "objects", os.path.getsize(target), "bytes")


_offset_coplanar_emblem_eyes(("roof_fang", "tank_fang"))
if "--no-bake" not in sys.argv:
    bake_skip = {"print_figure", "roof_fang", "tank_fang"}
    bake_objs = [
        ob for ob in bpy.data.collections["barracks"].all_objects
        if ob.type == "MESH" and ob.name not in bake_skip
    ]
    painterly_bake.bake_model(
        bake_objs,
        "barracks",
        faction="cyborg",
        resolution=1024,
        ao_distance=1.35,
        bevel_radius=0.09,
        tile_meters=1.6,
        exclude_ao_objects={"print_figure"},
        samples=32,
    )

export("barracks", os.path.join("buildings", "barracks.glb"), True)
if "--skip-death-fx" not in sys.argv:
    export("barracks_death_fx", os.path.join("effects", "barracks_death_fx.glb"), True)
