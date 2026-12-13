"""Photorealistic Keep — Stepped Blue Ziggurat Roof, Waterfall Buttresses, Cupola Interior & Mooring Deck."""

from __future__ import annotations

import math
import bpy
from mathutils import Matrix, Vector as V

from geom_utils import PartBuilder


def build_roof_and_buttresses(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    root: bpy.types.Object,
) -> list[bpy.types.Object]:
    """Build the stepped royal-blue ziggurat roof terraces, gold chevron inlays, and 4 cardinal waterfall buttresses."""
    pb = PartBuilder("roof_ziggurat", origin=(0.0, 0.0, 4.24))

    # ------------------------------------------------------------------
    # 1. Stepped Royal-Blue Ziggurat Roof Terraces (Z = 4.24 -> 5.38)
    # ------------------------------------------------------------------
    # Tier 1: Outer sloped royal-blue roof deck transitioning from square cornice to octagonal step
    pb.add_frustum_oct(
        (0.0, 0.0), 4.24, 4.56,
        4.22, 4.22, 1.38,
        3.78, 3.78, 1.48,
        "Royal_Cobalt_Enamel", bevel=0.012,
    )
    # Tier 1 gold trim collar & travertine step lip
    pb.add_frustum_oct(
        (0.0, 0.0), 4.54, 4.62,
        3.82, 3.82, 1.50,
        3.76, 3.76, 1.48,
        "Brushed_Sovereign_Gold", bevel=0.006,
    )
    pb.add_frustum_oct(
        (0.0, 0.0), 4.60, 4.74,
        3.74, 3.74, 1.48,
        3.62, 3.62, 1.52,
        "Weathered_Travertine", bevel=0.010,
    )

    # Tier 2: Upper sloped royal-blue ziggurat deck rising to cupola drum base
    pb.add_frustum_oct(
        (0.0, 0.0), 4.72, 5.14,
        3.58, 3.58, 1.50,
        3.08, 3.08, 1.32,
        "Royal_Cobalt_Enamel", bevel=0.012,
    )
    # Tier 2 gold collar & stone step base for cupola
    pb.add_frustum_oct(
        (0.0, 0.0), 5.12, 5.20,
        3.12, 3.12, 1.34,
        3.06, 3.06, 1.31,
        "Brushed_Sovereign_Gold", bevel=0.006,
    )
    pb.add_frustum_oct(
        (0.0, 0.0), 5.18, 5.36,
        3.04, 3.04, 1.30,
        2.92, 2.92, 1.24,
        "Weathered_Travertine", bevel=0.010,
    )

    # Physical 3D standing-seam ribs lying 100% FLUSH on Tier 1 & Tier 2 royal-blue roof slopes!
    # Slope angle verification on -Y face:
    # Tier 1 rises dz=0.32 over dy=0.44 -> atan2(0.32, 0.44) = +36.0 deg around +X!
    # Tier 2 rises dz=0.42 over dy=0.50 -> atan2(0.42, 0.50) = +40.0 deg around +X!
    a_t1 = math.atan2(0.32, 0.44)
    a_t2 = math.atan2(0.42, 0.50)
    for side_idx in range(4):
        rz = side_idx * math.pi * 0.5
        rot = Matrix.Rotation(rz, 4, "Z")
        tilt_1 = Matrix.Rotation(a_t1, 4, "X")
        tilt_2 = Matrix.Rotation(a_t2, 4, "X")
        # Tier 1 standing seams (midpoint y=-4.00, z=4.40, length=0.54)
        for rx in (-2.55, -2.10, -1.65, -1.20, 1.20, 1.65, 2.10, 2.55):
            p1 = rot @ V((rx, -4.00, 4.415))
            pb.add_box(p1, (0.040, 0.52, 0.045), "Dark_Bronze_Recess", rot=rot @ tilt_1, bevel=0.004)
            if abs(abs(rx) - 2.10) < 0.08:
                p1g = rot @ V((rx, -4.01, 4.428))
                pb.add_box(p1g, (0.020, 0.50, 0.026), "Brushed_Sovereign_Gold", rot=rot @ tilt_1, bevel=0.003)

        # Sloped Blue Double-Chevron Roof Accent Panels lying 100% FLUSH on Tier 2 slope!
        # Tier 2 midpoint: y=-3.33, z=4.93, slope length=0.65
        for sx in (-1.0, +1.0):
            base_c = V((sx * 1.68, -3.33, 4.94))
            # Travertine sloped side cheeks neatly framing the chevron roof plate
            for dx_c in (-0.48, 0.48):
                pc = rot @ (base_c + V((dx_c, 0.0, 0.03)))
                pb.add_box(pc, (0.11, 0.64, 0.14), "Weathered_Travertine", rot=rot @ tilt_2, bevel=0.008)
            # Royal blue sloped recess plate flush on Tier 2
            pp = rot @ base_c
            pb.add_box(pp, (0.86, 0.62, 0.08), "Royal_Cobalt_Enamel", rot=rot @ tilt_2, bevel=0.005)
            # Crisp 3D Gold Double-Chevrons pointing DOWNWARD/OUTWARD (V over V) flush on the sloped blue plate!
            for off_y, hw in ((-0.10, 0.30), (0.11, 0.22)):
                for wing_s in (-1.0, +1.0):
                    v_rot = rot @ tilt_2 @ Matrix.Rotation(wing_s * math.radians(30.0), 4, "Z")
                    pv = rot @ (base_c + tilt_2 @ V((wing_s * hw * 0.44, off_y, 0.052)))
                    pb.add_box(pv, (hw * 0.96, 0.068, 0.028), "Brushed_Sovereign_Gold", rot=v_rot, bevel=0.004)

    # ------------------------------------------------------------------
    # 2. 4 Cardinal Stepped Art Deco Waterfall Buttresses (-Y, +X, +Y, -X)
    # ------------------------------------------------------------------
    # Delicate, deeply fluted organ-pipe cascade of travertine + gold ribs + glowing amber channels!
    # ZERO blocky box swallowing the ribs — every single flute and glowing slot reads crisply!
    for side_idx in range(4):
        rz = side_idx * math.pi * 0.5
        rot = Matrix.Rotation(rz, 4, "Z")

        def w_box(cx: float, cy: float, cz: float, sx: float, sy: float, sz: float, mat: str, bev: float = 0.007) -> None:
            pos = rot @ V((cx, cy, cz))
            pb.add_box(pos, (sx, sy, sz), mat, rot=rot, bevel=bev)

        # Symmetrical 9-fin slender organ-pipe cascade (stepped cleanly in BOTH Z height and Y depth!)
        # (x_offset, y_front_face, z_bottom, z_top, width_x)
        fin_specs = [
            (-0.88, -3.44, 4.46, 5.18, 0.14),
            (+0.88, -3.44, 4.46, 5.18, 0.14),
            (-0.66, -3.38, 4.46, 5.56, 0.14),
            (+0.66, -3.38, 4.46, 5.56, 0.14),
            (-0.44, -3.30, 4.48, 5.96, 0.14),
            (+0.44, -3.30, 4.48, 5.96, 0.14),
            (-0.22, -3.20, 4.54, 6.44, 0.14),
            (+0.22, -3.20, 4.54, 6.44, 0.14),
            # Tallest central twin-rib crowning fin rising cleanly up to the octagonal deck rim!
            (0.00, -3.12, 4.62, 6.86, 0.17),
        ]
        for fx, fy, zb, zt, fw in fin_specs:
            # Each fin ties cleanly back to y = -2.68 (cupola wall) with ZERO giant horizontal block!
            y_back = -2.66
            depth = abs(fy - y_back)
            w_box(fx, 0.5 * (fy + y_back), 0.5 * (zb + zt), fw, depth, zt - zb, "Weathered_Travertine", bev=0.009)
            # Crisp brushed-gold top crown cap & front vertical ridge trim on every fin
            w_box(fx, 0.5 * (fy + y_back), zt + 0.022, fw + 0.016, depth + 0.016, 0.048, "Brushed_Sovereign_Gold", bev=0.004)
            w_box(fx, fy - 0.012, 0.5 * (zb + zt), fw * 0.42, 0.036, zt - zb - 0.02, "Brushed_Sovereign_Gold", bev=0.004)

        # Bright warm glowing amber vertical light flutes deeply recessed between EVERY pair of fins!
        slot_specs = [
            (-0.77, -3.36, 4.52, 5.12),
            (+0.77, -3.36, 4.52, 5.12),
            (-0.55, -3.30, 4.52, 5.50),
            (+0.55, -3.30, 4.52, 5.50),
            (-0.33, -3.22, 4.58, 5.92),
            (+0.33, -3.22, 4.58, 5.92),
            (-0.11, -3.12, 4.66, 6.42),
            (+0.11, -3.12, 4.66, 6.42),
        ]
        for sx_p, sy_p, zb, zt in slot_specs:
            # Dark bronze channel backplate + glowing amber vertical rod clearly visible from front & 3/4!
            w_box(sx_p, sy_p + 0.12, 0.5 * (zb + zt), 0.095, 0.22, zt - zb + 0.04, "Dark_Bronze_Recess", bev=0.003)
            w_box(sx_p, sy_p + 0.01, 0.5 * (zb + zt), 0.052, 0.052, zt - zb, "Amber_Light_Flute", bev=0.006)

    roof_obj = pb.build_object(mats, col, parent=root)
    return [roof_obj]


def build_cupola_and_deck(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    root: bpy.types.Object,
) -> list[bpy.types.Object]:
    """Build the panoramic glazed observation cupola + glowing interior, octagonal landing pad, and 4 mooring clamps."""
    objs: list[bpy.types.Object] = []

    # ------------------------------------------------------------------
    # 1. Glazed Observation Cupola + Authentic Illuminated Interior (`cupola_observatory`)
    # ------------------------------------------------------------------
    pb_cup = PartBuilder("cupola_observatory", origin=(0.0, 0.0, 5.34))

    # Lower dark bronze & gold sill ring (Z = 5.34 -> 5.54)
    pb_cup.add_frustum_oct(
        (0.0, 0.0), 5.34, 5.46,
        2.88, 2.88, 1.20,
        2.84, 2.84, 1.18,
        "Anodized_Obsidian_Steel", bevel=0.008,
    )
    pb_cup.add_frustum_oct(
        (0.0, 0.0), 5.46, 5.53,
        2.86, 2.86, 1.19,
        2.82, 2.82, 1.17,
        "Brushed_Sovereign_Gold", bevel=0.005,
    )

    # Authentic Illuminated Command Room Interior (visible right through the real glass!)
    # Floor deck (Z = 5.44) & upper ceiling plate (Z = 6.32)
    pb_cup.add_cylinder((0.0, 0.0, 5.44), 2.56, 2.56, 0.10, 16, "Anodized_Obsidian_Steel", smooth=False)
    pb_cup.add_cylinder((0.0, 0.0, 6.32), 2.60, 2.60, 0.10, 16, "Dark_Bronze_Recess", smooth=False)
    # Central raised command dais & warmly lit circular tactical table
    pb_cup.add_cylinder((0.0, 0.0, 5.58), 1.32, 1.24, 0.18, 24, "Dark_Bronze_Recess", smooth=True)
    pb_cup.add_cylinder((0.0, 0.0, 5.82), 0.92, 0.96, 0.30, 24, "Anodized_Obsidian_Steel", smooth=True)
    pb_cup.add_ring_xy((0.0, 0.0), 0.62, 0.88, 5.97, 6.00, 24, "Amber_Interior_Glow", bevel=0.002)
    # Perimeter golden observation gallery handrail & vertical stanchions (visible right behind glass!)
    pb_cup.add_ring_xy((0.0, 0.0), 2.26, 2.33, 5.82, 5.86, 32, "Brushed_Sovereign_Gold", bevel=0.004)
    pb_cup.add_ring_xy((0.0, 0.0), 2.27, 2.32, 5.64, 5.67, 32, "Dark_Bronze_Recess", bevel=0.003)
    for k in range(16):
        a = (2.0 * math.pi * k) / 16.0
        px, py = 2.30 * math.cos(a), 2.30 * math.sin(a)
        pb_cup.add_box((px, py, 5.66), (0.045, 0.045, 0.38), "Brushed_Sovereign_Gold", rot=Matrix.Rotation(a, 4, "Z"), bevel=0.003)
    # 8 Heavy interior architectural columns + radial ceiling ribs
    for k in range(8):
        a = math.radians(22.5 + k * 45.0)
        cx_i, cy_i = 2.15 * math.cos(a), 2.15 * math.sin(a)
        pb_cup.add_box((cx_i, cy_i, 5.90), (0.14, 0.14, 0.84), "Dark_Bronze_Recess", rot=Matrix.Rotation(a, 4, "Z"), bevel=0.006)
        # Radial glowing warm ceiling light strip along each ceiling rib!
        rx_i, ry_i = 1.45 * math.cos(a), 1.45 * math.sin(a)
        pb_cup.add_box((rx_i, ry_i, 6.24), (1.35, 0.06, 0.04), "Amber_Interior_Glow", rot=Matrix.Rotation(a, 4, "Z"), bevel=0.003)
    # Continuous warm golden cove light ring tucked just inside the upper window transom!
    pb_cup.add_ring_xy((0.0, 0.0), 2.36, 2.52, 6.22, 6.27, 32, "Amber_Interior_Glow", bevel=0.002)
    pb_cup.add_ring_xy((0.0, 0.0), 1.85, 1.98, 6.25, 6.28, 32, "Amber_Interior_Glow", bevel=0.002)
    # Subtle warm interior wall glow ring around central core column so cupola feels deeply inhabited
    pb_cup.add_cylinder((0.0, 0.0, 5.95), 0.38, 0.42, 0.72, 16, "Brushed_Sovereign_Gold", smooth=True)
    pb_cup.add_ring_xy((0.0, 0.0), 0.42, 0.48, 5.75, 6.18, 16, "Amber_Interior_Glow", bevel=0.002)

    # Outer Panoramic Architectural Glazing (16-faceted slightly battered window drum, Z = 5.52 -> 6.32)
    n_panes = 24
    r_bot_glass = 2.74
    r_top_glass = 2.66
    z_gb, z_gt = 5.52, 6.32
    for i in range(n_panes):
        a0 = (2.0 * math.pi * i) / n_panes
        a1 = (2.0 * math.pi * (i + 1)) / n_panes
        am = 0.5 * (a0 + a1)
        chord_b = 2.0 * r_bot_glass * math.sin(math.pi / n_panes)
        chord_t = 2.0 * r_top_glass * math.sin(math.pi / n_panes)
        rm = 0.5 * (r_bot_glass + r_top_glass)
        # Thin solid pane of smoked architectural glass
        pane_rot = Matrix.Rotation(am + math.pi * 0.5, 4, "Z") @ Matrix.Rotation(math.atan2(r_bot_glass - r_top_glass, z_gt - z_gb), 4, "X")
        pb_cup.add_box(
            (rm * math.cos(am), rm * math.sin(am), 0.5 * (z_gb + z_gt)),
            (chord_b - 0.02, 0.018, z_gt - z_gb),
            "Cupola_Tinted_Glass",
            rot=pane_rot,
            bevel=0.0,
        )
        # Crisp dark-bronze vertical mullion between each glass pane!
        is_heavy = (i % 3 == 0)
        mul_rot = Matrix.Rotation(a0, 4, "Z") @ Matrix.Rotation(math.atan2(-(r_bot_glass - r_top_glass), z_gt - z_gb), 4, "Y")
        pb_cup.add_box(
            ((rm + 0.02) * math.cos(a0), (rm + 0.02) * math.sin(a0), 0.5 * (z_gb + z_gt)),
            (0.085 if is_heavy else 0.055, 0.075 if is_heavy else 0.042, z_gt - z_gb + 0.03),
            "Dark_Bronze_Recess",
            rot=mul_rot,
            bevel=0.004,
        )
        # Subtle gold bead on every 3rd major structural mullion
        if is_heavy:
            pb_cup.add_box(
                ((rm + 0.062) * math.cos(a0), (rm + 0.062) * math.sin(a0), 0.5 * (z_gb + z_gt)),
                (0.022, 0.028, z_gt - z_gb),
                "Brushed_Sovereign_Gold",
                rot=mul_rot,
                bevel=0.003,
            )

    # Horizontal Art Deco transom bar dividing main windows & upper clerestory strip (Z = 6.08)
    pb_cup.add_ring_xy((0.0, 0.0), 2.66, 2.75, 6.06, 6.10, 24, "Dark_Bronze_Recess", bevel=0.004)
    pb_cup.add_ring_xy((0.0, 0.0), 2.73, 2.77, 6.07, 6.095, 24, "Brushed_Sovereign_Gold", bevel=0.002)

    # Upper Projecting Cupola Brow Cornice (Z = 6.32 -> 6.62)
    pb_cup.add_frustum_oct(
        (0.0, 0.0), 6.32, 6.42,
        2.74, 2.74, 1.14,
        2.86, 2.86, 1.19,
        "Brushed_Sovereign_Gold", bevel=0.006,
    )
    pb_cup.add_frustum_oct(
        (0.0, 0.0), 6.42, 6.64,
        2.88, 2.88, 1.20,
        2.96, 2.96, 1.24,
        "Anodized_Obsidian_Steel", bevel=0.008,
    )

    objs.append(pb_cup.build_object(mats, col, parent=root))

    # ------------------------------------------------------------------
    # 2. Octagonal Rooftop Landing / Mooring Deck (`balloon_pad`, Z = 6.62 -> 7.08)
    # ------------------------------------------------------------------
    pb_pad = PartBuilder("balloon_pad", origin=(0.0, 0.0, 6.62))

    # Lower gold perimeter accent rail under chamfered crown fascia
    pb_pad.add_frustum_oct(
        (0.0, 0.0), 6.62, 6.70,
        3.00, 3.00, 1.25,
        2.98, 2.98, 1.24,
        "Brushed_Sovereign_Gold", bevel=0.006,
    )
    # Sloped dark anodized slate-obsidian octagonal crown fascia (Z = 6.70 -> 7.04)
    pb_pad.add_frustum_oct(
        (0.0, 0.0), 6.70, 7.04,
        2.96, 2.96, 1.23,
        2.78, 2.78, 1.16,
        "Anodized_Obsidian_Steel", bevel=0.010,
    )
    # Top beveled brushed-gold perimeter parapet trim ring (Z = 7.02 -> 7.08)
    pb_pad.add_frustum_oct(
        (0.0, 0.0), 7.01, 7.075,
        2.81, 2.81, 1.17,
        2.74, 2.74, 1.14,
        "Brushed_Sovereign_Gold", bevel=0.005,
    )
    # Flat dark slate composite armor landing deck surface (Z = 7.08)
    pb_pad.add_frustum_oct(
        (0.0, 0.0), 7.04, 7.09,
        2.68, 2.68, 1.11,
        2.66, 2.66, 1.10,
        "Anodized_Obsidian_Steel", bevel=0.006,
    )

    # Physical 3D deck-plate panel seams (8 radial + octagonal seam channels) for realistic light catch!
    for k in range(8):
        a = k * math.pi * 0.25
        pb_pad.add_box(
            (1.32 * math.cos(a), 1.32 * math.sin(a), 7.092),
            (2.58, 0.018, 0.008),
            "Dark_Bronze_Recess",
            rot=Matrix.Rotation(a, 4, "Z"),
            bevel=0.002,
        )

    # Inlaid Concentric Brushed-Gold Landing Circles & Radial Guide Tick Marks (Z = 7.095)
    # Outer circular gold landing ring (R = 2.02 -> 2.09)
    pb_pad.add_ring_xy((0.0, 0.0), 2.02, 2.09, 7.088, 7.102, 48, "Brushed_Sovereign_Gold", bevel=0.003)
    # Mid fine recessed bronze ring
    pb_pad.add_ring_xy((0.0, 0.0), 1.94, 2.01, 7.088, 7.098, 48, "Dark_Bronze_Recess", bevel=0.002)
    # Inner circular gold mooring ring (R = 1.44 -> 1.50)
    pb_pad.add_ring_xy((0.0, 0.0), 1.44, 1.50, 7.088, 7.102, 48, "Brushed_Sovereign_Gold", bevel=0.003)
    # Subtle central gold cross/compass medallion at center of pad
    pb_pad.add_ring_xy((0.0, 0.0), 0.34, 0.38, 7.088, 7.100, 32, "Brushed_Sovereign_Gold", bevel=0.002)
    for k in range(8):
        a = k * math.pi * 0.25
        pb_pad.add_box(
            (1.74 * math.cos(a), 1.74 * math.sin(a), 7.096),
            (0.42, 0.036, 0.010),
            "Brushed_Sovereign_Gold",
            rot=Matrix.Rotation(a, 4, "Z"),
            bevel=0.002,
        )

    # 16 Warm Glowing Amber Perimeter Marker Lights embedded along the octagonal gold rim!
    # Look at the concept art: crisp bright warm amber dot beacons spaced evenly around the pad rim!
    oct_r = 2.76
    oct_ch = 1.15
    oct_verts = [
        V((-oct_r + oct_ch, -oct_r, 7.08)),
        V((oct_r - oct_ch, -oct_r, 7.08)),
        V((oct_r, -oct_r + oct_ch, 7.08)),
        V((oct_r, oct_r - oct_ch, 7.08)),
        V((oct_r - oct_ch, oct_r, 7.08)),
        V((-oct_r + oct_ch, oct_r, 7.08)),
        V((-oct_r, oct_r - oct_ch, 7.08)),
        V((-oct_r, -oct_r + oct_ch, 7.08)),
    ]
    for i in range(8):
        v0 = oct_verts[i]
        v1 = oct_verts[(i + 1) % 8]
        for t in (0.28, 0.72):
            p = v0.lerp(v1, t)
            # Small dark bezel housing + glowing amber beacon jewel
            pb_pad.add_cylinder((p.x, p.y, 7.082), 0.048, 0.042, 0.028, 12, "Dark_Bronze_Recess", smooth=True)
            pb_pad.add_cylinder((p.x, p.y, 7.098), 0.030, 0.024, 0.024, 12, "Amber_Light_Flute", smooth=True)

    objs.append(pb_pad.build_object(mats, col, parent=root))

    # ------------------------------------------------------------------
    # 3. 4 Heavy Articulated Mechanical Mooring Clamps (`mooring_clamp_01..04`)
    # ------------------------------------------------------------------
    # Positioned at the 4 diagonal octagonal corners (45, 135, 225, 315 deg), facing inward!
    clamp_angles = [
        ("mooring_clamp_01", math.radians(-45.0)),   # Front-Right diagonal
        ("mooring_clamp_02", math.radians(-135.0)),  # Front-Left diagonal
        ("mooring_clamp_03", math.radians(135.0)),   # Back-Left diagonal
        ("mooring_clamp_04", math.radians(45.0)),    # Back-Right diagonal
    ]
    r_clamp = 2.26
    z_deck = 7.09

    for cname, ang in clamp_angles:
        cx = r_clamp * math.cos(ang)
        cy = r_clamp * math.sin(ang)
        # Build clamp in local coordinates facing +X (inward), then rotate by (ang + pi) around Z!
        pb_cl = PartBuilder(cname, origin=(0.0, 0.0, 0.0))

        # Heavy bolted trapezoidal mounting plate resting solidly on the landing deck (Z = 0 -> 0.06)
        base_poly = [
            (-0.34, -0.32),
            (0.28, -0.26),
            (0.28, 0.26),
            (-0.34, 0.32),
        ]
        pb_cl.add_prism_xy(base_poly, 0.0, 0.065, "Anodized_Obsidian_Steel", bevel=0.008)
        # 6 heavy hex mounting bolts on base flange
        for bx, by in ((-0.26, -0.24), (0.0, -0.22), (0.20, -0.20), (-0.26, 0.24), (0.0, 0.22), (0.20, 0.20)):
            pb_cl.add_cylinder((bx, by, 0.075), 0.028, 0.025, 0.024, 6, "Brushed_Sovereign_Gold", smooth=False)

        # Twin chunky beveled armored side cheek housings (left & right of the central jaw)
        cheek_profile_xz = [
            (-0.30, 0.05),
            (0.24, 0.05),
            (0.28, 0.16),
            (0.14, 0.36),
            (-0.16, 0.42),
            (-0.32, 0.28),
        ]
        for sy in (-1.0, +1.0):
            y0 = sy * 0.13 if sy > 0 else -0.24
            y1 = 0.24 if sy > 0 else -0.13
            pb_cl.add_prism_xz(cheek_profile_xz, y0, y1, "Anodized_Obsidian_Steel", bevel=0.012)
            # Crisp brushed-gold armored accent strip along outer face of each cheek
            trim_xz = [
                (-0.24, 0.12),
                (0.16, 0.12),
                (0.10, 0.30),
                (-0.14, 0.34),
            ]
            ty0 = 0.235 if sy > 0 else -0.265
            ty1 = 0.265 if sy > 0 else -0.235
            pb_cl.add_prism_xz(trim_xz, ty0, ty1, "Brushed_Sovereign_Gold", bevel=0.006)

        # Heavy articulated curved locking claw / jaw arching inward toward pad center (+X)!
        claw_profile_xz = [
            (-0.22, 0.14),
            (0.06, 0.14),
            (0.12, 0.26),
            (0.32, 0.32),
            (0.42, 0.22),  # Inward-hooking locking beak tip!
            (0.34, 0.19),
            (0.22, 0.24),
            (0.04, 0.46),  # High armored dorsal ridge matching concept art clamp silhouette!
            (-0.18, 0.48),
            (-0.32, 0.34),
        ]
        pb_cl.add_prism_xz(claw_profile_xz, -0.125, 0.125, "Anodized_Obsidian_Steel", bevel=0.012)
        # Dorsal gold spine plate over the claw ridge
        spine_xz = [
            (-0.16, 0.46),
            (0.04, 0.44),
            (0.28, 0.31),
            (0.24, 0.36),
            (0.03, 0.50),
            (-0.19, 0.51),
        ]
        pb_cl.add_prism_xz(spine_xz, -0.075, 0.075, "Brushed_Sovereign_Gold", bevel=0.006)

        # Heavy transverse brass pivot axle pin & hydraulic actuator cylinder inside recess!
        pb_cl.add_cylinder(
            (-0.08, 0.0, 0.24), 0.052, 0.052, 0.54, 16,
            "Brushed_Sovereign_Gold", rot=Matrix.Rotation(math.pi * 0.5, 4, "X"), smooth=True,
        )
        pb_cl.add_cylinder(
            (0.14, 0.0, 0.16), 0.042, 0.038, 0.28, 12,
            "Dark_Bronze_Recess", rot=Matrix.Rotation(math.radians(52.0), 4, "Y"), smooth=True,
        )
        # Restrained recessed amber status diode on the rear housing (sleek heavy mechanical look)
        pb_cl.add_box((-0.315, 0.0, 0.27), (0.025, 0.065, 0.022), "Amber_Interior_Glow", bevel=0.003)

        cl_obj = pb_cl.build_object(mats, col, parent=root)
        cl_obj.location = V((cx, cy, z_deck))
        cl_obj.rotation_euler = (0.0, 0.0, ang + math.pi)  # Local +X points radially inward toward (0,0)!
        objs.append(cl_obj)

    return objs
