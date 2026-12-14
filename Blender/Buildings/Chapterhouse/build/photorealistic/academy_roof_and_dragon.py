"""Photorealistic Academy (Chapterhouse) — Sloped Royal-Blue Sunburst Canopy, Sculpted 3D Gilded Dragon & Northlight Studio."""

from __future__ import annotations

import math
import bpy
from mathutils import Matrix, Vector as V

from geom_utils import PartBuilder


# Exact sloped canopy plane geometry:
# Front lip at Y = -0.14, Z = 2.58; Back ridge at Y = +1.42, Z = 3.36
ROOF_Y0, ROOF_Z0 = -0.14, 2.58
ROOF_Y1, ROOF_Z1 = 1.42, 3.36
ROOF_SLOPE_ANG = math.atan2(ROOF_Z1 - ROOF_Z0, ROOF_Y1 - ROOF_Y0)  # +26.565 deg around +X
ROOF_LEN = math.hypot(ROOF_Y1 - ROOF_Y0, ROOF_Z1 - ROOF_Z0)
ROOF_N = V((0.0, -math.sin(ROOF_SLOPE_ANG), math.cos(ROOF_SLOPE_ANG))).normalized()
ROOF_T = V((0.0, math.cos(ROOF_SLOPE_ANG), math.sin(ROOF_SLOPE_ANG))).normalized()


def roof_pt(u_x: float, v_s: float, h_off: float = 0.0) -> V:
    """Map local roof coordinates:
    u_x: horizontal X (-2.30 .. +2.30)
    v_s: slope distance from front lip (0.0 = front lip, ROOF_LEN ~ 1.74 = back ridge; <0 overhangs front lip!)
    h_off: height perpendicular outward above the blue enamel roof surface!
    """
    base = V((u_x, ROOF_Y0, ROOF_Z0)) + ROOF_T * v_s
    return base + ROOF_N * h_off


def build_sky_canopy(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """Build `Sky_canopy`: sloped royal-blue enamel roof with radiating brushed-gold sunburst seams & stepped travertine cheeks."""
    pb = PartBuilder("Sky_canopy", origin=(0.0, 0.64, 2.96))
    rot_r = Matrix.Rotation(ROOF_SLOPE_ANG, 4, "X")

    # Solid sloped backing slab tucked CLEANLY BELOW the royal-blue enamel surface (top at -0.025)!
    mid_c = roof_pt(0.0, ROOF_LEN * 0.5, -0.095)
    pb.add_box(mid_c, (4.76, ROOF_LEN + 0.04, 0.14), "Anodized_Obsidian_Steel", rot=rot_r, bevel=0.008)

    # Sloped Deep Royal Cobalt-Blue Enamel Field (`team_color`, top surface cleanly exposed at h_off = +0.005!)
    pb.add_box(roof_pt(0.0, ROOF_LEN * 0.5, -0.022), (4.58, ROOF_LEN - 0.08, 0.054), "team_color", rot=rot_r, bevel=0.006)

    # Thick Beveled Brushed-Gold Perimeter Frame around the sloped blue roof field!
    # Front & Back gold fascia rails
    pb.add_box(roof_pt(0.0, 0.04, 0.015), (4.72, 0.09, 0.055), "Brushed_Sovereign_Gold", rot=rot_r, bevel=0.006)
    pb.add_box(roof_pt(0.0, ROOF_LEN - 0.04, 0.015), (4.72, 0.09, 0.055), "Brushed_Sovereign_Gold", rot=rot_r, bevel=0.006)
    # Left & Right sloped brushed-gold & weathered travertine cheek parapets!
    for sx in (-1.0, +1.0):
        pb.add_box(roof_pt(sx * 2.30, ROOF_LEN * 0.5, 0.02), (0.10, ROOF_LEN, 0.065), "Brushed_Sovereign_Gold", rot=rot_r, bevel=0.006)
        pb.add_box(roof_pt(sx * 2.42, ROOF_LEN * 0.5, 0.04), (0.16, ROOF_LEN + 0.06, 0.14), "Weathered_Travertine", rot=rot_r, bevel=0.010)
        # Inner thin gold pinstripe running parallel inside border
        pb.add_box(roof_pt(sx * 2.18, ROOF_LEN * 0.5, 0.008), (0.024, ROOF_LEN - 0.16, 0.022), "Brushed_Sovereign_Gold", rot=rot_r, bevel=0.002)
    pb.add_box(roof_pt(0.0, 0.13, 0.008), (4.38, 0.024, 0.022), "Brushed_Sovereign_Gold", rot=rot_r, bevel=0.002)
    pb.add_box(roof_pt(0.0, ROOF_LEN - 0.13, 0.008), (4.38, 0.024, 0.022), "Brushed_Sovereign_Gold", rot=rot_r, bevel=0.002)

    # 16 Radiating Brushed-Gold Sunburst Seam Ribs fanning across the sloped blue roof from behind the dragon!
    # Hub at (u_x = 0.0, v_s = 1.05) on the roof slope
    hub_u, hub_v = 0.0, 1.05
    for i in range(16):
        ang = math.radians(-172.0 + i * (164.0 / 15.0))  # Fan downward & outward across front/sides of blue field
        du, dv = math.cos(ang), math.sin(ang)
        # Clip ray cleanly to inner gold border (|u| <= 2.16, v in [0.14 .. ROOF_LEN - 0.14])
        r_max = 0.20
        for step in range(1, 130):
            rr = step * 0.02
            uu = hub_u + du * rr
            vv = hub_v + dv * rr
            if abs(uu) >= 2.16 or vv <= 0.14 or vv >= ROOF_LEN - 0.14:
                break
            r_max = rr
        if r_max > 0.25:
            p0 = roof_pt(hub_u + du * 0.18, hub_v + dv * 0.18, 0.012)
            p1 = roof_pt(hub_u + du * r_max, hub_v + dv * r_max, 0.012)
            mid = 0.5 * (p0 + p1)
            seg_len = (p1 - p0).length
            rot_ray = rot_r @ Matrix.Rotation(ang, 4, "Z")
            pb.add_box(mid, (seg_len, 0.026, 0.020), "Brushed_Sovereign_Gold", rot=rot_ray, bevel=0.003)

    # Central subtle recessed brushed-gold circular medallion halo framing the dragon's chest!
    halo_pts = []
    for i in range(32):
        a = (2.0 * math.pi * i) / 32.0
        halo_pts.append(roof_pt(0.42 * math.cos(a), 1.08 + 0.34 * math.sin(a), 0.014))
    halo_pts.append(halo_pts[0])
    pb.add_tapered_tube(halo_pts, [0.018] * len(halo_pts), 6, "Brushed_Sovereign_Gold", smooth=False, up_hint=ROOF_N)

    return pb.build_object(mats, col)


def _add_chevron_scale_plate(
    pb: PartBuilder,
    u: float,
    v: float,
    h: float,
    half_w: float,
    length: float,
    thickness: float,
    ang_z: float,
) -> None:
    """Sculpt a single overlapping Gothic V-chevron dragon armor scale with a crisp raised central keel ridge!"""
    ca, sa = math.cos(ang_z), math.sin(ang_z)

    def lpt(lx: float, ly: float, lh: float) -> V:
        # Local +Y runs down along the spine toward the tail; local +X is lateral width
        du = lx * ca - ly * sa
        dv = lx * sa + ly * ca
        return roof_pt(u + du, v + dv, h + lh)

    # 3x3 sculpted beveled chevron V-plate (central spine ridge proud, outer wings swept slightly forward-upward!)
    grid = [
        # Top edge (tucks cleanly under the scale above it)
        [lpt(-half_w * 0.92, -length * 0.52, -thickness * 0.15), lpt(0.0, -length * 0.25, thickness * 0.55), lpt(half_w * 0.92, -length * 0.52, -thickness * 0.15)],
        # Mid ridge (broadest sculpted armor bevel)
        [lpt(-half_w, -length * 0.08, thickness * 0.15), lpt(0.0, length * 0.22, thickness * 1.15), lpt(half_w, -length * 0.08, thickness * 0.15)],
        # Pointed downward V-tip overlapping the next scale!
        [lpt(-half_w * 0.62, length * 0.26, -thickness * 0.05), lpt(0.0, length * 0.62, thickness * 0.45), lpt(half_w * 0.62, length * 0.26, -thickness * 0.05)],
    ]
    pb.add_sculpted_sheet(grid, thickness=thickness * 0.55, normal_dir=ROOF_N, mat="Brushed_Sovereign_Gold", smooth=False)


def build_roof_dragon(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """Sculpt `Roof_Dragon_in_Flight`: Museum-grade High-Relief 3D Gilded Arthurian Wyvern-Dragon matching top-down concept!"""
    orig = roof_pt(0.0, 0.86, 0.05)
    pb = PartBuilder("Roof_Dragon_in_Flight", origin=(orig.x, orig.y, orig.z))
    rot_r = Matrix.Rotation(ROOF_SLOPE_ANG, 4, "X")

    # ------------------------------------------------------------------
    # 1. Sweeping Graceful Art Deco Dragon Wings (Matching Top-Down Concept Silhouette!)
    #    Grand U-sweeping leading arms embracing neck -> curling upper-outer horn-tip -> long primary spear-tip!
    # ------------------------------------------------------------------
    for sx in (-1.0, +1.0):
        # Sweeping arched leading wing arm: emerges smoothly from chest, sweeps UP in a proud arch around neck,
        # extends boldly outward, and finishes in the iconic inward-curling upper wing-claw hook!
        arm_uvh = [
            (sx * 0.08, 0.72, 0.068),
            (sx * 0.30, 0.86, 0.082),
            (sx * 0.54, 1.10, 0.092),
            (sx * 0.68, 1.38, 0.098),   # Sweeping inner shoulder crest rising cleanly alongside neck!
            (sx * 0.96, 1.44, 0.100),
            (sx * 1.38, 1.46, 0.092),
            (sx * 1.78, 1.44, 0.078),
            (sx * 2.02, 1.36, 0.060),   # Outer upper curled wing-horn apex!
            (sx * 1.88, 1.28, 0.044),   # Inward-hooked upper wing-claw tip (iconic silhouette from concept!)
        ]
        arm_pts = [roof_pt(u, v, h) for u, v, h in arm_uvh]
        arm_r = [0.054, 0.062, 0.058, 0.052, 0.056, 0.052, 0.042, 0.028, 0.008]
        pb.add_tapered_tube(arm_pts, arm_r, 12, "Brushed_Sovereign_Gold", squash_z=0.72, smooth=True, up_hint=ROOF_N)

        # Secondary upper wing-arm accent ridge curving outward from shoulder into the primary spear-tip
        elbow_uv = (sx * 0.78, 1.40)

        # 6 Articulated Radiating Wing-Finger Ribs fanning gracefully from the upper wing arch!
        # Finger 0 reaches all the way out to the longest sweeping primary wingtip (±2.16, 1.04)!
        finger_specs = [
            # (root_uv, tip_uvh, bow_u, bow_v, r_base)
            ((sx * 1.12, 1.44), (sx * 2.16, 1.04, 0.036), sx * 0.08,  0.08, 0.036),  # Primary outermost spear-tip!
            ((sx * 0.92, 1.42), (sx * 1.86, 0.72, 0.040), sx * 0.06,  0.06, 0.032),  # Finger 1
            ((sx * 0.78, 1.36), (sx * 1.46, 0.50, 0.044), sx * 0.05,  0.04, 0.030),  # Finger 2
            ((sx * 0.66, 1.24), (sx * 1.08, 0.44, 0.046), sx * 0.04,  0.02, 0.028),  # Finger 3
            ((sx * 0.54, 1.08), (sx * 0.74, 0.50, 0.046), sx * 0.03,  0.00, 0.026),  # Finger 4
            ((sx * 0.40, 0.92), (sx * 0.44, 0.60, 0.044), sx * 0.02, -0.02, 0.024),  # Innermost wing anchor rib
        ]
        finger_curves: list[list[tuple[float, float, float]]] = []
        for fi, (ruv, (tu, tv, th), bu, bv, rb) in enumerate(finger_specs):
            pts_uvh = []
            for s in range(7):
                t = s / 6.0
                uu = ruv[0] + (tu - ruv[0]) * t + bu * math.sin(t * math.pi)
                vv = ruv[1] + (tv - ruv[1]) * t + bv * math.sin(t * math.pi)
                hh = 0.092 * (1.0 - t) + th * t + 0.012 * math.sin(t * math.pi)
                pts_uvh.append((uu, vv, hh))
            finger_curves.append(pts_uvh)
            f_pts = [roof_pt(u, v, h) for u, v, h in pts_uvh]
            f_r = [rb * (1.0 - 0.78 * (s / 6.0)) for s in range(7)]
            f_r[-1] = 0.005
            pb.add_tapered_tube(f_pts, f_r, 8, "Brushed_Sovereign_Gold", squash_z=0.72, smooth=True, up_hint=ROOF_N)

        # Uppermost leading membrane between curled upper wing-arm (arm_uvh[4..8]) and Primary Finger 0
        # Deeper crescent notch right beneath the hooked upper wing-horn so the iconic curled claw silhouette POPS!
        top_arm_sample = [arm_uvh[4], arm_uvh[5], arm_uvh[6], arm_uvh[7], (sx * 1.94, 1.33, 0.048)]
        f0 = finger_curves[0]
        f0_5 = [f0[0], f0[1], f0[3], f0[5], f0[6]]
        grid_top = []
        for ri in range(5):
            ua, va, ha = top_arm_sample[ri]
            ub, vb, hb = f0_5[ri]
            t_len = ri / 4.0
            row = []
            for ci in range(5):
                w = ci / 4.0
                arch = math.sin(w * math.pi)
                pull = 0.28 * arch * (t_len ** 1.9)  # Crisp deep crescent notch under upper wing-claw!
                uc = ua + (ub - ua) * w + (sx * 1.12 - (ua + (ub - ua) * w)) * pull
                vc = va + (vb - va) * w + (1.38 - (va + (vb - va) * w)) * pull
                hc = (ha + (hb - ha) * w) - 0.020 * arch * math.sin(t_len * math.pi * 0.85)
                row.append(roof_pt(uc, vc, max(0.016, hc)))
            grid_top.append(row)
        pb.add_sculpted_sheet(grid_top, thickness=0.022, normal_dir=ROOF_N, mat="Brushed_Sovereign_Gold", smooth=True)

        # 5 Sculpted Concave Scalloped Wing Membranes spanning cleanly between Finger 0..5!
        for bi in range(5):
            c_a = finger_curves[bi]
            c_b = finger_curves[bi + 1]
            root_mid = (0.5 * (c_a[0][0] + c_b[0][0]), 0.5 * (c_a[0][1] + c_b[0][1]))
            grid: list[list[V]] = []
            for ri in range(7):
                t_len = ri / 6.0
                ua, va, ha = c_a[ri]
                ub, vb, hb = c_b[ri]
                row = []
                for ci in range(6):
                    w = ci / 5.0
                    arch = math.sin(w * math.pi)
                    scallop = 0.22 * arch * (t_len ** 2.1)
                    uc = ua + (ub - ua) * w
                    vc = va + (vb - va) * w
                    uc += (root_mid[0] - uc) * scallop
                    vc += (root_mid[1] - vc) * scallop
                    hc = (ha + (hb - ha) * w) - 0.020 * arch * math.sin(t_len * math.pi * 0.85)
                    row.append(roof_pt(uc, vc, max(0.016, hc)))
                grid.append(row)
            pb.add_sculpted_sheet(grid, thickness=0.022, normal_dir=ROOF_N, mat="Brushed_Sovereign_Gold", smooth=True)

        # Seamless inner wing web attaching Finger 5 cleanly into the dragon's chest & upper waist (ZERO gap!)
        c_in = finger_curves[5]
        flank_uvh = [
            (sx * 0.14, 0.88 - 0.042 * r, 0.072 - 0.004 * r) for r in range(7)
        ]
        grid_in = []
        for ri in range(7):
            t_len = ri / 6.0
            ua, va, ha = c_in[ri]
            ub, vb, hb = flank_uvh[ri]
            row = []
            for ci in range(5):
                w = ci / 4.0
                arch = math.sin(w * math.pi)
                uc = ua + (ub - ua) * w
                vc = va + (vb - va) * w + 0.11 * arch * (t_len ** 2.0)
                hc = (ha + (hb - ha) * w) - 0.014 * arch
                row.append(roof_pt(uc, vc, max(0.018, hc)))
            grid_in.append(row)
        pb.add_sculpted_sheet(grid_in, thickness=0.022, normal_dir=ROOF_N, mat="Brushed_Sovereign_Gold", smooth=True)

    # ------------------------------------------------------------------
    # 2. Sinuous S-Curved Dragon Neck, Chest, Torso & Tail with Overlapping Gothic V-Chevron Scales!
    # ------------------------------------------------------------------
    spine_uvhr = [
        ( 0.08, 1.50, 0.140, 0.058),  # Base of skull curving rightward (+X)
        (-0.04, 1.44, 0.132, 0.068),  # Upper neck arch
        (-0.11, 1.32, 0.124, 0.080),  # Mid-neck S-bend left
        (-0.08, 1.18, 0.122, 0.092),  # Lower neck widening into chest
        (-0.02, 1.02, 0.130, 0.112),  # Proud muscular chest
        ( 0.02, 0.86, 0.128, 0.116),  # Broad torso center
        ( 0.02, 0.70, 0.120, 0.104),  # Waist tapering smoothly to hips
        ( 0.00, 0.54, 0.112, 0.092),  # Hips (where the ONLY two muscular hind legs attach!)
        (-0.01, 0.38, 0.098, 0.074),  # Upper tail
        (-0.01, 0.22, 0.084, 0.056),  # Mid tail straight & regal
        ( 0.00, 0.06, 0.072, 0.040),  # Lower tail crossing front gold roof cornice!
        ( 0.00, -0.08, 0.060, 0.026), # Base of razor-sleek tail spearhead!
    ]
    spine_pts = [roof_pt(u, v, h) for u, v, h, _ in spine_uvhr]
    spine_r = [r for _, _, _, r in spine_uvhr]
    pb.add_tapered_tube(spine_pts, spine_r, 14, "Brushed_Sovereign_Gold", squash_z=0.72, smooth=True, up_hint=ROOF_N)

    # 22 Crisp Overlapping Gothic V-Chevron Armor Scales down the neck, chest, belly & tail!
    for i in range(len(spine_uvhr) - 1):
        u0, v0, h0, r0 = spine_uvhr[i]
        u1, v1, h1, r1 = spine_uvhr[i + 1]
        # Direction vector pointing DOWNWARD from head toward tail
        ang_down = math.atan2(v1 - v0, u1 - u0) - math.pi * 0.5
        for sub_k in (0.20, 0.70):
            uu = u0 + (u1 - u0) * sub_k
            vv = v0 + (v1 - v0) * sub_k
            hh = h0 + (h1 - h0) * sub_k
            rr = r0 + (r1 - r0) * sub_k
            _add_chevron_scale_plate(
                pb, uu, vv, hh + rr * 0.45,
                half_w=rr * 1.18,
                length=0.115 * (0.72 + 0.35 * (rr / 0.116)),
                thickness=0.036 * (0.65 + 0.45 * (rr / 0.116)),
                ang_z=ang_down,
            )

    # Delicate Swept-Back Lateral Tail-Ridge Barbs flanking the lower tail (matches top-down concept art!)
    for tv, tw in ((0.34, 0.095), (0.24, 0.082), (0.14, 0.070), (0.04, 0.058)):
        for sx in (-1.0, +1.0):
            b_pts = [
                roof_pt(sx * 0.03, tv, 0.075),
                roof_pt(sx * (0.04 + tw * 0.65), tv - 0.04, 0.068),
                roof_pt(sx * (0.05 + tw), tv - 0.11, 0.042),
            ]
            pb.add_tapered_tube(b_pts, [0.020, 0.012, 0.0], 6, "Brushed_Sovereign_Gold", smooth=True, up_hint=ROOF_N)

    # Razor-Sleek Elongated Barbed Spearhead Tail Spade with sculpted central rib & subtly fluted blade wings!
    spade_grid = [
        [
            roof_pt(-0.022, -0.02, 0.058),
            roof_pt(-0.011, -0.025, 0.062),
            roof_pt(0.0, -0.03, 0.076),
            roof_pt(0.011, -0.025, 0.062),
            roof_pt(0.022, -0.02, 0.058),
        ],
        [
            roof_pt(-0.135, -0.07, 0.048),
            roof_pt(-0.048, -0.11, 0.056),
            roof_pt(0.0, -0.14, 0.078),
            roof_pt(0.048, -0.11, 0.056),
            roof_pt(0.135, -0.07, 0.048),
        ],
        [
            roof_pt(-0.075, -0.19, 0.048),
            roof_pt(-0.028, -0.21, 0.056),
            roof_pt(0.0, -0.23, 0.070),
            roof_pt(0.028, -0.21, 0.056),
            roof_pt(0.075, -0.19, 0.048),
        ],
        [
            roof_pt(-0.004, -0.36, 0.044),
            roof_pt(-0.002, -0.365, 0.046),
            roof_pt(0.0, -0.37, 0.050),
            roof_pt(0.002, -0.365, 0.046),
            roof_pt(0.004, -0.36, 0.044),
        ],
    ]
    pb.add_sculpted_sheet(spade_grid, thickness=0.020, normal_dir=ROOF_N, mat="Brushed_Sovereign_Gold", smooth=False)

    # ------------------------------------------------------------------
    # 3. Flowing Swept-Back Neck Mane Spines (9 lush curved blades fanning along outer -X curve of neck!)
    # ------------------------------------------------------------------
    mane_specs = [
        (-0.02, 1.50, -0.26, 1.60, 0.030),
        (-0.07, 1.44, -0.33, 1.52, 0.032),
        (-0.11, 1.37, -0.38, 1.43, 0.034),
        (-0.13, 1.29, -0.40, 1.33, 0.034),
        (-0.13, 1.21, -0.38, 1.22, 0.032),
        (-0.12, 1.13, -0.34, 1.12, 0.028),
        (-0.09, 1.05, -0.29, 1.02, 0.026),
        (-0.07, 0.97, -0.24, 0.93, 0.022),
        (-0.05, 0.89, -0.19, 0.84, 0.018),
    ]
    for u0, v0, u1, v1, rb in mane_specs:
        m_pts = [
            roof_pt(u0, v0, 0.128),
            roof_pt(0.5 * (u0 + u1) - 0.025, 0.5 * (v0 + v1) + 0.028, 0.122),
            roof_pt(u1, v1, 0.080),
        ]
        pb.add_tapered_tube(m_pts, [rb, rb * 0.62, 0.0], 8, "Brushed_Sovereign_Gold", squash_z=0.62, smooth=True, up_hint=ROOF_N)

    # ------------------------------------------------------------------
    # 4. Museum-Grade Sculpted Roaring Dragon Head (Continuous Chiseled Skull, Proud Orbital Eye, Clean Open Fangs!)
    # ------------------------------------------------------------------
    # 4A. Single Continuous Chiseled Cranium -> Nasal Bridge -> Tapered Snout (ZERO seam step!)
    head_spine = [
        roof_pt(0.05, 1.50, 0.148),   # Neck-to-skull base
        roof_pt(0.15, 1.54, 0.172),   # Back of cranium
        roof_pt(0.24, 1.535, 0.174),  # Orbital skull mid
        roof_pt(0.35, 1.515, 0.166),  # Mid snout bridge
        roof_pt(0.46, 1.490, 0.154),  # Fore snout
        roof_pt(0.55, 1.468, 0.142),  # Chiseled armored snout tip!
    ]
    head_r = [0.068, 0.084, 0.072, 0.056, 0.042, 0.022]
    pb.add_tapered_tube(head_spine, head_r, 12, "Brushed_Sovereign_Gold", squash_z=0.68, smooth=True, up_hint=ROOF_N)

    # Overlapping Sculpted V-Chevron Head & Snout Armor Crest Scales flowing cleanly down the nasal bridge!
    for pu, pv, ph, hw, sl, th in (
        (0.28, 1.562, 0.198, 0.032, 0.074, 0.018),
        (0.35, 1.544, 0.190, 0.028, 0.068, 0.016),
        (0.42, 1.525, 0.180, 0.024, 0.062, 0.015),
        (0.48, 1.506, 0.168, 0.020, 0.054, 0.013),
    ):
        _add_chevron_scale_plate(
            pb, pu, pv, ph,
            half_w=hw, length=sl, thickness=th, ang_z=math.radians(76.0),
        )

    # Flared Armored Nostril Boss & Ferocious Upturned Nasal Horn at Snout Tip!
    pb.add_box(roof_pt(0.505, 1.495, 0.174), (0.032, 0.018, 0.026), "Dark_Bronze_Recess", rot=rot_r @ Matrix.Rotation(math.radians(-16.0), 4, "Z"), bevel=0.004)
    nose_horn = [
        roof_pt(0.49, 1.51, 0.174),
        roof_pt(0.54, 1.56, 0.188),
        roof_pt(0.58, 1.60, 0.176),
    ]
    pb.add_tapered_tube(nose_horn, [0.020, 0.013, 0.0], 8, "Brushed_Sovereign_Gold", smooth=True, up_hint=ROOF_N)

    # 4B. Proud Sculpted Orbital Brow Ridge, Deep Recessed Eye Socket, Cheekbone Rim & Gleaming Reptilian Eye!
    # Seated proudly ON TOP of the cranium surface (h ~ 0.220..0.245) so the eye reads crystal-clear from every angle!
    brow_pts = [
        roof_pt(0.14, 1.575, 0.228),
        roof_pt(0.22, 1.585, 0.242),
        roof_pt(0.31, 1.555, 0.224),
    ]
    pb.add_tapered_tube(brow_pts, [0.020, 0.025, 0.014], 8, "Brushed_Sovereign_Gold", smooth=True, up_hint=ROOF_N)
    # Lower armored cheekbone orbital rim curving cleanly beneath the eye socket!
    cheek_rim = [
        roof_pt(0.14, 1.515, 0.222),
        roof_pt(0.22, 1.512, 0.232),
        roof_pt(0.30, 1.522, 0.218),
    ]
    pb.add_tapered_tube(cheek_rim, [0.016, 0.018, 0.012], 8, "Brushed_Sovereign_Gold", smooth=True, up_hint=ROOF_N)
    # Recessed dark almond eye socket + sculpted cast-gold reptilian almond eye + dark vertical slit pupil!
    eye_rot = rot_r @ Matrix.Rotation(math.radians(-12.0), 4, "Z")
    pb.add_box(roof_pt(0.225, 1.548, 0.225), (0.094, 0.044, 0.024), "Dark_Bronze_Recess", rot=eye_rot, bevel=0.008)
    eye_orb_pts = [
        roof_pt(0.192, 1.554, 0.233),
        roof_pt(0.228, 1.548, 0.240),
        roof_pt(0.264, 1.541, 0.231),
    ]
    pb.add_tapered_tube(eye_orb_pts, [0.004, 0.018, 0.004], 10, "Brushed_Sovereign_Gold", squash_z=0.68, smooth=True, up_hint=ROOF_N)
    pb.add_box(roof_pt(0.230, 1.548, 0.248), (0.009, 0.024, 0.012), "Dark_Bronze_Recess", rot=eye_rot, bevel=0.002)

    # 4C. Articulated Open Snarling Lower Jaw + Clean Open Maw (NO dark box!) + Curved Forked Tongue!
    jaw_pts = [
        roof_pt(0.13, 1.465, 0.150),
        roof_pt(0.24, 1.415, 0.148),
        roof_pt(0.36, 1.365, 0.142),
        roof_pt(0.47, 1.345, 0.132),
        roof_pt(0.51, 1.365, 0.128),  # Fierce upturned chin tip!
    ]
    pb.add_tapered_tube(jaw_pts, [0.046, 0.036, 0.028, 0.018, 0.010], 10, "Brushed_Sovereign_Gold", squash_z=0.68, smooth=True, up_hint=ROOF_N)
    # Sleek curved darting dragon tongue with delicate forked tip!
    tongue_pts = [
        roof_pt(0.22, 1.445, 0.150),
        roof_pt(0.34, 1.430, 0.156),
        roof_pt(0.43, 1.420, 0.146),
    ]
    pb.add_tapered_tube(tongue_pts, [0.016, 0.011, 0.004], 6, "Brushed_Sovereign_Gold", smooth=True, up_hint=ROOF_N)
    for dy_f in (0.016, -0.016):
        pb.add_tapered_tube([roof_pt(0.42, 1.42, 0.146), roof_pt(0.47, 1.42 + dy_f, 0.138)], [0.005, 0.0], 5, "Brushed_Sovereign_Gold", smooth=True, up_hint=ROOF_N)

    # 4D. Prominent Razor-Sharp Upper & Lower Dragon Fangs clearly silhouetted against the open maw!
    upper_teeth = [(0.51, 1.458, 0.052), (0.45, 1.468, 0.036), (0.39, 1.478, 0.032), (0.33, 1.488, 0.030), (0.28, 1.495, 0.026)]
    for tu, tv, tlen in upper_teeth:
        tp = [roof_pt(tu, tv, 0.162), roof_pt(tu - 0.012, tv - tlen, 0.154)]
        pb.add_tapered_tube(tp, [0.013, 0.0], 6, "Brushed_Sovereign_Gold", smooth=True, up_hint=ROOF_N)
    lower_teeth = [(0.46, 1.358, 0.044), (0.40, 1.368, 0.032), (0.34, 1.382, 0.028), (0.28, 1.398, 0.024)]
    for tu, tv, tlen in lower_teeth:
        tp = [roof_pt(tu, tv, 0.146), roof_pt(tu + 0.010, tv + tlen, 0.152)]
        pb.add_tapered_tube(tp, [0.012, 0.0], 6, "Brushed_Sovereign_Gold", smooth=True, up_hint=ROOF_N)

    # 4E. Regal Crown of Swept-Back Ribbed Horns + Aerodynamic Backward-Swept Cheek & Jaw Frill Spikes!
    horn_crowns = [
        # Long primary sweeping dragon horn
        ([(0.16, 1.58, 0.206), (0.00, 1.68, 0.224), (-0.20, 1.72, 0.194), (-0.34, 1.67, 0.156)], 0.038),
        # Secondary upper-ear horn
        ([(0.14, 1.54, 0.188), (-0.03, 1.61, 0.198), (-0.22, 1.62, 0.164)], 0.030),
        # Third rear cheek-crest horn
        ([(0.12, 1.49, 0.172), (-0.01, 1.50, 0.168), (-0.14, 1.46, 0.140)], 0.022),
        # Aerodynamic backward-swept jaw-hinge & chin frill spikes (flowing cleanly back toward -X!)
        ([(0.17, 1.44, 0.154), (0.07, 1.40, 0.142), (-0.02, 1.35, 0.118)], 0.020),
        ([(0.24, 1.40, 0.148), (0.16, 1.36, 0.136), (0.08, 1.32, 0.114)], 0.017),
        ([(0.32, 1.37, 0.142), (0.25, 1.33, 0.130), (0.18, 1.30, 0.110)], 0.014),
    ]
    for h_uvh, rb in horn_crowns:
        h_pts = [roof_pt(u, v, h) for u, v, h in h_uvh]
        n_h = len(h_pts)
        h_r = [rb * (1.0 - (k / (n_h - 1)) ** 1.08) for k in range(n_h)]
        h_r[-1] = 0.002
        pb.add_tapered_tube(h_pts, h_r, 8, "Brushed_Sovereign_Gold", smooth=True, up_hint=ROOF_N)

    # ------------------------------------------------------------------
    # 5. ONLY TWO Powerful Armored Sweeping Hind Legs & Clutching Talons (Smooth Muscular C-Arch!)
    # ------------------------------------------------------------------
    for sx in (-1.0, +1.0):
        # Smooth muscular outward-arching dragon haunch (NO awkward zigzag!):
        # hip -> broad plated upper thigh -> sweeping muscular calf -> powerful spreading talons!
        leg_uvh = [
            (sx * 0.06, 0.56, 0.098),
            (sx * 0.22, 0.54, 0.106),
            (sx * 0.36, 0.46, 0.092),
            (sx * 0.42, 0.36, 0.072),
            (sx * 0.40, 0.27, 0.054),
        ]
        l_pts = [roof_pt(u, v, h) for u, v, h in leg_uvh]
        l_r = [0.074, 0.076, 0.056, 0.044, 0.038]
        pb.add_tapered_tube(l_pts, l_r, 12, "Brushed_Sovereign_Gold", squash_z=0.74, smooth=True, up_hint=ROOF_N)

        # Overlapping armor scale bands wrapping the muscular thigh & knee so legs match the plated torso!
        for k_s in range(len(leg_uvh) - 1):
            u0, v0, h0 = leg_uvh[k_s]
            u1, v1, h1 = leg_uvh[k_s + 1]
            ang_l = math.atan2(v1 - v0, u1 - u0) - math.pi * 0.5
            for sub in (0.35, 0.80):
                uu = u0 + (u1 - u0) * sub
                vv = v0 + (v1 - v0) * sub
                hh = h0 + (h1 - h0) * sub
                rr = l_r[k_s] + (l_r[k_s + 1] - l_r[k_s]) * sub
                _add_chevron_scale_plate(
                    pb, uu, vv, hh + rr * 0.36,
                    half_w=rr * 1.05, length=0.075, thickness=0.024, ang_z=ang_l,
                )

        # Swept knee-crest spur on outer curve of leg
        spur_pts = [
            roof_pt(sx * 0.36, 0.46, 0.092),
            roof_pt(sx * 0.46, 0.49, 0.084),
            roof_pt(sx * 0.52, 0.46, 0.052),
        ]
        pb.add_tapered_tube(spur_pts, [0.022, 0.014, 0.0], 6, "Brushed_Sovereign_Gold", smooth=True, up_hint=ROOF_N)

        # 4 Fierce Articulated Curved Clutching Talons (3 spreading forward-outward claws + 1 rear dewclaw!)
        foot_u, foot_v = sx * 0.40, 0.27
        claw_angles = [
            (math.radians(-118.0) if sx > 0 else math.radians(-62.0),  0.17),
            (math.radians(-78.0)  if sx > 0 else math.radians(-102.0), 0.19),
            (math.radians(-32.0)  if sx > 0 else math.radians(-148.0), 0.16),
            (math.radians(150.0)  if sx > 0 else math.radians(30.0),   0.12),
        ]
        for ang_c, clen in claw_angles:
            c_pts = [
                roof_pt(foot_u, foot_v, 0.054),
                roof_pt(foot_u + clen * 0.46 * math.cos(ang_c), foot_v + clen * 0.46 * math.sin(ang_c), 0.062),
                roof_pt(foot_u + clen * 0.84 * math.cos(ang_c), foot_v + clen * 0.84 * math.sin(ang_c), 0.036),
                roof_pt(foot_u + clen * math.cos(ang_c), foot_v + clen * math.sin(ang_c), 0.012),
            ]
            pb.add_tapered_tube(c_pts, [0.025, 0.019, 0.012, 0.0], 8, "Brushed_Sovereign_Gold", smooth=True, up_hint=ROOF_N)

    return pb.build_object(mats, col)


def build_northlight_studio(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """Build `Northlight_studio`: twin stepped Art Deco glass-and-bronze north-light studio skylights rising to Z = 3.92 m!"""
    pb = PartBuilder("Northlight_studio", origin=(0.0, 2.02, 3.30))

    # Solid stepped travertine & obsidian upper roof plenum closing any gap beneath the two skylight monitors!
    pb.add_box((0.0, 2.00, 3.04), (4.42, 1.24, 0.72), "Weathered_Travertine", bevel=0.010)
    pb.add_box((0.0, 2.28, 3.34), (3.78, 0.68, 0.44), "Weathered_Travertine", bevel=0.010)

    # Tier 1 Skylight Bay (Y in [1.38 .. 2.04], Z = 3.22 -> 3.66, width 4.08 m)
    # Tier 2 Upper Skylight Bay (Y in [1.98 .. 2.60], Z = 3.50 -> 3.92, width 3.44 m)
    tiers = [
        (1.38, 2.04, 3.22, 3.66, 2.04),
        (1.98, 2.60, 3.50, 3.92, 1.72),
    ]
    for y0, y1, z0, z1, half_w in tiers:
        ym = 0.5 * (y0 + y1)
        zm = 0.5 * (z0 + z1)
        depth = y1 - y0
        height = z1 - z0
        # Stepped travertine & brushed-gold side gable cheeks framing each skylight tier!
        for sx in (-1.0, +1.0):
            pb.add_box((sx * (half_w + 0.09), ym, zm), (0.18, depth + 0.06, height), "Weathered_Travertine", bevel=0.008)
            pb.add_box((sx * (half_w + 0.01), ym, z1 - 0.02), (0.06, depth + 0.08, 0.055), "Brushed_Sovereign_Gold", bevel=0.004)
        # Rear solid stone & gold backing wall of each skylight monitor
        pb.add_box((0.0, y1 - 0.06, zm), (half_w * 2.0, 0.12, height), "Weathered_Travertine", bevel=0.008)
        pb.add_box((0.0, y1, z1 - 0.025), (half_w * 2.0 + 0.24, 0.16, 0.06), "Brushed_Sovereign_Gold", bevel=0.005)
        # Warm golden illuminated interior studio backing + recessed floor!
        pb.add_box((0.0, ym, z0 + 0.04), (half_w * 1.94, depth - 0.12, 0.06), "Dark_Bronze_Recess", bevel=0.0)
        pb.add_box((0.0, y1 - 0.16, zm), (half_w * 1.82, 0.05, height * 0.52), "Amber_Interior_Glow", bevel=0.002)

        # Sloped Panoramic Glass Conservatory Face & Bronze Mullions tilting cleanly from (y0, z0) up to (y1 - 0.10, z1)!
        sl_ang = math.atan2(height - 0.06, depth - 0.14)
        sl_len = math.hypot(height - 0.06, depth - 0.14)
        rot_s = Matrix.Rotation(sl_ang, 4, "X")
        p_gl = V((0.0, 0.5 * (y0 + y1 - 0.12), 0.5 * (z0 + 0.04 + z1 - 0.02)))
        pb.add_box(p_gl, (half_w * 1.96, sl_len, 0.018), "Gallery_Tinted_Glass", rot=rot_s, bevel=0.0)
        # Top, bottom & mid horizontal skylight bars
        pb.add_box((0.0, y0 + 0.02, z0 + 0.05), (half_w * 2.02, 0.06, 0.05), "Brushed_Sovereign_Gold", bevel=0.004)
        pb.add_box((0.0, y1 - 0.10, z1 - 0.02), (half_w * 2.04, 0.08, 0.055), "Brushed_Sovereign_Gold", bevel=0.004)
        pb.add_box(p_gl, (half_w * 1.98, 0.036, 0.036), "Dark_Bronze_Recess", rot=rot_s, bevel=0.003)
        # 11 crisp sloped bronze & gold skylight rafters!
        n_raf = 11
        for ri in range(n_raf):
            rx = -half_w + 0.04 + ri * ((half_w * 2.0 - 0.08) / (n_raf - 1))
            is_maj = (ri % 2 == 0)
            pb.add_box(
                V((rx, p_gl.y, p_gl.z + 0.012)),
                (0.045 if is_maj else 0.026, sl_len + 0.02, 0.048 if is_maj else 0.032),
                "Brushed_Sovereign_Gold" if is_maj else "Dark_Bronze_Recess",
                rot=rot_s,
                bevel=0.003,
            )

    return pb.build_object(mats, col)
