"""Portrait-grade rebuild of QuestingMarine.blend (Pass 2 — Portrait & Concept Polish):
- Headpiece (Option B): Swept Gothic Sallet Helmet in deep charcoal-gunmetal steel,
  royal-blue crown stripe, dramatically peaked warm-ivory beveled V-prow brow visor,
  deeply recessed smoked copper-amber panoramic visor (with crisp dark bezel frame),
  chiseled dark lower bevor with central chin keel, sweeping flared gothic neck
  tailguard w/ narrow ivory edge trim, and left-temple brass/amber telemetry antenna fin.
- Body (Original Tournament Lancer concept): Deep charcoal-gunmetal plate armor with
  warm aged-ivory chest plackart, right aiming pauldron rim, knee cops & boot toe-caps;
  sculpted recessed glowing fiery-amber chest core, clavicle & rib vents; royal-blue
  gothic V-collar gorget trim; ZERO-clipping high-mounted faceted royal-blue & brass/ivory
  left-shoulder Jousting Tilting-Guard (old bulky pauldron.L/R shells cleanly replaced!);
  angular back-mounted Amber Capacitor Backpack w/ fiery amber cells & tight dorsal conduit.
- Weapon (Portrait-grade Anti-Armour Lance-Rifle): Beveled warm-ivory & dark-gunmetal
  receiver w/ royal-blue/brass heraldic side inlays, brass optical sniper scope w/ turret
  dials & glowing amber lenses, under-slung amber capacitor mag + aligned pistol grip &
  foregrip shroud, sculpted octagonal fiery-amber accelerator barrel wrapped in 7 protruding
  dark-steel/brass cooling fin rings, twin faceted jousting lance blade prongs + dual-layer
  translucent fiery-amber `Lance_Muzzle_Flash`.
- Animations: Preserves Rest & Run cleanly; upgraded weighted heavy anti-armour braced
  recoil `Shoot` (0..16 @ 24 fps, exact Rest f0 aim at f0 & f16 for Godot alignment).
"""

import bpy
import bmesh
import math
from mathutils import Vector, Matrix, Quaternion, Euler

import sys
from pathlib import Path

# The upgrade starts from the model as it was before it (main at 0cf1d63) and saves over the working file beside
# this script. Pass the starting file after `--`, for example taken from git history:
#   git show 0cf1d63:Blender/Characters/QuestingMarine/QuestingMarine.blend > %TEMP%/QuestingMarine_before.blend
#   blender -b -P Blender/Characters/QuestingMarine/upgrade_questing_marine.py -- %TEMP%/QuestingMarine_before.blend
# Running it on the upgraded file itself would build the new parts twice.
SRC_BLEND = sys.argv[sys.argv.index("--")+1] if "--" in sys.argv else sys.exit("Pass the pre-upgrade .blend after --")
DST_BLEND = str(Path(__file__).resolve().with_name("QuestingMarine.blend"))


# ---------------------------------------------------------------------------
# Material & Mesh Helpers
# ---------------------------------------------------------------------------
def set_pbr(mat_name, base_rgb, met=0.45, rough=0.42, emit_rgb=None, emit_str=0.0):
    mat = bpy.data.materials.get(mat_name)
    if not mat:
        mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    bsdf = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not bsdf:
        return mat
    bsdf.inputs['Base Color'].default_value = (*base_rgb, 1.0)
    if 'Metallic' in bsdf.inputs:
        bsdf.inputs['Metallic'].default_value = met
    if 'Roughness' in bsdf.inputs:
        bsdf.inputs['Roughness'].default_value = rough
    if emit_rgb is not None and 'Emission Color' in bsdf.inputs:
        bsdf.inputs['Emission Color'].default_value = (*emit_rgb, 1.0)
        bsdf.inputs['Emission Strength'].default_value = emit_str
    return mat


def make_translucent_energy_mat(mat_name, emit_rgb, strength, alpha_fac=0.55):
    """glTF-2.0 & Blender 4.5 EEVEE Next compatible translucent emissive material."""
    mat = bpy.data.materials.get(mat_name)
    if not mat:
        mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Base Color'].default_value = (*emit_rgb, 1.0)
    if 'Metallic' in bsdf.inputs:
        bsdf.inputs['Metallic'].default_value = 0.0
    if 'Roughness' in bsdf.inputs:
        bsdf.inputs['Roughness'].default_value = 0.95
    if 'Alpha' in bsdf.inputs:
        bsdf.inputs['Alpha'].default_value = alpha_fac
    if 'Emission Color' in bsdf.inputs:
        bsdf.inputs['Emission Color'].default_value = (*emit_rgb, 1.0)
        bsdf.inputs['Emission Strength'].default_value = strength
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    if hasattr(mat, 'surface_render_method'):
        mat.surface_render_method = 'BLENDED'
    if hasattr(mat, 'blend_method'):
        mat.blend_method = 'BLEND'
    mat.use_backface_culling = False
    return mat


def ensure_mat_slot(obj, mat_name):
    mat = bpy.data.materials[mat_name]
    for i, m in enumerate(obj.data.materials):
        if m == mat:
            return i
    obj.data.materials.append(mat)
    return len(obj.data.materials) - 1


def add_box(bm, center, size, mat_idx, rot_euler=(0, 0, 0)):
    m = Matrix.Translation(Vector(center)) @ Euler(rot_euler, 'XYZ').to_matrix().to_4x4()
    res = bmesh.ops.create_cube(bm, size=1.0)
    verts = res["verts"]
    sx, sy, sz = size
    for v in verts:
        v.co = m @ Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
    for f in {f for v in verts for f in v.link_faces}:
        f.material_index = mat_idx
        f.smooth = False
    return verts


def add_lathe(bm, center_xy, profile_rz, segs, mat_idx, phase=None, cap_bot=True, cap_top=True):
    cx, cy = center_xy
    if phase is None:
        phase = math.pi / segs
    rings = []
    for (r, z) in profile_rz:
        ring = []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs + phase
            ring.append(bm.verts.new((cx + math.cos(ang) * r, cy + math.sin(ang) * r, z)))
        rings.append(ring)
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for i in range(segs):
            inext = (i + 1) % segs
            f = bm.faces.new((r0[i], r0[inext], r1[inext], r1[i]))
            f.material_index = mat_idx
            f.smooth = False
    if cap_bot:
        bm.faces.new(list(reversed(rings[0]))).material_index = mat_idx
    if cap_top:
        bm.faces.new(rings[-1]).material_index = mat_idx
    return rings


def add_octagonal_loft_y(bm, sections, mat_idx, cap_start=True, cap_end=True):
    """Loft chamfered-octagonal cross sections (y, cx, cz, rx, rz, ch) along +Y."""
    rings = []
    for (y, cx, cz, rx, rz, ch) in sections:
        c = min(ch, rx * 0.85, rz * 0.85)
        pts = [
            (cx - rx + c, y, cz - rz), (cx + rx - c, y, cz - rz),
            (cx + rx,     y, cz - rz + c), (cx + rx,     y, cz + rz - c),
            (cx + rx - c, y, cz + rz), (cx - rx + c, y, cz + rz),
            (cx - rx,     y, cz + rz - c), (cx - rx,     y, cz - rz + c),
        ]
        rings.append([bm.verts.new(p) for p in pts])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(8):
            jn = (j + 1) % 8
            f = bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
            f.material_index = mat_idx
            f.smooth = False
    if cap_start:
        bm.faces.new(list(reversed(rings[0]))).material_index = mat_idx
    if cap_end:
        bm.faces.new(rings[-1]).material_index = mat_idx
    return rings


def add_cyl_y(bm, cx, y0, y1, cz, r0, r1, segs, mat_idx, cap_s=True, cap_e=True):
    rs, re = [], []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs + math.pi / segs
        ca, sa = math.cos(ang), math.sin(ang)
        rs.append(bm.verts.new((cx + ca * r0, y0, cz + sa * r0)))
        re.append(bm.verts.new((cx + ca * r1, y1, cz + sa * r1)))
    for i in range(segs):
        inext = (i + 1) % segs
        f = bm.faces.new((rs[i], rs[inext], re[inext], re[i]))
        f.material_index = mat_idx
        f.smooth = False
    if cap_s:
        bm.faces.new(list(reversed(rs))).material_index = mat_idx
    if cap_e:
        bm.faces.new(re).material_index = mat_idx


def add_cyl_x(bm, x0, x1, cy, cz, r0, r1, segs, mat_idx):
    rs, re = [], []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs + math.pi / segs
        ca, sa = math.cos(ang), math.sin(ang)
        rs.append(bm.verts.new((x0, cy + ca * r0, cz + sa * r0)))
        re.append(bm.verts.new((x1, cy + ca * r1, cz + sa * r1)))
    for i in range(segs):
        inext = (i + 1) % segs
        f = bm.faces.new((rs[i], re[i], re[inext], rs[inext]))
        f.material_index = mat_idx
        f.smooth = False
    bm.faces.new(rs).material_index = mat_idx
    bm.faces.new(list(reversed(re))).material_index = mat_idx


def make_rigged_object(name, rig, bm, materials, bone_weights_fn):
    if name in bpy.data.objects:
        bpy.data.objects.remove(bpy.data.objects[name], do_unlink=True)
    me = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.update()

    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = rig
    for mname in materials:
        obj.data.materials.append(bpy.data.materials[mname])

    mod = obj.modifiers.new("Armature", 'ARMATURE')
    mod.object = rig

    vg_cache = {}
    def get_vg(bname):
        if bname not in vg_cache:
            vg_cache[bname] = obj.vertex_groups.new(name=bname)
        return vg_cache[bname]

    for v in me.vertices:
        weights = bone_weights_fn(v.co)
        for bname, w in weights.items():
            if w > 0.0001:
                get_vg(bname).add([v.index], w, 'REPLACE')
    return obj


# ---------------------------------------------------------------------------
# 0. SETUP CALIBRATED PALETTE (AgX-SAFE RICH AMBER + DEEP GUNMETAL + WARM IVORY)
# ---------------------------------------------------------------------------
def setup_palette_and_bones(rig):
    # Calibrated specifically to read richly in BOTH Blender 4.5 AgX Material Preview AND Godot!
    set_pbr("Ivory_Armor", (0.85, 0.77, 0.60), met=0.08, rough=0.44)            # Warm aged bone-ivory
    set_pbr("Satin_Silver", (0.145, 0.155, 0.175), met=0.38, rough=0.40)        # Deep charcoal-gunmetal plate
    set_pbr("Recessed_Steel", (0.075, 0.080, 0.095), met=0.42, rough=0.44)      # Shadow gunmetal bezel/trim
    set_pbr("Heraldic_Brass", (0.76, 0.50, 0.15), met=0.64, rough=0.33)         # Warm antique tournament brass
    set_pbr("Flexible_Undersuit", (0.055, 0.058, 0.068), met=0.10, rough=0.68)  # Matte charcoal undersuit
    set_pbr("Graphite_Gambeson", (0.095, 0.100, 0.115), met=0.22, rough=0.52)   # Dark gunmetal backing plate
    set_pbr("Charcoal_Arming_Breeches", (0.075, 0.078, 0.090), met=0.14, rough=0.62)
    set_pbr("Harness_Leather", (0.14, 0.09, 0.055), met=0.05, rough=0.58)
    # Rich smoked dark copper-amber ballistic visor (exact Option B moody bronze-amber glass!)
    set_pbr("Questing_Amber_Visor", (0.24, 0.065, 0.006), met=0.62, rough=0.11,
            emit_rgb=(1.0, 0.24, 0.008), emit_str=0.68)
    # Saturated molten fiery amber-orange energy core (vivid amber under AgX, zero cream wash-out!)
    set_pbr("Questing_Amber_Core", (0.95, 0.28, 0.01), met=0.04, rough=0.20,
            emit_rgb=(1.0, 0.28, 0.01), emit_str=1.95)
    # Dual-layer translucent lance muzzle flash materials
    make_translucent_energy_mat("Lance_Flash_Outer", (1.0, 0.30, 0.015), 2.5, alpha_fac=0.46)
    make_translucent_energy_mat("Lance_Flash_Core",  (1.0, 0.62, 0.10),  3.4, alpha_fac=0.76)

    # Add MuzzleGlint bone cleanly under `muzzle`
    rig.hide_viewport = False
    rig.hide_set(False)
    bpy.ops.object.select_all(action='DESELECT')
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    with bpy.context.temp_override(object=rig, active_object=rig, selected_objects=[rig]):
        bpy.ops.object.mode_set(mode='EDIT')
        ebs = rig.data.edit_bones
        if "MuzzleGlint" not in ebs:
            mb = ebs["muzzle"]
            eb = ebs.new("MuzzleGlint")
            eb.parent = mb
            eb.head = mb.head.copy()
            eb.tail = mb.head + (mb.tail - mb.head).normalized() * 0.35
            eb.roll = mb.roll
            eb.use_connect = False
        bpy.ops.object.mode_set(mode='OBJECT')


# ---------------------------------------------------------------------------
# PASS 1: OPTION B — PORTRAIT-GRADE SWEPT GOTHIC SALLET HELM + TAILGUARD + FIN
# ---------------------------------------------------------------------------
def build_option_b_sallet_head(rig):
    """Faithful close-up portrait match to Option B (center bust of user's reference):
    - Deep charcoal-gunmetal faceted sallet dome w/ crisp royal-blue center stripe
    - Dramatically V-peaked warm-ivory sculpted brow visor plate (`^` peak up into blue stripe)
    - Deeply recessed smoked copper-amber panoramic visor w/ crisp dark-steel frame bezel
    - Chiseled dark lower bevor w/ central prow keel & stepped armored chin hugging gorget
    - Sleek flaring swept-back gothic neck tailguard w/ crisp narrow warm-ivory edge rim
    - Faceted brass temple hubs & tall brass/amber telemetry antenna fin on LEFT temple (+X)."""

    head = bpy.data.objects["Head"]
    m_gun   = ensure_mat_slot(head, "Satin_Silver")
    m_dark  = ensure_mat_slot(head, "Recessed_Steel")
    m_under = ensure_mat_slot(head, "Flexible_Undersuit")
    m_ivory = ensure_mat_slot(head, "Ivory_Armor")
    m_blue  = ensure_mat_slot(head, "team_color")
    m_brass = ensure_mat_slot(head, "Heraldic_Brass")
    m_visor = ensure_mat_slot(head, "Questing_Amber_Visor")
    m_amber = ensure_mat_slot(head, "Questing_Amber_Core")

    bm = bmesh.new()

    # 1A. Ribbed dark undersuit neck seal (Z = 1.54..1.71)
    add_lathe(bm, (0.0, 0.005), [
        (0.094, 1.545), (0.086, 1.578), (0.090, 1.600), (0.082, 1.622),
        (0.086, 1.644), (0.080, 1.668), (0.088, 1.710),
    ], 12, m_under)

    # 1B. Upper Sallet Skull Dome (Z = 1.798..1.936) w/ Royal-Blue Center Crest Stripe!
    ang_degs = [-180, -156, -132, -106, -80, -54, -30, -13, 0, 13, 30, 54, 80, 106, 132, 156]
    na = len(ang_degs)
    dome_rows = [
        # (z, rx, ry, y_off, prow_y)
        (1.798, 0.136, 0.144, +0.004, 0.015),  # 0: lower skull rim tucked cleanly under brow
        (1.842, 0.137, 0.145, +0.006, 0.014),  # 1: upper brow curve
        (1.884, 0.120, 0.131, +0.008, 0.008),  # 2: temple taper
        (1.916, 0.084, 0.094, +0.008, 0.004),  # 3: upper crown
        (1.934, 0.028, 0.036, +0.008, 0.000),  # 4: apex cap
    ]
    d_grid = []
    for (z, rx, ry, yoff, prow) in dome_rows:
        row = []
        for deg in ang_degs:
            rad = math.radians(deg)
            sx, cz = math.sin(rad), math.cos(rad)
            fr = max(0.0, cz)
            x = sx * rx
            y = yoff - (cz * ry + prow * (fr ** 2.0))
            row.append(bm.verts.new((x, y, z)))
        d_grid.append(row)
    for r in range(len(dome_rows) - 1):
        for c in range(na):
            cn = (c + 1) % na
            is_stripe = (
                (abs(ang_degs[c]) <= 13 and abs(ang_degs[cn]) <= 13) or
                (abs(ang_degs[c]) >= 156 and abs(ang_degs[cn]) >= 156)
            )
            f = bm.faces.new((d_grid[r][c], d_grid[r][cn], d_grid[r + 1][cn], d_grid[r + 1][c]))
            f.material_index = m_blue if is_stripe else m_gun
            f.smooth = False
    bm.faces.new(d_grid[-1]).material_index = m_blue

    # 1C. HERO FEATURE: Dramatically V-Peaked Warm-Ivory Brow Visor Plate (Exact Option B!)
    # Sweeps cleanly from ear pivots (-96..+96 deg) up to a sharp gothic `^` center peak!
    brow_degs = [-96, -78, -56, -34, -16, 0, 16, 34, 56, 78, 96]
    # (z_base, z_peak_linear_front, r_scale, prow_extra)
    brow_rows = [
        (1.792, -0.004, 1.072, 0.026),  # 0: razor-crisp horizontal overhanging brow lip
        (1.816, +0.016, 1.102, 0.036),  # 1: bold faceted forward brow keel (`>`)
        (1.830, +0.052, 1.032, 0.016),  # 2: tall dramatic gothic V-peak (`^`) up into blue stripe!
    ]
    bo_g, bi_g = [], []
    for (zb, zpk, rs, pr) in brow_rows:
        orow, irow = [], []
        for deg in brow_degs:
            rad = math.radians(deg)
            sx, cz = math.sin(rad), math.cos(rad)
            fr = max(0.0, cz)
            # Linear tent peak near center for authentic gothic triangular V-brow!
            tri = max(0.0, 1.0 - abs(deg) / 72.0)
            xo = sx * 0.138 * rs
            yo = +0.002 - (cz * 0.145 * rs + pr * (fr ** 1.7))
            z = zb + zpk * (tri ** 1.15)
            orow.append(bm.verts.new((xo, yo, z)))
            irow.append(bm.verts.new((xo * 0.89, yo + 0.018, z)))
        bo_g.append(orow)
        bi_g.append(irow)
    nb = len(brow_degs)
    for r in range(2):
        for c in range(nb - 1):
            bm.faces.new((bo_g[r][c], bo_g[r][c + 1], bo_g[r + 1][c + 1], bo_g[r + 1][c])).material_index = m_ivory
            bm.faces.new((bi_g[r][c + 1], bi_g[r][c], bi_g[r + 1][c], bi_g[r + 1][c + 1])).material_index = m_dark
    for c in range(nb - 1):
        # Solid deep-shadow underside lip directly above the smoked amber visor!
        bm.faces.new((bi_g[0][c], bi_g[0][c + 1], bo_g[0][c + 1], bo_g[0][c])).material_index = m_dark
        bm.faces.new((bo_g[-1][c], bo_g[-1][c + 1], bi_g[-1][c + 1], bi_g[-1][c])).material_index = m_ivory
    for r in range(2):
        bm.faces.new((bi_g[r][0], bo_g[r][0], bo_g[r + 1][0], bi_g[r + 1][0])).material_index = m_ivory
        bm.faces.new((bo_g[r][-1], bi_g[r][-1], bi_g[r + 1][-1], bo_g[r + 1][-1])).material_index = m_ivory

    # 1D. Deeply Recessed Smoked Copper-Amber Panoramic Visor + Dark Optical Frame Rim!
    vis_degs = [-78, -58, -36, -15, 0, 15, 36, 58, 78]
    # Dark inner shadow visor surround frame + faceted smoked amber glass band
    vr_b, vr_m, vr_t = [], [], []
    for deg in vis_degs:
        rad = math.radians(deg)
        sx, cz = math.sin(rad), math.cos(rad)
        fr = max(0.0, cz)
        x = sx * 0.131
        y = +0.002 - (cz * 0.139 + 0.017 * (fr ** 1.8))
        vr_b.append(bm.verts.new((x, y + 0.005, 1.748 - 0.005 * fr)))
        vr_m.append(bm.verts.new((x, y - 0.003, 1.772 - 0.003 * fr)))  # crisp center optical crease!
        vr_t.append(bm.verts.new((x, y + 0.002, 1.796)))
    for c in range(len(vis_degs) - 1):
        f1 = bm.faces.new((vr_b[c], vr_b[c + 1], vr_m[c + 1], vr_m[c]))
        f2 = bm.faces.new((vr_m[c], vr_m[c + 1], vr_t[c + 1], vr_t[c]))
        f1.material_index = m_visor; f1.smooth = False
        f2.material_index = m_visor; f2.smooth = False

    # 1E. Chiseled Dark Gunmetal Lower Bevor / Chin-Guard w/ Crisp Central Chin Keel!
    bev_degs = [-96, -74, -50, -24, 0, 24, 50, 74, 96]
    bev_rows = [
        # (z_base, z_chin_drop, rx, ry, prow)
        (1.652, -0.036, 0.094, 0.100, 0.014),  # 0: chiseled armored chin point hugging gorget!
        (1.692, -0.022, 0.124, 0.134, 0.028),  # 1: sharp faceted lower-jaw bevel!
        (1.746, -0.006, 0.139, 0.149, 0.028),  # 2: crisp dark upper bevor rim under amber visor!
        (1.754, -0.005, 0.133, 0.142, 0.020),  # 3: recessed visor seat sill!
    ]
    bvo, bvi = [], []
    for (zb, zcd, rx, ry, pr) in bev_rows:
        orow, irow = [], []
        for deg in bev_degs:
            rad = math.radians(deg)
            sx, cz = math.sin(rad), math.cos(rad)
            fr = max(0.0, cz)
            keel = max(0.0, 1.0 - abs(deg) / 48.0)
            x = sx * rx
            y = +0.002 - (cz * ry + pr * (fr ** 1.7) + 0.008 * keel)
            z = zb + zcd * (fr ** 1.35)
            orow.append(bm.verts.new((x, y, z)))
            irow.append(bm.verts.new((x * 0.87, y + 0.016, z)))
        bvo.append(orow)
        bvi.append(irow)
    nbv = len(bev_degs)
    for r in range(len(bev_rows) - 1):
        mat_b = m_dark if r in (0, 2) else m_gun
        for c in range(nbv - 1):
            bm.faces.new((bvo[r][c], bvo[r][c + 1], bvo[r + 1][c + 1], bvo[r + 1][c])).material_index = mat_b
            bm.faces.new((bvi[r][c + 1], bvi[r][c], bvi[r + 1][c], bvi[r + 1][c + 1])).material_index = m_under
    for c in range(nbv - 1):
        bm.faces.new((bvo[-1][c], bvo[-1][c + 1], bvi[-1][c + 1], bvi[-1][c])).material_index = m_dark
        bm.faces.new((bvi[0][c], bvi[0][c + 1], bvo[0][c + 1], bvo[0][c])).material_index = m_dark

    # 1F. HERO FEATURE: Sleek Flaring Swept-Back Gothic Sallet Tailguard w/ Narrow Ivory Rim!
    tail_degs = [82, 102, 126, 152, 180, -152, -126, -102, -82]
    tail_rows = [
        # (z_base, z_back_drop, rx, ry, back_flare_y)
        (1.816, -0.004, 0.139, 0.147, 0.004),  # 0: seamless join at ear/temple line
        (1.762, -0.014, 0.148, 0.160, 0.026),  # 1: sculpted cheek/nape sweep
        (1.706, -0.022, 0.165, 0.180, 0.064),  # 2: bold gothic sallet tail flare!
        (1.696, -0.024, 0.171, 0.188, 0.074),  # 3: crisp narrow warm-ivory bottom trim bevel!
    ]
    to_g, ti_g = [], []
    for (zb, zbd, rx, ry, bfy) in tail_rows:
        orow, irow = [], []
        for deg in tail_degs:
            rad = math.radians(deg)
            sx, cz = math.sin(rad), math.cos(rad)
            bk = max(0.0, -cz)
            x = sx * rx
            y = +0.004 - cz * ry + bfy * (bk ** 1.35)
            z = zb + zbd * (bk ** 1.2)
            orow.append(bm.verts.new((x, y, z)))
            irow.append(bm.verts.new((x * 0.91, y - 0.014, z - 0.003)))
        to_g.append(orow)
        ti_g.append(irow)
    nt = len(tail_degs)
    for r in range(len(tail_rows) - 1):
        mat_t = m_ivory if r == len(tail_rows) - 2 else m_gun
        for c in range(nt - 1):
            bm.faces.new((to_g[r][c + 1], to_g[r][c], to_g[r + 1][c], to_g[r + 1][c + 1])).material_index = mat_t
            bm.faces.new((ti_g[r][c], ti_g[r][c + 1], ti_g[r + 1][c + 1], ti_g[r + 1][c])).material_index = m_dark
    for c in range(nt - 1):
        bm.faces.new((to_g[-1][c + 1], to_g[-1][c], ti_g[-1][c], ti_g[-1][c + 1])).material_index = m_ivory
    for r in range(len(tail_rows) - 1):
        bm.faces.new((to_g[r][0], ti_g[r][0], ti_g[r + 1][0], to_g[r + 1][0])).material_index = m_dark
        bm.faces.new((ti_g[r][-1], to_g[r][-1], to_g[r + 1][-1], ti_g[r + 1][-1])).material_index = m_dark

    # 1G. Faceted Brass Ear Pivot Bosses + Left-Temple Telemetry Antenna Fin (+X)!
    for side in (-1.0, 1.0):
        x0, x1 = (side * 0.135, side * 0.156) if side > 0 else (side * 0.156, side * 0.135)
        add_cyl_x(bm, x0, x1, +0.008, 1.810, 0.025, 0.020, 8, m_brass)
        x2, x3 = (side * 0.154, side * 0.163) if side > 0 else (side * 0.163, side * 0.154)
        add_cyl_x(bm, x2, x3, +0.008, 1.810, 0.011, 0.008, 8, m_dark)

    # Tall swept brass optical telemetry mast & fin on LEFT temple (+X, 100% clear of right rifle!)
    ax, ay = +0.154, +0.012
    add_lathe(bm, (ax, ay), [
        (0.012, 1.818), (0.009, 1.855), (0.007, 1.975), (0.005, 2.048),
    ], 6, m_brass)
    fin_pts = [
        (ax - 0.005, ay - 0.004, 1.948),
        (ax - 0.005, ay + 0.036, 1.978),
        (ax - 0.005, ay + 0.042, 2.044),
        (ax - 0.005, ay - 0.006, 2.052),
    ]
    vfL = [bm.verts.new(p) for p in fin_pts]
    vfR = [bm.verts.new((p[0] + 0.010, p[1], p[2])) for p in fin_pts]
    bm.faces.new(vfL).material_index = m_brass
    bm.faces.new(list(reversed(vfR))).material_index = m_brass
    for k in range(4):
        kn = (k + 1) % 4
        bm.faces.new((vfL[k], vfR[k], vfR[kn], vfL[kn])).material_index = m_brass
    # Fiery glowing amber leading-edge telemetry beacon!
    add_box(bm, (ax, ay - 0.005, 2.024), (0.012, 0.012, 0.042), m_amber)

    for f in bm.faces:
        f.smooth = False
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    hme = head.data
    bm.to_mesh(hme)
    bm.free()
    hme.update()
    for vg in head.vertex_groups:
        vg.remove(list(range(len(hme.vertices))))
    head.vertex_groups["head"].add(list(range(len(hme.vertices))), 1.0, 'REPLACE')
    print("PASS 1 complete: Portrait-grade Option B Swept Gothic Sallet + Tailguard + Telemetry Fin.")


# ---------------------------------------------------------------------------
# PASS 2: ORIGINAL LINEUP BODY — ZERO-CLIPPING LEFT TILTING-GUARD, IVORY-RIMMED
#         RIGHT PAULDRON, SCULPTED CUIRASS + AMBER VENTS & CAPACITOR BACKPACK
# ---------------------------------------------------------------------------
def build_tournament_lancer_body(rig):
    # 2A. Remove old thin floating split `Cloth` cape completely!
    if "Cloth" in bpy.data.objects:
        bpy.data.objects.remove(bpy.data.objects["Cloth"], do_unlink=True)

    # 2B. Surgically clean `Armor`:
    #   - Delete old bulky `pauldron.L` and `pauldron.R` shell faces so our new sculpted
    #     Left Jousting Tilting-Guard & Ivory-Rimmed Right Aiming Pauldron have ZERO clipping!
    #   - Recolor legs/arms cleanly to deep dark charcoal-gunmetal with crisp warm-ivory
    #     knee guards & boot toe-caps (zero stray white thigh patches!).
    armor = bpy.data.objects["Armor"]
    ame = armor.data
    m_gun   = ensure_mat_slot(armor, "Satin_Silver")
    m_dark  = ensure_mat_slot(armor, "Recessed_Steel")
    m_ivory = ensure_mat_slot(armor, "Ivory_Armor")

    # Precompute vertex indices belonging primarily to pauldron.L or pauldron.R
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
        # Delete old pauldron.L & pauldron.R dome shells so new asymmetric pauldrons sit spotless!
        if any(v.index in pauldron_verts for v in f.verts):
            del_a.append(f)
            continue
        # Delete old decorative collarbone brass clasp studs AND the old asymmetric left-shoulder tube socket!
        if mn == "Heraldic_Brass" and c.z > 1.36:
            del_a.append(f)
            continue
        if 0.152 < c.x < 0.275 and c.y < -0.070 and 1.422 < c.z < 1.540:
            del_a.append(f)
            continue
        # Cleanly unify blue/silver/steel armor plates into dark gunmetal w/ warm-ivory knees & boot toes!
        if mn in ("team_color", "team_color_shadow"):
            f.material_index = m_dark
        elif mn in ("Satin_Silver", "Recessed_Steel"):
            if 0.500 < c.z < 0.595 and c.y < -0.048:
                f.material_index = m_ivory
            elif 0.055 < c.z < 0.118 and c.y < -0.035:
                f.material_index = m_ivory
            elif mn == "Satin_Silver":
                f.material_index = m_gun
    bmesh.ops.delete(abm, geom=del_a, context='FACES')
    abm.to_mesh(ame)
    abm.free()
    ame.update()

    # 2C. Build Sculpted `QuestingGear` (Cuirass + Collar Gorget + Recessed Fiery-Amber Vents +
    #     Left Jousting Tilting-Guard + Ivory-Rimmed Right Aiming Pauldron + Amber Capacitor Backpack!)
    qbm = bmesh.new()
    Q_GUN, Q_DARK, Q_IVORY, Q_BLUE, Q_BRASS, Q_AMBER, Q_LEATH = 0, 1, 2, 3, 4, 5, 6

    # --- 1) Sculpted Faceted Dark-Steel & Warm-Ivory Cuirass + Gothic Collar Gorget ---
    # Upper dark-gunmetal breastplate wrapping cleanly around ribs (Z = 1.24..1.52)
    chest_rows = [
        # (z, hw_mid, hw_side, hw_wrap, y_prow, y_mid, y_side, y_wrap)
        (1.245, 0.088, 0.172, 0.190, -0.194, -0.174, -0.115, -0.025),
        (1.380, 0.106, 0.204, 0.218, -0.218, -0.194, -0.128, -0.025),
        (1.495, 0.092, 0.188, 0.198, -0.196, -0.176, -0.116, -0.025),
    ]
    cg = []
    for (z, hwm, hws, hww, yp, ym, ys, yw) in chest_rows:
        pts = [
            (-hww, yw, z), (-hws, ys, z), (-hwm, ym, z), (0.0, yp, z),
            (+hwm, ym, z), (+hws, ys, z), (+hww, yw, z),
        ]
        cg.append([qbm.verts.new(p) for p in pts])
    for r in range(2):
        for c in range(6):
            qbm.faces.new((cg[r][c], cg[r][c + 1], cg[r + 1][c + 1], cg[r + 1][c])).material_index = Q_GUN
    # Clean top & bottom bevel returns so cuirass has solid plate thickness
    cg_b = [[qbm.verts.new((v.co.x * 0.90, v.co.y + 0.028, v.co.z)) for v in row] for row in cg]
    for c in range(6):
        qbm.faces.new((cg[-1][c], cg[-1][c + 1], cg_b[-1][c + 1], cg_b[-1][c])).material_index = Q_DARK
        qbm.faces.new((cg_b[0][c], cg_b[0][c + 1], cg[0][c + 1], cg[0][c])).material_index = Q_DARK

    # Warm-Ivory Angled Lower Chestplate / Abdominal Plackart (Z = 1.09..1.28, matches lineup center!)
    plack_rows = [
        (1.092, 0.068, 0.140, 0.165, -0.174, -0.156, -0.105, -0.025),
        (1.190, 0.088, 0.168, 0.186, -0.198, -0.178, -0.118, -0.025),
        (1.266, 0.076, 0.156, 0.175, -0.200, -0.180, -0.120, -0.025),
    ]
    pg = []
    for (z, hwm, hws, hww, yp, ym, ys, yw) in plack_rows:
        pts = [
            (-hww, yw, z), (-hws, ys, z), (-hwm, ym, z), (0.0, yp, z),
            (+hwm, ym, z), (+hws, ys, z), (+hww, yw, z),
        ]
        pg.append([qbm.verts.new(p) for p in pts])
    for r in range(2):
        for c in range(6):
            qbm.faces.new((pg[r][c], pg[r][c + 1], pg[r + 1][c + 1], pg[r + 1][c])).material_index = Q_IVORY
    pg_b = [[qbm.verts.new((v.co.x * 0.90, v.co.y + 0.025, v.co.z)) for v in row] for row in pg]
    for c in range(6):
        qbm.faces.new((pg[-1][c], pg[-1][c + 1], pg_b[-1][c + 1], pg_b[-1][c])).material_index = Q_DARK
        qbm.faces.new((pg_b[0][c], pg_b[0][c + 1], pg[0][c + 1], pg[0][c])).material_index = Q_DARK

    # Sculpted Gothic Gorget Collar w/ Royal-Blue V-Border Trim (envelops old neck ring cleanly, exact Option B!)
    gor_degs = [-135, -102, -68, -34, 0, 34, 68, 102, 135]
    gor_rows = [
        (1.500, -0.028, 0.158, 0.172, 0.028),  # 0: lower gothic V-point on upper chest
        (1.528, -0.018, 0.152, 0.164, 0.024),  # 1: crisp royal-blue V-trim band!
        (1.586, -0.008, 0.134, 0.142, 0.014),  # 2: dark gunmetal standing armored gorget rim!
    ]
    go_g, gi_g = [], []
    for (zb, zdp, rx, ry, pr) in gor_rows:
        orow, irow = [], []
        for deg in gor_degs:
            rad = math.radians(deg)
            sx, cz = math.sin(rad), math.cos(rad)
            fr = max(0.0, cz)
            tri = max(0.0, 1.0 - abs(deg) / 72.0)
            x = sx * rx
            y = -0.010 - (cz * ry + pr * (fr ** 1.6))
            z = zb + zdp * tri
            orow.append(qbm.verts.new((x, y, z)))
            irow.append(qbm.verts.new((x * 0.85, y + 0.020, z)))
        go_g.append(orow)
        gi_g.append(irow)
    ng = len(gor_degs)
    for r in range(2):
        mat_g = Q_BLUE if r == 0 else Q_GUN
        for c in range(ng - 1):
            qbm.faces.new((go_g[r][c], go_g[r][c + 1], go_g[r + 1][c + 1], go_g[r + 1][c])).material_index = mat_g
            qbm.faces.new((gi_g[r][c + 1], gi_g[r][c], gi_g[r + 1][c], gi_g[r + 1][c + 1])).material_index = Q_DARK
    for c in range(ng - 1):
        qbm.faces.new((go_g[-1][c], go_g[-1][c + 1], gi_g[-1][c + 1], gi_g[-1][c])).material_index = Q_DARK
        qbm.faces.new((gi_g[0][c], gi_g[0][c + 1], go_g[0][c + 1], go_g[0][c])).material_index = Q_DARK

    # Sculpted Beveled Dark-Steel Housings + Glowing Fiery-Amber Chest Core, Clavicle & Rib Vents!
    # Raised central vertical amber reactor capsule (`Z = 1.390`, clearly visible right above lowered Rest rifle!)
    add_box(qbm, (0.0, -0.214, 1.390), (0.048, 0.024, 0.090), Q_DARK)
    add_box(qbm, (0.0, -0.220, 1.390), (0.036, 0.016, 0.076), Q_BRASS)
    add_box(qbm, (0.0, -0.225, 1.390), (0.022, 0.014, 0.062), Q_AMBER)
    # Twin upper-clavicle amber thermal vents tucked crisply beneath the royal-blue V-collar!
    for side in (-1.0, 1.0):
        add_box(qbm, (side * 0.074, -0.194, 1.454), (0.056, 0.018, 0.024), Q_DARK,  (0, side * math.radians(16), side * math.radians(-14)))
        add_box(qbm, (side * 0.074, -0.200, 1.454), (0.042, 0.012, 0.012), Q_AMBER, (0, side * math.radians(16), side * math.radians(-14)))
        # Side-rib angled amber vents framing the lower dark breastplate
        add_box(qbm, (side * 0.146, -0.156, 1.298), (0.046, 0.018, 0.024), Q_DARK,  (0, side * math.radians(-18), side * math.radians(-32)))
        add_box(qbm, (side * 0.150, -0.161, 1.298), (0.034, 0.012, 0.012), Q_AMBER, (0, side * math.radians(-18), side * math.radians(-32)))
    # Unified Royal-Blue & Brass Upper Breastplate Yoke Lapels seated flush into the breastplate!
    for side in (-1.0, 1.0):
        add_box(qbm, (side * 0.130, -0.156, 1.460), (0.038, 0.024, 0.092), Q_BRASS, (math.radians(-12), side * math.radians(-18), side * math.radians(-24)))
        add_box(qbm, (side * 0.133, -0.160, 1.460), (0.024, 0.020, 0.078), Q_BLUE,  (math.radians(-12), side * math.radians(-18), side * math.radians(-24)))
    # Articulated dark-steel seam & antique-brass gothic waist clasp breaking up the warm-ivory abdominal plackart!
    add_box(qbm, (0.0, -0.194, 1.244), (0.165, 0.022, 0.018), Q_DARK)
    add_box(qbm, (0.0, -0.198, 1.158), (0.056, 0.024, 0.042), Q_DARK)
    add_box(qbm, (0.0, -0.205, 1.158), (0.040, 0.014, 0.028), Q_BRASS)

    # --- 2) ASYMMETRIC JOUSTING-KNIGHT SHOULDERS (ZERO CLIPPING — OLD PAULDRONS CLEANLY REMOVED!) ---
    # LEFT SHOULDER (`pauldron.L`, X > 0): Dramatic Swept Royal-Blue & Brass/Ivory Jousting Tilting-Guard
    # Built w/ a compact tucked inner shoulder cap + solid mounting bracket + faceted folded gothic shield-plate
    # + sculpted antique-brass Arthurian Starburst-Lance chapterhouse emblem!
    def add_left_tilting_guard():
        # Compact dark-steel inner shoulder dome cap tucked cleanly behind the tilting-guard (ZERO collarbone poke!)
        M_cap = Matrix.Translation(Vector((+0.312, +0.008, 1.452))) @ Euler((0, math.radians(-16), 0), 'XYZ').to_matrix().to_4x4()
        cap_u = [-35, 0, +38, +76, +114]
        cap_y = [-0.068, -0.030, +0.034, +0.072]
        co_g, ci_g = [], []
        for yi, yy in enumerate(cap_y):
            orow, irow = [], []
            sc = 0.85 if yi in (0, 3) else 1.0
            for deg in cap_u:
                rad = math.radians(deg)
                lx = +0.012 + math.cos(rad) * 0.078 * sc
                lz = +0.004 + math.sin(rad) * 0.078 * sc
                orow.append(qbm.verts.new(M_cap @ Vector((lx, yy, lz))))
                irow.append(qbm.verts.new(M_cap @ Vector((lx - 0.014, yy, lz - 0.010))))
            co_g.append(orow); ci_g.append(irow)
        for r in range(3):
            for c in range(4):
                qbm.faces.new((co_g[r][c], co_g[r][c + 1], co_g[r + 1][c + 1], co_g[r + 1][c])).material_index = Q_DARK
                qbm.faces.new((ci_g[r][c + 1], ci_g[r][c], ci_g[r + 1][c], ci_g[r + 1][c + 1])).material_index = Q_DARK

        # Solid armored standoff bracket linking inner shoulder cap to the tilting-guard (strictly behind inner backing!)
        add_box(qbm, (+0.348, -0.012, 1.460), (0.048, 0.072, 0.066), Q_DARK, (0, math.radians(-26), 0))

        # HERO FEATURE: Sweeping Angular Faceted Gothic Jousting Tilting-Guard!
        # Hugs cleanly outside the shoulder cap (`X = +0.402`) with ZERO poke-through & crisp folded gothic spine!
        M_tg = (
            Matrix.Translation(Vector((+0.402, -0.022, 1.465)))
            @ Euler((math.radians(-12), math.radians(-26), math.radians(-16)), 'XYZ').to_matrix().to_4x4()
        )
        # Sleek swept diamond-kite jousting grandguard profile (local YZ; +X = outward)
        def tg_outline(sy, sz):
            raw = [
                ( 0.000, +0.255),  # 0: tall collar-guard peak!
                (-0.148, +0.135),  # 1: upper-front swept wing
                (-0.132, -0.095),  # 2: lower-front edge (cleanly above elbow!)
                ( 0.000, -0.225),  # 3: sharp jousting tournament point!
                (+0.125, -0.085),  # 4: lower-rear edge
                (+0.138, +0.128),  # 5: upper-rear swept wing
            ]
            return [(y * sy, z * sz) for (y, z) in raw]

        po = tg_outline(1.00, 1.00)
        pm = tg_outline(0.90, 0.92)
        pi = tg_outline(0.80, 0.84)

        def bend_x(y):
            # Subtle medieval jousting shield curve wrapping slightly around the shoulder!
            return -0.24 * (y * y) * 3.8

        vo_b = [qbm.verts.new(M_tg @ Vector((-0.014 + bend_x(y), y, z))) for (y, z) in po]
        vo_f = [qbm.verts.new(M_tg @ Vector((+0.018 + bend_x(y), y, z))) for (y, z) in po]
        vm_f = [qbm.verts.new(M_tg @ Vector((+0.032 + bend_x(y), y, z))) for (y, z) in pm]
        vi_f = [qbm.verts.new(M_tg @ Vector((+0.024 + bend_x(y), y, z))) for (y, z) in pi]
        vi_b = [qbm.verts.new(M_tg @ Vector((-0.020 + bend_x(y), y, z))) for (y, z) in pi]

        # Center folded gothic spine apex on the blue face so light splits cleanly left/right!
        vc_f = qbm.verts.new(M_tg @ Vector((+0.044, 0.0, 0.015)))
        vc_b = qbm.verts.new(M_tg @ Vector((-0.024, 0.0, 0.015)))

        n = len(po)
        for i in range(n):
            inext = (i + 1) % n
            # Outer ivory side thickness -> beveled brass outer border -> recessed royal-blue gothic face!
            qbm.faces.new((vo_b[i], vo_b[inext], vo_f[inext], vo_f[i])).material_index = Q_IVORY
            qbm.faces.new((vo_f[i], vo_f[inext], vm_f[inext], vm_f[i])).material_index = Q_BRASS
            qbm.faces.new((vm_f[i], vm_f[inext], vi_f[inext], vi_f[i])).material_index = Q_IVORY
            # Faceted royal-blue center field (6 crisp triangular facets meeting at the raised ridge!)
            qbm.faces.new((vi_f[i], vi_f[inext], vc_f)).material_index = Q_BLUE
            # Clean dark-steel inner backing
            qbm.faces.new((vi_b[i], vi_b[inext], vo_b[inext], vo_b[i])).material_index = Q_DARK
            qbm.faces.new((vi_b[inext], vi_b[i], vc_b)).material_index = Q_DARK

        # HERO DETAIL: Sculpted Antique-Brass Arthurian Starburst-Lance Emblem centered on the Tilting-Guard!
        # Echoes Round Table Marine's tabard & Grail Sentinel's surcoat starburst-sword motif!
        em_z = +0.015
        # 8-ray tapered knightly starburst (tall vertical lance-rays + crisp side & diagonal rays)
        star_rays = [
            (0.0,    +0.125, 0.015),  # tall upper lance ray
            (0.0,    -0.120, 0.014),  # tall lower lance ray
            (-0.068,  0.0,   0.013),  # front cross-ray
            (+0.068,  0.0,   0.013),  # rear cross-ray
            (-0.042, +0.048, 0.009),  # diagonal upper-front ray
            (+0.042, +0.048, 0.009),  # diagonal upper-rear ray
            (-0.040, -0.046, 0.009),  # diagonal lower-front ray
            (+0.040, -0.046, 0.009),  # diagonal lower-rear ray
        ]
        # Raised beveled center diamond boss
        v_apex = qbm.verts.new(M_tg @ Vector((+0.058, 0.0, em_z)))
        for (ry, rz, w) in star_rays:
            rlen = math.hypot(ry, rz)
            ny, nz = -rz / rlen, ry / rlen  # perpendicular in YZ
            # Project base slightly back onto the tilted blue surface so rays sit flush w/ zero floating gap
            tip_x = +0.037 + bend_x(ry)
            v_tip = qbm.verts.new(M_tg @ Vector((tip_x, ry, em_z + rz)))
            v_s1  = qbm.verts.new(M_tg @ Vector((+0.044 + bend_x(ny * w), ny * w, em_z + nz * w)))
            v_s2  = qbm.verts.new(M_tg @ Vector((+0.044 + bend_x(-ny * w), -ny * w, em_z - nz * w)))
            v_b1  = qbm.verts.new(M_tg @ Vector((+0.032 + bend_x(ny * w), ny * w, em_z + nz * w)))
            v_b2  = qbm.verts.new(M_tg @ Vector((+0.032 + bend_x(-ny * w), -ny * w, em_z - nz * w)))
            for tri in [(v_apex, v_s1, v_tip), (v_apex, v_tip, v_s2), (v_s1, v_b1, v_tip), (v_b2, v_s2, v_tip)]:
                f = qbm.faces.new(tri)
                f.material_index = Q_BRASS
                f.smooth = False
        # Small glowing fiery-amber jewel stud at the heart of the brass starburst!
        m_jewel = M_tg @ Matrix.Translation(Vector((+0.056, 0.0, em_z))) @ Euler((math.radians(45), 0, 0), 'XYZ').to_matrix().to_4x4()
        res_j = bmesh.ops.create_cube(qbm, size=1.0)
        for v in res_j["verts"]:
            v.co = m_jewel @ Vector((v.co.x * 0.012, v.co.y * 0.018, v.co.z * 0.018))
        for f in {f for v in res_j["verts"] for f in v.link_faces}:
            f.material_index = Q_AMBER
            f.smooth = False

    add_left_tilting_guard()

    # RIGHT SHOULDER (`pauldron.R`, X < 0): Crisp, Portrait-Grade Layered Dark-Gunmetal & Warm-Ivory
    # Aiming Pauldron (matches BOTH Option B bust's ivory-trimmed shoulders AND center lineup figure!)
    def add_right_aiming_pauldron():
        M_rp = Matrix.Translation(Vector((-0.315, -0.008, 1.460))) @ Euler((0, math.radians(+18), 0), 'XYZ').to_matrix().to_4x4()
        # Main curved faceted shoulder dome + raised warm-ivory beveled upper/front/rear/lower border!
        rp_u = [-42, -8, +26, +62, +98, +124]
        rp_y = [-0.128, -0.095, -0.032, +0.032, +0.095, +0.128]
        rpo, rpi = [], []
        for yi, yy in enumerate(rp_y):
            orow, irow = [], []
            sc = 0.84 if yi in (0, 5) else (0.95 if yi in (1, 4) else 1.02)
            for ui, deg in enumerate(rp_u):
                rad = math.radians(deg)
                # Flared ivory rim ridge at the outer edges (yi in 0/5 or ui in 0/5)
                rim_bump = 0.010 if (yi in (0, 5) or ui in (0, 5)) else 0.0
                lx = -0.018 - math.cos(rad) * (0.114 * sc + rim_bump)
                lz = +0.008 + math.sin(rad) * (0.104 * sc + rim_bump)
                orow.append(qbm.verts.new(M_rp @ Vector((lx, yy, lz))))
                irow.append(qbm.verts.new(M_rp @ Vector((lx + 0.020, yy, lz - 0.014))))
            rpo.append(orow); rpi.append(irow)
        nr, nc = len(rp_y), len(rp_u)
        for r in range(nr - 1):
            for c in range(nc - 1):
                is_outer_rim = (r == 0 or r == nr - 2 or c == 0 or c == nc - 2)
                mat_p = Q_IVORY if is_outer_rim else Q_GUN
                qbm.faces.new((rpo[r][c + 1], rpo[r][c], rpo[r + 1][c], rpo[r + 1][c + 1])).material_index = mat_p
                qbm.faces.new((rpi[r][c], rpi[r][c + 1], rpi[r + 1][c + 1], rpi[r + 1][c])).material_index = Q_DARK
        # Solid thickness caps around all 4 edges of the right pauldron!
        for c in range(nc - 1):
            qbm.faces.new((rpi[0][c + 1], rpi[0][c], rpo[0][c], rpo[0][c + 1])).material_index = Q_BRASS
            qbm.faces.new((rpo[-1][c + 1], rpo[-1][c], rpi[-1][c], rpi[-1][c + 1])).material_index = Q_BRASS
        for r in range(nr - 1):
            qbm.faces.new((rpo[r][0], rpi[r][0], rpi[r + 1][0], rpo[r + 1][0])).material_index = Q_BRASS
            qbm.faces.new((rpi[r][-1], rpo[r][-1], rpo[r + 1][-1], rpi[r + 1][-1])).material_index = Q_BRASS
        # Lower dark-steel lame (articulated sub-plate) stepping neatly down onto upper bicep!
        lame_y = [-0.092, 0.0, +0.092]
        lame_u = [-48, -28, -10]
        lo, li = [], []
        for yy in lame_y:
            orow, irow = [], []
            for deg in lame_u:
                rad = math.radians(deg)
                lx = -0.025 - math.cos(rad) * 0.110
                lz = -0.030 + math.sin(rad) * 0.100
                orow.append(qbm.verts.new(M_rp @ Vector((lx, yy, lz))))
                irow.append(qbm.verts.new(M_rp @ Vector((lx + 0.016, yy, lz))))
            lo.append(orow); li.append(irow)
        for r in range(2):
            for c in range(2):
                qbm.faces.new((lo[r][c + 1], lo[r][c], lo[r + 1][c], lo[r + 1][c + 1])).material_index = Q_DARK
                qbm.faces.new((li[r][c], li[r][c + 1], li[r + 1][c + 1], li[r + 1][c])).material_index = Q_DARK

    add_right_aiming_pauldron()

    # --- 3) ANGULAR BACK-MOUNTED AMBER CAPACITOR BACKPACK (`spine.03`, Y = +0.16..+0.36) ---
    # Central dark-gunmetal armored spine housing
    add_box(qbm, (0.0, 0.242, 1.388), (0.210, 0.140, 0.335), Q_DARK)
    add_box(qbm, (0.0, 0.274, 1.400), (0.160, 0.118, 0.285), Q_GUN)
    # Subtle royal-blue heraldic stripe down center of backpack spine!
    add_box(qbm, (0.0, 0.334, 1.405), (0.048, 0.012, 0.220), Q_BLUE)
    # Upper sloped warm-ivory & brass vent hood
    add_box(qbm, (0.0, 0.244, 1.568), (0.190, 0.140, 0.046), Q_IVORY, (math.radians(14), 0, 0))
    for vx in (-0.056, 0.0, +0.056):
        add_box(qbm, (vx, 0.266, 1.586), (0.024, 0.092, 0.022), Q_BRASS, (math.radians(14), 0, 0))
    # Twin angled lateral glowing Fiery-Amber Power Cell Pods!
    for side in (-1.0, 1.0):
        px, py, pz = side * 0.130, 0.256, 1.388
        add_box(qbm, (px, py, pz), (0.086, 0.132, 0.282), Q_GUN, (0, 0, side * math.radians(-14)))
        add_box(qbm, (px, py, pz + 0.146), (0.092, 0.138, 0.030), Q_BRASS, (0, 0, side * math.radians(-14)))
        add_box(qbm, (px, py, pz - 0.146), (0.092, 0.138, 0.030), Q_BRASS, (0, 0, side * math.radians(-14)))
        # Vivid fiery glowing amber energy cell core!
        add_box(qbm, (px + side * 0.015, py + 0.022, pz), (0.066, 0.102, 0.232), Q_AMBER, (0, 0, side * math.radians(-14)))
        # 3 dark horizontal armor cage ribs across the glowing amber cell
        for rz in (pz - 0.064, pz, pz + 0.064):
            add_box(qbm, (px + side * 0.018, py + 0.026, rz), (0.076, 0.114, 0.022), Q_DARK, (0, 0, side * math.radians(-14)))
    # Lower brass stabilizer block + tight contoured dorsal power coupler (NO protruding floating rods!)
    add_box(qbm, (0.0, 0.248, 1.212), (0.172, 0.115, 0.070), Q_BRASS)
    for side in (-1.0, 1.0):
        add_box(qbm, (side * 0.112, 0.188, 1.242), (0.032, 0.085, 0.032), Q_DARK, (math.radians(-18), 0, 0))
        add_box(qbm, (side * 0.112, 0.188, 1.242), (0.036, 0.028, 0.036), Q_BRASS, (math.radians(-18), 0, 0))

    def qgear_weights(co):
        # Left tilting-guard + shoulder cap -> pauldron.L
        if co.x > 0.21 and co.z > 1.15 and co.y < 0.15:
            return {"pauldron.L": 1.0}
        # Right aiming pauldron -> pauldron.R
        if co.x < -0.21 and co.z > 1.22 and co.y < 0.15:
            return {"pauldron.R": 1.0}
        # Backpack (Y > 0.15) & upper chest/gorget -> spine.03
        if co.y > 0.15 or co.z >= 1.30:
            return {"spine.03": 1.0}
        elif co.z >= 1.16:
            return {"spine.02": 1.0}
        return {"spine.01": 1.0}

    make_rigged_object(
        "QuestingGear", rig, qbm,
        ["Satin_Silver", "Recessed_Steel", "Ivory_Armor", "team_color", "Heraldic_Brass", "Questing_Amber_Core", "Harness_Leather"],
        qgear_weights,
    )
    print("PASS 2 complete: Clean Dark Gunmetal Armor, Zero-Clip Left Tilting-Guard, Ivory Right Pauldron & Amber Backpack.")


# ---------------------------------------------------------------------------
# PASS 3: PORTRAIT-GRADE ANTI-ARMOUR LANCE-RIFLE + DUAL-LAYER AMBER FLASH
# ---------------------------------------------------------------------------
def build_portrait_lance_rifle(rig):
    carb = bpy.data.objects["Carbine"]
    cb = rig.data.bones["carbine"]
    cb_mat = cb.matrix_local.copy()

    m_ivory = ensure_mat_slot(carb, "Ivory_Armor")
    m_gun   = ensure_mat_slot(carb, "Satin_Silver")
    m_dark  = ensure_mat_slot(carb, "Recessed_Steel")
    m_under = ensure_mat_slot(carb, "Flexible_Undersuit")
    m_blue  = ensure_mat_slot(carb, "team_color")
    m_brass = ensure_mat_slot(carb, "Heraldic_Brass")
    m_amber = ensure_mat_slot(carb, "Questing_Amber_Core")

    # Build in exact `carbine` local space along barrel centerline (cx=+0.054, cz=+0.043), pointing +Y!
    cx, cz = 0.054, 0.043
    bm = bmesh.new()

    # 3A. Heavy Faceted Shoulder Stock & Breech (-0.25 to +0.02) w/ warm-ivory cheek rest!
    add_octagonal_loft_y(bm, [
        (-0.250, cx, cz - 0.016, 0.026, 0.058, 0.008),  # heavy shoulder recoil buttpad
        (-0.215, cx, cz - 0.014, 0.032, 0.060, 0.010),
        (-0.125, cx, cz - 0.006, 0.028, 0.045, 0.008),
        (-0.025, cx, cz + 0.004, 0.040, 0.050, 0.010),
    ], m_dark)
    # Warm-ivory sculpted cheek-rest comb on top of stock + brass buttpad rim
    add_octagonal_loft_y(bm, [
        (-0.205, cx, cz + 0.032, 0.026, 0.016, 0.006),
        (-0.060, cx, cz + 0.038, 0.032, 0.018, 0.007),
    ], m_ivory)
    add_box(bm, (cx, -0.248, cz - 0.016), (0.056, 0.016, 0.118), m_brass)
    # Fiery amber breech charge status bar on stock sides
    add_box(bm, (cx, -0.155, cz + 0.012), (0.062, 0.088, 0.014), m_amber)

    # 3B. HERO FEATURE: Sculpted Warm-Ivory & Dark-Gunmetal Heavy Receiver Carapace (-0.04 to +0.44)
    add_octagonal_loft_y(bm, [
        (-0.048, cx, cz + 0.012, 0.044, 0.054, 0.014),
        (+0.020, cx, cz + 0.016, 0.052, 0.062, 0.016),
        (+0.365, cx, cz + 0.016, 0.052, 0.062, 0.016),
        (+0.450, cx, cz + 0.006, 0.042, 0.050, 0.013),
    ], m_ivory)
    # Dark gunmetal lower receiver spine & top optical Picatinny rail
    add_octagonal_loft_y(bm, [
        (-0.032, cx, cz - 0.038, 0.038, 0.026, 0.008),
        (+0.435, cx, cz - 0.034, 0.036, 0.024, 0.008),
    ], m_dark)
    add_box(bm, (cx, +0.185, cz + 0.080), (0.032, 0.340, 0.014), m_dark)
    for ry in (+0.05, +0.10, +0.15, +0.20, +0.25, +0.30, +0.34):
        add_box(bm, (cx, ry, cz + 0.086), (0.036, 0.014, 0.010), m_gun)

    # Bold Royal-Blue Heraldic Side Inlay Panels framed in Dark Steel + Heraldic Brass!
    for side in (-1.0, 1.0):
        add_box(bm, (cx + side * 0.050, +0.185, cz + 0.008), (0.008, 0.270, 0.074), m_dark)
        add_box(bm, (cx + side * 0.053, +0.185, cz + 0.008), (0.006, 0.254, 0.062), m_brass)
        add_box(bm, (cx + side * 0.056, +0.185, cz + 0.008), (0.005, 0.232, 0.046), m_blue)
        # Brass bolt-action / charging boss
        add_cyl_x(bm, cx + side * 0.046, cx + side * 0.064, -0.012, cz + 0.018, 0.014, 0.010, 8, m_brass)

    # Ergonomic Pistol Grip (aligned precisely to hand.R @ y=-0.035!) + Trigger Guard
    add_box(bm, (cx - 0.006, -0.035, cz - 0.092), (0.032, 0.046, 0.108), m_under, (math.radians(-16), 0, 0))
    add_box(bm, (cx - 0.006, +0.025, cz - 0.082), (0.018, 0.095, 0.012), m_dark)
    add_box(bm, (cx - 0.006, +0.068, cz - 0.060), (0.018, 0.014, 0.048), m_dark)

    # Boxy Anti-Armour Amber Capacitor Cell Magazine (y = +0.11..+0.22) + Sculpted Foregrip Shroud (hand.L @ y=+0.285!)
    add_box(bm, (cx, +0.168, cz - 0.092), (0.056, 0.110, 0.098), m_dark)
    add_box(bm, (cx, +0.168, cz - 0.142), (0.062, 0.118, 0.018), m_brass)
    for my in (+0.135, +0.168, +0.201):
        add_box(bm, (cx, my, cz - 0.092), (0.060, 0.016, 0.066), m_amber)
    # Sculpted dark-steel angled foregrip cradle under the front receiver (`y = +0.23..+0.41`) for hand.L!
    add_octagonal_loft_y(bm, [
        (+0.228, cx - 0.008, cz - 0.056, 0.036, 0.026, 0.008),
        (+0.405, cx - 0.006, cz - 0.048, 0.032, 0.022, 0.007),
    ], m_gun)

    # 3C. HERO FEATURE: Faceted Brass Optical Sniper Scope w/ Turrets & Fiery Amber Lenses!
    for sy in (+0.115, +0.255):
        add_box(bm, (cx, sy, cz + 0.098), (0.028, 0.026, 0.032), m_dark)
        add_cyl_y(bm, cx, sy - 0.016, sy + 0.016, cz + 0.126, 0.027, 0.027, 8, m_dark)
    add_cyl_y(bm, cx, +0.022, +0.085, cz + 0.126, 0.031, 0.022, 8, m_brass)
    add_cyl_y(bm, cx, +0.085, +0.275, cz + 0.126, 0.021, 0.021, 8, m_gun)
    add_cyl_y(bm, cx, +0.275, +0.352, cz + 0.126, 0.022, 0.035, 8, m_brass)
    # Top elevation & side windage brass sniper turret dials
    add_box(bm, (cx, +0.185, cz + 0.154), (0.022, 0.024, 0.020), m_brass)
    add_cyl_x(bm, cx - 0.036, cx - 0.018, +0.185, cz + 0.126, 0.012, 0.012, 8, m_brass)
    # Glowing fiery-amber optical lenses (recessed inside brass lens hoods)
    add_cyl_y(bm, cx, +0.348, +0.355, cz + 0.126, 0.026, 0.026, 8, m_amber)
    add_cyl_y(bm, cx, +0.018, +0.024, cz + 0.126, 0.023, 0.023, 8, m_amber)

    # 3D. HERO FEATURE: Sculpted Octagonal Fiery-Amber Accelerator Barrel w/ 7 Protruding Cooling Fin Rings!
    # Continuous glowing fiery-amber accelerator core tube (+0.45..+0.90)
    add_cyl_y(bm, cx, +0.445, +0.905, cz + 0.004, 0.028, 0.026, 8, m_amber)
    # 7 Sculpted protruding dark-steel & brass radiator cooling rings wrapping around the glowing amber core!
    for idx in range(7):
        cy_ring = 0.488 + idx * 0.060
        add_cyl_y(bm, cx, cy_ring - 0.012, cy_ring + 0.012, cz + 0.004, 0.041, 0.041, 8, m_dark)
        add_cyl_y(bm, cx, cy_ring - 0.005, cy_ring + 0.005, cz + 0.004, 0.044, 0.044, 8, m_brass)
    # Heavy chamfered dark-gunmetal upper & lower twin rail spine struts framing the accelerator coils!
    add_octagonal_loft_y(bm, [
        (+0.435, cx, cz + 0.042, 0.032, 0.018, 0.007),
        (+0.908, cx, cz + 0.038, 0.028, 0.016, 0.006),
    ], m_gun)
    add_octagonal_loft_y(bm, [
        (+0.435, cx, cz - 0.032, 0.032, 0.018, 0.007),
        (+0.908, cx, cz - 0.028, 0.028, 0.016, 0.006),
    ], m_gun)

    # 3E. HERO FEATURE: Brass Octagonal Muzzle Collar + Twin Faceted Jousting Lance Blade Prongs!
    add_octagonal_loft_y(bm, [
        (+0.892, cx, cz + 0.004, 0.048, 0.056, 0.014),
        (+0.948, cx, cz + 0.004, 0.048, 0.056, 0.014),
    ], m_brass)
    add_octagonal_loft_y(bm, [
        (+0.910, cx, cz + 0.004, 0.052, 0.060, 0.016),
        (+0.930, cx, cz + 0.004, 0.052, 0.060, 0.016),
    ], m_dark)
    # Recessed glowing fiery-amber accelerator emitter nozzle between the twin lance blades!
    add_cyl_y(bm, cx, +0.942, +0.976, cz + 0.004, 0.024, 0.018, 8, m_amber)

    # Twin Sharp Faceted Upper & Lower Jousting Lance Blades (+0.94 -> +1.27, antique brass -> warm-ivory razor tips!)
    for z_sign in (-1.0, +1.0):
        add_octagonal_loft_y(bm, [
            (+0.935, cx, cz + 0.004 + z_sign * 0.036, 0.024, 0.019, 0.008),
            (+1.110, cx, cz + 0.004 + z_sign * 0.030, 0.016, 0.013, 0.005),
        ], m_brass)
        add_octagonal_loft_y(bm, [
            (+1.110, cx, cz + 0.004 + z_sign * 0.030, 0.016, 0.013, 0.005),
            (+1.270, cx, cz + 0.004 + z_sign * 0.021, 0.003, 0.003, 0.001),
        ], m_ivory)

    for f in bm.faces:
        f.smooth = False
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for v in bm.verts:
        v.co = cb_mat @ v.co

    cme = carb.data
    bm.to_mesh(cme)
    bm.free()
    cme.update()
    for vg in carb.vertex_groups:
        vg.remove(list(range(len(cme.vertices))))
    carb.vertex_groups["carbine"].add(list(range(len(cme.vertices))), 1.0, 'REPLACE')

    # --- 3F. Dual-Layer Translucent Fiery-Amber Anti-Armour Lance Muzzle Flash (`MuzzleGlint`) ---
    mb = rig.data.bones["muzzle"]
    m_mat = mb.matrix_local.copy()
    fbm = bmesh.new()
    # Material 0 = Lance_Flash_Outer (fiery translucent orange-amber), Material 1 = Lance_Flash_Core (golden dart)
    # Sleek forward-focused anti-armour energy lance spike + subtle 4-way cross-star flare!
    add_cyl_y(fbm, 0.0, -0.02, +0.42, 0.0, 0.044, 0.003, 8, 0)   # outer fiery energy plume
    add_cyl_y(fbm, 0.0, -0.01, +0.26, 0.0, 0.022, 0.002, 8, 1)   # bright golden-amber core dart
    for ang_d in (0, 90, 180, 270):
        rad = math.radians(ang_d)
        ca, sa = math.cos(rad), math.sin(rad)
        p_t = Vector((ca * 0.105, +0.075, sa * 0.105))
        p_b = Vector((0.0, +0.015, 0.0))
        tan = Vector((-sa, 0.0, ca)) * 0.014
        v0 = fbm.verts.new(p_b - tan)
        v1 = fbm.verts.new(p_b + tan)
        v2 = fbm.verts.new(p_b + Vector((0, +0.045, 0)))
        v3 = fbm.verts.new(p_t)
        for tri in [(v0, v1, v3), (v1, v2, v3), (v2, v0, v3)]:
            fbm.faces.new(tri).material_index = 0
    for v in fbm.verts:
        v.co = m_mat @ v.co

    make_rigged_object(
        "Lance_Muzzle_Flash", rig, fbm,
        ["Lance_Flash_Outer", "Lance_Flash_Core"],
        lambda co: {"MuzzleGlint": 1.0},
    )
    print("PASS 3 complete: Portrait-grade Anti-Armour Lance-Rifle + Dual-Layer Fiery-Amber Flash.")


# ---------------------------------------------------------------------------
# 4. LOW-READY `Rest` IDLE (MATCHING `Run` CARRY) + WEIGHTED ANTI-ARMOUR `Shoot`
# ---------------------------------------------------------------------------
def upgrade_animations(rig):
    if not rig.animation_data:
        rig.animation_data_create()
    rig.animation_data.use_nla = False

    # 4A. Capture exact shouldered aimed pose from original Rest f0 BEFORE rebuilding Rest,
    # so `Shoot` keeps laser-straight `(0, -1, 0)` braced shouldered firing!
    act_rest = bpy.data.actions["Rest"]
    rig.animation_data.action = act_rest
    bpy.context.scene.frame_set(0)
    bpy.context.view_layer.update()
    aim_pose = {}
    for pb in rig.pose.bones:
        aim_pose[pb.name] = (pb.location.copy(), pb.rotation_quaternion.copy(), pb.scale.copy())

    # 4B. Capture exact low-ready two-handed weapon carry from Run frame 5 (neutral stride midpoint)
    act_run = bpy.data.actions["Run"]
    rig.animation_data.action = act_run
    bpy.context.scene.frame_set(5)
    bpy.context.view_layer.update()
    run_carry = {}
    carry_bones = (
        "clavicle.R", "upper_arm.R", "forearm.R", "hand.R", "pauldron.R", "carbine",
        "clavicle.L", "upper_arm.L", "forearm.L", "hand.L", "pauldron.L",
    )
    for bn in carry_bones:
        pb = rig.pose.bones[bn]
        run_carry[bn] = (pb.location.copy(), pb.rotation_quaternion.copy(), pb.scale.copy())

    # Hide MuzzleGlint cleanly in Run
    r0, r1 = act_run.frame_range
    for fr in (r0, (r0 + r1) * 0.5, r1):
        bpy.context.scene.frame_set(int(round(fr)))
        pb = rig.pose.bones["MuzzleGlint"]
        pb.scale = (0.001, 0.001, 0.001)
        pb.keyframe_insert(data_path="scale", frame=fr)

    # 4C. Rebuild `Rest` (0..57.6 @ 24 fps): grounded sentry stance holding Lance-Rifle
    # in the exact same two-handed low-ready carry as `Run`, with gentle breathing sway!
    for fc in list(act_rest.fcurves):
        act_rest.fcurves.remove(fc)
    rig.animation_data.action = act_rest
    all_bones = [pb.name for pb in rig.pose.bones]

    # Compose base low-ready Rest pose: legs/pelvis from aim_pose, upright forward torso, arms/rifle from run_carry!
    rest_base = {}
    for bn, (loc, quat, scl) in aim_pose.items():
        rest_base[bn] = (loc.copy(), quat.copy(), scl.copy())
    # Proud, square forward-facing torso (slight natural -5 deg readiness turn, head square ahead)
    rest_base["spine.01"] = (Vector((0, 0, 0)), Euler((math.radians(1.5), 0.0, 0.0), 'XYZ').to_quaternion(), Vector((1, 1, 1)))
    rest_base["spine.02"] = (Vector((0, 0, 0)), Euler((math.radians(1.5), math.radians(-5.0), 0.0), 'XYZ').to_quaternion(), Vector((1, 1, 1)))
    rest_base["spine.03"] = (Vector((0, 0, 0)), Euler((math.radians(1.0), 0.0, 0.0), 'XYZ').to_quaternion(), Vector((1, 1, 1)))
    rest_base["neck"]     = (Vector((0, 0, 0)), Euler((math.radians(-2.0), math.radians(+3.0), 0.0), 'XYZ').to_quaternion(), Vector((1, 1, 1)))
    rest_base["head"]     = (Vector((0, 0, 0)), Euler((math.radians(-2.0), math.radians(+2.0), 0.0), 'XYZ').to_quaternion(), Vector((1, 1, 1)))
    for bn in carry_bones:
        loc, quat, scl = run_carry[bn]
        rest_base[bn] = (loc.copy(), quat.copy(), scl.copy())

    for (fr, breath) in ((0.0, 0.0), (28.8, 1.0), (57.6, 0.0)):
        for bn, (loc, quat, scl) in rest_base.items():
            pb = rig.pose.bones[bn]
            pb.location = loc.copy()
            pb.rotation_mode = 'QUATERNION'
            pb.rotation_quaternion = quat.copy()
            pb.scale = scl.copy()

        # Subtle calm breathing inhale at midpoint (frame 28.8)
        if breath > 0.0:
            rig.pose.bones["pelvis"].location.z += 0.004 * breath
            for bn, deg_x in (("spine.02", -1.4), ("spine.03", -1.2), ("neck", +1.4), ("head", +1.2),
                              ("clavicle.R", -1.2), ("clavicle.L", -1.2)):
                pb = rig.pose.bones[bn]
                pb.rotation_quaternion = pb.rotation_quaternion @ Euler((math.radians(deg_x * breath), 0.0, 0.0), 'XYZ').to_quaternion()

        rig.pose.bones["MuzzleGlint"].scale = (0.001, 0.001, 0.001)
        for bn in all_bones:
            pb = rig.pose.bones[bn]
            pb.keyframe_insert(data_path="location", frame=fr)
            pb.keyframe_insert(data_path="rotation_quaternion", frame=fr)
            pb.keyframe_insert(data_path="scale", frame=fr)

    for fc in act_rest.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'
            kp.handle_left_type = 'AUTO_CLAMPED'
            kp.handle_right_type = 'AUTO_CLAMPED'

    # 4D. Rebuild `Shoot` (0..20 @ 24 fps = 0.833 s):
    #   - Frames 0..3.5: Crisp 4-frame aim-brace lock-in (allows Rest -> Shoot blend to finish raising
    #     the rifle cleanly onto target BEFORE the flash ignites, while consecutive _hold_aim shots
    #     stay locked on target with a weighty pre-shot brace!)
    #   - Frame 4.0 (`shot_lead_time = 0.167 s`, `gun_sample_time = 0.167 s`): EXACT (0,-1,0) fire + flash!
    #   - Frames 5..6.5: Heavy anti-armour recoil kick & crouched knee brace!
    #   - Frames 8..20: Deliberate muscular recovery returning cleanly to shouldered aim at f20!
    act_shoot = bpy.data.actions["Shoot"]
    for fc in list(act_shoot.fcurves):
        act_shoot.fcurves.remove(fc)
    rig.animation_data.action = act_shoot

    def set_rel(bname, deg_xyz):
        pb = rig.pose.bones[bname]
        loc, q0, scl = aim_pose[bname]
        dq = Euler(tuple(math.radians(a) for a in deg_xyz), 'XYZ').to_quaternion()
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = q0 @ dq

    # (frame, recoil_fac, brace_fac, knee_dip, flash_scale)
    schedule = [
        (0.0,  0.00, 0.00, 0.000, 0.001),  # start shouldered (matches f20 for _hold_aim continuity)
        (2.5,  0.00, 0.85, 0.012, 0.001),  # deliberate pre-shot stance brace while Rest blend completes
        (3.5,  0.00, 1.00, 0.014, 0.001),  # locked-in tight right before ignition!
        (4.0,  0.00, 0.00, 0.000, 1.15),   # EXACT (0,-1,0) FIRE MOMENT + fiery-amber muzzle burst!
        (5.0,  0.78, 0.00, 0.028, 1.35),   # peak muzzle flare & heavy backward kick
        (6.5,  1.00, 0.00, 0.044, 0.55),   # max braced recoil absorption
        (8.0,  0.82, 0.00, 0.036, 0.001),  # flash snaps cleanly off
        (12.0, 0.34, 0.00, 0.015, 0.001),  # heavy muscular recovery
        (16.0, 0.08, 0.00, 0.004, 0.001),  # settling barrel back on line
        (20.0, 0.00, 0.00, 0.000, 0.001),  # locked back onto exact shouldered aim!
    ]

    for (fr, rf, bf, kdip, fsc) in schedule:
        for bn, (loc, quat, scl) in aim_pose.items():
            pb = rig.pose.bones[bn]
            pb.location = loc.copy()
            pb.rotation_mode = 'QUATERNION'
            pb.rotation_quaternion = quat.copy()
            pb.scale = scl.copy()

        # Subtle forward-settle knee brace during pre-shot lock-in (bf) vs deep recoil kick (rf)
        rig.pose.bones["pelvis"].location.z -= kdip
        rig.pose.bones["pelvis"].location.y += 0.038 * rf - 0.010 * bf
        set_rel("thigh.L", (-11.0 * rf - 4.0 * bf, 0, 0))
        set_rel("shin.L",  (+20.0 * rf + 7.5 * bf, 0, 0))
        set_rel("foot.L",  (-9.0 * rf  - 3.5 * bf, 0, 0))
        set_rel("thigh.R", (-10.0 * rf - 3.5 * bf, 0, 0))
        set_rel("shin.R",  (+18.0 * rf + 6.5 * bf, 0, 0))
        set_rel("foot.R",  (-8.0 * rf  - 3.0 * bf, 0, 0))

        # Torso leans slightly forward into the shot on brace, then kicks back on recoil!
        set_rel("spine.01", (-5.5 * rf + 1.5 * bf, -3.0 * rf, 0.0))
        set_rel("spine.02", (-6.0 * rf + 1.5 * bf, -4.0 * rf, 0.0))
        set_rel("spine.03", (-5.0 * rf + 1.0 * bf, -3.5 * rf, 0.0))
        set_rel("neck",     (+7.0 * rf - 2.0 * bf, +4.0 * rf, 0.0))
        set_rel("head",     (+7.0 * rf - 2.0 * bf, +5.0 * rf, 0.0))

        # Shoulders & arms kick back + upward muzzle climb (+4.8 deg) on recoil
        set_rel("clavicle.R",  (-4.0 * rf, +6.0 * rf, 0.0))
        set_rel("upper_arm.R", (-12.0 * rf, 0.0, -4.0 * rf))
        set_rel("forearm.R",   (+14.0 * rf, 0.0, 0.0))
        set_rel("upper_arm.L", (-10.0 * rf, 0.0, +4.0 * rf))
        set_rel("forearm.L",   (+12.0 * rf, 0.0, 0.0))
        set_rel("carbine",     (+4.8 * rf, 0.0, 0.0))

        pb_f = rig.pose.bones["MuzzleGlint"]
        pb_f.scale = (fsc, fsc, fsc)
        pb_f.rotation_quaternion = Quaternion((0.0, 1.0, 0.0), fr * 0.9)

        for bn in all_bones:
            pb = rig.pose.bones[bn]
            pb.keyframe_insert(data_path="location", frame=fr)
            pb.keyframe_insert(data_path="rotation_quaternion", frame=fr)
            pb.keyframe_insert(data_path="scale", frame=fr)

    for fc in act_shoot.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'
            kp.handle_left_type = 'AUTO_CLAMPED'
            kp.handle_right_type = 'AUTO_CLAMPED'

    for tr in rig.animation_data.nla_tracks:
        for st in tr.strips:
            if st.action == act_shoot:
                st.action_frame_start = 0.0
                st.action_frame_end = 20.0
                st.frame_start = 0.0
                st.frame_end = 20.0
    print("Upgraded low-ready Rest (matching Run carry) + braced-lead anti-armour Shoot (0..20, fire @ f4).")


def main():
    bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)
    rig = bpy.data.objects["Marine_Rig"]

    setup_palette_and_bones(rig)
    build_option_b_sallet_head(rig)
    build_tournament_lancer_body(rig)
    build_portrait_lance_rifle(rig)
    upgrade_animations(rig)

    rig.animation_data.use_nla = False
    rig.animation_data.action = bpy.data.actions["Rest"]
    bpy.context.scene.frame_start = 0
    bpy.context.scene.frame_end = 58
    bpy.context.scene.frame_set(0)

    bpy.ops.object.select_all(action='DESELECT')
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig

    if bpy.context.window_manager:
        for win in bpy.context.window_manager.windows:
            if not win.screen:
                continue
            for area in win.screen.areas:
                if area.type == 'VIEW_3D':
                    for sp in area.spaces:
                        if sp.type == 'VIEW_3D':
                            sp.shading.type = 'MATERIAL'
                            sp.overlay.show_bones = False
                            r3d = sp.region_3d
                            if r3d:
                                target = Vector((0.0, -0.35, 1.18))
                                eye = Vector((1.75, -2.85, 1.78))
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
    print(f"SAVED portrait-grade QuestingMarine.blend -> {DST_BLEND}")


if __name__ == "__main__":
    main()
