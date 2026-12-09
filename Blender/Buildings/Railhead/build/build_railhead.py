"""Builds Railhead.blend from nothing: the shared Forward Railhead (docs/RAILHEAD_MODEL.md),
a 4 x 4 m freight halt and jib-crane train stop used by both Cyborgs and Arthurian Knights.

  blender --background --python-exit-code 1 --python build_railhead.py

Everything is rebuilt each run. Front boarding steps face -Y (becomes +Z in Godot), Z up, base on Z = 0,
strictly inside the 4 x 4 m footprint ([-1.96, +1.96] in X and Y). Helpers come from
../../Foundry/build/building_kit.py, and animate_railhead.py adds Idle, Run, Build, Die, and Death clips.
"""
import bpy
import os
import sys
import random
from math import sin, cos, atan2, radians, pi, sqrt
from mathutils import Vector as V, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.environ.get("SL_BUILDING_KIT") or os.path.normpath(os.path.join(HERE, "..", "..", "Foundry", "build"))
sys.path.insert(0, KIT)
import importlib
import building_kit
importlib.reload(building_kit)
from building_kit import *  # noqa: F401,F403

OUT = os.path.normpath(os.path.join(HERE, "..", "Railhead.blend"))
random.seed(71)
bpy.ops.wm.read_factory_settings(use_empty=True)

# ---------------------------------------------------------------- Materials
# Named to align with Blender/lib/painterly_bake.py categories:
# stone, metal_dark, metal_trim, wood, organic, plus preserved team_color & emissive glass.
material("rhd_stone", (0.56, 0.54, 0.49), 0.0, 0.86)
material("rhd_flag", (0.48, 0.46, 0.42), 0.0, 0.88)
material("rhd_stone_dark", (0.31, 0.30, 0.28), 0.0, 0.90)
material("rhd_steel_dark", (0.14, 0.16, 0.19), 0.72, 0.46)
material("rhd_steel_trim", (0.44, 0.47, 0.51), 0.82, 0.32)
material("rhd_brass", (0.68, 0.46, 0.16), 0.72, 0.34)
material("rhd_timber", (0.34, 0.21, 0.10), 0.0, 0.78)
material("rhd_timber_dark", (0.16, 0.10, 0.05), 0.0, 0.84)
material("rhd_timber_olive", (0.24, 0.27, 0.14), 0.0, 0.82)
material("rhd_cloth_canvas", (0.32, 0.34, 0.18), 0.0, 0.86)
material("rhd_leather", (0.15, 0.09, 0.045), 0.0, 0.68)
material("team_color", (0.04, 0.14, 0.52), 0.12, 0.54)
material("team_color_shadow", (0.018, 0.055, 0.24), 0.08, 0.64)
# Preserved emissive station lantern core (cyan rail-network signal)
material("rhd_signal_glass", (0.04, 0.84, 0.98), 0.05, 0.14, (0.06, 0.88, 1.0), 2.8)
# Death FX materials (in railhead_death_fx only, never baked)
material("rhd_fx_smoke", (0.18, 0.17, 0.16), 0.0, 1.0)
material("rhd_fx_fire", (0.95, 0.42, 0.06), 0.0, 0.5, (1.0, 0.44, 0.06), 5.0)
material("rhd_fx_spark", (1.0, 0.88, 0.52), 0.0, 0.4, (1.0, 0.82, 0.45), 8.0)

C = bpy.data.collections.new("railhead")
bpy.context.scene.collection.children.link(C)
ROOT = empty(C, "railhead_root", Matrix.Identity(4), None, 0.5)

T = Matrix.Translation


def fin(part, name, world, parent=ROOT, sharp=0.87):
    return finish(C, part, name, world, parent, sharp)


def chamfer_poly(hx, hy, ch):
    """CCW 2D octagon: rectangle [-hx, hx] x [-hy, hy] with 45-degree corner chamfers."""
    return [
        (-hx + ch, -hy), (hx - ch, -hy),
        (hx, -hy + ch), (hx, hy - ch),
        (hx - ch, hy), (-hx + ch, hy),
        (-hx, hy - ch), (-hx, -hy + ch),
    ]


def crate(part, cx, cy, z0, sx, sy, sz, yaw_deg, body_mat="rhd_timber", frame_mat="rhd_timber_dark", strap_mat="rhd_steel_dark"):
    """Detailed timber shipping crate with recessed slat panels, corner rails, diagonal brace, and iron corner straps."""
    R = Matrix.Rotation(radians(yaw_deg), 4, "Z")
    base = V((cx, cy, z0))

    def wp(lx, ly, lz):
        return base + (R @ V((lx, ly, lz)))

    # Core slatted body
    part.box(body_mat, wp(0, 0, sz * 0.5), (sx - 0.03, sy - 0.03, sz - 0.03), R, 0.008)
    # Recessed horizontal plank grooves suggested by slightly raised horizontal slats
    for iz in (0.28, 0.52, 0.74):
        part.box(body_mat, wp(0, -sy * 0.495, sz * iz), (sx - 0.07, 0.012, sz * 0.16), R, 0.003)
        part.box(body_mat, wp(0, sy * 0.495, sz * iz), (sx - 0.07, 0.012, sz * 0.16), R, 0.003)
    # Perimeter frame stiles (4 vertical corner posts + 8 horizontal top/bottom rails)
    ft = 0.055
    for dx in (-1, 1):
        for dy in (-1, 1):
            part.box(frame_mat, wp(dx * (sx * 0.5 - ft * 0.45), dy * (sy * 0.5 - ft * 0.45), sz * 0.5),
                     (ft, ft, sz), R, 0.006)
    for dz in (ft * 0.5, sz - ft * 0.5):
        for dy in (-1, 1):
            part.box(frame_mat, wp(0, dy * (sy * 0.5 - ft * 0.45), dz), (sx, ft, ft), R, 0.005)
        for dx in (-1, 1):
            part.box(frame_mat, wp(dx * (sx * 0.5 - ft * 0.45), 0, dz), (ft, sy, ft), R, 0.005)
    # Diagonal cross-brace on front & right visible faces
    part.beam(frame_mat, wp(-sx * 0.42, -sy * 0.49, ft), wp(sx * 0.42, -sy * 0.49, sz - ft), 0.045, 0.02, 0.004)
    part.beam(frame_mat, wp(sx * 0.49, -sy * 0.42, ft), wp(sx * 0.49, sy * 0.42, sz - ft), 0.045, 0.02, 0.004)
    # Iron corner reinforcement straps at top corners
    st = 0.018
    for dx in (-1, 1):
        for dy in (-1, 1):
            part.box(strap_mat, wp(dx * (sx * 0.5 - 0.03), dy * (sy * 0.5 - 0.03), sz - 0.032),
                     (0.085, 0.085, 0.068), R, 0.004)


def canvas_bale(part, cx, cy, z0, sx, sy, sz, yaw_deg):
    """Strapped olive-canvas military freight bundle with bevelled cushioned body, leather straps & brass buckles."""
    R = Matrix.Rotation(radians(yaw_deg), 4, "Z")
    base = V((cx, cy, z0))

    def wp(lx, ly, lz):
        return base + (R @ V((lx, ly, lz)))

    # Rounded canvas bundle body (bevelled box + subtle top crown)
    part.box("rhd_cloth_canvas", wp(0, 0, sz * 0.48), (sx, sy, sz * 0.96), R, min(sx, sy, sz) * 0.18)
    part.box("rhd_cloth_canvas", wp(0, 0, sz * 0.92), (sx * 0.86, sy * 0.86, sz * 0.16), R, 0.035)
    # Two wrapped leather lashing straps across width + top brass buckles
    for lx in (-sx * 0.25, sx * 0.25):
        part.box("rhd_leather", wp(lx, 0, sz * 0.50), (0.048, sy + 0.024, sz + 0.018), R, 0.008)
        part.box("rhd_brass", wp(lx, 0, sz + 0.012), (0.064, 0.064, 0.024), R, 0.004)
    # End cinch cord strap
    part.box("rhd_leather", wp(0, 0, sz * 0.50), (sx + 0.020, 0.040, sz * 0.92), R, 0.007)


# ================================================================= 1. Plinth (chamfered stone-concrete pad + boarding steps)
DECK_Z = 0.44
P = Part()

# Lower foundation stone footing: Z = 0.00..0.16, 3.90 x 3.90 m with 0.42 m corner chamfers
P.add(mk_prism(chamfer_poly(1.95, 1.95, 0.42), (0, 0, 0), X, Y, 0.0, 0.16), "rhd_stone_dark", True)
# Mid stepped stone plinth body: Z = 0.15..0.41, 3.78 x 3.78 m with 0.38 m corner chamfers
P.add(mk_prism(chamfer_poly(1.89, 1.89, 0.38), (0, 0, 0), X, Y, 0.15, 0.41), "rhd_stone", True)
# Upper deck core concrete slab: Z = 0.38..0.435, recessed inside perimeter coping
P.add(mk_prism(chamfer_poly(1.66, 1.66, 0.28), (0, 0, 0), X, Y, 0.38, DECK_Z - 0.005), "rhd_flag", True)

# Scored deck concrete paving slabs (bevelled slightly proud at Z = 0.44 so expansion seams catch baked AO)
slab_coords = [
    (-1.02, -0.92, 1.18, 1.24),
    (0.24, -0.92, 1.26, 1.24),
    (-0.98, 0.56, 1.26, 1.48),
    (0.42, 0.56, 1.38, 1.48),
]
for sx_c, sy_c, sw, sd in slab_coords:
    P.box("rhd_flag", (sx_c, sy_c, DECK_Z - 0.015), (sw, sd, 0.036), None, 0.012)

# Perimeter dressed stone kerb coping blocks (Z = 0.40..0.465) with clean joint seams
# Back edge (+Y = +1.76), 5 blocks
for i in range(5):
    bx = -1.24 + i * 0.62
    P.box("rhd_stone", (bx, 1.76, 0.43), (0.59, 0.26, 0.075), None, 0.016)
# Left edge (-X = -1.76), 5 blocks
for i in range(5):
    by = -1.24 + i * 0.62
    P.box("rhd_stone", (-1.76, by, 0.43), (0.26, 0.59, 0.075), None, 0.016)
# Right edge (+X = +1.76), 5 blocks
for i in range(5):
    by = -1.24 + i * 0.62
    P.box("rhd_stone", (1.76, by, 0.43), (0.26, 0.59, 0.075), None, 0.016)
# Front edge (-Y = -1.76), left and right of recessed boarding staircase (stair gap X in [-0.58, +0.58])
P.box("rhd_stone", (-1.22, -1.76, 0.43), (0.64, 0.26, 0.075), None, 0.016)
P.box("rhd_stone", (-0.74, -1.76, 0.43), (0.28, 0.26, 0.075), None, 0.016)
P.box("rhd_stone", (0.74, -1.76, 0.43), (0.28, 0.26, 0.075), None, 0.016)
P.box("rhd_stone", (1.22, -1.76, 0.43), (0.64, 0.26, 0.075), None, 0.016)
# Four 45-degree chamfered corner coping stones
for sx_s in (-1, 1):
    for sy_s in (-1, 1):
        R45 = Matrix.Rotation(radians(45 if sx_s * sy_s < 0 else -45), 4, "Z")
        P.box("rhd_stone", (sx_s * 1.62, sy_s * 1.62, 0.43), (0.56, 0.26, 0.075), R45, 0.016)

# Front recessed 3-step stone boarding staircase (faces -Y toward track/camera)
# Cheek walls framing the stairs
for sx_s in (-1, 1):
    P.box("rhd_stone", (sx_s * 0.60, -1.68, 0.25), (0.14, 0.56, 0.44), None, 0.014)
    P.box("rhd_stone_dark", (sx_s * 0.60, -1.94, 0.10), (0.16, 0.08, 0.20), None, 0.01)
# Three crisp stair treads rising from ground to deck
P.box("rhd_stone", (0.0, -1.86, 0.075), (1.06, 0.22, 0.15), None, 0.012)
P.box("rhd_stone", (0.0, -1.67, 0.155), (1.06, 0.22, 0.31), None, 0.012)
P.box("rhd_stone", (0.0, -1.48, 0.220), (1.06, 0.22, 0.44), None, 0.012)
# Subtle dark riser shadow strips under step nosings
P.box("rhd_stone_dark", (0.0, -1.77, 0.14), (1.04, 0.03, 0.03), None, 0.004)
P.box("rhd_stone_dark", (0.0, -1.58, 0.29), (1.04, 0.03, 0.03), None, 0.004)

# Edge tie-down steel mooring cleats / freight bumper plates on apron edge
for bx, by in ((-1.05, -1.72), (0.98, -1.72), (1.72, -0.35)):
    P.box("rhd_steel_dark", (bx, by, 0.475), (0.20, 0.10, 0.03), None, 0.005)
    P.cyl("rhd_steel_trim", (bx - 0.06, by, 0.48), (bx - 0.06, by, 0.535), 0.022, 0.020, seg=8)
    P.cyl("rhd_steel_trim", (bx + 0.06, by, 0.48), (bx + 0.06, by, 0.535), 0.022, 0.020, seg=8)

# Small recessed iron drainage grate near front-right apron
P.box("rhd_steel_dark", (0.72, -1.16, DECK_Z + 0.004), (0.34, 0.24, 0.014), None, 0.003)
for gx in (-0.11, -0.055, 0.0, 0.055, 0.11):
    P.box("rhd_stone_dark", (0.72 + gx, -1.16, DECK_Z + 0.010), (0.022, 0.18, 0.008), None, 0.001)

plinth = fin(P, "plinth", Matrix.Identity(4))

# ================================================================= 2. Shelter Frame (riveted steel posts & timber braces)
# Back-left of deck: X in [-1.46, +1.08], Y in [+0.18, +1.50]
# Leaves right edge open for the iron lattice signal mast so it frames the silhouette cleanly from the game camera.
# Roof slopes gently DOWN toward the open apron (-Y): back Z = 2.48, front eave Z = 2.16
SH_X0, SH_X1 = -1.46, 1.08
SH_Y_F, SH_Y_B = 0.18, 1.50
Z_F, Z_B = 2.16, 2.48
ROOF_SLOPE = atan2(Z_B - Z_F, SH_Y_B - SH_Y_F)  # ~ +13.6 deg tilt

P = Part()
posts = [
    (SH_X0, SH_Y_F, Z_F),
    (SH_X1, SH_Y_F, Z_F),
    (SH_X0, SH_Y_B, Z_B),
    (SH_X1, SH_Y_B, Z_B),
]
for px, py, pz in posts:
    # Bolted steel column base plate + plinth shoe
    P.box("rhd_steel_dark", (px, py, DECK_Z + 0.03), (0.28, 0.28, 0.06), None, 0.008)
    P.box("rhd_steel_dark", (px, py, DECK_Z + 0.11), (0.20, 0.20, 0.12), None, 0.008)
    for bdx in (-0.10, 0.10):
        for bdy in (-0.10, 0.10):
            P.cyl("rhd_steel_trim", (px + bdx, py + bdy, DECK_Z + 0.05), (px + bdx, py + bdy, DECK_Z + 0.085), 0.018, 0.016, seg=6)
    # Flanged H-beam column (central web + front/back flanges)
    col_h = pz - DECK_Z - 0.06
    col_cz = DECK_Z + 0.06 + col_h * 0.5
    P.box("rhd_steel_dark", (px, py, col_cz), (0.065, 0.145, col_h), None, 0.005)
    P.box("rhd_steel_dark", (px, py - 0.065, col_cz), (0.15, 0.036, col_h), None, 0.005)
    P.box("rhd_steel_dark", (px, py + 0.065, col_cz), (0.15, 0.036, col_h), None, 0.005)
    # Column rivets along front flange
    for rz in (0.78, 1.12, 1.46, 1.80):
        if rz < pz - 0.15:
            P.rivet((px - 0.045, py - 0.085, rz), (0, -1, 0), 0.016, "rhd_steel_trim")
            P.rivet((px + 0.045, py - 0.085, rz), (0, -1, 0), 0.016, "rhd_steel_trim")

# Horizontal steel front & back header girders
span_x = (SH_X1 - SH_X0) + 0.46
mid_x = (SH_X0 + SH_X1) * 0.5
P.box("rhd_steel_dark", (mid_x, SH_Y_F, Z_F - 0.04), (span_x, 0.15, 0.17), None, 0.008)
P.box("rhd_steel_dark", (mid_x, SH_Y_B, Z_B - 0.04), (span_x, 0.15, 0.17), None, 0.008)
# Front girder rivet row
for i in range(11):
    rx = SH_X0 - 0.12 + i * ((SH_X1 - SH_X0 + 0.24) / 10.0)
    P.rivet((rx, SH_Y_F - 0.076, Z_F - 0.01), (0, -1, 0), 0.017, "rhd_brass")
    P.rivet((rx, SH_Y_F - 0.076, Z_F - 0.075), (0, -1, 0), 0.017, "rhd_brass")

# Sloped steel end rafters & warm-timber intermediate rafters + purlins
for rx in (SH_X0, SH_X1):
    P.beam("rhd_steel_dark", (rx, SH_Y_F - 0.28, Z_F - 0.07), (rx, SH_Y_B + 0.22, Z_B + 0.05), 0.11, 0.14, 0.008)
for rx in (-0.82, -0.19, 0.44):
    P.beam("rhd_timber", (rx, SH_Y_F - 0.22, Z_F - 0.05), (rx, SH_Y_B + 0.18, Z_B + 0.05), 0.085, 0.11, 0.006)
# Longitudinal timber roof purlins under canopy
for frac in (0.15, 0.50, 0.85):
    py = SH_Y_F + (SH_Y_B - SH_Y_F) * frac
    pz = Z_F + (Z_B - Z_F) * frac + 0.02
    P.box("rhd_timber", (mid_x, py, pz), (span_x - 0.12, 0.09, 0.08), Matrix.Rotation(ROOF_SLOPE, 4, "X"), 0.005)

# Diagonal timber knee braces with riveted steel gusset brackets (signature Panel A industrial-timber joinery!)
for sx_p, dir_x in ((SH_X0, 1.0), (SH_X1, -1.0)):
    # Front-plane knee braces
    P.beam("rhd_timber", (sx_p, SH_Y_F, Z_F - 0.62), (sx_p + dir_x * 0.54, SH_Y_F, Z_F - 0.08), 0.085, 0.085, 0.006)
    P.box("rhd_steel_dark", (sx_p + dir_x * 0.07, SH_Y_F, Z_F - 0.14), (0.18, 0.16, 0.18), None, 0.005)
    # Back-plane knee braces
    P.beam("rhd_timber", (sx_p, SH_Y_B, Z_B - 0.62), (sx_p + dir_x * 0.54, SH_Y_B, Z_B - 0.08), 0.085, 0.085, 0.006)
    # Side-plane knee braces (front & back posts bracing toward center)
    P.beam("rhd_timber", (sx_p, SH_Y_F, Z_F - 0.58), (sx_p, SH_Y_F + 0.46, Z_F + 0.03), 0.085, 0.085, 0.006)
    P.beam("rhd_timber", (sx_p, SH_Y_B, Z_B - 0.58), (sx_p, SH_Y_B - 0.46, Z_B - 0.12), 0.085, 0.085, 0.006)

# Rear safety cross-rail between back posts so shelter reads solid from behind
P.box("rhd_steel_dark", (mid_x, SH_Y_B, 1.24), (SH_X1 - SH_X0, 0.06, 0.09), None, 0.005)
P.box("rhd_timber_dark", (mid_x, SH_Y_B, 0.84), (SH_X1 - SH_X0, 0.055, 0.12), None, 0.005)

shelter_frame = fin(P, "shelter_frame", Matrix.Identity(4))

# ================================================================= 3. Canopy (team_color corrugated standing-seam roof)
CANOPY_C = V((mid_x, (SH_Y_F + SH_Y_B) * 0.5 - 0.04, (Z_F + Z_B) * 0.5 + 0.08))
CANOPY_R = Matrix.Rotation(ROOF_SLOPE, 4, "X")
CANOPY_W = 3.04
CANOPY_D = 1.94

P = Part()


def cp(lx, ly, lz):
    return CANOPY_C + (CANOPY_R @ V((lx, ly, lz)))


# Underside team_color_shadow backing deck
P.box("team_color_shadow", cp(0, 0, -0.028), (CANOPY_W - 0.06, CANOPY_D - 0.06, 0.042), CANOPY_R, 0.005)
# Main sloped team_color roof sheet
P.box("team_color", cp(0, 0, 0.012), (CANOPY_W - 0.04, CANOPY_D - 0.04, 0.048), CANOPY_R, 0.008)

# 11 bold corrugated standing-seam ribs running front-to-back across the slope
N_RIBS = 11
for i in range(N_RIBS):
    rx = -CANOPY_W * 0.46 + i * (CANOPY_W * 0.92 / (N_RIBS - 1))
    # Raised trapezoidal standing-seam rib (team_color) + shadow valley strip beside it
    P.box("team_color", cp(rx, 0, 0.054), (0.072, CANOPY_D - 0.02, 0.056), CANOPY_R, 0.012)
    if i < N_RIBS - 1:
        vx = rx + (CANOPY_W * 0.92 / (N_RIBS - 1)) * 0.5
        P.box("team_color_shadow", cp(vx, 0, 0.033), (0.042, CANOPY_D - 0.08, 0.016), CANOPY_R, 0.003)

# Dark riveted iron perimeter fascia & eaves trim framing the team_color roof
P.box("rhd_steel_dark", cp(0, -CANOPY_D * 0.5 + 0.01, -0.005), (CANOPY_W + 0.04, 0.07, 0.115), CANOPY_R, 0.008)
P.box("rhd_steel_dark", cp(0, CANOPY_D * 0.5 - 0.01, 0.025), (CANOPY_W + 0.04, 0.07, 0.115), CANOPY_R, 0.008)
for sx_s in (-1, 1):
    P.box("rhd_steel_dark", cp(sx_s * (CANOPY_W * 0.5 - 0.01), 0, 0.010), (0.075, CANOPY_D + 0.02, 0.115), CANOPY_R, 0.008)
# Subtle fascia rivets on front drip edge
for i in range(9):
    rx = -CANOPY_W * 0.44 + i * (CANOPY_W * 0.88 / 8.0)
    P.rivet(cp(rx, -CANOPY_D * 0.5 - 0.028, -0.005), CANOPY_R @ V((0, -1, 0)), 0.016, "rhd_steel_trim")

canopy = fin(P, "canopy", T(CANOPY_C))

# ================================================================= 4. Cargo Crates & Strapped Canvas Bales
P = Part()
# Right-side shelter cargo stack (olive bottom crate + oak rear crate + stacked top oak crate)
crate(P, 0.64, 0.48, DECK_Z, 0.74, 0.60, 0.54, 6.0, body_mat="rhd_timber_olive", frame_mat="rhd_timber_dark")
crate(P, 0.68, 1.10, DECK_Z, 0.60, 0.54, 0.52, -5.0, body_mat="rhd_timber", frame_mat="rhd_timber_dark")
crate(P, 0.62, 0.68, DECK_Z + 0.54, 0.54, 0.50, 0.48, -13.0, body_mat="rhd_timber", frame_mat="rhd_timber_dark")
# Inner-left sheltered crate
crate(P, -0.62, 0.88, DECK_Z, 0.58, 0.54, 0.48, 9.0, body_mat="rhd_timber", frame_mat="rhd_timber_dark")
cargo_crates = fin(P, "cargo_crates", T((0.28, 0.74, DECK_Z)))

P = Part()
# Front-left strapped olive-canvas freight bales positioned right under the jib crane hook
canvas_bale(P, -0.58, -0.74, DECK_Z, 0.56, 0.44, 0.40, 18.0)
canvas_bale(P, -0.18, -0.56, DECK_Z, 0.52, 0.42, 0.36, -12.0)
canvas_bale(P, -0.38, -0.66, DECK_Z + 0.38, 0.46, 0.36, 0.30, 8.0)
cargo_bales = fin(P, "cargo_bales", T((-0.40, -0.66, DECK_Z)))

# ================================================================= 5. Swivelling Corner Jib Crane
CRANE_POS = V((-1.32, -0.94, DECK_Z))
TURRET_Z = DECK_Z + 0.34
CRANE_YAW = radians(22.0)  # points inward/slightly back toward the canvas bales at (-0.44, -0.62)

# 5a. Static bolted iron pedestal (crane_base)
P = Part()
P.add(mk_prism(chamfer_poly(0.28, 0.28, 0.08), CRANE_POS, X, Y, 0.0, 0.08), "rhd_steel_dark", True)
for a in range(8):
    ang = a * pi / 4.0 + pi / 8.0
    bx = CRANE_POS.x + cos(ang) * 0.22
    by = CRANE_POS.y + sin(ang) * 0.22
    P.cyl("rhd_brass", (bx, by, DECK_Z + 0.07), (bx, by, DECK_Z + 0.115), 0.017, 0.015, seg=6)
P.cyl("rhd_steel_dark", CRANE_POS + V((0, 0, 0.07)), CRANE_POS + V((0, 0, 0.30)), 0.21, 0.18, seg=12)
P.cyl("rhd_steel_trim", CRANE_POS + V((0, 0, 0.28)), CRANE_POS + V((0, 0, 0.35)), 0.195, 0.195, seg=12)
crane_base = fin(P, "crane_base", T(CRANE_POS))

# 5b. Swivelling turret + winch gearbox housing (crane_turret, child of crane_base)
TURRET_W = T(V((CRANE_POS.x, CRANE_POS.y, TURRET_Z))) @ Matrix.Rotation(CRANE_YAW, 4, "Z")
P = Part()


def tp(lx, ly, lz):
    return TURRET_W @ V((lx, ly, lz))


TR_R = Matrix.Rotation(CRANE_YAW, 4, "Z")
# Turntable slewing plate + twin A-frame steel cheek housings
P.box("rhd_steel_dark", tp(-0.04, 0, 0.05), (0.48, 0.34, 0.09), TR_R, 0.010)
for dy in (-0.115, 0.115):
    P.box("rhd_steel_dark", tp(0.02, dy, 0.24), (0.36, 0.055, 0.36), TR_R, 0.008)
    P.rivet(tp(0.12, dy + (0.03 if dy > 0 else -0.03), 0.34), TR_R @ V((0, 1 if dy > 0 else -1, 0)), 0.018, "rhd_brass")
    P.rivet(tp(-0.08, dy + (0.03 if dy > 0 else -0.03), 0.34), TR_R @ V((0, 1 if dy > 0 else -1, 0)), 0.018, "rhd_brass")
# Rear winch drum & counterweight gearbox extending -X in turret local space (stays inside footprint)
P.box("rhd_steel_dark", tp(-0.28, 0, 0.16), (0.28, 0.30, 0.26), TR_R, 0.014)
P.cyl("rhd_steel_trim", tp(-0.22, -0.17, 0.22), tp(-0.22, 0.17, 0.22), 0.085, 0.085, seg=12)
P.cyl("rhd_steel_dark", tp(-0.22, -0.19, 0.22), tp(-0.22, -0.15, 0.22), 0.12, 0.12, seg=12)
P.cyl("rhd_steel_dark", tp(-0.22, 0.15, 0.22), tp(-0.22, 0.19, 0.22), 0.12, 0.12, seg=12)
# Boom pivot axle pin & rear guy-anchor pin
P.cyl("rhd_brass", tp(0.08, -0.17, 0.24), tp(0.08, 0.17, 0.24), 0.032, 0.032, seg=10)
P.cyl("rhd_steel_trim", tp(-0.08, -0.16, 0.38), tp(-0.08, 0.16, 0.38), 0.024, 0.024, seg=8)
# Hand crank wheel on outer side of winch
P.cyl("rhd_brass", tp(-0.28, -0.19, 0.18), tp(-0.28, -0.24, 0.18), 0.022, 0.022, seg=8)
P.box("rhd_steel_trim", tp(-0.28, -0.24, 0.23), (0.028, 0.022, 0.12), TR_R, 0.004)
crane_turret = fin(P, "crane_turret", TURRET_W, crane_base)

# 5c. Angled Lattice Jib Boom (crane_boom, child of crane_turret, pivoted at boom heel pin)
BOOM_PIVOT = tp(0.08, 0.0, 0.24)
BOOM_W = T(BOOM_PIVOT) @ TR_R
BOOM_TIP_L = V((0.86, 0.0, 0.96))  # local boom tip relative to BOOM_W -> world ~ (-0.45, -0.58, 1.98)
BOOM_TIP = BOOM_W @ BOOM_TIP_L

P = Part()
# Twin steel boom side girders reaching from heel pin to tip pulley
for dy in (-0.075, 0.075):
    p0 = BOOM_W @ V((0.0, dy, 0.0))
    p1 = BOOM_W @ (BOOM_TIP_L + V((0.0, dy * 0.72, 0.0)))
    P.beam("rhd_steel_dark", p0, p1, 0.044, 0.092, 0.006)
# Cross-ties and lattice X-bracing between twin boom rails
for k in range(4):
    f0 = (k + 0.35) / 4.2
    f1 = (k + 1.15) / 4.2
    a_l = BOOM_W @ (BOOM_TIP_L * f0 + V((0, -0.068, 0)))
    a_r = BOOM_W @ (BOOM_TIP_L * f0 + V((0, 0.068, 0)))
    b_l = BOOM_W @ (BOOM_TIP_L * f1 + V((0, -0.060, 0)))
    b_r = BOOM_W @ (BOOM_TIP_L * f1 + V((0, 0.060, 0)))
    P.beam("rhd_steel_dark", a_l, a_r, 0.032, 0.036, 0.004)
    P.beam("rhd_steel_dark", a_l, b_r, 0.024, 0.024, 0.003)
    P.beam("rhd_steel_dark", a_r, b_l, 0.024, 0.024, 0.003)
# Upper hoist cable / tension stay from winch top pin up to boom tip sheave
P.cyl("rhd_steel_trim", tp(-0.18, 0.0, 0.30), BOOM_TIP + V((0, 0, 0.05)), 0.013, 0.013, seg=8)
# Boom tip sheave fork plates + grooved pulley wheel
for dy in (-0.058, 0.058):
    P.box("rhd_steel_dark", BOOM_W @ (BOOM_TIP_L + V((0.02, dy, 0.0))), (0.19, 0.026, 0.19), TR_R, 0.006)
P.cyl("rhd_steel_trim", BOOM_W @ (BOOM_TIP_L + V((0.03, -0.045, 0.0))),
      BOOM_W @ (BOOM_TIP_L + V((0.03, 0.045, 0.0))), 0.088, 0.088, seg=14)
P.cyl("rhd_brass", BOOM_W @ (BOOM_TIP_L + V((0.03, -0.082, 0.0))),
      BOOM_W @ (BOOM_TIP_L + V((0.03, 0.082, 0.0))), 0.024, 0.024, seg=8)
crane_boom = fin(P, "crane_boom", BOOM_W, crane_turret)

# 5d. Hanging Steel Cable & Forged Cargo Hook (crane_hook, child of crane_boom, pivoted at pulley sheave)
HOOK_TOP = BOOM_W @ (BOOM_TIP_L + V((0.06, 0.0, -0.02)))
P = Part()
CABLE_LEN = 0.62
HOOK_BLK = HOOK_TOP - V((0, 0, CABLE_LEN))
P.cyl("rhd_steel_trim", HOOK_TOP, HOOK_BLK + V((0, 0, 0.06)), 0.013, 0.013, seg=8)
# Weighted iron hook block & brass swivel collar
P.box("rhd_steel_dark", HOOK_BLK, (0.095, 0.065, 0.13), TR_R, 0.012)
P.cyl("rhd_brass", HOOK_BLK - V((0, 0, 0.06)), HOOK_BLK - V((0, 0, 0.10)), 0.026, 0.022, seg=8)
# Forged curved J-hook hanging down toward the canvas bales
hook_pts = [
    HOOK_BLK - V((0, 0, 0.09)),
    HOOK_BLK - V((0, 0, 0.145)),
    HOOK_BLK + (TR_R @ V((0.045, 0, -0.195))),
    HOOK_BLK + (TR_R @ V((0.015, 0, -0.255))),
    HOOK_BLK + (TR_R @ V((-0.048, 0, -0.245))),
    HOOK_BLK + (TR_R @ V((-0.062, 0, -0.195))),
]
P.tube("rhd_steel_trim", hook_pts, 0.018, seg=8)
crane_hook = fin(P, "crane_hook", T(HOOK_TOP), crane_boom)

# ================================================================= 6. Iron Lattice Signal Mast, Lantern & Pennant
# Placed on the right flank beside the front-right shelter corner so it frames the right silhouette cleanly
# from the RTS front-right camera without crossing over the shelter roof or boarding steps.
MAST_POS = V((1.44, -0.14, DECK_Z))
MAST_H = 3.24  # top of lattice at Z = 3.68, finial tip at Z = 4.02

P = Part()
# Cast-iron octagonal pedestal base + collar
P.add(mk_prism(chamfer_poly(0.24, 0.24, 0.07), MAST_POS, X, Y, 0.0, 0.09), "rhd_steel_dark", True)
P.add(mk_prism(chamfer_poly(0.17, 0.17, 0.05), MAST_POS, X, Y, 0.08, 0.30), "rhd_steel_dark", True)
for dx in (-0.17, 0.17):
    for dy in (-0.17, 0.17):
        P.cyl("rhd_brass", MAST_POS + V((dx, dy, 0.08)), MAST_POS + V((dx, dy, 0.12)), 0.016, 0.014, seg=6)

# Tapered 4-leg open-lattice iron truss tower (8 horizontal bays with crisp X-bracing)
Z0_L = DECK_Z + 0.28
Z1_L = DECK_Z + MAST_H
R0_L, R1_L = 0.125, 0.062
N_BAYS = 8


def leg_pt(frac, sx_s, sy_s):
    r = R0_L + (R1_L - R0_L) * frac
    return V((MAST_POS.x + sx_s * r, MAST_POS.y + sy_s * r, Z0_L + (Z1_L - Z0_L) * frac))


for sx_s in (-1, 1):
    for sy_s in (-1, 1):
        P.cyl("rhd_steel_dark", leg_pt(0.0, sx_s, sy_s), leg_pt(1.0, sx_s, sy_s), 0.024, 0.017, seg=6)

corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
for b in range(N_BAYS):
    f0 = b / N_BAYS
    f1 = (b + 1) / N_BAYS
    for ci in range(4):
        c0 = corners[ci]
        c1 = corners[(ci + 1) % 4]
        p00 = leg_pt(f0, c0[0], c0[1])
        p01 = leg_pt(f0, c1[0], c1[1])
        p10 = leg_pt(f1, c0[0], c0[1])
        p11 = leg_pt(f1, c1[0], c1[1])
        # Horizontal tie + crisp X-brace on each bay face
        P.cyl("rhd_steel_dark", p10, p11, 0.013, 0.013, seg=5)
        P.cyl("rhd_steel_dark", p00, p11, 0.010, 0.010, seg=5)
        P.cyl("rhd_steel_dark", p01, p10, 0.010, 0.010, seg=5)

# Masthead stepped iron cap + brass collar + tall lightning finial spike (Z = 3.68..4.02)
P.box("rhd_steel_dark", (MAST_POS.x, MAST_POS.y, Z1_L + 0.04), (0.18, 0.18, 0.09), None, 0.012)
P.cyl("rhd_brass", (MAST_POS.x, MAST_POS.y, Z1_L + 0.08), (MAST_POS.x, MAST_POS.y, Z1_L + 0.14), 0.068, 0.052, seg=10)
P.cyl("rhd_steel_trim", (MAST_POS.x, MAST_POS.y, Z1_L + 0.13), (MAST_POS.x, MAST_POS.y, Z1_L + 0.35), 0.032, 0.008, seg=8)
P.add(mk_ico((MAST_POS.x, MAST_POS.y, Z1_L + 0.17), 0.042, (1, 1, 1), None, 1), "rhd_brass", False)

# Curved wrought-iron lantern hanger bracket arm pointing toward front-left (-X, -Y)
LANT_ANCHOR = V((MAST_POS.x - 0.28, MAST_POS.y - 0.16, Z1_L - 0.10))
bracket_pts = [
    V((MAST_POS.x - 0.05, MAST_POS.y - 0.03, Z1_L - 0.04)),
    V((MAST_POS.x - 0.17, MAST_POS.y - 0.10, Z1_L + 0.04)),
    V((MAST_POS.x - 0.28, MAST_POS.y - 0.16, Z1_L - 0.02)),
    LANT_ANCHOR,
]
P.tube("rhd_steel_dark", bracket_pts, 0.017, seg=6)
P.beam("rhd_steel_dark", V((MAST_POS.x - 0.06, MAST_POS.y - 0.03, Z1_L - 0.30)),
       V((MAST_POS.x - 0.21, MAST_POS.y - 0.11, Z1_L - 0.02)), 0.020, 0.020, 0.003)

# Pennant mounting rings on +X/+Y broadside of masthead
PEN_PIVOT = V((MAST_POS.x + 0.07, MAST_POS.y + 0.04, Z1_L - 0.14))
P.cyl("rhd_brass", PEN_PIVOT + V((-0.02, -0.01, 0.13)), PEN_PIVOT + V((0.03, 0.02, 0.13)), 0.016, 0.016, seg=6)
P.cyl("rhd_brass", PEN_PIVOT + V((-0.02, -0.01, -0.11)), PEN_PIVOT + V((0.03, 0.02, -0.11)), 0.016, 0.016, seg=6)

signal_mast = fin(P, "signal_mast", T(MAST_POS))

# 6b. Glowing Caged Station Signal Lantern (child of signal_mast, pivoted at bracket hook)
P = Part()
LC = LANT_ANCHOR - V((0, 0, 0.22))
# Top brass hanger ring & domed iron hood
P.cyl("rhd_brass", LANT_ANCHOR, LANT_ANCHOR - V((0, 0, 0.06)), 0.022, 0.026, seg=8)
P.cyl("rhd_steel_dark", LC + V((0, 0, 0.125)), LC + V((0, 0, 0.185)), 0.145, 0.056, seg=10)
P.cyl("rhd_brass", LC + V((0, 0, 0.105)), LC + V((0, 0, 0.132)), 0.132, 0.132, seg=10)
# Glowing cyan emissive glass core (preserved from painterly bake!)
P.cyl("rhd_signal_glass", LC - V((0, 0, 0.115)), LC + V((0, 0, 0.110)), 0.102, 0.108, seg=12)
# Bottom iron lantern cup + finial nub
P.cyl("rhd_steel_dark", LC - V((0, 0, 0.172)), LC - V((0, 0, 0.110)), 0.062, 0.132, seg=10)
P.add(mk_ico(LC - V((0, 0, 0.195)), 0.030, (1, 1, 1), None, 1), "rhd_brass", False)
# 4 slim iron vertical protective cage bars around glass
for a in range(4):
    ang = a * pi / 2.0 + pi / 4.0
    dx, dy = cos(ang) * 0.124, sin(ang) * 0.124
    P.cyl("rhd_steel_dark", LC + V((dx, dy, -0.12)), LC + V((dx, dy, 0.12)), 0.012, 0.012, seg=5)
signal_lantern = fin(P, "signal_lantern", T(LANT_ANCHOR), signal_mast)

# 6c. Fluttering Swallow-Tailed Team-Color Pennant (child of signal_mast, stays inside X <= +1.93)
P = Part()
# Build undulating 3D ribbon pennant broadside to the RTS camera along (+0.78 X, +0.62 Y)
# From MAST_POS=(1.44, -0.14), LEN=0.54 reaches X=1.93, Y=0.23 — strictly inside 4 x 4 m!
PEN_DIR = V((0.78, 0.62, 0.0)).normalized()
PEN_LAT = V((-PEN_DIR.y, PEN_DIR.x, 0.0))
bm = bmesh.new()
SEGS = 7
LEN = 0.54
rows_f, rows_b = [], []
for i in range(SEGS + 1):
    u = i / SEGS
    x_dist = u * LEN
    wave = 0.042 * sin(u * pi * 2.1) * (0.25 + 0.75 * u)
    droop = -0.062 * (u ** 1.55)
    half_h = 0.155 * (1.0 - 0.64 * u)
    if i == SEGS:
        half_h = 0.056
    p_mid = PEN_PIVOT + PEN_DIR * x_dist + PEN_LAT * wave + V((0, 0, droop))
    thick = 0.012 * (1.0 - 0.35 * u)
    v_tf = bm.verts.new(p_mid + PEN_LAT * thick + V((0, 0, half_h)))
    v_bf = bm.verts.new(p_mid + PEN_LAT * thick + V((0, 0, -half_h)))
    v_tb = bm.verts.new(p_mid - PEN_LAT * thick + V((0, 0, half_h)))
    v_bb = bm.verts.new(p_mid - PEN_LAT * thick + V((0, 0, -half_h)))
    rows_f.append((v_tf, v_bf))
    rows_b.append((v_tb, v_bb))
for i in range(SEGS):
    tf0, bf0 = rows_f[i]
    tf1, bf1 = rows_f[i + 1]
    tb0, bb0 = rows_b[i]
    tb1, bb1 = rows_b[i + 1]
    bm.faces.new((tf0, bf0, bf1, tf1))
    bm.faces.new((tb1, bb1, bb0, tb0))
    bm.faces.new((tf0, tf1, tb1, tb0))
    bm.faces.new((bf1, bf0, bb0, bb1))
bm.faces.new((rows_f[0][0], rows_b[0][0], rows_b[0][1], rows_f[0][1]))
bm.faces.new((rows_f[-1][1], rows_b[-1][1], rows_b[-1][0], rows_f[-1][0]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
P.add(bm, "team_color", False)
pennant = fin(P, "pennant", T(PEN_PIVOT), signal_mast)

# ================================================================= 7. Death Effects (keyed by animate_railhead.py)
D = bpy.data.collections.new("railhead_death_fx")
bpy.context.scene.collection.children.link(D)

P = Part()
P.add(mk_ico((0.0, 0.0, 1.25), 0.78, (1, 1, 0.8), None, 2), "rhd_fx_spark")
finish(D, P, "Flash_Railhead", T((0.0, 0.0, 1.25)), None)

for i in range(6):
    c = (random.uniform(-1.35, 1.35), random.uniform(-1.25, 1.25), 0.70)
    P = Part()
    P.add(mk_ico(c, 0.34, (1, 1, 1.3), None, 2), "rhd_fx_fire")
    finish(D, P, "fx_fire_%d" % i, T(c), None)

for i in range(8):
    c = (random.uniform(-1.35, 1.35), random.uniform(-1.25, 1.25), 1.35)
    P = Part()
    P.add(mk_ico(c, 0.36, (1, 1, 0.9), None, 2), "rhd_fx_smoke")
    finish(D, P, "fx_smoke_%d" % i, T(c), None)

for i in range(12):
    c = (random.uniform(-1.2, 1.2), random.uniform(-1.0, 1.2), 1.5)
    P = Part()
    mat_choice = random.choice(["rhd_timber", "rhd_steel_dark", "team_color", "rhd_stone", "rhd_cloth_canvas"])
    P.box(mat_choice, c, (random.uniform(0.16, 0.38), random.uniform(0.08, 0.22), random.uniform(0.05, 0.14)), None, 0.008)
    finish(D, P, "fx_debris_%d" % i, T(c), None)

bpy.context.view_layer.layer_collection.children["railhead_death_fx"].exclude = True
bpy.context.view_layer.update()

# Report triangle count and exact world bounds of railhead collection
tris = 0
lo = V((1e9, 1e9, 1e9))
hi = V((-1e9, -1e9, -1e9))
for ob in C.all_objects:
    if ob.type != "MESH":
        continue
    tris += sum(max(0, len(p.vertices) - 2) for p in ob.data.polygons)
    for corner in ob.bound_box:
        wp_c = ob.matrix_world @ V(corner)
        lo = V((min(lo.x, wp_c.x), min(lo.y, wp_c.y), min(lo.z, wp_c.z)))
        hi = V((max(hi.x, wp_c.x), max(hi.y, wp_c.y), max(hi.z, wp_c.z)))

os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print(f"SAVED {OUT}  tris={tris}  X=[{lo.x:.3f},{hi.x:.3f}]  Y=[{lo.y:.3f},{hi.y:.3f}]  Z=[{lo.z:.3f},{hi.z:.3f}]")
