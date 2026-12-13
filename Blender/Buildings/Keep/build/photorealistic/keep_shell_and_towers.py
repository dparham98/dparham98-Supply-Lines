"""Photorealistic Keep — Core Fortress Shell, 4 Corner Towers, Side & Rear Facades, and Crates."""

from __future__ import annotations

import math
import bpy
from mathutils import Matrix, Vector as V

from geom_utils import PartBuilder


def _build_corner_tower_local(name: str, cx: float, cy: float, rot_z: float) -> tuple[PartBuilder, PartBuilder]:
    """Build one corner tower cleanly split into main shaft + detachable crown cap (identical rest geometry)."""
    pb = PartBuilder(name, origin=(0.0, 0.0, 0.0))
    pb_cap = PartBuilder(name.replace("corner_tower_", "tower_cap_"), origin=(0.0, 0.0, 4.54))

    # ------------------------------------------------------------------
    # 1. Ground Base Plinth (Z = 0.00 -> 1.14), outer faces at +0.87, -0.87
    # ------------------------------------------------------------------
    # Lowest toe-kick stone footing (Z = 0.00 -> 0.16)
    pb.add_frustum_oct(
        (0.0, 0.0), 0.00, 0.16,
        0.90, 0.90, 0.34,
        0.89, 0.89, 0.33,
        "Travertine_Plinth", bevel=0.012,
    )
    # Main stepped ashlar plinth in 3 courses (Z = 0.16 -> 0.98)
    for i in range(3):
        z0 = 0.16 + i * 0.273
        z1 = z0 + 0.266
        pb.add_frustum_oct(
            (0.0, 0.0), z0, z1,
            0.87, 0.87, 0.32,
            0.87, 0.87, 0.32,
            "Weathered_Travertine", bevel=0.011,
        )
    # Recessed dark mortar core inside plinth
    pb.add_frustum_oct(
        (0.0, 0.0), 0.14, 1.00,
        0.84, 0.84, 0.31,
        0.84, 0.84, 0.31,
        "Travertine_Plinth", bevel=0.0,
    )
    # Sloped water-table cap transitioning plinth to shaft (Z = 0.98 -> 1.14)
    pb.add_frustum_oct(
        (0.0, 0.0), 0.98, 1.14,
        0.87, 0.87, 0.32,
        0.77, 0.77, 0.28,
        "Weathered_Travertine", bevel=0.010,
    )
    # Thin brushed-gold plinth collar molding at Z = 1.12 -> 1.17
    pb.add_frustum_oct(
        (0.0, 0.0), 1.12, 1.17,
        0.79, 0.79, 0.29,
        0.78, 0.78, 0.28,
        "Brushed_Sovereign_Gold", bevel=0.004,
    )

    # ------------------------------------------------------------------
    # 2. Main Tower Shaft (Z = 1.14 -> 4.56)
    # ------------------------------------------------------------------
    # Solid inner masonry core (inset so recessed vertical light bays have 0.16m true depth!)
    pb.add_frustum_oct(
        (0.0, 0.0), 1.12, 4.56,
        0.64, 0.64, 0.22,
        0.64, 0.64, 0.22,
        "Travertine_Plinth", bevel=0.008,
    )

    # Outer 45-degree corner buttress pier at (+X, -Y) — stepped ashlar stone pilaster!
    # Plus flanking piers on the two exposed faces (-Y and +X) creating the vertical light bays!
    # Flanking masonry piers on the -Y face (left pier X in [-0.77..-0.38], right pier X in [+0.38..+0.77])
    pb.add_ashlar_pier(-0.78, -0.37, -0.77, -0.52, 1.16, 4.54, "Weathered_Travertine", course_h=0.42)
    pb.add_ashlar_pier(0.37, 0.77, -0.77, -0.37, 1.16, 4.54, "Weathered_Travertine", course_h=0.42)
    # Flanking masonry piers on the +X face (back pier Y in [+0.37..+0.78])
    pb.add_ashlar_pier(0.52, 0.77, 0.37, 0.78, 1.16, 4.54, "Weathered_Travertine", course_h=0.42)
    # Inner corner masonry connecting smoothly into curtain walls (-X, +Y quadrant)
    pb.add_ashlar_pier(-0.84, 0.56, -0.56, 0.84, 1.16, 4.54, "Weathered_Travertine", course_h=0.42)

    # Extra projecting stepped Art Deco corner cheek ribs at the outer (+X, -Y) corner!
    # Gives that iconic layered vertical stepped silhouette visible on all 4 corner towers!
    pb.add_ashlar_pier(0.46, 0.80, -0.80, -0.46, 1.16, 4.38, "Weathered_Travertine", course_h=0.42)
    pb.add_ashlar_pier(-0.76, -0.43, -0.80, -0.62, 1.16, 4.38, "Weathered_Travertine", course_h=0.42)
    pb.add_ashlar_pier(0.62, 0.80, 0.43, 0.76, 1.16, 4.38, "Weathered_Travertine", course_h=0.42)

    # Corner gold vertical trim beads along the recessed light-bay edges
    for x_trim in (-0.375, 0.375):
        pb.add_box((x_trim, -0.74, 2.85), (0.045, 0.10, 3.34), "Brushed_Sovereign_Gold", bevel=0.005)
    for y_trim in (-0.375, 0.375):
        pb.add_box((0.74, y_trim, 2.85), (0.10, 0.045, 3.34), "Brushed_Sovereign_Gold", bevel=0.005)

    # ------------------------------------------------------------------
    # 3. Recessed Gold-Fluted Amber Light Bays on BOTH Exposed Faces (-Y & +X)
    # ------------------------------------------------------------------
    def add_tower_light_bay(face: str) -> None:
        # 5 brushed-gold vertical divider ribs + 4 glowing amber vertical light tubes
        # Cleanly seated ABOVE the ashlar base plinth (Z = 1.06 .. 4.44), with crisp narrow
        # vertical gold fluting continuing down the center of the plinth for Art Deco continuity!
        rib_offsets = [-0.30, -0.15, 0.0, 0.15, 0.30]
        tube_offsets = [-0.225, -0.075, 0.075, 0.225]
        tube_tops = [3.72, 4.34, 4.34, 3.72]  # Stepped Art Deco waterfall cascade
        tube_bots = [1.18, 1.12, 1.12, 1.18]  # Cleanly above plinth water-table!

        if face == "-Y":
            pb.add_box((0.0, -0.645, 2.84), (0.72, 0.04, 3.34), "Dark_Bronze_Recess", bevel=0.003)
            # Subtle narrow fluted gold inset on plinth face (clean masonry, no bulky brown patch!)
            for rx in (-0.11, 0.0, 0.11):
                pb.add_box((rx, -0.875, 0.54), (0.044, 0.04, 0.92), "Brushed_Sovereign_Gold", bevel=0.004)
            for rx in rib_offsets:
                h_top = 4.46 if abs(rx) < 0.20 else 4.38
                pb.add_box((rx, -0.71, 0.5 * (1.14 + h_top)), (0.052, 0.12, h_top - 1.14), "Brushed_Sovereign_Gold", bevel=0.006)
            for tx, tb, tt in zip(tube_offsets, tube_bots, tube_tops):
                pb.add_box((tx, -0.685, 0.5 * (tb + tt)), (0.048, 0.052, tt - tb), "Amber_Light_Flute", bevel=0.008)
                z_clip = tb + 0.68
                while z_clip < tt - 0.25:
                    pb.add_box((tx, -0.71, z_clip), (0.060, 0.022, 0.020), "Dark_Bronze_Recess", bevel=0.003)
                    z_clip += 0.78
            pb.add_box((0.0, -0.72, 4.48), (0.76, 0.14, 0.09), "Brushed_Sovereign_Gold", bevel=0.006)
        else:  # "+X"
            pb.add_box((0.645, 0.0, 2.84), (0.04, 0.72, 3.34), "Dark_Bronze_Recess", bevel=0.003)
            for ry in (-0.11, 0.0, 0.11):
                pb.add_box((0.875, ry, 0.54), (0.04, 0.044, 0.92), "Brushed_Sovereign_Gold", bevel=0.004)
            for ry in rib_offsets:
                h_top = 4.46 if abs(ry) < 0.20 else 4.38
                pb.add_box((0.71, ry, 0.5 * (1.14 + h_top)), (0.12, 0.052, h_top - 1.14), "Brushed_Sovereign_Gold", bevel=0.006)
            for ty, tb, tt in zip(tube_offsets, tube_bots, tube_tops):
                pb.add_box((0.685, ty, 0.5 * (tb + tt)), (0.052, 0.048, tt - tb), "Amber_Light_Flute", bevel=0.008)
                z_clip = tb + 0.68
                while z_clip < tt - 0.25:
                    pb.add_box((0.71, ty, z_clip), (0.022, 0.060, 0.020), "Dark_Bronze_Recess", bevel=0.003)
                    z_clip += 0.78
            pb.add_box((0.72, 0.0, 4.48), (0.14, 0.76, 0.09), "Brushed_Sovereign_Gold", bevel=0.006)

    add_tower_light_bay("-Y")
    add_tower_light_bay("+X")

    # ------------------------------------------------------------------
    # 4. Tower Crown — Separate Detachable Crown Cap (origin at Z = 4.54 for realistic build/collapse!)
    # ------------------------------------------------------------------
    pb_cap.add_frustum_oct(
        (0.0, 0.0), 4.54, 4.68,
        0.79, 0.79, 0.29,
        0.75, 0.75, 0.27,
        "Weathered_Travertine", bevel=0.010,
    )
    pb_cap.add_frustum_oct(
        (0.0, 0.0), 4.68, 4.82,
        0.71, 0.71, 0.26,
        0.65, 0.65, 0.24,
        "Weathered_Travertine", bevel=0.009,
    )
    pb_cap.add_frustum_oct(
        (0.0, 0.0), 4.82, 4.91,
        0.67, 0.67, 0.25,
        0.64, 0.64, 0.24,
        "Brushed_Sovereign_Gold", bevel=0.006,
    )
    pb_cap.add_frustum_oct(
        (0.0, 0.0), 4.91, 4.97,
        0.58, 0.58, 0.22,
        0.58, 0.58, 0.22,
        "Amber_Light_Flute", bevel=0.003,
    )
    pb_cap.add_frustum_oct(
        (0.0, 0.0), 4.97, 5.12,
        0.63, 0.63, 0.24,
        0.60, 0.60, 0.23,
        "Anodized_Obsidian_Steel", bevel=0.008,
    )
    pb_cap.add_frustum_oct(
        (0.0, 0.0), 5.12, 5.36,
        0.59, 0.59, 0.22,
        0.47, 0.47, 0.18,
        "Anodized_Obsidian_Steel", bevel=0.010,
    )
    pb_cap.add_frustum_oct(
        (0.0, 0.0), 5.09, 5.13,
        0.615, 0.615, 0.23,
        0.61, 0.61, 0.23,
        "Brushed_Sovereign_Gold", bevel=0.004,
    )
    pb_cap.add_frustum_oct(
        (0.0, 0.0), 5.36, 5.40,
        0.41, 0.41, 0.15,
        0.39, 0.39, 0.14,
        "Dark_Bronze_Recess", bevel=0.005,
    )

    return pb, pb_cap


def build_corner_towers(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    root: bpy.types.Object,
) -> list[bpy.types.Object]:
    """Instantiate all 4 radially symmetric corner towers and their separate armored crown caps."""
    specs = [
        ("corner_tower_FR", (+3.95, -3.95, 0.0), 0.0),
        ("corner_tower_BR", (+3.95, +3.95, 0.0), math.pi * 0.5),
        ("corner_tower_BL", (-3.95, +3.95, 0.0), math.pi),
        ("corner_tower_FL", (-3.95, -3.95, 0.0), -math.pi * 0.5),
    ]
    objs = []
    for name, loc, rz in specs:
        pb, pb_cap = _build_corner_tower_local(name, loc[0], loc[1], rz)
        obj = pb.build_object(mats, col, parent=root)
        obj.location = V(loc)
        obj.rotation_euler = (0.0, 0.0, rz)
        objs.append(obj)

        cap_obj = pb_cap.build_object(mats, col, parent=root)
        cap_obj.location = V((loc[0], loc[1], 4.54))
        cap_obj.rotation_euler = (0.0, 0.0, rz)
        objs.append(cap_obj)
    return objs


def build_core_and_side_rear_walls(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    root: bpy.types.Object,
) -> list[bpy.types.Object]:
    """Build the separate ground foundation plinth, solid core, side receiving bays (+X/-X), and rear wall (+Y)."""
    # Separate Ground Foundation Plinth (`plinth`) for realistic stage-1 construction & ruin anchor!
    pb_plinth = PartBuilder("plinth")
    pb_plinth.add_box((0.0, 0.0, 0.08), (8.44, 8.44, 0.16), "Travertine_Plinth", bevel=0.010)
    # Recessed anchor foundation curb around perimeter (flush at Z = 0.0 -> 0.12)
    pb_plinth.add_frustum_oct(
        (0.0, 0.0), 0.0, 0.10,
        4.72, 4.72, 0.65,
        4.68, 4.68, 0.62,
        "Travertine_Plinth", bevel=0.008,
    )
    plinth_obj = pb_plinth.build_object(mats, col, parent=root)

    pb = PartBuilder("bastion_walls")

    # ------------------------------------------------------------------
    # 1. Solid Inner Fortress Core (zero light leaks!)
    # ------------------------------------------------------------------
    # Solid inner bastion block (recessed behind doors so door bays have real 0.45m shadow depth)
    pb.add_box((0.0, 0.0, 2.15), (7.60, 7.60, 4.18), "Interior_Dark", bevel=0.0)
    # Solid upper floor deck under the blue ziggurat roof
    pb.add_box((0.0, 0.0, 4.24), (8.56, 8.56, 0.18), "Travertine_Plinth", bevel=0.010)

    # ------------------------------------------------------------------
    # 2. Symmetric Side Facades (+X and -X) — Receiving Bays, Louvers, Chevrons
    # ------------------------------------------------------------------
    for side_sign in (+1.0, -1.0):
        # Rotate +X geometry by 0 deg (right) or 180 deg (left) -> let's construct cleanly via rot_z
        # In local side coordinates, build on -Y (then rot_z = +90 deg gives +X, rot_z = -90 deg gives -X!)
        rz = math.pi * 0.5 if side_sign > 0 else -math.pi * 0.5

        def s_box(cx: float, cy: float, cz: float, sx: float, sy: float, sz: float, mat: str, bev: float = 0.008) -> None:
            # Map local (-Y facing) to +X (rz=+90) or -X (rz=-90)
            rot = Matrix.Rotation(rz, 4, "Z")
            pos = rot @ V((cx, cy, cz))
            pb.add_box(pos, (sx, sy, sz), mat, rot=rot, bevel=bev)

        def s_ashlar(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, mat: str) -> None:
            # Build ashlar pier using s_box courses
            total_h = z1 - z0
            n = max(1, int(round(total_h / 0.42)))
            dz = total_h / n
            cx = 0.5 * (x0 + x1)
            cy = 0.5 * (y0 + y1)
            sx = abs(x1 - x0)
            sy = abs(y1 - y0)
            s_box(cx, cy, 0.5 * (z0 + z1), sx - 0.02, sy - 0.02, total_h - 0.01, "Travertine_Plinth", bev=0.0)
            for i in range(n):
                cz0 = z0 + i * dz + (0.004 if i > 0 else 0.0)
                cz1 = z0 + (i + 1) * dz - (0.004 if i < n - 1 else 0.0)
                s_box(cx, cy, 0.5 * (cz0 + cz1), sx, sy, cz1 - cz0, mat, bev=0.010)

        # Ground footing & flanking stone masonry walls (local X in [-3.12..+3.12], face at Y = -4.32)
        s_box(0.0, -4.24, 0.09, 6.24, 0.24, 0.18, "Travertine_Plinth", bev=0.008)
        # Outer pilasters flanking the light slots & receiving bay
        for sx_sign in (-1.0, +1.0):
            s_ashlar(sx_sign * 2.86, sx_sign * 3.16, -4.36, -3.90, 0.16, 3.58, "Weathered_Travertine")
            s_ashlar(sx_sign * 1.98, sx_sign * 2.24, -4.36, -3.90, 0.16, 3.58, "Weathered_Travertine")
            # Recessed vertical amber light flute alcove between X = 2.24 and 2.86
            ax = sx_sign * 2.55
            s_box(ax, -4.16, 1.88, 0.64, 0.08, 3.40, "Dark_Bronze_Recess", bev=0.004)
            # 3 brushed-gold vertical ribs + 2 tall warm amber light tubes
            for rx in (-0.24, 0.0, 0.24):
                s_box(ax + rx, -4.24, 1.88, 0.048, 0.14, 3.36, "Brushed_Sovereign_Gold", bev=0.005)
            for tx, th in ((-0.12, 2.72), (0.12, 2.24)):
                z_bot = 0.34
                z_top = z_bot + th
                s_box(ax + tx, -4.20, 0.5 * (z_bot + z_top), 0.042, 0.048, th, "Amber_Light_Flute", bev=0.006)
            # Gold sill and cap for light alcove
            s_box(ax, -4.26, 0.22, 0.66, 0.16, 0.08, "Brushed_Sovereign_Gold", bev=0.005)
            s_box(ax, -4.26, 3.54, 0.66, 0.16, 0.08, "Brushed_Sovereign_Gold", bev=0.005)

        # Lower Receiving Bay Chamfered Arch Surround (local X in [-1.98..+1.98], Z = 0.0 -> 2.16)
        pb.add_arch_frame_xz(
            half_w_in=1.72, h_straight_in=1.50, h_top_in=1.84, chamfer_in=0.34,
            thickness=0.26, y0=-4.50, y1=-4.02, mat="Weathered_Travertine",
            z_base=0.0, bevel=0.012, rot_z=rz,
        )
        # Inner dark bronze & gold recessed step inside the cargo arch
        pb.add_arch_frame_xz(
            half_w_in=1.64, h_straight_in=1.46, h_top_in=1.76, chamfer_in=0.30,
            thickness=0.09, y0=-4.44, y1=-4.00, mat="Dark_Bronze_Recess",
            z_base=0.0, bevel=0.006, rot_z=rz,
        )
        pb.add_arch_frame_xz(
            half_w_in=1.70, h_straight_in=1.50, h_top_in=1.82, chamfer_in=0.32,
            thickness=0.04, y0=-4.52, y1=-4.46, mat="Brushed_Sovereign_Gold",
            z_base=0.0, bevel=0.004, rot_z=rz,
        )
        # Heavy Armored Roll-Up Cargo Shutter Door (deeply recessed at Y = -4.08)
        s_box(0.0, -3.96, 0.92, 3.40, 0.10, 1.84, "Interior_Dark", bev=0.0)
        n_slats = 7
        slat_h = 1.76 / n_slats
        for i in range(n_slats):
            sz_c = 0.04 + (i + 0.5) * slat_h
            # Clip top slat width slightly inside chamfer
            sw = 3.30 if i < n_slats - 1 else 2.86
            s_box(0.0, -4.08, sz_c, sw, 0.08, slat_h - 0.016, "Blast_Door_Armor", bev=0.006)
            # Subtle central stiffener rib on each slat
            s_box(0.0, -4.115, sz_c, sw - 0.08, 0.025, 0.032, "Anodized_Obsidian_Steel", bev=0.004)
        # Side guide rails for cargo shutter
        for gx in (-1.62, 1.62):
            s_box(gx, -4.14, 0.78, 0.07, 0.14, 1.56, "Anodized_Obsidian_Steel", bev=0.004)

        # Horizontal stone spandrel beam between cargo bay and upper louver gallery (Z = 2.10 -> 2.30)
        s_box(0.0, -4.28, 2.20, 4.02, 0.28, 0.20, "Weathered_Travertine", bev=0.010)
        s_box(0.0, -4.38, 2.28, 4.04, 0.12, 0.055, "Brushed_Sovereign_Gold", bev=0.004)

        # Upper Recessed Industrial Ventilation / Protective Louver Gallery (Z = 2.30 -> 3.54)
        s_box(0.0, -3.98, 2.92, 3.88, 0.12, 1.24, "Interior_Dark", bev=0.0)
        # Recessed dark frame around gallery
        s_box(0.0, -4.22, 2.34, 3.92, 0.30, 0.08, "Dark_Bronze_Recess", bev=0.005)
        s_box(0.0, -4.22, 3.50, 3.92, 0.30, 0.08, "Dark_Bronze_Recess", bev=0.005)
        # 17 crisp vertical structural bronze/iron louver bars + 2 horizontal tie rods
        for i in range(17):
            lx = -1.76 + i * (3.52 / 16.0)
            is_major = (i % 4 == 0)
            s_box(
                lx, -4.20 if is_major else -4.14, 2.92,
                0.075 if is_major else 0.042,
                0.22 if is_major else 0.14,
                1.14,
                "Brushed_Sovereign_Gold" if is_major else "Dark_Bronze_Recess",
                bev=0.004,
            )
        for hz in (2.68, 3.16):
            s_box(0.0, -4.10, hz, 3.70, 0.06, 0.045, "Anodized_Obsidian_Steel", bev=0.004)
        # Subtle warm interior light glow peeking softly deep behind the louvers
        s_box(0.0, -3.96, 2.92, 3.20, 0.02, 0.65, "Amber_Interior_Glow", bev=0.0)

        # Upper Side Royal-Blue Frieze & Gold Double-Chevron Emblem (Z = 3.56 -> 4.24)
        s_box(0.0, -4.32, 3.60, 6.24, 0.24, 0.09, "Brushed_Sovereign_Gold", bev=0.006)
        s_box(0.0, -4.22, 3.90, 6.24, 0.22, 0.56, "Royal_Cobalt_Enamel", bev=0.006)
        # Upper projecting stepped limestone & gold cornice (Z = 4.18 -> 4.38)
        s_box(0.0, -4.36, 4.21, 6.28, 0.32, 0.08, "Brushed_Sovereign_Gold", bev=0.006)
        s_box(0.0, -4.38, 4.31, 6.30, 0.38, 0.14, "Weathered_Travertine", bev=0.010)
        # Centered raised dark-bronze trapezoidal plaque + crisp 3D Gold Double-Chevron (V over V)!
        plaque_pts = [(-1.05, 3.63), (1.05, 3.63), (1.35, 4.17), (-1.35, 4.17)]
        pb.add_prism_xz(plaque_pts, -4.37, -4.26, "Anodized_Obsidian_Steel", bevel=0.008, rot_z=rz)
        inner_plaque = [(-0.92, 3.67), (0.92, 3.67), (1.18, 4.13), (-1.18, 4.13)]
        pb.add_prism_xz(inner_plaque, -4.40, -4.34, "Royal_Cobalt_Enamel", bevel=0.005, rot_z=rz)
        # Double gold chevron (V over V) matching the concept art right frieze!
        pb.add_chevron_xz(0.0, 4.03, 0.72, 0.24, 0.075, -4.44, -4.38, "Brushed_Sovereign_Gold", bevel=0.004, rot_z=rz)
        pb.add_chevron_xz(0.0, 3.85, 0.50, 0.17, 0.065, -4.44, -4.38, "Brushed_Sovereign_Gold", bevel=0.004, rot_z=rz)

    # ------------------------------------------------------------------
    # 3. Rear Facade (+Y, rot_z = 180 deg) — Fortified Rear Service Bulkhead
    # ------------------------------------------------------------------
    rz_back = math.pi

    def b_box(cx: float, cy: float, cz: float, sx: float, sy: float, sz: float, mat: str, bev: float = 0.008) -> None:
        rot = Matrix.Rotation(rz_back, 4, "Z")
        pos = rot @ V((cx, cy, cz))
        pb.add_box(pos, (sx, sy, sz), mat, rot=rot, bevel=bev)

    b_box(0.0, -4.24, 0.09, 6.24, 0.24, 0.18, "Travertine_Plinth", bev=0.008)
    for sx_sign in (-1.0, +1.0):
        # Outer & inner rear stone piers
        for z_i in range(8):
            z0 = 0.16 + z_i * 0.42
            z1 = z0 + 0.412
            b_box(sx_sign * 2.98, -4.14, 0.5 * (z0 + z1), 0.34, 0.44, z1 - z0, "Weathered_Travertine", bev=0.010)
            b_box(sx_sign * 2.02, -4.14, 0.5 * (z0 + z1), 0.34, 0.44, z1 - z0, "Weathered_Travertine", bev=0.010)
        # Rear flanking vertical amber light flutes
        ax = sx_sign * 2.50
        b_box(ax, -4.16, 1.88, 0.64, 0.08, 3.36, "Dark_Bronze_Recess", bev=0.004)
        for rx in (-0.22, 0.0, 0.22):
            b_box(ax + rx, -4.24, 1.88, 0.048, 0.14, 3.32, "Brushed_Sovereign_Gold", bev=0.005)
        for tx, th in ((-0.11, 2.70), (0.11, 2.25)):
            b_box(ax + tx, -4.20, 0.34 + 0.5 * th, 0.042, 0.048, th, "Amber_Light_Flute", bev=0.006)
        b_box(ax, -4.26, 0.22, 0.66, 0.16, 0.08, "Brushed_Sovereign_Gold", bev=0.005)
        b_box(ax, -4.26, 3.52, 0.66, 0.16, 0.08, "Brushed_Sovereign_Gold", bev=0.005)

    # Rear fortified double-leaf service blast door (chamfered arch matching fortress style)
    pb.add_arch_frame_xz(
        half_w_in=1.22, h_straight_in=1.78, h_top_in=2.14, chamfer_in=0.36,
        thickness=0.34, y0=-4.52, y1=-4.02, mat="Weathered_Travertine",
        z_base=0.0, bevel=0.012, rot_z=rz_back,
    )
    pb.add_arch_frame_xz(
        half_w_in=1.16, h_straight_in=1.74, h_top_in=2.08, chamfer_in=0.34,
        thickness=0.09, y0=-4.56, y1=-4.44, mat="Brushed_Sovereign_Gold",
        z_base=0.0, bevel=0.006, rot_z=rz_back,
    )
    # Recessed armored double blast doors
    b_box(-0.58, -4.08, 1.06, 1.12, 0.10, 2.10, "Blast_Door_Armor", bev=0.008)
    b_box(+0.58, -4.08, 1.06, 1.12, 0.10, 2.10, "Blast_Door_Armor", bev=0.008)
    b_box(0.0, -4.14, 1.06, 0.08, 0.08, 2.04, "Brushed_Sovereign_Gold", bev=0.005)
    # Rear upper armored exhaust louver bank (Z = 2.52 -> 3.48) with subtle warm interior wash
    b_box(0.0, -4.24, 2.56, 3.74, 0.30, 0.14, "Weathered_Travertine", bev=0.008)
    b_box(0.0, -4.02, 3.04, 3.68, 0.10, 0.88, "Interior_Dark", bev=0.0)
    b_box(0.0, -3.99, 3.04, 3.00, 0.02, 0.48, "Amber_Interior_Glow", bev=0.0)
    for i in range(13):
        lx = -1.56 + i * (3.12 / 12.0)
        is_maj = (i % 3 == 0)
        b_box(
            lx, -4.18, 3.04,
            0.065 if is_maj else 0.044, 0.18, 0.82,
            "Brushed_Sovereign_Gold" if is_maj else "Dark_Bronze_Recess", bev=0.004,
        )
    # Rear upper royal-blue frieze + gold double-chevron + cornice
    b_box(0.0, -4.32, 3.56, 6.24, 0.24, 0.09, "Brushed_Sovereign_Gold", bev=0.006)
    b_box(0.0, -4.22, 3.88, 6.24, 0.22, 0.58, "Royal_Cobalt_Enamel", bev=0.006)
    b_box(0.0, -4.36, 4.21, 6.28, 0.32, 0.08, "Brushed_Sovereign_Gold", bev=0.006)
    b_box(0.0, -4.38, 4.31, 6.30, 0.38, 0.14, "Weathered_Travertine", bev=0.010)
    pb.add_chevron_xz(0.0, 4.02, 0.78, 0.26, 0.075, -4.40, -4.33, "Brushed_Sovereign_Gold", bevel=0.004, rot_z=rz_back)
    pb.add_chevron_xz(0.0, 3.82, 0.54, 0.18, 0.065, -4.40, -4.33, "Brushed_Sovereign_Gold", bevel=0.004, rot_z=rz_back)

    walls_obj = pb.build_object(mats, col, parent=root)

    # ------------------------------------------------------------------
    # 4. Detailed Armored Supply Crates along the +X Receiving Bay
    # ------------------------------------------------------------------
    pb_cr = PartBuilder("supply_crates", origin=(4.58, 0.0, 0.0))
    # Concept art shows 5 crates along +X: Cream, Dark, Dark, Dark, Cream
    crate_specs = [
        (-1.56, "Crate_Ivory", math.radians(1.5)),
        (-0.78, "Crate_Gunmetal", math.radians(-0.8)),
        (0.00, "Crate_Gunmetal", math.radians(0.4)),
        (+0.78, "Crate_Gunmetal", math.radians(-1.2)),
        (+1.56, "Crate_Ivory", math.radians(0.9)),
    ]
    cx_base = 4.58
    for cy_c, body_mat, yaw in crate_specs:
        sx, sy, sz = 0.48, 0.58, 0.48
        c_rot = Matrix.Rotation(yaw, 4, "Z")

        def c_box(dx: float, dy: float, cz: float, bsx: float, bsy: float, bsz: float, m: str, bev: float = 0.006) -> None:
            p = V((cx_base, cy_c, 0.0)) + c_rot @ V((dx, dy, cz))
            pb_cr.add_box(p, (bsx, bsy, bsz), m, rot=c_rot, bevel=bev)

        for dx in (-0.19, 0.19):
            for dy in (-0.24, 0.24):
                c_box(dx, dy, 0.022, 0.09, 0.09, 0.044, "Anodized_Obsidian_Steel", bev=0.005)
        c_box(0.0, 0.0, 0.044 + sz * 0.46, sx, sy, sz * 0.92, body_mat, bev=0.012)
        c_box(0.0, 0.0, 0.044 + sz * 0.96, sx + 0.03, sy + 0.03, 0.06, body_mat, bev=0.009)
        for dx in (-sx * 0.48, sx * 0.48):
            for dy in (-sy * 0.48, sy * 0.48):
                c_box(dx, dy, 0.044 + sz * 0.48, 0.05, 0.05, sz * 0.94, "Anodized_Obsidian_Steel", bev=0.006)
        for dy_rib in (-0.16, 0.0, 0.16):
            c_box(sx * 0.505, dy_rib, 0.044 + sz * 0.46, 0.020, 0.040, sz * 0.70, "Dark_Bronze_Recess", bev=0.004)
        for dy_latch in (-0.17, 0.17):
            c_box(sx * 0.518, dy_latch, 0.044 + sz * 0.87, 0.028, 0.046, 0.070, "Brushed_Sovereign_Gold", bev=0.004)
        for dy_h in (-0.16, 0.16):
            c_box(0.0, dy_h, 0.044 + sz * 1.03, 0.22, 0.028, 0.022, "Anodized_Obsidian_Steel", bev=0.004)

    crates_obj = pb_cr.build_object(mats, col, parent=root)
    return [plinth_obj, walls_obj, crates_obj]
