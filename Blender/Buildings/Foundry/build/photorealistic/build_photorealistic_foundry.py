"""Master Builder for the Photorealistic Cyborg Foundry (`Foundry.blend`).

Assembles:
- Cycles GPU (OptiX) + AgX Medium High Contrast + Glare + 3 Cameras + Atmospheric Industrial Stage
- Multi-scale procedural PBR Cyborg Dieselpunk material library
- Exact contract `foundry` collection (plinth, crucible_ring, crucible_melt, conveyor_chute,
  slab_1..2, blockhouse, hall_fang, stack_1..2, arm_1..3_base/upper/fore, arc_sparks_1..3, smoke_1..9)
- Full 24 fps NLA clips (`Idle`, `Research`, `Build`, `Die`) + Depot-standard `foundry_death_fx`
- Automated runtime contract verification & save to `Blender/Buildings/Foundry/Foundry.blend`
"""

from __future__ import annotations

import os
import sys
import bpy
from mathutils import Vector as V

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if THIS_DIR not in sys.path:
    sys.path.insert(0, THIS_DIR)

from stage_and_materials import (
    build_lookdev_stage,
    build_material_library,
    clear_scene,
    configure_render_and_world,
)
from foundry_core_and_blockhouse import build_core_and_blockhouse
from foundry_electrode_arms import build_electrode_arms
from animate_photorealistic_foundry import animate_foundry, preview_clip


def _world_bounds(col: bpy.types.Collection, skip_tiny: bool = False) -> tuple[V, V, float]:
    """Return (min_v, max_v, max_single_obj_dim) in evaluated world space."""
    deps = bpy.context.evaluated_depsgraph_get()
    mn = V((1e9, 1e9, 1e9))
    mx = V((-1e9, -1e9, -1e9))
    max_single = 0.0
    for ob in col.objects:
        if ob.type != "MESH":
            continue
        ev = ob.evaluated_get(deps)
        pts = [ev.matrix_world @ V(c) for c in ev.bound_box]
        xs = [p.x for p in pts]
        ys = [p.y for p in pts]
        zs = [p.z for p in pts]
        dim = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))
        max_single = max(max_single, dim)
        if skip_tiny and dim < 0.05:
            continue
        mn.x, mn.y, mn.z = min(mn.x, min(xs)), min(mn.y, min(ys)), min(mn.z, min(zs))
        mx.x, mx.y, mx.z = max(mx.x, max(xs)), max(mx.y, max(ys)), max(mx.z, max(zs))
    return mn, mx, max_single


def verify_contracts(foundry_col: bpy.types.Collection, fx_col: bpy.types.Collection) -> dict[str, object]:
    report: dict[str, object] = {}

    # 1. Idle(0) footprint & height
    preview_clip("Idle", 0)
    mn, mx, _ = _world_bounds(foundry_col, skip_tiny=True)
    report["idle_bounds_min"] = [round(v, 3) for v in mn]
    report["idle_bounds_max"] = [round(v, 3) for v in mx]
    report["idle_size"] = [round(mx.x - mn.x, 3), round(mx.y - mn.y, 3), round(mx.z - mn.z, 3)]

    # 2. Build(0) hidden check & Build(99) full height check
    preview_clip("Build", 0)
    _, _, b0_dim = _world_bounds(foundry_col, skip_tiny=False)
    report["build_0_max_single_dim"] = round(b0_dim, 4)

    preview_clip("Build", 99)
    _, b99_mx, _ = _world_bounds(foundry_col, skip_tiny=True)
    report["build_99_max_z"] = round(b99_mx.z, 3)

    # 3. Die(64) fully sunk underground check
    preview_clip("Die", 64)
    _, d64_mx, _ = _world_bounds(foundry_col, skip_tiny=False)
    report["die_64_max_z"] = round(d64_mx.z, 4)

    # 4. Depot Death Standard check on foundry_death_fx (ZERO smoke/dust/fire blobs, exact Flash_Foundry)
    fx_names = [ob.name for ob in fx_col.objects]
    forbidden = [n for n in fx_names if any(k in n.lower() for k in ("smoke", "dust", "fire_plume", "cloud", "ico"))]
    report["death_fx_count"] = len(fx_names)
    report["has_Flash_Foundry"] = "Flash_Foundry" in fx_names
    report["forbidden_fx"] = forbidden

    # 5. Polygon / face budget summary
    total_polys = sum(len(ob.data.polygons) for ob in foundry_col.objects if ob.type == "MESH")
    report["foundry_object_count"] = len(foundry_col.objects)
    report["foundry_total_polys"] = total_polys

    # Restore clean Idle(0)
    preview_clip("Idle", 0)
    return report


def set_viewport_camera_rendered(cam_name: str = "Hero_Camera") -> None:
    if cam_name in bpy.data.objects:
        bpy.context.scene.camera = bpy.data.objects[cam_name]
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            if area.type == "VIEW_3D":
                for sp in area.spaces:
                    if sp.type == "VIEW_3D":
                        sp.region_3d.view_perspective = "CAMERA"
                        sp.shading.type = "RENDERED"


def build_all(with_animations: bool = True, save_path: str | None = None) -> dict[str, object]:
    clear_scene()
    configure_render_and_world()
    mats = build_material_library()
    build_lookdev_stage(mats)

    foundry_col = bpy.data.collections.new("foundry")
    bpy.context.scene.collection.children.link(foundry_col)

    objs, stack_tops = build_core_and_blockhouse(mats, foundry_col)
    arm_objs = build_electrode_arms(mats, foundry_col)
    objs.update(arm_objs)

    report: dict[str, object] = {}
    if with_animations:
        fx_col = animate_foundry(objs, mats, stack_tops)
        report = verify_contracts(foundry_col, fx_col)

    set_viewport_camera_rendered("Hero_Camera")

    if save_path:
        bpy.ops.wm.save_as_mainfile(filepath=save_path)
        report["saved_to"] = save_path

    return report


if __name__ == "__main__":
    default_out = os.path.abspath(os.path.join(THIS_DIR, "..", "..", "Foundry.blend"))
    res = build_all(with_animations=True, save_path=default_out)
    print("FOUNDRY_BUILD_REPORT:", res)
