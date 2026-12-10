"""Builds HydroDam.blend from scratch: the Cyborg Yangtze Surge-Lift Bastion (Concept B).

  blender --background --python-exit-code 1 --python build_hydro_dam.py

Rebuilds both `hydro_dam` and `hydro_dam_death_fx` collections cleanly from nothing:
- Footprint: 4 x 4 m (chamfered concrete/steel shoreline plinth 3.88 x 3.88 m, Z = 0 base, Z up).
- Facing: downstream spillway cascades & horizontal copper-wound turbine bunker face -Y in Blender (+Z in Godot).
- Water & Spray UVs: `water_reservoir`, `water_chute_1..3`, `water_tailrace`, and `spray_1..6` carry outward-facing
  normals and explicit flowing UV maps so Godot Forward+ shaders animate rushing rapids, aeration, and boils.
"""
import bmesh
import bpy
import importlib
import os
import random
import sys
from math import atan2, cos, pi, radians, sin
from mathutils import Matrix, Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.environ.get("SL_BUILDING_KIT") or os.path.normpath(
    os.path.join(HERE, "..", "..", "Foundry", "build")
)
DRONE = os.environ.get("SL_DRONE_BLEND") or os.path.normpath(
    os.path.join(HERE, "..", "..", "..", "Vehicles", "Drone", "Drone.blend")
)
sys.path.insert(0, KIT)
import building_kit

importlib.reload(building_kit)
from building_kit import *  # noqa: F401,F403

OUT = os.path.normpath(os.path.join(HERE, "..", "HydroDam.blend"))
random.seed(41)
bpy.ops.wm.read_factory_settings(use_empty=True)
FANG = load_fang(DRONE)

# ---------------------------------------------------------------------------
# Cyborg Brutalist Dieselpunk + Hydraulic Material Palette
# ---------------------------------------------------------------------------
material("dam_concrete", (0.26, 0.26, 0.245), 0.04, 0.86)
material("dam_concrete_light", (0.36, 0.36, 0.340), 0.03, 0.84)
material("dam_concrete_dark", (0.13, 0.13, 0.125), 0.06, 0.88)
material("dam_concrete_wet", (0.095, 0.105, 0.102), 0.08, 0.34)
material("dam_armour", (0.095, 0.088, 0.064), 0.36, 0.68)
material("dam_plate2", (0.128, 0.116, 0.084), 0.36, 0.64)
material("dam_gunmetal", (0.108, 0.104, 0.098), 0.54, 0.46)
material("dam_steel", (0.25, 0.24, 0.23), 0.66, 0.38)
material("dam_rust", (0.16, 0.062, 0.025), 0.22, 0.80)
material("dam_copper", (0.56, 0.24, 0.085), 0.78, 0.32)
material("dam_ceramic", (0.76, 0.74, 0.68), 0.04, 0.26)
material("dam_black", (0.022, 0.022, 0.024), 0.12, 0.66)
material("dam_hazard", (0.76, 0.50, 0.030), 0.06, 0.52)
material("dam_interior", (0.022, 0.022, 0.024), 0.20, 0.82)
material("team_color", (0.26, 0.032, 0.022), 0.18, 0.50)

# Emissives & water/FX materials (auto-preserved unbaked by painterly_bake)
material("dam_redglow", (0.38, 0.02, 0.01), 0.0, 0.20, (1.0, 0.06, 0.02), 2.2)
material("dam_amber", (0.72, 0.34, 0.04), 0.05, 0.24, (1.0, 0.48, 0.06), 2.0)
material("dam_spark", (1.0, 0.72, 0.26), 0.0, 0.25, (1.0, 0.68, 0.22), 2.6)
material("dam_smoke", (0.14, 0.14, 0.15), 0.0, 1.0, alpha=0.28)
material("dam_water_cascade", (0.16, 0.52, 0.60), 0.05, 0.14, (0.38, 0.76, 0.82), 0.25, alpha=0.86)
material("dam_water_pool", (0.07, 0.28, 0.38), 0.05, 0.12, alpha=0.88)
material("dam_water_spray", (0.86, 0.94, 0.98), 0.0, 0.55, (0.75, 0.90, 0.98), 0.22, alpha=0.58)

C = bpy.data.collections.new("hydro_dam")
bpy.context.scene.collection.children.link(C)
B0 = 0.24
GATE_XS = (-0.02, 0.66, 1.34)
PIER_XS = (-0.36, 0.32, 1.00, 1.68)


def fin(P, name, world, parent=None, sharp=0.35):
    return finish(C, P, name, world, parent, sharp=sharp)


def hazard_strip(P, x0, x1, y, z, width, count):
    span = x1 - x0
    step = span / count
    for k in range(count):
        cx = x0 + span * ((k + 0.5) / count)
        P.box("dam_hazard" if k % 2 == 0 else "dam_black", (cx, y, z), (step * 0.96, width, 0.042), None, 0.004)


def mk_uv_grid_object(coll, name, world, pts_grid, u_vals, v_vals, mat_name, outward_hint, parent=None):
    """Builds a smooth subdivided surface from world points [row][col] with explicit UVs and guaranteed outward normals."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    nrows = len(pts_grid)
    ncols = len(pts_grid[0])
    verts = [[bm.verts.new(V(p) - world.translation) for p in row] for row in pts_grid]
    hint = V(outward_hint).normalized()

    # Check winding on first quad against outward_hint
    p00 = verts[0][0].co
    p01 = verts[0][1].co
    p10 = verts[1][0].co
    flip_winding = (p01 - p00).cross(p10 - p00).dot(hint) < 0.0

    for r in range(nrows - 1):
        for c in range(ncols - 1):
            if flip_winding:
                quad = (verts[r][c], verts[r + 1][c], verts[r + 1][c + 1], verts[r][c + 1])
                uvs = (
                    (u_vals[c], v_vals[r]),
                    (u_vals[c], v_vals[r + 1]),
                    (u_vals[c + 1], v_vals[r + 1]),
                    (u_vals[c + 1], v_vals[r]),
                )
            else:
                quad = (verts[r][c], verts[r][c + 1], verts[r + 1][c + 1], verts[r + 1][c])
                uvs = (
                    (u_vals[c], v_vals[r]),
                    (u_vals[c + 1], v_vals[r]),
                    (u_vals[c + 1], v_vals[r + 1]),
                    (u_vals[c], v_vals[r + 1]),
                )
            f = bm.faces.new(quad)
            f.smooth = True
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv
    bm.normal_update()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(MATS[mat_name])
    ob = bpy.data.objects.new(name, me)
    ob.matrix_world = world
    if parent is not None:
        ob.parent = parent
    coll.objects.link(ob)
    return ob


def chute_curve(y0, z0, y1, z1, t):
    """Smooth Three-Gorges ogee/ski-jump waterfall curve in front of the spillway wall."""
    # Starts at crest Y=+0.16, drops steeply across Y=-0.15..-0.52, flares outward over turbine top & plunges to Y=-1.06
    y = y0 + (y1 - y0) * (0.38 * t + 0.62 * (t ** 1.15))
    z = z0 + (z1 - z0) * (1.0 - (1.0 - t) ** 1.75)
    arch = 0.16 * sin(pi * max(0.0, (t - 0.45) / 0.55)) if t > 0.45 else 0.0
    return y, z + arch


# ===========================================================================
# 1. PLINTH: Chamfered 4x4 Concrete & Wet Tailrace Apron + Lowered Reservoir Floor
# ===========================================================================
P = Part()
R_SQ = 1.93
CHAMF = 0.28
oct_outer = [
    (-R_SQ + CHAMF, -R_SQ), (R_SQ - CHAMF, -R_SQ),
    (R_SQ, -R_SQ + CHAMF), (R_SQ, R_SQ - CHAMF),
    (R_SQ - CHAMF, R_SQ), (-R_SQ + CHAMF, R_SQ),
    (-R_SQ, R_SQ - CHAMF), (-R_SQ, -R_SQ + CHAMF),
]
P.add(mk_prism(oct_outer, (0, 0, 0), X, Y, 0.0, 0.18), "dam_concrete_dark", True)
P.add(mk_prism([(x * 0.97, y * 0.97) for x, y in oct_outer], (0, 0, 0), X, Y, 0.16, B0), "dam_gunmetal", True)

# Front concrete stilling basin floor (top at Z=0.28, cleanly below water_tailrace at Z=0.36)
P.box("dam_concrete_wet", (0.0, -1.22, 0.24), (3.62, 1.30, 0.08), None, 0.015)
for bx in (-1.36, -0.70, 0.0, 0.70, 1.36):
    P.box("dam_concrete_dark", (bx, -1.66, 0.34), (0.20, 0.14, 0.12), None, 0.01)
hazard_strip(P, -1.58, 1.58, -1.85, 0.30, 0.14, 14)

for sx_w in (-1.78, 1.78):
    P.box("dam_concrete_wet", (sx_w, -1.16, 0.42), (0.14, 1.36, 0.40), None, 0.015)
    P.box("dam_gunmetal", (sx_w, -1.16, 0.64), (0.16, 1.36, 0.06), None, 0.01)

# Rear upper reservoir retaining basin (floor top Z = 2.16 so water_reservoir at Z = 2.40 is wide open inside!)
P.box("dam_concrete_dark", (0.64, 1.24, 1.16), (2.46, 1.24, 1.84), None, 0.02)
P.box("dam_concrete_wet", (0.64, 1.24, 2.14), (2.34, 1.14, 0.14), None, 0.01)
P.box("dam_gunmetal", (0.64, 1.82, 2.58), (2.48, 0.14, 0.20), None, 0.015)
P.box("dam_concrete_light", (0.64, 1.82, 1.52), (2.44, 0.14, 2.02), None, 0.015)
P.box("dam_concrete_light", (1.80, 1.20, 1.44), (0.16, 1.34, 2.40), None, 0.015)
P.box("dam_gunmetal", (1.80, 1.20, 2.68), (0.18, 1.36, 0.10), None, 0.01)

for bx in (-1.74, 1.74):
    for by in (-1.70, -0.78):
        P.cyl("dam_steel", (bx, by, 0.26), (bx, by, 0.46), 0.055, 0.065, seg=8)
        P.cyl("dam_copper", (bx, by, 0.45), (bx, by, 0.49), 0.070, seg=8)

plinth_ob = fin(P, "plinth", T((0, 0, 0)))

# ===========================================================================
# 2. SURGE-LIFT TOWER: Twin-Pillar Three Gorges Vertical Hoist Bastion (-X flank)
# ===========================================================================
SX = -1.22
P = Part()
P.box("dam_concrete", (SX, -0.08, 2.16), (1.08, 1.46, 3.84), None, 0.03)
P.box("dam_concrete_wet", (SX, -0.08, 0.48), (1.12, 1.50, 0.54), None, 0.02)
P.box("dam_gunmetal", (SX, -0.18, 2.22), (0.56, 1.28, 3.60), None, 0.02)
for px in (-1.62, -0.82):
    P.box("dam_concrete_light", (px, -0.10, 2.30), (0.36, 1.52, 4.10), None, 0.02)
    P.box("dam_armour", (px, -0.86, 1.68), (0.30, 0.12, 2.55), None, 0.015)
    P.box("dam_rust", (px, -0.87, 0.72), (0.28, 0.10, 0.44), None, 0.01)
    P.box("dam_steel", (px + (0.20 if px < SX else -0.20), -0.68, 2.32), (0.06, 0.14, 3.70), None, 0.005)
for gz in (1.42, 2.52, 3.62):
    P.box("dam_gunmetal", (SX, -0.74, gz), (0.78, 0.22, 0.20), None, 0.015)
    P.box("dam_steel", (SX, -0.86, gz), (0.64, 0.08, 0.08))
P.box("dam_armour", (SX, -0.10, 4.22), (1.26, 1.62, 0.44), None, 0.03)
P.box("dam_gunmetal", (SX, -0.10, 4.46), (1.16, 1.50, 0.10), None, 0.015)
for ix in (-1.56, -1.22, -0.88):
    P.cyl("dam_ceramic", (ix, -0.44, 4.48), (ix, -0.44, 4.86), 0.082, seg=10)
    P.cyl("dam_copper", (ix, 0.24, 4.48), (ix, 0.24, 4.82), 0.092, seg=10)
    P.box("dam_redglow", (ix, -0.92, 4.24), (0.14, 0.06, 0.14))
P.cyl("dam_copper", (-1.64, -0.44, 4.86), (-0.80, -0.44, 4.86), 0.048, seg=8)
P.cyl("dam_copper", (-1.64, 0.24, 4.82), (-0.80, 0.24, 4.82), 0.048, seg=8)

SH_POS = V((SX, -0.92, 2.02))
SH_ROT = rot_x(radians(-10.0))
P.box("dam_gunmetal", SH_POS, (0.90, 0.12, 0.86), SH_ROT, 0.02)
P.box("team_color", SH_POS + V((0, -0.05, 0)), (0.78, 0.08, 0.74), SH_ROT, 0.015)

surge_tower = fin(P, "surge_tower", T((SX, -0.10, 0.24)))

sh_nrm = (SH_ROT @ V((0.0, -1.0, 0.0))).normalized()
sh_up = (SH_ROT @ V((0.0, 0.0, 1.0))).normalized()
dam_fang = fang(C, FANG, "dam_fang", SH_POS + sh_nrm * 0.095, sh_nrm, sh_up, 0.62, surge_tower)
bm_f = bmesh.new()
bm_f.from_mesh(dam_fang.data)
for f in bm_f.faces:
    if f.normal.dot(sh_nrm) < 0.0:
        f.normal_flip()
ret = bmesh.ops.extrude_face_region(bm_f, geom=bm_f.faces[:])
ext_verts = [g for g in ret["geom"] if isinstance(g, bmesh.types.BMVert)]
bmesh.ops.translate(bm_f, verts=ext_verts, vec=sh_nrm * 0.022)
bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces[:])
bm_f.to_mesh(dam_fang.data)
bm_f.free()
dam_fang.data.update()
for i_m, mat_f in enumerate(dam_fang.data.materials):
    if mat_f is not None and mat_f.name == "team_color":
        dam_fang.data.materials[i_m] = MATS["dam_black"]

P = Part()
HC = V((SX, -0.70, 3.05))
P.box("dam_gunmetal", HC, (0.52, 0.24, 0.48), None, 0.02)
P.box("dam_copper", HC + V((0, -0.06, 0)), (0.42, 0.14, 0.22), None, 0.015)
P.box("dam_amber", HC + V((0, -0.12, 0.14)), (0.28, 0.04, 0.08))
fin(P, "hoist_carriage", T(HC), surge_tower)

# ===========================================================================
# 3. SPILLWAY WALL: Recessed Gravity Core + Battered Concrete Piers + Curved Chute Beds
# ===========================================================================
P = Part()
# Recessed core dam wall pushed cleanly behind the chute curves (Y = +0.16 .. +0.64)
dam_rings = [
    [V((-0.52, 0.04, B0)), V((1.82, 0.04, B0)), V((1.82, 0.64, B0)), V((-0.52, 0.64, B0))],
    [V((-0.52, 0.22, 2.26)), V((1.82, 0.22, 2.26)), V((1.82, 0.64, 2.26)), V((-0.52, 0.64, 2.26))],
    [V((-0.52, 0.24, 2.52)), V((1.82, 0.24, 2.52)), V((1.82, 0.64, 2.52)), V((-0.52, 0.64, 2.52))],
]
P.add(mk_loft(dam_rings), "dam_concrete", False)

# Curved wet-concrete ogee spillway chute beds strictly behind water_chute_1..3 (zero poke-through!)
for gx in GATE_XS:
    for k in range(8):
        t0, t1 = k / 8.0, (k + 1) / 8.0
        y_a, z_a = chute_curve(0.16, 2.34, -0.96, 0.36, t0)
        y_b, z_b = chute_curve(0.16, 2.34, -0.96, 0.36, t1)
        mid = V((gx, (y_a + y_b) * 0.5 + 0.095, (z_a + z_b) * 0.5 - 0.105))
        ang = atan2(y_a - y_b, z_a - z_b)
        seg_len = V((0, y_b - y_a, z_b - z_a)).length + 0.04
        P.box("dam_concrete_wet", mid, (0.48, 0.12, seg_len), rot_x(ang), 0.008)

# 4 continuous battered Three-Gorges spillway piers (flush gunmetal nose trim, NO floating sticks!)
for px in PIER_XS:
    pier_rings = [
        [V((px - 0.11, -0.78, B0)), V((px + 0.11, -0.78, B0)), V((px + 0.11, 0.64, B0)), V((px - 0.11, 0.64, B0))],
        [V((px - 0.10, -0.18, 2.52)), V((px + 0.10, -0.18, 2.52)), V((px + 0.10, 0.64, 2.52)), V((px - 0.10, 0.64, 2.52))],
        [V((px - 0.10, -0.12, 2.86)), V((px + 0.10, -0.12, 2.86)), V((px + 0.10, 0.64, 2.86)), V((px - 0.10, 0.64, 2.86))],
    ]
    P.add(mk_loft(pier_rings), "dam_concrete_light", False)
    P.box("dam_concrete_wet", (px, -0.20, 0.52), (0.23, 1.18, 0.56), None, 0.015)
    # Flush inlaid gunmetal nose edge along battered pier front
    P.cyl("dam_gunmetal", (px, -0.78, B0 + 0.05), (px, -0.16, 2.62), 0.065, 0.055, seg=6)
    P.box("team_color", (px, 0.24, 2.88), (0.22, 0.72, 0.16), None, 0.015)
    P.box("dam_redglow", (px, -0.12, 2.74), (0.09, 0.06, 0.10))

P.box("dam_gunmetal", (0.65, 0.42, 2.78), (2.34, 0.42, 0.14), None, 0.015)
P.box("dam_steel", (0.65, 0.22, 2.94), (2.32, 0.04, 0.04))
P.box("dam_steel", (0.65, 0.62, 2.94), (2.32, 0.04, 0.04))

fin(P, "spillway_wall", T((0.65, 0.16, B0)))

# ===========================================================================
# 4. ANIMATED RADIAL FLOODGATES (gate_1..gate_3)
# ===========================================================================
for i, gx in enumerate(GATE_XS, start=1):
    P = Part()
    G_POS = V((gx, 0.14, 2.38))
    P.box("dam_gunmetal", G_POS, (0.46, 0.28, 0.44), rot_x(radians(14)), 0.015)
    P.box("dam_steel", G_POS + V((0, -0.12, 0.14)), (0.44, 0.08, 0.08))
    P.box("dam_copper", G_POS + V((0, -0.10, -0.14)), (0.44, 0.08, 0.08))
    P.cyl("dam_copper", G_POS + V((-0.14, 0.06, 0.18)), G_POS + V((-0.14, 0.06, 0.42)), 0.045, seg=8)
    P.cyl("dam_copper", G_POS + V((0.14, 0.06, 0.18)), G_POS + V((0.14, 0.06, 0.42)), 0.045, seg=8)
    fin(P, f"gate_{i}", T(G_POS))

# ===========================================================================
# 5. OPEN-FRONT BASE TURBINE BUNKER + EXPOSED HORIZONTAL COPPER TURBINE ROTOR
# ===========================================================================
P = Part()
# Push rear bunker wall back to Y=-0.56 so open bay cleanly showcases the copper-wound drum at Y=-1.04!
P.box("dam_armour", (0.66, -0.58, 0.80), (2.14, 0.42, 0.94), None, 0.03)
P.box("dam_gunmetal", (0.66, -0.92, 1.24), (2.20, 0.96, 0.16), None, 0.02)
P.box("dam_interior", (0.66, -0.82, 0.78), (1.76, 0.14, 0.70))
for sx_end in (-0.32, 1.64):
    P.box("dam_armour", (sx_end, -0.92, 0.78), (0.18, 0.92, 0.90), None, 0.02)
    P.box("dam_rust", (sx_end, -1.34, 0.56), (0.18, 0.08, 0.32), None, 0.01)
hazard_strip(P, -0.34, 1.66, -1.34, 1.26, 0.14, 10)
P.box("dam_redglow", (0.66, -1.41, 1.25), (0.48, 0.05, 0.07))
for cy_p in (-0.72, -0.52):
    P.tube("dam_copper", [(0.10, cy_p, 1.28), (-0.42, cy_p, 1.28), (-0.72, cy_p, 1.62), (-0.72, cy_p, 2.95)], 0.058, 8)
    P.cyl("dam_ceramic", (-0.72, cy_p, 2.35), (-0.72, cy_p, 2.52), 0.090, seg=10)
fin(P, "turbine_house", T((0.66, -0.92, 0.80)))

# Exposed Spinning Horizontal Copper-Wound Hydroelectric Rotor at Y = -1.04!
P = Part()
RT = V((0.66, -1.04, 0.78))
P.cyl("dam_steel", (-0.28, -1.04, 0.78), (1.60, -1.04, 0.78), 0.22, seg=16)
P.cyl("dam_gunmetal", (-0.24, -1.04, 0.78), (1.56, -1.04, 0.78), 0.30, seg=16)
for rx in (-0.10, 0.21, 0.52, 0.83, 1.14, 1.45):
    P.cyl("dam_copper", (rx - 0.06, -1.04, 0.78), (rx + 0.06, -1.04, 0.78), 0.35, seg=16)
    for b in range(6):
        ang = b * pi / 3.0
        pt_in = V((rx, -1.04 + cos(ang) * 0.27, 0.78 + sin(ang) * 0.27))
        pt_out = V((rx, -1.04 + cos(ang) * 0.41, 0.78 + sin(ang) * 0.41))
        P.box("dam_steel", (pt_in + pt_out) * 0.5, (0.09, 0.11, 0.042), rot_x(-ang), 0.005)
fin(P, "turbine_rotor", T(RT), sharp=0.25)

# ===========================================================================
# 6. HIGH-DETAIL WATER MESHES & SOFT SPRAY PLUMES (guaranteed outward normals!)
# ===========================================================================
# A. Upper reservoir headpond (Z = 2.40, clearly above floor 2.16 & inside 2.58 retaining walls!)
res_rows, res_cols = 10, 14
res_grid = []
for r in range(res_rows):
    fy = r / (res_rows - 1)
    y = 1.76 - fy * (1.76 - 0.58)
    res_grid.append([(-0.50 + (c / (res_cols - 1)) * 2.24, y, 2.40) for c in range(res_cols)])
mk_uv_grid_object(
    C,
    "water_reservoir",
    T((0.62, 1.17, 2.40)),
    res_grid,
    [c / (res_cols - 1) for c in range(res_cols)],
    [r / (res_rows - 1) for r in range(res_rows)],
    "dam_water_pool",
    Z,
)

# B. Three curved ski-jump waterfall sheets pouring down the spillway bays (`water_chute_1..3`)
chute_rows, chute_cols = 16, 8
for idx, gx in enumerate(GATE_XS, start=1):
    w_grid = []
    for r in range(chute_rows):
        t = r / (chute_rows - 1)
        yc, zc = chute_curve(0.14, 2.38, -1.06, 0.36, t)
        half_w = 0.22 + 0.06 * (t ** 2)
        w_grid.append([(gx - half_w + 2.0 * half_w * (c / (chute_cols - 1)), yc, zc) for c in range(chute_cols)])
    mk_uv_grid_object(
        C,
        f"water_chute_{idx}",
        T((gx, -0.32, 1.50)),
        w_grid,
        [c / (chute_cols - 1) for c in range(chute_cols)],
        [r / (chute_rows - 1) for r in range(chute_rows)],
        "dam_water_cascade",
        V((0.0, -0.85, 0.52)),
    )

# C. Front churned tailwater pool (`water_tailrace`: Z = 0.36 cleanly above 0.28 wet basin!)
tail_rows, tail_cols = 12, 18
tail_grid = []
for r in range(tail_rows):
    fy = r / (tail_rows - 1)
    y = -0.58 - fy * (1.80 - 0.58)
    tail_grid.append([(-1.72 + (c / (tail_cols - 1)) * 3.44, y, 0.36) for c in range(tail_cols)])
mk_uv_grid_object(
    C,
    "water_tailrace",
    T((0.0, -1.19, 0.36)),
    tail_grid,
    [c / (tail_cols - 1) for c in range(tail_cols)],
    [r / (tail_rows - 1) for r in range(tail_rows)],
    "dam_water_pool",
    Z,
)

# D. 6 smooth high-res plunge-pool mist/foam spray boils (`sub=3` so soft shader fades cleanly without poly corners)
SPRAY_CENTERS = (
    (-0.04, -1.18, 0.42), (0.04, -1.40, 0.37),
    (0.64, -1.20, 0.44), (0.72, -1.44, 0.38),
    (1.32, -1.18, 0.42), (1.40, -1.38, 0.37),
)
for k, sc_pt in enumerate(SPRAY_CENTERS, start=1):
    P = Part()
    P.add(mk_ico(sc_pt, 0.24 if k % 2 else 0.19, (1.40, 1.20, 0.48), None, 3), "dam_water_spray", False)
    fin(P, f"spray_{k}", T(sc_pt), sharp=0.95)

# ===========================================================================
# 7. CATASTROPHIC DAM BREACH DEATH EFFECTS (`hydro_dam_death_fx`)
# ===========================================================================
FX = bpy.data.collections.new("hydro_dam_death_fx")
bpy.context.scene.collection.children.link(FX)


def fin_fx(P, name, world):
    return finish(FX, P, name, world, None)


P = Part()
P.add(mk_ico((0.20, -0.35, 1.85), 0.54, (1.10, 1.10, 0.90)), "dam_spark", True)
fin_fx(P, "Flash_Dam", T((0.20, -0.35, 1.85)))

# Arched curving teal + whitewater surge wave (instead of a boxy cube!)
P = Part()
for k in range(5):
    kx = -0.35 + k * 0.46
    ky = -0.82 - 0.24 * sin(pi * k / 4.0)
    P.cyl("dam_water_cascade", (kx, ky, 0.30), (kx, ky - 0.32, 1.05), 0.42, 0.18, seg=10)
    P.add(mk_ico((kx, ky - 0.18, 0.85), 0.30, (1.2, 1.0, 0.75), None, 2), "dam_water_spray", False)
fin_fx(P, "fx_surge_wave", T((0.65, -0.95, 0.72)))

# 3 towering vertical whitewater breach geysers
for k, gx in enumerate(GATE_XS, start=1):
    P = Part()
    P.cyl("dam_water_cascade", (gx, -0.25, 0.65), (gx, -0.35, 3.35), 0.34, 0.12, seg=10)
    P.cyl("dam_water_spray", (gx, -0.25, 0.75), (gx, -0.35, 3.55), 0.42, 0.16, seg=10)
    fin_fx(P, f"fx_geyser_{k}", T((gx, -0.25, 0.90)))

for k in range(8):
    a = k * 2.0 * pi / 8.0
    r = random.uniform(0.35, 1.45)
    sc = (0.15 + cos(a) * r, -0.25 + sin(a) * r, random.uniform(1.1, 3.1))
    P = Part()
    P.add(mk_ico(sc, random.uniform(0.42, 0.68), (1.1, 1.1, 0.85)), "dam_smoke", True)
    fin_fx(P, f"fx_smoke_{k + 1}", T(sc))

debris_mats = ["dam_concrete", "dam_armour", "dam_gunmetal", "dam_rust", "dam_copper", "dam_hazard"]
for k in range(10):
    a = k * 2.0 * pi / 10.0
    r = random.uniform(0.3, 1.35)
    dc = (0.10 + cos(a) * r, -0.20 + sin(a) * r, random.uniform(0.9, 2.8))
    P = Part()
    P.box(debris_mats[k % len(debris_mats)], dc,
          (random.uniform(0.22, 0.48), random.uniform(0.18, 0.38), random.uniform(0.10, 0.26)), None, 0.012)
    fin_fx(P, f"fx_debris_{k + 1}", T(dc))

os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_mainfile(filepath=OUT)
total_tris = sum(len(o.data.polygons) * 2 for o in C.all_objects if o.type == "MESH")
print(f"SAVED {OUT} ({len(C.all_objects)} dam objects, ~{total_tris} tris; {len(FX.all_objects)} death_fx objects)")
