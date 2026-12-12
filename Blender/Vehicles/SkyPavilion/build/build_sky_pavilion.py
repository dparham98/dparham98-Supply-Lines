"""Builds SkyPavilion.blend from nothing: the Arthurian Knights' Sky-Pavilion, a wyvern skycrane carrying a folded Keep.

  blender --background --python-exit-code 1 --python build_sky_pavilion.py

Everything is rebuilt each run (docs/SKY_PAVILION_MODEL.md). The prow is to -Y, Z is up, sizes are true metres and the
feet of the four deployed pylons stand on Z = 0. The game shows it at scale 1.

Visual identity, Arthurian Art Deco Dragon-Fantasy Sci-Fi, after the Starfire Wyvern Express:
  - a short, deep dark-obsidian rigid hull with sovereign-gold rails and a stepped gold dorsal spine crest
  - the train's obsidian-and-gold dragon head as the prow, three quarters the size, with amber eyes
  - two fixed, swept `team_color_glow` dragon wings on gold spars, so it reads as a kite from the game camera
  - a `team_color` saddle on the hull's back
  - amber lift lanterns under the wing roots and a gilded hexagonal tail lantern
  - the cargo: the Keep's pearl-ivory ziggurat crown, held by four gold mooring claws, with the four corner pylons
    folded along its sides like tucked talons. They swing down as legs when it lands.

Nodes: pavilion_root > airframe_root > hull (wing_L, wing_R, lift_glow, tail_lantern) and crown (pylon_FL/FR/BL/BR).
animate_sky_pavilion.py keys the clips.
"""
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
bpy.ops.wm.read_factory_settings(use_empty=True)

# The Knights train's palette (build_knights_train.py), under this model's own names.
material("sp_obsidian", (0.068, 0.078, 0.105), 0.58, 0.36)
material("sp_obsidian_dark", (0.032, 0.038, 0.052), 0.62, 0.44)
material("sp_ivory", (0.740, 0.710, 0.630), 0.10, 0.48)
material("sp_ivory_trim", (0.640, 0.610, 0.540), 0.14, 0.50)
material("sp_gold", (0.840, 0.640, 0.220), 0.86, 0.24)
material("sp_gold_dark", (0.560, 0.400, 0.140), 0.82, 0.34)
material("sp_interior", (0.020, 0.022, 0.030), 0.15, 0.85)
material("team_color", (0.060, 0.280, 0.780), 0.24, 0.34)
material("team_color_glow", (0.050, 0.300, 0.920), 0.10, 0.16, (0.06, 0.36, 1.00), 1.45)
material("sp_amber", (1.00, 0.56, 0.12), 0.05, 0.20, (1.00, 0.52, 0.10), 2.6)
material("sp_lift", (1.00, 0.66, 0.22), 0.0, 0.30, (1.00, 0.60, 0.16), 3.0)

C = bpy.data.collections.new("sky_pavilion")
bpy.context.scene.collection.children.link(C)
root = empty(C, "pavilion_root", Matrix.Identity(4), None, 0.5)
airframe = empty(C, "airframe_root", T((0, 0, 2.2)), root, 0.4)


def fin(P, name, world, parent, sharp=0.22):
    return finish(C, P, name, world, parent, sharp=sharp)


def sym_ring(pts_pos_x):
    """A closed ring from its +X half, listed from the bottom centre to the top centre."""
    ring = [V(p) for p in pts_pos_x]
    for x, y, z in reversed(pts_pos_x):
        if abs(x) > 1e-5:
            ring.append(V((-x, y, z)))
    return ring


def membrane(P, mat, p0, p1, p2, p3, thick=0.05):
    n = (V(p1) - V(p0)).cross(V(p3) - V(p0))
    n = Z.copy() if n.length < 1e-5 else n.normalized()
    top = [V(p) + n * (thick * 0.5) for p in (p0, p1, p2, p3)]
    bot = [V(p) - n * (thick * 0.5) for p in (p0, p1, p2, p3)]
    P.add(mk_loft([bot, top], cap=True), mat, False)


def blade(P, mat, p0, p1, w0, h0, w1=0.012, h1=0.014):
    p0v, p1v = V(p0), V(p1)
    fwd = (p1v - p0v).normalized()
    rt = fwd.cross(Z)
    rt = X.copy() if rt.length < 1e-4 else rt.normalized()
    up = rt.cross(fwd).normalized()
    r0 = [p0v - rt * w0, p0v + up * h0, p0v + rt * w0, p0v - up * h0]
    r1 = [p1v - rt * w1, p1v + up * h1, p1v + rt * w1, p1v - up * h1]
    P.add(mk_loft([r0, r1], cap=True), mat, False)


# ----------------------------------------------------------------- hull stations: (y, half width, half height, centre z)
STATIONS = [(-2.90, 0.34, 0.34, 2.74), (-2.20, 0.72, 0.54, 2.72), (-1.00, 0.96, 0.63, 2.71), (0.60, 0.98, 0.64, 2.72),
            (2.00, 0.72, 0.50, 2.77), (3.10, 0.24, 0.24, 2.85)]


def station(y):
    for a, b in zip(STATIONS, STATIONS[1:]):
        if a[0] <= y <= b[0]:
            k = (y - a[0]) / (b[0] - a[0])
            return tuple(a[i] + (b[i] - a[i]) * k for i in range(1, 4))
    return STATIONS[0][1:] if y < STATIONS[0][0] else STATIONS[-1][1:]


def hull_ring(y, grow=0.0):
    w, h, zc = station(y)
    w, h = w + grow, h + grow
    return sym_ring([(0.0, y, zc - h), (0.55 * w, y, zc - 0.80 * h), (w, y, zc - 0.15 * h), (0.95 * w, y, zc + 0.35 * h),
                     (0.50 * w, y, zc + 0.90 * h), (0.0, y, zc + h)])


def shoulder(y, sx, grow=0.02):
    w, h, zc = station(y)
    return V((sx * (0.95 * w + grow), y, zc + 0.35 * h + grow))


def belt(y, sx, grow=0.02):
    w, h, zc = station(y)
    return V((sx * (w + grow), y, zc - 0.15 * h))


def top(y):
    w, h, zc = station(y)
    return zc + h


# ================================================================= hull
P = Part()
P.add(mk_loft([hull_ring(s[0]) for s in STATIONS]), "sp_obsidian", False)

# Gold shoulder and belt rails from prow to tail, and dark belly keel.
for sx in (-1, 1):
    ys = [s[0] for s in STATIONS]
    for a, b in zip(ys, ys[1:]):
        P.cyl("sp_gold", shoulder(a, sx), shoulder(b, sx), 0.040, seg=6)
        P.cyl("sp_gold_dark", belt(a, sx), belt(b, sx), 0.034, seg=6)
    # Zeppelin fluting: recessed dark louvers with gold slats on the flanks, fore and aft of the wing.
    for y0 in (-1.95, 1.05):
        for k in range(5):
            y = y0 + k * 0.15
            w, h, zc = station(y)
            P.box("sp_gold", (sx * (w + 0.012), y, zc + 0.08 * h), (0.04, 0.05, 0.40 * h + 0.08), None, 0.005)
P.box("sp_obsidian_dark", (0, 0.05, 2.14), (0.52, 3.6, 0.14), None, 0.03)

# The team-colour saddle over the hull's back, where the game camera sees it, between gold borders.
SADDLE = (-1.15, 0.95)


def saddle_ring(y, grow):
    w, h, zc = station(y)
    return sym_ring([(0.93 * w, y, zc + 0.28 * h), (0.95 * w + grow, y, zc + 0.36 * h + grow * 0.5),
                     (0.50 * w + grow * 0.6, y, zc + 0.90 * h + grow), (0.0, y, zc + h + grow)])


P.add(mk_loft([saddle_ring(SADDLE[0], 0.035), saddle_ring(-0.1, 0.035), saddle_ring(SADDLE[1], 0.035)]), "team_color", False)
for y in SADDLE:
    P.add(mk_loft([saddle_ring(y - 0.045, 0.050), saddle_ring(y + 0.045, 0.050)]), "sp_gold", False)

# Stepped gold dorsal spine crest, the train's.
for k in range(9):
    y = -2.25 + k * 0.58
    h = 0.34 if 1 <= k <= 6 else 0.25
    z = top(y) + 0.03
    P.box("sp_gold", (0.0, y, z + h * 0.34), (0.12, 0.34, h), rot_x(radians(28)), 0.015)
    P.box("sp_gold_dark", (0.0, y, z + 0.02), (0.19, 0.40, 0.08), None, 0.01)

# Tail: a swept dorsal fin and two small tailplanes in obsidian with gold edges.
blade(P, "sp_obsidian", (0.0, 2.15, 3.18), (0.0, 3.55, 4.00), 0.055, 0.42, 0.02, 0.10)
P.cyl("sp_gold", (0.0, 1.82, 3.30), (0.0, 3.56, 4.08), 0.040, 0.020, seg=6)
for sx in (-1, 1):
    blade(P, "sp_obsidian", (sx * 0.30, 2.45, 2.84), (sx * 1.25, 3.45, 2.96), 0.30, 0.045, 0.08, 0.02)
    P.cyl("sp_gold", (sx * 0.30, 2.16, 2.86), (sx * 1.27, 3.38, 2.98), 0.034, 0.016, seg=6)

# --- The dragon head prow: the train's head (build_knights_train.py section 3) at three quarters.
HS = 0.75


def hd(p):
    return V((p[0] * HS, (p[1] + 3.25) * HS - 2.72, (p[2] - 2.90) * HS + 2.80))


def hring(pts):
    return [hd(p) for p in sym_ring(pts)]


P.add(mk_loft([hring([(0.16, -5.26, 2.48), (0.28, -5.18, 2.58), (0.22, -5.06, 2.86)]),
               hring([(0.34, -4.62, 2.68), (0.50, -4.55, 2.82), (0.36, -4.42, 3.16)]),
               hring([(0.44, -3.96, 2.82), (0.64, -3.92, 3.04), (0.48, -3.82, 3.44)]),
               hring([(0.52, -3.26, 2.84), (0.72, -3.26, 3.12), (0.56, -3.24, 3.58)])]), "sp_obsidian", False)
P.add(mk_loft([hring([(0.12, -5.12, 2.02), (0.24, -5.02, 2.08), (0.18, -4.96, 2.22)]),
               hring([(0.26, -4.46, 2.16), (0.44, -4.38, 2.26), (0.32, -4.32, 2.44)]),
               hring([(0.40, -3.65, 2.24), (0.56, -3.62, 2.38), (0.42, -3.60, 2.60)])]), "sp_obsidian", False)
P.box("sp_interior", hd((0.0, -4.45, 2.48)), (0.44 * HS, 0.85 * HS, 0.40 * HS), rot_x(radians(-10)))
P.box("sp_amber", hd((0.0, -4.05, 2.42)), (0.22 * HS, 0.34 * HS, 0.14 * HS), rot_x(radians(-10)))
P.box("sp_gold", hd((0.0, -5.22, 2.68)), (0.22 * HS, 0.24 * HS, 0.18 * HS), rot_x(radians(-22)), 0.015)
P.cyl("sp_gold", hd((0.0, -5.18, 2.80)), hd((0.0, -3.45, 3.58)), 0.045, 0.065, seg=6)
P.box("sp_gold", hd((0.0, -5.06, 2.06)), (0.28 * HS, 0.22 * HS, 0.14 * HS), rot_x(radians(12)), 0.01)
# Ivory collar plates joining the head to the hull, with a gold gorget ring.
P.add(mk_loft([hull_ring(-2.92, 0.05), hull_ring(-2.55, 0.055)]), "sp_ivory", False)
P.add(mk_loft([hull_ring(-2.56, 0.075), hull_ring(-2.46, 0.075)]), "sp_gold", False)
for sx in (-1, 1):
    P.box("sp_gold", hd((sx * 0.44, -4.34, 3.10)), (0.10 * HS, 0.56 * HS, 0.09 * HS), rot_y(radians(sx * 24)), 0.01)
    P.box("sp_amber", hd((sx * 0.46, -4.36, 2.94)), (0.14 * HS, 0.36 * HS, 0.14 * HS), rot_z(radians(-sx * 16)), 0.01)
    for k, fy in enumerate((-5.00, -4.76, -4.52)):
        fz = 2.52 + k * 0.05
        P.cyl("sp_gold", hd((sx * (0.18 + k * 0.05), fy, fz)), hd((sx * (0.16 + k * 0.05), fy - 0.02, fz - 0.16)), 0.034, 0.007, seg=5)
    for k, fy in enumerate((-4.90, -4.64)):
        fz = 2.16 + k * 0.05
        P.cyl("sp_gold", hd((sx * (0.16 + k * 0.05), fy, fz)), hd((sx * (0.15 + k * 0.05), fy + 0.01, fz + 0.14)), 0.030, 0.007, seg=5)
    blade(P, "sp_gold", hd((sx * 0.28, -4.14, 3.34)), hd((sx * 0.48, -3.14, 4.14)), 0.085, 0.10)
    blade(P, "sp_gold", hd((sx * 0.48, -4.02, 3.04)), hd((sx * 0.88, -3.28, 3.60)), 0.065, 0.078)
    blade(P, "sp_gold", hd((sx * 0.54, -4.00, 2.74)), hd((sx * 0.90, -3.44, 3.12)), 0.050, 0.060)

# --- Wing trunnions, lift-lantern housings and the four gold mooring claws that hold the crown.
WING_ROOT_Y = -0.30
for sx in (-1, 1):
    P.cyl("sp_obsidian", (sx * 0.86, WING_ROOT_Y, 2.96), (sx * 1.22, WING_ROOT_Y, 3.02), 0.24, 0.20, seg=12)
    P.cyl("sp_gold", (sx * 0.98, WING_ROOT_Y, 2.98), (sx * 1.16, WING_ROOT_Y, 3.01), 0.26, seg=12)
    P.cyl("team_color", (sx * 1.20, WING_ROOT_Y, 3.02), (sx * 1.27, WING_ROOT_Y, 3.03), 0.17, seg=12)
    # Lift lantern housing: an obsidian drum with a gold sunburst collar, open below.
    c = V((sx * 1.16, 0.55, 2.50))
    P.cyl("sp_obsidian", c + Z * 0.16, c - Z * 0.14, 0.30, 0.34, seg=8)
    P.add(mk_annulus(c - Z * 0.17, 0.24, 0.37, 0.05, seg=8), "sp_gold", True)
    P.beam("sp_obsidian", (sx * 0.70, 0.55, 2.62), (sx * 1.00, 0.55, 2.56), 0.36, 0.22, 0.02)
    for k in range(8):
        a = k * pi / 4 + pi / 8
        P.cyl("sp_gold", c + V((cos(a) * 0.30, sin(a) * 0.30, 0.17)), c + V((cos(a) * 0.35, sin(a) * 0.35, -0.15)), 0.022, seg=5)
    for sy in (-1, 1):
        a = V((sx * 0.50, 0.05 + sy * 0.95, 2.28))
        b = V((sx * 1.04, 0.05 + sy * 1.04, 1.95))
        c2 = V((sx * 1.04, 0.05 + sy * 1.04, 1.66))
        P.beam("sp_gold", a, b, 0.13, 0.10, 0.015)
        P.beam("sp_gold", b, c2, 0.13, 0.10, 0.015)
        P.beam("sp_gold_dark", c2, c2 + V((-sx * 0.16, -sy * 0.16, -0.02)), 0.12, 0.08, 0.01)
        P.cyl("sp_gold_dark", b + V((sx * 0.08, 0, 0)), b - V((sx * 0.08, 0, 0)), 0.085, seg=8)

hull = fin(P, "hull", T((0, 0, 2.72)), airframe)

# ================================================================= wings, one object a side, pivot at the root
for sx, name in ((-1, "wing_L"), (1, "wing_R")):
    P = Part()
    rt = V((sx * 1.10, WING_ROOT_Y, 3.00))
    tips = [V((sx * 3.40, 0.70, 3.42)), V((sx * 3.50, 1.75, 3.35)), V((sx * 3.08, 2.60, 3.26)), V((sx * 2.45, 3.05, 3.16)),
            V((sx * 1.75, 3.08, 3.07)), V((sx * 1.12, 2.15, 2.98))]
    inner = [rt.lerp(t, 0.10) for t in tips]
    P.cyl("sp_gold", rt, tips[0], 0.085, 0.040, seg=8)
    P.cyl("sp_gold", tips[0], tips[0] + V((sx * 0.10, 0.30, 0.06)), 0.040, 0.010, seg=6)
    P.cyl("sp_obsidian", rt.lerp(tips[0], 0.14), rt.lerp(tips[0], 0.66), 0.096, 0.066, seg=6)
    for i, tip in enumerate(tips[1:], start=1):
        P.cyl("sp_gold", rt, tip, 0.052 - i * 0.004, 0.020, seg=6)
    for i in range(len(tips) - 1):
        # Scalloped like a dragon's wing: the trailing edge dips toward the root between each pair of ribs.
        mid = tips[i].lerp(tips[i + 1], 0.5).lerp(rt, 0.13)
        imid = inner[i].lerp(inner[i + 1], 0.5)
        membrane(P, "team_color_glow", inner[i], tips[i], mid, imid)
        membrane(P, "team_color_glow", imid, mid, tips[i + 1], inner[i + 1])
    membrane(P, "team_color_glow", rt, inner[0], inner[-1], rt + V((0.0, 0.40, -0.02)), 0.044)
    fin(P, name, T(rt), hull)

# ================================================================= lift glow (pulsed by the clips) and tail lantern
P = Part()
for sx in (-1, 1):
    c = V((sx * 1.16, 0.55, 2.50))
    P.cyl("sp_lift", c - Z * 0.02, c - Z * 0.20, 0.22, 0.25, seg=8)
P.cyl("sp_lift", (0, 0.05, 2.10), (0, 0.05, 2.05), 0.20, seg=8)
fin(P, "lift_glow", T((0, 0.55, 2.40)), hull)

P = Part()
L = V((0, 3.14, 2.85))
P.cyl("sp_gold", L - Y * 0.10, L + Y * 0.02, 0.20, 0.22, seg=6)
P.cyl("sp_amber", L + Y * 0.02, L + Y * 0.30, 0.17, 0.17, seg=6)
for k in range(6):
    a = k * pi / 3
    P.cyl("sp_gold", L + V((cos(a) * 0.19, 0.0, sin(a) * 0.19)), L + V((cos(a) * 0.19, 0.32, sin(a) * 0.19)), 0.024, seg=5)
P.cyl("team_color", L + Y * 0.30, L + Y * 0.40, 0.22, 0.10, seg=6)
P.cyl("sp_gold", L + Y * 0.40, L + Y * 0.50, 0.06, 0.012, seg=6)
fin(P, "tail_lantern", T(L), hull)

# ================================================================= the crown: the Keep's ziggurat roof cap, folded for flight
CY = 0.05          # the crown's centre along the hull
P = Part()
P.box("sp_obsidian_dark", (0, CY, 0.99), (2.90, 2.90, 0.08), None, 0.02)
P.box("sp_gold", (0, CY, 1.04), (3.05, 3.05, 0.03), None, 0.0)
P.box("sp_ivory", (0, CY, 1.08), (3.00, 3.00, 0.10), None, 0.02)
P.box("sp_ivory", (0, CY, 1.30), (2.56, 2.56, 0.34), None, 0.03)
P.box("sp_gold", (0, CY, 1.485), (2.62, 2.62, 0.045), None, 0.01)
P.box("sp_ivory_trim", (0, CY, 1.62), (1.96, 1.96, 0.26), None, 0.03)
P.box("sp_gold", (0, CY, 1.765), (2.02, 2.02, 0.04), None, 0.01)


def square(half, z):
    return [V((-half, CY - half, z)), V((half, CY - half, z)), V((half, CY + half, z)), V((-half, CY + half, z))]


P.add(mk_loft([square(0.93, 1.78), square(0.50, 2.06)]), "team_color", True)
P.box("sp_gold", (0, CY, 2.07), (1.04, 1.04, 0.04), None, 0.01)
for i in range(4):
    R = rot_z(i * pi / 2)
    o = V((0, CY, 0))

    def w(p, R=R, o=o):
        return o + R @ V(p)

    # Hip ribs on the enamel cap, amber lancets and fluted ivory piers on each face, a gold sunburst on the base.
    P.cyl("sp_gold", w((0.93, -0.93, 1.78)), w((0.50, -0.50, 2.07)), 0.035, seg=5)
    for k in (-2, -1, 0, 1, 2):
        P.box("sp_amber", w((k * 0.42, -1.285, 1.30)), (0.13, 0.03, 0.22), R, 0.0)
        P.box("sp_gold_dark", w((k * 0.42, -1.287, 1.30)), (0.17, 0.02, 0.26), R, 0.0)
    for k in (-1, 0, 1):
        P.box("sp_amber", w((k * 0.50, -0.985, 1.62)), (0.12, 0.03, 0.15), R, 0.0)
    for k in (-2.5, -1.5, -0.5, 0.5, 1.5, 2.5):
        P.box("sp_ivory_trim", w((k * 0.42, -1.30, 1.30)), (0.09, 0.05, 0.34), R, 0.01)
    for k in range(5):
        a = radians(-50 + k * 25)
        P.cyl("sp_gold", w((0.0, -1.52, 0.985)), w((sin(a) * 0.55, -1.52, 0.985 + cos(a) * 0.10)), 0.016, seg=4)
    # Corner socket and the hinge arm a pylon hangs from.
    P.box("sp_obsidian", w((1.36, -1.36, 1.10)), (0.40, 0.40, 0.34), R, 0.03)
    P.box("sp_gold", w((1.36, -1.36, 1.29)), (0.30, 0.30, 0.05), R, 0.01)
# The rolled standard carried across the front, and one across the back.
for sy in (-1, 1):
    P.cyl("team_color", (-1.05, CY + sy * 1.60, 1.20), (1.05, CY + sy * 1.60, 1.20), 0.085, seg=8)
    for sx in (-1, 1):
        P.cyl("sp_gold", (sx * 1.05, CY + sy * 1.60, 1.20), (sx * 1.16, CY + sy * 1.60, 1.20), 0.10, 0.04, seg=8)
        P.box("sp_gold_dark", (sx * 0.60, CY + sy * 1.55, 1.20), (0.06, 0.14, 0.22), None, 0.01)
HINGE_X, HINGE_Y, HINGE_Z = 1.82, 1.30, 1.00
for sx in (-1, 1):
    for sy in (-1, 1):
        P.beam("sp_obsidian", (sx * 1.40, CY + sy * HINGE_Y, HINGE_Z + 0.03), (sx * HINGE_X, CY + sy * HINGE_Y, HINGE_Z), 0.24, 0.16, 0.02)
crown = fin(P, "crown", T((0, CY, 1.0)), airframe)

# ================================================================= the four corner pylons, drawn deployed (legs down)
for sx, sy, name in ((-1, -1, "pylon_FL"), (1, -1, "pylon_FR"), (-1, 1, "pylon_BL"), (1, 1, "pylon_BR")):
    P = Part()
    h = V((sx * HINGE_X, CY + sy * HINGE_Y, HINGE_Z))
    P.cyl("sp_gold_dark", h - X * 0.20, h + X * 0.20, 0.10, seg=8)
    P.cyl("sp_obsidian", h + Z * 0.04, h - Z * 0.10, 0.25, 0.27, seg=6, flat=True)
    P.cyl("sp_gold", h - Z * 0.10, h - Z * 0.15, 0.275, seg=6, flat=True)
    P.cyl("sp_ivory", h - Z * 0.15, h - Z * 0.80, 0.235, 0.215, seg=6, flat=True)
    P.cyl("sp_gold", h - Z * 0.50, h - Z * 0.545, 0.245, seg=6, flat=True)
    P.cyl("sp_obsidian", h - Z * 0.80, h - Z * 0.93, 0.24, 0.28, seg=6, flat=True)
    P.cyl("sp_obsidian_dark", h - Z * 0.93, h - Z * 1.00, 0.30, seg=6, flat=True)
    # An amber lancet on the outer face and a team-colour pennon band under the cap.
    P.box("sp_amber", h + V((sx * 0.215, 0, -0.33)), (0.03, 0.09, 0.24))
    P.box("sp_amber", h + V((sx * 0.200, 0, -0.66)), (0.03, 0.09, 0.16))
    P.cyl("team_color", h - Z * 0.17, h - Z * 0.25, 0.245, seg=6, flat=True)
    fin(P, name, T(h), crown)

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
print("TRIS", tris, "BOUNDS", tuple(round(v, 2) for v in lo), tuple(round(v, 2) for v in hi))
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("SAVED", OUT, len(C.all_objects), "objects")
