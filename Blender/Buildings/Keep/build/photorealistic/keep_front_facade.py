"""Photorealistic Keep — Front Facade: Sally-Port Gatehouse, Blast Door, Blue Gable, Sunburst & Winged Sword."""

from __future__ import annotations

import math
import bpy
from mathutils import Matrix, Vector as V

from geom_utils import PartBuilder


def _gable_top_z(x: float) -> float:
    """Exact height of the royal-blue frieze + central peaked gable at horizontal X."""
    ax = abs(x)
    if ax >= 1.56:
        return 4.12
    # Smooth Art Deco angled peak from (1.56, 4.12) up to (0.0, 4.94)
    return 4.94 - (ax / 1.56) * (4.94 - 4.12)


def build_front_facade(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    root: bpy.types.Object,
) -> list[bpy.types.Object]:
    """Build the front wall, chamfered gatehouse surround, armored shutter, and sculpted winged-sword frieze."""
    pb = PartBuilder("gatehouse_frame")

    # ------------------------------------------------------------------
    # 1. Front Lower Curtain Wall & Flanking Amber Light Alcoves
    # ------------------------------------------------------------------
    # Ground plinth footing (Z = 0.00 -> 0.16) flanking the gate opening
    for sx in (-1.0, +1.0):
        pb.add_box((sx * 2.58, -4.24, 0.08), (1.16, 0.34, 0.16), "Travertine_Plinth", bevel=0.008)
        # Outer stone pier adjoining corner tower (X in [2.88..3.16])
        pb.add_ashlar_pier(
            min(sx * 2.88, sx * 3.16), max(sx * 2.88, sx * 3.16),
            -4.38, -3.92, 0.16, 3.18, "Weathered_Travertine", course_h=0.42,
        )
        # Inner stone pier adjoining gatehouse frame (X in [1.98..2.22])
        pb.add_ashlar_pier(
            min(sx * 1.98, sx * 2.22), max(sx * 1.98, sx * 2.22),
            -4.38, -3.92, 0.16, 3.18, "Weathered_Travertine", course_h=0.42,
        )
        # Recessed vertical glowing light alcove (X in [2.22..2.88], center 2.55)
        ax = sx * 2.55
        pb.add_box((ax, -4.16, 1.66), (0.68, 0.08, 3.00), "Dark_Bronze_Recess", bevel=0.004)
        # 4 brushed-gold vertical flutes
        for rx in (-0.27, -0.09, 0.09, 0.27):
            pb.add_box((ax + rx, -4.26, 1.66), (0.044, 0.14, 2.94), "Brushed_Sovereign_Gold", bevel=0.005)
        # 3 warm glowing amber vertical light tubes (Art Deco stepped heights)
        for tx, z_top in ((-0.18, 2.38), (0.0, 2.94), (0.18, 2.38)):
            z_bot = 0.28
            pb.add_box((ax + tx, -4.22, 0.5 * (z_bot + z_top)), (0.042, 0.046, z_top - z_bot), "Amber_Light_Flute", bevel=0.006)
        # Gold base sill & top cap for light alcove
        pb.add_box((ax, -4.28, 0.20), (0.68, 0.18, 0.08), "Brushed_Sovereign_Gold", bevel=0.005)
        pb.add_box((ax, -4.28, 3.12), (0.68, 0.18, 0.08), "Brushed_Sovereign_Gold", bevel=0.005)

    # Spandrel masonry filling between outer gate arch shoulders and frieze sill (Z = 2.40 -> 3.18)
    for sx in (-1.0, +1.0):
        # Triangular/trapezoidal masonry spandrel fill behind arch shoulders
        spandrel = [
            (sx * 1.48, 2.74),
            (sx * 2.02, 2.24),
            (sx * 2.02, 3.18),
            (sx * 1.48, 3.18),
        ]
        if sx < 0:
            spandrel = list(reversed(spandrel))
        pb.add_prism_xz(spandrel, -4.34, -3.96, "Weathered_Travertine", bevel=0.008)
    # Recessed dark-blue/stone header behind gate top arch
    pb.add_box((0.0, -4.16, 3.04), (3.00, 0.34, 0.30), "Weathered_Travertine", bevel=0.008)

    # ------------------------------------------------------------------
    # 2. Monumental Stepped Chamfered Sally-Port Arch Surround
    # ------------------------------------------------------------------
    # Clear opening: half_w = 1.28, straight up to 1.96, chamfer 0.44 up to flat top 2.40
    # Tier A: Outer heavy travertine stepped surround
    pb.add_arch_frame_xz(
        half_w_in=1.70, h_straight_in=2.14, h_top_in=2.86, chamfer_in=0.56,
        thickness=0.28, y0=-4.44, y1=-3.94, mat="Weathered_Travertine",
        z_base=0.0, bevel=0.012,
    )
    # Tier B: Dark bronze shadow reveal step
    pb.add_arch_frame_xz(
        half_w_in=1.60, h_straight_in=2.10, h_top_in=2.76, chamfer_in=0.52,
        thickness=0.11, y0=-4.52, y1=-4.02, mat="Dark_Bronze_Recess",
        z_base=0.0, bevel=0.006,
    )
    # Tier C: Bold outer brushed-gold Art Deco stepped arch band (projecting to Y = -4.60)
    pb.add_arch_frame_xz(
        half_w_in=1.46, h_straight_in=2.04, h_top_in=2.62, chamfer_in=0.48,
        thickness=0.15, y0=-4.60, y1=-4.40, mat="Brushed_Sovereign_Gold",
        z_base=0.0, bevel=0.008,
    )
    # Tier D: Recessed dark bronze step groove between outer and inner gold moldings
    pb.add_arch_frame_xz(
        half_w_in=1.39, h_straight_in=2.00, h_top_in=2.55, chamfer_in=0.46,
        thickness=0.08, y0=-4.56, y1=-4.24, mat="Dark_Bronze_Recess",
        z_base=0.0, bevel=0.005,
    )
    # Tier E: Inner bold brushed-gold portal trim ring (projecting to Y = -4.63)
    pb.add_arch_frame_xz(
        half_w_in=1.28, h_straight_in=1.96, h_top_in=2.44, chamfer_in=0.44,
        thickness=0.12, y0=-4.63, y1=-4.28, mat="Brushed_Sovereign_Gold",
        z_base=0.0, bevel=0.008,
    )
    # Deep dark anodized portal tunnel reveal (Y = -4.30 -> -3.90)
    pb.add_arch_frame_xz(
        half_w_in=1.26, h_straight_in=1.95, h_top_in=2.42, chamfer_in=0.43,
        thickness=0.14, y0=-4.30, y1=-3.88, mat="Anodized_Obsidian_Steel",
        z_base=0.0, bevel=0.006,
    )

    # Heavy bronze/stone ground pedestals anchoring the gold arch legs cleanly at Z = 0
    for sx in (-1.0, +1.0):
        pb.add_box((sx * 1.62, -4.48, 0.12), (0.76, 0.36, 0.24), "Travertine_Plinth", bevel=0.010)
        pb.add_box((sx * 1.50, -4.56, 0.14), (0.48, 0.22, 0.28), "Brushed_Sovereign_Gold", bevel=0.008)

    # Vertical Column of 7 Glowing Warm Amber Portal Jamb Lights on EACH side — clearly visible right beside shutter!
    for sx in (-1.0, +1.0):
        # Dark recessed vertical channel lining inner jamb right in front of the blast shutter
        pb.add_box((sx * 1.265, -4.18, 1.04), (0.06, 0.18, 1.84), "Dark_Bronze_Recess", bevel=0.004)
        for i in range(7):
            lz = 0.24 + i * 0.255
            # Glowing amber slot lamp projecting cleanly into the gate reveal beside the dark slats!
            pb.add_box((sx * 1.245, -4.16, lz), (0.045, 0.095, 0.125), "Amber_Light_Flute", bevel=0.006)
            pb.add_box((sx * 1.255, -4.16, lz - 0.075), (0.058, 0.11, 0.022), "Brushed_Sovereign_Gold", bevel=0.003)

    # Overhead shutter roller lintel housing inside top portal recess
    pb.add_box((0.0, -4.08, 2.38), (2.48, 0.32, 0.12), "Anodized_Obsidian_Steel", bevel=0.006)

    # ------------------------------------------------------------------
    # 3. Royal-Blue Upper Frieze & Peaked Pentagonal Art Deco Gable
    # ------------------------------------------------------------------
    # Solid dark structural masonry backing behind blue frieze (Z = 3.16 -> 4.94)
    frieze_back_pts = [
        (-3.16, 3.14),
        (3.16, 3.14),
        (3.16, 4.18),
        (1.56, 4.18),
        (0.0, 4.96),
        (-1.56, 4.18),
        (-3.16, 4.18),
    ]
    pb.add_prism_xz(frieze_back_pts, -4.34, -3.92, "Weathered_Travertine", bevel=0.010)

    # Deep Royal Cobalt-Blue Enameled Frieze Panel (recessed slightly inside gold moldings!)
    blue_panel_pts = [
        (-3.10, 3.20),
        (3.10, 3.20),
        (3.10, 4.08),
        (1.54, 4.08),
        (0.0, 4.86),
        (-1.54, 4.08),
        (-3.10, 4.08),
    ]
    pb.add_prism_xz(blue_panel_pts, -4.40, -4.28, "Royal_Cobalt_Enamel", bevel=0.006)

    # Horizontal Lower Brushed-Gold Frieze Sill Molding (Z = 3.14 -> 3.24)
    pb.add_box((0.0, -4.42, 3.18), (6.32, 0.24, 0.10), "Brushed_Sovereign_Gold", bevel=0.006)
    pb.add_box((0.0, -4.39, 3.25), (6.26, 0.16, 0.04), "Dark_Bronze_Recess", bevel=0.003)

    # Upper Stepped Brushed-Gold Cornice + Peaked Gable Molding (following frieze_top contour!)
    # Outer horizontal gold segments left & right of gable (|X| in [1.52..3.16])
    for sx in (-1.0, +1.0):
        pb.add_box((sx * 2.34, -4.44, 4.14), (1.66, 0.28, 0.11), "Brushed_Sovereign_Gold", bevel=0.007)
        pb.add_box((sx * 2.34, -4.46, 4.26), (1.66, 0.34, 0.14), "Weathered_Travertine", bevel=0.010)
    # Angled peaked gable gold & stone moldings (two crisp slopes meeting cleanly at X = 0, Z = 4.96)
    for sx in (-1.0, +1.0):
        # Gold gable fascia bar
        g_gold = [
            (sx * 1.58, 4.06),
            (0.0, 4.86),
            (0.0, 5.00),
            (sx * 1.62, 4.20),
        ]
        if sx < 0:
            g_gold = list(reversed(g_gold))
        pb.add_prism_xz(g_gold, -4.52, -4.30, "Brushed_Sovereign_Gold", bevel=0.007)

        # Heavy weathered travertine hood coping crowning the gable peak!
        g_stone = [
            (sx * 1.60, 4.19),
            (0.0, 4.99),
            (0.0, 5.13),
            (sx * 1.66, 4.33),
        ]
        if sx < 0:
            g_stone = list(reversed(g_stone))
        pb.add_prism_xz(g_stone, -4.56, -4.20, "Weathered_Travertine", bevel=0.010)

        # Inner recessed thin gold pinstripe lining the inside of the blue gable
        g_pin = [
            (sx * 1.48, 4.02),
            (0.0, 4.77),
            (0.0, 4.82),
            (sx * 1.50, 4.07),
        ]
        if sx < 0:
            g_pin = list(reversed(g_pin))
        pb.add_prism_xz(g_pin, -4.44, -4.36, "Brushed_Sovereign_Gold", bevel=0.004)

    gate_obj = pb.build_object(mats, col, parent=root)

    # ------------------------------------------------------------------
    # 4. Separate Armored Blast Shutter Door (`portcullis`)
    # ------------------------------------------------------------------
    pb_door = PartBuilder("portcullis", origin=(0.0, -3.98, 0.0))
    # Dark solid door backing plate
    pb_door.add_box((0.0, -3.95, 1.21), (2.52, 0.06, 2.40), "Anodized_Obsidian_Steel", bevel=0.0)
    # 8 Heavy horizontal beveled interlocking gunmetal armor slats
    n_slats = 8
    total_dh = 2.42
    slat_h = total_dh / n_slats
    for i in range(n_slats):
        z0 = i * slat_h
        z1 = (i + 1) * slat_h
        zc = 0.5 * (z0 + z1)
        # Clip top 2 slats smoothly inside the 45-deg chamfered portal opening!
        if z1 <= 1.98:
            sw = 2.52
        else:
            # Width tapers cleanly along the 45 deg chamfer
            over = zc - 1.96
            sw = max(1.66, 2.52 - 2.0 * max(0.0, over))
        # Main beveled slat body
        pb_door.add_box((0.0, -4.02, zc), (sw, 0.11, slat_h - 0.016), "Blast_Door_Armor", bevel=0.009)
        # Subtle recessed horizontal reinforcement groove / lip at top of each slat
        pb_door.add_box((0.0, -4.075, zc - slat_h * 0.28), (sw - 0.06, 0.018, 0.024), "Anodized_Obsidian_Steel", bevel=0.003)
        # Subtle edge bolt/rivet plates along left & right edges of each slat
        for sx in (-1.0, +1.0):
            pb_door.add_box((sx * (sw * 0.5 - 0.08), -4.08, zc), (0.045, 0.018, 0.045), "Dark_Bronze_Recess", bevel=0.004)

    # Heavy rubberized/steel bottom threshold bumper at Z = 0.0
    pb_door.add_box((0.0, -4.04, 0.03), (2.54, 0.13, 0.06), "Anodized_Obsidian_Steel", bevel=0.006)

    # Iconic Stacked Double Brushed-Gold Chevrons (V over V) centered on the blast door!
    pb_door.add_chevron_xz(0.0, 1.54, 0.34, 0.25, 0.068, -4.11, -4.05, "Brushed_Sovereign_Gold", bevel=0.005)
    pb_door.add_chevron_xz(0.0, 1.26, 0.34, 0.25, 0.068, -4.11, -4.05, "Brushed_Sovereign_Gold", bevel=0.005)

    door_obj = pb_door.build_object(mats, col, parent=root)

    # ------------------------------------------------------------------
    # 5. Sculpted 3D Sunburst, Heroic Broadsword & Layered Spread Wings
    # ------------------------------------------------------------------
    pb_emb = PartBuilder("emblem_winged_sword", origin=(0.0, -4.48, 3.72))

    # 5A. Upper Semicircular Solar Hub & 21 Tapered 3D Sunburst Rays (sits ABOVE crossguard!)
    hub_cx, hub_cz = 0.0, 3.86
    # True semicircular gold solar dome sitting cleanly ABOVE the crossguard (zero circle hanging below!)
    semi_pts = []
    for k in range(17):
        a = math.radians(k * 180.0 / 16.0)
        semi_pts.append((hub_cx + 0.34 * math.cos(a), hub_cz + 0.34 * math.sin(a)))
    pb_emb.add_prism_xz(semi_pts, -4.48, -4.38, "Brushed_Sovereign_Gold", bevel=0.012, segments=2)

    n_rays = 21
    for i in range(n_rays):
        ang = math.radians(6.0 + i * (168.0 / (n_rays - 1)))
        dx, dz = math.cos(ang), math.sin(ang)
        if abs(ang - math.pi * 0.5) < math.radians(5.0):
            continue
        best_r = 0.32
        for step_r in [0.32 + k * 0.02 for k in range(1, 68)]:
            px = hub_cx + dx * step_r
            pz = hub_cz + dz * step_r
            limit_z = (4.76 - (abs(px) / 1.50) * 0.74) if abs(px) < 1.50 else 4.02
            if pz >= limit_z or abs(px) >= 1.52:
                break
            best_r = step_r

        is_primary = (i % 2 == 0)
        r_end = best_r if is_primary else best_r * 0.90
        r_start = 0.24
        w_base = 0.036 if is_primary else 0.024
        w_tip = 0.011 if is_primary else 0.007
        perp_x, perp_z = -dz, dx

        ray_poly = [
            (hub_cx + dx * r_start - perp_x * w_base, hub_cz + dz * r_start - perp_z * w_base),
            (hub_cx + dx * r_end - perp_x * w_tip, hub_cz + dz * r_end - perp_z * w_tip),
            (hub_cx + dx * (r_end + 0.02), hub_cz + dz * (r_end + 0.02)),
            (hub_cx + dx * r_end + perp_x * w_tip, hub_cz + dz * r_end + perp_z * w_tip),
            (hub_cx + dx * r_start + perp_x * w_base, hub_cz + dz * r_start + perp_z * w_base),
        ]
        y_front = -4.465 if is_primary else -4.445
        pb_emb.add_prism_xz(ray_poly, y_front, -4.38, "Brushed_Sovereign_Gold", bevel=0.004, segments=1)

    # 5B. High-Relief 3D Sculpted Spread Eagle / Angelic Wings (Dense, Lush, Strictly Inside Blue Frieze!)
    for mirror in (False, True):
        # Sweeping sculpted upper wing bow / shoulder bar (clamped strictly <= Z = 4.02 so ZERO cornice clipping!)
        bow_pts, bow_w, bow_t = [], [], []
        for k in range(13):
            u = k / 12.0
            bx = 0.26 + u * 2.72
            bz = min(4.02, 3.74 + 0.11 * math.sin(u * math.pi * 0.85) + 0.14 * (u ** 1.35))
            by = -4.53 + 0.045 * u
            bow_pts.append(V((bx, by, bz)))
            bow_w.append(0.082 * (1.0 - 0.68 * u) + 0.014)
            bow_t.append(0.064 * (1.0 - 0.44 * u) + 0.014)
        pb_emb.add_lofted_feather(bow_pts, bow_w, bow_t, "Brushed_Sovereign_Gold", mirror_x=mirror)

        # Tier 3 (Primary Flight Feathers — 11 dense overlapping sweeping feathers reaching X = 3.04, Z <= 4.03!)
        n_prim = 11
        for i in range(n_prim):
            u = i / (n_prim - 1)
            x0 = 0.72 + (1.0 - u) * 0.80
            z0 = 3.84 - u * 0.48
            length = 1.56 - u * 0.42
            ang_start = math.radians(6.0 - u * 20.0)
            ang_curve = math.radians(10.0 - u * 8.0)
            y_layer = -4.455 - (1.0 - u) * 0.015

            spine, widths, thicks = [], [], []
            for s in range(7):
                t = s / 6.0
                a = ang_start + ang_curve * (t ** 1.35)
                px = min(3.04, x0 + math.cos(a) * (length * t))
                pz = max(3.25, min(4.03, z0 + math.sin(a) * (length * t)))
                py = y_layer - 0.024 * math.sin(t * math.pi)
                spine.append(V((px, py, pz)))
                w = (0.078 - u * 0.010) * math.sin(min(1.0, t * 0.88 + 0.12) * math.pi) ** 0.72
                widths.append(0.0 if s == 6 else max(0.013, w))
                thicks.append(0.0 if s == 6 else (0.044 * (1.0 - 0.62 * t) + 0.010))
            pb_emb.add_lofted_feather(spine, widths, thicks, "Brushed_Sovereign_Gold", mirror_x=mirror)

        # Tier 2 (Middle Secondary Feathers — 13 lush overlapping feathers bridging inner to outer!)
        n_sec = 13
        for i in range(n_sec):
            u = i / (n_sec - 1)
            x0 = 0.34 + u * 1.66
            z0 = min(3.98, 3.74 + 0.11 * math.sin(u * math.pi * 0.85) + 0.12 * (u ** 1.3))
            length = 0.60 + u * 0.54
            ang_start = math.radians(-36.0 + u * 40.0)
            ang_curve = math.radians(14.0 - u * 5.0)
            y_layer = -4.505 - u * 0.012

            spine, widths, thicks = [], [], []
            for s in range(6):
                t = s / 5.0
                a = ang_start + ang_curve * (t ** 1.3)
                px = min(3.00, x0 + math.cos(a) * (length * t))
                pz = max(3.26, min(4.01, z0 + math.sin(a) * (length * t)))
                py = y_layer - 0.022 * math.sin(t * math.pi)
                spine.append(V((px, py, pz)))
                w = 0.074 * math.sin(min(1.0, t * 0.86 + 0.14) * math.pi) ** 0.70
                widths.append(0.0 if s == 5 else max(0.012, w))
                thicks.append(0.0 if s == 5 else (0.045 * (1.0 - 0.58 * t) + 0.010))
            pb_emb.add_lofted_feather(spine, widths, thicks, "Brushed_Sovereign_Gold", mirror_x=mirror)

        # Tier 1 (Upper Coverts — 11 crisp overlapping shoulder feathers)
        n_cov = 11
        for i in range(n_cov):
            u = i / (n_cov - 1)
            x0 = 0.30 + u * 1.52
            z0 = min(3.98, 3.76 + 0.12 * math.sin(u * math.pi * 0.85) + 0.12 * (u ** 1.35))
            length = 0.35 + u * 0.24
            ang_start = math.radians(-38.0 + u * 44.0)
            y_layer = -4.548 - u * 0.008

            spine, widths, thicks = [], [], []
            for s in range(5):
                t = s / 4.0
                a = ang_start + math.radians(10.0) * (t ** 1.2)
                px = min(2.96, x0 + math.cos(a) * (length * t))
                pz = max(3.30, min(4.00, z0 + math.sin(a) * (length * t)))
                py = y_layer - 0.018 * math.sin(t * math.pi)
                spine.append(V((px, py, pz)))
                w = 0.060 * math.sin(min(1.0, t * 0.85 + 0.15) * math.pi) ** 0.68
                widths.append(0.0 if s == 4 else max(0.010, w))
                thicks.append(0.0 if s == 4 else (0.044 * (1.0 - 0.52 * t) + 0.010))
            pb_emb.add_lofted_feather(spine, widths, thicks, "Brushed_Sovereign_Gold", mirror_x=mirror)

    # 5C. Heroic 3D Sculpted Broadsword — Razor-Crisp Flat-Faceted Diamond Blade!
    pommel_poly = [
        (0.0, 4.84), (0.088, 4.74), (0.056, 4.62), (-0.056, 4.62), (-0.088, 4.74),
    ]
    pb_emb.add_prism_xz(pommel_poly, -4.65, -4.46, "Brushed_Sovereign_Gold", bevel=0.014, segments=2)

    pb_emb.add_cylinder((0.0, -4.55, 4.29), 0.052, 0.044, 0.66, 12, "Dark_Bronze_Recess", smooth=True)
    for k in range(6):
        gz = 4.03 + k * 0.105
        pb_emb.add_cylinder((0.0, -4.55, gz), 0.068, 0.064, 0.036, 12, "Brushed_Sovereign_Gold", smooth=True)

    guard_poly = [
        (-0.56, 3.81),
        (-0.44, 3.95),
        (-0.14, 3.98),
        (0.0, 4.04),
        (0.14, 3.98),
        (0.44, 3.95),
        (0.56, 3.81),
        (0.46, 3.78),
        (0.18, 3.85),
        (0.0, 3.78),
        (-0.18, 3.85),
        (-0.46, 3.78),
    ]
    pb_emb.add_prism_xz(guard_poly, -4.69, -4.46, "Brushed_Sovereign_Gold", bevel=0.014, segments=2)
    boss_poly = [(0.0, 4.08), (0.14, 3.92), (0.0, 3.72), (-0.14, 3.92)]
    pb_emb.add_prism_xz(boss_poly, -4.75, -4.58, "Brushed_Sovereign_Gold", bevel=0.014, segments=2)

    # Razor-crisp flat-faceted diamond-section forged broadsword blade (Z = 3.84 -> tip at 2.26!)
    import bmesh as _bm
    sub_b = _bm.new()
    # Cross-section stations: (z, half_width, y_back, y_edge, y_ridge)
    stations = [
        (3.84, 0.142, -4.56, -4.655, -4.755),
        (3.40, 0.126, -4.57, -4.660, -4.755),
        (2.86, 0.108, -4.58, -4.665, -4.750),
        (2.58, 0.092, -4.59, -4.665, -4.742),
    ]
    b_rings = []
    for sz, hw, yb, ye, yr in stations:
        b_rings.append([
            sub_b.verts.new((-hw, ye, sz)),
            sub_b.verts.new((0.0, yr, sz)),
            sub_b.verts.new((hw, ye, sz)),
            sub_b.verts.new((0.0, yb, sz)),
        ])
    v_tip = sub_b.verts.new((0.0, -4.665, 2.24))
    # Cap top ricasso
    sub_b.faces.new(b_rings[0])
    for i in range(len(b_rings) - 1):
        r0, r1 = b_rings[i], b_rings[i + 1]
        for k in range(4):
            k2 = (k + 1) % 4
            sub_b.faces.new([r0[k], r1[k], r1[k2], r0[k2]])
    # Converge cleanly to sharp forged diamond tip!
    rl = b_rings[-1]
    for k in range(4):
        k2 = (k + 1) % 4
        sub_b.faces.new([rl[k], v_tip, rl[k2]])
    _bm.ops.recalc_face_normals(sub_b, faces=sub_b.faces[:])
    pb_emb._append_bm(sub_b, "Brushed_Sovereign_Gold", smooth=False, recalc=False)

    # Structural dark-bronze mounting bracket cleanly anchoring sword blade to gatehouse arch lintel
    pb_emb.add_box((0.0, -4.55, 2.92), (0.14, 0.18, 0.54), "Dark_Bronze_Recess", bevel=0.006)

    emb_obj = pb_emb.build_object(mats, col, parent=root)
    return [gate_obj, door_obj, emb_obj]
