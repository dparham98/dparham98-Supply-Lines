"""Photorealistic Temple of Science — Octagonal Concrete Plinth, Battered Bunker Drum, Door, Buttresses, Pediment & Bronze Conduit Pylons."""

from __future__ import annotations

import math
import bmesh
import bpy
from mathutils import Matrix, Vector as V

from geom_utils import C8, PartBuilder, oct_verts


# Shared exact octagonal geometry constants (strictly inside 5.80 x 5.80 m!)
PLINTH_A = 2.68      # Vertex radius = 2.68 / cos(22.5) = 2.900 m (fits 5.80 m!)
PLINTH_Z1 = 0.34
DRUM_A0 = 2.38       # Bottom apothem at Z = 0.34
DRUM_A1 = 1.96       # Top apothem at Z = 2.64 (bold ~10.5 deg brutalist batter!)
DRUM_Z0 = 0.34
DRUM_Z1 = 2.64
BATTER_ANG = math.atan2(DRUM_A0 - DRUM_A1, DRUM_Z1 - DRUM_Z0)  # ~10.35 deg


def _face_basis(k: int) -> tuple[V, V, float]:
    """Return outward normal n, horizontal tangent t, and angle (rad) for octagon face k (k=0 is -Y front)."""
    ang = math.radians(-90.0 + 45.0 * k)
    n = V((math.cos(ang), math.sin(ang), 0.0))
    t = V((-math.sin(ang), math.cos(ang), 0.0))  # Right-hand tangent looking at face from outside
    return n, t, ang


def _rot_for_face(k: int) -> Matrix:
    """Rotation matrix aligning local -Y to face k outward normal n (k=0 -> identity!)."""
    return Matrix.Rotation(math.radians(45.0 * k), 4, "Z")


def build_plinth(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    root: bpy.types.Object,
) -> bpy.types.Object:
    """Build the heavy poured-concrete octagonal plinth + front concrete stairs with hazard stripes."""
    pb = PartBuilder("plinth")

    # Main poured-concrete octagonal foundation slab (Z = 0.00 -> 0.34)
    pb.add_oct_frustum(PLINTH_A + 0.03, PLINTH_A, 0.00, 0.24, "Weathered_Concrete", bevel=0.012)
    pb.add_oct_frustum(PLINTH_A, PLINTH_A - 0.05, 0.24, PLINTH_Z1, "Weathered_Concrete", bevel=0.014)

    # Dark steel drainage trim strip recessed near bottom edge
    pb.add_oct_frustum(PLINTH_A + 0.04, PLINTH_A + 0.035, 0.00, 0.055, "Riveted_Gunmetal", bevel=0.006)

    # 8 radial physical concrete slab expansion-joint grooves on top surface (Z = 0.34)
    for k in range(8):
        a = math.radians(-90.0 + 45.0 * k + 22.5)
        rot = Matrix.Rotation(a, 4, "Z")
        pb.add_box(rot @ V((2.45, 0.0, 0.338)), (0.72, 0.018, 0.012), "Riveted_Gunmetal", rot=rot, bevel=0.002)

    # Front Concrete Entry Stairs (recessed & projecting cleanly on -Y front face, X in [-1.02..+1.02])
    # 4 beveled concrete steps from Y = -2.78 (Z=0.0) up to Y = -2.32 (Z=0.34)
    n_steps = 4
    step_h = PLINTH_Z1 / n_steps
    for i in range(n_steps):
        z0 = i * step_h
        z1 = (i + 1) * step_h
        y_front = -2.78 + i * 0.125
        y_back = -2.26
        pb.add_box(
            (0.0, 0.5 * (y_front + y_back), 0.5 * (z0 + z1)),
            (1.94, y_back - y_front, step_h),
            "Weathered_Concrete",
            bevel=0.008,
        )
        # Subtle dark metal anti-slip nosing strip on each step lip
        pb.add_box((0.0, y_front + 0.014, z1 - 0.008), (1.92, 0.032, 0.018), "Riveted_Gunmetal", bevel=0.003)

    # Flanking sloped concrete stair cheek curbs (X = ±1.04)
    for sx in (-1.0, +1.0):
        cheek_yz = [(-2.82, 0.0), (-2.30, 0.0), (-2.30, 0.38), (-2.76, 0.14), (-2.82, 0.10)]
        # Extrude cheek along X via prism_xz rotated 90 deg
        sub_pts = [(y, z) for y, z in cheek_yz]
        # Build directly as a clean sloped concrete curb box
        pb.add_box((sx * 1.04, -2.54, 0.14), (0.16, 0.56, 0.28), "Weathered_Concrete", bevel=0.010)
        pb.add_box((sx * 1.04, -2.54, 0.285), (0.17, 0.56, 0.03), "Riveted_Gunmetal", bevel=0.004)

    # Iconic Weathered Yellow-Black Hazard Warning Strips (Bottom step apron + Upper door threshold!)
    pb.add_box((0.0, -2.815, 0.022), (1.92, 0.11, 0.044), "Hazard_Stripes", bevel=0.004)
    pb.add_box((0.0, -2.24, PLINTH_Z1 + 0.008), (1.76, 0.26, 0.018), "Hazard_Stripes", bevel=0.003)

    return pb.build_object(mats, col, parent=root)


def build_drum_and_door(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    root: bpy.types.Object,
) -> list[bpy.types.Object]:
    """Build the battered octagonal bunker drum with real 3D cyan-lit laboratory interiors, plus the front blast door."""
    pb = PartBuilder("drum", origin=(0.0, 0.0, 0.0))

    # Solid inner dark core preventing any light leaks (recessed behind windows & doors!)
    pb.add_oct_frustum(DRUM_A0 - 0.34, DRUM_A1 - 0.30, DRUM_Z0, DRUM_Z1, "Interior_Dark", bevel=0.0)
    # Battered concrete & steel structural outer drum shell (slightly inset from corner buttress piers)
    pb.add_oct_frustum(DRUM_A0 - 0.06, DRUM_A1 - 0.06, DRUM_Z0, DRUM_Z1, "Weathered_Concrete", bevel=0.010)

    # Add riveted gunmetal bunker wall armor panels & recessed glowing cyan lab windows on faces 1..7!
    # Tilt matrix matching the exact ~10.35 deg inward batter on local -Y face:
    # Local +Z tilts INWARD (+Y) by +BATTER_ANG around -X (wait: check right-hand rule around +X:
    # +Y -> +Z, so +Z -> -Y for +ang! Therefore to tilt +Z INWARD toward +Y, rotate by -BATTER_ANG around +X!)
    tilt_m = Matrix.Rotation(-BATTER_ANG, 4, "X")

    def face_xform(k: int, local_x: float, local_d_out: float, z: float) -> tuple[V, Matrix]:
        """Compute exact world position & orientation on battered face k at height z, offset outward by local_d_out."""
        u = (z - DRUM_Z0) / (DRUM_Z1 - DRUM_Z0)
        a_cur = DRUM_A0 + u * (DRUM_A1 - DRUM_A0)
        rot_z = _rot_for_face(k)
        pos = rot_z @ V((local_x, -(a_cur + local_d_out), z))
        return pos, rot_z @ tilt_m

    for k in range(1, 8):
        # Recessed laboratory window bay on faces 1,2,3,5,6,7 (and fortified service bulkhead + transom on rear face 4!)
        if k == 4:
            # Rear fortified armored service bulkhead + upper cyan vent window
            p_f, r_f = face_xform(k, 0.0, -0.02, 1.38)
            pb.add_box(p_f, (1.24, 0.14, 1.92), "Riveted_Gunmetal", rot=r_f, bevel=0.010)
            p_d, r_d = face_xform(k, 0.0, 0.03, 1.05)
            pb.add_box(p_d, (0.94, 0.08, 1.24), "Olive_Dome_Armor", rot=r_d, bevel=0.008)
            # Upper glowing cyan transom window on back face
            p_w, r_w = face_xform(k, 0.0, 0.02, 2.02)
            pb.add_box(p_w, (0.86, 0.08, 0.34), "Lab_Cyan_Glow", rot=r_w, bevel=0.004)
            p_g, r_g = face_xform(k, 0.0, 0.06, 2.02)
            pb.add_box(p_g, (0.88, 0.02, 0.36), "Lab_Window_Glass", rot=r_g, bevel=0.0)
            continue

        # Tall narrow armored laboratory window bay (Z = 0.64 -> 2.26) matching the concept art!
        zc = 1.44
        win_w, win_h = 0.56, 1.56
        # Heavy riveted gunmetal window surround frame projecting slightly proud of battered concrete wall
        for sx in (-1.0, +1.0):
            p, r = face_xform(k, sx * (win_w * 0.5 + 0.055), 0.02, zc)
            pb.add_box(p, (0.11, 0.18, win_h + 0.16), "Riveted_Gunmetal", rot=r, bevel=0.007)
        for sz in (-1.0, +1.0):
            p, r = face_xform(k, 0.0, 0.02, zc + sz * (win_h * 0.5 + 0.055))
            pb.add_box(p, (win_w + 0.22, 0.19, 0.11), "Riveted_Gunmetal", rot=r, bevel=0.007)

        # Deep dark interior alcove backing behind the window (offset -0.22m inside)
        p_in, r_in = face_xform(k, 0.0, -0.20, zc)
        pb.add_box(p_in, (win_w, 0.06, win_h), "Interior_Dark", rot=r_in, bevel=0.0)

        # Authentic 3D Glowing Cyan Laboratory Machinery visible INSIDE every window!
        # Twin glowing cyan vertical plasma condenser tubes + metallic containment rings + glowing backstrip!
        p_bg, r_bg = face_xform(k, 0.0, -0.16, zc)
        pb.add_box(p_bg, (win_w * 0.72, 0.03, win_h * 0.88), "Lab_Cyan_Glow", rot=r_bg, bevel=0.004)
        for sx in (-0.12, 0.12):
            p_tb, r_tb = face_xform(k, sx, -0.09, zc)
            pb.add_cylinder(p_tb, 0.042, 0.042, win_h * 0.86, 10, "Lab_Cyan_Glow", rot=r_tb, smooth=True)
            # Dark horizontal condenser bands around the glowing tubes (breaks up glow into intricate sci-fi tech!)
            for hz in (-0.48, -0.16, 0.16, 0.48):
                p_bd, r_bd = face_xform(k, sx, -0.08, zc + hz)
                pb.add_box(p_bd, (0.12, 0.09, 0.045), "Riveted_Gunmetal", rot=r_bd, bevel=0.004)
        # Interior dark instrument strut & horizontal mullions casting crisp industrial silhouettes!
        for hz in (-0.36, 0.04, 0.44):
            p_m, r_m = face_xform(k, 0.0, 0.025, zc + hz)
            pb.add_box(p_m, (win_w + 0.02, 0.048, 0.038), "Riveted_Gunmetal", rot=r_m, bevel=0.004)
        p_vm, r_vm = face_xform(k, 0.0, 0.015, zc)
        pb.add_box(p_vm, (0.036, 0.042, win_h), "Riveted_Gunmetal", rot=r_vm, bevel=0.004)

        # Glossy smoked outer laboratory glass pane catching wet sky reflections!
        p_gl, r_gl = face_xform(k, 0.0, 0.045, zc)
        pb.add_box(p_gl, (win_w, 0.016, win_h), "Lab_Window_Glass", rot=r_gl, bevel=0.0)

    # Front Entry Portal Structural Surround (k = 0, facing -Y) — proud of battered concrete drum so door rests 100% flush on threshold!
    pb.add_box((0.0, -2.18, 1.32), (1.78, 0.46, 1.98), "Riveted_Gunmetal", bevel=0.010)
    # Recessed inner dark portal vestibule behind doors
    pb.add_box((0.0, -2.26, 1.18), (1.38, 0.16, 1.66), "Interior_Dark", bevel=0.0)
    # Heavy beveled steel outer portal doorframe (X in [-0.84..+0.84], Z = 0.34..2.14, front at Y = -2.46)
    for sx in (-1.0, +1.0):
        pb.add_box((sx * 0.78, -2.35, 1.24), (0.18, 0.24, 1.80), "Riveted_Gunmetal", bevel=0.009)
    pb.add_box((0.0, -2.35, 2.09), (1.76, 0.28, 0.22), "Riveted_Gunmetal", bevel=0.010)

    # Cool-White/Cyan Linear Overhead Door Light Bar + protective dark steel visor hood (Z = 2.00)!
    pb.add_box((0.0, -2.44, 2.05), (0.98, 0.14, 0.05), "Riveted_Gunmetal", bevel=0.004)
    pb.add_box((0.0, -2.42, 2.00), (0.86, 0.055, 0.055), "Cool_Lintel_Light", bevel=0.005)

    # Twin Vertical Glowing Crimson-Red LED Status Lamps flanking the entrance doorway (X = ±1.06, Z = 1.22)!
    for sx in (-1.0, +1.0):
        pb.add_box((sx * 1.08, -2.34, 1.22), (0.11, 0.12, 0.34), "Riveted_Gunmetal", bevel=0.006)
        pb.add_box((sx * 1.08, -2.39, 1.22), (0.048, 0.045, 0.24), "Red_Status_Glow", bevel=0.005)
        for sz in (-0.14, 0.14):
            pb.add_box((sx * 1.08, -2.40, 1.22 + sz), (0.095, 0.06, 0.028), "Aged_Bronze_Conduit", bevel=0.003)

    drum_obj = pb.build_object(mats, col, parent=root)

    # ------------------------------------------------------------------
    # Separate Armored Double Blast Doors (`door`, origin at (0.0, -2.34, 0.34) — 100% flush on hazard threshold!)
    # ------------------------------------------------------------------
    pb_door = PartBuilder("door", origin=(0.0, -2.34, PLINTH_Z1))
    for sx in (-1.0, +1.0):
        lx = sx * 0.345
        pb_door.add_box((lx, -2.34, 1.15), (0.66, 0.10, 1.62), "Riveted_Gunmetal", bevel=0.008)
        pb_door.add_box((lx, -2.385, 1.50), (0.52, 0.032, 0.64), "Olive_Dome_Armor", bevel=0.006)
        pb_door.add_box((lx, -2.385, 0.78), (0.52, 0.032, 0.60), "Olive_Dome_Armor", bevel=0.006)
        hx = sx * 0.095
        pb_door.add_box((hx, -2.43, 1.12), (0.038, 0.065, 0.30), "Aged_Bronze_Conduit", bevel=0.005)
        for dz_h in (-0.12, 0.12):
            pb_door.add_box((hx, -2.40, 1.12 + dz_h), (0.065, 0.055, 0.048), "Riveted_Gunmetal", bevel=0.004)
        for hz in (0.56, 1.14, 1.72):
            pb_door.add_cylinder((sx * 0.67, -2.39, hz), 0.028, 0.028, 0.14, 10, "Aged_Bronze_Conduit", smooth=True)
        for rz_p in (0.48, 0.72, 0.96, 1.20, 1.44, 1.68, 1.86):
            pb_door.add_rivet((sx * 0.62, -2.395, rz_p), V((0.0, -1.0, 0.0)), radius=0.015, height=0.012)
    pb_door.add_box((0.0, -2.395, 1.15), (0.055, 0.035, 1.60), "Riveted_Gunmetal", bevel=0.004)
    pb_door.add_box((0.0, -2.395, 0.40), (1.34, 0.035, 0.10), "Aged_Bronze_Conduit", bevel=0.004)

    door_obj = pb_door.build_object(mats, col, parent=root)
    return [drum_obj, door_obj]


def build_columns_and_entablature(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    root: bpy.types.Object,
) -> list[bpy.types.Object]:
    """Build the 8 massive battered concrete buttress piers (`columns`), octagonal `entablature`, crimson pediment & `pediment_fang`."""
    # ------------------------------------------------------------------
    # 1. 8 Battered Brutalist Concrete Corner Buttress Piers (`columns`)
    # ------------------------------------------------------------------
    pb_col = PartBuilder("columns")
    # 8 octagon vertices sit at angles -90 + 45*k + 22.5 (i.e. -67.5, -22.5, +22.5, +67.5, ...)
    for k in range(8):
        ang = math.radians(-90.0 + 45.0 * k + 22.5)
        rot_z = Matrix.Rotation(ang + math.pi * 0.5, 4, "Z")  # Local -Y points radially outward along ang!

        # Build battered trapezoidal concrete buttress pier rising from Z=0.34 (r=2.56) to Z=2.66 (r=2.10)!
        # Pier width tapers subtly from 0.60m at bottom to 0.46m at top, divided into 4 poured-concrete courses!
        n_courses = 4
        z_bot, z_top = PLINTH_Z1, 2.66
        dz = (z_top - z_bot) / n_courses
        for ci in range(n_courses):
            u0 = ci / n_courses
            u1 = (ci + 1) / n_courses
            cz0 = z_bot + ci * dz + (0.006 if ci > 0 else 0.0)
            cz1 = z_bot + (ci + 1) * dz - (0.006 if ci < n_courses - 1 else 0.0)
            r0 = 2.62 - u0 * 0.48
            r1 = 2.62 - u1 * 0.48
            w0 = 0.58 - u0 * 0.10
            w1 = 0.58 - u1 * 0.10
            r_in = 1.92 - u0 * 0.25

            # Build trapezoidal battered solid course in local coords where -Y is outward!
            sub = bmesh.new()
            b_pts = [
                (-w0 * 0.5, -r0, cz0),
                (w0 * 0.5, -r0, cz0),
                (w0 * 0.44, -r_in, cz0),
                (-w0 * 0.44, -r_in, cz0),
            ]
            t_pts = [
                (-w1 * 0.5, -r1, cz1),
                (w1 * 0.5, -r1, cz1),
                (w1 * 0.44, -r_in, cz1),
                (-w1 * 0.44, -r_in, cz1),
            ]
            bv = [sub.verts.new(rot_z @ V(p)) for p in b_pts]
            tv = [sub.verts.new(rot_z @ V(p)) for p in t_pts]
            sub.faces.new(list(reversed(bv)))
            sub.faces.new(tv)
            for i in range(4):
                j = (i + 1) % 4
                sub.faces.new([bv[i], bv[j], tv[j], tv[i]])
            bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
            bmesh.ops.bevel(sub, geom=sub.edges[:], offset=0.012, segments=2, profile=0.5, affect="EDGES", clamp_overlap=True)
            pb_col._append_bm(sub, "Weathered_Concrete", smooth=False, recalc=False)

        # Heavy bolted dark-steel anchor shoe clasping the base of each concrete pier (Z = 0.34 -> 0.56)
        pb_col.add_box(rot_z @ V((0.0, -2.56, 0.44)), (0.64, 0.24, 0.20), "Riveted_Gunmetal", rot=rot_z, bevel=0.008)
        pb_col.add_box(rot_z @ V((0.0, -2.65, 0.38)), (0.68, 0.10, 0.08), "Aged_Bronze_Conduit", rot=rot_z, bevel=0.005)
        # Top steel capital collar where pier meets octagonal entablature (Z = 2.52 -> 2.66)
        pb_col.add_box(rot_z @ V((0.0, -2.14, 2.58)), (0.54, 0.24, 0.14), "Riveted_Gunmetal", rot=rot_z, bevel=0.006)

    col_obj = pb_col.build_object(mats, col, parent=root)

    # ------------------------------------------------------------------
    # 2. Octagonal Armored Entablature Ring & Front Crimson Pediment (`entablature`)
    # ------------------------------------------------------------------
    pb_ent = PartBuilder("entablature", origin=(0.0, 0.0, 2.60))

    # Lower concrete & steel cornice soffit slab (Z = 2.58 -> 2.74, apothem 2.24 m)
    pb_ent.add_oct_frustum(2.24, 2.30, 2.58, 2.74, "Weathered_Concrete", bevel=0.010)
    # Recessed dark armored parapet deck + hollow outer battlement ring (Z = 2.74 -> 2.98)
    pb_ent.add_oct_frustum(2.12, 2.12, 2.72, 2.86, "Riveted_Gunmetal", bevel=0.006)
    pb_ent.add_oct_hollow_ring(1.98, 2.32, 2.02, 2.26, 2.74, 2.98, "Weathered_Concrete", bevel=0.010)
    # Heavy bolted gunmetal coping trim crowning the octagonal parapet rim
    pb_ent.add_oct_hollow_ring(2.00, 2.28, 2.04, 2.24, 2.96, 3.03, "Riveted_Gunmetal", bevel=0.006)

    # Recessed glowing crimson-red horizontal warning slits tucked under the cornice overhang on sides!
    for k in range(1, 8):
        rot_k = _rot_for_face(k)
        pb_ent.add_box(rot_k @ V((0.0, -2.26, 2.66)), (0.58, 0.08, 0.08), "Riveted_Gunmetal", rot=rot_k, bevel=0.004)
        pb_ent.add_box(rot_k @ V((0.0, -2.295, 2.66)), (0.42, 0.032, 0.036), "Red_Status_Glow", rot=rot_k, bevel=0.003)

    # Front Bolted Trapezoidal Crimson-Red Armored Pediment (X in [-1.24..+1.24], Z = 2.22 -> 3.04, Y = -2.38)!
    # Outer beveled heavy gunmetal steel frame
    ped_outer = [(-1.26, 2.20), (1.26, 2.20), (0.68, 3.05), (-0.68, 3.05)]
    pb_ent.add_prism_xz(ped_outer, -2.42, -2.14, "Riveted_Gunmetal", bevel=0.014, segments=2)
    # Inner distressed crimson-red painted steel panel (`team_color`!)
    ped_red = [(-1.14, 2.27), (1.14, 2.27), (0.61, 2.97), (-0.61, 2.97)]
    pb_ent.add_prism_xz(ped_red, -2.455, -2.34, "team_color", bevel=0.008, segments=2)
    # Perimeter hex armor bolts studding the crimson pediment steel plate!
    bolt_pts = [
        (-1.04, 2.34), (-0.52, 2.34), (0.0, 2.34), (0.52, 2.34), (1.04, 2.34),
        (-0.84, 2.62), (0.84, 2.62),
        (-0.56, 2.90), (0.0, 2.90), (0.56, 2.90),
    ]
    for bx, bz in bolt_pts:
        pb_ent.add_rivet((bx, -2.455, bz), V((0.0, -1.0, 0.0)), radius=0.022, height=0.018, mat="Aged_Bronze_Conduit")

    ent_obj = pb_ent.build_object(mats, col, parent=root)

    # ------------------------------------------------------------------
    # 3. 3D Sculpted Cyborg Faction Fang Emblem (`pediment_fang`) with Glowing Red Eyes!
    # ------------------------------------------------------------------
    pb_fang = PartBuilder("pediment_fang", origin=(0.0, -2.47, 2.62))
    # Iconic sharp jagged triangular Cyborg Fang silhouette matching concept art!
    fang_poly = [
        (0.0, 2.29),      # Sharp bottom central fang tip!
        (0.14, 2.60),     # Right inner cheek notch
        (0.22, 2.54),     # Right lower secondary fang barb
        (0.46, 2.91),     # Right outer swept wingtip!
        (0.14, 2.81),     # Right upper crown dip
        (0.0, 2.88),      # Central upper brow ridge
        (-0.14, 2.81),    # Left upper crown dip
        (-0.46, 2.91),    # Left outer swept wingtip!
        (-0.22, 2.54),    # Left lower secondary fang barb
        (-0.14, 2.60),    # Left inner cheek notch
    ]
    pb_fang.add_prism_xz(fang_poly, -2.505, -2.445, "Obsidian_Fang", bevel=0.008, segments=2)

    # Two Menacing Glowing Crimson-Red Angled Slit Eyes set right into the black Fang!
    for sx in (-1.0, +1.0):
        eye_poly = [
            (sx * 0.06, 2.70),
            (sx * 0.21, 2.77),
            (sx * 0.18, 2.71),
            (sx * 0.07, 2.66),
        ]
        if sx < 0:
            eye_poly = list(reversed(eye_poly))
        pb_fang.add_prism_xz(eye_poly, -2.518, -2.495, "Red_Status_Glow", bevel=0.003, segments=1)

    # Parent cleanly to ent_obj with exact LOCAL offset relative to ent_obj's origin (0, 0, 2.60) so it sits FLUSH on the crimson pediment!
    fang_obj = pb_fang.build_object(mats, col, parent=ent_obj)
    fang_obj.location = V((0.0, -2.47, 2.62)) - ent_obj.location
    return [col_obj, ent_obj, fang_obj]


def build_conduit_pylons(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    root: bpy.types.Object,
) -> list[bpy.types.Object]:
    """Build the 4 heavy riveted aged-bronze pressurized conduit pipes & louvered armored ground condenser pylons (`pylon_01..04`)."""
    # Placed cleanly at the 4 side-flanking vertices of the octagon:
    # -157.5 deg (front-left side), -22.5 deg (front-right side), +157.5 deg (back-left), +22.5 deg (back-right)!
    # Matches the exact left & right arching bronze pipes + louvered vent boxes in the concept art!
    pylon_angles_deg = [
        ("pylon_01", -157.5),
        ("pylon_02", -22.5),
        ("pylon_03", 157.5),
        ("pylon_04", 22.5),
    ]
    objs: list[bpy.types.Object] = []

    for pname, deg in pylon_angles_deg:
        ang = math.radians(deg)
        # Local -Y points radially OUTWARD along `ang`!
        rot_z = Matrix.Rotation(ang + math.pi * 0.5, 4, "Z")
        base_pos = rot_z @ V((0.0, -2.56, PLINTH_Z1))
        pb = PartBuilder(pname, origin=(base_pos.x, base_pos.y, base_pos.z))

        # 1. Heavy Armored Ground Condenser / Heat-Exchanger Box (Z = 0.34 -> 1.48, tucked flush against pier!)
        pb.add_box(rot_z @ V((0.0, -2.62, 0.90)), (0.58, 0.44, 1.12), "Riveted_Gunmetal", rot=rot_z, bevel=0.012)
        # Olive armored side cheek plates
        pb.add_box(rot_z @ V((0.0, -2.64, 0.90)), (0.62, 0.32, 0.92), "Olive_Dome_Armor", rot=rot_z, bevel=0.008)
        # Sloped armored top manifold cap (Z = 1.46 -> 1.62)
        pb.add_box(rot_z @ V((0.0, -2.58, 1.50)), (0.52, 0.40, 0.16), "Riveted_Gunmetal", rot=rot_z, bevel=0.010)
        # Deeply recessed vertical cooling louver grille on the outward-facing front of the vent box!
        pb.add_box(rot_z @ V((0.0, -2.81, 0.90)), (0.42, 0.08, 0.78), "Interior_Dark", rot=rot_z, bevel=0.004)
        for li in range(7):
            lx = -0.165 + li * 0.055
            pb.add_box(rot_z @ V((lx, -2.84, 0.90)), (0.022, 0.075, 0.74), "Riveted_Gunmetal", rot=rot_z, bevel=0.003)
        # Horizontal tie bar & bolted base anchor plate
        pb.add_box(rot_z @ V((0.0, -2.85, 0.90)), (0.46, 0.03, 0.045), "Aged_Bronze_Conduit", rot=rot_z, bevel=0.003)
        pb.add_box(rot_z @ V((0.0, -2.65, 0.38)), (0.64, 0.48, 0.08), "Riveted_Gunmetal", rot=rot_z, bevel=0.006)
        # Subtle glowing red status slit on both side flanks of the condenser box!
        for sx in (-1.0, +1.0):
            pb.add_box(rot_z @ V((sx * 0.315, -2.66, 0.86)), (0.022, 0.032, 0.16), "Red_Status_Glow", rot=rot_z, bevel=0.003)

        # 2. Thick Riveted Aged-Bronze Pressurized Conduit Pipe arching up & over the cornice into dome base!
        # Smooth 3D centerline path in local (0, y_radial, z) coordinates:
        # Starts cleanly inside top of condenser box (y=-2.56, z=1.52), rises battered along pier to cornice,
        # arches smoothly in a 90-deg pressurized elbow over cornice (z=3.02), enters dome collar (y=-1.82, z=3.02)!
        local_pipe_pts = [
            V((0.0, -2.56, 1.50)),
            V((0.0, -2.52, 1.72)),
            V((0.0, -2.44, 2.15)),
            V((0.0, -2.38, 2.62)),
            V((0.0, -2.34, 2.86)),
            V((0.0, -2.24, 3.00)),
            V((0.0, -2.08, 3.06)),
            V((0.0, -1.86, 3.06)),
            V((0.0, -1.72, 3.04)),
        ]
        world_pipe_pts = [rot_z @ p for p in local_pipe_pts]
        pb.add_pipe_path(
            world_pipe_pts,
            radius=0.145,
            segs=18,
            mat="Aged_Bronze_Conduit",
            flange_indices=(1, 2, 4, 6, 7),
            flange_mat="Riveted_Gunmetal",
        )
        # Heavy bolted bronze manifold collar anchoring pipe cleanly to the dome base ring!
        pb.add_cylinder(
            rot_z @ V((0.0, -1.84, 3.05)), 0.22, 0.22, 0.18, 14,
            "Riveted_Gunmetal", rot=rot_z @ Matrix.Rotation(math.pi * 0.5, 4, "X"), smooth=True, bevel=0.008,
        )
        # Heavy steel pipe clamp saddle strapping pipe to cornice wall!
        pb.add_box(rot_z @ V((0.0, -2.26, 2.40)), (0.34, 0.24, 0.12), "Riveted_Gunmetal", rot=rot_z, bevel=0.006)

        objs.append(pb.build_object(mats, col, parent=root))

    return objs
