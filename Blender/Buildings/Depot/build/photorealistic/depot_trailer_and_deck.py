"""Photorealistic Cyborg Depot Trailer Chassis, Folding Armored Wings, Ramp, Jacks, Columns & Masts."""

from __future__ import annotations

import math
import bpy
from mathutils import Matrix, Vector as V

from geom_utils import PartBuilder
from depot_tractor_and_wheels import build_heavy_wheel


def _build_deck(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    root: bpy.types.Object,
) -> bpy.types.Object:
    """Build `warehouse_deck`: heavy welded steel I-beam chassis, hydraulic power pack, bogie & treadplate deck."""
    pb = PartBuilder("warehouse_deck")

    # 1. Main Structural Steel Deck Slab (top walking surface at local Z = +1.00, world Z = 2.10!)
    pb.add_box((0.0, -0.04, 0.84), (3.96, 16.06, 0.32), "Riveted_Gunmetal", bevel=0.025)
    pb.add_box((0.0, -0.04, 1.00), (3.78, 15.86, 0.05), "Deck_Treadplate", bevel=0.01)
    # Recessed longitudinal cargo pallet guide rails & lashing tracks on deck surface
    for rx in (-1.35, -0.45, 0.45, 1.35):
        pb.add_box((rx, 0.0, 1.035), (0.12, 15.50, 0.03), "Riveted_Gunmetal", bevel=0.006)
    # 3 Bolted Base Collars for the central telescoping masts (Y = -7.2, 0.0, +7.2)
    for my in (-7.20, 0.0, 7.20):
        pb.add_box((0.0, my, 1.04), (1.18, 1.28, 0.08), "Rust_Oxide_Iron", bevel=0.018)

    # Heavy Forged Steel Wing-Hinge Knuckles along X = ±1.98, Z = +0.95 (where L1/R1 fold out!)
    for sx in (-1.0, +1.0):
        for hy in (-7.20, -4.80, -2.40, 0.0, 2.40, 4.80, 7.20):
            pb.add_cylinder((sx * 1.98, hy - 0.28, 0.96), (sx * 1.98, hy + 0.28, 0.96), 0.105, 0.105, segs=12, mat="Rust_Oxide_Iron")
            pb.add_cylinder((sx * 1.98, hy - 0.34, 0.96), (sx * 1.98, hy + 0.34, 0.96), 0.055, 0.055, segs=10, mat="Aged_Bronze_Conduit")

    # 2. Twin Longitudinal Heavy I-Beam Chassis Spines underneath deck (Y: -7.90 .. +7.85)
    for sx in (-1.0, +1.0):
        pb.add_box((sx * 0.88, -0.05, 0.30), (0.24, 15.70, 0.78), "Riveted_Gunmetal", bevel=0.02)
        pb.add_box((sx * 0.88, -0.05, -0.07), (0.44, 15.65, 0.10), "Riveted_Gunmetal", bevel=0.015)
    for cy in (-7.40, -5.20, -2.80, -0.40, 1.80, 4.50, 7.20):
        pb.add_box((0.0, cy, 0.34), (1.76, 0.22, 0.62), "Riveted_Gunmetal", bevel=0.015)

    # 3. Kingpin Coupling Plate & Front Gooseneck Under-Chassis (Y: -8.0 .. -5.6)
    pb.add_box((0.0, -7.25, 0.18), (1.96, 1.60, 0.28), "Rust_Oxide_Iron", bevel=0.02)
    pb.add_cylinder((0.0, -7.65, -0.18), (0.0, -7.65, 0.12), 0.14, 0.14, segs=14, mat="Hydraulic_Chrome")
    # Retracted Front Landing Gear Support Legs (Y = -4.60, stowed cleanly up tight under chassis in transit!)
    for sx in (-1.0, +1.0):
        pb.add_box((sx * 1.24, -4.60, 0.18), (0.24, 0.26, 0.82), "Riveted_Gunmetal", bevel=0.02)
        pb.add_box((sx * 1.24, -4.60, -0.26), (0.44, 0.52, 0.10), "Rust_Oxide_Iron", bevel=0.015)
        pb.add_cylinder((sx * 1.24, -4.60, -0.05), (sx * 0.90, -3.85, 0.58), 0.052, 0.052, segs=8, mat="Riveted_Gunmetal")
    pb.add_cylinder((-1.24, -4.60, 0.12), (1.24, -4.60, 0.12), 0.055, 0.055, segs=8, mat="Aged_Bronze_Conduit")

    # 4. Under-Deck Hydraulic Power Pack, Pressurized Bronze Tanks & Storage Lockers (Y: -3.20 .. +1.60)
    for sx in (-1.0, +1.0):
        # Pressurized cylindrical hydraulic fluid tank with tarnished bronze end-caps & feed pipes
        pb.add_cylinder((sx * 1.36, -2.50, 0.18), (sx * 1.36, -0.40, 0.18), 0.36, 0.36, segs=18, mat="Olive_Armor")
        for ty in (-2.30, -1.45, -0.60):
            pb.add_cylinder((sx * 1.36, ty - 0.04, 0.18), (sx * 1.36, ty + 0.04, 0.18), 0.385, 0.385, segs=18, mat="Aged_Bronze_Conduit")
        pb.add_pipe([
            (sx * 1.36, -0.40, 0.32),
            (sx * 1.36,  0.10, 0.32),
            (sx * 1.36,  0.10, 0.72),
        ], radius=0.065, segs=10, mat="Aged_Bronze_Conduit")
        # Armored under-deck tool & spare-part locker
        pb.add_box((sx * 1.44, 0.85, 0.26), (0.84, 1.48, 0.74), "Olive_Armor", bevel=0.025)
        pb.add_box((sx * 1.87, 0.85, 0.26), (0.04, 1.24, 0.54), "Riveted_Gunmetal", bevel=0.01)
        # Amber side marker under-rail lamp
        pb.add_box((sx * 1.94, -1.45, 0.74), (0.08, 0.34, 0.12), "warning_amber", bevel=0.01)

    # 5. Tandem Rear Suspension Bogie, Axles (Y = 3.40 & 5.60, Z = -0.25) & Rear Underride Bumper!
    for ay in (3.40, 5.60):
        pb.add_cylinder((-1.25, ay, -0.25), (1.25, ay, -0.25), 0.15, 0.15, segs=14, mat="Riveted_Gunmetal")
        for sx in (-1.0, +1.0):
            pb.add_box((sx * 0.96, ay, -0.02), (0.16, 1.32, 0.16), "Rust_Oxide_Iron", bevel=0.015)
            pb.add_cylinder((sx * 1.12, ay - 0.24, -0.22), (sx * 1.00, ay - 0.16, 0.45), 0.048, 0.048, segs=8, mat="Hydraulic_Chrome")
    # Heavy Rear Underride Bumper, Mudflaps & Hazard Trim (Y = +7.82)
    pb.add_box((0.0, 7.82, -0.18), (3.86, 0.24, 0.38), "Riveted_Gunmetal", bevel=0.02)
    for sx in (-1.0, +1.0):
        pb.add_box((sx * 1.54, 7.93, -0.18), (0.72, 0.06, 0.30), "Hazard_Stripes", bevel=0.01)
        pb.add_box((sx * 1.45, 6.72, -0.35), (0.86, 0.06, 0.84), "Vulcanized_Tire_Rubber", bevel=0.01)
        # Rear twin tail-lamp clusters
        pb.add_box((sx * 1.62, 7.96, 0.56), (0.48, 0.08, 0.18), "Riveted_Gunmetal", bevel=0.012)
        pb.add_box((sx * 1.62, 8.00, 0.56), (0.36, 0.04, 0.11), "sensor_red", bevel=0.008)

    return pb.build_object(mats, col, parent=root, location=(0.0, 0.0, 1.10))


def _build_bulkhead(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    deck: bpy.types.Object,
) -> bpy.types.Object:
    """Build `warehouse_bulkhead`: armored front trailer wall with crimson header, bronze hydraulic manifold & ladder."""
    pb = PartBuilder("warehouse_bulkhead")
    # Main ribbed steel front bulkhead wall (local X:-2..2, Y:-0.19..0.06, Z:0..3.40)
    pb.add_box((0.0, -0.06, 1.70), (3.96, 0.22, 3.38), "Olive_Armor", bevel=0.025)
    # Heavy vertical structural ribs
    for rx in (-1.88, -1.00, 0.0, 1.00, 1.88):
        pb.add_box((rx, -0.16, 1.70), (0.16, 0.12, 3.36), "Riveted_Gunmetal", bevel=0.015)
    # Crimson tactical header band on upper bulkhead
    pb.add_box((0.0, -0.17, 2.98), (3.52, 0.08, 0.56), "team_color", bevel=0.015)
    # Aged Bronze Hydraulic Distribution Manifold feeding the unfolding wings!
    pb.add_box((0.0, -0.18, 1.35), (1.10, 0.16, 0.52), "Riveted_Gunmetal", bevel=0.02)
    for sz in (1.22, 1.48):
        pb.add_cylinder((-1.78, -0.20, sz), (1.78, -0.20, sz), 0.052, 0.052, segs=10, mat="Aged_Bronze_Conduit")
    # Upper corner amber marker lights
    for sx in (-1.0, +1.0):
        pb.add_box((sx * 1.72, -0.19, 3.24), (0.28, 0.08, 0.14), "warning_amber", bevel=0.01)
    # Interior maintenance steel ladder on +Y face (visible inside deployed warehouse!)
    for sx in (-0.36, +0.36):
        pb.add_cylinder((sx, 0.06, 0.15), (sx, 0.06, 3.25), 0.032, 0.032, segs=8, mat="Riveted_Gunmetal")
    for ri in range(8):
        rz = 0.38 + ri * 0.38
        pb.add_cylinder((-0.36, 0.06, rz), (0.36, 0.06, rz), 0.022, 0.022, segs=8, mat="Riveted_Gunmetal")

    return pb.build_object(mats, col, parent=deck, location=(0.0, -8.00, 1.00))


def _build_ramp(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    deck: bpy.types.Object,
) -> bpy.types.Object:
    """Build `warehouse_ramp`: dual-purpose rear armored truck tailgate (Frame 1) & loading ramp (Frame 240)."""
    pb = PartBuilder("warehouse_ramp")
    # Ramp spans from hinge (0, 0, 0) down to ground toe (0, 2.80, -1.92): underside kisses Z = 0.0 cleanly!
    ramp_len = math.hypot(2.80, 1.92)
    ramp_ang = math.atan2(-1.92, 2.80)
    rot_r = Matrix.Rotation(ramp_ang, 4, "X")
    # Midpoint along slope
    mid = V((0.0, 2.80 * 0.5, -1.92 * 0.5))
    n_top = V((0.0, -math.sin(ramp_ang), math.cos(ramp_ang))).normalized()  # Driving top surface normal (faces UP at f240!)
    t_dir = V((0.0, math.cos(ramp_ang), math.sin(ramp_ang))).normalized()   # Along ramp toward ground toe

    # Main heavy steel ramp structural core slab
    pb.add_box(mid - n_top * 0.12, (3.96, ramp_len, 0.24), "Riveted_Gunmetal", rot=rot_r, bevel=0.025)
    # TOP DRIVING SURFACE (+n_top, exposed at Frame 240!): diamond treadplate + 9 steel traction cleats + side wheel curbs!
    pb.add_box(mid + n_top * 0.01, (3.62, ramp_len - 0.16, 0.05), "Deck_Treadplate", rot=rot_r, bevel=0.008)
    for ci in range(9):
        frac = -0.44 + ci * (0.88 / 8.0)
        p_c = mid + t_dir * (frac * ramp_len) + n_top * 0.048
        pb.add_box(p_c, (3.44, 0.09, 0.045), "Rust_Oxide_Iron", rot=rot_r, bevel=0.008)
    for sx in (-1.0, +1.0):
        # Raised side wheel-guide curbs with hazard striping
        pb.add_box(mid + V((sx * 1.88, 0.0, 0.0)) + n_top * 0.06, (0.20, ramp_len - 0.08, 0.14), "Hazard_Stripes", rot=rot_r, bevel=0.015)

    # BOTTOM / REAR ARMORED DOOR FACE (-n_top, exposed as REAR OF TRUCK at Frame 1!):
    # Twin recessed armored rear door leaves, crimson tactical fascia band, vertical cam-lock rods!
    for sx in (-1.0, +1.0):
        pb.add_box(mid + V((sx * 0.94, 0.0, 0.0)) - n_top * 0.25, (1.76, ramp_len - 0.34, 0.06), "Olive_Armor", rot=rot_r, bevel=0.015)
        # Vertical heavy cam-lock locking rods along the rear doors
        p_r0 = mid + V((sx * 0.36, 0.0, 0.0)) - t_dir * (ramp_len * 0.44) - n_top * 0.30
        p_r1 = mid + V((sx * 0.36, 0.0, 0.0)) + t_dir * (ramp_len * 0.44) - n_top * 0.30
        pb.add_cylinder(p_r0, p_r1, 0.036, 0.036, segs=8, mat="Hydraulic_Chrome")
    # Crimson `team_color` upper door band (sits near top of rear truck face at Frame 1!)
    pb.add_box(mid + t_dir * (ramp_len * 0.30) - n_top * 0.28, (3.62, 0.62, 0.06), "team_color", rot=rot_r, bevel=0.012)
    # Hazard-striped lower toe plate
    pb.add_box(mid + t_dir * (ramp_len * 0.44) - n_top * 0.24, (3.88, 0.34, 0.10), "Hazard_Stripes", rot=rot_r, bevel=0.012)

    # Heavy Forged Hinge Knuckles at (0, 0, 0)
    for hx in (-1.65, -0.55, 0.55, 1.65):
        pb.add_cylinder((hx - 0.18, 0.0, 0.0), (hx + 0.18, 0.0, 0.0), 0.11, 0.11, segs=12, mat="Rust_Oxide_Iron")

    return pb.build_object(mats, col, parent=deck, location=(0.0, 8.00, 1.00))


def _build_floor_inner_wing(
    name: str,
    side_sign: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    deck: bpy.types.Object,
) -> bpy.types.Object:
    """Build `warehouse_floor_L1` / `R1`:
    - Local +Z = Deployed Warehouse Inner Floor Deck (Frame 240)
    - Local -Z = Closed Depot Truck Exterior Armored Side Wall with Cyborg Fang Crest (Frame 1)!
    side_sign = +1.0 for L1 (X: 0..+3.40), -1.0 for R1 (X: -3.40..0).
    """
    pb = PartBuilder(name)
    cx = side_sign * 1.70

    # 1. Structural Steel Box-Girder Wing Core (X: 0..3.40*s, Y: -8.06..8.06, Z: -0.34..+0.02)
    pb.add_box((cx, 0.0, -0.16), (3.42, 16.12, 0.34), "Riveted_Gunmetal", bevel=0.022)

    # 2. TOP FACE (+Z) — Deployed Warehouse Inner Floor Deck!
    pb.add_box((cx, 0.0, 0.03), (3.24, 15.86, 0.06), "Deck_Treadplate", bevel=0.01)
    # Recessed floor bay divider strips & pallet tie-down rails
    for fy in (-7.90, -3.95, 0.0, 3.95, 7.90):
        pb.add_box((cx, fy, 0.055), (3.34, 0.14, 0.04), "Riveted_Gunmetal", bevel=0.008)
    for fx in (0.75, 2.65):
        pb.add_box((side_sign * fx, 0.0, 0.055), (0.14, 15.60, 0.035), "Rust_Oxide_Iron", bevel=0.006)
    # Safety yellow-black lane trim along outer hinge joint
    pb.add_box((side_sign * 3.24, 0.0, 0.055), (0.20, 15.70, 0.035), "Hazard_Stripes", bevel=0.006)

    # 3. BOTTOM FACE (-Z) — Closed Depot Truck Exterior Armored Side Wall (Frame 1)!
    # Remember: at Frame 1, X_local = 0 is BOTTOM of trailer wall, X_local = 3.40 is TOP of trailer wall!
    # Main Olive_Armor armored exterior skin divided into 4 heavy bolted cargo wall bays!
    pb.add_box((cx, 0.0, -0.35), (3.32, 16.00, 0.08), "Olive_Armor", bevel=0.018)
    # Heavy vertical structural armor ribs framing the 4 bays (along X_local!)
    for ry in (-7.92, -4.40, -2.10, 2.10, 4.40, 7.92):
        pb.add_box((cx, ry, -0.43), (3.36, 0.24, 0.14), "Riveted_Gunmetal", bevel=0.02)
        pb.add_rivet_line((side_sign * 0.30, ry, -0.50), (side_sign * 3.10, ry, -0.50), 6, 0.028, (0, 0, -1))
    # Recessed corrugated armored side locker bays (front & rear outer bays Y in [-7.6..-4.6], [+4.6..+7.6])
    for by in (-6.16, 6.16):
        pb.add_box((side_sign * 1.48, by, -0.40), (2.05, 2.86, 0.08), "Riveted_Gunmetal", bevel=0.015)
        for ci in range(7):
            cy = by - 1.14 + ci * 0.38
            pb.add_box((side_sign * 1.48, cy, -0.44), (1.84, 0.18, 0.06), "Olive_Armor", bevel=0.01)
    # Mid flanking armor bays (Y in [-4.2..-2.25] & [+2.25..+4.2]) with recessed louvered vents & bronze conduits!
    for by in (-3.25, 3.25):
        pb.add_box((side_sign * 1.48, by, -0.40), (2.02, 1.80, 0.08), "Riveted_Gunmetal", bevel=0.015)
        for li in range(5):
            lx = side_sign * (0.78 + li * 0.35)
            pb.add_box((lx, by, -0.45), (0.14, 1.54, 0.06), "Olive_Armor", bevel=0.01)

    # Upper Crimson `team_color` Tactical Armor Stripe running full length of trailer flank (X_local: 2.66..3.22)!
    pb.add_box((side_sign * 2.94, 0.0, -0.42), (0.56, 15.64, 0.08), "team_color", bevel=0.015)
    # Heavy lower armored rub-rail & recessed amber side marker lamps (X_local: 0.14..0.40)
    pb.add_box((side_sign * 0.24, 0.0, -0.44), (0.34, 15.90, 0.14), "Riveted_Gunmetal", bevel=0.02)
    for my in (-6.20, -2.10, 2.10, 6.20):
        pb.add_box((side_sign * 0.24, my, -0.52), (0.14, 0.36, 0.06), "warning_amber", bevel=0.01)
    # Aged-bronze hydraulic power rail running cleanly below the crimson header
    pb.add_cylinder((side_sign * 2.54, -7.70, -0.45), (side_sign * 2.54, 7.70, -0.45), 0.055, 0.055, segs=10, mat="Aged_Bronze_Conduit")

    # Central Raised Crimson `team_color` Armor Medallion + Bold Sculpted Black Cyborg Fang Crest (cleanly framed!)
    pb.add_box((side_sign * 1.48, 0.0, -0.43), (2.18, 3.74, 0.09), "Riveted_Gunmetal", bevel=0.02)
    pb.add_box((side_sign * 1.48, 0.0, -0.47), (1.96, 3.46, 0.07), "team_color", bevel=0.018)
    pb.add_rivet_line((side_sign * 2.40, -1.62, -0.50), (side_sign * 2.40, 1.62, -0.50), 7, 0.028, (0, 0, -1))
    pb.add_rivet_line((side_sign * 0.56, -1.62, -0.50), (side_sign * 0.56, 1.62, -0.50), 7, 0.028, (0, 0, -1))
    # Orient emblem upright on the vertical truck wall, sized cleanly inside the crimson plaque!
    pb.add_cyborg_fang_emblem(
        center=(side_sign * 1.62, 0.0, -0.505),
        u_dir=(0.0, -side_sign, 0.0),
        v_dir=(side_sign, 0.0, 0.0),
        n_dir=(0.0, 0.0, -1.0),
        scale=1.78,
        thickness=0.055,
    )

    # Forged Hinge Knuckles along X_local = ±3.40 (where L2/R2 attach!)
    for hy in (-6.60, -2.20, 2.20, 6.60):
        pb.add_cylinder((side_sign * 3.40, hy - 0.26, 0.0), (side_sign * 3.40, hy + 0.26, 0.0), 0.105, 0.105, segs=12, mat="Rust_Oxide_Iron")

    return pb.build_object(mats, col, parent=deck, location=(side_sign * 2.00, 0.0, 1.00))


def _build_floor_outer_wing(
    name: str,
    side_sign: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    inner_wing: bpy.types.Object,
) -> bpy.types.Object:
    """Build `warehouse_floor_L2` / `R2`:
    - Local +Z = Deployed Outer Warehouse Floor Deck (Frame 240, carries columns & jacks!)
    - Local -Z = Closed Depot Truck Armored Roof Half (Frame 1, joins centerline at X_local = ±2.00)!
    """
    pb = PartBuilder(name)
    cx = side_sign * 1.00

    # 1. Structural Steel Box-Girder Outer Wing Core (X: 0..2.02*s, Y: -8.06..8.06, Z: -0.34..+0.02)
    pb.add_box((cx, 0.0, -0.16), (2.02, 16.12, 0.34), "Riveted_Gunmetal", bevel=0.022)

    # 2. TOP FACE (+Z) — Deployed Warehouse Outer Floor Deck!
    pb.add_box((cx, 0.0, 0.03), (1.88, 15.86, 0.06), "Deck_Treadplate", bevel=0.01)
    # Hazard-striped outer warehouse safety perimeter lip along X_local = ±1.92
    pb.add_box((side_sign * 1.90, 0.0, 0.055), (0.22, 15.96, 0.045), "Hazard_Stripes", bevel=0.008)
    # 4 Reinforced Steel Column Socket Pads (at X_local = ±1.50, Y = -7.2, -2.4, +2.4, +7.2)
    for cy in (-7.20, -2.40, 2.40, 7.20):
        pb.add_box((side_sign * 1.50, cy, 0.06), (0.94, 0.94, 0.06), "Rust_Oxide_Iron", bevel=0.015)

    # 3. BOTTOM FACE (-Z) — Closed Depot Truck Roof Half (faces UP at Frame 1!)
    pb.add_box((cx, 0.0, -0.35), (1.96, 16.00, 0.08), "Olive_Armor", bevel=0.018)
    # Longitudinal armored roof spine seam rib along centerline (X_local = ±1.95)
    pb.add_box((side_sign * 1.92, 0.0, -0.44), (0.18, 15.94, 0.14), "Riveted_Gunmetal", bevel=0.018)
    # Crosswise structural roof ribs
    for ry in (-7.90, -4.60, -1.80, 1.80, 4.60, 7.90):
        pb.add_box((cx, ry, -0.43), (1.92, 0.22, 0.12), "Riveted_Gunmetal", bevel=0.015)
    # 2 Recessed Louvered Roof HVAC / Generator Vent Pods per roof half (at Y = -3.20 & +3.20)
    for vy in (-3.20, 3.20):
        pb.add_box((side_sign * 0.96, vy, -0.45), (1.18, 1.96, 0.14), "Riveted_Gunmetal", bevel=0.02)
        for vi in range(5):
            ly = vy - 0.72 + vi * 0.36
            pb.add_box((side_sign * 0.96, ly, -0.52), (0.96, 0.14, 0.06), "Olive_Armor", bevel=0.008)
    # Armored Roof Inspection Hatches (Y = -6.20 & +6.20) with Aged_Bronze_Conduit latch handles
    for hy in (-6.20, 6.20):
        pb.add_box((side_sign * 0.96, hy, -0.44), (1.10, 1.48, 0.12), "Olive_Armor", bevel=0.02)
        pb.add_cylinder((side_sign * 0.56, hy - 0.45, -0.52), (side_sign * 0.56, hy + 0.45, -0.52), 0.032, 0.032, segs=8, mat="Aged_Bronze_Conduit")
    # Crimson `team_color` Tactical Roof Centerline Stripe & Emblem Plaque Half (joins cleanly at X=0 in Frame 1!)
    pb.add_box((side_sign * 1.52, 0.0, -0.44), (0.64, 3.20, 0.09), "team_color", bevel=0.015)
    pb.add_box((side_sign * 0.96, -7.40, -0.44), (1.50, 0.44, 0.08), "team_color", bevel=0.012)
    pb.add_box((side_sign * 0.96,  7.40, -0.44), (1.50, 0.44, 0.08), "team_color", bevel=0.012)
    # Roof tie-down rail running along outer eave edge of closed truck (X_local = ±0.22)
    pb.add_cylinder((side_sign * 0.24, -7.65, -0.48), (side_sign * 0.24, 7.65, -0.48), 0.042, 0.042, segs=8, mat="Aged_Bronze_Conduit")

    return pb.build_object(mats, col, parent=inner_wing, location=(side_sign * 3.40, 0.0, 0.0))


def _build_hydraulic_jack(
    name: str,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    outer_wing: bpy.types.Object,
    location: tuple[float, float, float],
) -> bpy.types.Object:
    """Build `warehouse_jack_L1..3 / R1..3`: heavy hydraulic outrigger stabilizing leg planting at local Z = -1.75 (world Z = 0)."""
    pb = PartBuilder(name)
    # Upper bolted gunmetal hydraulic cylinder housing (local Z: -0.95 .. +0.02)
    pb.add_box((0.0, 0.0, -0.06), (0.74, 0.74, 0.16), "Riveted_Gunmetal", bevel=0.02)
    pb.add_cylinder((0.0, 0.0, -0.96), (0.0, 0.0, -0.10), 0.26, 0.28, segs=16, mat="Olive_Armor")
    # Aged bronze hydraulic seal gland collar & pressure feed elbow!
    pb.add_cylinder((0.0, 0.0, -1.04), (0.0, 0.0, -0.90), 0.31, 0.31, segs=16, mat="Aged_Bronze_Conduit")
    pb.add_cylinder((0.26, 0.0, -0.40), (0.42, 0.0, -0.40), 0.055, 0.055, segs=8, mat="Aged_Bronze_Conduit")
    # Gleaming machined Hydraulic_Chrome inner piston rod (local Z: -1.56 .. -0.95)
    pb.add_cylinder((0.0, 0.0, -1.58), (0.0, 0.0, -0.92), 0.155, 0.155, segs=16, mat="Hydraulic_Chrome")
    # Heavy cast-iron ankle swivel clevis & wide octagonal hazard-rimmed ground footpad (bottom at EXACT Z = -1.75!)
    pb.add_box((0.0, 0.0, -1.56), (0.42, 0.42, 0.22), "Rust_Oxide_Iron", bevel=0.025)
    pb.add_cylinder((0.0, 0.0, -1.75), (0.0, 0.0, -1.60), 0.56, 0.46, segs=8, mat="Rust_Oxide_Iron", smooth=False)
    pb.add_cylinder((0.0, 0.0, -1.66), (0.0, 0.0, -1.59), 0.52, 0.48, segs=8, mat="Hazard_Stripes", smooth=False)

    return pb.build_object(mats, col, parent=outer_wing, location=location)


def _build_perimeter_column(
    name: str,
    side_sign: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    outer_wing: bpy.types.Object,
    location: tuple[float, float, float],
) -> bpy.types.Object:
    """Build `warehouse_col_L1..4 / R1..4`: telescoping flanged steel H-column with base gussets, bronze lock collar & work lamp."""
    pb = PartBuilder(name)
    # Local Z spans -0.02 .. 4.50 (matches exact original bbox!)
    # Bolted cast-iron base pedestal & diagonal gusset ribs
    pb.add_box((0.0, 0.0, 0.14), (0.76, 0.76, 0.30), "Rust_Oxide_Iron", bevel=0.025)
    # Lower outer telescopic steel box-column sleeve (Z: 0.25 .. 2.35)
    pb.add_box((0.0, 0.0, 1.30), (0.50, 0.50, 2.15), "Olive_Armor", bevel=0.025)
    # Flanged steel vertical stiffener ribs on all 4 faces
    pb.add_box((0.0, 0.0, 1.30), (0.58, 0.16, 2.05), "Riveted_Gunmetal", bevel=0.012)
    pb.add_box((0.0, 0.0, 1.30), (0.16, 0.58, 2.05), "Riveted_Gunmetal", bevel=0.012)
    # Aged bronze hydraulic telescopic locking collar at mid-height (Z = 2.38)
    pb.add_box((0.0, 0.0, 2.38), (0.60, 0.60, 0.22), "Aged_Bronze_Conduit", bevel=0.02)
    # Upper inner telescopic steel H-beam mast (Z: 2.40 .. 4.44)
    pb.add_box((0.0, 0.0, 3.42), (0.36, 0.36, 2.08), "Riveted_Gunmetal", bevel=0.02)
    pb.add_cylinder((side_sign * 0.20, 0.0, 2.45), (side_sign * 0.20, 0.0, 4.35), 0.045, 0.045, segs=10, mat="Hydraulic_Chrome")
    # Heavy top eave-beam saddle bracket + inward diagonal knee-brace!
    pb.add_box((0.0, 0.0, 4.42), (0.64, 0.64, 0.18), "Rust_Oxide_Iron", bevel=0.02)
    pb.add_box((-side_sign * 0.32, 0.0, 4.02), (0.72, 0.16, 0.16), "Riveted_Gunmetal", rot=Matrix.Rotation(side_sign * math.radians(42.0), 4, "Y"), bevel=0.015)
    # Warm inward-facing overhead industrial work lamp pod near top of column!
    pb.add_box((-side_sign * 0.26, 0.0, 3.76), (0.18, 0.34, 0.20), "Riveted_Gunmetal", bevel=0.015)
    pb.add_box((-side_sign * 0.34, 0.0, 3.76), (0.04, 0.24, 0.12), "Halogen_Headlamp", bevel=0.008)

    return pb.build_object(mats, col, parent=outer_wing, location=location)


def _build_eave_beam(
    name: str,
    side_sign: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    outer_wing: bpy.types.Object,
    location: tuple[float, float, float],
) -> bpy.types.Object:
    """Build `warehouse_eave_L/R`: structural steel I-beam eave girder with rainwater gutter lip & bolted cleats."""
    pb = PartBuilder(name)
    # Local bbox X:-0.30..0.30, Y:-7.70..7.70, Z:-0.34..0.18
    pb.add_box((0.0, 0.0, -0.08), (0.24, 15.38, 0.44), "Riveted_Gunmetal", bevel=0.015)
    pb.add_box((0.0, 0.0,  0.14), (0.56, 15.40, 0.08), "Olive_Armor", bevel=0.012)
    pb.add_box((0.0, 0.0, -0.30), (0.56, 15.40, 0.08), "Riveted_Gunmetal", bevel=0.012)
    # Bolted vertical web stiffeners & bronze tarp-lashing tie-down cleats along outer eave!
    for cy in (-7.20, -4.80, -2.40, 0.0, 2.40, 4.80, 7.20):
        pb.add_box((0.0, cy, -0.08), (0.52, 0.14, 0.38), "Rust_Oxide_Iron", bevel=0.012)
        pb.add_cylinder((side_sign * 0.28, cy - 0.16, -0.10), (side_sign * 0.28, cy + 0.16, -0.10), 0.035, 0.035, segs=8, mat="Aged_Bronze_Conduit")

    return pb.build_object(mats, col, parent=outer_wing, location=location)


def _build_center_mast(
    name: str,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    deck: bpy.types.Object,
    location: tuple[float, float, float],
) -> bpy.types.Object:
    """Build `warehouse_mast_1..3`: 3-stage telescoping central hydraulic ridge mast (local Z: -0.02 .. 8.60)."""
    pb = PartBuilder(name)
    # Base flange plate
    pb.add_box((0.0, 0.0, 0.16), (0.92, 0.92, 0.34), "Rust_Oxide_Iron", bevel=0.025)
    # Stage 1 lower outer lattice/box housing (Z: 0.25 .. 3.20)
    pb.add_box((0.0, 0.0, 1.72), (0.58, 0.58, 2.95), "Olive_Armor", bevel=0.025)
    pb.add_box((0.0, 0.0, 3.22), (0.68, 0.68, 0.22), "Aged_Bronze_Conduit", bevel=0.02)
    # Stage 2 middle telescopic section (Z: 3.25 .. 6.10)
    pb.add_box((0.0, 0.0, 4.68), (0.44, 0.44, 2.86), "Riveted_Gunmetal", bevel=0.02)
    pb.add_box((0.0, 0.0, 6.12), (0.54, 0.54, 0.18), "Aged_Bronze_Conduit", bevel=0.018)
    # Stage 3 upper telescopic column + gleaming chrome hydraulic lift ram (Z: 6.15 .. 8.58)
    pb.add_box((0.0, 0.0, 7.36), (0.32, 0.32, 2.44), "Riveted_Gunmetal", bevel=0.018)
    for sx in (-0.22, +0.22):
        pb.add_cylinder((sx, 0.0, 0.35), (sx, 0.0, 8.35), 0.052, 0.052, segs=10, mat="Hydraulic_Chrome")
    # Top ridge-beam cradle yoke
    pb.add_box((0.0, 0.0, 8.50), (0.72, 0.72, 0.20), "Rust_Oxide_Iron", bevel=0.02)

    return pb.build_object(mats, col, parent=deck, location=location)


def build_trailer_and_deck(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    root: bpy.types.Object,
) -> dict[str, bpy.types.Object]:
    """Build trailer deck, 4 tandem wheels, bulkhead, ramp, folding floor wings, 6 jacks, 8 columns, 2 eaves & 3 masts."""
    objs: dict[str, bpy.types.Object] = {}

    deck = _build_deck(mats, col, root)
    objs["warehouse_deck"] = deck
    objs["warehouse_bulkhead"] = _build_bulkhead(mats, col, deck)
    objs["warehouse_ramp"] = _build_ramp(mats, col, deck)

    # 4 Tandem Rear Trailer Wheels (radius 0.85m, exact original names & local locations!)
    trailer_wheels = [
        ("warehouse_wheel_T1L", +1.0, ( 1.45, 3.40, -0.25)),
        ("warehouse_wheel_T1R", -1.0, (-1.45, 3.40, -0.25)),
        ("warehouse_wheel_T2L", +1.0, ( 1.45, 5.60, -0.25)),
        ("warehouse_wheel_T2R", -1.0, (-1.45, 5.60, -0.25)),
    ]
    for wname, sgn, wloc in trailer_wheels:
        objs[wname] = build_heavy_wheel(wname, radius=0.85, side_sign=sgn, mats=mats, col=col, parent=deck, location=wloc)

    # 3 Central Telescoping Masts
    for idx, my in enumerate((-7.20, 0.0, 7.20), start=1):
        mname = f"warehouse_mast_{idx}"
        objs[mname] = _build_center_mast(mname, mats, col, deck, (0.0, my, 1.00))

    # Left & Right Folding Wings, Hydraulic Outrigger Jacks, Perimeter Columns & Eave Beams!
    for side, sgn in (("L", +1.0), ("R", -1.0)):
        f1 = _build_floor_inner_wing(f"warehouse_floor_{side}1", sgn, mats, col, deck)
        f2 = _build_floor_outer_wing(f"warehouse_floor_{side}2", sgn, mats, col, f1)
        objs[f"warehouse_floor_{side}1"] = f1
        objs[f"warehouse_floor_{side}2"] = f2

        # 3 Hydraulic Outrigger Leveling Jacks per side
        for ji, jy in enumerate((-6.50, 0.0, 6.50), start=1):
            jname = f"warehouse_jack_{side}{ji}"
            objs[jname] = _build_hydraulic_jack(jname, mats, col, f2, (sgn * 1.10, jy, -0.35))

        # 4 Telescoping Perimeter Support Columns per side
        for ci, cy in enumerate((-7.20, -2.40, 2.40, 7.20), start=1):
            cname = f"warehouse_col_{side}{ci}"
            objs[cname] = _build_perimeter_column(cname, sgn, mats, col, f2, (sgn * 1.50, cy, 0.0))

        # Longitudinal Eave Girder per side
        ename = f"warehouse_eave_{side}"
        objs[ename] = _build_eave_beam(ename, sgn, mats, col, f2, (sgn * 1.50, 0.0, 4.60))

    return objs
