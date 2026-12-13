"""Builds AirBalloon.blend from nothing: the Knights' Supply Balloon as an Art Deco lantern (2026-12-10).

  blender --background --python-exit-code 1 --python build_balloon.py

Everything is rebuilt each run (docs/AIR_BALLOON.md). It keeps the 2026-11-24 balloon's nodes, pivots and size, so
animate_balloon.py, export_balloon.py and the game use it unchanged:
  balloon_root > airframe_root (0, 0, 2.75) >
    envelope_hull (0, 0, 3.70) > rudder_fin
    burner_rig (0, 0, 1.82) > burner_flame (0, 0, 1.92)
    gondola_hull (0, 0, 0.56) > crate_slot_1..4, prop_L, prop_R
The prow is to -Y, Z is up, sizes are true metres and the skids stand on Z = 0. Nothing below Z = 0.45 reaches past
1.26 m from the axis, so it sits inside the Keep's mooring claws (hinged at 1.56 m, on the diagonals).

Visual identity, Arthurian Art Deco: the cheap, light one of the Knights' aircraft, so no dragon head and no obsidian hull.
  - a stepped, faceted lantern envelope of sixteen flat gores, pearl ivory and `team_color` by turns, with gold ribs
    and a gold girdle: a sixteen-ray sunburst from the game camera, like the King's Roads roundels
  - amber lantern panes low on the ivory gores and an amber mouth, lit by the burner
  - a small obsidian crown cap with an amber finial
  - one dragon-fin rudder in `team_color_glow` on gold spars, which shows its heading
  - a honey-oak and ebony marquetry gondola with gold corners (it costs Wood)
  - the four crates on gold outrigger claws fore, aft and to each side, clear of the envelope, so the game can show
    how many it carries (air_balloon.gd shows crate_slot_1..N)
  - two gold sunburst fans as propellers.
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

OUT = os.path.normpath(os.path.join(HERE, "..", "AirBalloon.blend"))
bpy.ops.wm.read_factory_settings(use_empty=True)

material("ab_ivory", (0.780, 0.750, 0.670), 0.08, 0.50)
material("ab_ivory_trim", (0.640, 0.610, 0.540), 0.12, 0.50)
material("ab_obsidian", (0.068, 0.078, 0.105), 0.58, 0.36)
material("ab_obsidian_dark", (0.032, 0.038, 0.052), 0.62, 0.44)
material("ab_gold", (0.840, 0.640, 0.220), 0.86, 0.24)
material("ab_gold_dark", (0.560, 0.400, 0.140), 0.82, 0.34)
material("ab_oak", (0.420, 0.250, 0.095), 0.0, 0.62)
material("ab_oak_pale", (0.600, 0.450, 0.240), 0.0, 0.60)
material("ab_ebony", (0.050, 0.036, 0.028), 0.0, 0.58)
material("team_color", (0.060, 0.280, 0.780), 0.20, 0.40)
material("team_color_glow", (0.050, 0.300, 0.920), 0.10, 0.16, (0.06, 0.36, 1.00), 1.45)
material("ab_amber", (1.00, 0.60, 0.16), 0.05, 0.22, (1.00, 0.56, 0.12), 2.4)
material("ab_flame", (1.00, 0.66, 0.22), 0.0, 0.30, (1.00, 0.60, 0.16), 3.0)

C = bpy.data.collections.new("air_balloon")
bpy.context.scene.collection.children.link(C)
root = empty(C, "balloon_root", Matrix.Identity(4), None, 1.0)
airframe = empty(C, "airframe_root", T((0, 0, 2.75)), root, 0.8)


def fin(P, name, world, parent, sharp=0.22):
    return finish(C, P, name, world, parent, sharp=sharp)


def add_faces(P, mat, quads):
    """Adds faces as they are wound (no recalculation): open shells keep the side they were given."""
    if mat not in P.slots:
        P.slots.append(mat)
    i = P.slots.index(mat)
    for q in quads:
        f = P.bm.faces.new([P.bm.verts.new(V(p)) for p in q])
        f.material_index = i
        f.smooth = False


def membrane(P, mat, p0, p1, p2, p3, thick=0.04):
    n = (V(p1) - V(p0)).cross(V(p3) - V(p0))
    n = X.copy() if n.length < 1e-5 else n.normalized()
    top = [V(p) + n * (thick * 0.5) for p in (p0, p1, p2, p3)]
    bot = [V(p) - n * (thick * 0.5) for p in (p0, p1, p2, p3)]
    P.add(mk_loft([bot, top], cap=True), mat, False)


GORES = 16
STEP = 2 * pi / GORES


def ring_pt(k, r, z):
    a = k * STEP
    return V((cos(a) * r, sin(a) * r, z))


# ================================================================= envelope: a stepped lantern of sixteen flat gores
# (radius, height) up the envelope. The mouth and the crown are obsidian; between them the gores take turns.
MOUTH = [(0.46, 2.08), (0.58, 2.30)]
BODY = [(0.58, 2.30), (1.22, 2.98), (1.48, 3.48), (1.48, 3.66), (1.34, 4.28), (1.02, 4.80)]
CROWN = [(1.02, 4.80), (0.92, 4.80), (0.84, 4.98), (0.58, 4.98), (0.50, 5.14), (0.26, 5.14), (0.20, 5.28), (0.0, 5.30)]
P = Part()


def band(profile, mat_of):
    for k in range(GORES):
        quads = []
        for (r0, z0), (r1, z1) in zip(profile, profile[1:]):
            quads.append([ring_pt(k, r0, z0), ring_pt(k + 1, r0, z0), ring_pt(k + 1, r1, z1), ring_pt(k, r1, z1)])
        add_faces(P, mat_of(k), quads)


band(MOUTH, lambda k: "ab_obsidian")
band(BODY, lambda k: "team_color" if k % 2 == 0 else "ab_ivory")
band(CROWN, lambda k: "ab_obsidian" if k % 2 == 0 else "ab_obsidian_dark")
# The lit mouth, seen from below, and its gold lip.
add_faces(P, "ab_amber", [[ring_pt(k + 1, 0.46, 2.085), ring_pt(k, 0.46, 2.085), V((0, 0, 2.085))] for k in range(GORES)])
P.add(mk_annulus((0, 0, 2.05), 0.44, 0.52, 0.06, seg=GORES), "ab_gold", True)
P.add(mk_annulus((0, 0, 2.28), 0.56, 0.64, 0.05, seg=GORES), "ab_gold", True)
# Gold ribs up every seam, the girdle at the widest step, and gold rims on the crown's steps.
for k in range(GORES):
    for (r0, z0), (r1, z1) in zip(BODY, BODY[1:]):
        P.cyl("ab_gold", ring_pt(k, r0 + 0.012, z0), ring_pt(k, r1 + 0.012, z1), 0.030, seg=4)
P.add(mk_annulus((0, 0, 3.47), 1.44, 1.535, 0.20, seg=GORES), "ab_gold", True)
P.add(mk_annulus((0, 0, 3.53), 1.50, 1.555, 0.08, seg=GORES), "ab_gold_dark", True)
P.add(mk_annulus((0, 0, 4.775), 0.90, 1.05, 0.05, seg=GORES), "ab_gold", True)
P.add(mk_annulus((0, 0, 4.965), 0.56, 0.87, 0.035, seg=GORES), "ab_gold", True)
P.add(mk_annulus((0, 0, 5.125), 0.24, 0.53, 0.035, seg=GORES), "ab_gold", True)
# The amber finial in a gold cage.
P.cyl("ab_gold", (0, 0, 5.26), (0, 0, 5.36), 0.16, 0.12, seg=8)
P.cyl("ab_amber", (0, 0, 5.36), (0, 0, 5.56), 0.085, 0.07, seg=6)
P.cyl("ab_gold", (0, 0, 5.56), (0, 0, 5.70), 0.10, 0.012, seg=6)
for k in range(4):
    a = k * pi / 2 + pi / 4
    P.cyl("ab_gold", (cos(a) * 0.11, sin(a) * 0.11, 5.34), (cos(a) * 0.10, sin(a) * 0.10, 5.58), 0.016, seg=4)
# Lantern panes: an amber lancet low on each ivory gore, in a gold frame, and a gold sunburst stud on each blue one.
for k in range(GORES):
    a = (k + 0.5) * STEP
    out = V((cos(a), sin(a), 0.0))
    (r0, z0), (r1, z1) = BODY[0], BODY[1]
    slope = (V((r1, 0, z1)) - V((r0, 0, z0))).normalized()
    mid_r, mid_z = r0 + (r1 - r0) * 0.56, z0 + (z1 - z0) * 0.56
    tilt = Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(-(pi / 2 - radians(0)) + 0.0, 4, "Y")
    centre = out * (mid_r * cos(STEP / 2) + 0.012) + Z * mid_z
    along = (out * slope.x + Z * slope.z)
    side = Z.cross(out).normalized()
    normal = side.cross(along).normalized()
    R = basis(side, along, -normal if normal.dot(out) < 0 else normal)
    if k % 2 == 1:
        P.box("ab_gold_dark", centre, (0.17, 0.50, 0.020), R, 0.0)
        P.box("ab_amber", centre + (-normal if normal.dot(out) < 0 else normal) * 0.008, (0.11, 0.42, 0.020), R, 0.0)
    else:
        P.box("ab_gold", centre, (0.07, 0.30, 0.022), R, 0.0)
envelope = fin(P, "envelope_hull", T((0, 0, 3.70)), airframe)

# The rudder: one dragon fin in team glow on gold spars, hinged where it meets the envelope's back.
P = Part()
hinge = V((0, 1.46, 3.68))
roots = [V((0, 1.47, 4.06)), V((0, 1.47, 3.30))]
tips = [V((0, 2.30, 4.36)), V((0, 2.52, 3.90)), V((0, 2.46, 3.46)), V((0, 2.16, 3.10))]
P.cyl("ab_gold", roots[1] - Z * 0.06, roots[0] + Z * 0.06, 0.045, seg=6)
for i, tip in enumerate(tips):
    P.cyl("ab_gold", hinge + Z * (0.30 - i * 0.20), tip, 0.034, 0.014, seg=5)
inner = [hinge + Z * (0.30 - i * 0.20) for i in range(len(tips))]
for i in range(len(tips) - 1):
    mid = tips[i].lerp(tips[i + 1], 0.5).lerp(hinge, 0.14)
    imid = inner[i].lerp(inner[i + 1], 0.5)
    membrane(P, "team_color_glow", inner[i], tips[i], mid, imid)
    membrane(P, "team_color_glow", imid, mid, tips[i + 1], inner[i + 1])
fin(P, "rudder_fin", T(hinge), envelope)

# ================================================================= burner rig: four gold stays, the burner drum
P = Part()
for sx in (-1, 1):
    for sy in (-1, 1):
        P.cyl("ab_gold", (sx * 0.56, sy * 0.60, 0.74), (sx * 0.36, sy * 0.36, 2.10), 0.026, 0.022, seg=5)
        P.cyl("ab_gold_dark", (sx * 0.56, sy * 0.60, 0.74), (sx * 0.17, sy * 0.17, 1.72), 0.018, seg=4)
P.cyl("ab_obsidian", (0, 0, 1.66), (0, 0, 1.90), 0.20, 0.16, seg=8)
P.add(mk_annulus((0, 0, 1.88), 0.12, 0.25, 0.04, seg=8), "ab_gold", True)
P.add(mk_annulus((0, 0, 1.66), 0.16, 0.24, 0.03, seg=8), "ab_gold_dark", True)
burner = fin(P, "burner_rig", T((0, 0, 1.82)), airframe)
P = Part()
P.cyl("ab_flame", (0, 0, 1.92), (0, 0, 2.30), 0.13, 0.03, seg=6)
fin(P, "burner_flame", T((0, 0, 1.92)), burner)

# ================================================================= gondola: an oak marquetry tray on the old skids
P = Part()
for sx in (-1, 1):
    P.box("ab_obsidian", (sx * 0.62, 0.0, 0.055), (0.14, 1.60, 0.11), None, 0.015)
    for sy in (-1, 1):
        P.cyl("ab_gold", (sx * 0.62, sy * 0.80, 0.06), (sx * 0.62, sy * 0.88, 0.18), 0.055, 0.040, seg=6)
P.cyl("ab_obsidian_dark", (0, 0, 0.08), (0, 0, 0.25), 0.82, seg=8)
P.add(mk_annulus((0, 0, 0.235), 0.70, 0.84, 0.03, seg=8), "ab_gold_dark", True)
# The deck: honey oak, with pale and ebony chevrons pointing to the prow.
P.box("ab_oak", (0, 0, 0.30), (1.50, 1.64, 0.10), None, 0.012)
for i in range(5):
    y = -0.60 + i * 0.30
    for sx in (-1, 1):
        P.box("ab_oak_pale" if i % 2 == 0 else "ab_ebony", (sx * 0.30, y + 0.10, 0.352), (0.66, 0.09, 0.012), rot_z(radians(sx * 24)))
P.box("ab_ebony", (0, 0, 0.353), (0.05, 1.56, 0.012))
# Low bulwarks in oak with an ebony cap rail, gold corner posts and a team-colour shield on each side.
for sx in (-1, 1):
    P.box("ab_oak", (sx * 0.72, 0, 0.50), (0.07, 1.58, 0.30), None, 0.008)
    P.box("ab_ebony", (sx * 0.72, 0, 0.665), (0.10, 1.64, 0.04), None, 0.008)
    P.box("ab_gold", (sx * 0.762, 0, 0.50), (0.014, 0.50, 0.20))
    P.box("team_color", (sx * 0.772, 0, 0.50), (0.014, 0.40, 0.14))
for sy in (-1, 1):
    P.box("ab_oak", (0, sy * 0.80, 0.50), (1.44, 0.07, 0.30), None, 0.008)
    P.box("ab_ebony", (0, sy * 0.80, 0.665), (1.50, 0.10, 0.04), None, 0.008)
    P.box("ab_gold", (0, sy * 0.842, 0.50), (0.50, 0.014, 0.20))
    P.box("team_color", (0, sy * 0.852, 0.50), (0.40, 0.014, 0.14))
    for sx in (-1, 1):
        P.box("ab_gold", (sx * 0.72, sy * 0.80, 0.52), (0.13, 0.13, 0.40), None, 0.012)
        P.cyl("ab_gold", (sx * 0.72, sy * 0.80, 0.72), (sx * 0.72, sy * 0.80, 0.84), 0.06, 0.012, seg=6)
# The four outrigger claws, fore, starboard, port and aft: a gold arm, a knuckle and two fingers over the crate.
SLOTS = [("crate_slot_1", V((0, -1, 0))), ("crate_slot_2", V((1, 0, 0))), ("crate_slot_3", V((-1, 0, 0))), ("crate_slot_4", V((0, 1, 0)))]
CRATE_R, CRATE_Z, CRATE = 1.38, 0.50, 0.44
for _name, d in SLOTS:
    side = Z.cross(d)
    a, b, c = d * 0.78 + Z * 0.62, d * 1.04 + Z * 1.10, d * CRATE_R + Z * 1.10
    P.beam("ab_gold", a, b, 0.12, 0.09, 0.012)
    P.beam("ab_gold", b, c + d * 0.10, 0.12, 0.09, 0.012)
    P.cyl("ab_gold_dark", b - side * 0.08, b + side * 0.08, 0.075, seg=8)
    for s in (-1, 1):
        P.beam("ab_gold_dark", c + side * (s * 0.15), c + side * (s * 0.15) - Z * 0.17, 0.05, 0.05)
    P.beam("ab_gold", c - side * 0.19, c + side * 0.19, 0.07, 0.06, 0.008)
# Brackets for the two fans.
for sx in (-1, 1):
    P.beam("ab_gold_dark", (sx * 0.74, 0.80, 0.70), (sx * 0.98, 0.86, 0.92), 0.07, 0.06, 0.008)
gondola = fin(P, "gondola_hull", T((0, 0, 0.56)), airframe)

# The crates: the Knights' ivory reliquary crate in small, hung under each claw.
for name, d in SLOTS:
    P = Part()
    c = d * CRATE_R + Z * (CRATE_Z + CRATE * 0.5)
    P.box("ab_obsidian", c - Z * (CRATE * 0.5 - 0.035), (CRATE, CRATE, 0.07), None, 0.01)
    P.box("ab_ivory", c + Z * 0.02, (CRATE - 0.04, CRATE - 0.04, CRATE - 0.10), None, 0.012)
    P.box("ab_gold", c + Z * (CRATE * 0.5 - 0.025), (CRATE, CRATE, 0.05), None, 0.01)
    P.box("team_color", c + Z * (CRATE * 0.5 + 0.005), (CRATE * 0.56, CRATE * 0.56, 0.02))
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.box("ab_gold", c + V((sx * (CRATE * 0.5 - 0.03), sy * (CRATE * 0.5 - 0.03), 0.0)), (0.07, 0.07, CRATE - 0.02), None, 0.008)
    fin(P, name, T(d * CRATE_R + Z * CRATE_Z), gondola)

# The fans: a gold hub and eight sunburst blades, spinning about Y.
for sx, name in ((-1, "prop_L"), (1, "prop_R")):
    P = Part()
    hub = V((sx * 0.98, 0.91, 0.92))
    P.cyl("ab_gold", hub - Y * 0.05, hub + Y * 0.10, 0.085, 0.03, seg=8)
    for k in range(8):
        a = k * pi / 4
        u = V((cos(a), 0.0, sin(a)))
        P.box("ab_gold" if k % 2 == 0 else "ab_gold_dark", hub + u * 0.19, (0.26, 0.016, 0.085 if k % 2 == 0 else 0.06),
              Matrix.Rotation(-a, 4, "Y") @ Matrix.Rotation(radians(18.0), 4, "X"), 0.004)
    P.add(mk_annulus(hub - Z * 0.0, 0.30, 0.33, 0.03, seg=12), "ab_gold_dark", True)
    fin(P, name, T(hub), gondola)

bpy.context.view_layer.update()
tris = 0
lo, hi = V((9, 9, 9)), V((-9, -9, -9))
dock = 0.0
for o in C.all_objects:
    if o.type == "MESH":
        o.data.calc_loop_triangles()
        tris += len(o.data.loop_triangles)
        for v in o.data.vertices:
            p = o.matrix_world @ v.co
            lo = V((min(lo.x, p.x), min(lo.y, p.y), min(lo.z, p.z)))
            hi = V((max(hi.x, p.x), max(hi.y, p.y), max(hi.z, p.z)))
            if p.z <= 0.45:
                dock = max(dock, (p.x * p.x + p.y * p.y) ** 0.5)
assert lo.z >= -0.02 and hi.z <= 5.75, "Z bounds unexpected: %.3f..%.3f" % (lo.z, hi.z)
assert dock <= 1.26, "The docking ring and skids reach %.3f m: they would foul the Keep's mooring claws" % dock
print("TRIS", tris, "dock_R %.2f" % dock, "BOUNDS", tuple(round(v, 2) for v in lo), tuple(round(v, 2) for v in hi))
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("SAVED", OUT, len(C.all_objects), "objects")
