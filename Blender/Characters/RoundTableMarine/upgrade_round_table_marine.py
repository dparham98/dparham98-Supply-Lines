"""Upgrade RoundTableMarine.blend:
1. Replace the thin floating visor on Head with a solid, faceted knightly brow-visor
   (matching the concept design) while preserving Alden's face, helmet dome, blue stripe,
   cheek liners, ear pivot hubs, and the cape.
2. Upgrade Rifle to a readable faceted rapid-fire pulse carbine (ivory upper cowling,
   dark gunmetal receiver & vented handguard, 12-sided drum magazine, brass cooling rail
   & slotted brass muzzle brake, reflex optic sight), rigged 100% to `carbine`.
3. Re-author the `Shoot` action (frames 0..10 @ 24 fps) from shoulder-aimed to an
   athletic braced hip-fire stance with crisp rapid-fire recoil and exact IK hand contact.
"""

import bpy
import bmesh
import math
from mathutils import Vector, Matrix, Quaternion, Euler

import sys
from pathlib import Path

# The upgrade starts from the model as it was before it (main at 0cf1d63) and saves over the working file beside
# this script. Pass the starting file after `--`, for example taken from git history:
#   git show 0cf1d63:Blender/Characters/RoundTableMarine/RoundTableMarine.blend > %TEMP%/RoundTableMarine_before.blend
#   blender -b -P Blender/Characters/RoundTableMarine/upgrade_round_table_marine.py -- %TEMP%/RoundTableMarine_before.blend
# Running it on the upgraded file itself would build the new parts twice.
SRC_BLEND = sys.argv[sys.argv.index("--")+1] if "--" in sys.argv else sys.exit("Pass the pre-upgrade .blend after --")
DST_BLEND = str(Path(__file__).resolve().with_name("RoundTableMarine.blend"))


# ---------------------------------------------------------------------------
# Geometry helpers
# ---------------------------------------------------------------------------
def ensure_mat_slot(obj, mat_name):
    mat = bpy.data.materials[mat_name]
    for i, m in enumerate(obj.data.materials):
        if m == mat:
            return i
    obj.data.materials.append(mat)
    return len(obj.data.materials) - 1


def add_box(bm, center, size, mat_idx, rot_euler=(0, 0, 0), bevel=0.0):
    m = Matrix.Translation(Vector(center)) @ Euler(rot_euler, 'XYZ').to_matrix().to_4x4()
    res = bmesh.ops.create_cube(bm, size=1.0)
    verts = res["verts"]
    sx, sy, sz = size
    for v in verts:
        v.co = m @ Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
    faces = list({f for v in verts for f in v.link_faces})
    for f in faces:
        f.material_index = mat_idx
        f.smooth = False
    if bevel > 0.0:
        edges = list({e for f in faces for e in f.edges})
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=1, affect='EDGES', clamp_overlap=True)
        # Re-assign material to any newly created bevel faces
        for f in bm.faces:
            if f.material_index == 0 and mat_idx != 0:
                pass
    return verts


def add_tapered_box(bm, y0, y1, x0_min, x0_max, z0_min, z0_max, x1_min, x1_max, z1_min, z1_max, mat_idx):
    """Create a 6-face prism from y0 to y1 with arbitrary rectangular cross-sections."""
    v00 = bm.verts.new((x0_min, y0, z0_min))
    v01 = bm.verts.new((x0_max, y0, z0_min))
    v02 = bm.verts.new((x0_max, y0, z0_max))
    v03 = bm.verts.new((x0_min, y0, z0_max))
    v10 = bm.verts.new((x1_min, y1, z1_min))
    v11 = bm.verts.new((x1_max, y1, z1_min))
    v12 = bm.verts.new((x1_max, y1, z1_max))
    v13 = bm.verts.new((x1_min, y1, z1_max))
    quads = [
        (v03, v02, v01, v00),  # back -Y
        (v10, v11, v12, v13),  # front +Y
        (v00, v01, v11, v10),  # bottom -Z
        (v02, v03, v13, v12),  # top +Z
        (v00, v10, v13, v03),  # -X
        (v01, v02, v12, v11),  # +X
    ]
    faces = []
    for q in quads:
        f = bm.faces.new(q)
        f.material_index = mat_idx
        f.smooth = False
        faces.append(f)
    return faces


def add_octagonal_loft(bm, sections, mat_idx, cap_start=True, cap_end=True):
    """Loft a series of (y, cx, cz, rx, rz, chamfer) chamfered-octagonal rings along +Y."""
    rings = []
    for (y, cx, cz, rx, rz, ch) in sections:
        c = min(ch, rx * 0.85, rz * 0.85)
        pts = [
            (cx - rx + c, y, cz - rz),
            (cx + rx - c, y, cz - rz),
            (cx + rx,     y, cz - rz + c),
            (cx + rx,     y, cz + rz - c),
            (cx + rx - c, y, cz + rz),
            (cx - rx + c, y, cz + rz),
            (cx - rx,     y, cz + rz - c),
            (cx - rx,     y, cz - rz + c),
        ]
        rings.append([bm.verts.new(p) for p in pts])
    n = 8
    faces = []
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n):
            jn = (j + 1) % n
            f = bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
            f.material_index = mat_idx
            f.smooth = False
            faces.append(f)
    if cap_start:
        f = bm.faces.new(list(reversed(rings[0])))
        f.material_index = mat_idx
        f.smooth = False
        faces.append(f)
    if cap_end:
        f = bm.faces.new(rings[-1])
        f.material_index = mat_idx
        f.smooth = False
        faces.append(f)
    return faces


def add_cylinder_y(bm, cx, y0, y1, cz, r0, r1, segs, mat_idx, cap_start=True, cap_end=True):
    """Cylinder/frustum aligned along +Y."""
    r_start = []
    r_end = []
    for i in range(segs):
        ang = (2.0 * math.pi * i) / segs + math.pi / segs
        ca, sa = math.cos(ang), math.sin(ang)
        r_start.append(bm.verts.new((cx + ca * r0, y0, cz + sa * r0)))
        r_end.append(bm.verts.new((cx + ca * r1, y1, cz + sa * r1)))
    faces = []
    for i in range(segs):
        inext = (i + 1) % segs
        f = bm.faces.new((r_start[i], r_start[inext], r_end[inext], r_end[i]))
        f.material_index = mat_idx
        f.smooth = False
        faces.append(f)
    if cap_start:
        f = bm.faces.new(list(reversed(r_start)))
        f.material_index = mat_idx
        f.smooth = False
    if cap_end:
        f = bm.faces.new(r_end)
        f.material_index = mat_idx
        f.smooth = False
    return faces


def add_cylinder_x(bm, x0, x1, cy, cz, r0, r1, segs, mat_idx, cap_start=True, cap_end=True):
    """Cylinder/frustum aligned along +X (great for transverse drum magazine)."""
    r_start = []
    r_end = []
    for i in range(segs):
        ang = (2.0 * math.pi * i) / segs + math.pi / segs
        ca, sa = math.cos(ang), math.sin(ang)
        r_start.append(bm.verts.new((x0, cy + ca * r0, cz + sa * r0)))
        r_end.append(bm.verts.new((x1, cy + ca * r1, cz + sa * r1)))
    faces = []
    for i in range(segs):
        inext = (i + 1) % segs
        f = bm.faces.new((r_start[i], r_end[i], r_end[inext], r_start[inext]))
        f.material_index = mat_idx
        f.smooth = False
        faces.append(f)
    if cap_start:
        f = bm.faces.new(r_start)
        f.material_index = mat_idx
        f.smooth = False
    if cap_end:
        f = bm.faces.new(list(reversed(r_end)))
        f.material_index = mat_idx
        f.smooth = False
    return faces


# ---------------------------------------------------------------------------
# 1. UPGRADE VISOR ON HEAD (concept-style sculpted brow-visor)
# ---------------------------------------------------------------------------
def upgrade_head_visor():
    head = bpy.data.objects["Head"]
    me = head.data

    # Ensure clean flat PBR materials from Armor are available on Head
    m_ivory = ensure_mat_slot(head, "Ivory_Armor")
    m_silver = ensure_mat_slot(head, "Satin_Silver")
    m_brass = ensure_mat_slot(head, "Heraldic_Brass")
    m_steel = ensure_mat_slot(head, "Recessed_Steel")
    m_dark = ensure_mat_slot(head, "Flexible_Undersuit")

    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    bm.verts.ensure_lookup_table()

    # Remove ONLY the old papery visor, its brass trims/star, its dark slot backing,
    # and the two skinny side arms. Leave Alden's face, helmet dome, blue stripe,
    # ear pivot hubs, and cheek liners 100% untouched.
    del_faces = []
    for f in bm.faces:
        mn = me.materials[f.material_index].name if f.material_index < len(me.materials) else ""
        if mn.startswith("Alden_"):
            continue
        c = f.calc_center_median()
        # Old visor front plate
        if mn == "Ivory_Armor.001" and c.z > 1.805 and c.y < -0.05:
            del_faces.append(f)
        # Old visor brass top/bottom strips and center star
        elif mn == "Heraldic_Brass.001" and c.z > 1.810 and c.y < -0.06:
            del_faces.append(f)
        # Old visor dark slot backing
        elif mn == "Flexible_Undersuit.001" and c.z > 1.815 and c.y < -0.06:
            del_faces.append(f)
        # Old skinny Satin_Silver side straps connecting visor to ear hubs
        elif mn == "Satin_Silver.001":
            xs = [v.co.x for v in f.verts]
            ys = [v.co.y for v in f.verts]
            zs = [v.co.z for v in f.verts]
            # The side straps live strictly outside the helmet shell X > 0.134 (or < -0.134)
            # and in Y in [-0.095, +0.020], Z in [1.762, 1.850]
            if min(abs(x) for x in xs) > 0.1345 and max(ys) < 0.022 and min(ys) < -0.010 and min(zs) > 1.762 and max(zs) < 1.852:
                del_faces.append(f)

    print(f"Removing {len(del_faces)} old visor faces from Head...")
    bmesh.ops.delete(bm, geom=del_faces, context='FACES')

    # Build new solid sculpted faceted knight brow-visor hugging the helmet brow curve
    # Dome front brow sits at:
    #   x=0.00 -> y=-0.119, z=1.819
    #   x=0.055 -> y=-0.109, z=1.819
    #   x=0.102 -> y=-0.081, z=1.818
    #   x=0.135 -> y=-0.045, z=1.818
    # Ear hinge center: x=+-0.150, y=+0.010, z=1.768
    #
    # Concept visor characteristics:
    # - Solid, curved & subtly V-prowed knight brow-guard hugging the upper forehead cleanly
    # - Pitched back gracefully so the top edge meets the helmet dome (no awkward air gap!)
    # - Thick beveled bottom brow rim shading the eyes (z ~ 1.812 at center)
    # - 6 crisp recessed vertical breather slots (3 left, 3 right of center prow)
    # - Subtle Heraldic_Brass lower-rim accent & faceted prow stud
    # - Chunky beveled side pivot arms sweeping into the ear hubs

    # Create the new visor in a fresh temp bmesh so we can cleanly tag every new vertex
    # to the `head` vertex group (weight 1.0) after merging!
    vbm = bmesh.new()

    # Angular samples across front brow: 11 stations from -76 deg to +76 deg
    angles_deg = [-76, -62, -48, -34, -20, -8, 0, 8, 20, 34, 48, 62, 76]
    # Center of helmet dome horizontal cross-section ~ (0, 0.005)
    cy_dome = 0.005

    def brow_xy(ang_deg, r_scale=1.0, prow=0.0):
        a = math.radians(ang_deg)
        # Elliptical radius matching helmet dome (rx ~ 0.144, ry ~ 0.126)
        rx = 0.144 * r_scale
        ry = 0.126 * r_scale
        # Subtle knightly V-prow toward center (ang=0)
        prow_push = prow * (max(0.0, math.cos(a)) ** 2.2)
        x = rx * math.sin(a)
        y = cy_dome - (ry * math.cos(a) + prow_push)
        return x, y

    # 4 vertical cross-section rows for the sculpted brow-visor shell (from bottom inner lip -> bottom outer lip -> mid face -> top outer bevel -> top dome-contact rim):
    # Profile rows: (z, r_outer_scale, prow_outer, r_inner_scale, prow_inner)
    # Bottom edge shades cleanly at Z ~ 1.808 (center dips slightly to 1.805 for heroic brow!)
    # Top edge sweeps back to hug helmet dome around Z ~ 1.888..1.894!
    prof = [
        # (z_base, z_center_delta, r_out, prow_out, r_in, prow_in)
        (1.812, -0.006, 1.075, 0.024, 0.990, 0.004),  # 0: bottom brow lip (overhangs cleanly)
        (1.820, -0.004, 1.115, 0.032, 0.985, 0.002),  # 1: lower outer bevel ridge
        (1.862, +0.006, 1.080, 0.024, 0.960, 0.000),  # 2: upper outer face ridge (pitched back!)
        (1.886, +0.010, 0.985, 0.006, 0.920, 0.000),  # 3: top chamfer tucking solidly into dome!
    ]

    outer_grid = []
    inner_grid = []
    for row_i, (zb, zcd, ro, po, ri, pi) in enumerate(prof):
        orow = []
        irow = []
        for ang in angles_deg:
            c_fac = max(0.0, math.cos(math.radians(ang)))
            # Slightly lower at sides so it tapers cleanly toward the hinge arms
            side_taper = (1.0 - c_fac) * 0.012 if row_i >= 2 else 0.0
            z = zb + zcd * (c_fac ** 1.6) - side_taper
            xo, yo = brow_xy(ang, ro, po)
            xi, yi = brow_xy(ang, ri, pi)
            orow.append(vbm.verts.new((xo, yo, z)))
            irow.append(vbm.verts.new((xi, yi, z)))
        outer_grid.append(orow)
        inner_grid.append(irow)

    na = len(angles_deg)
    nr = len(prof)

    # Outer faces
    for r in range(nr - 1):
        for c in range(na - 1):
            f = vbm.faces.new((outer_grid[r][c], outer_grid[r][c + 1], outer_grid[r + 1][c + 1], outer_grid[r + 1][c]))
            # Lower thin chamfer gets subtle brass accent near the front, rest Ivory_Armor
            if r == 0 and 1 <= c <= na - 3:
                f.material_index = m_ivory
            else:
                f.material_index = m_ivory
            f.smooth = False

    # Inner faces (recessed underside of visor)
    for r in range(nr - 1):
        for c in range(na - 1):
            f = vbm.faces.new((inner_grid[r][c + 1], inner_grid[r][c], inner_grid[r + 1][c], inner_grid[r + 1][c + 1]))
            f.material_index = m_steel
            f.smooth = False

    # Bottom rim cap (Row 0: inner -> outer)
    for c in range(na - 1):
        f = vbm.faces.new((inner_grid[0][c], inner_grid[0][c + 1], outer_grid[0][c + 1], outer_grid[0][c]))
        f.material_index = m_steel
        f.smooth = False

    # Top rim cap (Row nr-1: outer -> inner)
    for c in range(na - 1):
        f = vbm.faces.new((outer_grid[nr - 1][c], outer_grid[nr - 1][c + 1], inner_grid[nr - 1][c + 1], inner_grid[nr - 1][c]))
        f.material_index = m_ivory
        f.smooth = False

    # Left & Right end caps
    for r in range(nr - 1):
        fL = vbm.faces.new((inner_grid[r][0], outer_grid[r][0], outer_grid[r + 1][0], inner_grid[r + 1][0]))
        fL.material_index = m_ivory; fL.smooth = False
        fR = vbm.faces.new((outer_grid[r][na - 1], inner_grid[r][na - 1], inner_grid[r + 1][na - 1], outer_grid[r + 1][na - 1]))
        fR.material_index = m_ivory; fR.smooth = False

    # Subtle thin Heraldic_Brass accent trim band along the lower visor rim
    for c in range(1, na - 2):
        p00 = outer_grid[0][c].co.copy()
        p01 = outer_grid[0][c + 1].co.copy()
        p10 = outer_grid[0][c].co.lerp(outer_grid[1][c].co, 0.45)
        p11 = outer_grid[0][c + 1].co.lerp(outer_grid[1][c + 1].co, 0.45)
        for p in (p00, p01, p10, p11):
            radial = Vector((p.x, p.y - cy_dome, 0)).normalized()
            p += radial * 0.0014
        v00, v01 = vbm.verts.new(p00), vbm.verts.new(p01)
        v10, v11 = vbm.verts.new(p10), vbm.verts.new(p11)
        fb = vbm.faces.new((v00, v01, v11, v10))
        fb.material_index = m_brass; fb.smooth = False

    # Crisp dark recessed vertical breather slits (3 on each side, matching concept!)
    slot_angles = [-44, -28, -13, 13, 28, 44]
    for sang in slot_angles:
        a_rad = math.radians(sang)
        x_lo, y_lo = brow_xy(sang, 1.115, 0.032)
        x_hi, y_hi = brow_xy(sang, 1.080, 0.024)
        c_fac = max(0.0, math.cos(a_rad))
        z_lo = 1.820 - 0.004 * (c_fac ** 1.6)
        z_hi = 1.862 + 0.006 * (c_fac ** 1.6) - (1.0 - c_fac) * 0.012

        p_bot = Vector((x_lo, y_lo, z_lo)).lerp(Vector((x_hi, y_hi, z_hi)), 0.16)
        p_top = Vector((x_lo, y_lo, z_lo)).lerp(Vector((x_hi, y_hi, z_hi)), 0.86)
        nrm = Vector((math.sin(a_rad), -math.cos(a_rad), 0.15)).normalized()
        tan = Vector((math.cos(a_rad), math.sin(a_rad), 0.0)).normalized()

        hw = 0.0042  # bold readable vertical breather slit
        q_out = [
            p_bot - tan * hw + nrm * 0.0020,
            p_bot + tan * hw + nrm * 0.0020,
            p_top + tan * hw + nrm * 0.0020,
            p_top - tan * hw + nrm * 0.0020,
        ]
        q_in = [
            p_bot - tan * (hw * 1.40) - nrm * 0.003,
            p_bot + tan * (hw * 1.40) - nrm * 0.003,
            p_top + tan * (hw * 1.40) - nrm * 0.003,
            p_top - tan * (hw * 1.40) - nrm * 0.003,
        ]
        vo = [vbm.verts.new(p) for p in q_out]
        vi = [vbm.verts.new(p) for p in q_in]
        ff = vbm.faces.new((vo[0], vo[1], vo[2], vo[3]))
        ff.material_index = m_dark; ff.smooth = False
        for k in range(4):
            kn = (k + 1) % 4
            fs = vbm.faces.new((vi[k], vi[kn], vo[kn], vo[k]))
            fs.material_index = m_steel; fs.smooth = False

    # Chunky sculpted beveled pivot side-arms connecting visor cheeks cleanly to the ear hubs!
    for side in (-1.0, 1.0):
        p0 = Vector((side * 0.141, -0.056, 1.823))
        p1 = Vector((side * 0.149, -0.022, 1.797))
        p2 = Vector((side * 0.153, +0.010, 1.768))
        pts_arm = [
            (p0, 0.006, 0.012),
            (p1, 0.007, 0.011),
            (p2, 0.007, 0.011),
        ]
        rings = []
        for (pc, thick, half_h) in pts_arm:
            x_in = pc.x - side * thick
            x_out = pc.x + side * thick
            ring = [
                vbm.verts.new((x_in,  pc.y, pc.z - half_h)),
                vbm.verts.new((x_out, pc.y, pc.z - half_h * 0.85)),
                vbm.verts.new((x_out, pc.y, pc.z + half_h * 0.85)),
                vbm.verts.new((x_in,  pc.y, pc.z + half_h)),
            ]
            rings.append(ring)
        for i in range(len(rings) - 1):
            r0, r1 = rings[i], rings[i + 1]
            for j in range(4):
                jn = (j + 1) % 4
                quad = (r0[j], r0[jn], r1[jn], r1[j]) if side > 0 else (r0[jn], r0[j], r1[j], r1[jn])
                fa = vbm.faces.new(quad)
                fa.material_index = m_ivory; fa.smooth = False
        f0 = vbm.faces.new(list(reversed(rings[0])) if side > 0 else rings[0])
        f0.material_index = m_ivory; f0.smooth = False
        f1 = vbm.faces.new(rings[-1] if side > 0 else list(reversed(rings[-1])))
        f1.material_index = m_ivory; f1.smooth = False

        # Small brass rivet cap right on the ear pivot hub center!
        add_cylinder_x(
            vbm,
            side * 0.159 if side > 0 else side * 0.165,
            side * 0.165 if side > 0 else side * 0.159,
            0.010, 1.768,
            0.008, 0.006, 8, m_brass,
        )

    bmesh.ops.recalc_face_normals(vbm, faces=vbm.faces)

    # Assign 100% 'head' deform weight directly on vbm BEFORE merging into Head bm!
    head_vg_idx = head.vertex_groups["head"].index
    v_dvert = vbm.verts.layers.deform.verify()
    for v in vbm.verts:
        v[v_dvert][head_vg_idx] = 1.0

    # Copy vbm into bm preserving deform weights cleanly
    bm_dvert = bm.verts.layers.deform.verify()
    v_map = {}
    for v in vbm.verts:
        nv = bm.verts.new(v.co)
        nv[bm_dvert][head_vg_idx] = 1.0
        v_map[v] = nv
    for f in vbm.faces:
        nf = bm.faces.new([v_map[v] for v in f.verts])
        nf.material_index = f.material_index
        nf.smooth = f.smooth
    added_verts = len(v_map)
    vbm.free()

    bm.to_mesh(me)
    bm.free()
    me.update()
    print(f"Added sculpted concept visor to Head: +{added_verts} verts (deform weighted 1.0 to 'head').")


# ---------------------------------------------------------------------------
# 2. UPGRADE GUN (Faceted Arthurian Rapid-Fire Pulse Carbine on `Rifle`)
# ---------------------------------------------------------------------------
def upgrade_rifle():
    rig = bpy.data.objects["Marine_Rig"]
    rifle = bpy.data.objects["Rifle"]
    cb = rig.data.bones["carbine"]
    cb_mat = cb.matrix_local.copy()

    # Materials on Rifle
    m_park = ensure_mat_slot(rifle, "Rifle_Parkerized")
    m_steel = ensure_mat_slot(rifle, "Rifle_Burnished_Steel")
    m_grip = ensure_mat_slot(rifle, "Rifle_Grip")
    m_ivory = ensure_mat_slot(rifle, "Ivory_Armor")
    m_brass = ensure_mat_slot(rifle, "Heraldic_Brass")
    m_team = ensure_mat_slot(rifle, "team_color")
    m_recess = ensure_mat_slot(rifle, "Rifle_Recess")
    m_visor = ensure_mat_slot(rifle, "Warm_Visor")
    m_mrim = ensure_mat_slot(rifle, "Rifle_Muzzle_Rim")

    # Build the entire upgraded carbine cleanly in `carbine` bone local space,
    # centered cleanly on the right hand's palm/grip centerline (CX = +0.036, CZ = +0.046),
    # pointing along +Y!
    # Right hand grip sits near Y = -0.02..+0.03, Z = -0.06..0.00
    # Left hand forend sits near Y = +0.23..+0.36, Z = 0.00..+0.04
    # Muzzle tip at Y = +0.625 (updates muzzle bone cleanly to match!)
    cx = 0.036
    cz = 0.046

    bm = bmesh.new()

    # 2A. Compact faceted stock (-0.255 to -0.075)
    add_octagonal_loft(bm, [
        (-0.255, cx, cz - 0.026, 0.020, 0.052, 0.007),  # buttpad rear
        (-0.235, cx, cz - 0.024, 0.024, 0.054, 0.008),  # buttpad body
        (-0.155, cx, cz - 0.010, 0.022, 0.040, 0.007),  # stock neck
        (-0.075, cx, cz - 0.002, 0.028, 0.036, 0.008),  # receiver join
    ], m_park)
    # Stock rubber buttplate
    add_octagonal_loft(bm, [
        (-0.264, cx, cz - 0.027, 0.019, 0.051, 0.006),
        (-0.252, cx, cz - 0.026, 0.021, 0.053, 0.007),
    ], m_grip)
    # Ivory cheek-rest comb on top of stock
    add_octagonal_loft(bm, [
        (-0.230, cx, cz + 0.024, 0.018, 0.014, 0.005),
        (-0.105, cx, cz + 0.028, 0.023, 0.015, 0.006),
    ], m_ivory)

    # 2B. Dark Gunmetal Lower Receiver (-0.085 to +0.235)
    add_octagonal_loft(bm, [
        (-0.085, cx, cz - 0.008, 0.030, 0.034, 0.008),
        (-0.050, cx, cz - 0.012, 0.033, 0.038, 0.009),
        (+0.185, cx, cz - 0.012, 0.033, 0.038, 0.009),
        (+0.235, cx, cz - 0.006, 0.030, 0.034, 0.008),
    ], m_park)

    # 2C. HERO FEATURE: Bold Faceted `Ivory_Armor` Upper Receiver Cowling (-0.105 to +0.245)
    # Makes the gun read crisply at RTS zoom against both dark undersuit and armor!
    add_octagonal_loft(bm, [
        (-0.105, cx, cz + 0.020, 0.026, 0.022, 0.008),
        (-0.065, cx, cz + 0.026, 0.037, 0.030, 0.011),
        (+0.175, cx, cz + 0.026, 0.037, 0.030, 0.011),
        (+0.245, cx, cz + 0.018, 0.029, 0.022, 0.009),
    ], m_ivory)

    # Crisp team_color heraldic inlay panels on both sides of the ivory cowling
    for side in (-1.0, 1.0):
        x0 = cx + side * 0.0365
        x1 = cx + side * 0.0395
        xa, xb = (x0, x1) if x0 < x1 else (x1, x0)
        add_tapered_box(bm, -0.045, +0.095, xa, xb, cz + 0.014, cz + 0.036, xa, xb, cz + 0.016, cz + 0.038, m_team)
        # Dark recessed ejection port / side slot ahead of team panel
        add_tapered_box(bm, +0.105, +0.175, xa, xb, cz + 0.016, cz + 0.034, xa, xb, cz + 0.016, cz + 0.034, m_recess)
        # Brass receiver pins
        add_cylinder_x(bm, cx + side * 0.031, cx + side * 0.037, -0.020, cz - 0.014, 0.006, 0.005, 6, m_brass)
        add_cylinder_x(bm, cx + side * 0.031, cx + side * 0.037, +0.130, cz - 0.014, 0.006, 0.005, 6, m_brass)

    # 2D. Angled Pistol Grip + Trigger Guard (around right hand Y = -0.04..+0.02)
    grip_verts = [
        (-0.045, -0.018, -0.005, -0.035),
        (-0.075, -0.032, -0.105, -0.118),
    ]
    # Build angled grip via tapered box from upper receiver down-back
    g0_y, g1_y = -0.052, +0.004
    v_top = [
        bm.verts.new((cx - 0.017, g0_y, cz - 0.040)),
        bm.verts.new((cx + 0.017, g0_y, cz - 0.040)),
        bm.verts.new((cx + 0.017, g1_y, cz - 0.040)),
        bm.verts.new((cx - 0.017, g1_y, cz - 0.040)),
    ]
    v_bot = [
        bm.verts.new((cx - 0.016, g0_y - 0.038, cz - 0.145)),
        bm.verts.new((cx + 0.016, g0_y - 0.038, cz - 0.145)),
        bm.verts.new((cx + 0.016, g1_y - 0.034, cz - 0.140)),
        bm.verts.new((cx - 0.016, g1_y - 0.034, cz - 0.140)),
    ]
    for i in range(4):
        inext = (i + 1) % 4
        fg = bm.faces.new((v_top[i], v_top[inext], v_bot[inext], v_bot[i]))
        fg.material_index = m_grip; fg.smooth = False
    fb = bm.faces.new(v_bot); fb.material_index = m_brass; fb.smooth = False
    # Trigger guard loop
    add_tapered_box(bm, -0.015, +0.060, cx - 0.012, cx + 0.012, cz - 0.088, cz - 0.078, cx - 0.012, cx + 0.012, cz - 0.082, cz - 0.072, m_steel)
    add_tapered_box(bm, +0.052, +0.064, cx - 0.012, cx + 0.012, cz - 0.082, cz - 0.040, cx - 0.012, cx + 0.012, cz - 0.078, cz - 0.040, m_steel)

    # 2E. HERO FEATURE: High-Capacity Faceted Drum Magazine (rapid-fire 6 dmg / 0.5 s!)
    # Positioned cleanly at Y = +0.135 (between right hand at Y=-0.02 and left hand at Y=+0.29!)
    drum_y = 0.135
    drum_z = cz - 0.118
    # Magwell feed chute connecting lower receiver to drum
    add_tapered_box(bm, drum_y - 0.036, drum_y + 0.036, cx - 0.024, cx + 0.024, drum_z + 0.040, cz - 0.035, cx - 0.024, cx + 0.024, drum_z + 0.040, cz - 0.035, m_steel)
    # Main 12-sided faceted drum body (axis along +Y? No — classic wide drum faces forward/back along Y! Wait:
    # Let's orient the drum cylinder axis along +Y so the big circular face is visible from front & side-3/4,
    # OR axis along +X? Look at concept_round_table_marine_1795952521698.jpg: the round drum face is on the SIDE (axis along +X)
    # like a Tommy gun / drum repeater! Axis along +Y is Thompson/PPSh drum (round from front/back, thick slab from side),
    # wait look closely at concept_round_table_marine_1795952521698.jpg: it's a thick cylinder whose round side is visible from the side (axis along +X — angled slightly forward, super readable from side 3/4 AND RTS!).
    # Wait: let's check clearance! With axis along +X (width 0.092 m, radius 0.068 m), the circular face is HUGE from side 3/4 AND thick from top-down!
    add_cylinder_x(bm, cx - 0.044, cx + 0.044, drum_y, drum_z, 0.068, 0.068, 12, m_park)
    # Chamfered outer rings & steel side plates
    add_cylinder_x(bm, cx - 0.050, cx - 0.044, drum_y, drum_z, 0.058, 0.068, 12, m_steel)
    add_cylinder_x(bm, cx + 0.044, cx + 0.050, drum_y, drum_z, 0.068, 0.058, 12, m_steel)
    # Brass central winding hub on both sides of the drum
    add_cylinder_x(bm, cx - 0.055, cx - 0.049, drum_y, drum_z, 0.022, 0.025, 8, m_brass)
    add_cylinder_x(bm, cx + 0.049, cx + 0.055, drum_y, drum_z, 0.025, 0.022, 8, m_brass)

    # 2F. Forward Armored Handguard / Shroud (+0.220 to +0.445)
    add_octagonal_loft(bm, [
        (+0.220, cx, cz + 0.002, 0.032, 0.038, 0.010),
        (+0.250, cx, cz + 0.002, 0.031, 0.038, 0.010),
        (+0.415, cx, cz + 0.004, 0.027, 0.034, 0.009),
        (+0.445, cx, cz + 0.006, 0.022, 0.028, 0.007),
    ], m_park)
    # Stepped burnished-steel under-rail for the left support hand
    add_tapered_box(bm, +0.240, +0.405, cx - 0.021, cx + 0.021, cz - 0.043, cz - 0.028, cx - 0.019, cx + 0.019, cz - 0.038, cz - 0.024, m_steel)
    # Recessed side cooling vents along handguard (3 per side)
    for side in (-1.0, 1.0):
        x_in = cx + side * 0.0275
        x_out = cx + side * 0.0325
        xa, xb = (x_in, x_out) if x_in < x_out else (x_out, x_in)
        for vy in (0.275, 0.325, 0.375):
            add_tapered_box(bm, vy - 0.016, vy + 0.016, xa, xb, cz + 0.002, cz + 0.018, xa, xb, cz + 0.002, cz + 0.018, m_recess)

    # 2G. Top `Heraldic_Brass` Finned Cooling Rail (+0.195 to +0.430) + Reflex Sight
    # Base rail spine
    add_tapered_box(bm, +0.195, +0.435, cx - 0.014, cx + 0.014, cz + 0.036, cz + 0.046, cx - 0.012, cx + 0.012, cz + 0.034, cz + 0.044, m_steel)
    # 7 crisp brass rail teeth / cooling fins (pops like gold in top-down RTS!)
    for idx in range(7):
        ry = 0.215 + idx * 0.033
        add_tapered_box(bm, ry - 0.009, ry + 0.009, cx - 0.016, cx + 0.016, cz + 0.044, cz + 0.056, cx - 0.016, cx + 0.016, cz + 0.044, cz + 0.056, m_brass)

    # Compact Faceted Reflex Optic Sight on top of ivory cowling (Y = +0.005..+0.095)
    add_octagonal_loft(bm, [
        (+0.005, cx, cz + 0.068, 0.018, 0.016, 0.006),
        (+0.025, cx, cz + 0.072, 0.021, 0.020, 0.007),
        (+0.085, cx, cz + 0.072, 0.020, 0.019, 0.006),
        (+0.100, cx, cz + 0.066, 0.016, 0.014, 0.005),
    ], m_steel)
    # Sight mount plinth
    add_tapered_box(bm, +0.015, +0.090, cx - 0.014, cx + 0.014, cz + 0.050, cz + 0.062, cx - 0.014, cx + 0.014, cz + 0.050, cz + 0.062, m_park)
    # Glowing amber front & rear sight lens
    add_tapered_box(bm, +0.094, +0.102, cx - 0.012, cx + 0.012, cz + 0.062, cz + 0.078, cx - 0.012, cx + 0.012, cz + 0.062, cz + 0.078, m_visor)
    # Front iron sight fin at Y = +0.425
    add_tapered_box(bm, +0.415, +0.438, cx - 0.005, cx + 0.005, cz + 0.036, cz + 0.060, cx - 0.005, cx + 0.005, cz + 0.036, cz + 0.052, m_park)

    # 2H. Heavy Exposed Barrel (+0.440 to +0.525) + Slotted `Heraldic_Brass` Muzzle Brake (+0.525 to +0.625)
    # Gas tube under barrel
    add_cylinder_y(bm, cx, +0.435, +0.485, cz - 0.016, 0.011, 0.009, 8, m_park)
    # Main steel barrel
    add_cylinder_y(bm, cx, +0.435, +0.530, cz + 0.002, 0.018, 0.016, 10, m_steel)
    # Brass collar ring at brake base
    add_cylinder_y(bm, cx, +0.520, +0.536, cz + 0.002, 0.023, 0.023, 10, m_brass)
    # Chunky faceted octagonal brass compensator / muzzle brake (+0.535 to +0.625)
    add_octagonal_loft(bm, [
        (+0.535, cx, cz + 0.002, 0.025, 0.025, 0.008),
        (+0.618, cx, cz + 0.002, 0.025, 0.025, 0.008),
        (+0.625, cx, cz + 0.002, 0.021, 0.021, 0.007),
    ], m_brass)
    # Dark perforated compensator ports on left, right, and top of brass brake!
    for py in (0.556, 0.592):
        add_tapered_box(bm, py - 0.010, py + 0.010, cx - 0.027, cx + 0.027, cz - 0.008, cz + 0.012, cx - 0.027, cx + 0.027, cz - 0.008, cz + 0.012, m_recess)
        add_tapered_box(bm, py - 0.009, py + 0.009, cx - 0.009, cx + 0.009, cz + 0.018, cz + 0.027, cx - 0.009, cx + 0.009, cz + 0.018, cz + 0.027, m_recess)
    # Recessed dark muzzle bore + burnished muzzle rim at tip (Y = +0.625)
    add_cylinder_y(bm, cx, +0.620, +0.627, cz + 0.002, 0.013, 0.013, 10, m_mrim)
    add_cylinder_y(bm, cx, +0.623, +0.628, cz + 0.002, 0.009, 0.009, 10, m_recess)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # Transform all carbine-local vertices into armature/world rest space!
    for v in bm.verts:
        v.co = cb_mat @ v.co

    rme = rifle.data
    bm.to_mesh(rme)
    bm.free()
    rme.update()

    # Assign 100% weight to `carbine` vertex group
    cb_vg = rifle.vertex_groups["carbine"]
    cb_vg.add(list(range(len(rme.vertices))), 1.0, 'REPLACE')
    print(f"Built upgraded Pulse Carbine on Rifle: {len(rme.vertices)} verts, {len(rme.polygons)} polys.")

    # Align `muzzle` edit bone cleanly to the new muzzle tip (cx, +0.625, cz + 0.002)
    rig.hide_viewport = False
    rig.hide_set(False)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    with bpy.context.temp_override(object=rig, active_object=rig, selected_objects=[rig]):
        bpy.ops.object.mode_set(mode='EDIT')
        eb_muzzle = rig.data.edit_bones["muzzle"]
        eb_carbine = rig.data.edit_bones["carbine"]
        new_muzzle_head = cb_mat @ Vector((cx, 0.625, cz + 0.002))
        new_muzzle_tail = cb_mat @ Vector((cx, 1.225, cz + 0.002))
        eb_muzzle.head = new_muzzle_head
        eb_muzzle.tail = new_muzzle_tail
        eb_muzzle.roll = eb_carbine.roll
        bpy.ops.object.mode_set(mode='OBJECT')
    print(f"Aligned muzzle bone to {new_muzzle_head}.")


# ---------------------------------------------------------------------------
# 3. RE-AUTHOR `Shoot` ACTION: HIP-FIRE RAPID-FIRE STANCE + RECOIL (frames 0..10)
# ---------------------------------------------------------------------------
def solve_two_bone_ik(shoulder_pos, target_pos, len1, len2, pole_dir):
    """Analytical 2-bone IK returning (elbow_pos, clamped_end_pos)."""
    to_t = target_pos - shoulder_pos
    dist = to_t.length
    max_d = (len1 + len2) * 0.992
    min_d = abs(len1 - len2) + 0.02
    d = max(min_d, min(max_d, dist))
    fwd = to_t.normalized() if dist > 1e-6 else Vector((0, -1, 0))
    # Orthogonalize pole_dir against fwd
    bend = pole_dir - fwd * pole_dir.dot(fwd)
    if bend.length < 1e-5:
        bend = Vector((0, 0, -1))
    bend.normalize()
    # Law of cosines
    cos_a = max(-1.0, min(1.0, (len1 * len1 + d * d - len2 * len2) / (2.0 * len1 * d)))
    sin_a = math.sqrt(max(0.0, 1.0 - cos_a * cos_a))
    elbow = shoulder_pos + fwd * (len1 * cos_a) + bend * (len1 * sin_a)
    end = shoulder_pos + fwd * d
    return elbow, end


def aim_bone_world(rig, pb_name, target_dir, up_hint):
    """Set a pose bone's rotation_quaternion so its +Y axis points along target_dir
    and its +Z axis aligns as closely as possible to up_hint (both in rig/world space)."""
    pb = rig.pose.bones[pb_name]
    y_axis = target_dir.normalized()
    z_proj = up_hint - y_axis * up_hint.dot(y_axis)
    if z_proj.length < 1e-5:
        z_proj = Vector((0, 0, 1)) - y_axis * y_axis.z
    z_axis = z_proj.normalized()
    x_axis = y_axis.cross(z_axis).normalized()
    z_axis = x_axis.cross(y_axis).normalized()
    # Desired 3x3 rotation matrix in armature space
    M_des = Matrix((x_axis, y_axis, z_axis)).transposed()

    # In Blender pose space:
    # M_pose_armature = M_parent_pose_armature @ M_rest_rel @ M_basis
    # where M_rest_rel = M_parent_rest.inv() @ M_bone_rest
    b = pb.bone
    if pb.parent:
        M_parent_pose = pb.parent.matrix.to_3x3()
        M_rest_rel = b.parent.matrix_local.to_3x3().inverted() @ b.matrix_local.to_3x3()
        M_base = M_parent_pose @ M_rest_rel
    else:
        M_base = b.matrix_local.to_3x3()

    M_local = M_base.inverted() @ M_des
    pb.rotation_mode = 'QUATERNION'
    pb.rotation_quaternion = M_local.to_quaternion()
    bpy.context.view_layer.update()


def set_bone_euler_delta(rig, pb_name, deg_xyz):
    pb = rig.pose.bones[pb_name]
    pb.rotation_mode = 'QUATERNION'
    pb.rotation_quaternion = Euler(tuple(math.radians(a) for a in deg_xyz), 'XYZ').to_quaternion()


def author_hip_fire_shoot():
    rig = bpy.data.objects["Marine_Rig"]
    shoot = bpy.data.actions["Shoot"]

    # Keep the leg/pelvis athletic stance from the original Shoot frame 0 (it has nice
    # grounded planted feet!), then adjust upper torso, head, arms, carbine, and cape
    # cleanly for an athletic, readable HIP-FIRE stance & rapid-fire recoil!
    if not rig.animation_data:
        rig.animation_data_create()
    rig.animation_data.use_nla = False
    rig.animation_data.action = shoot

    # Capture original lower-body stance at frame 0 (pelvis + legs) so feet stay planted on Z=0
    bpy.context.scene.frame_set(0)
    bpy.context.view_layer.update()
    lower_bones = [
        "root", "pelvis",
        "thigh.L", "cuisse.L", "shin.L", "foot.L", "toe.L", "poleyn.L", "tasset.L",
        "thigh.R", "cuisse.R", "shin.R", "foot.R", "toe.R", "poleyn.R", "tasset.R",
        "tabard.01", "tabard.02", "sword",
    ]
    saved_lower = {}
    for bn in lower_bones:
        pb = rig.pose.bones[bn]
        saved_lower[bn] = (pb.location.copy(), pb.rotation_quaternion.copy(), pb.scale.copy())

    # Clear all existing fcurves on Shoot so we write a super clean, pop-free action
    for fc in list(shoot.fcurves):
        shoot.fcurves.remove(fc)

    # Precompute bone lengths for exact IK
    len_uR = (rig.data.bones["upper_arm.R"].tail_local - rig.data.bones["upper_arm.R"].head_local).length
    len_fR = (rig.data.bones["forearm.R"].tail_local - rig.data.bones["forearm.R"].head_local).length
    len_uL = (rig.data.bones["upper_arm.L"].tail_local - rig.data.bones["upper_arm.L"].head_local).length
    len_fL = (rig.data.bones["forearm.L"].tail_local - rig.data.bones["forearm.L"].head_local).length

    # Compute exact hand.R-to-carbine rest offset in carbine local space so we place
    # the gun accurately relative to the right grip
    cb = rig.data.bones["carbine"]
    hr = rig.data.bones["hand.R"]
    cb_inv = cb.matrix_local.inverted()
    # Forend support grip (wrist target slightly left/below the under-barrel handguard at Y=+0.27)
    grip_local_L_palm = Vector((0.036, +0.280, +0.008))
    # Wrist sits ~0.055m back toward the left elbow from the palm
    grip_local_L_wrist_offset = Vector((+0.045, +0.015, -0.015))
    # Where hand.R head sits relative to carbine head in rest:
    hr_in_cb = cb_inv @ hr.head_local

    # Keyframe schedule across frames 0..10 (24 fps = 0.417 s)
    #   recoil_back (m), muzzle_pitch_deg (+up), torso_kick_deg, cape_kick_deg
    # Frame 0 & 10 identical for seamless rapid-fire looping and Godot _hold_aim().
    # Frame 5 = shot peak (matches shot_lead_time = 0.21 s).
    # Frame 6 = gun_sample_time = 0.25 s (nearly level forward for laser-true Godot aim_yaw!).
    schedule = [
        (0,  0.000,  0.0,  0.0,  0.0),
        (3, -0.010, -0.4, -0.8, -0.5),   # subtle brace into the trigger
        (5, +0.068, +3.6, +3.5, +4.0),   # crisp rapid-fire hip recoil peak!
        (6, +0.038, +1.3, +2.0, +6.0),   # quick recover (level forward for gun_sample_time)
        (8, +0.010, +0.2, +0.5, +2.5),   # settling
        (10, 0.000,  0.0,  0.0,  0.0),   # exact ready hip-fire stance
    ]

    all_bones = [pb.name for pb in rig.pose.bones]

    for (fr, recoil_y, pitch_deg, torso_kick, cape_kick) in schedule:
        bpy.context.scene.frame_set(fr)
        for pb in rig.pose.bones:
            pb.location = (0, 0, 0)
            pb.rotation_mode = 'QUATERNION'
            pb.rotation_quaternion = Quaternion((1, 0, 0, 0))
            pb.scale = (1, 1, 1)

        # Restore grounded planted lower-body stance
        for bn, (loc, quat, scl) in saved_lower.items():
            pb = rig.pose.bones[bn]
            pb.location = loc.copy()
            pb.rotation_quaternion = quat.copy()
            pb.scale = scl.copy()

        # Slightly more upright athletic stance than crouched shoulder-aim
        rig.pose.bones["pelvis"].location.z += 0.045

        # Upper torso: confident forward lean + ~28 deg right combat blading so left shoulder
        # comfortably reaches the forward handguard while right hip braces the stock!
        set_bone_euler_delta(rig, "spine.01", (5.5 - torso_kick * 0.45, -8.0, 0.0))
        set_bone_euler_delta(rig, "spine.02", (3.5 - torso_kick * 0.35, -10.0, 0.0))
        set_bone_euler_delta(rig, "spine.03", (2.0 - torso_kick * 0.25, -10.0, 0.0))

        # Head & neck upright, counter-rotated straight downrange (-Y) with face & visor open!
        set_bone_euler_delta(rig, "neck", (-5.0 + torso_kick * 0.3, +12.0, 0.0))
        set_bone_euler_delta(rig, "head", (-3.5 + torso_kick * 0.2, +15.0, 0.0))

        # Left clavicle reaches slightly forward-inward; right clavicle relaxes slightly back
        set_bone_euler_delta(rig, "clavicle.R", (-4.0, +4.0, -4.0))
        set_bone_euler_delta(rig, "clavicle.L", (+6.0, -10.0, +3.0))

        # Cape draped cleanly behind back with slight recoil ripple
        set_bone_euler_delta(rig, "cape.01", (-12.0 - cape_kick * 0.4, 0.0, 0.0))
        set_bone_euler_delta(rig, "cape.02", (-6.0 - cape_kick * 0.8, 0.0, 0.0))
        set_bone_euler_delta(rig, "cape.03", (-4.0 - cape_kick * 1.1, 0.0, 0.0))

        bpy.context.view_layer.update()

        # --- Solve desired world-space HIP-FIRE gun transform ---
        prad = math.radians(pitch_deg)
        gun_fwd = Vector((0.0, -math.cos(prad), math.sin(prad))).normalized()
        gun_up = Vector((0.0, math.sin(prad), math.cos(prad))).normalized()
        gun_right = gun_fwd.cross(gun_up).normalized()
        M_cb_des = Matrix((gun_right, gun_fwd, gun_up)).transposed()

        # Place carbine cleanly beside the front-right hip/waist (Z ~ 1.09 m, X ~ -0.17 m, Y ~ -0.24 m):
        # clears the abdomen ribs & belt completely while keeping a natural bent-elbow two-handed grip!
        cb_pos_des = Vector((-0.170, -0.240 + recoil_y, 1.095 + recoil_y * 0.14))
        p_grip_R = cb_pos_des + M_cb_des @ hr_in_cb

        # --- Solve RIGHT ARM 2-bone IK to pistol grip ---
        sh_R = rig.pose.bones["upper_arm.R"].head.copy()
        pole_R = Vector((-0.70, +0.70, -0.30)).normalized()
        elb_R, wrist_R = solve_two_bone_ik(sh_R, p_grip_R, len_uR, len_fR, pole_R)

        aim_bone_world(rig, "upper_arm.R", elb_R - sh_R, Vector((0, 0, 1)))
        aim_bone_world(rig, "forearm.R", wrist_R - elb_R, Vector((0, 0, 1)))
        # Keep hand.R naturally aligned along the forearm/pistol grip
        aim_bone_world(rig, "hand.R", gun_fwd, gun_up)

        # Orient `carbine` bone to exact M_cb_des (zero horizontal yaw error!)
        pb_cb = rig.pose.bones["carbine"]
        aim_bone_world(rig, "carbine", gun_fwd, gun_up)
        actual_cb_head = pb_cb.head.copy()
        actual_cb_mat = pb_cb.matrix.to_3x3()

        # Target left WRIST just beside/under the forward handguard so left fingers cup right under the rail!
        actual_palm_L = actual_cb_head + actual_cb_mat @ grip_local_L_palm
        actual_wrist_L = actual_palm_L + Vector((+0.055, +0.028, -0.018))

        # --- Solve LEFT ARM 2-bone IK directly onto the forward handguard! ---
        sh_L = rig.pose.bones["upper_arm.L"].head.copy()
        pole_L = Vector((+0.65, +0.20, -0.75)).normalized()
        elb_L, wrist_L = solve_two_bone_ik(sh_L, actual_wrist_L, len_uL, len_fL, pole_L)

        aim_bone_world(rig, "upper_arm.L", elb_L - sh_L, Vector((0, 0, 1)))
        aim_bone_world(rig, "forearm.L", wrist_L - elb_L, Vector((0, 0, 1)))
        # Aim left hand palm cleanly into the handguard grip point
        aim_bone_world(rig, "hand.L", (actual_palm_L - wrist_L).normalized(), gun_up)

        set_bone_euler_delta(rig, "pauldron.R", (0.0, 0.0, 0.0))
        set_bone_euler_delta(rig, "pauldron.L", (0.0, 0.0, 0.0))

        bpy.context.view_layer.update()

        for bn in all_bones:
            pb = rig.pose.bones[bn]
            pb.keyframe_insert(data_path="location", frame=fr)
            pb.keyframe_insert(data_path="rotation_quaternion", frame=fr)
            pb.keyframe_insert(data_path="scale", frame=fr)

        if fr in (0, 5, 6):
            pb_m = rig.pose.bones["muzzle"]
            mh = rig.matrix_world @ pb_m.head
            md = ((rig.matrix_world @ pb_m.tail) - mh).normalized()
            print(f"  Hip-fire f{fr:02d}: carbine_head=({actual_cb_head.x:+.3f},{actual_cb_head.y:+.3f},{actual_cb_head.z:+.3f}) "
                  f"muzzle=({mh.x:+.3f},{mh.y:+.3f},{mh.z:+.3f}) dir=({md.x:+.3f},{md.y:+.3f},{md.z:+.3f}) "
                  f"handL_err={(rig.pose.bones['hand.L'].head - actual_wrist_L).length:.4f}m")

    # Smooth bezier handles for crisp recoil feel
    for fc in shoot.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'
            kp.handle_left_type = 'AUTO_CLAMPED'
            kp.handle_right_type = 'AUTO_CLAMPED'

    # Keep NLA Shoot strip synced to frames 0..10 (1..11)
    for tr in rig.animation_data.nla_tracks:
        for st in tr.strips:
            if st.action == shoot:
                st.action_frame_start = 0.0
                st.action_frame_end = 10.0
                st.frame_start = 1.0
                st.frame_end = 11.0

    bpy.context.scene.frame_start = 0
    bpy.context.scene.frame_end = 10
    bpy.context.scene.frame_set(0)
    bpy.context.view_layer.update()
    print("Re-authored hip-fire Shoot action (frames 0..10).")


# ---------------------------------------------------------------------------
# 4. REPLACE CAPE WITH SPACE-KNIGHT POWER-PACK + SCULPTED DRAGON SHOULDER PLATE ARMOR
# ---------------------------------------------------------------------------
def add_dragon_gear(rig):
    """Replace the full back cape (`Cloth`) with:
    1. A sculpted warm-ivory, royal-blue & antique-brass Space-Knight Twin-Pod Power-Pack (`spine.03`),
       completely distinct from Questing Marine's glowing-amber capacitor pack and leaving Grail Sentinel
       as the sole full-caped/robed unit.
    2. Portrait-grade sculpted Azure Dragon Shoulder Plate Armor (`pauldron.L` & `pauldron.R`):
       - Old smooth generic pauldron domes & collarbone cape-clasp tubes surgically removed from `Armor`.
       - Overlapping scalloped 3-tier royal-blue, warm-ivory & antique-brass dragon-scale lames on both shoulders.
       - Left Hero Shoulder (`pauldron.L`): Chiseled 3D faceted Gilded-Brass & Royal-Blue Azure Dragon Head
         relief with swept-back ivory/brass horns, fierce brow ridges, glowing gold eyes, and dorsal neck-spines.
       - Right Shoulder (`pauldron.R`): Matching overlapping dragon-scale pauldron crowned with a swept
         3-blade royal-blue & brass dragon-wing crest fin."""

    # 4A. Remove the old full back `Cloth` cape completely!
    if "Cloth" in bpy.data.objects:
        bpy.data.objects.remove(bpy.data.objects["Cloth"], do_unlink=True)

    # 4B. Surgically remove old smooth `pauldron.L` / `pauldron.R` domes AND old collarbone cape-clasp studs from `Armor`
    armor = bpy.data.objects["Armor"]
    ame = armor.data
    pl_idx = armor.vertex_groups["pauldron.L"].index
    pr_idx = armor.vertex_groups["pauldron.R"].index
    pauldron_verts = set()
    for v in ame.vertices:
        for g in v.groups:
            if g.group in (pl_idx, pr_idx) and g.weight > 0.35:
                pauldron_verts.add(v.index)
                break

    abm = bmesh.new()
    abm.from_mesh(ame)
    abm.verts.ensure_lookup_table()
    abm.faces.ensure_lookup_table()
    del_a = []
    for f in abm.faces:
        mn = ame.materials[f.material_index].name if f.material_index < len(ame.materials) else ""
        c = f.calc_center_median()
        if any(v.index in pauldron_verts for v in f.verts):
            del_a.append(f)
            continue
        # Remove old round brass cape-clasp buttons & dark sockets on both collarbones
        if 0.145 < abs(c.x) < 0.275 and c.y < -0.090 and 1.420 < c.z < 1.545:
            if mn in ("Heraldic_Brass", "Recessed_Steel", "Satin_Silver"):
                del_a.append(f)
                continue
    bmesh.ops.delete(abm, geom=del_a, context='FACES')
    abm.to_mesh(ame)
    abm.free()
    ame.update()

    # 4C. Build `RoundTableGear` (Power-Pack Backpack + Dragon Shoulder Plate Armor)
    # Ensure a crisp warm-gold dragon eye emissive material exists
    eye_mat = bpy.data.materials.get("Dragon_Eye_Glow")
    if not eye_mat:
        eye_mat = bpy.data.materials.new("Dragon_Eye_Glow")
    eye_mat.use_nodes = True
    bsdf = next((n for n in eye_mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bsdf:
        bsdf.inputs['Base Color'].default_value = (0.18, 0.72, 1.0, 1.0)
        if 'Emission Color' in bsdf.inputs:
            bsdf.inputs['Emission Color'].default_value = (0.22, 0.78, 1.0, 1.0)
            bsdf.inputs['Emission Strength'].default_value = 2.2
        if 'Roughness' in bsdf.inputs:
            bsdf.inputs['Roughness'].default_value = 0.15

    gbm = bmesh.new()
    M_IVORY, M_BLUE, M_BRASS, M_DARK, M_SILVER, M_EYE = 0, 1, 2, 3, 4, 5

    def add_local_box(M_xform, loc, size, mat_idx, rot_deg=(0, 0, 0)):
        m = M_xform @ Matrix.Translation(Vector(loc)) @ Euler(tuple(math.radians(a) for a in rot_deg), 'XYZ').to_matrix().to_4x4()
        res = bmesh.ops.create_cube(gbm, size=1.0)
        sx, sy, sz = size
        for v in res["verts"]:
            v.co = m @ Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
        for f in {f for v in res["verts"] for f in v.link_faces}:
            f.material_index = mat_idx
            f.smooth = False

    def add_local_oct_loft(M_xform, sections, mat_idx, axis='Y'):
        """Loft chamfered octagonal rings along local Y (or Z/X) transformed by M_xform."""
        rings = []
        for (t, c1, c2, r1, r2, ch) in sections:
            c = min(ch, r1 * 0.82, r2 * 0.82)
            pts2 = [
                (c1 - r1 + c, c2 - r2), (c1 + r1 - c, c2 - r2),
                (c1 + r1, c2 - r2 + c), (c1 + r1, c2 + r2 - c),
                (c1 + r1 - c, c2 + r2), (c1 - r1 + c, c2 + r2),
                (c1 - r1, c2 + r2 - c), (c1 - r1, c2 - r2 + c),
            ]
            ring = []
            for (u, v) in pts2:
                if axis == 'Y':
                    p = Vector((u, t, v))
                elif axis == 'Z':
                    p = Vector((u, v, t))
                else:
                    p = Vector((t, u, v))
                ring.append(gbm.verts.new(M_xform @ p))
            rings.append(ring)
        for i in range(len(rings) - 1):
            r0, r1 = rings[i], rings[i + 1]
            for j in range(8):
                jn = (j + 1) % 8
                f = gbm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
                f.material_index = mat_idx
                f.smooth = False
        gbm.faces.new(list(reversed(rings[0]))).material_index = mat_idx
        gbm.faces.new(rings[-1]).material_index = mat_idx

    def add_local_cyl_x(M_xform, x0, x1, cy, cz, r0, r1, segs, mat_idx):
        rs, re = [], []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs + math.pi / segs
            ca, sa = math.cos(ang), math.sin(ang)
            rs.append(gbm.verts.new(M_xform @ Vector((x0, cy + ca * r0, cz + sa * r0))))
            re.append(gbm.verts.new(M_xform @ Vector((x1, cy + ca * r1, cz + sa * r1))))
        for i in range(segs):
            inext = (i + 1) % segs
            f = gbm.faces.new((rs[i], re[i], re[inext], rs[inext]))
            f.material_index = mat_idx
            f.smooth = False
        gbm.faces.new(rs).material_index = mat_idx
        gbm.faces.new(list(reversed(re))).material_index = mat_idx

    # ------------------------------------------------------------------
    # PART 1: SPACE-KNIGHT IVORY, ROYAL-BLUE & BRASS TWIN-POD BACKPACK (`spine.03`)
    # ------------------------------------------------------------------
    M_bp = Matrix.Identity(4)
    # Central chamfered warm-ivory armored power-pack torso housing (Y = +0.16..+0.33, Z = 1.24..1.58)
    add_local_oct_loft(M_bp, [
        (1.235, 0.0, 0.228, 0.098, 0.072, 0.024),
        (1.295, 0.0, 0.242, 0.118, 0.088, 0.028),
        (1.515, 0.0, 0.246, 0.118, 0.088, 0.028),
        (1.575, 0.0, 0.232, 0.095, 0.070, 0.024),
    ], M_IVORY, axis='Z')

    # Recessed Royal-Blue Heraldic Spine Panel + Antique-Brass Frame on back face
    add_local_box(M_bp, (0.0, 0.334, 1.408), (0.128, 0.018, 0.205), M_BRASS)
    add_local_box(M_bp, (0.0, 0.340, 1.408), (0.104, 0.014, 0.180), M_BLUE)
    # Sculpted Brass 8-Ray Arthurian Starburst Emblem centered on backpack!
    v_sb_apex = gbm.verts.new((0.0, 0.358, 1.412))
    for (rx, rz, rw) in [
        (0.0, +0.068, 0.010), (0.0, -0.068, 0.010),
        (-0.044, 0.0, 0.009), (+0.044, 0.0, 0.009),
        (-0.028, +0.032, 0.006), (+0.028, +0.032, 0.006),
        (-0.028, -0.032, 0.006), (+0.028, -0.032, 0.006),
    ]:
        rl = math.hypot(rx, rz)
        nx, nz = -rz / rl, rx / rl
        vt = gbm.verts.new((rx, 0.348, 1.412 + rz))
        v1 = gbm.verts.new((nx * rw, 0.348, 1.412 + nz * rw))
        v2 = gbm.verts.new((-nx * rw, 0.348, 1.412 - nz * rw))
        for tri in ((v_sb_apex, v1, vt), (v_sb_apex, vt, v2)):
            f = gbm.faces.new(tri)
            f.material_index = M_BRASS
            f.smooth = False

    # Upper cooling vent grille dome on top of backpack (Z = 1.56..1.61)
    add_local_box(M_bp, (0.0, 0.236, 1.584), (0.135, 0.090, 0.036), M_DARK, (10, 0, 0))
    for gx in (-0.042, 0.0, +0.042):
        add_local_box(M_bp, (gx, 0.238, 1.602), (0.018, 0.072, 0.014), M_BRASS, (10, 0, 0))

    # Signature Twin Rounded-Octagonal Space-Knight Stabilizer Vent Pods (peeking cleanly behind shoulders!)
    for side in (-1.0, +1.0):
        M_pod = (
            Matrix.Translation(Vector((side * 0.142, 0.236, 1.512)))
            @ Euler((math.radians(-6), side * math.radians(16), side * math.radians(-10)), 'XYZ').to_matrix().to_4x4()
        )
        # Arm stalk connecting main pack to pod
        add_local_cyl_x(M_pod, -side * 0.055 if side > 0 else 0.005, 0.005 if side > 0 else -side * 0.055,
                        0.0, 0.0, 0.034, 0.038, 8, M_DARK)
        # Main faceted rounded warm-ivory stabilizer orb/drum!
        x_in, x_out = (0.00, 0.075) if side > 0 else (-0.075, 0.00)
        add_local_cyl_x(M_pod, x_in, x_out, 0.0, 0.0, 0.068, 0.064, 10, M_IVORY)
        # Crisp antique-brass collar ring around the ivory pod
        xm0, xm1 = (0.022, 0.044) if side > 0 else (-0.044, -0.022)
        add_local_cyl_x(M_pod, xm0, xm1, 0.0, 0.0, 0.073, 0.073, 10, M_BRASS)
        # Outer dark-steel recessed directional thruster nozzle cap!
        xe0, xe1 = (0.072, 0.088) if side > 0 else (-0.088, -0.072)
        add_local_cyl_x(M_pod, xe0, xe1, 0.0, 0.0, 0.050, 0.038, 10, M_DARK)
        # Lower twin exhaust thruster bells at bottom of backpack
        add_local_oct_loft(M_bp, [
            (1.192, side * 0.058, 0.238, 0.034, 0.034, 0.010),
            (1.242, side * 0.058, 0.238, 0.026, 0.026, 0.008),
        ], M_DARK, axis='Z')
        add_local_oct_loft(M_bp, [
            (1.224, side * 0.058, 0.238, 0.032, 0.032, 0.009),
            (1.242, side * 0.058, 0.238, 0.032, 0.032, 0.009),
        ], M_BRASS, axis='Z')

    # Clean upper-shoulder armored harness straps wrapping seamlessly from backpack over collar onto chest!
    for side in (-1.0, +1.0):
        # Top shoulder yoke strap bridging backpack to front upper chest
        add_local_box(M_bp, (side * 0.122, 0.085, 1.545), (0.044, 0.210, 0.026), M_IVORY, (-10, 0, 0))
        add_local_box(M_bp, (side * 0.122, 0.085, 1.556), (0.026, 0.195, 0.012), M_BRASS, (-10, 0, 0))
        # Front harness strap descending cleanly to beveled brass pectoral buckle
        add_local_box(M_bp, (side * 0.128, -0.095, 1.515), (0.038, 0.085, 0.024), M_IVORY, (+48, 0, side * -8))
        add_local_box(M_bp, (side * 0.132, -0.142, 1.472), (0.038, 0.022, 0.036), M_BRASS, (-14, side * 14, side * -12))
        add_local_box(M_bp, (side * 0.134, -0.148, 1.472), (0.022, 0.014, 0.020), M_BLUE,  (-14, side * 14, side * -12))

    # ------------------------------------------------------------------
    # PART 2: PORTRAIT-GRADE SCULPTED DRAGON SHOULDER PLATE ARMOR (`pauldron.L` & `pauldron.R`)
    # Tight-hugging articulated dragon-scale lames (ZERO air gap!) + sculpted architectural
    # Azure Dragon Head & curved horns on Left Shoulder + swept Dragon-Wing Crest on Right Shoulder!
    # ------------------------------------------------------------------
    def add_dragon_pauldron(side):
        """side = +1.0 for LEFT hero Dragon-Head Pauldron, -1.0 for RIGHT Dragon-Wing Crest Pauldron."""
        # Hug the real shoulder ball tightly (`X = ±0.296, Z = 1.456`) so there is ZERO hollow gap!
        M_p = (
            Matrix.Translation(Vector((side * 0.296, -0.004, 1.456)))
            @ Euler((0.0, side * math.radians(-12), 0.0), 'XYZ').to_matrix().to_4x4()
        )

        # 2A. Upper Sculpted Dragon-Carapace Pauldron Dome (tight-hugging royal blue w/ thick beveled brass rim)
        # Wraps smoothly from outer-lower shoulder (-42 deg) all the way over the upper deltoid (+118 deg)!
        u_degs = [-42, -14, +16, +46, +76, +102, +120]
        y_vals = [-0.118, -0.084, -0.028, +0.028, +0.084, +0.118]
        po_g, pi_g = [], []
        for yi, yy in enumerate(y_vals):
            orow, irow = [], []
            sc = 0.86 if yi in (0, 5) else (0.96 if yi in (1, 4) else 1.02)
            for ui, deg in enumerate(u_degs):
                rad = math.radians(deg)
                # Raised architectural antique-brass outer trim ridge + subtle dorsal spine keel
                rim_flare = 0.010 if (yi in (0, 5) or ui in (0, 6)) else 0.0
                keel_bump = 0.010 if (yi in (2, 3) and ui in (2, 3, 4)) else 0.0
                # Slight scalloped dragon-scale flare along the bottom outer edge (`ui == 0`)
                scallop = 0.012 if (ui == 0 and yi in (1, 2, 3, 4)) else 0.0
                r_x = 0.100 * sc + rim_flare + keel_bump + scallop
                r_z = 0.094 * sc + rim_flare + keel_bump
                lx = side * (0.004 + math.cos(rad) * r_x)
                lz = +0.008 + math.sin(rad) * r_z
                orow.append(gbm.verts.new(M_p @ Vector((lx, yy, lz))))
                irow.append(gbm.verts.new(M_p @ Vector((lx - side * 0.016, yy, lz - 0.010))))
            po_g.append(orow)
            pi_g.append(irow)
        nr, nc = len(y_vals), len(u_degs)
        for r in range(nr - 1):
            for c in range(nc - 1):
                is_rim = (r == 0 or r == nr - 2 or c == 0 or c == nc - 2)
                mat_f = M_BRASS if is_rim else M_BLUE
                q_out = (po_g[r][c], po_g[r][c + 1], po_g[r + 1][c + 1], po_g[r + 1][c])
                q_in  = (pi_g[r][c + 1], pi_g[r][c], pi_g[r + 1][c], pi_g[r + 1][c + 1])
                if side < 0:
                    q_out = tuple(reversed(q_out))
                    q_in  = tuple(reversed(q_in))
                gbm.faces.new(q_out).material_index = mat_f
                gbm.faces.new(q_in).material_index = M_DARK
        # Solid beveled edge returns all around the carapace
        for c in range(nc - 1):
            q0 = (pi_g[0][c], pi_g[0][c + 1], po_g[0][c + 1], po_g[0][c])
            q1 = (po_g[-1][c], po_g[-1][c + 1], pi_g[-1][c + 1], pi_g[-1][c])
            if side < 0:
                q0, q1 = tuple(reversed(q0)), tuple(reversed(q1))
            gbm.faces.new(q0).material_index = M_IVORY
            gbm.faces.new(q1).material_index = M_IVORY
        for r in range(nr - 1):
            q0 = (po_g[r][0], pi_g[r][0], pi_g[r + 1][0], po_g[r + 1][0])
            q1 = (pi_g[r][-1], po_g[r][-1], po_g[r + 1][-1], pi_g[r + 1][-1])
            if side < 0:
                q0, q1 = tuple(reversed(q0)), tuple(reversed(q1))
            gbm.faces.new(q0).material_index = M_BRASS
            gbm.faces.new(q1).material_index = M_BRASS

        # 2B. Two Continuous Sculpted Overlapping Scalloped Dragon-Scale Lames wrapping tightly around the bicep!
        # Built as smooth curved armored tiers with bold pointed central dragon-scale crests (zero loose spiky fringe!)
        def add_curved_scale_lame(z_top, z_bot, r_top, r_bot, y_half, mat_plate, mat_edge):
            # 7 stations across front-to-back (-y_half..+y_half) with 3 crisp scalloped dragon-scale points!
            ys = [-y_half, -y_half * 0.65, -y_half * 0.32, 0.0, +y_half * 0.32, +y_half * 0.65, +y_half]
            # Scallop drop profile: peaks down cleanly at -0.65, 0.0, +0.65 (3 overlapping dragon scales!)
            sc_drop = [0.000, -0.022, -0.004, -0.028, -0.004, -0.022, 0.000]
            sc_push = [0.000, +0.010, +0.002, +0.014, +0.002, +0.010, 0.000]
            # 3 vertical rows: top tucked under upper plate -> mid scale bevel -> pointed brass lower tip
            row_defs = [
                (z_top,                 r_top,          0.0, 0.0),
                (0.55 * z_bot + 0.45 * z_top, r_bot + 0.005, 0.4, 0.8),
                (z_bot,                 r_bot,          1.0, 1.0),
            ]
            lo_g, li_g = [], []
            for (zz, rr, drop_f, push_f) in row_defs:
                orow, irow = [], []
                for idx, yy in enumerate(ys):
                    # Curve tightly around the round bicep cross-section!
                    t_norm = yy / y_half  # -1..+1
                    ang = t_norm * math.radians(52)
                    lx = side * (math.cos(ang) * (rr + sc_push[idx] * push_f))
                    ly = math.sin(ang) * (y_half * 1.18)
                    lz = zz + sc_drop[idx] * drop_f
                    orow.append(gbm.verts.new(M_p @ Vector((lx, ly, lz))))
                    irow.append(gbm.verts.new(M_p @ Vector((lx - side * 0.014, ly * 0.94, lz + 0.004))))
                lo_g.append(orow); li_g.append(irow)
            for r in range(2):
                m_tier = mat_plate if r == 0 else mat_edge
                for c in range(len(ys) - 1):
                    q_o = (lo_g[r][c], lo_g[r][c + 1], lo_g[r + 1][c + 1], lo_g[r + 1][c])
                    q_i = (li_g[r][c + 1], li_g[r][c], li_g[r + 1][c], li_g[r + 1][c + 1])
                    if side < 0:
                        q_o, q_i = tuple(reversed(q_o)), tuple(reversed(q_i))
                    gbm.faces.new(q_o).material_index = m_tier
                    gbm.faces.new(q_i).material_index = M_DARK
            for c in range(len(ys) - 1):
                qb = (lo_g[-1][c], lo_g[-1][c + 1], li_g[-1][c + 1], li_g[-1][c])
                if side < 0:
                    qb = tuple(reversed(qb))
                gbm.faces.new(qb).material_index = mat_edge

        # Upper scalloped dragon-scale lame (Royal Blue w/ beveled Antique Brass scalloped rim)
        add_curved_scale_lame(z_top=-0.036, z_bot=-0.088, r_top=0.098, r_bot=0.108, y_half=0.096, mat_plate=M_BLUE,  mat_edge=M_BRASS)
        # Lower scalloped dragon-scale lame (Warm Ivory w/ beveled Antique Brass scalloped rim)
        add_curved_scale_lame(z_top=-0.072, z_bot=-0.122, r_top=0.094, r_bot=0.104, y_half=0.082, mat_plate=M_IVORY, mat_edge=M_BRASS)

        # 2C. HERO SCULPTED DRAGON CRESTS INTEGRATED INTO THE PAULDRON CARAPACE!
        if side > 0:
            # === LEFT HERO SHOULDER (`pauldron.L`): INTEGRATED CHISELED AZURE DRAGON HEAD & SHORT CURVED HORNS! ===
            # Sits snugly across the front-upper crown of the left pauldron dome (facing boldly forward-outward!)
            M_dh = (
                M_p
                @ Matrix.Translation(Vector((+0.072, -0.022, +0.068)))
                @ Euler((math.radians(-14), math.radians(+22), math.radians(-16)), 'XYZ').to_matrix().to_4x4()
            )
            # Bold chiseled Antique-Brass Dragon Skull & Snout Prow curving cleanly down the front brow!
            add_local_oct_loft(M_dh, [
                (+0.078, 0.000, +0.004, 0.044, 0.034, 0.014),  # wide rear armored skull seated flush into dome
                (+0.028, 0.000, +0.018, 0.052, 0.042, 0.016),  # broad fierce brow ridge
                (-0.028, 0.000, +0.008, 0.036, 0.030, 0.012),  # chiseled snout bridge
                (-0.076, 0.000, -0.004, 0.024, 0.020, 0.008),  # flared armored dragon nostrils
                (-0.098, 0.000, -0.014, 0.010, 0.012, 0.004),  # hooked dragon prow tip!
            ], M_BRASS, axis='Y')
            # Royal-Blue inlaid faceted crown crest running down the dragon's skull bridge
            add_local_oct_loft(M_dh, [
                (+0.072, 0.000, +0.026, 0.026, 0.016, 0.007),
                (+0.018, 0.000, +0.038, 0.030, 0.018, 0.008),
                (-0.048, 0.000, +0.020, 0.016, 0.012, 0.005),
            ], M_BLUE, axis='Y')
            # Sculpted dark-steel lower dragon jaw & cheek guard tucked tightly under snout
            add_local_oct_loft(M_dh, [
                (+0.048, 0.000, -0.020, 0.032, 0.014, 0.005),
                (-0.032, 0.000, -0.026, 0.022, 0.012, 0.005),
                (-0.074, 0.000, -0.024, 0.012, 0.009, 0.004),
            ], M_DARK, axis='Y')
            # Fierce Brass Brow Ridges + Glowing Azure Dragon Eyes + Architectural Thick Curved Horns!
            for es in (-1.0, +1.0):
                # Chiseled brass brow crest
                add_local_box(M_dh, (es * 0.040, +0.010, +0.026), (0.022, 0.052, 0.016), M_BRASS, (-12, es * 18, es * -10))
                # Glowing Azure Dragon eye slit right under the brow!
                add_local_box(M_dh, (es * 0.040, +0.002, +0.012), (0.014, 0.026, 0.011), M_EYE, (-8, 0, es * -14))
                # Chunky, regal, swept-back Warm-Ivory & Brass Dragon Horns (compact ~9.5 cm architectural curve!)
                add_local_oct_loft(M_dh, [
                    (+0.032, es * 0.026, +0.030, 0.019, 0.018, 0.006),  # solid brass horn collar base
                    (+0.064, es * 0.038, +0.054, 0.016, 0.015, 0.005),
                ], M_BRASS, axis='Y')
                add_local_oct_loft(M_dh, [
                    (+0.060, es * 0.037, +0.052, 0.015, 0.014, 0.005),  # thick warm-ivory curved horn shaft
                    (+0.102, es * 0.048, +0.076, 0.011, 0.010, 0.004),
                    (+0.138, es * 0.052, +0.088, 0.004, 0.004, 0.001),  # clean tapered dragon horn tip!
                ], M_IVORY, axis='Y')

            # 3 Chunky Serrated Brass Dorsal Neck-Ridges sweeping along the back crown of the left pauldron
            for (sy, sz, h) in ((+0.042, +0.104, 0.034), (+0.076, +0.092, 0.030), (+0.106, +0.072, 0.026)):
                add_local_box(M_p, (+0.048, sy, sz), (0.020, 0.032, h), M_BRASS, (-26, +18, 0))
        else:
            # === RIGHT SHOULDER (`pauldron.R`): SCULPTED SWEPT 3-TIER AZURE DRAGON-WING CREST! ===
            # Thick, architectural overlapping dragon-wing armor plates hugging & flaring cleanly back-upward
            # from the right pauldron crown (balanced silhouette echoing the left dragon horns, zero skinny needles!)
            M_dw = (
                M_p
                @ Matrix.Translation(Vector((-0.062, -0.008, +0.082)))
                @ Euler((math.radians(-16), math.radians(-24), math.radians(+12)), 'XYZ').to_matrix().to_4x4()
            )
            # Bold central antique-brass leading wing-spar spine curving up and back
            add_local_oct_loft(M_dw, [
                (-0.086, 0.000, -0.010, 0.020, 0.018, 0.006),
                (-0.015, 0.000, +0.022, 0.024, 0.022, 0.007),
                (+0.062, 0.000, +0.046, 0.018, 0.016, 0.006),
                (+0.125, 0.000, +0.058, 0.006, 0.006, 0.002),
            ], M_BRASS, axis='Y')
            # 3 Sculpted overlapping royal-blue & ivory beveled dragon-wing armor feathers fanning cleanly back!
            for (wy, wz, wlen, wthick, wmat) in (
                (-0.020, +0.014, 0.128, 0.024, M_BLUE),
                (+0.025, +0.004, 0.122, 0.022, M_IVORY),
                (+0.064, -0.012, 0.108, 0.020, M_BLUE),
            ):
                add_local_oct_loft(M_dw, [
                    (wy - 0.015, +0.004, wz,        0.014, wthick,       0.005),
                    (wy + 0.045, -0.010, wz + 0.020, 0.012, wthick * 0.9, 0.004),
                    (wy + wlen,  -0.022, wz + 0.036, 0.004, 0.006,        0.002),
                ], wmat, axis='Y')
            # Crisp small antique-brass dragon crest claw boss on the front crown of right pauldron
            add_local_oct_loft(M_dw, [
                (-0.060, 0.000, +0.008, 0.022, 0.018, 0.006),
                (-0.098, 0.000, -0.004, 0.012, 0.012, 0.004),
            ], M_BRASS, axis='Y')

    gbm.verts.ensure_lookup_table()
    n_bp_verts = len(gbm.verts)

    add_dragon_pauldron(+1.0)
    gbm.verts.ensure_lookup_table()
    n_pL_verts = len(gbm.verts)

    add_dragon_pauldron(-1.0)
    gbm.verts.ensure_lookup_table()
    n_tot_verts = len(gbm.verts)

    # Record exact part ownership directly in a bmesh deform layer BEFORE to_mesh()!
    dvert_lay = gbm.verts.layers.deform.verify()
    # Group indices: 0 = spine.03, 1 = pauldron.L, 2 = pauldron.R
    for idx, v in enumerate(gbm.verts):
        if idx < n_bp_verts:
            v[dvert_lay][0] = 1.0
        elif idx < n_pL_verts:
            v[dvert_lay][1] = 1.0
        else:
            v[dvert_lay][2] = 1.0

    for f in gbm.faces:
        f.smooth = False
    bmesh.ops.recalc_face_normals(gbm, faces=gbm.faces)

    if "RoundTableGear" in bpy.data.objects:
        bpy.data.objects.remove(bpy.data.objects["RoundTableGear"], do_unlink=True)
    gme = bpy.data.meshes.new("RoundTableGear")
    gbm.to_mesh(gme)
    gbm.free()
    gme.update()

    gobj = bpy.data.objects.new("RoundTableGear", gme)
    bpy.context.scene.collection.objects.link(gobj)
    gobj.parent = rig
    for mname in ("Ivory_Armor", "team_color", "Heraldic_Brass", "Recessed_Steel", "Satin_Silver", "Dragon_Eye_Glow"):
        gobj.data.materials.append(bpy.data.materials[mname])

    mod = gobj.modifiers.new("Armature", 'ARMATURE')
    mod.object = rig
    gobj.vertex_groups.new(name="spine.03")    # index 0
    gobj.vertex_groups.new(name="pauldron.L")  # index 1
    gobj.vertex_groups.new(name="pauldron.R")  # index 2

    print("PASS 4 complete: Replaced Cape with Space-Knight Twin-Pod Power-Pack + Sculpted Dragon Shoulder Plate Armor.")


def main():
    bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)
    rig = bpy.data.objects["Marine_Rig"]
    upgrade_head_visor()
    upgrade_rifle()
    add_dragon_gear(rig)
    author_hip_fire_shoot()

    # Keep active action on Shoot frame 0 (or bind pose) cleanly framed in Material Preview
    rig.animation_data.use_nla = False
    rig.animation_data.action = bpy.data.actions["Shoot"]
    bpy.context.scene.frame_set(0)

    bpy.ops.object.select_all(action='DESELECT')
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig

    if bpy.context.window_manager:
        for win in bpy.context.window_manager.windows:
            if win.screen:
                for area in win.screen.areas:
                    if area.type == 'VIEW_3D':
                        for sp in area.spaces:
                            if sp.type == 'VIEW_3D':
                                sp.shading.type = 'MATERIAL'
                                sp.overlay.show_bones = False
                                r3d = sp.region_3d
                                if r3d:
                                    target = Vector((0.0, 0.0, 1.12))
                                    eye = Vector((1.85, -2.55, 1.72))
                                    r3d.view_location = target
                                    r3d.view_distance = (eye - target).length
                                    r3d.view_rotation = (target - eye).normalized().to_track_quat('-Z', 'Y')
                                    r3d.view_perspective = 'PERSP'
                                    r3d.update()
                                    area.tag_redraw()
                    elif area.type == 'DOPESHEET_EDITOR':
                        for sp in area.spaces:
                            if sp.type == 'DOPESHEET_EDITOR':
                                sp.mode = 'ACTION'

    bpy.ops.wm.save_as_mainfile(filepath=DST_BLEND)
    print(f"SAVED upgraded RoundTableMarine.blend -> {DST_BLEND}")


if __name__ == "__main__":
    main()
