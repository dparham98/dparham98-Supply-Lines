"""Exact 240-Frame Mechanical Unfolding (`deploy`) Animation for the Photorealistic Depot & Depot Truck."""

from __future__ import annotations

import math
import bpy


def _set_fcurve(
    obj: bpy.types.Object,
    data_path: str,
    index: int,
    keys: list[tuple[int, float]],
    interp: str = "SINE",
) -> None:
    if obj.animation_data is None:
        obj.animation_data_create()
    if obj.animation_data.action is None:
        act = bpy.data.actions.new(f"{obj.name}Action")
        obj.animation_data.action = act
    else:
        act = obj.animation_data.action

    # Insert keyframes via native Blender API so Blender 4.4+ Action Slots bind automatically!
    prop_vec = getattr(obj, data_path)
    for frame, val in keys:
        prop_vec[index] = float(val)
        obj.keyframe_insert(data_path=data_path, index=index, frame=frame)

    # Set interpolation cleanly on the bound F-curve (handles both legacy & Blender 4.4+ channelbags)
    fcurves = None
    if hasattr(act, "layers") and act.layers:
        slot = obj.animation_data.action_slot
        for layer in act.layers:
            for strip in layer.strips:
                if hasattr(strip, "channelbag"):
                    cb = strip.channelbag(slot)
                    if cb is not None:
                        fcurves = cb.fcurves
                        break
    if fcurves is None and hasattr(act, "fcurves"):
        fcurves = act.fcurves
    if fcurves is not None:
        fc = fcurves.find(data_path, index=index)
        if fc is not None:
            for kp in fc.keyframe_points:
                kp.interpolation = interp
            fc.update()


def animate_depot_deploy(objs: dict[str, bpy.types.Object]) -> None:
    """Apply the exact 1..240 frame mechanical fold-out curves matching Depot.blend's contract."""
    scene = bpy.context.scene
    scene.render.fps = 24
    scene.frame_start = 1
    scene.frame_end = 240

    # 1. Rear Tailgate / Loading Ramp (drops open frames 10..46)
    _set_fcurve(objs["warehouse_ramp"], "rotation_euler", 0, [
        (1, 2.1567), (10, 2.1567), (46, 0.0), (240, 0.0),
    ])

    # 2. Folding Side Walls (`L1/R1`) & Outer Roof-Wings (`L2/R2`)
    for side, sgn in (("L", -1.0), ("R", +1.0)):
        _set_fcurve(objs[f"warehouse_floor_{side}1"], "rotation_euler", 1, [
            (1, sgn * math.pi * 0.5), (42, sgn * math.pi * 0.5), (108, 0.0), (240, 0.0),
        ])
        _set_fcurve(objs[f"warehouse_floor_{side}2"], "rotation_euler", 1, [
            (1, sgn * math.pi * 0.5), (34, sgn * math.pi * 0.5), (100, 0.0), (240, 0.0),
        ])

    # 3. 6 Hydraulic Outrigger Leveling Jacks (extend downward to ground Z = 0 frames 104..130)
    for side in ("L", "R"):
        for ji in (1, 2, 3):
            _set_fcurve(objs[f"warehouse_jack_{side}{ji}"], "location", 2, [
                (1, 1.36), (104, 1.36), (130, -0.35), (240, -0.35),
            ])

    # 4. 3 Central Telescoping Ridge Masts (extend frames 116..216)
    for mi in (1, 2, 3):
        _set_fcurve(objs[f"warehouse_mast_{mi}"], "scale", 2, [
            (1, 0.02), (116, 0.02), (136, 0.1802), (216, 1.0), (240, 1.0),
        ])

    # 5. 8 Perimeter Columns & 2 Eave Girders (telescope upward frames 136..216)
    for side in ("L", "R"):
        for ci in (1, 2, 3, 4):
            _set_fcurve(objs[f"warehouse_col_{side}{ci}"], "scale", 2, [
                (1, 0.02), (136, 0.02), (216, 1.0), (240, 1.0),
            ])
        _set_fcurve(objs[f"warehouse_eave_{side}"], "location", 2, [
            (1, 0.19), (136, 0.19), (216, 4.60), (240, 4.60),
        ])

    # 6. Ridge Truss & Folding Roof Truss Rafters (expand upward frames 136..216)
    _set_fcurve(objs["warehouse_ridge"], "location", 1, [(1, 0.35), (136, 0.35), (216, 0.0), (240, 0.0)])
    _set_fcurve(objs["warehouse_ridge"], "location", 2, [(1, 3.75), (136, 3.75), (216, 10.80), (240, 10.80)])
    _set_fcurve(objs["warehouse_ridge"], "scale",    1, [(1, 0.82), (136, 0.82), (216, 1.0), (240, 1.0)])

    for side in ("L", "R"):
        raf = objs[f"warehouse_rafters_{side}"]
        _set_fcurve(raf, "location", 1, [(1, 0.35), (136, 0.35), (216, 0.0), (240, 0.0)])
        _set_fcurve(raf, "location", 2, [(1, 3.75), (136, 3.75), (216, 10.80), (240, 10.80)])
        _set_fcurve(raf, "scale",    0, [(1, 0.24), (136, 0.24), (216, 1.0), (240, 1.0)])
        _set_fcurve(raf, "scale",    1, [(1, 0.82), (136, 0.82), (216, 1.0), (240, 1.0)])
        _set_fcurve(raf, "scale",    2, [(1, 0.2705), (136, 0.2705), (216, 1.0), (240, 1.0)])

    # 7. Ballistic Canvas Canopy Slopes & Gables (unfurl frames 136..216)
    for side, sgn in (("L", +1.0), ("R", -1.0)):
        tarp = objs[f"warehouse_tarp_{side}"]
        _set_fcurve(tarp, "location", 0, [(1, sgn * 0.924), (136, sgn * 0.924), (216, sgn * 3.85), (240, sgn * 3.85)])
        _set_fcurve(tarp, "location", 1, [(1, 0.35), (136, 0.35), (216, 0.0), (240, 0.0)])
        _set_fcurve(tarp, "location", 2, [(1, 3.455), (136, 3.455), (216, 8.90), (240, 8.90)])
        _set_fcurve(tarp, "scale",    0, [(1, 0.24), (136, 0.24), (216, 1.0), (240, 1.0)])
        _set_fcurve(tarp, "scale",    1, [(1, 0.82), (136, 0.82), (216, 1.0), (240, 1.0)])
        _set_fcurve(tarp, "scale",    2, [(1, 0.2705), (136, 0.2705), (216, 1.0), (240, 1.0)])

    gable_specs = [
        ("warehouse_tarp_gable_F", -6.456, -8.30),
        ("warehouse_tarp_gable_B",  7.074,  8.20),
    ]
    for gname, y0, y1 in gable_specs:
        g = objs[gname]
        _set_fcurve(g, "location", 1, [(1, y0), (136, y0), (216, y1), (240, y1)])
        _set_fcurve(g, "location", 2, [(1, 3.0764), (136, 3.0764), (216, 7.50), (240, 7.50)])
        _set_fcurve(g, "scale",    0, [(1, 0.24), (136, 0.24), (216, 1.0), (240, 1.0)])
        _set_fcurve(g, "scale",    2, [(1, 0.2705), (136, 0.2705), (216, 1.0), (240, 1.0)])

    # 8. Stowed Tarp Rolls inside Closed Truck (shrink away as canopy unfurls frames 136..192)
    for side in ("L", "R"):
        roll = objs[f"hauler_tarp_roll_{side}"]
        _set_fcurve(roll, "scale", 0, [(1, 1.0), (136, 1.0), (190, 0.001), (240, 0.001)])
        _set_fcurve(roll, "scale", 1, [(1, 1.0), (168, 1.0), (192, 0.001), (240, 0.001)])
        _set_fcurve(roll, "scale", 2, [(1, 1.0), (136, 1.0), (190, 0.001), (240, 0.001)])

    # 9. 16 Military Supply Crates (staggered pop-in on deployed deck frames 212..240)
    for idx in range(1, 17):
        cname = f"warehouse_crate_{idx:02d}"
        cobj = objs[cname]
        f0 = 211 + idx
        f1 = min(240, f0 + 14)
        keys = [(1, 0.001), (f0, 0.001), (f1, 1.0)]
        if f1 < 240:
            keys.append((240, 1.0))
        for axis in (0, 1, 2):
            _set_fcurve(cobj, "scale", axis, keys)

    # Rest on Deployed Warehouse (Frame 240)
    scene.frame_set(240)
    bpy.context.view_layer.update()
