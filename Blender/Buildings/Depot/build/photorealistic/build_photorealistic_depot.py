"""Master Build Script for the Photorealistic Cyborg Depot & Depot Truck (`Depot.blend`)."""

from __future__ import annotations

import os
import sys
import bpy
from mathutils import Vector

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if THIS_DIR not in sys.path:
    sys.path.insert(0, THIS_DIR)

from stage_and_materials import (
    clear_scene,
    ensure_collection,
    configure_render_and_world,
    build_material_library,
    build_lookdev_stage,
)
from depot_tractor_and_wheels import build_tractor_and_wheels
from depot_trailer_and_deck import build_trailer_and_deck
from depot_canopy_and_crates import build_canopy_and_crates
from animate_depot import animate_depot_deploy


def build_all(with_animations: bool = True, rest_frame: int = 240) -> dict[str, bpy.types.Object]:
    """Rebuild the entire Photorealistic Cyborg Depot & Depot Truck cleanly from scratch."""
    clear_scene()
    configure_render_and_world()
    mats = build_material_library()
    build_lookdev_stage(mats)

    col = ensure_collection("depot_warehouse")
    root = bpy.data.objects.new("warehouse_root", None)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 1.0
    col.objects.link(root)

    objs: dict[str, bpy.types.Object] = {"warehouse_root": root}
    objs.update(build_tractor_and_wheels(mats, col, root))
    objs.update(build_trailer_and_deck(mats, col, root))
    objs.update(build_canopy_and_crates(mats, col, root, objs["warehouse_deck"]))

    if with_animations:
        animate_depot_deploy(objs)

    bpy.context.scene.frame_set(rest_frame)
    bpy.context.view_layer.update()

    # Summary stats
    total_v = sum(len(o.data.vertices) for o in col.all_objects if o.type == "MESH")
    total_f = sum(len(o.data.polygons) for o in col.all_objects if o.type == "MESH")
    pts = []
    for o in col.all_objects:
        if o.type == "MESH" and max(o.matrix_world.to_scale()) > 0.05:
            pts.extend(o.matrix_world @ Vector(c) for c in o.bound_box)
    lo = (round(min(p.x for p in pts), 3), round(min(p.y for p in pts), 3), round(min(p.z for p in pts), 3))
    hi = (round(max(p.x for p in pts), 3), round(max(p.y for p in pts), 3), round(max(p.z for p in pts), 3))
    print(f"PHOTOREALISTIC_DEPOT_BUILT: objs={len(col.all_objects)} verts={total_v} faces={total_f} frame={rest_frame} min={lo} max={hi}")
    return objs


def sync_companion_blend(source_blend: str, target_blend: str) -> None:
    """Propagate upgraded photorealistic meshes, materials, and render settings from Depot.blend into
    a companion clip file (`Depot_tractor_exit.blend` or `Depot_truck_assemble.blend`) while preserving
    all existing object animations/actions in the target file!
    """
    bpy.ops.wm.open_mainfile(filepath=target_blend)
    # Link upgraded meshes & materials from source_blend
    with bpy.data.libraries.load(source_blend, link=False) as (data_from, data_to):
        data_to.objects = [n for n in data_from.objects if n in bpy.data.objects]

    # Map loaded temporary objects (suffixed .001) to existing objects in target_blend!
    replaced = 0
    col = bpy.data.collections.get("depot_warehouse")
    if col:
        for ob in list(col.all_objects):
            if ob.type != "MESH":
                continue
            src_ob = None
            for cand in data_to.objects:
                if cand is not None and (cand.name == ob.name or cand.name.startswith(ob.name + ".")):
                    if cand != ob and cand.type == "MESH":
                        src_ob = cand
                        break
            if src_ob is not None:
                old_mesh = ob.data
                ob.data = src_ob.data
                if old_mesh.users == 0:
                    bpy.data.meshes.remove(old_mesh)
                replaced += 1
    # Clean up temporary loaded objects
    for cand in data_to.objects:
        if cand is not None and cand.name not in (col.all_objects if col else []):
            try:
                bpy.data.objects.remove(cand, do_unlink=True)
            except Exception:
                pass
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=target_blend)
    print(f"SYNCED_COMPANION_BLEND: {os.path.basename(target_blend)} ({replaced} meshes updated, animations preserved)")


if __name__ == "__main__":
    build_all(with_animations=True, rest_frame=240)
