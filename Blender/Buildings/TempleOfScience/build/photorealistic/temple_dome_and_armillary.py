"""Photorealistic Temple of Science — Riveted Armored Dome, Gear Collar, Telescope, Mast & Electric Plasma Armillary."""

from __future__ import annotations

import math
import random
import bmesh
import bpy
from mathutils import Matrix, Vector as V

from geom_utils import PartBuilder


DOME_Z0 = 3.00
DOME_R_XY = 1.84
DOME_R_Z = 1.66
ARMILLARY_Z = 5.76


def _dome_point(theta: float, phi: float, r_offset: float = 0.0) -> V:
    """Point on the oblate-hemispherical armored observatory dome.
    theta: azimuth (rad), phi: elevation from 0 (equator at DOME_Z0) to pi/2 (apex).
    """
    rxy = DOME_R_XY + r_offset
    rz = DOME_R_Z + r_offset
    return V((
        rxy * math.cos(phi) * math.cos(theta),
        rxy * math.cos(phi) * math.sin(theta),
        DOME_Z0 + rz * math.sin(phi),
    ))


def _dome_normal(theta: float, phi: float) -> V:
    return V((
        math.cos(phi) * math.cos(theta) / DOME_R_XY,
        math.cos(phi) * math.sin(theta) / DOME_R_XY,
        math.sin(phi) / DOME_R_Z,
    )).normalized()


def build_dome_and_telescope(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    root: bpy.types.Object,
) -> list[bpy.types.Object]:
    """Build the 48-tooth gear collar, 8-gore riveted armored dome, and front angled cyan-lens telescope."""
    pb = PartBuilder("dome", origin=(0.0, 0.0, 2.94))

    # ------------------------------------------------------------------
    # 1. Heavy Machined 48-Tooth Mechanical Turret Gear Ring (Z = 2.86 -> 3.16)
    # ------------------------------------------------------------------
    pb.add_cylinder((0.0, 0.0, 2.96), 1.96, 1.94, 0.22, 48, "Riveted_Gunmetal", smooth=True, bevel=0.008)
    pb.add_ring_xy((0.0, 0.0), 1.82, 2.02, 2.92, 3.00, 48, "Aged_Bronze_Conduit", bevel=0.004)
    pb.add_ring_xy((0.0, 0.0), 1.80, 1.96, 3.10, 3.16, 48, "Aged_Bronze_Conduit", bevel=0.004)
    # 48 Real 3D Machined Gear Teeth ringing the base of the dome!
    n_teeth = 48
    for i in range(n_teeth):
        a = (2.0 * math.pi * i) / n_teeth
        rot = Matrix.Rotation(a, 4, "Z")
        pb.add_box(rot @ V((1.98, 0.0, 3.04)), (0.095, 0.068, 0.125), "Riveted_Gunmetal", rot=rot, bevel=0.005, segments=1)

    # Solid dark interior dome liner so there are zero light leaks behind panel seams or telescope slot
    sub_in = bmesh.new()
    bmesh.ops.create_uvsphere(
        sub_in, u_segments=24, v_segments=12, radius=1.0,
        matrix=Matrix.Translation((0.0, 0.0, DOME_Z0)) @ Matrix.Diagonal((DOME_R_XY - 0.09, DOME_R_XY - 0.09, DOME_R_Z - 0.09, 1.0)),
    )
    # Remove lower hemisphere faces cleanly
    to_del = [v for v in sub_in.verts if v.co.z < DOME_Z0 - 0.08]
    if to_del:
        bmesh.ops.delete(sub_in, geom=to_del, context="VERTS")
    open_edges = [e for e in sub_in.edges if e.is_boundary]
    if open_edges:
        bmesh.ops.contextual_create(sub_in, geom=open_edges)
    pb._append_bm(sub_in, "Interior_Dark", smooth=True)

    # ------------------------------------------------------------------
    # 2. 8 Riveted Armored Dome Gores (Alternating Weathered Olive-Steel & Distressed Crimson `team_color`!)
    # ------------------------------------------------------------------
    # Gore centers at -67.5, -22.5, +22.5, +67.5, +112.5, +157.5, -157.5, -112.5 deg!
    # So front-left (-112.5) and front-right (-67.5) flanking the telescope are Olive-Steel,
    # and the bold side shoulders (-157.5 left, -22.5 right) sweeping down to the bronze pipes are Crimson (`team_color`)!
    gore_mats = [
        "Olive_Dome_Armor",  # k=0: -67.5 deg (front-right of telescope)
        "team_color",        # k=1: -22.5 deg (right crimson stripe above right bronze pipe!)
        "Olive_Dome_Armor",  # k=2: +22.5 deg (back-right)
        "team_color",        # k=3: +67.5 deg (rear-right crimson)
        "team_color",        # k=4: +112.5 deg (rear-left crimson)
        "Olive_Dome_Armor",  # k=5: +157.5 deg (back-left)
        "team_color",        # k=6: -157.5 deg (left crimson stripe above left bronze pipe!)
        "Olive_Dome_Armor",  # k=7: -112.5 deg (front-left of telescope)
    ]

    n_rings = 7
    n_u = 6
    phi_min = math.radians(3.0)
    phi_max = math.radians(74.0)  # Stops cleanly under mast crown collar!

    for k in range(8):
        th0 = math.radians(-90.0 + 45.0 * k + 1.8)
        th1 = math.radians(-90.0 + 45.0 * (k + 1) - 1.8)
        gmat = gore_mats[k]

        # Build curved thick armored shell for this gore (outer + inner surface for solid watertight edges!)
        sub = bmesh.new()
        out_grid = []
        in_grid = []
        for ri in range(n_rings + 1):
            phi = phi_min + (phi_max - phi_min) * (ri / n_rings)
            row_o, row_i = [], []
            for ui in range(n_u + 1):
                th = th0 + (th1 - th0) * (ui / n_u)
                row_o.append(sub.verts.new(_dome_point(th, phi, 0.0)))
                row_i.append(sub.verts.new(_dome_point(th, phi, -0.055)))
            out_grid.append(row_o)
            in_grid.append(row_i)

        for ri in range(n_rings):
            for ui in range(n_u):
                sub.faces.new([out_grid[ri][ui], out_grid[ri][ui + 1], out_grid[ri + 1][ui + 1], out_grid[ri + 1][ui]])
                sub.faces.new([in_grid[ri][ui + 1], in_grid[ri][ui], in_grid[ri + 1][ui], in_grid[ri + 1][ui + 1]])
        # Stitch all 4 perimeter edges solidly
        for ui in range(n_u):
            sub.faces.new([in_grid[0][ui], in_grid[0][ui + 1], out_grid[0][ui + 1], out_grid[0][ui]])
            sub.faces.new([out_grid[-1][ui], out_grid[-1][ui + 1], in_grid[-1][ui + 1], in_grid[-1][ui]])
        for ri in range(n_rings):
            sub.faces.new([out_grid[ri][0], out_grid[ri + 1][0], in_grid[ri + 1][0], in_grid[ri][0]])
            sub.faces.new([in_grid[ri][-1], in_grid[ri + 1][-1], out_grid[ri + 1][-1], out_grid[ri][-1]])

        bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
        pb._append_bm(sub, gmat, smooth=True, recalc=False)

        # Horizontal riveted seam bands dividing each dome gore into 3 stacked curved steel plates!
        for phi_seam_deg in (24.0, 48.0):
            phi_s = math.radians(phi_seam_deg)
            for ui in range(n_u):
                t_a = th0 + (th1 - th0) * ((ui + 0.5) / n_u)
                p = _dome_point(t_a, phi_s, 0.008)
                nrm = _dome_normal(t_a, phi_s)
                pb.add_rivet(p, nrm, radius=0.017, height=0.014, mat="Aged_Bronze_Conduit" if gmat == "team_color" else "Riveted_Gunmetal")
        # Vertical rivet lines along both edges of each dome gore!
        for ri in range(1, n_rings):
            phi_r = phi_min + (phi_max - phi_min) * (ri / n_rings)
            for edge_th in (th0 + math.radians(3.0), th1 - math.radians(3.0)):
                p = _dome_point(edge_th, phi_r, 0.008)
                nrm = _dome_normal(edge_th, phi_r)
                pb.add_rivet(p, nrm, radius=0.016, height=0.014, mat="Riveted_Gunmetal")

        # Flush horizontal armored seam reinforcement strap across mid-dome gore (clean industrial banding!)
        phi_band = math.radians(35.0)
        pts_band = [_dome_point(th0 + (th1 - th0) * (ui / 6.0), phi_band, 0.009) for ui in range(7)]
        pb.add_pipe_path(pts_band, radius=0.015, segs=6, mat="Riveted_Gunmetal")

    # ------------------------------------------------------------------
    # 3. 8 Projecting Riveted Arched Meridian Structural Ribs (Bronze & Gunmetal)
    # ------------------------------------------------------------------
    for k in range(8):
        th = math.radians(-90.0 + 45.0 * k)
        # Front seam (k=0, -90 deg) gets a wider armored channel housing the telescope; others get crisp meridian ribs!
        is_front = (k == 0)
        rib_w = 0.12 if not is_front else 0.08
        offsets = [0.0] if not is_front else [-math.radians(10.5), +math.radians(10.5)]
        for d_th in offsets:
            t_cur = th + d_th
            pts_rib = [_dome_point(t_cur, phi_min + (phi_max - phi_min) * (i / 10.0), 0.028) for i in range(11)]
            pb.add_pipe_path(pts_rib, radius=rib_w * 0.44, segs=8, mat="Aged_Bronze_Conduit" if not is_front else "Riveted_Gunmetal")
            # Rivets running up each structural meridian rib
            for i in range(1, 10):
                phi_i = phi_min + (phi_max - phi_min) * (i / 10.0)
                pb.add_rivet(_dome_point(t_cur, phi_i, 0.056), _dome_normal(t_cur, phi_i), radius=0.016, height=0.014, mat="Riveted_Gunmetal")

    # Recessed dark observatory shutter slot backing on the front (-Y) dome channel
    for ri in range(6):
        phi_s = math.radians(10.0 + ri * 10.5)
        p = _dome_point(math.radians(-90.0), phi_s, -0.015)
        nrm = _dome_normal(math.radians(-90.0), phi_s)
        rot_s = nrm.to_track_quat("Z", "Y").to_matrix().to_4x4()
        pb.add_box(p, (0.56, 0.34, 0.10), "Interior_Dark", rot=rot_s, bevel=0.004)

    dome_obj = pb.build_object(mats, col, parent=root)

    # ------------------------------------------------------------------
    # 4. Armored Observatory Telescope with Glowing Cyan Optical Lens (`telescope`)
    # ------------------------------------------------------------------
    # Pivot cleanly on its trunnion inside the front dome channel at (0, -1.26, 3.84), tilted +42 deg upward!
    piv = V((0.0, -1.26, 3.86))
    pb_tel = PartBuilder("telescope", origin=(piv.x, piv.y, piv.z))
    # Point local +Z outward along front-up direction (0, -cos(42), sin(42))!
    tel_dir = V((0.0, -math.cos(math.radians(42.0)), math.sin(math.radians(42.0)))).normalized()
    tel_rot = tel_dir.to_track_quat("Z", "Y").to_matrix().to_4x4()

    # Heavy cast-iron trunnion housing & cheek mounts inside the dome slot
    pb_tel.add_cylinder(piv, 0.34, 0.34, 0.54, 16, "Riveted_Gunmetal", rot=Matrix.Rotation(math.pi * 0.5, 4, "Y"), smooth=True, bevel=0.008)
    # Main stepped cylindrical telescope barrel extending out to lens bezel
    pb_tel.add_cylinder(piv + tel_dir * 0.24, 0.31, 0.29, 0.52, 24, "Riveted_Gunmetal", rot=tel_rot, smooth=True, bevel=0.006)
    pb_tel.add_cylinder(piv + tel_dir * 0.44, 0.34, 0.34, 0.12, 24, "Aged_Bronze_Conduit", rot=tel_rot, smooth=True, bevel=0.008)
    # Hollow muzzle lens hood / bezel ring (so lens sits realistically recessed inside!)
    muzzle_c = piv + tel_dir * 0.56
    sub_hood = bmesh.new()
    # Build beveled hollow bezel right at muzzle_c
    segs = 28
    in_b, out_b, in_t, out_t = [], [], [], []
    for i in range(segs):
        a = (2.0 * math.pi * i) / segs
        ca, sa = math.cos(a), math.sin(a)
        for lst, r, dz in ((in_b, 0.22, -0.10), (out_b, 0.33, -0.10), (in_t, 0.25, 0.10), (out_t, 0.31, 0.10)):
            p_loc = tel_rot @ V((r * ca, r * sa, dz)) + muzzle_c
            lst.append(sub_hood.verts.new(p_loc))
    for i in range(segs):
        j = (i + 1) % segs
        sub_hood.faces.new([in_t[i], out_t[i], out_t[j], in_t[j]])
        sub_hood.faces.new([out_b[i], in_b[i], in_b[j], out_b[j]])
        sub_hood.faces.new([out_b[i], out_b[j], out_t[j], out_t[i]])
        sub_hood.faces.new([in_b[j], in_b[i], in_t[i], in_t[j]])
    bmesh.ops.recalc_face_normals(sub_hood, faces=sub_hood.faces[:])
    bmesh.ops.bevel(sub_hood, geom=sub_hood.edges[:], offset=0.008, segments=2, profile=0.5, affect="EDGES", clamp_overlap=True)
    pb_tel._append_bm(sub_hood, "Riveted_Gunmetal", smooth=True, recalc=False)

    # Remove the extra unshifted ring we accidentally put at origin (Wait: let's NOT call add_ring_xy at origin! Let's fix cleanly below!)
    # Curved Glowing Cyan Multi-Element Optical Glass Lens seated deeply inside the muzzle hood!
    sub_lens = bmesh.new()
    bmesh.ops.create_uvsphere(
        sub_lens, u_segments=24, v_segments=14, radius=0.25,
        matrix=Matrix.Translation(muzzle_c - tel_dir * 0.04) @ tel_rot @ Matrix.Diagonal((1.0, 1.0, 0.42, 1.0)),
    )
    pb_tel._append_bm(sub_lens, "Optical_Cyan_Lens", smooth=True)

    # 12 tiny brass bolts studding the front telescope bezel face!
    for i in range(12):
        a = (2.0 * math.pi * i) / 12.0
        bp = muzzle_c + tel_rot @ V((0.285 * math.cos(a), 0.285 * math.sin(a), 0.095))
        pb_tel.add_rivet(bp, tel_dir, radius=0.014, height=0.012, mat="Aged_Bronze_Conduit")

    tel_obj = pb_tel.build_object(mats, col, parent=root)
    return [dome_obj, tel_obj]


def build_mast_and_armillary(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    root: bpy.types.Object,
) -> list[bpy.types.Object]:
    """Build the riveted dome crown pedestal (`mast`) and crowning `Armillary` (`RingA`, `RingB`, `Orb`)."""
    objs: list[bpy.types.Object] = []

    # ------------------------------------------------------------------
    # 1. Heavy Riveted Crown Pedestal Mount (`mast`, Z = 4.54 -> 5.00)
    # ------------------------------------------------------------------
    pb_mast = PartBuilder("mast", origin=(0.0, 0.0, 4.54))
    pb_mast.add_cylinder((0.0, 0.0, 4.66), 0.72, 0.62, 0.24, 16, "Riveted_Gunmetal", smooth=False, bevel=0.008)
    pb_mast.add_cylinder((0.0, 0.0, 4.82), 0.56, 0.46, 0.16, 16, "Aged_Bronze_Conduit", smooth=True, bevel=0.006)
    pb_mast.add_cylinder((0.0, 0.0, 4.94), 0.36, 0.30, 0.16, 16, "Riveted_Gunmetal", smooth=True, bevel=0.006)
    # 8 heavy radial structural gusset ribs + perimeter rivets anchoring the Armillary pedestal to dome apex!
    for k in range(8):
        a = k * math.pi * 0.25
        rot = Matrix.Rotation(a, 4, "Z")
        pb_mast.add_box(rot @ V((0.56, 0.0, 4.72)), (0.28, 0.075, 0.24), "Riveted_Gunmetal", rot=rot, bevel=0.005)
        pb_mast.add_rivet(rot @ V((0.66, 0.0, 4.77)), V((0.0, 0.0, 1.0)), radius=0.018, height=0.015, mat="Aged_Bronze_Conduit")
    # Subtle glowing cyan energy ring recessed under the Armillary saddle
    pb_mast.add_ring_xy((0.0, 0.0), 0.32, 0.44, 4.87, 4.91, 24, "Lab_Cyan_Glow", bevel=0.002)

    mast_obj = pb_mast.build_object(mats, col, parent=root)
    objs.append(mast_obj)

    # ------------------------------------------------------------------
    # 2. `Armillary` Empty (exact Godot contract node name & pivot at center of Orb!)
    # ------------------------------------------------------------------
    arm_empty = bpy.data.objects.new("Armillary", None)
    arm_empty.empty_display_type = "PLAIN_AXES"
    arm_empty.empty_display_size = 0.6
    arm_empty.location = V((0.0, 0.0, ARMILLARY_Z))
    col.objects.link(arm_empty)
    arm_empty.parent = root
    objs.append(arm_empty)

    # ------------------------------------------------------------------
    # 3. `RingA` — Heavy Vertical Outer Riveted Gyroscopic Ring + Side Trunnion Hubs!
    # ------------------------------------------------------------------
    # Local origin is (0, 0, 0) relative to Armillary!
    pb_ra = PartBuilder("RingA", origin=(0.0, 0.0, 0.0))
    # Main vertical ring in XZ plane (rotate XY ring by 90 deg around X!)
    rot_vert = Matrix.Rotation(math.pi * 0.5, 4, "X")
    pb_ra.add_ring_xy((0.0, 0.0), 0.72, 0.86, -0.075, 0.075, 48, "Riveted_Gunmetal", bevel=0.008, smooth=True, rot=rot_vert, center_z_pivot=0.0)
    # Brushed aged-bronze outer & inner beveled armor trim channels on RingA
    pb_ra.add_ring_xy((0.0, 0.0), 0.84, 0.88, -0.045, 0.045, 48, "Aged_Bronze_Conduit", bevel=0.005, smooth=True, rot=rot_vert, center_z_pivot=0.0)
    pb_ra.add_ring_xy((0.0, 0.0), 0.70, 0.73, -0.042, 0.042, 48, "Aged_Bronze_Conduit", bevel=0.004, smooth=True, rot=rot_vert, center_z_pivot=0.0)

    # 16 bolted bronze rivet brackets around RingA circumference!
    for i in range(16):
        a = (2.0 * math.pi * i) / 16.0
        px, pz = 0.79 * math.cos(a), 0.79 * math.sin(a)
        pb_ra.add_rivet((px, -0.078, pz), V((0.0, -1.0, 0.0)), radius=0.018, height=0.014, mat="Aged_Bronze_Conduit")
        pb_ra.add_rivet((px, +0.078, pz), V((0.0, +1.0, 0.0)), radius=0.018, height=0.014, mat="Aged_Bronze_Conduit")

    # Twin Heavy Circular Side Trunnion Axle Hubs at X = ±0.86 (matches concept art silhouette!)
    rot_x = Matrix.Rotation(math.pi * 0.5, 4, "Y")
    for sx in (-1.0, +1.0):
        pb_ra.add_cylinder((sx * 0.86, 0.0, 0.0), 0.16, 0.16, 0.18, 20, "Riveted_Gunmetal", rot=rot_x, smooth=True, bevel=0.008)
        pb_ra.add_cylinder((sx * 0.94, 0.0, 0.0), 0.125, 0.105, 0.08, 20, "Aged_Bronze_Conduit", rot=rot_x, smooth=True, bevel=0.006)
        pb_ra.add_cylinder((sx * 0.98, 0.0, 0.0), 0.055, 0.055, 0.04, 12, "Riveted_Gunmetal", rot=rot_x, smooth=True, bevel=0.004)
        # Inner axle shaft extending inward to support RingB
        pb_ra.add_cylinder((sx * 0.70, 0.0, 0.0), 0.055, 0.055, 0.16, 12, "Aged_Bronze_Conduit", rot=rot_x, smooth=True)

    # Bottom heavy yoke collar anchoring RingA solidly down into `mast` (Z = -0.82 -> -0.72)!
    pb_ra.add_cylinder((0.0, 0.0, -0.82), 0.24, 0.28, 0.16, 16, "Riveted_Gunmetal", smooth=True, bevel=0.006)
    pb_ra.add_cylinder((0.0, 0.0, -0.78), 0.18, 0.18, 0.14, 16, "Aged_Bronze_Conduit", smooth=True, bevel=0.005)

    ring_a = pb_ra.build_object(mats, col, parent=arm_empty)
    objs.append(ring_a)

    # ------------------------------------------------------------------
    # 4. `RingB` — Inner Tilted Heavy Machined Gyroscopic Ring!
    # ------------------------------------------------------------------
    pb_rb = PartBuilder("RingB", origin=(0.0, 0.0, 0.0))
    # Tilted cleanly ~22 deg across the Orb matching the concept art equatorial ring!
    rot_b = Matrix.Rotation(math.radians(-18.0), 4, "Y") @ Matrix.Rotation(math.radians(14.0), 4, "X")
    pb_rb.add_ring_xy((0.0, 0.0), 0.59, 0.69, -0.052, 0.052, 48, "Riveted_Gunmetal", bevel=0.006, smooth=True, rot=rot_b, center_z_pivot=0.0)
    pb_rb.add_ring_xy((0.0, 0.0), 0.68, 0.715, -0.032, 0.032, 48, "Aged_Bronze_Conduit", bevel=0.004, smooth=True, rot=rot_b, center_z_pivot=0.0)
    # 12 machined brass clamp lugs around RingB
    for i in range(12):
        a = (2.0 * math.pi * i) / 12.0
        p = rot_b @ V((0.64 * math.cos(a), 0.64 * math.sin(a), 0.0))
        r_lug = rot_b @ Matrix.Rotation(a, 4, "Z")
        pb_rb.add_box(p, (0.095, 0.045, 0.125), "Aged_Bronze_Conduit", rot=r_lug, bevel=0.004)

    ring_b = pb_rb.build_object(mats, col, parent=arm_empty)
    objs.append(ring_b)

    # ------------------------------------------------------------------
    # 5. `Orb` — Luminous Electric-Cyan Plasma Containment Sphere + 3D Lightning Arcs!
    # ------------------------------------------------------------------
    pb_orb = PartBuilder("Orb", origin=(0.0, 0.0, 0.0))
    # Layer 1: Crystal-clear reflective outer glass containment shell (R = 0.50 m)
    pb_orb.add_uvsphere((0.0, 0.0, 0.0), 0.50, 32, 24, "Plasma_Glass_Shell", smooth=True)
    # Layer 2: Swirling procedural Voronoi-edge electric plasma field (`tos_orb`, R = 0.45 m)
    pb_orb.add_uvsphere((0.0, 0.0, 0.0), 0.45, 28, 20, "tos_orb", smooth=True)
    # Layer 3: Tight dazzling white-cyan central plasma fusion pinch core (R = 0.075 m)
    pb_orb.add_uvsphere((0.0, 0.0, 0.0), 0.075, 16, 12, "Plasma_Arc_Core", smooth=True)

    # Layer 4: 22 Sculpted 3D Jagged Branching Electric Lightning Filaments crackling visibly inside the glass sphere!
    rng = random.Random(77)
    for i in range(22):
        z_dir = 1.0 - 2.0 * (i + 0.5) / 22.0
        r_xy = math.sqrt(max(0.0, 1.0 - z_dir * z_dir))
        ang = i * 2.39996323
        base_dir = V((r_xy * math.cos(ang), r_xy * math.sin(ang), z_dir)).normalized()
        up_tmp = V((0.0, 0.0, 1.0)) if abs(base_dir.z) < 0.85 else V((1.0, 0.0, 0.0))
        u_ax = base_dir.cross(up_tmp).normalized()
        v_ax = base_dir.cross(u_ax).normalized()

        pts = [V((0.0, 0.0, 0.0))]
        n_segs = 7
        for s in range(1, n_segs + 1):
            t = s / n_segs
            rad = 0.465 * t
            jit = 0.088 * math.sin(t * math.pi)
            p = base_dir * rad + u_ax * rng.uniform(-jit, jit) + v_ax * rng.uniform(-jit, jit)
            pts.append(p)
        pb_orb.add_lightning_arc(pts, radius=0.0085, mat="Plasma_Arc_Core")

        if i % 2 == 0:
            fork_start = pts[3]
            f_dir = (base_dir + u_ax * rng.uniform(-0.55, 0.55) + v_ax * rng.uniform(-0.55, 0.55)).normalized()
            f_pts = [
                fork_start,
                fork_start.lerp(f_dir * 0.45, 0.45) + u_ax * rng.uniform(-0.045, 0.045),
                f_dir * 0.465,
            ]
            pb_orb.add_lightning_arc(f_pts, radius=0.006, mat="Plasma_Arc_Core")

    orb_obj = pb_orb.build_object(mats, col, parent=arm_empty)
    objs.append(orb_obj)

    return objs
