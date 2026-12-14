"""Photorealistic Cyborg Depot Roof Trusses, Sculpted Ballistic Canvas Canopy, Gables & Supply Crates."""

from __future__ import annotations

import math
import bpy
from mathutils import Matrix, Vector as V

from geom_utils import PartBuilder


def _build_ridge(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    root: bpy.types.Object,
) -> bpy.types.Object:
    """Build `warehouse_ridge`: heavy steel box-truss ridge beam with industrial ventilator cowls (f240 loc=(0,0,10.80))."""
    pb = PartBuilder("warehouse_ridge")
    # Main longitudinal top & bottom ridge steel I-beam chords (Y: -8.30 .. +8.30, Z: -0.30 .. +0.32)
    pb.add_box((0.0, 0.0, -0.22), (0.56, 16.56, 0.14), "Riveted_Gunmetal", bevel=0.015)
    pb.add_box((0.0, 0.0,  0.24), (0.64, 16.60, 0.14), "Olive_Armor", bevel=0.018)
    pb.add_box((0.0, 0.0,  0.01), (0.28, 16.50, 0.36), "Riveted_Gunmetal", bevel=0.012)
    # Bolted ridge flashing cap & gusset collars at the 4 rafter bays
    for ry in (-7.20, -2.40, 2.40, 7.20):
        pb.add_box((0.0, ry, 0.02), (0.68, 0.24, 0.56), "Rust_Oxide_Iron", bevel=0.015)
    # 3 Low-Profile Armored Industrial Ridge Exhaust Ventilator Cowls with Aged_Bronze_Conduit caps!
    for vy in (-4.80, 0.0, 4.80):
        pb.add_box((0.0, vy, 0.36), (0.52, 1.32, 0.16), "Riveted_Gunmetal", bevel=0.018)
        pb.add_box((0.0, vy, 0.44), (0.62, 1.44, 0.08), "Aged_Bronze_Conduit", bevel=0.015)
    # End storm flashing caps
    for ey in (-8.26, 8.26):
        pb.add_box((0.0, ey, 0.08), (0.68, 0.12, 0.54), "Rust_Oxide_Iron", bevel=0.012)

    return pb.build_object(mats, col, parent=root, location=(0.0, 0.0, 10.80))


def _build_rafters(
    name: str,
    side_sign: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    root: bpy.types.Object,
) -> bpy.types.Object:
    """Build `warehouse_rafters_L/R`: 4 open-web steel Warren roof trusses + longitudinal purlins (f240 loc=(0,0,10.80))."""
    pb = PartBuilder(name)
    # Slope runs from ridge (0, 0) down to eave (side_sign * 6.90, -4.08)
    dx = side_sign * 6.90
    dz = -4.08
    slope_len = math.hypot(dx, dz)
    # Angle around Y: for side_sign=+1 (L), +X tilts downward (-Z) -> rot_y = +atan2(4.08, 6.90) = +30.6 deg!
    slope_ang = side_sign * math.atan2(-dz, abs(dx))
    rot_s = Matrix.Rotation(slope_ang, 4, "Y")
    t_dir = V((dx, 0.0, dz)).normalized()
    n_dir = V((-side_sign * dz, 0.0, abs(dx))).normalized()  # Upward roof normal

    # 4 Main Open-Web Steel Warren Truss Rafters aligned with perimeter columns (Y = -7.2, -2.4, +2.4, +7.2)
    for ry in (-7.20, -2.40, 2.40, 7.20):
        # Upper chord beam & lower truss chord beam
        p_top = t_dir * (slope_len * 0.5) - n_dir * 0.08
        p_bot = t_dir * (slope_len * 0.5) - n_dir * 0.46
        pb.add_box((p_top.x, ry, p_top.z), (slope_len, 0.22, 0.14), "Olive_Armor", rot=rot_s, bevel=0.012)
        pb.add_box((p_bot.x, ry, p_bot.z), (slope_len * 0.94, 0.18, 0.11), "Riveted_Gunmetal", rot=rot_s, bevel=0.010)
        # Diagonal Warren-truss web struts between upper & lower chords!
        n_bays = 6
        for bi in range(n_bays):
            f0 = 0.05 + bi * (0.90 / n_bays)
            f1 = 0.05 + (bi + 1) * (0.90 / n_bays)
            pa = t_dir * (slope_len * f0) - n_dir * (0.09 if bi % 2 == 0 else 0.45)
            pb_pt = t_dir * (slope_len * f1) - n_dir * (0.45 if bi % 2 == 0 else 0.09)
            pb.add_cylinder((pa.x, ry, pa.z), (pb_pt.x, ry, pb_pt.z), 0.055, 0.055, segs=8, mat="Riveted_Gunmetal")
        # Bolted gusset plates at ridge & eave ends
        pb.add_box((side_sign * 0.35, ry, -0.35), (0.62, 0.26, 0.44), "Rust_Oxide_Iron", bevel=0.012)
        pb.add_box((dx - side_sign * 0.28, ry, dz + 0.14), (0.56, 0.26, 0.40), "Rust_Oxide_Iron", bevel=0.012)

    # 3 Longitudinal Steel Purlins tucked cleanly behind the catenary-sagged canvas inside the truss depth!
    for frac in (0.25, 0.55, 0.85):
        pp = t_dir * (slope_len * frac) - n_dir * 0.32
        pb.add_box((pp.x, 0.0, pp.z), (0.16, 14.55, 0.14), "Riveted_Gunmetal", rot=rot_s, bevel=0.01)

    return pb.build_object(mats, col, parent=root, location=(0.0, 0.0, 10.80))


def _build_tarp_roof(
    name: str,
    side_sign: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    root: bpy.types.Object,
) -> bpy.types.Object:
    """Build `warehouse_tarp_L/R`: catenary-sagged heavy ballistic canvas canopy with seam battens, grommets & Cyborg Fang Crest!
    f240 location = (side_sign * 3.85, 0.0, 8.90).
    In local space: ridge edge at X = -3.85*s, Z = +2.16; eave at X = +3.05*s, Z = -2.02; overhang valance to X = +3.72*s, Z = -2.92.
    """
    pb = PartBuilder(name)
    # Main sloped roof surface runs from ridge (-3.85*s, +2.16) to outer eave lip (+3.72*s, -2.42),
    # then bends gently downward into a reinforced scalloped storm valance down to Z = -3.10!
    x_ridge, z_ridge = -side_sign * 3.85, 2.16
    x_eave, z_eave = side_sign * 3.68, -2.38
    dx = x_eave - x_ridge
    dz = z_eave - z_ridge
    slope_len = math.hypot(dx, dz)
    slope_ang = side_sign * math.atan2(-dz, abs(dx))
    rot_s = Matrix.Rotation(slope_ang, 4, "Y")
    n_roof = V((-side_sign * dz, 0.0, abs(dx))).normalized()  # Outward-upward normal of roof slope!
    t_down = V((dx, 0.0, dz)).normalized()                    # Down-slope direction from ridge to eave

    # 1. Smoothly Catenary-Sagged Heavy Ballistic Canvas Canopy Grid (25 lengthwise x 10 down-slope!)
    # Sags naturally between the 4 structural rafters at Y = -7.2, -2.4, +2.4, +7.2!
    n_y = 25
    n_s = 10
    grid: list[list[V]] = []
    for iy in range(n_y):
        y = -8.28 + iy * (16.56 / (n_y - 1))
        # Distance to nearest structural rafter determines realistic canvas catenary droop!
        d_raf = min(abs(y - ry) for ry in (-7.20, -2.40, 2.40, 7.20))
        bay_sag = math.sin(min(1.0, d_raf / 2.40) * math.pi * 0.5)
        row: list[V] = []
        for is_idx in range(n_s):
            fs = is_idx / (n_s - 1)
            if fs <= 0.88:
                u = fs / 0.88
                px = x_ridge + dx * u
                pz = z_ridge + dz * u
                # Natural heavy-canvas catenary tension droop mid-slope & between structural rafters!
                droop = 0.22 * bay_sag * math.sin(u * math.pi)
                p = V((px, y, pz)) - n_roof * droop
            else:
                # Hanging reinforced storm valance skirt draping cleanly below eave lip with subtle scallop!
                v_drop = (fs - 0.88) / 0.12
                scallop = 0.10 * math.sin(min(1.0, d_raf / 2.40) * math.pi * 0.5)
                px = x_eave + side_sign * (0.04 * v_drop)
                pz = z_eave - v_drop * (0.62 - scallop)
                p = V((px, y, pz))
            row.append(p)
        grid.append(row)

    # Order grid consistently so outward normal always points up/outward for both L and R!
    if side_sign < 0:
        grid = [list(reversed(r)) for r in grid]
    pb.add_sculpted_sheet(grid, thickness=0.09, normal_dir=n_roof, mat="Ballistic_Canvas_Tarp", smooth=True)

    # 2. Raised Stitched Seam Battens, Tension Straps & Bolted Metal Clamps right over the 4 structural rafters!
    for ry in (-7.20, -2.40, 2.40, 7.20):
        mid_p = V((0.5 * (x_ridge + x_eave), ry, 0.5 * (z_ridge + z_eave))) + n_roof * 0.04
        pb.add_box(mid_p, (slope_len * 0.99, 0.20, 0.08), "Riveted_Gunmetal", rot=rot_s, bevel=0.015)
        # Bolted aged-bronze tension buckles along each batten!
        for fu in (0.18, 0.50, 0.82):
            bp = V((x_ridge + dx * fu, ry, z_ridge + dz * fu)) + n_roof * 0.08
            pb.add_box(bp, (0.34, 0.28, 0.08), "Rust_Oxide_Iron", rot=rot_s, bevel=0.012)
            pb.add_box(bp + n_roof * 0.04, (0.16, 0.18, 0.04), "Aged_Bronze_Conduit", rot=rot_s, bevel=0.008)

    # 3. Reinforced Crimson `team_color` Tactical Border Stripes near Front & Rear Gable Edges (Y = ±7.82)!
    for ey in (-7.82, 7.82):
        ep = V((0.5 * (x_ridge + x_eave), ey, 0.5 * (z_ridge + z_eave))) + n_roof * 0.035
        pb.add_box(ep, (slope_len * 0.99, 0.68, 0.07), "team_color", rot=rot_s, bevel=0.012)

    # 4. Eave Tensioning Rod, Brass Grommet Rings & Vertical Tie-Down Straps along the Valance!
    pb.add_cylinder((x_eave + side_sign * 0.04, -8.25, z_eave - 0.10), (x_eave + side_sign * 0.04, 8.25, z_eave - 0.10), 0.055, 0.055, segs=10, mat="Riveted_Gunmetal")
    for gy in (-7.20, -4.80, -2.40, 0.0, 2.40, 4.80, 7.20):
        pb.add_box((x_eave + side_sign * 0.05, gy, z_eave - 0.34), (0.08, 0.16, 0.54), "Rust_Oxide_Iron", bevel=0.01)
        pb.add_cylinder((x_eave + side_sign * 0.01, gy, z_eave - 0.52), (x_eave + side_sign * 0.10, gy, z_eave - 0.52), 0.06, 0.06, segs=10, mat="Aged_Bronze_Conduit")

    # 5. Bold Weathered Crimson `team_color` Tactical Crest Patch + Sculpted Black Cyborg Fang Emblem on BOTH Roof Slopes!
    # Centered cleanly on the middle bay (Y = 0.0, mid-slope u = 0.50)!
    em_c = V((x_ridge + dx * 0.50, 0.0, z_ridge + dz * 0.50)) + n_roof * 0.035
    pb.add_box(em_c, (3.40, 4.10, 0.06), "Riveted_Gunmetal", rot=rot_s, bevel=0.015)
    pb.add_box(em_c + n_roof * 0.03, (3.12, 3.78, 0.055), "team_color", rot=rot_s, bevel=0.015)
    # Orient emblem upright looking at the roof from the side (point down toward eave, wings spanning along Y!)
    pb.add_cyborg_fang_emblem(
        center=em_c + n_roof * 0.065,
        u_dir=(0.0, -side_sign, 0.0),
        v_dir=(-t_down.x, -t_down.y, -t_down.z),  # Top of crest toward ridge, fang tip pointing down toward eave!
        n_dir=n_roof,
        scale=2.75,
        thickness=0.075,
    )

    return pb.build_object(mats, col, parent=root, location=(side_sign * 3.85, 0.0, 8.90))


def _build_gable(
    name: str,
    y_loc: float,
    out_sign: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    root: bpy.types.Object,
) -> bpy.types.Object:
    """Build `warehouse_tarp_gable_F/B`: tensioned ballistic canvas gable wall with steel framing, louvers & crimson ID plate.
    out_sign = -1.0 for Front (-Y), +1.0 for Back (+Y).
    f240 loc = (0.0, -8.30 / +8.20, 7.50), local X:[-7.65..7.65], Z:[-0.78..3.58].
    """
    pb = PartBuilder(name)
    # Triangular heavy canvas gable panel extruded in Y
    gable_poly = [
        (-7.58, -0.74),
        ( 7.58, -0.74),
        ( 0.00,  3.56),
    ]
    # Poly2d is in X-Z -> rotate +90 deg around X so local Z maps to -Y (depth along Y)!
    rot_xz = Matrix.Rotation(math.radians(90.0), 4, "X")
    pb.add_prism(gable_poly, -0.07, 0.07, "Ballistic_Canvas_Tarp", rot=rot_xz, smooth=False)

    # Heavy bolted steel lower horizontal gable tie-beam & angled verge trim rails
    pb.add_box((0.0, 0.0, -0.72), (15.20, 0.20, 0.18), "Riveted_Gunmetal", bevel=0.015)
    for sx in (-1.0, +1.0):
        vx0, vz0 = 0.0, 3.54
        vx1, vz1 = sx * 7.58, -0.74
        vlen = math.hypot(vx1 - vx0, vz1 - vz0)
        vang = sx * math.atan2(vz0 - vz1, abs(vx1 - vx0))
        pb.add_box((0.5 * (vx0 + vx1), 0.0, 0.5 * (vz0 + vz1)), (vlen, 0.22, 0.18), "Riveted_Gunmetal", rot=Matrix.Rotation(vang, 4, "Y"), bevel=0.015)

    # Vertical stitched canvas reinforcement ribs
    for rx in (-4.80, -2.40, 2.40, 4.80):
        z_top = 3.50 - abs(rx) * (4.24 / 7.58)
        h = max(0.30, z_top - (-0.70))
        pb.add_box((rx, out_sign * 0.07, -0.70 + h * 0.5), (0.14, 0.07, h), "Riveted_Gunmetal", bevel=0.01)

    # Recessed Armored Gable Exhaust Louver & Riveted Crimson `team_color` Tactical ID Plaque!
    pb.add_box((0.0, out_sign * 0.08, 1.38), (3.10, 0.14, 1.48), "Riveted_Gunmetal", bevel=0.02)
    pb.add_box((0.0, out_sign * 0.12, 1.38), (2.78, 0.09, 1.18), "team_color", bevel=0.015)
    # Sculpted steel reinforcement bars & rivets across gable ID plate so it reads as armored logistics signage!
    pb.add_box((0.0, out_sign * 0.16, 1.38), (2.72, 0.05, 0.10), "Riveted_Gunmetal", bevel=0.01)
    pb.add_cyborg_fang_emblem(
        center=(0.0, out_sign * 0.175, 1.44),
        u_dir=(-out_sign, 0.0, 0.0),
        v_dir=(0.0, 0.0, 1.0),
        n_dir=(0.0, out_sign, 0.0),
        scale=0.95,
        thickness=0.04,
    )
    pb.add_rivet_line((-1.32, out_sign * 0.165, 1.88), (1.32, out_sign * 0.165, 1.88), 7, 0.028, (0, out_sign, 0))
    pb.add_rivet_line((-1.32, out_sign * 0.165, 0.88), (1.32, out_sign * 0.165, 0.88), 7, 0.028, (0, out_sign, 0))
    # Recessed horizontal louver vent hood above the crimson plaque
    pb.add_box((0.0, out_sign * 0.10, 2.52), (1.84, 0.18, 0.64), "Riveted_Gunmetal", bevel=0.018)
    for li in range(4):
        lz = 2.30 + li * 0.145
        pb.add_box((0.0, out_sign * 0.18, lz), (1.62, 0.09, 0.055), "Olive_Armor", rot=Matrix.Rotation(out_sign * math.radians(24.0), 4, "X"), bevel=0.008)
    # Subtle exterior gable spotlight lamp right beneath peak
    pb.add_box((0.0, out_sign * 0.14, 3.04), (0.56, 0.14, 0.14), "Riveted_Gunmetal", bevel=0.012)
    pb.add_box((0.0, out_sign * 0.20, 3.04), (0.42, 0.04, 0.08), "warning_amber", bevel=0.006)

    return pb.build_object(mats, col, parent=root, location=(0.0, y_loc, 7.50))


def _build_tarp_roll(
    name: str,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    deck: bpy.types.Object,
    location: tuple[float, float, float],
) -> bpy.types.Object:
    """Build `hauler_tarp_roll_L/R`: bundled ballistic canvas roll with steel ratchet straps inside closed truck."""
    pb = PartBuilder(name)
    # Main cylindrical rolled canvas bundle (local Y: -6.90 .. +7.60, radius ~0.68m)
    pb.add_cylinder((0.0, -6.85, 0.0), (0.0, 7.55, 0.0), 0.68, 0.68, segs=20, mat="Ballistic_Canvas_Tarp", smooth=True)
    # Steel core winding rod protruding slightly at ends
    pb.add_cylinder((0.0, -7.02, 0.0), (0.0, 7.72, 0.0), 0.14, 0.14, segs=12, mat="Riveted_Gunmetal")
    # 7 Heavy cinched retaining straps with bronze buckles
    for sy in (-6.0, -3.8, -1.6, 0.6, 2.8, 5.0, 6.8):
        pb.add_cylinder((0.0, sy - 0.09, 0.0), (0.0, sy + 0.09, 0.0), 0.715, 0.715, segs=20, mat="Riveted_Gunmetal")
        pb.add_box((0.0, sy, 0.72), (0.24, 0.22, 0.08), "Aged_Bronze_Conduit", bevel=0.01)

    return pb.build_object(mats, col, parent=deck, location=location)


def _build_supply_crate(
    name: str,
    is_tarped: bool,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    deck: bpy.types.Object,
    location: tuple[float, float, float],
) -> bpy.types.Object:
    """Build one of the 16 detailed military supply crates (`local_bb: X[-1.08..1.08], Y[-1.08..1.08], Z[0.0..1.86]`)."""
    pb = PartBuilder(name)

    # 1. Heavy Slatted Timber/Steel Pallet Skid Base with Forklift Pockets (Z: 0.0 .. 0.24)
    pb.add_box((0.0, 0.0, 0.21), (2.12, 2.12, 0.07), "Crate_Timber_Pallet", bevel=0.01)
    for sx in (-0.94, 0.0, 0.94):
        pb.add_box((sx, 0.0, 0.09), (0.22, 2.10, 0.18), "Crate_Timber_Pallet", bevel=0.012)

    if not is_tarped:
        # Type A: Heavy Armored Industrial Munitions / Iron Supply Container!
        pb.add_box((0.0, 0.0, 1.04), (1.98, 1.98, 1.56), "Olive_Armor", bevel=0.035)
        # Corrugated vertical armor ribs on all 4 sides
        for ri in (-0.62, -0.21, 0.21, 0.62):
            pb.add_box((ri, 0.0, 1.04), (0.14, 2.04, 1.32), "Olive_Armor", bevel=0.012)
            pb.add_box((0.0, ri, 1.04), (2.04, 0.14, 1.32), "Olive_Armor", bevel=0.012)
        # Heavy Bolted Cast-Iron Corner Bumper Posts & Top/Bottom Collar Frames!
        for sx in (-0.98, 0.98):
            for sy in (-0.98, 0.98):
                pb.add_box((sx, sy, 1.04), (0.20, 0.20, 1.62), "Riveted_Gunmetal", bevel=0.02)
        pb.add_box((0.0, 0.0, 1.79), (2.14, 2.14, 0.14), "Riveted_Gunmetal", bevel=0.02)
        pb.add_box((0.0, 0.0, 0.30), (2.12, 2.12, 0.12), "Riveted_Gunmetal", bevel=0.018)
        # Central recessed weathered crimson `team_color` logistics band + bronze latch clasps!
        pb.add_box((0.0, 0.0, 1.04), (2.08, 2.08, 0.24), "team_color", bevel=0.01)
        for sx in (-1.04, 1.04):
            pb.add_box((sx, -0.45, 1.52), (0.08, 0.14, 0.26), "Aged_Bronze_Conduit", bevel=0.01)
            pb.add_box((sx,  0.45, 1.52), (0.08, 0.14, 0.26), "Aged_Bronze_Conduit", bevel=0.01)
        # Top stacking alignment pads
        for sx in (-0.76, 0.76):
            for sy in (-0.76, 0.76):
                pb.add_box((sx, sy, 1.84), (0.28, 0.28, 0.06), "Rust_Oxide_Iron", bevel=0.01)
    else:
        # Type B: Tarped Field-Supply Cargo Pallet with Sculpted Creased Ballistic Tarp & Criss-Cross Ratchet Straps!
        # Slightly beveled organic stacked cargo core wrapped in heavy waterproof canvas
        pb.add_box((0.0, 0.0, 1.04), (2.06, 2.02, 1.58), "Ballistic_Canvas_Tarp", bevel=0.14, bevel_segs=3, smooth=True)
        # Subtle sculpted tarp fold ridges along sides
        for rz in (0.62, 1.04, 1.46):
            pb.add_box((0.0, 0.0, rz), (2.10, 2.06, 0.07), "Ballistic_Canvas_Tarp", bevel=0.025, smooth=True)
        # Criss-cross heavy gunmetal ratchet lashing straps & aged-bronze tension buckles!
        for off in (-0.54, 0.54):
            pb.add_box((off, 0.0, 1.04), (0.12, 2.12, 1.66), "Riveted_Gunmetal", bevel=0.012)
            pb.add_box((0.0, off, 1.04), (2.14, 0.12, 1.66), "Riveted_Gunmetal", bevel=0.012)
            pb.add_box((off, 1.06, 0.88), (0.18, 0.08, 0.22), "Aged_Bronze_Conduit", bevel=0.01)
            pb.add_box((off, -1.06, 0.88), (0.18, 0.08, 0.22), "Aged_Bronze_Conduit", bevel=0.01)

    return pb.build_object(mats, col, parent=deck, location=location)


def build_canopy_and_crates(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    root: bpy.types.Object,
    deck: bpy.types.Object,
) -> dict[str, bpy.types.Object]:
    """Build ridge truss, rafters, sculpted ballistic canopy tarps, gables, stowed tarp rolls, and all 16 crates."""
    objs: dict[str, bpy.types.Object] = {}

    objs["warehouse_ridge"] = _build_ridge(mats, col, root)
    objs["warehouse_rafters_L"] = _build_rafters("warehouse_rafters_L", +1.0, mats, col, root)
    objs["warehouse_rafters_R"] = _build_rafters("warehouse_rafters_R", -1.0, mats, col, root)
    objs["warehouse_tarp_L"] = _build_tarp_roof("warehouse_tarp_L", +1.0, mats, col, root)
    objs["warehouse_tarp_R"] = _build_tarp_roof("warehouse_tarp_R", -1.0, mats, col, root)
    objs["warehouse_tarp_gable_F"] = _build_gable("warehouse_tarp_gable_F", -8.30, -1.0, mats, col, root)
    objs["warehouse_tarp_gable_B"] = _build_gable("warehouse_tarp_gable_B",  8.20, +1.0, mats, col, root)

    objs["hauler_tarp_roll_L"] = _build_tarp_roll("hauler_tarp_roll_L", mats, col, deck, ( 1.20, 0.0, 1.76))
    objs["hauler_tarp_roll_R"] = _build_tarp_roll("hauler_tarp_roll_R", mats, col, deck, (-1.20, 0.0, 1.76))

    # Exact 16 supply crate positions & types from Depot.blend!
    crate_specs = [
        ("warehouse_crate_01", False, ( 4.60, -5.60, 1.00)),
        ("warehouse_crate_02", False, ( 4.60, -5.60, 2.90)),
        ("warehouse_crate_03", True,  ( 4.60, -3.20, 1.00)),
        ("warehouse_crate_04", False, ( 4.60,  3.40, 1.00)),
        ("warehouse_crate_05", False, ( 4.60,  3.40, 2.90)),
        ("warehouse_crate_06", False, ( 4.60,  5.80, 1.00)),
        ("warehouse_crate_07", True,  ( 4.60,  5.80, 2.90)),
        ("warehouse_crate_08", False, (-4.60, -5.60, 1.00)),
        ("warehouse_crate_09", False, (-4.60, -3.20, 1.00)),
        ("warehouse_crate_10", True,  (-4.60, -3.20, 2.90)),
        ("warehouse_crate_11", True,  (-4.60,  3.40, 1.00)),
        ("warehouse_crate_12", False, (-4.60,  5.80, 1.00)),
        ("warehouse_crate_13", False, (-4.60,  5.80, 2.90)),
        ("warehouse_crate_14", False, ( 2.80,  0.40, 1.00)),
        ("warehouse_crate_15", False, (-2.80,  0.40, 1.00)),
        ("warehouse_crate_16", False, (-2.80,  0.40, 2.90)),
    ]
    for cname, is_tarped, cloc in crate_specs:
        objs[cname] = _build_supply_crate(cname, is_tarped, mats, col, deck, cloc)

    return objs
