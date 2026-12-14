"""Builds SkyPavilion.blend from nothing: the Arthurian Knights' Sky-Pavilion, a tilt-fan skycrane that carries the
founding frame of a Keep and sets it down (2026-12-12 rebuild, docs/SKY_PAVILION_MODEL.md).

  blender --background --python-exit-code 1 --python build_sky_pavilion.py

Everything is rebuilt each run. The prow is to -Y, Z is up, sizes are true metres. It is drawn standing on its four
pylons (feet on Z = 0) with the cargo clamped under the belly, CARRY metres off the ground. The game shows it at scale 1.

What it is, so that every part has a job:
  - a rigid obsidian hull with a glazed cockpit behind the Knights' gilded dragon figurehead (the train's)
  - two short dragon wings with scalloped trailing edges; each carries a tilting ducted lift fan at its tip
    (up for hover, forward for flight), and a third, fixed fan lies flat in a ring at the tail
  - a V tail
  - under the belly a cargo cradle: two cross beams with four winches, four latch clamps and four cables with hooks
  - four landing pylons on outriggers: each swings down from along the hull, then a steel leg telescopes out of it
  - the cargo: a Keep's founding frame, prefabricated from the half of the Keep's Wood and Iron that is already
    built in. An iron-shod oak sill and deck, four posts and a ring beam, the Keep's iron strongbox, planks, bar
    iron, barrels, a tool chest and a ladder. On an apron in front ride the other half as the game's own material
    piles: 25 Wood (three logs) and 25 Iron (four ingots).

Nodes: pavilion_root > airframe_root > hull > wing_L, wing_R, nacelle_L/R > fan_L/R, fan_T, pylon_FL/FR/BL/BR >
leg_FL/FR/BL/BR, clamp_FL/FR/BL/BR, cable_FL/FR/BL/BR, hook_FL/FR/BL/BR; and airframe_root > cargo.
Collection sky_pavilion_site holds site_frame: the same founding frame standing on the ground without the piles, which
the game stands on the build site the pavilion leaves. animate_sky_pavilion.py keys the clips.
"""
import bmesh
import bpy
import importlib
import os
import sys
from math import cos, pi, radians, sin
from mathutils import Matrix, Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.environ.get("SL_BUILDING_KIT") or os.path.normpath(
    os.path.join(HERE, "..", "..", "..", "Buildings", "Foundry", "build")
)
sys.path.insert(0, KIT)
import building_kit

importlib.reload(building_kit)
from building_kit import *  # noqa: F401,F403

OUT = os.path.normpath(os.path.join(HERE, "..", "SkyPavilion.blend"))
PILES = os.path.normpath(os.path.join(HERE, "..", "..", "..", "Props", "MaterialPiles", "MaterialPiles.blend"))
bpy.ops.wm.read_factory_settings(use_empty=True)

# The Knights train's palette (build_knights_train.py), under this model's own names, plus the working metals.
material("sp_obsidian", (0.068, 0.078, 0.105), 0.58, 0.36)
material("sp_obsidian_dark", (0.032, 0.038, 0.052), 0.62, 0.44)
material("sp_ivory", (0.740, 0.710, 0.630), 0.10, 0.48)
material("sp_gold", (0.840, 0.640, 0.220), 0.86, 0.24)
material("sp_gold_dark", (0.560, 0.400, 0.140), 0.82, 0.34)
material("sp_steel", (0.560, 0.580, 0.600), 0.90, 0.22)
material("sp_steel_dark", (0.150, 0.160, 0.175), 0.80, 0.42)
material("sp_rubber", (0.022, 0.022, 0.024), 0.0, 0.85)
material("sp_canopy_glass", (0.045, 0.034, 0.022), 0.55, 0.06, (1.00, 0.55, 0.14), 0.10)
material("team_color", (0.060, 0.280, 0.780), 0.24, 0.34)
material("team_color_glow", (0.050, 0.300, 0.920), 0.10, 0.16, (0.06, 0.36, 1.00), 1.45)
material("sp_amber", (1.00, 0.56, 0.12), 0.05, 0.20, (1.00, 0.52, 0.10), 2.6)
material("sp_lift", (1.00, 0.66, 0.22), 0.0, 0.30, (1.00, 0.60, 0.16), 3.0)
# The cargo: what a Keep is made of.
material("sp_oak", (0.330, 0.200, 0.085), 0.0, 0.70)
material("sp_oak_pale", (0.560, 0.410, 0.220), 0.0, 0.66)
material("sp_iron", (0.200, 0.205, 0.215), 0.78, 0.46)
material("sp_iron_dark", (0.085, 0.088, 0.096), 0.74, 0.52)
material("sp_rope", (0.520, 0.440, 0.280), 0.0, 0.90)

C = bpy.data.collections.new("sky_pavilion")
bpy.context.scene.collection.children.link(C)
SITE = bpy.data.collections.new("sky_pavilion_site")
bpy.context.scene.collection.children.link(SITE)

CARRY = 0.90                 # how far off the ground the clamped cargo hangs while the craft stands on its pylons
HULL_Z = 3.75
root = empty(C, "pavilion_root", Matrix.Identity(4), None, 0.5)
airframe = empty(C, "airframe_root", T((0, -0.2, HULL_Z)), root, 0.4)


def fin(P, name, world, parent, sharp=0.22, coll=None):
    return finish(coll or C, P, name, world, parent, sharp=sharp)


def sym_ring(pts_pos_x):
    """A closed ring from its +X half, listed from the bottom centre to the top centre."""
    ring = [V(p) for p in pts_pos_x]
    for x, y, z in reversed(pts_pos_x):
        if abs(x) > 1e-5:
            ring.append(V((-x, y, z)))
    return ring


def slab(P, mat, p0, p1, p2, p3, thick=0.03):
    n = (V(p1) - V(p0)).cross(V(p3) - V(p0))
    n = Z.copy() if n.length < 1e-5 else n.normalized()
    top = [V(p) + n * (thick * 0.5) for p in (p0, p1, p2, p3)]
    bot = [V(p) - n * (thick * 0.5) for p in (p0, p1, p2, p3)]
    P.add(mk_loft([bot, top], cap=True), mat, True)


def blade(P, mat, p0, p1, w0, h0, w1=0.012, h1=0.014):
    p0v, p1v = V(p0), V(p1)
    fwd = (p1v - p0v).normalized()
    rt = fwd.cross(Z)
    rt = X.copy() if rt.length < 1e-4 else rt.normalized()
    up = rt.cross(fwd).normalized()
    r0 = [p0v - rt * w0, p0v + up * h0, p0v + rt * w0, p0v - up * h0]
    r1 = [p1v - rt * w1, p1v + up * h1, p1v + rt * w1, p1v - up * h1]
    P.add(mk_loft([r0, r1], cap=True), mat, False)


def mk_ring_lathe(prof, origin, axis=Z, seg=20):
    """Sweeps a closed (radius, height) profile about an axis: a duct or a tyre, open through the middle."""
    origin, axis = V(origin), V(axis).normalized()
    u = axis.orthogonal().normalized()
    w = axis.cross(u)
    bm = bmesh.new()
    grid = []
    for i in range(seg):
        a = 2 * pi * i / seg
        d = u * cos(a) + w * sin(a)
        grid.append([bm.verts.new(origin + axis * h + d * r) for r, h in prof])
    m = len(prof)
    for i in range(seg):
        i2 = (i + 1) % seg
        for j in range(m):
            j2 = (j + 1) % m
            bm.faces.new((grid[i][j], grid[i2][j], grid[i2][j2], grid[i][j2]))
    return bm


# ================================================================= hull shape
# Stations: (y, half width, half height, centre z), joined by a smooth curve.
STATIONS = [(-3.40, 0.26, 0.28, 3.80), (-2.75, 0.68, 0.56, 3.77), (-1.60, 0.98, 0.74, 3.75), (0.00, 1.05, 0.78, 3.75),
            (1.40, 0.94, 0.72, 3.78), (2.45, 0.60, 0.50, 3.87), (3.20, 0.26, 0.24, 3.96)]


def station(y):
    ys = [s[0] for s in STATIONS]
    y = max(ys[0], min(ys[-1], y))
    i = max(0, min(len(ys) - 2, next((k for k in range(len(ys) - 1) if y <= ys[k + 1]), len(ys) - 2)))
    t = (y - ys[i]) / (ys[i + 1] - ys[i])
    out = []
    for c in (1, 2, 3):
        p0 = STATIONS[max(i - 1, 0)][c]
        p1, p2 = STATIONS[i][c], STATIONS[i + 1][c]
        p3 = STATIONS[min(i + 2, len(ys) - 1)][c]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    return tuple(out)


def hull_pt(y, k, sx=1, grow=0.0):
    """Point k of 0..8 up the +X half of the hull's section at y: 0 the keel, 4 the belt, 6 the shoulder, 8 the top."""
    w, h, zc = station(y)
    a = radians(-90 + 22.5 * k)
    cx = abs(cos(a)) ** 0.72
    sz = abs(sin(a)) ** (0.62 if a < 0 else 0.80) * (1 if a >= 0 else -0.94)
    return V((sx * (w + grow) * cx, y, zc + (h + grow) * sz))


def hull_ring(y, grow=0.0):
    return sym_ring([tuple(hull_pt(y, k, 1, grow)) for k in range(9)])


def top(y):
    return hull_pt(y, 8).z


P = Part()
YS = [-3.40, -3.10, -2.75, -2.20, -1.60, -0.80, 0.00, 0.70, 1.40, 1.95, 2.45, 2.85, 3.20]
P.add(mk_loft([hull_ring(y) for y in YS]), "sp_obsidian", False)

# Frames: gold collar and tail rings, dark seams between the hull's plates, and a gold shoulder rail and dark belt.
for y in (-2.20, -0.80, 0.70, 1.95):
    P.add(mk_loft([hull_ring(y - 0.02, 0.008), hull_ring(y + 0.02, 0.008)]), "sp_obsidian_dark", False)
for y in (-3.05, 2.95):
    P.add(mk_loft([hull_ring(y - 0.045, 0.02), hull_ring(y + 0.045, 0.02)]), "sp_gold", False)
P.add(mk_loft([hull_ring(-3.36, 0.03), hull_ring(-3.10, 0.03)]), "sp_ivory", False)
for sx in (-1, 1):
    for a, b in zip(YS[1:-1], YS[2:-1]):
        P.cyl("sp_gold", hull_pt(a, 6, sx, 0.015), hull_pt(b, 6, sx, 0.015), 0.034, seg=6)
        P.cyl("sp_obsidian_dark", hull_pt(a, 4, sx, 0.010), hull_pt(b, 4, sx, 0.010), 0.030, seg=6)
    # Amber portholes in gold rims along the flank, and a crew door with a grab rail and rungs on the port side.
    for y in (-1.85, -1.40, -0.40, 0.25, 1.05, 1.60):
        c = hull_pt(y, 5, sx, 0.0)
        P.cyl("sp_gold", c - X * (sx * 0.02), c + X * (sx * 0.035), 0.095, seg=10)
        P.cyl("sp_amber", c + X * (sx * 0.02), c + X * (sx * 0.045), 0.065, seg=10)
    # Exhaust louvres aft of the wing.
    for k in range(4):
        y = 1.18 + k * 0.14
        c = hull_pt(y, 6, sx, 0.012) - Z * 0.16
        P.box("sp_steel_dark", c, (0.05, 0.09, 0.26), rot_y(radians(sx * 20)), 0.006)
for k in range(5):                                     # rungs up the port flank to the cockpit
    y = -2.48
    a, b = hull_pt(y - 0.14, 1.6 + k * 0.9, -1, 0.05), hull_pt(y + 0.14, 1.6 + k * 0.9, -1, 0.05)
    P.cyl("sp_steel", a, b, 0.018, seg=5)
P.box("sp_obsidian_dark", (0, -0.2, HULL_Z - 0.79), (0.46, 4.4, 0.16), None, 0.03)      # the keel the cradle hangs from

# The team-colour saddle over the hull's back, between gold borders, where the game camera sees it.
SADDLE = (-1.05, 0.85)


def saddle_ring(y, grow):
    return sym_ring([tuple(hull_pt(y, 5.4, 1, grow * 0.3)), tuple(hull_pt(y, 6, 1, grow)), tuple(hull_pt(y, 7, 1, grow)),
                     tuple(hull_pt(y, 8, 1, grow))])


P.add(mk_loft([saddle_ring(y, 0.03) for y in (SADDLE[0], -0.55, -0.1, 0.4, SADDLE[1])]), "team_color", False)
for y in SADDLE:
    P.add(mk_loft([saddle_ring(y - 0.04, 0.045), saddle_ring(y + 0.04, 0.045)]), "sp_gold", False)

# The cockpit: an amber-glazed canopy in gold frames on the hull's brow, with a pitot probe and an aerial.
CAN = (-2.80, -1.90)


def canopy_ring(y, lift):
    w, h, zc = station(y)
    k = sin(pi * (y - CAN[0]) / (CAN[1] - CAN[0]))
    return sym_ring([tuple(hull_pt(y, 6.2, 1, 0.0)), tuple(hull_pt(y, 7, 1, 0.02 + lift * k)),
                     tuple(hull_pt(y, 8, 1, 0.02 + lift * k * 1.25))])


CYS = [CAN[0] + (CAN[1] - CAN[0]) * i / 5 for i in range(6)]
P.add(mk_loft([canopy_ring(y, 0.16) for y in CYS]), "sp_canopy_glass", False)
for y in (CYS[0], CYS[2], CYS[3], CYS[5]):
    ring = canopy_ring(y, 0.175)
    for a, b in zip(ring, ring[1:]):
        P.cyl("sp_gold", a, b, 0.022, seg=5)
for i in (0, 2, 4):
    for a, b in zip(CYS, CYS[1:]):
        P.cyl("sp_gold", canopy_ring(a, 0.175)[i], canopy_ring(b, 0.175)[i], 0.022, seg=5)
P.cyl("sp_steel", (0.30, -3.30, 3.62), (0.30, -3.95, 3.60), 0.014, 0.008, seg=5)
P.cyl("sp_steel", (0.0, 1.55, top(1.55)), (0.0, 1.75, top(1.55) + 0.62), 0.016, 0.008, seg=5)

# Stepped gold dorsal strakes, the train's spine.
for k in range(7):
    y = -1.45 + k * 0.62
    if SADDLE[0] - 0.1 < y < SADDLE[1] + 0.1:
        h = 0.20
    else:
        h = 0.26
    z = top(y) + 0.02
    P.box("sp_gold", (0.0, y, z + h * 0.34), (0.09, 0.34, h), rot_x(radians(28)), 0.012)
    P.box("sp_gold_dark", (0.0, y, z + 0.02), (0.15, 0.40, 0.06), None, 0.008)

# --- The dragon figurehead: the train's head (build_knights_train.py section 3), carried on the prow.
HS = 0.62


def hd(p):
    return V((p[0] * HS, (p[1] + 3.25) * HS - 3.22, (p[2] - 2.90) * HS + 3.84))


def hring(pts):
    return [hd(p) for p in sym_ring(pts)]


P.add(mk_loft([hring([(0.16, -5.26, 2.48), (0.28, -5.18, 2.58), (0.22, -5.06, 2.86)]),
               hring([(0.34, -4.62, 2.68), (0.50, -4.55, 2.82), (0.36, -4.42, 3.16)]),
               hring([(0.44, -3.96, 2.82), (0.64, -3.92, 3.04), (0.48, -3.82, 3.44)]),
               hring([(0.52, -3.26, 2.84), (0.72, -3.26, 3.12), (0.56, -3.24, 3.58)])]), "sp_obsidian", False)
P.add(mk_loft([hring([(0.12, -5.12, 2.02), (0.24, -5.02, 2.08), (0.18, -4.96, 2.22)]),
               hring([(0.26, -4.46, 2.16), (0.44, -4.38, 2.26), (0.32, -4.32, 2.44)]),
               hring([(0.40, -3.65, 2.24), (0.56, -3.62, 2.38), (0.42, -3.60, 2.60)])]), "sp_obsidian", False)
P.box("sp_obsidian_dark", hd((0.0, -4.45, 2.48)), (0.44 * HS, 0.85 * HS, 0.40 * HS), rot_x(radians(-10)))
P.box("sp_amber", hd((0.0, -4.05, 2.42)), (0.22 * HS, 0.34 * HS, 0.14 * HS), rot_x(radians(-10)))
P.box("sp_gold", hd((0.0, -5.22, 2.68)), (0.22 * HS, 0.24 * HS, 0.18 * HS), rot_x(radians(-22)), 0.012)
P.cyl("sp_gold", hd((0.0, -5.18, 2.80)), hd((0.0, -3.45, 3.58)), 0.036, 0.052, seg=6)
P.box("sp_gold", hd((0.0, -5.06, 2.06)), (0.28 * HS, 0.22 * HS, 0.14 * HS), rot_x(radians(12)), 0.01)
for sx in (-1, 1):
    P.box("sp_gold", hd((sx * 0.44, -4.34, 3.10)), (0.10 * HS, 0.56 * HS, 0.09 * HS), rot_y(radians(sx * 24)), 0.01)
    P.box("sp_amber", hd((sx * 0.46, -4.36, 2.94)), (0.14 * HS, 0.36 * HS, 0.14 * HS), rot_z(radians(-sx * 16)), 0.01)
    for k, fy in enumerate((-5.00, -4.76, -4.52)):
        fz = 2.52 + k * 0.05
        P.cyl("sp_gold", hd((sx * (0.18 + k * 0.05), fy, fz)), hd((sx * (0.16 + k * 0.05), fy - 0.02, fz - 0.16)), 0.028, 0.006, seg=5)
    for k, fy in enumerate((-4.90, -4.64)):
        fz = 2.16 + k * 0.05
        P.cyl("sp_gold", hd((sx * (0.16 + k * 0.05), fy, fz)), hd((sx * (0.15 + k * 0.05), fy + 0.01, fz + 0.14)), 0.025, 0.006, seg=5)
    blade(P, "sp_gold", hd((sx * 0.28, -4.14, 3.34)), hd((sx * 0.48, -3.14, 4.14)), 0.070, 0.085)
    blade(P, "sp_gold", hd((sx * 0.48, -4.02, 3.04)), hd((sx * 0.88, -3.28, 3.60)), 0.055, 0.065)
    blade(P, "sp_gold", hd((sx * 0.54, -4.00, 2.74)), hd((sx * 0.90, -3.44, 3.12)), 0.042, 0.050)

# --- The V tail: two canted fins with gold leading edges and a team-colour band, and amber tip lights.
for sx in (-1, 1):
    r0 = V((sx * 0.34, 2.30, 4.18))
    tip = V((sx * 1.55, 3.30, 5.30))
    lean = (tip - r0).normalized()
    side = lean.cross(Y).normalized()

    def fin_ring(k, chord, thick, r0=r0, tip=tip, side=side):
        le = r0.lerp(tip, k) - Y * (0.10 * (1 - k))
        return [le, le + Y * (chord * 0.3) + side * thick, le + Y * chord, le + Y * (chord * 0.3) - side * thick]

    P.add(mk_loft([fin_ring(0.0, 1.20, 0.075), fin_ring(0.55, 0.92, 0.055), fin_ring(1.0, 0.58, 0.03)]), "sp_obsidian", False)
    P.cyl("sp_gold", fin_ring(0.0, 1.2, 0)[0], fin_ring(1.0, 0.58, 0)[0], 0.036, 0.022, seg=6)
    P.add(mk_loft([[p + (p - r0.lerp(tip, 0.62) - Y * 0.4).normalized() * 0.012 for p in fin_ring(0.56, 0.92, 0.06)],
                   [p + (p - r0.lerp(tip, 0.78) - Y * 0.3).normalized() * 0.012 for p in fin_ring(0.80, 0.74, 0.048)]]), "team_color", False)
    P.cyl("sp_amber", tip + Y * 0.20, tip + Y * 0.34 + lean * 0.05, 0.035, 0.012, seg=6)
    P.beam("sp_obsidian", (sx * 0.20, 2.75, 4.10), r0 + Y * 0.5 + lean * 0.1, 0.20, 0.14, 0.02)

# --- The tail fan's ring, flat behind the tail cone, on two gold stays.
TAIL = V((0.0, 3.66, 3.98))
P.add(mk_ring_lathe([(0.40, -0.13), (0.44, -0.17), (0.50, -0.10), (0.51, 0.06), (0.47, 0.16), (0.42, 0.18), (0.40, 0.12)], TAIL, Z, 18),
      "sp_obsidian", False)
P.add(mk_ring_lathe([(0.415, 0.15), (0.47, 0.17), (0.48, 0.20), (0.41, 0.21)], TAIL, Z, 18), "sp_gold", False)
P.add(mk_annulus(TAIL - Z * 0.13, 0.26, 0.40, 0.02, seg=18), "sp_lift", True)
P.add(mk_annulus(TAIL - Z * 0.14, 0.09, 0.26, 0.02, seg=18), "sp_steel_dark", True)
P.cyl("sp_steel_dark", TAIL - Z * 0.15, TAIL + Z * 0.08, 0.10, 0.08, seg=8)
for a in (0.5, 2.6, 4.7):
    d = V((cos(a), sin(a), 0))
    P.beam("sp_steel_dark", TAIL + d * 0.08 - Z * 0.08, TAIL + d * 0.42 - Z * 0.08, 0.05, 0.025)
for sx in (-1, 1):
    P.beam("sp_gold_dark", (sx * 0.16, 3.05, 3.96), TAIL + V((sx * 0.36, -0.28, 0.0)), 0.07, 0.10, 0.01)
P.cyl("team_color", TAIL + Y * 0.50, TAIL + Y * 0.62, 0.09, 0.03, seg=6)
P.cyl("sp_amber", TAIL + Y * 0.60, TAIL + Y * 0.70, 0.045, 0.02, seg=6)

# --- The cargo cradle under the belly: two cross beams, each with two winches, and the outriggers for the pylons.
LUG = 1.40                    # the cargo's four lifting eyes are at (+-LUG, +-LUG)
BEAM_Z = CARRY + 2.02 + 0.10  # the cross beams' centre line, just over the clamped cargo's lifting eyes
for sy in (-1, 1):
    P.box("sp_obsidian", (0, sy * LUG, BEAM_Z), (3.22, 0.26, 0.18), None, 0.02)
    P.box("sp_gold", (0, sy * LUG, BEAM_Z + 0.095), (3.26, 0.30, 0.02))
    for sx in (-1, 1):
        d = V((sx * LUG, sy * LUG, BEAM_Z))
        # The winch: a drum of wound cable between gold cheeks, its motor inboard, and a fairlead under it.
        P.cyl("sp_steel", d - X * 0.11 + Z * 0.16, d + X * 0.11 + Z * 0.16, 0.115, seg=10)
        for k in (-1, 1):
            P.cyl("sp_gold", d + X * (k * 0.11) + Z * 0.16, d + X * (k * 0.135) + Z * 0.16, 0.155, seg=10)
        P.box("sp_steel_dark", d + V((-sx * 0.27, 0, 0.15)), (0.20, 0.20, 0.20), None, 0.02)
        P.cyl("sp_steel_dark", d - Z * 0.09, d - Z * 0.13, 0.05, 0.035, seg=6)
        # Braces from the beam ends up to the hull's belt.
        P.beam("sp_gold_dark", d + V((sx * 0.14, 0, 0.06)), hull_pt(sy * LUG, 3.3, sx, 0.0), 0.07, 0.07, 0.008)
PYL_X, PYL_Y, PYL_Z = 1.95, 2.10, 3.00          # where each pylon hinges
for sx in (-1, 1):
    for sy in (-1, 1):
        y = sy * PYL_Y - 0.2 * 0  # the outrigger runs straight out from the hull
        a = hull_pt(y, 4, sx, -0.06) - Z * 0.12
        b = V((sx * (PYL_X - 0.20), y, PYL_Z))
        P.beam("sp_obsidian", a, b, 0.22, 0.16, 0.02)
        P.beam("sp_gold", a + Z * 0.085, b + Z * 0.085, 0.24, 0.02)
        P.beam("sp_gold_dark", hull_pt(y, 2.2, sx, 0.0), b - X * (sx * 0.1) - Z * 0.06, 0.07, 0.07, 0.008)
        P.cyl("sp_gold", b - X * (sx * 0.02), b + X * (sx * 0.06), 0.15, seg=10)       # the hinge's inner cheek
hull = fin(P, "hull", T((0, 0, HULL_Z)), airframe, sharp=0.55)

# ================================================================= wings: scalloped dragon wings with a real section
WING_N = 7
WING_X0, WING_X1 = 0.78, 2.74


def wing_station(i, sx):
    s = i / (WING_N - 1)
    chord = 1.95 + (1.05 - 1.95) * s - (0.27 if i % 2 == 1 else 0.0)
    return V((sx * (WING_X0 + (WING_X1 - WING_X0) * s), -1.25 + 0.75 * s, 4.12 + 0.30 * s)), chord, 0.22 + (0.09 - 0.22) * s


SECTION = [(0.0, 0.0), (0.06, 0.34), (0.25, 0.55), (0.62, 0.38), (1.0, 0.04), (1.0, -0.04), (0.62, -0.18), (0.25, -0.30), (0.06, -0.22)]


def wing_ring(i, sx):
    le, chord, thick = wing_station(i, sx)
    return [le + Y * (chord * f) + Z * (thick * h) for f, h in SECTION]


def wing_top(i, sx, f, lift=0.012):
    le, chord, thick = wing_station(i, sx)
    pts = [(0.0, 0.0), (0.06, 0.34), (0.25, 0.55), (0.62, 0.38), (1.0, 0.04)]
    for (f0, h0), (f1, h1) in zip(pts, pts[1:]):
        if f0 <= f <= f1:
            h = h0 + (h1 - h0) * (f - f0) / (f1 - f0)
            return le + Y * (chord * f) + Z * (thick * h + lift)
    return le + Y * chord


NAC = {}
for sx, name in ((-1, "wing_L"), (1, "wing_R")):
    P = Part()
    rings = [wing_ring(i, sx) for i in range(WING_N)]
    P.add(mk_loft(rings if sx > 0 else [list(reversed(r)) for r in rings]), "sp_obsidian", False)
    for i in range(WING_N - 1):
        # Team-colour enamel between the ribs, a gold leading edge, and the flap's hinge line.
        slab(P, "team_color", wing_top(i, sx, 0.20), wing_top(i + 1, sx, 0.20), wing_top(i + 1, sx, 0.70), wing_top(i, sx, 0.70), 0.016)
        P.cyl("sp_gold", wing_station(i, sx)[0], wing_station(i + 1, sx)[0], 0.040 - i * 0.003, seg=6)
        P.cyl("sp_obsidian_dark", wing_top(i, sx, 0.76, 0.004), wing_top(i + 1, sx, 0.76, 0.004), 0.012, seg=4)
    for i in range(0, WING_N, 2):
        for f0, f1 in ((0.03, 0.25), (0.25, 0.62), (0.62, 1.0)):
            P.cyl("sp_gold", wing_top(i, sx, f0, 0.0), wing_top(i, sx, f1, 0.0), 0.026, 0.018, seg=5)
        te = wing_top(i, sx, 1.0, 0.0)
        P.cyl("sp_gold", te, te + Y * 0.16 - Z * 0.02, 0.020, 0.004, seg=5)                    # a claw at each rib's end
    rt = wing_station(0, sx)[0] + Y * 0.6
    tipc = wing_station(WING_N - 1, sx)
    piv = tipc[0] + Y * (tipc[1] * 0.38) + X * (sx * 0.70) + Z * 0.02
    NAC[sx] = piv
    # The tip spar the nacelle turns on, in a gold trunnion.
    P.cyl("sp_steel", tipc[0] + Y * (tipc[1] * 0.38) + Z * 0.02, piv - X * (sx * 0.60), 0.060, seg=8)
    P.cyl("sp_gold", piv - X * (sx * 0.74), piv - X * (sx * 0.64), 0.15, seg=10)
    P.cyl("sp_amber", tipc[0] - Y * 0.02, tipc[0] - Y * 0.10, 0.035, 0.012, seg=6)
    fin(P, name, T(rt), hull, sharp=0.45)

# ================================================================= the two tilting lift fans, built pointing up
DUCT = [(0.52, -0.30), (0.56, -0.35), (0.63, -0.26), (0.66, 0.00), (0.64, 0.22), (0.58, 0.32), (0.53, 0.30), (0.52, 0.10)]
for sx, side in ((-1, "L"), (1, "R")):
    c = NAC[sx]
    P = Part()
    P.add(mk_ring_lathe(DUCT, c, Z, 20), "sp_obsidian", False)
    P.add(mk_ring_lathe([(0.535, 0.29), (0.59, 0.315), (0.60, 0.35), (0.53, 0.345)], c, Z, 20), "sp_gold", False)       # the intake lip
    P.add(mk_ring_lathe([(0.645, -0.08), (0.675, -0.08), (0.675, 0.08), (0.655, 0.08)], c, Z, 20), "team_color", False)
    P.add(mk_ring_lathe([(0.57, -0.345), (0.62, -0.30), (0.63, -0.33), (0.575, -0.375)], c, Z, 20), "sp_gold_dark", False)
    # The motor pod and its four stators, with the lift glow behind them.
    P.cyl("sp_steel_dark", c - Z * 0.38, c + Z * 0.02, 0.10, 0.13, seg=10)
    P.cyl("sp_gold_dark", c - Z * 0.52, c - Z * 0.38, 0.03, 0.10, seg=10)
    for k in range(4):
        a = k * pi / 2 + pi / 4
        d = V((cos(a), sin(a), 0))
        P.beam("sp_steel_dark", c + d * 0.10 - Z * 0.20, c + d * 0.53 - Z * 0.20, 0.035, 0.14)
    P.add(mk_annulus(c - Z * 0.29, 0.34, 0.52, 0.02, seg=20), "sp_lift", True)
    P.add(mk_annulus(c - Z * 0.30, 0.10, 0.34, 0.02, seg=20), "sp_steel_dark", True)
    # The trunnion on the inboard side, where the wing's spar comes in.
    P.cyl("sp_gold", c - X * (sx * 0.64), c - X * (sx * 0.74), 0.12, seg=10)
    nac = fin(P, "nacelle_" + side, T(c), hull, sharp=0.5)
    P = Part()
    P.cyl("sp_gold", c + Z * 0.02, c + Z * 0.12, 0.13, 0.11, seg=10)
    P.cyl("sp_gold", c + Z * 0.12, c + Z * 0.30, 0.11, 0.015, seg=10)
    for k in range(7):
        a = k * 2 * pi / 7
        d = V((cos(a), sin(a), 0))
        P.box("sp_steel", c + d * 0.31 + Z * 0.07, (0.40, 0.15, 0.018), rot_z(a) @ rot_x(radians(sx * 26)), 0.004)
    fin(P, "fan_" + side, T(c), nac)
P = Part()
P.cyl("sp_gold", TAIL + Z * 0.06, TAIL + Z * 0.16, 0.09, 0.02, seg=8)
for k in range(5):
    a = k * 2 * pi / 5
    d = V((cos(a), sin(a), 0))
    P.box("sp_steel", TAIL + d * 0.24 + Z * 0.07, (0.30, 0.12, 0.016), rot_z(a) @ rot_x(radians(26)), 0.004)
fin(P, "fan_T", T(TAIL), hull)

# ================================================================= the four landing pylons, drawn down, legs out
SLEEVE_TOP, SLEEVE_BOT = 0.60, 1.30           # how far the sleeve reaches above and below its hinge
LEG_LEN = 2.00                                 # the steel leg; it shows PYL_Z - SLEEVE_BOT of itself when it is out
for sx, sy, tag in ((-1, -1, "FL"), (1, -1, "FR"), (-1, 1, "BL"), (1, 1, "BR")):
    h = V((sx * PYL_X, sy * PYL_Y, PYL_Z))
    P = Part()
    P.cyl("sp_gold_dark", h - X * 0.21, h + X * 0.21, 0.13, seg=10)                                # the hinge drum
    P.cyl("sp_obsidian", h + Z * SLEEVE_TOP, h - Z * SLEEVE_BOT, 0.165, 0.175, seg=8, flat=True)   # the sleeve
    P.cyl("sp_gold", h + Z * SLEEVE_TOP, h + Z * (SLEEVE_TOP + 0.05), 0.175, 0.14, seg=8, flat=True)
    P.cyl("sp_amber", h + Z * (SLEEVE_TOP + 0.05), h + Z * (SLEEVE_TOP + 0.11), 0.09, 0.05, seg=8)
    for dz in (0.36, -0.36, -0.86):
        P.cyl("sp_gold", h + Z * (dz - 0.03), h + Z * (dz + 0.03), 0.185, seg=8, flat=True)
    P.cyl("team_color", h + Z * 0.10, h + Z * 0.26, 0.180, seg=8, flat=True)
    P.cyl("sp_steel_dark", h - Z * SLEEVE_BOT, h - Z * (SLEEVE_BOT + 0.06), 0.19, 0.15, seg=8, flat=True)   # the gland the leg slides in
    # The actuator that swings it: a steel ram along the sleeve's inboard face.
    P.cyl("sp_steel", h + V((-sx * 0.19, 0, 0.44)), h + V((-sx * 0.19, 0, -0.50)), 0.035, seg=6)
    P.cyl("sp_steel_dark", h + V((-sx * 0.19, 0, -0.10)), h + V((-sx * 0.19, 0, -0.62)), 0.050, seg=6)
    P.box("sp_amber", h + V((0, sy * 0.172, -1.05)), (0.09, 0.02, 0.16))                            # a landing light
    pyl = fin(P, "pylon_" + tag, T(h), hull)
    # The leg: polished steel, with a ball joint and a three-clawed gold foot on a rubber pad.
    P = Part()
    f = V((h.x, h.y, 0.0))
    P.cyl("sp_steel", f + Z * 0.16, f + Z * LEG_LEN, 0.095, seg=10)
    P.cyl("sp_steel_dark", f + Z * (LEG_LEN - 0.04), f + Z * LEG_LEN, 0.115, seg=10)
    P.cyl("sp_gold", f + Z * 0.20, f + Z * 0.30, 0.12, 0.10, seg=10)
    P.add(mk_ico(f + Z * 0.15, 0.12, sub=1), "sp_steel_dark")
    P.cyl("sp_gold_dark", f + Z * 0.035, f + Z * 0.10, 0.30, 0.20, seg=10)
    P.cyl("sp_rubber", f, f + Z * 0.035, 0.32, seg=10)
    for k in range(3):
        a = radians(90 + k * 120) if sy < 0 else radians(-90 + k * 120)
        d = V((cos(a), sin(a), 0))
        P.cyl("sp_gold", f + d * 0.20 + Z * 0.08, f + d * 0.43 + Z * 0.015, 0.055, 0.012, seg=6)
    fin(P, "leg_" + tag, T(f + Z * LEG_LEN), pyl)

# ================================================================= clamps, cables and hooks
RING_TOP = CARRY + 1.90       # the top of the cargo's ring beam while it is clamped
for sx, sy, tag in ((-1, -1, "FL"), (1, -1, "FR"), (-1, 1, "BL"), (1, 1, "BR")):
    # A latch clamp at each beam end: it hangs down outside the ring beam and hooks under it. It opens outward.
    piv = V((sx * 1.62, sy * LUG, BEAM_Z - 0.02))
    P = Part()
    P.cyl("sp_gold_dark", piv - Y * 0.10, piv + Y * 0.10, 0.07, seg=8)
    P.beam("sp_gold", piv, piv - Z * 0.42, 0.16, 0.07, 0.01)
    P.beam("sp_gold", piv - Z * 0.40, piv - Z * 0.40 - X * (sx * 0.17), 0.16, 0.06, 0.01)
    P.box("sp_rubber", piv - Z * 0.20 - X * (sx * 0.045), (0.02, 0.14, 0.26))
    fin(P, "clamp_" + tag, T(piv), hull)
    # The cable: one metre of it, hanging from the fairlead; the clips scale it to the length paid out.
    top_pt = V((sx * LUG, sy * LUG, BEAM_Z - 0.13))
    P = Part()
    P.cyl("sp_steel", top_pt, top_pt - Z * 1.0, 0.016, seg=6)
    fin(P, "cable_" + tag, T(top_pt), hull)
    # The hook block on its end, drawn latched into the clamped cargo's lifting eye.
    hk = V((sx * LUG, sy * LUG, CARRY + 2.02))
    P = Part()
    P.box("sp_gold_dark", hk + Z * 0.05, (0.09, 0.07, 0.12), None, 0.012)
    P.cyl("sp_steel", hk + V((0, -0.045, 0.05)), hk + V((0, 0.045, 0.05)), 0.045, seg=8)
    P.tube("sp_steel_dark", [hk - Z * 0.01, hk - Z * 0.07, hk + V((0.04, 0, -0.11)), hk + V((0.08, 0, -0.07)), hk + V((0.075, 0, -0.03))], 0.016, seg=5)
    fin(P, "hook_" + tag, T(hk), hull)


# ================================================================= the cargo: a Keep's founding frame
def load_pile(kind, pieces):
    """The game's own material pile (Blender/Props/MaterialPiles), base and its first pieces, as (mesh, matrix) pairs."""
    names = [kind + "_base"] + ["%s_piece_%02d" % (kind, n) for n in range(1, pieces + 1)]
    with bpy.data.libraries.load(PILES) as (src, dst):
        dst.objects = [n for n in names if n in src.objects]
    out = []
    for ob in dst.objects:
        base = ob.parent.matrix_world.inverted() if ob.parent else Matrix.Identity(4)
        out.append((ob.data, base @ ob.matrix_world))
        for i, m in enumerate(ob.data.materials):
            first = bpy.data.materials.get(m.name.split(".")[0]) or m         # the two piles share their pallet colours
            ob.data.materials[i] = first
            MATS[first.name] = first
    return out


def add_mesh(P, me, M):
    for mi, mat in enumerate(me.materials):
        bm = bmesh.new()
        vs = [bm.verts.new(M @ v.co) for v in me.vertices]
        for p in me.polygons:
            if p.material_index == mi:
                try:
                    bm.faces.new([vs[i] for i in p.vertices])
                except ValueError:
                    pass
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        if bm.faces:
            P.add(bm, mat.name, True)
        else:
            bm.free()


# Where the two piles ride, in front of the frame (the game stands its own piles on these spots: the markers of
# scenes/models/sky_pavilion_site_model.tscn). A pile's front faces +Y here, which is the game's +Z.
PILE_WOOD = V((-0.56, -2.18, 0.0))
PILE_IRON = V((0.56, -2.18, 0.0))
POST = 1.39


def build_frame(P, dz):
    """The founding frame, its sill on Z = dz."""
    def o(p):
        return V(p) + Z * dz

    # The sill: four iron-shod oak beams, joists and a plank deck.
    for s in (-1, 1):
        P.box("sp_oak", o((s * POST, 0, 0.11)), (0.24, 3.02, 0.22), None, 0.012)
        P.box("sp_oak", o((0, s * POST, 0.11)), (3.02, 0.24, 0.22), None, 0.012)
    for x in (-0.70, 0.0, 0.70):
        P.box("sp_oak", o((x, 0, 0.10)), (0.14, 2.60, 0.16))
    for k in range(9):
        P.box("sp_oak_pale" if k % 2 else "sp_oak", o((-1.12 + k * 0.28, 0, 0.215)), (0.265, 2.56, 0.045), None, 0.006)
    for sx in (-1, 1):
        for sy in (-1, 1):
            c = V((sx * POST, sy * POST, 0))
            P.box("sp_iron", o(c + Z * 0.12), (0.30, 0.30, 0.25), None, 0.012)                    # the corner shoe
            P.box("sp_oak", o(c + Z * 0.98), (0.20, 0.20, 1.50), None, 0.012)                     # the post
            P.box("sp_iron", o(c + Z * 1.70), (0.25, 0.25, 0.12), None, 0.010)                    # its iron cap
            # Knee braces to the sill and the ring beam, and the iron lifting eye on the post's head.
            P.beam("sp_oak", o(c + V((-sx * 0.10, 0, 0.72))), o(c + V((-sx * 0.62, 0, 0.22))), 0.10, 0.10)
            P.beam("sp_oak", o(c + V((0, -sy * 0.10, 0.72))), o(c + V((0, -sy * 0.62, 0.22))), 0.10, 0.10)
            P.beam("sp_oak", o(c + V((-sx * 0.10, 0, 1.30))), o(c + V((-sx * 0.52, 0, 1.74))), 0.09, 0.09)
            P.beam("sp_oak", o(c + V((0, -sy * 0.10, 1.30))), o(c + V((0, -sy * 0.52, 1.74))), 0.09, 0.09)
            P.box("sp_iron", o(c + Z * 1.93), (0.16, 0.16, 0.06), None, 0.01)
            P.add(mk_ring_lathe([(0.035, -0.02), (0.075, -0.02), (0.075, 0.02), (0.035, 0.02)], o(c + Z * 2.01), X, 10), "sp_iron", False)
    # The ring beam, with iron straps at its joints.
    for s in (-1, 1):
        P.box("sp_oak", o((s * POST, 0, 1.81)), (0.20, 2.98, 0.18), None, 0.012)
        P.box("sp_oak", o((0, s * POST, 1.81)), (2.98, 0.20, 0.18), None, 0.012)
        for t in (-1, 1):
            P.box("sp_iron", o((s * POST, t * 0.72, 1.81)), (0.215, 0.10, 0.195))
            P.box("sp_iron", o((t * 0.72, s * POST, 1.81)), (0.10, 0.215, 0.195))
    # The Keep's strongbox, bolted to the deck: iron, banded, with the side's crest and a gold lock wheel.
    P.box("sp_iron_dark", o((0, 0.10, 0.72)), (1.16, 1.16, 0.96), None, 0.03)
    for z in (0.36, 0.72, 1.08):
        P.box("sp_iron", o((0, 0.10, z)), (1.20, 1.20, 0.07), None, 0.008)
    for s in (-1, 1):
        for t in (-1, 1):
            P.box("sp_iron", o((s * 0.545, 0.10 + t * 0.545, 0.72)), (0.12, 0.12, 1.00), None, 0.01)
    P.box("team_color", o((0, -0.488, 0.74)), (0.52, 0.02, 0.56))
    P.cyl("sp_gold", o((0, -0.50, 0.74)), o((0, -0.535, 0.74)), 0.13, seg=10)
    for k in range(4):
        a = k * pi / 4
        P.beam("sp_gold", o((cos(a) * -0.17, -0.545, 0.74 - sin(a) * 0.17)), o((cos(a) * 0.17, -0.545, 0.74 + sin(a) * 0.17)), 0.025, 0.025)
    P.box("team_color", o((0, 0.10, 1.206)), (0.70, 0.70, 0.012))
    # On the strongbox: a coil of rope and the rolled standard.
    for k in range(3):
        P.add(mk_ring_lathe([(0.16, 0.0), (0.21, -0.03), (0.26, 0.0), (0.21, 0.035)], o((-0.26, 0.26, 1.25 + k * 0.055)), Z, 10), "sp_rope", False)
    P.cyl("team_color", o((-0.42, -0.22, 1.28)), o((0.50, -0.14, 1.28)), 0.07, seg=8)
    P.cyl("sp_gold", o((0.50, -0.14, 1.28)), o((0.60, -0.13, 1.28)), 0.045, 0.02, seg=6)
    P.cyl("sp_oak", o((-0.52, -0.23, 1.28)), o((-0.42, -0.22, 1.28)), 0.025, seg=5)
    # Starboard: sawn planks, strapped. Port: bar iron in a rack.
    for k in range(5):
        for j in range(3):
            P.box("sp_oak_pale" if (k + j) % 2 else "sp_oak", o((0.86 + j * 0.135, 0.02 * (k % 2), 0.275 + k * 0.062)), (0.125, 2.30, 0.055), None, 0.005)
    for y in (-0.80, 0.82):
        P.box("sp_iron", o((0.995, y, 0.40)), (0.44, 0.05, 0.345))
    for k in range(4):
        for j in range(3 - k % 2):
            P.cyl("sp_iron", o((-1.12 + j * 0.085 + (k % 2) * 0.042, -1.10, 0.29 + k * 0.07)), o((-1.12 + j * 0.085 + (k % 2) * 0.042, 1.08, 0.29 + k * 0.07)), 0.036, seg=6)
    for y in (-0.72, 0.70):
        P.box("sp_oak", o((-1.035, y, 0.30)), (0.34, 0.09, 0.10))
        for s in (-1, 1):
            P.box("sp_oak", o((-1.035 + s * 0.16, y, 0.44)), (0.05, 0.09, 0.36))
    # Aft: two barrels and the tool chest. A ladder is lashed outside the aft posts.
    for x in (-0.42, 0.14):
        P.add(mk_lathe([(0.0, 0.0), (0.19, 0.0), (0.235, 0.27), (0.19, 0.54), (0.0, 0.54)], o((x, 1.02, 0.24)), Z, 10), "sp_oak")
        for z in (0.33, 0.51, 0.69):
            r = 0.205 if z != 0.51 else 0.24
            P.add(mk_ring_lathe([(r, -0.018), (r + 0.012, -0.018), (r + 0.012, 0.018), (r, 0.018)], o((x, 1.02, z)), Z, 10), "sp_iron", False)
    P.box("sp_oak", o((0.74, 1.04, 0.40)), (0.52, 0.34, 0.32), None, 0.012)
    P.box("sp_iron", o((0.74, 1.04, 0.565)), (0.54, 0.36, 0.03), None, 0.006)
    P.box("sp_gold", o((0.74, 0.865, 0.44)), (0.09, 0.02, 0.09))
    for s in (-1, 1):
        P.cyl("sp_oak_pale", o((-0.95, POST + 0.15, 0.30 + s * 0.17)), o((0.95, POST + 0.15, 0.30 + s * 0.17)), 0.028, seg=6)
    for k in range(7):
        x = -0.78 + k * 0.26
        P.cyl("sp_oak_pale", o((x, POST + 0.15, 0.13)), o((x, POST + 0.15, 0.47)), 0.018, seg=5)
    # A lantern under the front of the ring beam, and the claim pennon on the front port post.
    P.cyl("sp_iron", o((0, -POST, 1.72)), o((0, -POST, 1.60)), 0.012, seg=4)
    P.cyl("sp_amber", o((0, -POST, 1.60)), o((0, -POST, 1.46)), 0.055, 0.045, seg=6)
    P.cyl("sp_iron", o((0, -POST, 1.46)), o((0, -POST, 1.43)), 0.065, seg=6)
    P.cyl("sp_iron", o((0, -POST, 1.61)), o((0, -POST, 1.64)), 0.065, 0.02, seg=6)
    # The apron: two iron-shod runners out in front with a plank bed for the loose Wood and Iron.
    for sx in (-1, 1):
        P.box("sp_oak", o((sx * 1.12, -2.14, 0.06)), (0.12, 1.30, 0.12), None, 0.01)
        P.box("sp_iron", o((sx * 1.12, -2.80, 0.07)), (0.16, 0.06, 0.16), None, 0.008)
    for y in (-1.74, -2.18, -2.62):
        P.box("sp_oak_pale", o((0, y, 0.012)), (2.16, 0.30, 0.024))
    P.box("sp_iron", o((0, -2.80, 0.05)), (2.30, 0.05, 0.05))


P = Part()
build_frame(P, CARRY)
for kind, pieces, at in (("wood", 3, PILE_WOOD), ("iron", 4, PILE_IRON)):
    for me, M in load_pile(kind, pieces):
        add_mesh(P, me, T(at + Z * (CARRY + 0.024)) @ rot_z(pi) @ M)
# Lashings over the two piles, so they stay on the apron in flight.
for at, h in ((PILE_WOOD, 0.25), (PILE_IRON, 0.20)):
    for dy in (-0.20, 0.20):
        c = at + Z * CARRY
        P.tube("sp_rope", [c + V((-0.47, dy, 0.03)), c + V((-0.40, dy, h)), c + V((0.40, dy, h)), c + V((0.47, dy, 0.03))], 0.014, seg=4)
cargo = fin(P, "cargo", T((0, 0, CARRY)), airframe)

P = Part()
build_frame(P, 0.0)
site_root = empty(SITE, "site_root", Matrix.Identity(4), None, 0.5)
fin(P, "site_frame", Matrix.Identity(4), site_root, coll=SITE)

bpy.context.view_layer.update()
tris = 0
lo, hi = V((9, 9, 9)), V((-9, -9, -9))
for o in C.all_objects:
    if o.type == "MESH":
        o.data.calc_loop_triangles()
        tris += len(o.data.loop_triangles)
        for c in o.bound_box:
            p = o.matrix_world @ V(c)
            lo = V((min(lo.x, p.x), min(lo.y, p.y), min(lo.z, p.z)))
            hi = V((max(hi.x, p.x), max(hi.y, p.y), max(hi.z, p.z)))
assert abs(lo.z) < 0.02, "The pylons' feet should stand on the ground: %.3f" % lo.z
print("TRIS", tris, "BOUNDS", tuple(round(v, 2) for v in lo), tuple(round(v, 2) for v in hi))
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("SAVED", OUT, len(C.all_objects), "objects")
