"""Photorealistic Academy (Chapterhouse) — Parade Court, Curved Wings, Teaching Hall, Doors, Marquee & Command Gallery."""

from __future__ import annotations

import math
import bmesh
import bpy
from mathutils import Matrix, Vector as V

from geom_utils import PartBuilder, bullnose_wing_poly, rounded_rect_poly


def _add_kite_shield_with_winged_sword(pb: PartBuilder, cx: float, cy_face: float, cz: float) -> None:
    """Sculpt the iconic Royal-Blue Kite Shield with beveled gold rim & 3D gilded winged sword on each wing's bullnose!"""
    # Kite shield outer brushed-gold beveled frame (height 0.72m, width 0.48m)
    outer_xz = [
        (cx, cz + 0.36),
        (cx + 0.24, cz + 0.24),
        (cx + 0.22, cz - 0.06),
        (cx, cz - 0.36),
        (cx - 0.22, cz - 0.06),
        (cx - 0.24, cz + 0.24),
    ]
    pb.add_prism_xz(outer_xz, cy_face - 0.055, cy_face + 0.04, "Brushed_Sovereign_Gold", bevel=0.008, segments=2)
    # Recessed deep royal cobalt-blue shield field (`team_color`)
    inner_xz = [
        (cx, cz + 0.31),
        (cx + 0.20, cz + 0.21),
        (cx + 0.18, cz - 0.05),
        (cx, cz - 0.30),
        (cx - 0.18, cz - 0.05),
        (cx - 0.20, cz + 0.21),
    ]
    pb.add_prism_xz(inner_xz, cy_face - 0.066, cy_face - 0.035, "team_color", bevel=0.005, segments=1)

    # Central 3D Gilded Broadsword pointing down across the kite shield!
    # Pommel, grip, crossguard, tapered diamond blade
    pb.add_box((cx, cy_face - 0.082, cz + 0.23), (0.042, 0.028, 0.042), "Brushed_Sovereign_Gold", bevel=0.005)
    pb.add_box((cx, cy_face - 0.080, cz + 0.16), (0.022, 0.024, 0.10), "Dark_Bronze_Recess", bevel=0.003)
    pb.add_box((cx, cy_face - 0.085, cz + 0.11), (0.19, 0.030, 0.030), "Brushed_Sovereign_Gold", bevel=0.005)
    blade_xz = [
        (cx - 0.032, cz + 0.10),
        (cx + 0.032, cz + 0.10),
        (cx + 0.024, cz - 0.16),
        (cx, cz - 0.26),
        (cx - 0.024, cz - 0.16),
    ]
    pb.add_prism_xz(blade_xz, cy_face - 0.092, cy_face - 0.062, "Brushed_Sovereign_Gold", bevel=0.005, segments=1)

    # Twin miniature gilded swept wings hugging the sword inside the kite shield!
    for sx in (-1.0, +1.0):
        for fi in range(5):
            u = fi / 4.0
            ang = math.radians(32.0 - u * 48.0) * sx
            w_len = 0.165 - u * 0.032
            w_z = cz + 0.09 - u * 0.065
            w_x = cx + sx * (0.04 + w_len * 0.42)
            rot = Matrix.Rotation(ang, 4, "Y")
            pb.add_box((w_x, cy_face - 0.078, w_z), (w_len, 0.024, 0.026), "Brushed_Sovereign_Gold", rot=rot, bevel=0.004)


def build_plinth_and_court_marks(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """Build `plinth` (paved parade court slab) and `Court_Formation_Marks_and_Honors` (inlaid brushed-gold markings!)."""
    # 1. `plinth`: Paved Parade Court Slab (strictly inside 5.76 x 5.74 m -> ±2.86 m!)
    pb_pl = PartBuilder("plinth")
    pb_pl.add_box((0.0, 0.0, 0.025), (5.72, 5.72, 0.05), "Courtyard_Stone_Tiles", bevel=0.008)
    # Subtle beveled travertine perimeter curb bordering the rear & flanks of the plot
    pb_pl.add_box((0.0, 2.83, 0.035), (5.72, 0.08, 0.07), "Travertine_Plinth", bevel=0.006)
    plinth_obj = pb_pl.build_object(mats, col)

    # 2. `Court_Formation_Marks_and_Honors`: Inlaid Brushed-Gold Sunburst Compass, Aisle Lines & Formation Brackets!
    pb_mk = PartBuilder("Court_Formation_Marks_and_Honors", origin=(0.0, -1.26, 0.052))
    z0, z1 = 0.048, 0.057
    cy_med = -1.26

    # Central 12-Spoke Round Table Sunburst Compass Medallion!
    pb_mk.add_ring_xy((0.0, cy_med), 0.56, 0.62, z0, z1, 48, "Brushed_Sovereign_Gold", bevel=0.002)
    pb_mk.add_ring_xy((0.0, cy_med), 0.52, 0.55, z0, z1 - 0.002, 48, "Dark_Bronze_Recess", bevel=0.001)
    pb_mk.add_ring_xy((0.0, cy_med), 0.00, 0.095, z0, z1, 24, "Brushed_Sovereign_Gold", bevel=0.002)
    for k in range(12):
        a = (2.0 * math.pi * k) / 12.0
        rot = Matrix.Rotation(a, 4, "Z")
        pb_mk.add_box(rot @ V((0.32, 0.0, 0.053)) + V((0.0, cy_med, 0.0)), (0.48, 0.022, 0.008), "Brushed_Sovereign_Gold", rot=rot, bevel=0.002)

    # Twin straight gold parade aisle lines running forward from the medallion to the court front!
    for sx in (-1.0, +1.0):
        pb_mk.add_box((sx * 0.52, -2.32, 0.053), (0.042, 1.04, 0.008), "Brushed_Sovereign_Gold", bevel=0.002)

    # 3x2 Flanking Gold L-Corner Squad Formation Brackets on BOTH left & right of the parade court!
    for sx in (-1.0, +1.0):
        for gx in (0.94, 1.38):
            for gy in (-0.72, -1.26, -1.80):
                # Crisp 90-degree L-corner marker inlaid flush in courtyard tiles
                pb_mk.add_box((sx * gx, gy, 0.053), (0.14, 0.024, 0.008), "Brushed_Sovereign_Gold", bevel=0.002)
                pb_mk.add_box((sx * (gx + (0.06 if gx > 1.1 else -0.06)), gy + 0.055, 0.053), (0.024, 0.13, 0.008), "Brushed_Sovereign_Gold", bevel=0.002)

    marks_obj = pb_mk.build_object(mats, col)
    return [plinth_obj, marks_obj]


def build_flanking_wings(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """Build `West_simulation_wing` (-X) and `East_tactics_wing` (+X) — streamlined curved-nose Art Deco galleries!"""
    objs: list[bpy.types.Object] = []
    specs = [
        ("West_simulation_wing", -1.0),
        ("East_tactics_wing", +1.0),
    ]
    for wname, sx in specs:
        cx = sx * 2.26
        half_w = 0.56         # Wing spans |X| in [1.70 .. 2.82]
        y_back = 0.42
        y_arc_c = -2.20       # Bullnose tip reaches Y = -2.76 (strictly inside ±2.86!)
        pb = PartBuilder(wname, origin=(cx, -1.10, 0.05))

        # 1. Base travertine foundation plinth following exact bullnose contour (Z = 0.05 -> 0.18)
        poly_base = bullnose_wing_poly(cx, y_back, y_arc_c, half_w + 0.03, segs=18)
        pb.add_prism_xy(poly_base, 0.04, 0.18, "Travertine_Plinth", bevel=0.007)

        # 2. Solid interior core recessed on the courtyard-facing side so the panoramic window gallery has real 3D depth!
        # Main bullnose masonry front end + outer wall (Z = 0.18 -> 1.06)
        poly_front = bullnose_wing_poly(cx, -1.96, y_arc_c, half_w, segs=18)
        pb.add_prism_xy(poly_front, 0.16, 1.06, "Weathered_Travertine", bevel=0.008)
        # Outer flank solid travertine wall (|X| in [2.32 .. 2.82], Y in [-2.00 .. +0.42])
        pb.add_box((sx * 2.57, -0.78, 0.62), (0.50, 2.42, 0.88), "Weathered_Travertine", bevel=0.008)
        # Rear interior dark study wall backing (|X| at 2.22, glowing warm amber interior!)
        pb.add_box((sx * 2.24, -0.84, 0.62), (0.14, 2.28, 0.84), "Interior_Dark", bevel=0.0)
        # Warm golden indirect study cove light strip & interior simulation tables visible through courtyard windows!
        pb.add_box((sx * 2.02, -0.88, 0.96), (0.28, 2.06, 0.04), "Amber_Interior_Glow", bevel=0.002)
        for iy in (-1.68, -1.18, -0.68, -0.18):
            pb.add_box((sx * 1.98, iy, 0.44), (0.34, 0.24, 0.05), "Brushed_Sovereign_Gold", bevel=0.003)
            pb.add_box((sx * 1.98, iy, 0.28), (0.24, 0.14, 0.28), "Dark_Bronze_Recess", bevel=0.003)

        # Inner Courtyard-Facing Continuous Panoramic Glazed Window Wall (X = sx * 1.72, Y in [-2.04 .. +0.12])
        x_win = sx * 1.72
        pb.add_box((x_win, -0.96, 0.62), (0.02, 2.16, 0.84), "Gallery_Tinted_Glass", bevel=0.0)
        # Crisp dark-bronze vertical mullions + top/bottom window frame rails along courtyard side
        pb.add_box((x_win, -0.96, 0.19), (0.08, 2.22, 0.06), "Dark_Bronze_Recess", bevel=0.004)
        pb.add_box((x_win, -0.96, 1.03), (0.08, 2.22, 0.06), "Dark_Bronze_Recess", bevel=0.004)
        pb.add_box((x_win, -0.96, 0.82), (0.06, 2.20, 0.032), "Dark_Bronze_Recess", bevel=0.003)
        for mi in range(10):
            my = -2.02 + mi * (2.10 / 9.0)
            is_maj = (mi % 3 == 0)
            pb.add_box(
                (x_win, my, 0.62),
                (0.085 if is_maj else 0.055, 0.055 if is_maj else 0.032, 0.86),
                "Brushed_Sovereign_Gold" if is_maj else "Dark_Bronze_Recess",
                bevel=0.003,
            )

        # Outer flank architectural vertical light flutes & glazing slots for 360-degree realism!
        x_out = sx * 2.82
        for oy in (-1.65, -0.85, -0.05):
            pb.add_box((x_out, oy, 0.62), (0.06, 0.36, 0.78), "Dark_Bronze_Recess", bevel=0.004)
            pb.add_box((x_out + sx * 0.015, oy, 0.62), (0.032, 0.045, 0.68), "Amber_Light_Flute", bevel=0.004)
            for dy in (-0.11, 0.11):
                pb.add_box((x_out + sx * 0.018, oy + dy, 0.62), (0.045, 0.032, 0.74), "Brushed_Sovereign_Gold", bevel=0.003)

        # 3. Front Bullnose Sculpted Royal-Blue Kite Shield + Winged Sword & Flanking Amber Light Flutes!
        _add_kite_shield_with_winged_sword(pb, cx, y_arc_c - half_w + 0.01, 0.60)
        # Flanking glowing amber vertical light flutes wrapping smoothly around the curved bullnose shoulders!
        for d_ang_deg in (-44.0, -32.0, 32.0, 44.0):
            a = math.radians(-90.0 + d_ang_deg)
            fx = cx + (half_w + 0.008) * math.cos(a)
            fy = y_arc_c + (half_w + 0.008) * math.sin(a)
            rot_f = Matrix.Rotation(a + math.pi * 0.5, 4, "Z")
            pb.add_box((fx, fy, 0.60), (0.038, 0.038, 0.76), "Amber_Light_Flute", rot=rot_f, bevel=0.004)
            pb.add_box((fx + 0.04 * math.cos(a + 0.08), fy + 0.04 * math.sin(a + 0.08), 0.60), (0.025, 0.045, 0.80), "Brushed_Sovereign_Gold", rot=rot_f, bevel=0.003)

        # 4. Streamlined Curved-Nose Art Deco Roof Cornice & Royal-Blue Enamel Roof Deck with Double Gold Pinstripes!
        # Projecting brushed-gold & obsidian horizontal wrap-around cornice (Z = 1.05 -> 1.24)
        poly_c1 = bullnose_wing_poly(cx, y_back + 0.04, y_arc_c, half_w + 0.055, segs=18)
        pb.add_prism_xy(poly_c1, 1.05, 1.12, "Brushed_Sovereign_Gold", bevel=0.005)
        poly_c2 = bullnose_wing_poly(cx, y_back + 0.02, y_arc_c, half_w + 0.02, segs=18)
        pb.add_prism_xy(poly_c2, 1.12, 1.19, "Anodized_Obsidian_Steel", bevel=0.005)
        poly_c3 = bullnose_wing_poly(cx, y_back + 0.04, y_arc_c, half_w + 0.045, segs=18)
        pb.add_prism_xy(poly_c3, 1.18, 1.24, "Brushed_Sovereign_Gold", bevel=0.005)

        # Sloped Royal-Blue Enamel Roof Deck (`team_color`, Z = 1.23 -> 1.36)
        poly_r0 = bullnose_wing_poly(cx, y_back, y_arc_c, half_w - 0.01, segs=18)
        poly_r1 = bullnose_wing_poly(cx, y_back - 0.06, y_arc_c + 0.04, half_w - 0.14, segs=18)
        pb.add_loft_xy(poly_r0, 1.23, poly_r1, 1.36, "team_color", bevel=0.008)

        # Raised Concentric Double Brushed-Gold Art Deco Pinstripe Borders inlaid cleanly atop the curved blue roof!
        poly_g_out = bullnose_wing_poly(cx, y_back - 0.05, y_arc_c + 0.04, half_w - 0.15, segs=18)
        poly_g_in = bullnose_wing_poly(cx, y_back - 0.12, y_arc_c + 0.07, half_w - 0.21, segs=18)
        pb.add_prism_xy(poly_g_out, 1.345, 1.375, "Brushed_Sovereign_Gold", bevel=0.003)
        pb.add_prism_xy(poly_g_in, 1.355, 1.384, "team_color", bevel=0.003)
        # Inner gold center spine ridge
        poly_g_mid = bullnose_wing_poly(cx, y_back - 0.22, y_arc_c + 0.12, half_w - 0.36, segs=14)
        pb.add_prism_xy(poly_g_mid, 1.375, 1.396, "Brushed_Sovereign_Gold", bevel=0.003)
        poly_g_core = bullnose_wing_poly(cx, y_back - 0.26, y_arc_c + 0.14, half_w - 0.41, segs=14)
        pb.add_prism_xy(poly_g_core, 1.382, 1.402, "team_color", bevel=0.002)

        objs.append(pb.build_object(mats, col))
    return objs


def build_hall_doors_marquee_and_gallery(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """Build `Teaching_hall`, `portal_door_L/R`, `Entry_lamps`, `Academy_fascia_lettering`, `Command_gallery` & `Rear_learning_gallery`."""
    objs: list[bpy.types.Object] = []

    # ------------------------------------------------------------------
    # 1. `Teaching_hall` — Monumental Fluted Travertine Hall, Flanking Art Deco Pylons & Interior Briefing Room
    # ------------------------------------------------------------------
    pb_hall = PartBuilder("Teaching_hall", origin=(0.0, 1.20, 0.05))

    # Solid inner hall dark walls + warm illuminated tactical briefing room behind pocket doors!
    pb_hall.add_box((0.0, 1.50, 0.85), (4.60, 1.65, 1.60), "Interior_Dark", bevel=0.0)
    # Warm interior tactical briefing table visible when pocket doors open in `Print`!
    pb_hall.add_box((0.0, 1.25, 0.56), (1.45, 0.65, 0.08), "Brushed_Sovereign_Gold", bevel=0.006)
    pb_hall.add_box((0.0, 1.25, 0.61), (1.20, 0.44, 0.03), "Amber_Interior_Glow", bevel=0.003)
    pb_hall.add_box((0.0, 1.25, 0.30), (0.85, 0.38, 0.50), "Anodized_Obsidian_Steel", bevel=0.006)

    # Fluted Cream Travertine Front Entry Colonnade Walls flanking the recessed double doors (Y = 0.06 .. 0.42)!
    for sx in (-1.0, +1.0):
        # Inner fluted pilaster adjoining doorway (|X| in [0.68 .. 1.06])
        pb_hall.add_box((sx * 0.88, 0.24, 0.68), (0.42, 0.36, 1.26), "Weathered_Travertine", bevel=0.008)
        # Outer fluted pilaster connecting to wing shoulder (|X| in [1.14 .. 1.72])
        pb_hall.add_box((sx * 1.44, 0.24, 0.68), (0.58, 0.36, 1.26), "Weathered_Travertine", bevel=0.008)
        # Vertical Art Deco fluted stone pilasters ribs across front wall
        for fx in (0.74, 1.02, 1.22, 1.44, 1.66):
            pb_hall.add_box((sx * fx, 0.04, 0.68), (0.085, 0.08, 1.24), "Weathered_Travertine", bevel=0.006)
        # Dark recessed door jamb surround
        pb_hall.add_box((sx * 0.66, 0.16, 0.65), (0.08, 0.26, 1.20), "Anodized_Obsidian_Steel", bevel=0.005)
    # Recessed header beam over doorway
    pb_hall.add_box((0.0, 0.22, 1.24), (1.44, 0.34, 0.12), "Anodized_Obsidian_Steel", bevel=0.005)

    # Tall Stepped Art Deco Flanking Corner Pylons (|X| in [2.36 .. 2.86], Y in [0.18 .. 2.38], Z = 0.05 -> 2.86)!
    # Rising past the Command Gallery to embrace the sloped Royal-Blue Dragon Canopy!
    for sx in (-1.0, +1.0):
        # Lower heavy stone pylon base
        pb_hall.add_box((sx * 2.58, 1.28, 1.38), (0.52, 2.22, 2.66), "Weathered_Travertine", bevel=0.010)
        # Upper stepped shoulder tapering cleanly alongside roof slope
        pb_hall.add_box((sx * 2.50, 1.38, 2.68), (0.44, 1.98, 0.42), "Weathered_Travertine", bevel=0.010)
        # Projecting front stepped Art Deco corner buttress with gold-fluted vertical amber light channel!
        pb_hall.add_box((sx * 2.54, 0.26, 1.96), (0.38, 0.36, 1.72), "Weathered_Travertine", bevel=0.009)
        # Brushed-gold vertical fluted ribs & glowing amber light strips on front edge of each corner pylon!
        for dx in (-0.10, 0.0, 0.10):
            pb_hall.add_box((sx * (2.48 + dx), 0.06, 2.02), (0.042, 0.10, 1.56), "Brushed_Sovereign_Gold", bevel=0.004)
        for dx in (-0.05, 0.05):
            pb_hall.add_box((sx * (2.48 + dx), 0.075, 2.02), (0.032, 0.036, 1.44), "Amber_Light_Flute", bevel=0.004)
        # Outer flank stepped gold & amber light flutes (visible on the far right side of the concept art!)
        pb_hall.add_box((sx * 2.84, 1.28, 1.72), (0.08, 0.52, 1.58), "Dark_Bronze_Recess", bevel=0.004)
        for dy in (-0.18, 0.0, 0.18):
            pb_hall.add_box((sx * 2.86, 1.28 + dy, 1.72), (0.06, 0.042, 1.54), "Brushed_Sovereign_Gold", bevel=0.004)
        for dy in (-0.09, 0.09):
            pb_hall.add_box((sx * 2.855, 1.28 + dy, 1.72), (0.036, 0.042, 1.42), "Amber_Light_Flute", bevel=0.004)

    objs.append(pb_hall.build_object(mats, col))

    # ------------------------------------------------------------------
    # 2. `portal_door_L` & `portal_door_R` — Royal-Blue & Brushed-Gold Pocket Doors!
    # ------------------------------------------------------------------
    for dname, sx in (("portal_door_L", -1.0), ("portal_door_R", +1.0)):
        pb_d = PartBuilder(dname, origin=(sx * 0.31, 0.16, 0.05))
        # Royal-blue enameled (`team_color`) heavy door leaf framed in brushed gold!
        pb_d.add_box((sx * 0.31, 0.16, 0.62), (0.61, 0.065, 1.14), "Brushed_Sovereign_Gold", bevel=0.006)
        pb_d.add_box((sx * 0.31, 0.155, 0.62), (0.53, 0.075, 1.04), "team_color", bevel=0.005)
        # Vertical gold center handle bar & kickplate
        pb_d.add_box((sx * 0.075, 0.11, 0.62), (0.028, 0.035, 0.34), "Brushed_Sovereign_Gold", bevel=0.004)
        pb_d.add_box((sx * 0.31, 0.14, 0.10), (0.58, 0.035, 0.08), "Brushed_Sovereign_Gold", bevel=0.003)
        objs.append(pb_d.build_object(mats, col))

    # ------------------------------------------------------------------
    # 3. `Entry_lamps` — Recessed Glowing Warm Amber Entry Light Flutes (pulses gently in Idle!)
    # ------------------------------------------------------------------
    pb_lp = PartBuilder("Entry_lamps", origin=(0.0, 0.06, 0.68))
    for sx in (-1.0, +1.0):
        for lx, lh in ((0.88, 1.08), (1.12, 0.96), (1.56, 1.04)):
            pb_lp.add_box((sx * lx, 0.06, 0.66), (0.075, 0.05, lh + 0.06), "Dark_Bronze_Recess", bevel=0.003)
            pb_lp.add_box((sx * lx, 0.045, 0.66), (0.038, 0.036, lh), "Amber_Light_Flute", bevel=0.005)
            pb_lp.add_box((sx * lx, 0.04, 0.66 + lh * 0.5 + 0.03), (0.078, 0.06, 0.03), "Brushed_Sovereign_Gold", bevel=0.003)
    objs.append(pb_lp.build_object(mats, col))

    # ------------------------------------------------------------------
    # 4. `Academy_fascia_lettering` — Rounded Art Deco Marquee Canopy + Crisp 3D Gold "ACADEMY" Letters!
    # ------------------------------------------------------------------
    pb_mq = PartBuilder("Academy_fascia_lettering", origin=(0.0, -0.10, 1.44))
    # Streamlined rounded-corner dark anodized obsidian marquee housing (X in [-1.38..+1.38], Y in [-0.36..+0.18])
    poly_mq_out = rounded_rect_poly(0.0, -0.09, 1.40, 0.27, 0.16, segs=6)
    poly_mq_gold = rounded_rect_poly(0.0, -0.09, 1.44, 0.295, 0.18, segs=6)
    pb_mq.add_prism_xy(poly_mq_gold, 1.28, 1.335, "Brushed_Sovereign_Gold", bevel=0.005)
    pb_mq.add_prism_xy(poly_mq_out, 1.33, 1.54, "Anodized_Obsidian_Steel", bevel=0.006)
    pb_mq.add_prism_xy(poly_mq_gold, 1.535, 1.59, "Brushed_Sovereign_Gold", bevel=0.005)
    # Recessed under-marquee warm soffit downlight strip
    pb_mq.add_box((0.0, -0.12, 1.275), (1.96, 0.12, 0.02), "Amber_Interior_Glow", bevel=0.002)

    marquee_obj = pb_mq.build_object(mats, col)

    # Generate razor-sharp 3D extruded "A C A D E M Y" lettering using Blender's native text-to-mesh and join into `Academy_fascia_lettering`!
    bpy.ops.object.text_add(location=(0.0, -0.365, 1.385), rotation=(math.pi * 0.5, 0.0, 0.0))
    txt_obj = bpy.context.active_object
    txt_obj.data.body = "A C A D E M Y"
    txt_obj.data.align_x = "CENTER"
    txt_obj.data.align_y = "BOTTOM"
    txt_obj.data.size = 0.155
    txt_obj.data.space_character = 1.18
    txt_obj.data.extrude = 0.016
    txt_obj.data.bevel_depth = 0.003
    txt_obj.data.bevel_resolution = 2
    txt_obj.data.resolution_u = 4
    bpy.ops.object.convert(target="MESH")
    txt_obj = bpy.context.active_object
    txt_obj.data.materials.clear()
    txt_obj.data.materials.append(mats["Luminous_Gold_Letters"])
    # Move into chapterhouse col and join seamlessly into `Academy_fascia_lettering`!
    for c in list(txt_obj.users_collection):
        c.objects.unlink(txt_obj)
    col.objects.link(txt_obj)
    bpy.ops.object.select_all(action="DESELECT")
    marquee_obj.select_set(True)
    txt_obj.select_set(True)
    bpy.context.view_layer.objects.active = marquee_obj
    bpy.ops.object.join()
    objs.append(marquee_obj)

    # ------------------------------------------------------------------
    # 5. `Command_gallery` — Sweeping Cantilevered Panoramic Glass Command Gallery + Warm 3D Interior!
    # ------------------------------------------------------------------
    pb_gal = PartBuilder("Command_gallery", origin=(0.0, 0.65, 2.04))
    # Chamfered panoramic gallery floorplate & lower bronze/gold cantilever sill (Z = 1.56 -> 1.72)
    gal_pts = [
        (-2.08, -0.22),
        (2.08, -0.22),
        (2.38, 0.08),
        (2.38, 1.85),
        (-2.38, 1.85),
        (-2.38, 0.08),
    ]
    gal_pts_in = [
        (-1.98, -0.10),
        (1.98, -0.10),
        (2.26, 0.16),
        (2.26, 1.74),
        (-2.26, 1.74),
        (-2.26, 0.16),
    ]
    pb_gal.add_prism_xy(gal_pts, 1.56, 1.66, "Anodized_Obsidian_Steel", bevel=0.008)
    pb_gal.add_prism_xy(gal_pts, 1.655, 1.715, "Brushed_Sovereign_Gold", bevel=0.005)
    # Upper overhanging brow cornice capping the panoramic glass (Z = 2.34 -> 2.54)
    pb_gal.add_prism_xy(gal_pts, 2.33, 2.39, "Brushed_Sovereign_Gold", bevel=0.005)
    pb_gal.add_prism_xy(gal_pts, 2.39, 2.54, "Anodized_Obsidian_Steel", bevel=0.008)
    pb_gal.add_prism_xy(gal_pts, 2.52, 2.56, "Brushed_Sovereign_Gold", bevel=0.004)

    # Authentic Warm Golden-Lit 3D Interior Command Room visible right through the glass!
    # Dark interior floor & rear gallery wall
    pb_gal.add_prism_xy(gal_pts_in, 1.68, 1.74, "Dark_Bronze_Recess", bevel=0.0)
    pb_gal.add_box((0.0, 1.68, 2.04), (4.42, 0.14, 0.62), "Interior_Dark", bevel=0.0)
    # 3 Glowing Circular Golden Ceiling Light Halos (clearly visible inside the glass in the concept art!!)
    for hx in (-1.28, 0.0, 1.28):
        pb_gal.add_ring_xy((hx, 0.62), 0.30, 0.36, 2.27, 2.30, 28, "Amber_Interior_Glow", bevel=0.002)
        pb_gal.add_ring_xy((hx, 0.62), 0.12, 0.16, 2.28, 2.30, 20, "Amber_Interior_Glow", bevel=0.002)
    # Continuous warm cove light strip along rear gallery ceiling & subtle floor edge glow
    pb_gal.add_box((0.0, 1.48, 2.27), (4.10, 0.08, 0.04), "Amber_Interior_Glow", bevel=0.002)
    pb_gal.add_box((0.0, 0.18, 2.28), (3.85, 0.05, 0.03), "Amber_Interior_Glow", bevel=0.002)
    # Neat rows of warm-lit command/lecture desks & observation railing inside!
    for dy in (0.28, 0.78, 1.24):
        pb_gal.add_box((0.0, dy, 1.88), (3.70, 0.14, 0.04), "Brushed_Sovereign_Gold", bevel=0.003)
        for dx in (-1.55, -0.78, 0.0, 0.78, 1.55):
            pb_gal.add_box((dx, dy, 1.79), (0.12, 0.12, 0.16), "Dark_Bronze_Recess", bevel=0.003)
    # Interior structural columns behind glass
    for cx_i in (-1.65, -0.82, 0.0, 0.82, 1.65):
        pb_gal.add_box((cx_i, 0.55, 2.04), (0.08, 0.08, 0.60), "Dark_Bronze_Recess", bevel=0.003)

    # Outer Panoramic Tinted Glass Facade + Crisp Dark-Bronze Vertical Mullions!
    # Front straight glass span (X in [-2.05 .. +2.05], Y = -0.20)
    pb_gal.add_box((0.0, -0.20, 2.025), (4.10, 0.018, 0.62), "Gallery_Tinted_Glass", bevel=0.0)
    # Horizontal upper transom bar
    pb_gal.add_box((0.0, -0.21, 2.18), (4.14, 0.04, 0.028), "Dark_Bronze_Recess", bevel=0.003)
    # 13 crisp vertical mullions across front panoramic window band
    for mi in range(13):
        mx = -2.05 + mi * (4.10 / 12.0)
        is_maj = (mi % 3 == 0)
        pb_gal.add_box(
            (mx, -0.215, 2.025),
            (0.058 if is_maj else 0.032, 0.062 if is_maj else 0.042, 0.64),
            "Brushed_Sovereign_Gold" if is_maj else "Dark_Bronze_Recess",
            bevel=0.003,
        )
    # 45-degree chamfered corner panoramic glass panels & side glazing!
    for sx in (-1.0, +1.0):
        # Diagonal corner pane connecting (±2.08, -0.22) to (±2.38, +0.08)
        rot_45 = Matrix.Rotation(sx * math.radians(45.0), 4, "Z")
        pb_gal.add_box((sx * 2.22, -0.07, 2.025), (0.42, 0.018, 0.62), "Gallery_Tinted_Glass", rot=rot_45, bevel=0.0)
        pb_gal.add_box((sx * 2.23, -0.07, 2.18), (0.44, 0.04, 0.028), "Dark_Bronze_Recess", rot=rot_45, bevel=0.003)
        pb_gal.add_box((sx * 2.36, 0.08, 2.025), (0.06, 0.06, 0.64), "Brushed_Sovereign_Gold", bevel=0.004)
        # Side short glazed return pane
        pb_gal.add_box((sx * 2.36, 0.35, 2.025), (0.018, 0.54, 0.62), "Gallery_Tinted_Glass", bevel=0.0)

    objs.append(pb_gal.build_object(mats, col))

    # ------------------------------------------------------------------
    # 6. `Rear_learning_gallery` — Complete Finished 360-Degree Rear Colonnade (strictly <= Y = 2.86!)
    # ------------------------------------------------------------------
    pb_rear = PartBuilder("Rear_learning_gallery", origin=(0.0, 2.50, 0.05))
    pb_rear.add_box((0.0, 2.46, 1.38), (5.16, 0.54, 2.66), "Weathered_Travertine", bevel=0.010)
    for rz, rh in ((0.68, 0.96), (1.96, 0.72)):
        pb_rear.add_box((0.0, 2.66, rz), (3.80, 0.10, rh), "Interior_Dark", bevel=0.0)
        pb_rear.add_box((0.0, 2.68, rz + rh * 0.32), (3.60, 0.04, 0.05), "Amber_Interior_Glow", bevel=0.002)
        pb_rear.add_box((0.0, 2.73, rz), (3.80, 0.018, rh), "Gallery_Tinted_Glass", bevel=0.0)
        for mi in range(9):
            mx = -1.85 + mi * (3.70 / 8.0)
            pb_rear.add_box((mx, 2.74, rz), (0.055 if mi % 2 == 0 else 0.032, 0.05, rh + 0.04), "Brushed_Sovereign_Gold" if mi % 2 == 0 else "Dark_Bronze_Recess", bevel=0.003)
    for sx in (-1.0, +1.0):
        pb_rear.add_box((sx * 2.24, 2.72, 1.38), (0.28, 0.08, 2.28), "Dark_Bronze_Recess", bevel=0.004)
        for dx in (-0.08, 0.08):
            pb_rear.add_box((sx * (2.24 + dx), 2.75, 1.38), (0.036, 0.036, 2.12), "Amber_Light_Flute", bevel=0.004)
        pb_rear.add_box((sx * 2.24, 2.755, 1.38), (0.038, 0.05, 2.22), "Brushed_Sovereign_Gold", bevel=0.004)
    pb_rear.add_box((0.0, 2.72, 2.54), (5.20, 0.14, 0.30), "team_color", bevel=0.006)
    pb_rear.add_box((0.0, 2.74, 2.72), (5.26, 0.18, 0.08), "Brushed_Sovereign_Gold", bevel=0.005)
    pb_rear.add_box((0.0, 2.73, 2.82), (5.30, 0.24, 0.12), "Weathered_Travertine", bevel=0.008)

    objs.append(pb_rear.build_object(mats, col))
    return objs
