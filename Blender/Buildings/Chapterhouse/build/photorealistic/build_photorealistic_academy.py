"""Master builder for the Photorealistic Arthurian Academy (Chapterhouse)."""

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
import academy_court_and_wings
import academy_roof_and_dragon
import animate_photorealistic_academy

for mod in (
    stage_and_materials,
    geom_utils,
    academy_court_and_wings,
    academy_roof_and_dragon,
    animate_photorealistic_academy,
):
    importlib.reload(mod)


def build_all(with_animations: bool = True) -> dict:
    stage_and_materials.clear_scene()
    stage_and_materials.configure_render_and_world()
    mats = stage_and_materials.build_material_library()
    stage_and_materials.build_stage_and_cameras(mats)

    # Exact contract: 14 top-level objects in `chapterhouse` collection (NO root empty!)
    col = stage_and_materials.ensure_collection("chapterhouse")

    objs = []
    objs += academy_court_and_wings.build_plinth_and_court_marks(mats, col)
    objs += academy_court_and_wings.build_flanking_wings(mats, col)
    objs += academy_court_and_wings.build_hall_doors_marquee_and_gallery(mats, col)
    objs.append(academy_roof_and_dragon.build_sky_canopy(mats, col))
    objs.append(academy_roof_and_dragon.build_roof_dragon(mats, col))
    objs.append(academy_roof_and_dragon.build_northlight_studio(mats, col))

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
        "names": [o.name for o in objs],
        "verts": total_verts,
        "faces": total_faces,
        "min": tuple(round(c, 3) for c in min_v),
        "max": tuple(round(c, 3) for c in max_v),
    }
    print("PHOTOREALISTIC_ACADEMY_BUILT:", summary)
    if with_animations:
        summary["anim"] = animate_photorealistic_academy.animate_all(mats)
    return summary


if __name__ == "__main__":
    build_all()
