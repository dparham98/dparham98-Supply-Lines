"""Master builder for the Photorealistic Arthurian Art Deco Sci-Fi Keep.

Can be invoked inside live Blender via MCP or from CLI:
  blender -b -P build_photorealistic_keep.py
"""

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
import keep_shell_and_towers
import keep_front_facade
import keep_roof_and_cupola
import animate_photorealistic_keep

# Reload modules so live iterative edits take effect immediately
for mod in (
    stage_and_materials,
    geom_utils,
    keep_shell_and_towers,
    keep_front_facade,
    keep_roof_and_cupola,
    animate_photorealistic_keep,
):
    importlib.reload(mod)


def build_all(with_animations: bool = True) -> dict:
    stage_and_materials.clear_scene()
    stage_and_materials.configure_render_and_world()
    mats = stage_and_materials.build_material_library()
    stage_and_materials.build_stage_and_cameras(mats)

    keep_col = stage_and_materials.ensure_collection("keep")
    root = bpy.data.objects.new("keep_root", None)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 1.0
    keep_col.objects.link(root)

    objs = []
    objs += keep_shell_and_towers.build_corner_towers(mats, keep_col, root)
    objs += keep_shell_and_towers.build_core_and_side_rear_walls(mats, keep_col, root)
    objs += keep_front_facade.build_front_facade(mats, keep_col, root)
    objs += keep_roof_and_cupola.build_roof_and_buttresses(mats, keep_col, root)
    objs += keep_roof_and_cupola.build_cupola_and_deck(mats, keep_col, root)

    bpy.context.view_layer.update()

    # Compute exact world bounds & mesh statistics for Keep objects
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
    print("PHOTOREALISTIC_KEEP_BUILT:", summary)
    if with_animations:
        summary["anim"] = animate_photorealistic_keep.animate_all(mats)
    return summary


if __name__ == "__main__":
    build_all()
