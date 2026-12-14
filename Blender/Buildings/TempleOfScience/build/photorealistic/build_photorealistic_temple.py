"""Master builder for the Photorealistic Cyborg Temple of Science."""

from __future__ import annotations

import importlib
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import stage_and_materials
import geom_utils
import temple_body
import temple_dome_and_armillary
import animate_photorealistic_temple

for mod in (
    stage_and_materials,
    geom_utils,
    temple_body,
    temple_dome_and_armillary,
    animate_photorealistic_temple,
):
    importlib.reload(mod)


def build_all(with_animations: bool = True) -> dict:
    stage_and_materials.clear_scene()
    stage_and_materials.configure_render_and_world()
    mats = stage_and_materials.build_material_library()
    stage_and_materials.build_stage_and_cameras(mats)

    col = stage_and_materials.ensure_collection("temple_of_science")
    root = bpy.data.objects.new("temple_root", None)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 0.8
    col.objects.link(root)

    objs = []
    objs.append(temple_body.build_plinth(mats, col, root))
    objs += temple_body.build_drum_and_door(mats, col, root)
    objs += temple_body.build_columns_and_entablature(mats, col, root)
    objs += temple_body.build_conduit_pylons(mats, col, root)
    objs += temple_dome_and_armillary.build_dome_and_telescope(mats, col, root)
    objs += temple_dome_and_armillary.build_mast_and_armillary(mats, col, root)

    bpy.context.view_layer.update()

    min_v = Vector((1e9, 1e9, 1e9))
    max_v = Vector((-1e9, -1e9, -1e9))
    total_verts = 0
    total_faces = 0
    for ob in objs:
        if ob.type != "MESH":
            continue
        total_verts += len(ob.data.vertices)
        total_faces += len(ob.data.polygons)
        for corner in ob.bound_box:
            wc = ob.matrix_world @ Vector(corner)
            min_v.x = min(min_v.x, wc.x)
            min_v.y = min(min_v.y, wc.y)
            min_v.z = min(min_v.z, wc.z)
            max_v.x = max(max_v.x, wc.x)
            max_v.y = max(max_v.y, wc.y)
            max_v.z = max(max_v.z, wc.z)

    summary = {
        "objects": len(objs),
        "verts": total_verts,
        "faces": total_faces,
        "min": tuple(round(c, 3) for c in min_v),
        "max": tuple(round(c, 3) for c in max_v),
    }
    print("PHOTOREALISTIC_TEMPLE_BUILT:", summary)
    if with_animations:
        summary["anim"] = animate_photorealistic_temple.animate_all(mats)
    return summary


if __name__ == "__main__":
    build_all()
