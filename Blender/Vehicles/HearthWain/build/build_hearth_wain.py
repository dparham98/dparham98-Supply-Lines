"""Build the Arthurian Art Deco Sci-Fi Wyrm-Chariot (Hearth-Wain) levitating 6-unit transport platform
and export assets/models/units/hearth_wain.glb.

Design language — "Arthurian Art Deco Sci-Fi":
  - Streamline Moderne twin-prow anti-grav catamaran hull (ivory ceramic, dark slate, brushed gold, cyan levitation).
  - Explicit sculptural Art Deco Dragon Prow Mast (forward-raked faceted geometric dragon head, swept horns,
    stepped Chrysler-sunburst crown crest, roaring maw glow — regal air-cruiser figurehead, NOT a Viking longship).
  - Solid monolithic chamfered armored walls with horizontal Art Deco speed-flutes and brass parapet coping.
  - Bold 5-tier stepped Art Deco Dragon Wings flanking both solid walls, with brushed-gold geometric pinion ribs
    framing luminous illuminated `team_color_glow` wing membranes!
  - Spacious 6-unit open firing deck (`Slot_1`..`Slot_6`) + articulated solid rear boarding gate + Art Deco Hearth Spire.

Orientation:
  Blender +Y = Forward (exports to Godot -Z)
  Blender +X = Right   (exports to Godot +X)
  Blender +Z = Up      (exports to Godot +Y)

Usage:
  blender -b --factory-startup --python-exit-code 1 -P Blender/Vehicles/HearthWain/build/build_hearth_wain.py
"""
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Vector

ROOT_DIR = Path(__file__).resolve().parents[4]
BLEND_OUT = Path(__file__).resolve().parents[1] / "HearthWain.blend"
GLB_OUT = ROOT_DIR / "assets" / "models" / "units" / "hearth_wain.glb"


def make_mat(name, color, rough=0.35, metal=0.0, emit=None, emit_str=0.0, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if "Coat Weight" in bsdf.inputs and coat > 0.0:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.08
    if emit is not None and emit_str > 0.0:
        bsdf.inputs["Emission Color"].default_value = (*emit, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_str
    m.diffuse_color = (*color, 1.0)
    return m


def build_materials():
    return {
        "ivory":       make_mat("hw_ivory",          (0.89, 0.88, 0.83), rough=0.22, metal=0.08, coat=0.55),
        "pearl":       make_mat("hw_pearl_armor",    (0.94, 0.95, 0.97), rough=0.15, metal=0.22, coat=0.82),
        "slate":       make_mat("hw_slate",          (0.10, 0.12, 0.16), rough=0.32, metal=0.74),
        "obsidian":    make_mat("hw_obsidian_trim",  (0.06, 0.08, 0.11), rough=0.22, metal=0.65, coat=0.5),
        "deck":        make_mat("hw_deck",           (0.20, 0.23, 0.28), rough=0.52, metal=0.38),
        "glass":       make_mat("hw_glass",          (0.02, 0.15, 0.22), rough=0.05, metal=0.35, coat=0.80),
        "team":        make_mat("team_color",        (0.08, 0.34, 0.82), rough=0.18, metal=0.30, coat=0.75),
        "team_shadow": make_mat("team_color_shadow", (0.04, 0.18, 0.48), rough=0.24, metal=0.28, coat=0.55),
        "team_glow":   make_mat("team_color_glow",   (0.05, 0.26, 0.92), rough=0.12, metal=0.10,
                                emit=(0.06, 0.34, 1.00), emit_str=1.65, coat=0.85),
        "gold":        make_mat("brass",             (0.92, 0.72, 0.23), rough=0.16, metal=0.95, coat=0.38),
        "gold_dark":   make_mat("brass_burnished",   (0.66, 0.48, 0.16), rough=0.28, metal=0.88),
        "cyan":        make_mat("hw_grav_cyan",      (0.18, 0.90, 1.00), rough=0.10, metal=0.0,
                                emit=(0.15, 0.88, 1.00), emit_str=4.8),
        "amber":       make_mat("hw_hearth_amber",   (1.00, 0.66, 0.18), rough=0.14, metal=0.0,
                                emit=(1.00, 0.62, 0.16), emit_str=4.5),
    }


def link_to(obj, col, parent=None):
    col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def finalize_mesh(obj, col, parent=None, sharp=True):
    for p in obj.data.polygons:
        p.use_smooth = True
    if sharp:
        es = obj.modifiers.new("SharpArch", "EDGE_SPLIT")
        es.split_angle = math.radians(34.0)
    return link_to(obj, col, parent)


def add_box(col, parent, name, loc, size, mat, rot=(0, 0, 0), bevel=0.018):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(bevel, min(size) * 0.35),
                        segments=2, affect="EDGES", clamp_overlap=True)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    return finalize_mesh(obj, col, parent)


def add_cyl(col, parent, name, loc, r1, r2, h, segs, mat, rot=(0, 0, 0), bevel=0.0, sharp=True):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=h)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    return finalize_mesh(obj, col, parent, sharp=sharp)


def add_torus(col, parent, name, loc, major_r, minor_r, maj_seg, min_seg, mat, rot=(0, 0, 0)):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    rings = []
    for i in range(maj_seg):
        ang = 2.0 * math.pi * i / maj_seg
        ca, sa = math.cos(ang), math.sin(ang)
        ring = []
        for j in range(min_seg):
            phi = 2.0 * math.pi * j / min_seg
            rr = major_r + minor_r * math.cos(phi)
            ring.append(bm.verts.new((rr * ca, rr * sa, minor_r * math.sin(phi))))
        rings.append(ring)
    for i in range(maj_seg):
        r0, r1 = rings[i], rings[(i + 1) % maj_seg]
        for j in range(min_seg):
            jn = (j + 1) % min_seg
            bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    return finalize_mesh(obj, col, parent, sharp=False)


def add_poly(col, parent, name, pts_2d, depth, mat, loc=(0, 0, 0), rot=(0, 0, 0), axis="Y", bevel=0.014):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    if axis == "Z":
        v0 = [bm.verts.new((x, y, -depth * 0.5)) for x, y in pts_2d]
        v1 = [bm.verts.new((x, y,  depth * 0.5)) for x, y in pts_2d]
    elif axis == "Y":
        v0 = [bm.verts.new((x, -depth * 0.5, z)) for x, z in pts_2d]
        v1 = [bm.verts.new((x,  depth * 0.5, z)) for x, z in pts_2d]
    else:
        v0 = [bm.verts.new((-depth * 0.5, y, z)) for y, z in pts_2d]
        v1 = [bm.verts.new(( depth * 0.5, y, z)) for y, z in pts_2d]
    bm.faces.new(v0[::-1])
    bm.faces.new(v1)
    n = len(pts_2d)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((v0[i], v0[j], v1[j], v1[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    return finalize_mesh(obj, col, parent)


def build_art_deco_dragon_mast(col, hull, deck_z, M):
    """
    Explicit Arthurian Art Deco Sci-Fi Dragon Prow Mast (front +Y):
    NOT a wooden Viking longship neck — a streamlined, stepped Chrysler-Deco armored
    monolith rising from the prow nose, crowned by a chiseled geometric royal dragon head
    (faceted gold & pearl-ivory snout, roaring maw glow, fierce team-glow eyes, swept-back
    Art Deco horns, and a stepped sunburst crown crest).
    """
    mast = bpy.data.objects.new("dragon_mast", None)
    mast.location = (0.0, 2.38, deck_z)
    link_to(mast, col, hull)

    # 1. Stepped Art Deco Pedestal / Fluted Prow Monolith (forward-raked architectural tower)
    # Central dark-obsidian stepped core flanked by terraced ivory & gold speed-ribs
    ped_profile = [
        (-0.18, -0.35), (0.58, -0.28), (0.82, 0.30), (0.68, 1.08),
        (0.28, 1.24), (-0.18, 0.92),
    ]
    add_poly(col, mast, "Mast_Core", ped_profile, 0.56, M["obsidian"], loc=(0.0, 0.0, 0.0), axis="X", bevel=0.018)

    # Stepped Art Deco pearl-ivory shoulder fins embracing the mast core
    for tier, (w, y_off, z_top, mat_t) in enumerate([
        (0.76, -0.04, 0.72, M["ivory"]),
        (0.64,  0.10, 0.96, M["pearl"]),
        (0.46,  0.24, 1.18, M["gold"]),
    ]):
        pts = [(-0.14, -0.20), (0.48 + tier * 0.08, -0.10), (0.54 + tier * 0.06, z_top), (0.14, z_top + 0.08), (-0.14, z_top - 0.14)]
        add_poly(col, mast, f"Mast_Tier_{tier}", pts, w, mat_t, loc=(0.0, y_off, 0.0), axis="X", bevel=0.012)

    # 3 Stepped Art Deco horizontal gold gorget/collar chevrons on the front chest of the mast
    for ci in range(3):
        cz = 0.22 + ci * 0.24
        cy = 0.62 + ci * 0.04
        cw = 0.86 - ci * 0.14
        add_box(col, mast, f"Mast_Collar_{ci}", (0.0, cy, cz), (cw, 0.14, 0.08), M["gold"], rot=(math.radians(-16), 0, 0), bevel=0.012)
        add_box(col, mast, f"Mast_CollarGlow_{ci}", (0.0, cy + 0.06, cz - 0.06), (cw * 0.78, 0.04, 0.045), M["team_glow"], rot=(math.radians(-16), 0, 0), bevel=0.005)

    # 2. Explicit Chiseled Geometric Art Deco Dragon Head (hood-ornament majesty, facing +Y!)
    head_y = 0.54
    head_z = 1.24

    # Upper cranial ridge & sculpted faceted snout tapering sharply forward to +Y
    # Stepped Art Deco armored neck-fairing seamlessly linking the mast pedestal into the dragon skull
    neck_fair = [(-0.24, -0.34), (0.36, -0.22), (0.44, 0.14), (-0.18, 0.36), (-0.34, 0.08)]
    add_poly(col, mast, "Dragon_NeckFairing", neck_fair, 0.40, M["ivory"], loc=(0.0, head_y - 0.08, head_z), axis="X", bevel=0.014)
    add_poly(col, mast, "Dragon_NeckRib", [(-0.26, -0.30), (0.38, -0.18), (0.42, 0.10), (-0.20, 0.32)],
             0.46, M["gold"], loc=(0.0, head_y - 0.10, head_z), axis="X", bevel=0.01)

    snout_profile = [
        (-0.28,  0.04), ( 0.02, -0.02), ( 0.82,  0.02), ( 1.06,  0.12),
        ( 0.96,  0.28), ( 0.56,  0.34), ( 0.18,  0.46), (-0.24,  0.40),
    ]
    add_poly(col, mast, "Dragon_UpperHead", snout_profile, 0.42, M["gold"], loc=(0.0, head_y, head_z), axis="X", bevel=0.016)
    # Pearl-ivory cheek armor inlays on both sides of the snout (Arthurian white-and-gold barding!)
    cheek_profile = [
        (-0.12, 0.04), (0.74, 0.06), (0.86, 0.18), (0.48, 0.28), (0.08, 0.34), (-0.16, 0.26),
    ]
    for side in (-1, 1):
        add_poly(col, mast, f"Dragon_Cheek_{side}", cheek_profile, 0.07, M["pearl"],
                 loc=(side * 0.225, head_y + 0.02, head_z), axis="X", bevel=0.01)

    # Faceted Art Deco nose-horn & central gilded dorsal snout-blade
    nose_horn = [(0.66, 0.22), (0.98, 0.22), (1.16, 0.44), (0.86, 0.42)]
    add_poly(col, mast, "Dragon_NoseHorn", nose_horn, 0.09, M["gold"], loc=(0.0, head_y, head_z), axis="X", bevel=0.008)

    # Parted roaring lower jaw + illuminated team-color breath-core inside the maw!
    jaw_profile = [
        (-0.18, -0.06), (0.58, -0.26), (0.80, -0.18), (0.74, -0.08), (0.08, 0.02),
    ]
    add_poly(col, mast, "Dragon_LowerJaw", jaw_profile, 0.32, M["gold_dark"], loc=(0.0, head_y, head_z), axis="X", bevel=0.012)
    add_box(col, mast, "Dragon_MawGlow", (0.0, head_y + 0.38, head_z - 0.04), (0.24, 0.46, 0.11),
            M["team_glow"], rot=(math.radians(-12), 0, 0), bevel=0.01)

    # Fierce recessed glowing dragon eyes + swept Art Deco brow-plates + sweeping golden horns!
    for side in (-1, 1):
        # Luminous angular team-glow dragon eye
        add_box(col, mast, f"Dragon_Eye_{side}", (side * 0.245, head_y + 0.28, head_z + 0.24),
                (0.06, 0.22, 0.085), M["team_glow"], rot=(math.radians(-14), 0, side * math.radians(10)), bevel=0.008)
        # Fierce swept-back Art Deco gold brow-fin
        add_box(col, mast, f"Dragon_Brow_{side}", (side * 0.25, head_y + 0.22, head_z + 0.34),
                (0.08, 0.42, 0.075), M["gold"], rot=(math.radians(16), side * math.radians(12), side * math.radians(8)), bevel=0.008)
        # Swept-back dramatic twin Art Deco Dragon Horns (aerodynamic, geometric, regal!)
        horn_profile = [
            ( 0.04, 0.34), (-0.36, 0.54), (-0.92, 0.78), (-1.04, 0.72),
            (-0.48, 0.38), (-0.08, 0.22),
        ]
        add_poly(col, mast, f"Dragon_Horn_{side}", horn_profile, 0.095, M["gold"],
                 loc=(side * 0.19, head_y, head_z), rot=(0.0, side * math.radians(16), side * math.radians(-10)),
                 axis="X", bevel=0.01)
        # Secondary lower Art Deco cheekbone whisker-fin sweeping back
        fin_profile = [(0.12, 0.06), (-0.42, 0.18), (-0.64, 0.08), (-0.10, -0.06)]
        add_poly(col, mast, f"Dragon_CheekFin_{side}", fin_profile, 0.06, M["gold"],
                 loc=(side * 0.24, head_y, head_z), rot=(0.0, side * math.radians(10), side * math.radians(-14)),
                 axis="X", bevel=0.008)

    # Central stepped Art Deco Royal Sunburst Crown Crest rising cleanly behind the brow
    for ri, (ang_deg, length) in enumerate([(22, 0.68), (38, 0.56), (54, 0.44)]):
        add_box(col, mast, f"Dragon_CrownRay_{ri}",
                (0.0, head_y - 0.14 - ri * 0.12, head_z + 0.44 + ri * 0.04),
                (0.07, length, 0.11), M["gold"], rot=(math.radians(ang_deg), 0, 0), bevel=0.01)
        add_box(col, mast, f"Dragon_CrownGlow_{ri}",
                (0.0, head_y - 0.12 - ri * 0.12, head_z + 0.36 + ri * 0.02),
                (0.045, length * 0.72, 0.055), M["team_glow"], rot=(math.radians(ang_deg), 0, 0), bevel=0.006)


def build_art_deco_flank_wing(col, hull, side, deck_z, M):
    """
    Solid monolithic armored flank wall + sculpted 5-tier illuminated Art Deco Dragon Wing
    cascading rearward from a golden shoulder medallion past the stern!
    """
    wx = side * 1.54

    # 1. SOLID Monolithic Chamfered Armored Flank Wall (continuous bow-to-stern, waist-high 0.88 m)
    wall_profile = [
        ( 2.26, 0.00), ( 2.38, 0.68), ( 2.04, 0.90),
        (-2.14, 0.84), (-2.26, 0.54), (-2.18, 0.00),
    ]
    add_poly(col, hull, f"SolidWall_{side}", wall_profile, 0.18, M["ivory"],
             loc=(wx, 0.0, deck_z), axis="X", bevel=0.022)
    # Dark obsidian recessed lower belt molding + bright brushed-gold Art Deco top parapet coping
    add_box(col, hull, f"WallBaseBelt_{side}", (wx + side * 0.04, 0.04, deck_z + 0.14), (0.14, 4.38, 0.24), M["obsidian"], bevel=0.014)
    add_box(col, hull, f"WallCoping_{side}",   (wx - side * 0.01, -0.04, deck_z + 0.89), (0.21, 4.22, 0.09), M["gold"], bevel=0.014)
    # Continuous horizontal Art Deco speed-flutes along the solid outer wall face
    for fi, fz in enumerate((0.32, 0.50, 0.68)):
        add_box(col, hull, f"WallFlute_{side}_{fi}", (wx + side * 0.095, 0.10, deck_z + fz),
                (0.035, 4.18 - fi * 0.24, 0.045), M["gold"], bevel=0.006)
    # Inner dark-slate firing parapet liner
    add_box(col, hull, f"WallInner_{side}", (wx - side * 0.085, 0.02, deck_z + 0.44), (0.04, 4.24, 0.74), M["slate"], bevel=0.008)

    # 2. Art Deco Wing Shoulder Medallion (faceted gold sunburst knuckle near front of flank wall)
    sh_y = 1.62
    sh_z = deck_z + 0.64
    add_cyl(col, hull, f"WingShoulder_{side}", (wx + side * 0.14, sh_y, sh_z),
            0.34, 0.24, 0.12, 8, M["gold"], rot=(0, math.radians(90), 0), bevel=0.015)
    add_cyl(col, hull, f"WingShoulderCore_{side}", (wx + side * 0.19, sh_y, sh_z),
            0.18, 0.16, 0.07, 8, M["team_glow"], rot=(0, math.radians(90), 0), bevel=0.008)

    # 3. Bold 5-Tier Cascading Illuminated Art Deco Dragon Wing!
    # Sweeping backward from the shoulder across the entire solid wall and flaring outward/rearward past the stern!
    # Each tier = a stepped geometric brushed-gold Art Deco pinion blade + a glowing `team_color_glow` wing membrane!
    wing_tiers = [
        # (y_start, y_tip, z_start, z_tip, flare_out, blade_h)
        (1.66, -2.85, 0.74, 1.18, 0.52, 0.19),  # Tier 1: heroic upper leading pinion soaring past stern!
        (1.48, -2.58, 0.58, 0.90, 0.44, 0.18),  # Tier 2: upper-mid illuminated wing blade
        (1.30, -2.26, 0.44, 0.64, 0.36, 0.17),  # Tier 3: central Deco pinion
        (1.12, -1.88, 0.30, 0.40, 0.28, 0.15),  # Tier 4: lower-mid speed feather
        (0.92, -1.42, 0.18, 0.18, 0.20, 0.13),  # Tier 5: lower terraced chevron feather
    ]
    for ti, (y0, y1, z0, z1, flare, bh) in enumerate(wing_tiers):
        # Build a clean swept 3D prism directly in bmesh so it flares smoothly outward along -Y
        # with razor-sharp Art Deco stepped tips!
        x_base = wx + side * 0.11
        x_tip = wx + side * (0.14 + flare)
        x_mid = wx + side * (0.12 + flare * 0.45)
        y_mid = y0 * 0.45 + y1 * 0.55
        z_mid = z0 * 0.45 + z1 * 0.55

        # A. Brushed-gold Art Deco upper structural pinion rib (crisp geometric blade spine)
        rib_mesh = bpy.data.meshes.new(f"DecoWingRib_{side}_{ti}")
        bm = bmesh.new()
        thick = 0.048
        pts_in = [
            Vector((x_base, y0, deck_z + z0)),
            Vector((x_mid,  y_mid, deck_z + z_mid + 0.04)),
            Vector((x_tip,  y1, deck_z + z1)),
            Vector((x_tip - side * 0.04, y1 + 0.24, deck_z + z1 - bh * 0.52)),
            Vector((x_mid - side * 0.02, y_mid, deck_z + z_mid - bh * 0.35)),
            Vector((x_base, y0 - 0.14, deck_z + z0 - bh * 0.45)),
        ]
        v_in = [bm.verts.new(p) for p in pts_in]
        v_out = [bm.verts.new(p + Vector((side * thick, 0.0, 0.0))) for p in pts_in]
        bm.faces.new(v_in[::-1] if side > 0 else v_in)
        bm.faces.new(v_out if side > 0 else v_out[::-1])
        n = len(pts_in)
        for k in range(n):
            kn = (k + 1) % n
            bm.faces.new((v_in[k], v_in[kn], v_out[kn], v_out[k]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.008, segments=1, affect="EDGES", clamp_overlap=True)
        bm.to_mesh(rib_mesh)
        bm.free()
        rib_obj = bpy.data.objects.new(f"DecoWingRib_{side}_{ti}", rib_mesh)
        rib_obj.data.materials.append(M["gold"])
        finalize_mesh(rib_obj, col, hull)

        # B. Illuminated `team_color_glow` Art Deco wing membrane nestled cleanly beneath/inside each gold rib!
        mem_mesh = bpy.data.meshes.new(f"DecoWingGlow_{side}_{ti}")
        bm = bmesh.new()
        mthick = 0.028
        mpts = [
            Vector((x_base + side * 0.01, y0 - 0.12, deck_z + z0 - bh * 0.38)),
            Vector((x_mid + side * 0.01,  y_mid, deck_z + z_mid - bh * 0.28)),
            Vector((x_tip - side * 0.02,  y1 + 0.18, deck_z + z1 - bh * 0.42)),
            Vector((x_tip - side * 0.06,  y1 + 0.46, deck_z + z1 - bh * 1.12)),
            Vector((x_mid - side * 0.02,  y_mid + 0.08, deck_z + z_mid - bh * 1.02)),
            Vector((x_base + side * 0.01, y0 - 0.24, deck_z + z0 - bh * 0.92)),
        ]
        v0 = [bm.verts.new(p) for p in mpts]
        v1 = [bm.verts.new(p + Vector((side * mthick, 0.0, 0.0))) for p in mpts]
        bm.faces.new(v0[::-1] if side > 0 else v0)
        bm.faces.new(v1 if side > 0 else v1[::-1])
        n = len(mpts)
        for k in range(n):
            kn = (k + 1) % n
            bm.faces.new((v0[k], v0[kn], v1[kn], v1[k]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mem_mesh)
        bm.free()
        mem_obj = bpy.data.objects.new(f"DecoWingGlow_{side}_{ti}", mem_mesh)
        mem_obj.data.materials.append(M["team_glow"])
        finalize_mesh(mem_obj, col, hull)


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    col = bpy.data.collections.new("HearthWain")
    scene.collection.children.link(col)
    M = build_materials()

    root = bpy.data.objects.new("chariot_root", None)
    link_to(root, col)

    # Floating main hull assembly at Z = 0.66 m hover clearance
    hz = 0.66
    hull = bpy.data.objects.new("hull", None)
    hull.location = (0.0, 0.0, hz)
    link_to(hull, col, root)

    # 1. Twin Streamline Moderne Anti-Grav Catamaran Pontoons (+Y = Forward)
    pontoon_profile = [
        (3.02, 0.14), (2.42, 0.52), (-2.18, 0.58), (-2.50, 0.44),
        (-2.38, 0.06), (2.52, 0.00),
    ]
    for side in (-1, 1):
        px = side * 1.56
        add_poly(col, hull, f"Pontoon_{side}", pontoon_profile, 0.60, M["ivory"], loc=(px, 0.0, 0.04), axis="X", bevel=0.04)
        add_box(col, hull, f"PontoonTeam_{side}", (px + side * 0.295, 0.14, 0.34), (0.055, 4.65, 0.13), M["team"], bevel=0.01)
        add_box(col, hull, f"PontoonGold_{side}", (px + side * 0.305, 0.14, 0.47), (0.075, 4.82, 0.065), M["gold"], bevel=0.01)
        # Streamline Deco prow spear-cap + glowing cyan headlight slit
        add_box(col, hull, f"ProwFin_{side}",  (px, 2.86, 0.42), (0.11, 0.72, 0.28), M["gold"], rot=(math.radians(-22), 0, 0), bevel=0.018)
        add_box(col, hull, f"ProwLamp_{side}", (px, 2.90, 0.22), (0.34, 0.08, 0.08), M["cyan"], bevel=0.01)
        # Full-length underside glowing cyan anti-grav emitter runner
        add_box(col, hull, f"GravStrip_{side}", (px, 0.18, 0.02), (0.26, 4.65, 0.06), M["cyan"], bevel=0.01)
        # Art Deco stepped brass cooling louvers at rear of pontoons
        for li in range(4):
            add_box(col, hull, f"Louver_{side}_{li}", (px + side * 0.31, -1.62 - li * 0.18, 0.26),
                    (0.05, 0.10, 0.24), M["gold"], rot=(0, 0, side * math.radians(10)), bevel=0.006)
        # Rear vectored plasma-cyan thruster ring
        add_cyl(col, hull, f"RearJet_{side}",  (px, -2.54, 0.34), 0.30, 0.24, 0.30, 16, M["obsidian"], rot=(math.radians(90), 0, 0), bevel=0.02)
        add_torus(col, hull, f"RearGlow_{side}", (px, -2.69, 0.34), 0.20, 0.042, 20, 8, M["cyan"], rot=(math.radians(90), 0, 0))
        # Deployable stabilizer anchors under pontoons
        for tag, ay in (("F", 1.55), ("R", -1.45)):
            anc = bpy.data.objects.new(f"anchor_{tag}_{'L' if side < 0 else 'R'}", None)
            anc.location = (px, ay, 0.04)
            link_to(anc, col, hull)
            add_box(col, anc, f"AnchorFin_{tag}_{side}", (0.0, 0.0, -0.14), (0.24, 0.36, 0.28), M["slate"], bevel=0.02)
            add_box(col, anc, f"AnchorPad_{tag}_{side}", (0.0, 0.0, -0.28), (0.30, 0.42, 0.06), M["gold"], bevel=0.01)

    # 2. Spacious 6-Unit Open Armored Battle Deck (`Slot_1`..`Slot_6`)
    deck_z = 0.60
    add_box(col, hull, "DeckUnder", (0.0, 0.04, deck_z - 0.18), (2.96, 4.52, 0.24), M["obsidian"], bevel=0.03)
    add_box(col, hull, "DeckTop",   (0.0, 0.04, deck_z - 0.03), (2.84, 4.42, 0.06), M["deck"], bevel=0.01)
    # Art Deco inlaid gold centerline & cyan edge-strips on deck
    add_box(col, hull, "DeckCenterGold", (0.0, 0.04, deck_z + 0.006), (0.08, 4.18, 0.012), M["gold"], bevel=0.002)
    for side in (-1, 1):
        add_box(col, hull, f"DeckCyan_{side}", (side * 1.20, 0.04, deck_z + 0.008), (0.055, 4.14, 0.015), M["cyan"], bevel=0.002)

    slot_coords = [
        (-0.74,  1.26), ( 0.74,  1.26),
        (-0.74,  0.00), ( 0.74,  0.00),
        (-0.74, -1.26), ( 0.74, -1.26),
    ]
    for idx, (sx, sy) in enumerate(slot_coords, start=1):
        add_torus(col, hull, f"PadRing_{idx}", (sx, sy, deck_z + 0.012), 0.36, 0.022, 20, 6, M["gold"])
        add_cyl(col, hull, f"PadInner_{idx}", (sx, sy, deck_z + 0.006), 0.32, 0.32, 0.012, 16, M["slate"])
        slot = bpy.data.objects.new(f"Slot_{idx}", None)
        slot.location = (sx, sy, deck_z + 0.015)
        slot.empty_display_size = 0.25
        link_to(slot, col, hull)

    # 3. Solid Monolithic Armored Walls + 5-Tier Illuminated Art Deco Dragon Wings on BOTH Flanks!
    for side in (-1, 1):
        build_art_deco_flank_wing(col, hull, side, deck_z, M)

    # 4. Solid Stepped Front Armored Bulkhead + Explicit Art Deco Dragon Prow Mast!
    add_box(col, hull, "FrontWallSolid", (0.0, 2.24, deck_z + 0.44), (2.94, 0.20, 0.86), M["ivory"], rot=(math.radians(-12), 0, 0), bevel=0.022)
    add_box(col, hull, "FrontWallCoping", (0.0, 2.15, deck_z + 0.88), (2.96, 0.22, 0.085), M["gold"], bevel=0.014)
    add_box(col, hull, "FrontWallBand",  (0.0, 2.34, deck_z + 0.44), (2.76, 0.05, 0.14), M["team_glow"], rot=(math.radians(-12), 0, 0), bevel=0.008)
    add_box(col, hull, "FrontVisor",     (0.0, 2.48, 0.44), (1.72, 0.38, 0.16), M["glass"], rot=(math.radians(18), 0, 0), bevel=0.02)
    build_art_deco_dragon_mast(col, hull, deck_z, M)

    # 5. Solid Hinged Rear Boarding Gate (`rear_gate`) with Embossed Art Deco Sunburst Emblem
    rear_gate = bpy.data.objects.new("rear_gate", None)
    rear_gate.location = (0.0, -2.20, deck_z)
    link_to(rear_gate, col, hull)
    add_box(col, rear_gate, "RearWallSolid", (0.0, -0.05, 0.42), (2.82, 0.15, 0.82), M["ivory"], bevel=0.02)
    add_box(col, rear_gate, "RearWallCoping", (0.0, -0.05, 0.84), (2.86, 0.18, 0.08), M["gold"], bevel=0.012)
    # Embossed Art Deco chevron + illuminated team-color crest on rear gate exterior
    chev_pts = [(-1.05, 0.22), (0.0, 0.68), (1.05, 0.22), (0.86, 0.12), (0.0, 0.50), (-0.86, 0.12)]
    add_poly(col, rear_gate, "RearDecoChev", chev_pts, 0.045, M["gold"], loc=(0.0, -0.14, 0.0), axis="Y", bevel=0.008)
    add_poly(col, rear_gate, "RearDecoGlow", [(-0.72, 0.18), (0.0, 0.46), (0.72, 0.18), (0.0, 0.30)],
             0.035, M["team_glow"], loc=(0.0, -0.145, 0.0), axis="Y", bevel=0.006)
    for ti in range(3):
        add_box(col, rear_gate, f"RampTread_{ti}", (0.0, 0.04, 0.18 + ti * 0.22), (2.25, 0.04, 0.06), M["slate"], bevel=0.008)

    # 6. Deployable Art Deco Field-Hearth Spire (`hearth_pylon`) at stern center
    hearth = bpy.data.objects.new("hearth_pylon", None)
    hearth.location = (0.0, -1.96, deck_z)
    link_to(hearth, col, hull)
    add_cyl(col, hearth, "HearthTier1", (0.0, 0.0, 0.24), 0.30, 0.24, 0.48, 8, M["gold"], bevel=0.018)
    add_cyl(col, hearth, "HearthTier2", (0.0, 0.0, 0.58), 0.24, 0.19, 0.24, 8, M["ivory"], bevel=0.014)
    add_cyl(col, hearth, "HearthGlow",  (0.0, 0.0, 0.84), 0.16, 0.14, 0.34, 8, M["amber"], sharp=False)
    add_cyl(col, hearth, "HearthSpire", (0.0, 0.0, 1.12), 0.20, 0.03, 0.26, 8, M["gold"], bevel=0.01)

    # 7. Ground Hover-Wash Glow Strips
    wash = bpy.data.objects.new("ground_wash", None)
    wash.location = (0.0, 0.0, 0.03)
    link_to(wash, col, root)
    for side in (-1, 1):
        add_box(col, wash, f"HoverWash_{side}", (side * 1.56, 0.16, 0.0), (0.30, 4.55, 0.018), M["cyan"], bevel=0.004)

    # Apply modifiers cleanly before export
    bpy.context.view_layer.update()
    for obj in list(col.objects):
        if obj.type == "MESH" and obj.modifiers:
            bpy.ops.object.select_all(action="DESELECT")
            obj.select_set(True)
            bpy.context.view_layer.objects.active = obj
            for mod in list(obj.modifiers):
                bpy.ops.object.modifier_apply(modifier=mod.name)

    BLEND_OUT.parent.mkdir(parents=True, exist_ok=True)
    GLB_OUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT), compress=True)

    bpy.ops.object.select_all(action="DESELECT")
    for obj in col.objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = root
    bpy.ops.export_scene.gltf(
        filepath=str(GLB_OUT),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_animations=False,
        export_cameras=False,
        export_lights=False,
        export_apply=True,
    )
    tris = sum(len(o.data.polygons) * 2 for o in col.objects if o.type == "MESH")
    print(f"Saved {BLEND_OUT} and exported {GLB_OUT} (~{tris} tris)")


if __name__ == "__main__":
    build()
