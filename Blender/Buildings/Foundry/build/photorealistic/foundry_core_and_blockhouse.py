"""Photorealistic Cyborg Foundry — Plinth, Ring-Crucible Cauldron, Molten Bath, Conveyor, Blockhouse & Stacks."""

from __future__ import annotations

import math
import bpy
from mathutils import Matrix, Vector as V

from geom_utils import PartBuilder

B0 = 0.22
CX, CY = 0.34, -0.18
BKX, BKY = -1.66, 1.54


def _rot_z(a: float) -> Matrix:
    return Matrix.Rotation(a, 4, "Z")


def _rot_x(a: float) -> Matrix:
    return Matrix.Rotation(a, 4, "X")


def _rot_y(a: float) -> Matrix:
    return Matrix.Rotation(a, 4, "Y")


def build_core_and_blockhouse(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> tuple[dict[str, bpy.types.Object], list[V]]:
    """Build plinth, crucible_ring, crucible_melt, conveyor_chute, slab_1..2, blockhouse, hall_fang, stack_1..2, smoke_1..9."""
    objs: dict[str, bpy.types.Object] = {}

    # ==================================================================
    # 1. PLINTH — Chamfered Brutalist Concrete Pad, Hazard Curbing, Grates, Stairs & Armor Plate Stacks
    # ==================================================================
    pb = PartBuilder("plinth")
    R_SQ = 2.90
    CHAMF = 0.66
    oct_outer = [
        (-R_SQ + CHAMF, -R_SQ), (R_SQ - CHAMF, -R_SQ),
        (R_SQ, -R_SQ + CHAMF), (R_SQ, R_SQ - CHAMF),
        (R_SQ - CHAMF, R_SQ), (-R_SQ + CHAMF, R_SQ),
        (-R_SQ, R_SQ - CHAMF), (-R_SQ, -R_SQ + CHAMF),
    ]
    oct_mid = [(x * 0.96, y * 0.96) for x, y in oct_outer]
    oct_inner = [(x * 0.90, y * 0.90) for x, y in oct_outer]
    pb.add_prism(oct_outer, 0.0, B0 * 0.85, "Weathered_Concrete", bevel=0.018)
    pb.add_prism(oct_mid, B0 * 0.72, B0, "Riveted_Gunmetal", bevel=0.012)
    pb.add_prism(oct_inner, B0 - 0.02, B0 + 0.024, "Concrete_Soot", bevel=0.010)

    # Diagonal weathered yellow-black hazard curbing strips around all 4 straight edges!
    pb.add_box((0.0, -2.74, B0 + 0.008), (4.22, 0.19, 0.032), "Hazard_Stripes", bevel=0.005)
    pb.add_box((0.0,  2.74, B0 + 0.008), (4.22, 0.19, 0.032), "Hazard_Stripes", bevel=0.005)
    pb.add_box(( 2.74, 0.0, B0 + 0.008), (0.19, 4.22, 0.032), "Hazard_Stripes", bevel=0.005)
    pb.add_box((-2.74, 0.0, B0 + 0.008), (0.19, 4.22, 0.032), "Hazard_Stripes", bevel=0.005)

    # Bolted steel concrete-slab expansion joints on top apron
    for s in (-1.35, 1.35):
        pb.add_box((s, 0.0, B0 + 0.024), (0.025, 4.95, 0.012), "Riveted_Gunmetal")
        pb.add_box((0.0, s, B0 + 0.024), (4.95, 0.025, 0.012), "Riveted_Gunmetal")

    # Twin front-left steel industrial maintenance stairways with side stringers & diamond treads
    for sx, sy, s_yaw in ((-1.05, -2.56, 0.0), (-2.30, -1.72, math.radians(-45.0))):
        rm = _rot_z(s_yaw)
        for st in range(3):
            off = rm @ V((0.0, -0.14 * st, B0 - 0.035 - 0.065 * st))
            pb.add_box(V((sx, sy, 0.0)) + off, (0.70, 0.15, 0.055), "Riveted_Gunmetal", rot=rm, bevel=0.008)
            pb.add_box(V((sx, sy, 0.0)) + off + V((0, 0, 0.028)), (0.62, 0.11, 0.012), "Burnished_Steel", rot=rm, bevel=0.003)
        for side in (-0.37, 0.37):
            off = rm @ V((side, -0.14, B0 * 0.54))
            pb.add_box(V((sx, sy, 0.0)) + off, (0.09, 0.48, B0 + 0.045), "Olive_Armor", rot=rm, bevel=0.01)

    # Recessed Heavy Cast-Iron Slag Drainage Grilles with crisp bar gratings!
    for gx, gy, gang in ((1.48, -2.40, 0.0), (2.40, -1.58, math.radians(90.0)), (-2.28, -0.32, math.radians(90.0))):
        rm = _rot_z(gang)
        pb.add_box((gx, gy, B0 + 0.018), (0.72, 0.36, 0.032), "Riveted_Gunmetal", rot=rm, bevel=0.006)
        pb.add_box((gx, gy, B0 + 0.022), (0.62, 0.28, 0.028), "Black_Faction_Emblem", rot=rm)
        for k in range(8):
            bar = rm @ V((-0.28 + k * 0.08, 0.0, 0.035))
            pb.add_box(V((gx, gy, B0)) + bar, (0.032, 0.27, 0.018), "Burnished_Steel", rot=rm, bevel=0.003)

    # 4 Heavy Bolted Corner Anchor Bollards with Aged Bronze tie-rings & amber marker studs
    for bx, by in ((-2.48, -2.48), (2.48, -2.48), (2.48, 2.48), (-2.48, 2.48)):
        pb.add_box((bx, by, B0 + 0.045), (0.34, 0.34, 0.09), "Riveted_Gunmetal", rot=_rot_z(math.radians(45)), bevel=0.014)
        pb.add_cylinder((bx, by, B0 + 0.06), (bx, by, B0 + 0.22), 0.082, 0.072, segs=10, mat="Rust_Oxide_Iron", smooth=False)
        pb.add_cylinder((bx, by, B0 + 0.20), (bx, by, B0 + 0.24), 0.092, 0.088, segs=10, mat="Aged_Bronze_Conduit", smooth=False)

    # Stacked Freshly Rolled Tank-Armor Steel Plates beside the front conveyor apron!
    for px, py, yaw_s in ((-0.54, -2.24, 12.0), (1.14, -2.06, -16.0)):
        # Timber/steel dunnage skids under each plate stack
        rm0 = _rot_z(math.radians(yaw_s))
        for ds in (-0.18, 0.18):
            pb.add_box(V((px, py, B0 + 0.038)) + (rm0 @ V((ds, 0.0, 0.0))), (0.07, 0.44, 0.038), "Rust_Oxide_Iron", rot=rm0, bevel=0.005)
        for layer in range(4):
            rm = _rot_z(math.radians(yaw_s + layer * 3.8))
            mat_s = "Rust_Oxide_Iron" if layer == 3 else ("Olive_Armor" if layer % 2 else "Riveted_Gunmetal")
            pb.add_box((px, py, B0 + 0.082 + layer * 0.056), (0.54, 0.44, 0.048), mat_s, rot=rm, bevel=0.007)

    objs["plinth"] = pb.build_object(mats, col)

    # ==================================================================
    # 2. CENTRAL RING-CRUCIBLE CAULDRON (`crucible_ring`) & MOLTEN BATH (`crucible_melt`)
    # ==================================================================
    pb = PartBuilder("crucible_ring", origin=(CX, CY, B0))
    # Heavy stepped cast-concrete & bolted gunmetal foundation skirt
    pb.add_cylinder((CX, CY, B0), (CX, CY, B0 + 0.24), 1.58, 1.46, segs=32, mat="Concrete_Soot", smooth=False)
    pb.add_ring(CX, CY, 1.38, 1.54, B0 + 0.18, B0 + 0.30, 32, "Riveted_Gunmetal", smooth=False, bevel=0.008)
    # Massive thick riveted gunmetal cylindrical smelting cauldron wall (r_in=1.02, r_out=1.35, Z=0.22..1.38)
    pb.add_ring(CX, CY, 1.02, 1.35, B0 + 0.02, B0 + 1.16, 32, "Riveted_Gunmetal", smooth=True, bevel=0.006)
    # Inner dark scorched refractory brick liner
    pb.add_ring(CX, CY, 0.98, 1.04, B0 + 0.28, B0 + 1.15, 28, "Slag_Crust", smooth=False)
    # Massive machined steel bolted top containment flange collar!
    pb.add_ring(CX, CY, 0.99, 1.47, B0 + 1.07, B0 + 1.24, 32, "Burnished_Steel", smooth=False, bevel=0.010)
    # Twin Heavy Tarnished Copper/Bronze Electromagnetic Induction Coils wrapping the cauldron!
    pb.add_ring(CX, CY, 1.34, 1.43, B0 + 0.46, B0 + 0.60, 32, "Aged_Bronze_Conduit", smooth=True, bevel=0.006)
    pb.add_ring(CX, CY, 1.34, 1.43, B0 + 0.68, B0 + 0.82, 32, "Aged_Bronze_Conduit", smooth=True, bevel=0.006)
    # 16 Radial Cast-Iron Structural Buttress Ribs + 16 Oversized Hex Flange Bolts around top rim!
    for k in range(16):
        a = 2.0 * math.pi * k / 16.0
        # Keep front discharge conveyor mouth (a ~ 270 deg = 1.5*pi) clean!
        if abs(((a - 1.5 * math.pi + math.pi) % (2.0 * math.pi)) - math.pi) < 0.36:
            continue
        rx, ry = CX + 1.44 * math.cos(a), CY + 1.44 * math.sin(a)
        mat_rib = "Olive_Armor" if k % 3 else "Rust_Oxide_Iron"
        pb.add_box((rx, ry, B0 + 0.56), (0.30, 0.14, 0.96), mat_rib, rot=_rot_z(a), bevel=0.012)
        # Sloped gusset foot at bottom of each rib
        pb.add_box((CX + 1.52 * math.cos(a), CY + 1.52 * math.sin(a), B0 + 0.28), (0.20, 0.16, 0.28), "Riveted_Gunmetal", rot=_rot_z(a) @ _rot_y(math.radians(-26.0)), bevel=0.01)
        # Raised hex flange bolt + washer on top containment lip!
        bx, by = CX + 1.30 * math.cos(a), CY + 1.30 * math.sin(a)
        pb.add_cylinder((bx, by, B0 + 1.235), (bx, by, B0 + 1.258), 0.060, 0.060, segs=10, mat="Riveted_Gunmetal", smooth=False)
        pb.add_cylinder((bx, by, B0 + 1.255), (bx, by, B0 + 1.305), 0.044, 0.042, segs=6, mat="Aged_Bronze_Conduit", smooth=False)
    # Solid refractory pit floor under the molten bath
    pb.add_cylinder((CX, CY, B0), (CX, CY, B0 + 0.62), 1.02, 1.02, segs=24, mat="Slag_Crust", smooth=False)
    objs["crucible_ring"] = pb.build_object(mats, col)

    # Churning Molten Iron Bath (`crucible_melt`) with jagged floating cooled slag crust islands (ZERO icospheres!)
    pb = PartBuilder("crucible_melt", origin=(CX, CY, B0 + 0.94))
    pb.add_cylinder((CX, CY, B0 + 0.72), (CX, CY, B0 + 0.98), 1.00, 1.00, segs=32, mat="Molten_Iron_Bath", smooth=True)
    # Slightly domed convective central magma upwelling
    pb.add_cylinder((CX, CY, B0 + 0.96), (CX, CY, B0 + 1.025), 0.72, 0.34, segs=24, mat="Molten_Iron_Bath", smooth=True)
    # 6 Irregular Craggy Cooled Slag Crust Shards clustered naturally near the cooler cauldron rim!
    slag_shapes = [
        [(-0.15, -0.06), (0.04, -0.12), (0.16, -0.02), (0.08, 0.09), (-0.11, 0.07)],
        [(-0.12, -0.08), (0.09, -0.09), (0.14, 0.04), (-0.04, 0.10), (-0.15, 0.01)],
        [(-0.14, -0.04), (0.02, -0.11), (0.15, -0.05), (0.11, 0.06), (-0.07, 0.08)],
    ]
    for k in range(6):
        a = k * 2.0 * math.pi / 6.0 + 0.35 + (k % 2) * 0.22
        r_sl = 0.78 if k % 2 == 0 else 0.66
        sx, sy = CX + math.cos(a) * r_sl, CY + math.sin(a) * r_sl
        poly = slag_shapes[k % len(slag_shapes)]
        sc_sl = 0.88 if k % 2 == 0 else 0.62
        poly_s = [(x * sc_sl, y * sc_sl) for x, y in poly]
        pb.add_prism(poly_s, B0 + 0.962, B0 + 1.008, "Slag_Crust", rot=_rot_z(a * 1.9), offset=(sx, sy, 0.0), bevel=0.008)
    objs["crucible_melt"] = pb.build_object(mats, col)

    # ==================================================================
    # 3. FRONT HAZARD-STRIPED DISCHARGE HOOD & 7-ROLLER CONVEYOR (`conveyor_chute`, `slab_1..2`)
    # ==================================================================
    CHUTE_X, CHUTE_Y = CX, CY - 1.38
    pb = PartBuilder("conveyor_chute", origin=(CHUTE_X, CHUTE_Y, B0))
    # Heavy bolted armored discharge furnace hood hugging the front cauldron lip
    pb.add_box((CHUTE_X, CHUTE_Y, B0 + 0.52), (1.04, 0.72, 1.02), "Olive_Armor", bevel=0.022)
    pb.add_box((CHUTE_X, CHUTE_Y, B0 + 1.04), (1.10, 0.78, 0.09), "Riveted_Gunmetal", bevel=0.015)
    # Recessed furnace throat opening glowing red-orange inside!
    pb.add_box((CHUTE_X, CHUTE_Y - 0.14, B0 + 0.36), (0.70, 0.52, 0.58), "Black_Faction_Emblem")
    pb.add_box((CHUTE_X, CHUTE_Y + 0.12, B0 + 0.36), (0.64, 0.08, 0.52), "Molten_Iron_Bath")
    # Crisp weathered yellow-black hazard lintel across hood mouth + side cheek ribs
    pb.add_box((CHUTE_X, CHUTE_Y - 0.365, B0 + 0.86), (0.94, 0.06, 0.16), "Hazard_Stripes", bevel=0.008)
    for sx in (-0.48, 0.48):
        pb.add_box((CHUTE_X + sx, CHUTE_Y - 0.32, B0 + 0.52), (0.10, 0.14, 0.92), "Riveted_Gunmetal", bevel=0.01)
        # Glowing amber overhead furnace-mouth work lamps
        pb.add_box((CHUTE_X + sx * 0.65, CHUTE_Y - 0.39, B0 + 0.70), (0.14, 0.06, 0.08), "Furnace_Amber", bevel=0.005)
    # Heavy twin steel conveyor side rails + chain-drive sprocket gearbox + 7 burnished steel rollers!
    for sx in (-0.40, 0.40):
        pb.add_box((CHUTE_X + sx, CHUTE_Y - 0.72, B0 + 0.18), (0.11, 1.18, 0.28), "Riveted_Gunmetal", bevel=0.012)
        pb.add_box((CHUTE_X + sx, CHUTE_Y - 0.72, B0 + 0.335), (0.13, 1.20, 0.045), "Burnished_Steel", bevel=0.006)
        # Side roller bearing journal caps
        for k in range(7):
            ry = CHUTE_Y - 0.26 - k * 0.155
            pb.add_cylinder((CHUTE_X + sx * 1.12, ry, B0 + 0.24), (CHUTE_X + sx * 1.24, ry, B0 + 0.24), 0.032, 0.030, segs=8, mat="Aged_Bronze_Conduit", smooth=False)
    # Chain drive motor pod on right side of conveyor
    pb.add_box((CHUTE_X + 0.54, CHUTE_Y - 0.52, B0 + 0.22), (0.18, 0.38, 0.24), "Olive_Armor", bevel=0.012)
    pb.add_box((CHUTE_X, CHUTE_Y - 0.72, B0 + 0.10), (0.72, 1.12, 0.14), "Black_Faction_Emblem")
    for k in range(7):
        ry = CHUTE_Y - 0.26 - k * 0.155
        pb.add_cylinder((CHUTE_X - 0.34, ry, B0 + 0.24), (CHUTE_X + 0.34, ry, B0 + 0.24), 0.050, 0.050, segs=14, mat="Burnished_Steel", smooth=True)
    objs["conveyor_chute"] = pb.build_object(mats, col)

    # Two Freshly Cast Glowing Tank-Armor Slabs (`slab_1`, `slab_2`) rolling out on the conveyor!
    for idx, sy_slab in enumerate((CHUTE_Y - 0.36, CHUTE_Y - 0.92)):
        pb = PartBuilder(f"slab_{idx + 1}", origin=(CHUTE_X, sy_slab, B0 + 0.33))
        pb.add_box((CHUTE_X, sy_slab, B0 + 0.33), (0.58, 0.44, 0.075), "Riveted_Gunmetal", bevel=0.012)
        pb.add_box((CHUTE_X, sy_slab, B0 + 0.368), (0.48, 0.35, 0.030), "Hot_Cast_Slab", bevel=0.006)
        objs[f"slab_{idx + 1}"] = pb.build_object(mats, col)

    # ==================================================================
    # 4. REAR-LEFT ARMORED EXHAUST BLOCKHOUSE (`blockhouse`), CYBORG FANG (`hall_fang`) & TWIN STACKS (`stack_1..2`)
    # ==================================================================
    pb = PartBuilder("blockhouse", origin=(BKX, BKY, B0))
    # Front-right chamfered bunker footprint so it clears crucible_ring cleanly with zero clipping!
    bh_base_poly = [
        (BKX - 0.98, BKY - 0.90),
        (BKX + 0.56, BKY - 0.90),
        (BKX + 0.98, BKY - 0.46),
        (BKX + 0.98, BKY + 0.90),
        (BKX - 0.98, BKY + 0.90),
    ]
    bh_body_poly = [
        (BKX - 0.93, BKY - 0.85),
        (BKX + 0.52, BKY - 0.85),
        (BKX + 0.93, BKY - 0.42),
        (BKX + 0.93, BKY + 0.85),
        (BKX - 0.93, BKY + 0.85),
    ]
    pb.add_prism(bh_base_poly, B0, B0 + 0.32, "Concrete_Soot", bevel=0.018)
    pb.add_prism(bh_body_poly, B0 + 0.08, B0 + 1.74, "Olive_Armor", bevel=0.022)
    # Heavy vertical bolted corner armor buttresses on the 3 outer corners + chamfer flanks
    for sx, sy in ((-0.90, -0.82), (-0.90, 0.82), (0.90, 0.82), (0.50, -0.82), (0.90, -0.40)):
        pb.add_box((BKX + sx, BKY + sy, B0 + 0.92), (0.20, 0.20, 1.72), "Riveted_Gunmetal", bevel=0.016)
    # Chamfered sloped armored bunker roof deck
    pb.add_loft([
        [V((x, y, B0 + 1.72)) for x, y in bh_body_poly],
        [V((BKX + (x - BKX) * 0.78, BKY + (y - BKY) * 0.78, B0 + 2.26)) for x, y in bh_body_poly],
    ], "Olive_Armor")
    bh_cap_poly = [(BKX + (x - BKX) * 0.80, BKY + (y - BKY) * 0.80) for x, y in bh_body_poly]
    pb.add_prism(bh_cap_poly, B0 + 2.25, B0 + 2.33, "Riveted_Gunmetal", bevel=0.012)

    # Welded weathered rust-iron armor patch plates & bolted horizontal seam ribs
    pb.add_box((BKX - 0.95, BKY - 0.34, B0 + 0.82), (0.05, 0.56, 0.46), "Rust_Oxide_Iron", bevel=0.008)
    pb.add_box((BKX + 0.16, BKY - 0.86, B0 + 0.78), (0.52, 0.05, 0.44), "Rust_Oxide_Iron", bevel=0.008)

    # Recessed Heavy Armored Blast Door on front (-Y) face with wheel-lock handle & hazard threshold!
    pb.add_box((BKX - 0.42, BKY - 0.86, B0 + 0.62), (0.68, 0.14, 1.12), "Riveted_Gunmetal", bevel=0.016)
    pb.add_box((BKX - 0.42, BKY - 0.91, B0 + 0.62), (0.52, 0.06, 0.96), "Olive_Armor", bevel=0.010)
    pb.add_box((BKX - 0.42, BKY - 0.94, B0 + 0.62), (0.44, 0.04, 0.08), "Riveted_Gunmetal", bevel=0.006)
    pb.add_cylinder((BKX - 0.26, BKY - 0.93, B0 + 0.64), (BKX - 0.26, BKY - 0.99, B0 + 0.64), 0.062, 0.062, segs=10, mat="Aged_Bronze_Conduit", smooth=False)
    pb.add_box((BKX - 0.42, BKY - 0.95, B0 + 0.05), (0.72, 0.22, 0.06), "Hazard_Stripes", bevel=0.006)

    # Caged Glowing Furnace Heat-Exhaust Louvers on Front & Left Walls!
    for lx in (-0.48, 0.16):
        pb.add_box((BKX + lx, BKY - 0.88, B0 + 1.42), (0.46, 0.12, 0.22), "Riveted_Gunmetal", bevel=0.012)
        pb.add_box((BKX + lx, BKY - 0.92, B0 + 1.42), (0.36, 0.05, 0.14), "Furnace_Amber")
        for bi in (-0.03, 0.03):
            pb.add_box((BKX + lx, BKY - 0.95, B0 + 1.42 + bi), (0.40, 0.03, 0.018), "Riveted_Gunmetal")
    for ly in (-0.36, 0.36):
        pb.add_box((BKX - 0.96, BKY + ly, B0 + 1.42), (0.12, 0.48, 0.22), "Riveted_Gunmetal", bevel=0.012)
        pb.add_box((BKX - 1.00, BKY + ly, B0 + 1.42), (0.05, 0.38, 0.14), "Furnace_Amber")
        for bi in (-0.03, 0.03):
            pb.add_box((BKX - 1.03, BKY + ly, B0 + 1.42 + bi), (0.03, 0.42, 0.018), "Riveted_Gunmetal")

    # Signature Heavy Tarnished Copper/Bronze Coolant & Power Conduits feeding a bolted flange on the outer cauldron wall!
    pb.add_pipe([
        (BKX - 0.98, BKY - 0.46, B0 + 0.18),
        (BKX - 0.98, BKY - 0.46, B0 + 1.15),
        (BKX - 0.84, BKY - 0.46, B0 + 1.25),
    ], radius=0.068, segs=12, mat="Aged_Bronze_Conduit")
    # Bolted outer cauldron induction junction manifold at ~138 deg on crucible_ring outer wall (r = 1.44)
    jm_x, jm_y = CX - 1.06, CY + 0.96
    pb.add_box((jm_x, jm_y, B0 + 0.72), (0.30, 0.28, 0.46), "Riveted_Gunmetal", rot=_rot_z(math.radians(-42.0)), bevel=0.012)
    pb.add_pipe([
        (BKX + 0.72, BKY - 0.64, B0 + 1.32),
        (BKX + 0.88, BKY - 0.72, B0 + 1.16),
        (jm_x + 0.02, jm_y + 0.04, B0 + 0.92),
        (jm_x, jm_y, B0 + 0.74),
    ], radius=0.082, segs=14, mat="Aged_Bronze_Conduit")

    # Heavy Industrial Rear (+Y) & Left (-X) Blockhouse Architecture (vertical ribs, radiator grille, coolant drum, junction box!)
    for rx_rib in (-0.54, 0.0, 0.54):
        pb.add_box((BKX + rx_rib, BKY + 0.86, B0 + 0.92), (0.14, 0.10, 1.62), "Riveted_Gunmetal", bevel=0.012)
    pb.add_box((BKX, BKY + 0.86, B0 + 1.64), (1.84, 0.12, 0.14), "Riveted_Gunmetal", bevel=0.012)
    # Recessed armored rear cooling radiator intake grille
    pb.add_box((BKX - 0.28, BKY + 0.87, B0 + 0.98), (0.86, 0.12, 0.76), "Riveted_Gunmetal", bevel=0.014)
    pb.add_box((BKX - 0.28, BKY + 0.90, B0 + 0.98), (0.72, 0.06, 0.62), "Black_Faction_Emblem")
    for sl in range(6):
        sz_sl = B0 + 0.72 + sl * 0.102
        pb.add_box((BKX - 0.28, BKY + 0.93, sz_sl), (0.74, 0.05, 0.032), "Burnished_Steel", rot=_rot_x(math.radians(22.0)), bevel=0.004)
    # Rear vertical pressurized hydraulic/coolant accumulator tank + copper feed manifold
    tk_x, tk_y = BKX + 0.50, BKY + 0.96
    pb.add_cylinder((tk_x, tk_y, B0 + 0.28), (tk_x, tk_y, B0 + 1.48), 0.20, 0.20, segs=16, mat="Rust_Oxide_Iron", smooth=True)
    for tz_b in (B0 + 0.42, B0 + 0.90, B0 + 1.36):
        pb.add_cylinder((tk_x, tk_y, tz_b), (tk_x, tk_y, tz_b + 0.06), 0.225, 0.225, segs=16, mat="Riveted_Gunmetal", smooth=False)
    pb.add_cylinder((tk_x, tk_y, B0 + 1.46), (tk_x, tk_y, B0 + 1.56), 0.18, 0.11, segs=16, mat="Aged_Bronze_Conduit", smooth=True)
    pb.add_pipe([
        (tk_x, tk_y, B0 + 1.54),
        (tk_x, tk_y, B0 + 1.72),
        (tk_x, BKY + 0.64, B0 + 1.72),
    ], radius=0.052, segs=10, mat="Aged_Bronze_Conduit")
    # Left (-X) armored weld seam + lower service hatch & crimson beacon
    pb.add_box((BKX - 0.95, BKY, B0 + 0.94), (0.09, 1.68, 0.10), "Riveted_Gunmetal", bevel=0.010)
    pb.add_box((BKX - 0.96, BKY + 0.30, B0 + 0.52), (0.10, 0.58, 0.60), "Riveted_Gunmetal", bevel=0.012)
    pb.add_box((BKX - 0.99, BKY + 0.30, B0 + 0.22), (0.08, 0.62, 0.08), "Hazard_Stripes", bevel=0.005)
    pb.add_box((BKX - 1.00, BKY + 0.66, B0 + 1.16), (0.06, 0.08, 0.16), "Crimson_Optic", bevel=0.004)
    # Rooftop pressure-relief steam drums
    for vx in (0.28, 0.56):
        pb.add_cylinder((BKX + vx, BKY + 0.38, B0 + 2.30), (BKX + vx, BKY + 0.38, B0 + 2.58), 0.14, 0.13, segs=14, mat="Riveted_Gunmetal")
        pb.add_cylinder((BKX + vx, BKY + 0.38, B0 + 2.54), (BKX + vx, BKY + 0.38, B0 + 2.61), 0.16, 0.15, segs=14, mat="Aged_Bronze_Conduit", smooth=False)

    # Bold Canted Weathered Oxblood-Crimson `team_color` Armor Shield mounted cleanly ABOVE blockhouse roof!
    SH_POS = V((BKX + 0.18, BKY - 0.16, B0 + 2.56))
    SH_ROT = _rot_z(math.radians(18.0)) @ _rot_x(math.radians(24.0))
    for sx_s in (-0.38, 0.38):
        pb.add_box((SH_POS.x + sx_s, SH_POS.y + 0.14, B0 + 2.38), (0.14, 0.52, 0.30), "Riveted_Gunmetal", rot=_rot_z(math.radians(18.0)), bevel=0.012)
    pb.add_box(SH_POS, (1.26, 1.12, 0.095), "Riveted_Gunmetal", rot=SH_ROT, bevel=0.016)
    pb.add_box(SH_POS + (SH_ROT @ V((0.0, 0.0, 0.056))), (1.12, 0.98, 0.052), "team_color", rot=SH_ROT, bevel=0.010)
    # 4 corner bronze shield bolts
    for cx_s in (-0.50, 0.50):
        for cy_s in (-0.44, 0.44):
            pb.add_cylinder(SH_POS + (SH_ROT @ V((cx_s, cy_s, 0.04))), SH_POS + (SH_ROT @ V((cx_s, cy_s, 0.105))), 0.036, 0.032, segs=6, mat="Aged_Bronze_Conduit", smooth=False)
    objs["blockhouse"] = pb.build_object(mats, col)

    # Separate `hall_fang` Object (parented to `blockhouse`, matching exact contract!)
    sh_n = (SH_ROT @ V((0.0, 0.0, 1.0))).normalized()
    sh_u = (SH_ROT @ V((1.0, 0.0, 0.0))).normalized()
    sh_v = (SH_ROT @ V((0.0, 1.0, 0.0))).normalized()
    fang_c = SH_POS + sh_n * 0.088
    pb_f = PartBuilder("hall_fang", origin=(fang_c.x, fang_c.y, fang_c.z), world_rot=SH_ROT)
    pb_f.add_cyborg_fang_emblem(fang_c, u_dir=sh_u, v_dir=sh_v, n_dir=sh_n, scale=0.88, thickness=0.042)
    objs["hall_fang"] = pb_f.build_object(mats, col, parent=objs["blockhouse"])

    # Twin Tall Finned Industrial Exhaust Stacks (`stack_1` to 4.86m, `stack_2` to 4.52m — separate so they snap off in Die!)
    stack_specs = [
        ("stack_1", BKX - 0.52, BKY + 0.32, B0 + 2.26, 2.38, 0.25),
        ("stack_2", BKX - 0.06, BKY + 0.54, B0 + 2.26, 2.04, 0.22),
    ]
    stack_tops: list[V] = []
    for sname, sx, sy, sz0, sh, sr in stack_specs:
        pb = PartBuilder(sname, origin=(sx, sy, sz0))
        # Heavy bolted cast-iron stack collar base
        pb.add_cylinder((sx, sy, sz0 - 0.06), (sx, sy, sz0 + 0.36), sr * 1.36, sr * 1.14, segs=20, mat="Riveted_Gunmetal", smooth=False)
        # Main tapered riveted olive-iron exhaust flue
        pb.add_cylinder((sx, sy, sz0 + 0.32), (sx, sy, sz0 + sh), sr * 1.06, sr * 0.90, segs=20, mat="Olive_Armor", smooth=True)
        # 5 Finned radiator cooling collars alternating steel & aged copper!
        for fi in range(5):
            fz = sz0 + 0.56 + fi * 0.24
            if fz < sz0 + sh - 0.36:
                pb.add_cylinder((sx, sy, fz), (sx, sy, fz + 0.055), sr * 1.22, sr * 1.20, segs=20, mat="Burnished_Steel" if fi % 2 else "Aged_Bronze_Conduit", smooth=False)
        # Upper weathered oxblood crimson `team_color` identification band!
        pb.add_cylinder((sx, sy, sz0 + sh - 0.48), (sx, sy, sz0 + sh - 0.22), sr * 0.99, sr * 0.96, segs=20, mat="team_color", smooth=True)
        # Flared cast-iron crown lip + dark soot interior flue
        pb.add_cylinder((sx, sy, sz0 + sh - 0.14), (sx, sy, sz0 + sh + 0.04), sr * 1.04, sr * 1.12, segs=20, mat="Riveted_Gunmetal", smooth=False)
        pb.add_cylinder((sx, sy, sz0 + sh - 0.04), (sx, sy, sz0 + sh + 0.05), sr * 0.78, sr * 0.78, segs=16, mat="Black_Faction_Emblem", smooth=False)
        # Heavy copper bypass pressure pipe feeding into stack base
        pb.add_pipe([
            (sx - 0.36, sy - 0.12, sz0 + 0.02),
            (sx - 0.36, sy - 0.12, sz0 + 0.72),
            (sx - sr * 0.82, sy, sz0 + 0.76),
        ], radius=0.052, segs=10, mat="Aged_Bronze_Conduit")
        objs[sname] = pb.build_object(mats, col)
        stack_tops.append(V((sx, sy, sz0 + sh + 0.12)))

    # ==================================================================
    # 5. CONTRACT STACK EXHAUST WISPS (`smoke_1..smoke_9` — zero icospheres, subtle dark heat rings!)
    # ==================================================================
    for k in range(9):
        st_p = stack_tops[k % 2]
        pb = PartBuilder(f"smoke_{k + 1}", origin=(st_p.x, st_p.y, st_p.z))
        # Subtle thin wispy exhaust ring (ZERO icospheres, ZERO big opaque white balls!)
        pb.add_ring(st_p.x, st_p.y, 0.08, 0.19, st_p.z - 0.025, st_p.z + 0.025, 10, "Exhaust_Wisp", smooth=True)
        objs[f"smoke_{k + 1}"] = pb.build_object(mats, col)

    return objs, stack_tops
