"""Exports the Sky-Pavilion from SkyPavilion.blend and checks both files by importing them again.

  blender SkyPavilion.blend --background --python-exit-code 1 --python export_sky_pavilion.py [-- --no-bake]

Nothing is saved back to the .blend. glTF Binary, +Y up, clips as NLA tracks:
  sky_pavilion          -> assets/models/units/sky_pavilion.glb (Rest, Run, Land, Deliver, Depart, Die)
  sky_pavilion_site     -> assets/models/props/sky_pavilion_site.glb (the founding frame it leaves, no clips)
  sky_pavilion_death_fx -> assets/models/effects/sky_pavilion_death_fx.glb (Death)
The painted material (docs/TEXTURING_PILOT.md) is baked in memory; --no-bake exports the flat materials.
"""
import bpy
import os
import sys
from mathutils import Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "assets", "models"))
MAIN = os.path.join(ASSETS, "units", "sky_pavilion.glb")
SITE = os.path.join(ASSETS, "props", "sky_pavilion_site.glb")
FX = os.path.join(ASSETS, "effects", "sky_pavilion_death_fx.glb")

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
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_apply=True,
        export_cameras=False, export_lights=False, export_extras=False, export_animations=True,
        export_animation_mode="NLA_TRACKS", export_force_sampling=True, export_optimize_animation_size=False,
        export_optimize_animation_keep_anim_object=True)
    print("EXPORTED", path, len(objects), "objects", os.path.getsize(path), "bytes")


def clips():
    found = set()
    for ob in bpy.data.objects:
        if ob.animation_data:
            for tr in ob.animation_data.nla_tracks:
                for st in tr.strips:
                    found.add(st.name)
    return found


# The loose Wood and Iron on the cargo are the game's own piles, which are flat-coloured: they stay as they are.
PILE_MATS = {m.name for m in bpy.data.materials if m.name.startswith("pile_")}
if "--no-bake" not in sys.argv:
    sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "..", "lib")))
    import painterly_bake
    painterly_bake.bake_collection("sky_pavilion", "sky_pavilion", "knights", resolution=512, ao_distance=0.7,
                                   bevel_radius=0.04, tile_meters=0.9, preserve_materials=PILE_MATS)
    painterly_bake.bake_collection("sky_pavilion_site", "sky_pavilion_site", "knights", resolution=512, ao_distance=0.7,
                                   bevel_radius=0.04, tile_meters=0.9)
export("sky_pavilion", MAIN)
export("sky_pavilion_site", SITE)
export("sky_pavilion_death_fx", FX)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=MAIN)
bpy.context.view_layer.update()
names = {o.name for o in bpy.data.objects}
mats = {m.name for o in bpy.data.objects if o.type == "MESH" for m in o.data.materials if m}
lo, hi = V((9, 9, 9)), V((-9, -9, -9))
for o in bpy.data.objects:
    if o.type == "MESH":
        for c in o.bound_box:
            p = o.matrix_world @ V(c)
            lo = V((min(lo.x, p.x), min(lo.y, p.y), min(lo.z, p.z)))
            hi = V((max(hi.x, p.x), max(hi.y, p.y), max(hi.z, p.z)))
assert {"Rest", "Run", "Land", "Deliver", "Depart", "Die"} <= clips(), clips()
assert {"team_color", "sp_lift", "sp_amber"} <= mats, mats
assert {"hull", "cargo", "wing_L", "wing_R", "nacelle_L", "fan_R", "fan_T", "pylon_FL", "leg_BR", "clamp_FR", "cable_BL", "hook_FL"} <= names, names
main_clips = sorted(clips())
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SITE)
assert "site_frame" in {o.name for o in bpy.data.objects}
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=FX)
assert "Death" in clips(), clips()
assert "Flash_Hull" in {o.name for o in bpy.data.objects}
print("VERIFIED", main_clips, "materials", sorted(mats), "bounds", tuple(round(v, 2) for v in lo), tuple(round(v, 2) for v in hi))
