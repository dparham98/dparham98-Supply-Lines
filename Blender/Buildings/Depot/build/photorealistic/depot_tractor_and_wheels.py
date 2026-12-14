"""Photorealistic Cyborg Depot Tractor (`warehouse_power_unit`), Status Lightbar & 8 Heavy Off-Road Wheels."""

from __future__ import annotations

import math
import bpy
from mathutils import Matrix, Vector as V

from geom_utils import PartBuilder


def build_heavy_wheel(
    name: str,
    radius: float,
    side_sign: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    parent: bpy.types.Object,
    location: tuple[float, float, float],
) -> bpy.types.Object:
    """Build a heavy off-road military wheel with 24 sculpted chevron tread lugs, recessed rim & planetary hub.
    side_sign = +1.0 for Left (+X outer), -1.0 for Right (-X outer).
    Matches exact local X offset [-0.35..+0.47] (L) / [-0.47..+0.35] (R) and ground contact Z = -radius.
    """
    pb = PartBuilder(name)
    # Center of tire thickness sits slightly outward (+0.06 * side_sign) matching original bb (-0.35..+0.47)
    cx = 0.06 * side_sign
    half_w = 0.39  # total tire width ~0.78m (+ tread/hub -> 0.82m)

    # 1. TRUE HOLLOW-CENTER TIRE CARCASS (Lathed 24-segment heavy rubber ring so deep dished steel rim is 100% VISIBLE!)
    r_carcass = radius * 0.930
    r_shoulder = radius * 0.875
    r_bead = radius * 0.54
    # Build annular tire ring via 28 circumferential segments with rounded sidewall profile!
    n_seg = 28
    # Profile in (x_offset, r) around the tire cross-section (counter-clockwise around hollow rim hole!)
    prof = [
        (-half_w * 0.72, r_bead),
        (-half_w,        r_bead * 1.18),
        (-half_w,        r_shoulder),
        (-half_w * 0.78, r_carcass),
        ( half_w * 0.78, r_carcass),
        ( half_w,        r_shoulder),
        ( half_w,        r_bead * 1.18),
        ( half_w * 0.72, r_bead),
    ]
    n_p = len(prof)
    import bmesh as _bm
    bm_t = _bm.new()
    rings = []
    for si in range(n_seg):
        a = (2.0 * math.pi * si) / n_seg
        ca, sa = math.cos(a), math.sin(a)
        ring = [bm_t.verts.new((cx + px, sa * pr, ca * pr)) for px, pr in prof]
        rings.append(ring)
    for si in range(n_seg):
        rA = rings[si]
        rB = rings[(si + 1) % n_seg]
        for pi in range(n_p):
            pn = (pi + 1) % n_p
            bm_t.faces.new((rA[pi], rA[pn], rB[pn], rB[pi]))
    _bm.ops.recalc_face_normals(bm_t, faces=bm_t.faces)
    pb._merge_tmp(bm_t, "Vulcanized_Tire_Rubber", smooth=True)

    # 2. 24 Deep Alternating Off-Road Chevron Mud-Tread Lugs around full circumference (reaches exact radius!)
    n_lugs = 24
    lug_h = radius - r_carcass
    lug_len = (2.0 * math.pi * radius / n_lugs) * 0.50
    for i in range(n_lugs):
        a = (2.0 * math.pi * i) / n_lugs
        ca, sa = math.cos(a), math.sin(a)
        rot_a = Matrix.Rotation(a, 4, "X")
        for sx in (-1.0, +1.0):
            a_st = a + (0.5 * 2.0 * math.pi / n_lugs if sx > 0 else 0.0)
            rot_st = Matrix.Rotation(a_st, 4, "X") @ Matrix.Rotation(sx * math.radians(22.0), 4, "Z")
            r_mid = r_carcass + lug_h * 0.42
            pos = V((cx + sx * half_w * 0.40, math.sin(a_st) * r_mid, math.cos(a_st) * r_mid))
            pb.add_box(pos, (half_w * 0.86, lug_len, lug_h * 1.05), "Vulcanized_Tire_Rubber", rot=rot_st, bevel=0.012)
        r_sw = radius * 0.77
        pos_sw = V((cx + side_sign * (half_w - 0.01), sa * r_sw, ca * r_sw))
        pb.add_box(pos_sw, (0.055, lug_len * 0.62, radius * 0.13), "Vulcanized_Tire_Rubber", rot=rot_a, bevel=0.008)

    # 3. Deep Dished Bolted Military Steel Wheel Rim, Bead-Lock Ring & 6 Structural Spokes (100% EXPOSED!)
    r_rim = radius * 0.56
    # Inner steel drum recessed inside the hollow tire cavity
    pb.add_cylinder((cx - half_w * 0.65, 0.0, 0.0), (cx + half_w * 0.35 * side_sign, 0.0, 0.0), r_rim, r_rim, segs=24, mat="Riveted_Gunmetal", smooth=True)
    # Recessed backplate dish inside the deep rim!
    dish_x = cx + side_sign * (half_w * 0.28)
    pb.add_cylinder((dish_x - side_sign * 0.08, 0.0, 0.0), (dish_x + side_sign * 0.05, 0.0, 0.0), r_rim * 0.96, r_rim * 0.96, segs=24, mat="Olive_Armor", smooth=False)
    # Proud outer steel bead-lock armor ring sitting cleanly at the tire bead!
    outer_x = cx + side_sign * (half_w * 0.74)
    # Build annular bead-lock ring from 16 perimeter segments so the deep dish stays hollow!
    for bi in range(16):
        ab = (2.0 * math.pi * bi) / 16.0
        rot_b = Matrix.Rotation(ab, 4, "X")
        r_bl = r_rim * 0.94
        pb.add_box((outer_x, math.sin(ab) * r_bl, math.cos(ab) * r_bl), (0.11, r_rim * 0.36, r_rim * 0.16), "Olive_Armor", rot=rot_b, bevel=0.01)
        # Bead-lock bolts around outer lip!
        pb.add_cylinder(
            (outer_x + side_sign * 0.02, math.sin(ab) * r_bl, math.cos(ab) * r_bl),
            (outer_x + side_sign * 0.085, math.sin(ab) * r_bl, math.cos(ab) * r_bl),
            radius * 0.024, radius * 0.022, segs=6, mat="Aged_Bronze_Conduit", smooth=False,
        )
    # 6 Heavy Cast Structural Rim Spokes spanning from hub to outer bead-lock ring!
    for k in range(6):
        ak = (2.0 * math.pi * k) / 6.0
        rot_k = Matrix.Rotation(ak, 4, "X")
        pos_k = V((dish_x + side_sign * 0.14, math.sin(ak) * r_rim * 0.56, math.cos(ak) * r_rim * 0.56))
        pb.add_box(pos_k, (0.14, r_rim * 0.17, r_rim * 0.68), "Riveted_Gunmetal", rot=rot_k, bevel=0.012)

    # 4. Proud Cast-Iron Planetary Reduction Hub & 10 Hex Lug Nuts!
    r_hub = radius * 0.27
    pb.add_cylinder((dish_x, 0.0, 0.0), (outer_x + side_sign * 0.06, 0.0, 0.0), r_hub, r_hub * 0.84, segs=16, mat="Rust_Oxide_Iron", smooth=False)
    pb.add_cylinder((outer_x + side_sign * 0.04, 0.0, 0.0), (outer_x + side_sign * 0.12, 0.0, 0.0), r_hub * 0.56, r_hub * 0.46, segs=8, mat="Aged_Bronze_Conduit", smooth=False)
    # 10 Proud Hex Lug Nuts around inner bolt circle!
    r_bolt = radius * 0.36
    for bi in range(10):
        ab = (2.0 * math.pi * bi) / 10.0
        by = math.sin(ab) * r_bolt
        bz = math.cos(ab) * r_bolt
        pb.add_cylinder(
            (dish_x + side_sign * 0.04, by, bz),
            (dish_x + side_sign * 0.26, by, bz),
            radius * 0.036, radius * 0.032, segs=6, mat="Riveted_Gunmetal", smooth=False,
        )

    return pb.build_object(mats, col, parent=parent, location=location)


def build_status_light(
    name: str,
    lens_mat: str,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    parent: bpy.types.Object,
    location: tuple[float, float, float],
) -> bpy.types.Object:
    """Build a heavy caged industrial Fresnel beacon housing matching original local bbox (-0.30..0.30, -0.22..0.22, 0.05..0.40)."""
    pb = PartBuilder(name)
    # Bolted cast-metal base pedestal
    pb.add_box((0.0, 0.0, 0.09), (0.58, 0.42, 0.09), "Riveted_Gunmetal", bevel=0.014)
    # Glowing ribbed Fresnel beacon lens core
    pb.add_box((0.0, 0.0, 0.23), (0.48, 0.34, 0.21), lens_mat, bevel=0.035, smooth=True)
    # Armored top cap & protective steel guard bars!
    pb.add_box((0.0, 0.0, 0.365), (0.56, 0.40, 0.055), "Olive_Armor", bevel=0.012)
    for sx in (-0.25, 0.0, 0.25):
        pb.add_cylinder((sx, -0.19, 0.11), (sx, -0.19, 0.35), 0.016, 0.016, segs=8, mat="Riveted_Gunmetal")
        pb.add_cylinder((sx, 0.19, 0.11), (sx, 0.19, 0.35), 0.016, 0.016, segs=8, mat="Riveted_Gunmetal")
    return pb.build_object(mats, col, parent=parent, location=location)


def build_tractor_and_wheels(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    root: bpy.types.Object,
) -> dict[str, bpy.types.Object]:
    """Build `warehouse_power_unit`, its 4 tactical status beacons, and its 4 heavy off-road wheels."""
    objs: dict[str, bpy.types.Object] = {}
    pb = PartBuilder("warehouse_power_unit")

    # ==================================================================
    # 1. HEAVY STEEL CHASSIS FRAME, DIFFERENTIAL AXLES & SUSPENSION
    # ==================================================================
    for sx in (-1.0, +1.0):
        # Main longitudinal C-channel frame rail (Y: -4.10 .. +3.62, Z: 0.25 .. 0.72)
        pb.add_box((sx * 0.76, -0.22, 0.48), (0.28, 7.68, 0.46), "Riveted_Gunmetal", bevel=0.025)
        pb.add_box((sx * 0.90, -0.22, 0.67), (0.14, 7.60, 0.09), "Riveted_Gunmetal", bevel=0.012)
        pb.add_box((sx * 0.90, -0.22, 0.29), (0.14, 7.60, 0.09), "Riveted_Gunmetal", bevel=0.012)
        # Leaf spring packs & chrome shock absorbers above both axles
        for ay in (-2.50, +1.20):
            pb.add_box((sx * 0.94, ay, 0.22), (0.16, 1.55, 0.16), "Rust_Oxide_Iron", bevel=0.018)
            pb.add_cylinder((sx * 1.04, ay - 0.35, 0.05), (sx * 0.92, ay - 0.22, 0.65), 0.055, 0.055, segs=10, mat="Hydraulic_Chrome")
            pb.add_cylinder((sx * 1.04, ay - 0.35, 0.02), (sx * 1.00, ay - 0.31, 0.32), 0.078, 0.078, segs=10, mat="Riveted_Gunmetal")

    # Heavy cast-iron front & rear axles + central differential housings (Z = 0.0, right on wheel hubs!)
    for ay in (-2.50, +1.20):
        pb.add_cylinder((-1.32, ay, 0.0), (1.32, ay, 0.0), 0.17, 0.17, segs=14, mat="Riveted_Gunmetal")
        pb.add_box((0.0, ay, 0.02), (0.64, 0.56, 0.52), "Rust_Oxide_Iron", bevel=0.08)
    # Central driveshaft connecting engine to rear differential
    pb.add_cylinder((0.0, -2.10, 0.16), (0.0, 1.10, 0.05), 0.10, 0.10, segs=12, mat="Riveted_Gunmetal")
    # Crossmembers
    for cy in (-3.85, -1.30, -0.15, 2.35, 3.45):
        pb.add_box((0.0, cy, 0.48), (1.50, 0.26, 0.38), "Riveted_Gunmetal", bevel=0.02)

    # Twin Saddle Diesel Fuel Tanks + Steel Straps between front & rear wheels (Y = -0.65)
    for sx in (-1.0, +1.0):
        pb.add_cylinder((sx * 1.48, -1.28, 0.44), (sx * 1.48, -0.02, 0.44), 0.42, 0.42, segs=20, mat="Riveted_Gunmetal")
        for sy in (-1.12, -0.65, -0.18):
            pb.add_cylinder((sx * 1.48, sy - 0.04, 0.44), (sx * 1.48, sy + 0.04, 0.44), 0.445, 0.445, segs=20, mat="Aged_Bronze_Conduit")
        # Filler cap & armored step tread atop fuel tank
        pb.add_cylinder((sx * 1.62, -0.95, 0.80), (sx * 1.62, -0.95, 0.94), 0.09, 0.08, segs=10, mat="Aged_Bronze_Conduit")
        pb.add_box((sx * 1.56, -0.65, 0.08), (0.44, 1.10, 0.08), "Deck_Treadplate", bevel=0.012)

    # Heavy Cast-Iron Fifth-Wheel Coupling Plate & Rear Deck Catwalk (Y: +1.80 .. +3.65)
    pb.add_box((0.0, 2.55, 0.78), (2.20, 2.15, 0.16), "Deck_Treadplate", bevel=0.02)
    pb.add_cylinder((0.0, 2.85, 0.84), (0.0, 2.85, 1.08), 0.78, 0.74, segs=20, mat="Rust_Oxide_Iron", smooth=False)
    pb.add_box((0.0, 3.40, 0.96), (0.36, 0.65, 0.20), "Riveted_Gunmetal", bevel=0.02)
    # Rear chassis bumper bar & mudflaps behind rear drive wheels
    pb.add_box((0.0, 3.66, 0.44), (3.45, 0.20, 0.34), "Riveted_Gunmetal", bevel=0.02)
    for sx in (-1.0, +1.0):
        pb.add_box((sx * 1.58, 2.40, 0.15), (0.86, 0.06, 0.92), "Vulcanized_Tire_Rubber", bevel=0.01)
        pb.add_box((sx * 1.42, 3.74, 0.46), (0.38, 0.06, 0.16), "sensor_red", bevel=0.01)

    # Flared Riveted Armored Wheel-Arch Fenders (clearing FL/FR & BL/BR tires!)
    for sx in (-1.0, +1.0):
        for ay in (-2.50, +1.20):
            # Angled 3-segment trapezoidal armored wheel arch over radius 1.00 tire (clears up to Z=1.18!)
            pb.add_box((sx * 1.56, ay, 1.24), (0.94, 1.52, 0.14), "Olive_Armor", bevel=0.02)
            pb.add_box((sx * 1.56, ay - 0.94, 0.88), (0.94, 0.76, 0.14), "Olive_Armor", rot=Matrix.Rotation(math.radians(-42.0), 4, "X"), bevel=0.02)
            pb.add_box((sx * 1.56, ay + 0.94, 0.88), (0.94, 0.76, 0.14), "Olive_Armor", rot=Matrix.Rotation(math.radians(42.0), 4, "X"), bevel=0.02)
            # Outer fender lip rim
            pb.add_box((sx * 2.00, ay, 1.24), (0.08, 1.50, 0.20), "Riveted_Gunmetal", bevel=0.015)

    # ==================================================================
    # 2. HEAVY ARMORED FORWARD-CONTROL CAB (Y: -4.15 .. -0.60, Z: 0.75 .. 3.55)
    # ==================================================================
    # Main Lower Cab Armored Hull
    pb.add_box((0.0, -2.42, 1.48), (3.44, 3.35, 1.38), "Olive_Armor", bevel=0.06)
    # Sloped Armored Upper Cab Greenhouse (faceted ballistic armor profile!)
    # Sculpted 2D side-profile extruded across cab width for crisp angled armored windshield nose!
    cab_side_poly = [
        (-4.04, 1.80),  # Lower nose cowl below windshield
        (-3.62, 3.22),  # Sloped armored windshield header
        (-3.20, 3.48),  # Chamfered roof brow
        (-0.88, 3.48),  # Rear roof corner
        (-0.68, 3.22),  # Rear upper chamfer
        (-0.68, 1.80),  # Back of cab
    ]
    # Extrude in Y-Z plane along X via rotation (poly2d is in X-Y -> map X->Y, Y->Z via Ry(90)*Rx(90)!)
    rot_yz = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    pb.add_prism(cab_side_poly, -1.66, 1.66, "Olive_Armor", rot=rot_yz, smooth=False)

    # Recessed Heavy Armored Radiator Grille & Horizontal Louver Blades (Front Face Y = -4.10)
    pb.add_box((0.0, -4.08, 1.24), (2.28, 0.18, 0.94), "Riveted_Gunmetal", bevel=0.02)
    pb.add_box((0.0, -4.12, 1.24), (2.06, 0.14, 0.78), "Black_Faction_Emblem", bevel=0.01)
    for zi in range(6):
        gz = 0.92 + zi * 0.128
        pb.add_box((0.0, -4.15, gz), (2.00, 0.10, 0.052), "Olive_Armor", rot=Matrix.Rotation(math.radians(22.0), 4, "X"), bevel=0.008)
    for gx in (-0.68, 0.0, 0.68):
        pb.add_box((gx, -4.17, 1.24), (0.09, 0.10, 0.82), "Riveted_Gunmetal", bevel=0.012)

    # Heavy Cast-Iron Front Ramming Bull-Bar, Bumper, Skid Plate & Tow Shackles (Y = -4.24)
    pb.add_box((0.0, -4.14, 0.64), (3.86, 0.34, 0.44), "Rust_Oxide_Iron", bevel=0.03)
    # Hazard-striped outer bumper end-cheeks
    for sx in (-1.0, +1.0):
        pb.add_box((sx * 1.62, -4.26, 0.64), (0.64, 0.14, 0.36), "Hazard_Stripes", bevel=0.015)
        # Heavy vertical bull-bar uprights & crossbar
        pb.add_box((sx * 0.92, -4.24, 1.22), (0.14, 0.18, 1.06), "Riveted_Gunmetal", bevel=0.018)
        # Cast-iron recovery tow shackle loops
        pb.add_box((sx * 0.56, -4.34, 0.64), (0.14, 0.22, 0.22), "Rust_Oxide_Iron", bevel=0.02)
    pb.add_cylinder((-1.74, -4.24, 1.62), (1.74, -4.24, 1.62), 0.062, 0.062, segs=12, mat="Riveted_Gunmetal")
    pb.add_cylinder((-1.74, -4.26, 1.12), (1.74, -4.26, 1.12), 0.055, 0.055, segs=12, mat="Riveted_Gunmetal")
    # Sloped front underbody skid plate
    pb.add_box((0.0, -3.76, 0.30), (2.20, 0.98, 0.12), "Riveted_Gunmetal", rot=Matrix.Rotation(math.radians(-28.0), 4, "X"), bevel=0.015)

    # Recessed Caged Halogen Headlamps & Amber Turn/Fog Lamps (Y = -4.14)
    for sx in (-1.0, +1.0):
        # Main halogen headlamp pod
        pb.add_box((sx * 1.44, -4.12, 1.28), (0.48, 0.16, 0.36), "Riveted_Gunmetal", bevel=0.02)
        pb.add_box((sx * 1.44, -4.18, 1.28), (0.36, 0.06, 0.24), "Halogen_Headlamp", bevel=0.015)
        # Protective steel cage bars over headlamp
        for bz in (1.22, 1.34):
            pb.add_box((sx * 1.44, -4.22, bz), (0.44, 0.03, 0.026), "Riveted_Gunmetal")
        # Lower amber tactical fog/marker lamp
        pb.add_box((sx * 1.44, -4.14, 0.96), (0.34, 0.12, 0.16), "Riveted_Gunmetal", bevel=0.012)
        pb.add_box((sx * 1.44, -4.19, 0.96), (0.24, 0.04, 0.10), "warning_amber", bevel=0.008)

    # Recessed Armored Split Panoramic Windshield — EXACTLY aligned with sloped cab forehead (-4.04,1.80)->(-3.62,3.22)!
    # Direction along forehead upward is (+0.42, +1.42) -> top leans BACK toward +Y by -16.5 deg around X!
    ws_ang = -math.atan2(4.04 - 3.62, 3.22 - 1.80)  # -0.2876 rad (-16.5 deg around X)
    rot_ws = Matrix.Rotation(ws_ang, 4, "X")
    # Heavy bolted windshield surround frame seated flush along the sloped armored face!
    pb.add_box((0.0, -3.84, 2.50), (3.06, 0.16, 1.00), "Riveted_Gunmetal", rot=rot_ws, bevel=0.022)
    # Recessed smoked ballistic glass panels with crisp reflections!
    for sx in (-1.0, +1.0):
        pb.add_box((sx * 0.72, -3.89, 2.50), (1.28, 0.08, 0.76), "Armored_Cab_Glass", rot=rot_ws, bevel=0.012)
        # Windshield wiper arm lying cleanly against the sloped glass
        pb.add_box((sx * 0.74, -3.95, 2.26), (0.68, 0.03, 0.038), "Black_Faction_Emblem", rot=rot_ws @ Matrix.Rotation(math.radians(12.0 * sx), 4, "Y"))
    # Central reinforced armored mullion & protective outer blast-ribs
    pb.add_box((0.0, -3.91, 2.50), (0.18, 0.14, 0.92), "Olive_Armor", rot=rot_ws, bevel=0.016)
    for sx in (-1.0, +1.0):
        pb.add_box((sx * 0.72, -3.93, 2.50), (0.055, 0.09, 0.84), "Riveted_Gunmetal", rot=rot_ws, bevel=0.008)

    # Overhanging Armored Sun-Visor & 4 Recessed Amber Roof Clearance Lights!
    pb.add_box((0.0, -3.86, 3.24), (3.44, 0.62, 0.14), "Riveted_Gunmetal", rot=Matrix.Rotation(math.radians(-12.0), 4, "X"), bevel=0.02)
    for lx in (-1.30, -0.46, 0.46, 1.30):
        pb.add_box((lx, -4.12, 3.28), (0.24, 0.14, 0.12), "Riveted_Gunmetal", bevel=0.015)
        pb.add_box((lx, -4.18, 3.28), (0.16, 0.05, 0.07), "warning_amber", bevel=0.008)

    # Cab Side Doors, Crimson `team_color` Tactical Armor Panels, Armored Windows & Side Mirrors
    for sx in (-1.0, +1.0):
        # Bolted crimson tactical side armor panel on each cab door!
        pb.add_box((sx * 1.72, -2.18, 1.82), (0.12, 1.88, 0.76), "team_color", bevel=0.02)
        pb.add_box((sx * 1.74, -2.18, 1.36), (0.10, 1.96, 0.12), "Riveted_Gunmetal", bevel=0.015)
        pb.add_rivet_line((sx * 1.78, -3.02, 2.12), (sx * 1.78, -1.34, 2.12), 6, 0.028, (sx, 0, 0))
        # Armored side window frame & smoked ballistic glass
        pb.add_box((sx * 1.68, -2.26, 2.66), (0.12, 1.56, 0.80), "Riveted_Gunmetal", bevel=0.02)
        pb.add_box((sx * 1.71, -2.26, 2.66), (0.06, 1.36, 0.62), "Armored_Cab_Glass", bevel=0.01)
        # Door grab handle
        pb.add_cylinder((sx * 1.78, -1.42, 1.55), (sx * 1.78, -1.42, 2.05), 0.028, 0.028, segs=8, mat="Aged_Bronze_Conduit")
        # Tubular armored side-view mirror rig!
        pb.add_pipe([
            (sx * 1.68, -3.38, 2.96),
            (sx * 2.00, -3.48, 2.96),
            (sx * 2.00, -3.48, 2.18),
            (sx * 1.70, -3.38, 2.18),
        ], radius=0.028, segs=8, mat="Riveted_Gunmetal")
        pb.add_box((sx * 1.98, -3.48, 2.58), (0.10, 0.24, 0.56), "Olive_Armor", bevel=0.018)

    # Cab Roof Armor Plaque: Weathered Crimson `team_color` Shield + Sculpted Black Cyborg Fang Emblem!
    pb.add_box((0.0, -2.06, 3.50), (2.28, 2.12, 0.10), "Riveted_Gunmetal", bevel=0.02)
    pb.add_box((0.0, -2.06, 3.55), (2.06, 1.90, 0.08), "team_color", bevel=0.018)
    pb.add_cyborg_fang_emblem(
        center=(0.0, -2.08, 3.59),
        u_dir=(1.0, 0.0, 0.0),
        v_dir=(0.0, 1.0, 0.0),  # Pointing forward along -Y!
        n_dir=(0.0, 0.0, 1.0),
        scale=1.35,
        thickness=0.055,
    )
    # Roof grab rails & twin whip radio antennas on rear corners of cab roof
    for sx in (-1.0, +1.0):
        pb.add_cylinder((sx * 1.38, -2.95, 3.58), (sx * 1.38, -1.10, 3.58), 0.032, 0.032, segs=8, mat="Riveted_Gunmetal")
        for ry in (-2.90, -1.15):
            pb.add_cylinder((sx * 1.38, ry, 3.46), (sx * 1.38, ry, 3.59), 0.034, 0.034, segs=8, mat="Riveted_Gunmetal")
        # Spring-base whip antenna
        pb.add_cylinder((sx * 1.54, -0.96, 3.45), (sx * 1.54, -0.96, 3.68), 0.065, 0.045, segs=8, mat="Rust_Oxide_Iron")
        pb.add_cylinder((sx * 1.54, -0.96, 3.68), (sx * 1.62, -0.82, 5.02), 0.022, 0.008, segs=6, mat="Riveted_Gunmetal")

    # ==================================================================
    # 3. DIESEL-TURBINE GENERATOR DECK, BRONZE PIPING & TWIN EXHAUST STACKS
    # ==================================================================
    # Heavy Riveted Armored Engine / Generator Housing behind Cab (Y: -0.55 .. +2.15, Z: 0.85 .. 3.92)
    pb.add_box((0.0, 0.80, 2.34), (3.26, 2.62, 2.94), "Olive_Armor", bevel=0.05)
    # Upper stepped generator louver cowling
    pb.add_box((0.0, 0.72, 3.98), (2.48, 2.20, 0.44), "Riveted_Gunmetal", bevel=0.035)
    for ly in (-0.10, 0.35, 0.80, 1.25, 1.65):
        pb.add_box((0.0, ly, 4.21), (1.98, 0.22, 0.08), "Olive_Armor", rot=Matrix.Rotation(math.radians(-18.0), 4, "X"), bevel=0.01)

    # Corrugated Side Cooling Louver Bays & Tarnished Copper/Bronze Hydraulic Conduits (Temple of Science DNA!)
    for sx in (-1.0, +1.0):
        # Recessed cooling radiator panel framed in gunmetal
        pb.add_box((sx * 1.64, 0.80, 2.38), (0.12, 2.18, 1.72), "Riveted_Gunmetal", bevel=0.02)
        for vi in range(8):
            vy = -0.10 + vi * 0.258
            pb.add_box((sx * 1.69, vy, 2.38), (0.08, 0.11, 1.50), "Olive_Armor", bevel=0.012)
        # Signature heavy Aged_Bronze_Conduit hydraulic manifold pipe curving over upper flank!
        pb.add_pipe([
            (sx * 1.26, -0.45, 3.68),
            (sx * 1.74, -0.45, 3.68),
            (sx * 1.82, -0.25, 3.55),
            (sx * 1.82,  1.65, 3.55),
            (sx * 1.74,  1.88, 3.40),
            (sx * 1.74,  1.88, 1.65),
            (sx * 1.48,  1.88, 1.45),
        ], radius=0.115, segs=12, mat="Aged_Bronze_Conduit")
        # Pipe clamp collars along bronze conduit
        for cy in (0.15, 0.90, 1.55):
            pb.add_cylinder((sx * 1.82, cy - 0.06, 3.55), (sx * 1.82, cy + 0.06, 3.55), 0.145, 0.145, segs=12, mat="Riveted_Gunmetal")
        # Crimson vertical hazard/faction trim stripe on rear engine corner
        pb.add_box((sx * 1.66, 1.98, 2.38), (0.08, 0.24, 1.68), "team_color", bevel=0.01)

    # Twin Heavy Vertical Diesel Exhaust Stacks with Perforated Bronze Heat Shields & Chrome Tips!
    for sx in (-1.0, +1.0):
        ex = sx * 1.18
        ey = 0.06
        # Inner main steel exhaust flue
        pb.add_cylinder((ex, ey, 2.80), (ex, ey, 4.92), 0.16, 0.16, segs=16, mat="Riveted_Gunmetal")
        # Perforated bronze-aged cylindrical muffler / heat-shield cage
        pb.add_cylinder((ex, ey, 3.25), (ex, ey, 4.50), 0.235, 0.235, segs=16, mat="Aged_Bronze_Conduit")
        for rz in (3.30, 3.68, 4.06, 4.44):
            pb.add_cylinder((ex, ey, rz - 0.03), (ex, ey, rz + 0.03), 0.255, 0.255, segs=16, mat="Riveted_Gunmetal")
        # Machined chrome flared tip & cast-iron angled rain cap!
        pb.add_cylinder((ex, ey, 4.86), (ex, ey, 5.06), 0.165, 0.195, segs=16, mat="Hydraulic_Chrome")
        pb.add_box((ex, ey + 0.04, 5.10), (0.36, 0.36, 0.05), "Rust_Oxide_Iron", rot=Matrix.Rotation(math.radians(18.0), 4, "X"), bevel=0.01)

    # ==================================================================
    # 4. REAR TACTICAL LIGHTBAR GANTRY RACK (supports warehouse_light_* at Y=2.30, Z=5.03!)
    # ==================================================================
    for sx in (-1.0, +1.0):
        pb.add_box((sx * 1.48, 2.30, 3.85), (0.18, 0.24, 2.28), "Riveted_Gunmetal", bevel=0.02)
        pb.add_box((sx * 1.48, 2.02, 4.18), (0.14, 0.72, 0.14), "Riveted_Gunmetal", rot=Matrix.Rotation(math.radians(-38.0), 4, "X"), bevel=0.015)
    # Main horizontal armored beacon shelf at Z = 4.96 (right under warehouse_light_* Z = 5.03!)
    pb.add_box((0.0, 2.30, 4.96), (3.18, 0.56, 0.16), "Olive_Armor", bevel=0.02)
    # Protective upper steel roll-bar framing the 4 lights
    pb.add_pipe([
        (-1.54, 2.30, 5.02),
        (-1.54, 2.30, 5.52),
        ( 1.54, 2.30, 5.52),
        ( 1.54, 2.30, 5.02),
    ], radius=0.045, segs=10, mat="Riveted_Gunmetal")
    # Twin rear work floodlamps illuminating trailer coupling
    for sx in (-1.0, +1.0):
        pb.add_box((sx * 1.15, 2.54, 4.82), (0.28, 0.14, 0.18), "Riveted_Gunmetal", bevel=0.015)
        pb.add_box((sx * 1.15, 2.61, 4.82), (0.20, 0.04, 0.12), "Halogen_Headlamp", bevel=0.008)

    power_unit = pb.build_object(mats, col, parent=root, location=(0.0, -11.50, 1.00))
    objs["warehouse_power_unit"] = power_unit

    # 4 Tactical Status Beacons (exact original names & local locations!)
    light_specs = [
        ("warehouse_light_power", "warning_amber", (-1.05, 2.30, 5.03)),
        ("warehouse_light_cargo", "cargo_signal",  (-0.35, 2.30, 5.03)),
        ("warehouse_light_alert", "sensor_red",    ( 0.35, 2.30, 5.03)),
        ("warehouse_light_aux",   "indicator_aux", ( 1.05, 2.30, 5.03)),
    ]
    for lname, lmat, lloc in light_specs:
        objs[lname] = build_status_light(lname, lmat, mats, col, parent=power_unit, location=lloc)

    # 4 Heavy Off-Road Tractor Wheels (radius 1.00m, exact original names & local locations!)
    wheel_specs = [
        ("warehouse_wheel_FL", +1.0, ( 1.60, -2.50, 0.0)),
        ("warehouse_wheel_FR", -1.0, (-1.60, -2.50, 0.0)),
        ("warehouse_wheel_BL", +1.0, ( 1.60,  1.20, 0.0)),
        ("warehouse_wheel_BR", -1.0, (-1.60,  1.20, 0.0)),
    ]
    for wname, sgn, wloc in wheel_specs:
        objs[wname] = build_heavy_wheel(wname, radius=1.00, side_sign=sgn, mats=mats, col=col, parent=power_unit, location=wloc)

    return objs
