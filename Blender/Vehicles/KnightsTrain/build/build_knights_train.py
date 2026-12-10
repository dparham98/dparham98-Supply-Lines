"""Builds KnightsTrain.blend from nothing: the Arthurian Knights' Concept C — Starfire Wyvern Express.

  blender --background --python-exit-code 1 --python build_knights_train.py

Everything is rebuilt each run. The car keeps the Astra Streamliner's exact runtime contract
(Blender/Vehicles/Maglev/Astra_Streamliner/validation/audit/accepted_contract.md), so scripts/rails/train_consist.gd
places it unchanged. The nose is to -Y, Z is up, and all sizes are authored metres (the game scales the car by 0.6).
The contract's nodes, all direct children of train_cargo_root with identity rotation, are at:
  cargo_body (0, 0, 2.5); sled_cargo_front (0, -3, 1) and sled_cargo_rear (0, 3, 1); cargo_coupler_F (0, -5.5, 1.67)
  and cargo_coupler_R (0, 5.5, 1.67); cargo_car_indicator (0, 3.55, 3.6).
scripts/rails/knights_train_model.gd animates the extra parts under cargo_body: firebox_glow, firebox_embers and
stack_smoke_1..5. Nothing here is keyed, so there are no clips.

Visual identity — Arthurian Art Deco Dragon-Fantasy Sci-Fi (Concept C: Starfire Wyvern Express):
  - Low-slung predatory dark-obsidian maglev-wyvern fuselage framed by angled pearl-ivory prow armor and sovereign gold trim
  - Sculpted geometric obsidian-and-gold Dragon Head prow with swept crown horns, gold fangs, glowing amber eyes & fiery maw
  - Continuous stepped brushed-gold dorsal spine crest along a bold team_color dorsal saddle roof deck
  - Mid-hull Art Deco sunburst-louvered coal furnace (`firebox_glow` / `firebox_embers`) on both flanks
  - Cantilevered flared luminous Art Deco dragon wings (`team_color_glow`) pinned by brushed-gold spars at the rear
  - Twin angled dorsal exhaust vents (`stack_smoke_1..5`) and a gilded Art Deco tail lantern (`cargo_car_indicator`).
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

OUT = os.path.normpath(os.path.join(HERE, "..", "KnightsTrain.blend"))
bpy.ops.wm.read_factory_settings(use_empty=True)

# ---------------------------------------------------------------------------
# Arthurian Art Deco Dragon-Fantasy Sci-Fi Material Palette (Option B)
# ---------------------------------------------------------------------------
material("kt_obsidian", (0.068, 0.078, 0.105), 0.58, 0.36)
material("kt_obsidian_dark", (0.032, 0.038, 0.052), 0.62, 0.44)
material("kt_ivory", (0.740, 0.710, 0.630), 0.10, 0.48)
material("kt_ivory_trim", (0.640, 0.610, 0.540), 0.14, 0.50)
material("kt_gold", (0.840, 0.640, 0.220), 0.86, 0.24)
material("kt_gold_dark", (0.560, 0.400, 0.140), 0.82, 0.34)
material("kt_interior", (0.020, 0.022, 0.030), 0.15, 0.85)
material("team_color", (0.060, 0.280, 0.780), 0.24, 0.34)
material("team_color_glow", (0.050, 0.300, 0.920), 0.10, 0.16, (0.06, 0.36, 1.00), 1.45)

# Emissives & smoke (calibrated to stay saturated under Filmic Forward+)
material("kt_fire", (0.94, 0.32, 0.03), 0.0, 0.34, (1.00, 0.40, 0.05), 2.8)
material("kt_embers", (0.50, 0.09, 0.02), 0.0, 0.46, (0.94, 0.20, 0.03), 1.7)
material("kt_headlight", (1.00, 0.56, 0.12), 0.05, 0.20, (1.00, 0.52, 0.10), 2.6)
material("kt_tail", (0.90, 0.14, 0.08), 0.10, 0.25, (0.95, 0.16, 0.10), 2.4)
material("kt_smoke", (0.26, 0.27, 0.30), 0.0, 1.0, alpha=0.52)

C = bpy.data.collections.new("knights_train")
bpy.context.scene.collection.children.link(C)
root = empty(C, "train_cargo_root", Matrix.Identity(4), None, 0.5)


def fin(P, name, world, parent=root, sharp=0.22):
    return finish(C, P, name, world, parent, sharp=sharp)


def sym_ring(pts_pos_x):
    """Build a closed counter-clockwise ring in (X, Y, Z) from right-side points (bottom-center to top-center)."""
    ring = [V(p) for p in pts_pos_x]
    for x, y, z in reversed(pts_pos_x):
        if abs(x) > 1e-5:
            ring.append(V((-x, y, z)))
    return ring


def wing_membrane_quad(P, mat, p0, p1, p2, p3, thick=0.044):
    """Builds a crisp double-sided faceted wing membrane plate connecting two radial spars."""
    n = (V(p1) - V(p0)).cross(V(p3) - V(p0))
    if n.length < 1e-5:
        n = V((1.0, 0.0, 0.0))
    else:
        n.normalize()
    pts_top = [V(p) + n * (thick * 0.5) for p in (p0, p1, p2, p3)]
    pts_bot = [V(p) - n * (thick * 0.5) for p in (p0, p1, p2, p3)]
    P.add(mk_loft([pts_bot, pts_top], cap=True), mat, False)


# ================================================================= body (fixed), origin at (0, 0, 2.5)
P = Part()

# --- 1. Low-Slung Armored Chassis & Angled Pearl-Ivory Wedge Prow ---
P.box("kt_obsidian_dark", (0, 0.25, 1.24), (2.78, 9.20, 0.30), None, 0.03)

# Sleek central pointed pearl-ivory prow wedge (Y = -5.42 .. -3.55, Z = 1.00 .. 2.38)
prow_rings = [
    sym_ring([(0.0, -5.42, 1.04), (0.34, -5.24, 1.06), (0.28, -5.12, 1.56), (0.0, -5.20, 1.72)]),
    sym_ring([(0.0, -4.75, 1.04), (0.86, -4.60, 1.08), (0.78, -4.38, 1.88), (0.0, -4.48, 2.10)]),
    sym_ring([(0.0, -3.72, 1.10), (1.16, -3.72, 1.18), (0.98, -3.65, 2.12), (0.0, -3.68, 2.28)]),
]
P.add(mk_loft(prow_rings), "kt_ivory", False)
# Gold center keel ridge + lower prow chin lip
P.cyl("kt_gold", (0.0, -5.40, 1.08), (0.0, -4.45, 2.12), 0.065, 0.055, seg=6)
P.box("kt_gold_dark", (0.0, -5.06, 1.02), (1.30, 0.72, 0.10), None, 0.02)

# Flared dark-obsidian prow headlight fenders (X = ±0.88 .. ±1.48, Y = -4.95 .. -3.35)
for sx in (-1, 1):
    fender_rings = [
        [V((sx * 0.62, -5.00, 1.08)), V((sx * 1.18, -4.82, 1.12)), V((sx * 1.10, -4.66, 1.82)), V((sx * 0.62, -4.70, 1.78))],
        [V((sx * 0.92, -4.15, 1.12)), V((sx * 1.58, -4.02, 1.24)), V((sx * 1.44, -3.90, 2.02)), V((sx * 0.88, -3.95, 2.05))],
        [V((sx * 1.06, -3.30, 1.18)), V((sx * 1.62, -3.30, 1.32)), V((sx * 1.54, -3.30, 2.16)), V((sx * 1.02, -3.30, 2.18))],
    ]
    P.add(mk_loft(fender_rings), "kt_obsidian", False)
    # Recessed glowing warm-amber headlight lens & gold housing bezel
    P.box("kt_obsidian_dark", (sx * 0.94, -4.78, 1.44), (0.34, 0.14, 0.30), rot_z(radians(-sx * 24)), 0.01)
    P.box("kt_gold", (sx * 0.94, -4.77, 1.44), (0.36, 0.08, 0.32), rot_z(radians(-sx * 24)), 0.01)
    P.box("kt_headlight", (sx * 0.95, -4.80, 1.44), (0.24, 0.10, 0.22), rot_z(radians(-sx * 24)), 0.01)
    # Gold side spear rail sweeping along fender cheek
    P.cyl("kt_gold", (sx * 1.16, -4.76, 1.16), (sx * 1.60, -3.28, 1.38), 0.045, 0.055, seg=6)

# Sloped Pearl-Ivory Wyvern Shoulder Cheek Plates framing the Dragon Head (Y = -4.18 .. -2.38, Z = 2.04 .. 3.44)
for sx in (-1, 1):
    cheek_rings = [
        [V((sx * 0.56, -4.22, 2.08)), V((sx * 1.28, -4.02, 2.02)), V((sx * 1.18, -3.75, 2.74)), V((sx * 0.46, -3.78, 2.94))],
        [V((sx * 0.96, -3.25, 2.14)), V((sx * 1.58, -3.18, 2.10)), V((sx * 1.44, -2.96, 3.06)), V((sx * 0.72, -3.02, 3.32))],
        [V((sx * 1.10, -2.38, 2.18)), V((sx * 1.66, -2.38, 2.18)), V((sx * 1.50, -2.38, 3.24)), V((sx * 0.86, -2.38, 3.48))],
    ]
    P.add(mk_loft(cheek_rings), "kt_ivory", False)
    # Crisp Art Deco obsidian speed-flute strip & gold bevel rails across the ivory shoulder cheeks
    P.cyl("kt_gold", (sx * 1.28, -4.02, 2.04), (sx * 1.66, -2.38, 2.20), 0.052, seg=6)
    P.cyl("kt_obsidian", (sx * 1.24, -3.90, 2.40), (sx * 1.59, -2.38, 2.66), 0.048, seg=6)
    P.cyl("kt_gold_dark", (sx * 1.23, -3.89, 2.50), (sx * 1.57, -2.38, 2.76), 0.026, seg=6)
    P.cyl("kt_gold", (sx * 0.48, -3.78, 2.96), (sx * 0.88, -2.38, 3.50), 0.058, seg=6)

# --- 2. Main Dark-Obsidian Wyvern Fuselage & Carved Sunburst Furnace Waist (Y = -2.42 .. +5.20) ---
# Forward fuselage bay (Y = -2.42 .. -1.24)
hull_fwd = [
    sym_ring([(1.28, -2.42, 1.30), (1.64, -2.42, 1.68), (1.66, -2.42, 2.96), (1.44, -2.42, 3.36), (0.94, -2.42, 3.58)]),
    sym_ring([(1.30, -1.24, 1.30), (1.65, -1.24, 1.68), (1.67, -1.24, 2.96), (1.45, -1.24, 3.36), (0.95, -1.24, 3.58)]),
]
P.add(mk_loft(hull_fwd), "kt_obsidian", False)
# Carved mid-hull furnace waist core (recessed X ±1.10 behind sunburst coal chambers, plus full-width upper roof & lower skirt)
P.box("kt_obsidian_dark", (0.0, 0.0, 2.26), (2.20, 2.52, 1.28), None, 0.02)
hull_mid_top = [
    sym_ring([(1.26, -1.26, 2.86), (1.67, -1.26, 2.96), (1.45, -1.26, 3.36), (0.95, -1.26, 3.58)]),
    sym_ring([(1.26,  1.26, 2.86), (1.68,  1.26, 2.96), (1.46,  1.26, 3.36), (0.96,  1.26, 3.58)]),
]
P.add(mk_loft(hull_mid_top), "kt_obsidian", False)
P.box("kt_obsidian", (0.0, 0.0, 1.48), (3.24, 2.52, 0.42), None, 0.02)
# Rear fuselage bay (Y = +1.24 .. +5.20)
hull_aft = [
    sym_ring([(1.32, 1.24, 1.30), (1.66, 1.24, 1.68), (1.68, 1.24, 2.96), (1.46, 1.24, 3.36), (0.96, 1.24, 3.58)]),
    sym_ring([(1.26, 4.45, 1.32), (1.58, 4.45, 1.68), (1.60, 4.45, 2.94), (1.38, 4.45, 3.32), (0.92, 4.45, 3.54)]),
    sym_ring([(1.12, 5.20, 1.34), (1.46, 5.20, 1.68), (1.48, 5.20, 2.88), (1.28, 5.20, 3.26), (0.86, 5.20, 3.48)]),
]
P.add(mk_loft(hull_aft), "kt_obsidian", False)

# Royal Team-Color Dorsal Roof Saddle Deck (Y = -2.20 .. +1.68) + Gold Borders
saddle_rings = [
    sym_ring([(0.84, -2.20, 3.48), (1.38, -2.20, 3.32), (0.92, -2.20, 3.60)]),
    sym_ring([(0.86,  1.68, 3.48), (1.40,  1.68, 3.32), (0.94,  1.68, 3.60)]),
]
P.add(mk_loft(saddle_rings), "team_color", False)
# Secondary Team-Color Rear Collar Band framing the gilded tail lantern (Y = +2.88 .. +4.18)
collar_rings = [
    sym_ring([(0.88, 2.88, 3.46), (1.44, 2.88, 3.30), (0.94, 2.88, 3.58)]),
    sym_ring([(0.86, 4.18, 3.44), (1.38, 4.18, 3.28), (0.90, 4.18, 3.56)]),
]
P.add(mk_loft(collar_rings), "team_color", False)

# Gold dorsal shoulder rails & beltline Art Deco speed-trim
for sx in (-1, 1):
    P.box("kt_gold", (sx * 1.44, 0.35, 3.36), (0.09, 5.45, 0.08), None, 0.01)
    P.box("kt_gold", (sx * 1.66, 1.40, 2.98), (0.06, 6.20, 0.07), None, 0.01)
    P.box("kt_gold_dark", (sx * 1.65, 1.35, 1.66), (0.07, 6.45, 0.08), None, 0.01)
    # Recessed dark intake grille slats forward of furnace & rear cooling louvers aft of furnace
    P.box("kt_obsidian_dark", (sx * 1.66, -1.85, 2.38), (0.05, 0.72, 0.56), None, 0.01)
    P.box("kt_obsidian_dark", (sx * 1.64,  2.42, 2.68), (0.05, 0.72, 0.42), None, 0.01)
    for k in range(5):
        P.box("kt_gold", (sx * 1.685, -2.10 + k * 0.125, 2.38), (0.03, 0.04, 0.48))
        P.box("kt_gold", (sx * 1.665,  2.16 + k * 0.130, 2.68), (0.03, 0.04, 0.34))

# --- 3. Sculpted Geometric Obsidian-and-Gold Wyvern Dragon Head Prow (Y = -5.26 .. -3.20, Z = 2.02 .. 3.68) ---
# Sculpted armored dragon cranium & sloped snout bridge
snout_rings = [
    sym_ring([(0.16, -5.26, 2.48), (0.28, -5.18, 2.58), (0.22, -5.06, 2.86)]),
    sym_ring([(0.34, -4.62, 2.68), (0.50, -4.55, 2.82), (0.36, -4.42, 3.16)]),
    sym_ring([(0.44, -3.96, 2.82), (0.64, -3.92, 3.04), (0.48, -3.82, 3.44)]),
    sym_ring([(0.52, -3.26, 2.84), (0.72, -3.26, 3.12), (0.56, -3.24, 3.58)]),
]
P.add(mk_loft(snout_rings), "kt_obsidian", False)

# Dragon lower roaring jaw (dropped forward & down)
jaw_rings = [
    sym_ring([(0.12, -5.12, 2.02), (0.24, -5.02, 2.08), (0.18, -4.96, 2.22)]),
    sym_ring([(0.26, -4.46, 2.16), (0.44, -4.38, 2.26), (0.32, -4.32, 2.44)]),
    sym_ring([(0.40, -3.65, 2.24), (0.56, -3.62, 2.38), (0.42, -3.60, 2.60)]),
]
P.add(mk_loft(jaw_rings), "kt_obsidian", False)
# Dark recessed throat cavity inside open jaw
P.box("kt_interior", (0.0, -4.45, 2.48), (0.44, 0.85, 0.40), rot_x(radians(-10)))

# Gold snout crest, nasal tip guard, fierce brow ridges, upper/lower gold fangs & fiery eyes
P.box("kt_gold", (0.0, -5.22, 2.68), (0.22, 0.24, 0.18), rot_x(radians(-22)), 0.02)
P.cyl("kt_gold", (0.0, -5.18, 2.80), (0.0, -3.45, 3.58), 0.055, 0.085, seg=6)
P.box("kt_gold", (0.0, -5.06, 2.06), (0.28, 0.22, 0.14), rot_x(radians(12)), 0.01)

for sx in (-1, 1):
    # Flared gold brow crest + glowing amber wyvern eye
    P.box("kt_gold", (sx * 0.44, -4.34, 3.10), (0.10, 0.56, 0.09), rot_y(radians(sx * 24)), 0.01)
    P.box("kt_headlight", (sx * 0.46, -4.36, 2.94), (0.12, 0.34, 0.12), rot_z(radians(-sx * 16)), 0.01)
    # 3 upper & 2 lower gold fangs lining the open jaw
    for k, fy in enumerate((-5.00, -4.76, -4.52)):
        fz = 2.52 + k * 0.05
        P.cyl("kt_gold", (sx * (0.18 + k * 0.05), fy, fz), (sx * (0.16 + k * 0.05), fy - 0.02, fz - 0.16), 0.042, 0.008, seg=5)
    for k, fy in enumerate((-4.90, -4.64)):
        fz = 2.16 + k * 0.05
        P.cyl("kt_gold", (sx * (0.16 + k * 0.05), fy, fz), (sx * (0.15 + k * 0.05), fy + 0.01, fz + 0.14), 0.036, 0.008, seg=5)

    # Tall sculpted Art Deco faceted gold crown horns & secondary swept cheek blades
    def add_blade_horn(p0, p1, w0, h0, w1=0.014, h1=0.018):
        p0v, p1v = V(p0), V(p1)
        fwd = (p1v - p0v).normalized()
        rt = fwd.cross(Z)
        rt = X if rt.length < 1e-4 else rt.normalized()
        up = rt.cross(fwd).normalized()
        r0 = [p0v - rt * w0, p0v + up * h0, p0v + rt * w0, p0v - up * h0]
        r1 = [p1v - rt * w1, p1v + up * h1, p1v + rt * w1, p1v - up * h1]
        P.add(mk_loft([r0, r1], cap=True), "kt_gold", False)

    add_blade_horn((sx * 0.28, -4.14, 3.34), (sx * 0.48, -3.14, 4.14), 0.11, 0.13)
    add_blade_horn((sx * 0.48, -4.02, 3.04), (sx * 0.88, -3.28, 3.60), 0.085, 0.10)
    add_blade_horn((sx * 0.54, -4.00, 2.74), (sx * 0.90, -3.44, 3.12), 0.065, 0.08)

# --- 4. Continuous Stepped Gold Dorsal Spine Crest (Y = -3.45 .. +2.85) ---
for k in range(10):
    sy = -3.30 + k * 0.68
    sz = 3.60 if sy < -2.30 else 3.64
    h = 0.44 if 1 <= k <= 6 else 0.34
    P.box("kt_gold", (0.0, sy, sz + h * 0.36), (0.16, 0.42, h), rot_x(radians(28)), 0.02)
    P.box("kt_gold_dark", (0.0, sy, sz + 0.04), (0.24, 0.48, 0.10), None, 0.01)

# --- 5. Mid-Hull Art Deco Sunburst-Louvered Coal Furnace (Y = -1.38 .. +1.38, X = ±1.68) ---
for sx in (-1, 1):
    # Open chamfered gold-trimmed furnace portal over recessed inner fire chamber (X ±1.20 .. ±1.76)
    P.box("kt_gold", (sx * 1.66, 0.0, 2.86), (0.24, 2.58, 0.10), None, 0.02)
    P.box("kt_gold", (sx * 1.66, 0.0, 1.68), (0.24, 2.58, 0.10), None, 0.02)
    P.box("kt_gold", (sx * 1.66, -1.24, 2.26), (0.24, 0.14, 1.18), None, 0.02)
    P.box("kt_gold", (sx * 1.66,  1.24, 2.26), (0.24, 0.14, 1.18), None, 0.02)
    P.box("kt_obsidian_dark", (sx * 1.64, -1.16, 2.26), (0.18, 0.10, 1.08), None, 0.01)
    P.box("kt_obsidian_dark", (sx * 1.64,  1.16, 2.26), (0.18, 0.10, 1.08), None, 0.01)
    # Recessed dark hearth backplate deep inside the chamber (never blocks firebox_glow/embers!)
    P.box("kt_interior", (sx * 1.12, 0.0, 2.26), (0.04, 2.34, 1.08))
    # Lower gold semicircular hearth hub
    P.cyl("kt_gold", (sx * 1.64, 0.0, 1.72), (sx * 1.78, 0.0, 1.72), 0.36, seg=14)
    P.cyl("kt_obsidian_dark", (sx * 1.65, 0.0, 1.72), (sx * 1.79, 0.0, 1.72), 0.24, seg=12)
    # 9 radiating Art Deco sunburst brushed-gold spokes framing the glowing coal fire!
    for k in range(9):
        ang = radians(-72.0 + k * 18.0)
        dy = sin(ang)
        dz = cos(ang)
        p_in = (sx * 1.73, dy * 0.28, 1.74 + dz * 0.28)
        len_s = min(1.10 / max(abs(dy), 0.25), 1.02 / max(dz, 0.20))
        p_out = (sx * 1.73, dy * len_s, 1.74 + dz * len_s)
        P.cyl("kt_gold", p_in, p_out, 0.036, 0.044, seg=6)
    # Lower horizontal gold vent bars beneath furnace
    for vy in (-0.82, -0.52, 0.52, 0.82):
        P.box("kt_gold_dark", (sx * 1.62, vy, 1.48), (0.12, 0.14, 0.22), None, 0.01)

# --- 6. Twin Swept-Back Art Deco Cowled Dorsal Exhaust Vents (X = ±0.64, Y = +1.72 .. +2.72) ---
for sx in (-1, 1):
    ex_rings = [
        [V((sx * 0.40, 1.68, 3.52)), V((sx * 0.88, 1.68, 3.52)), V((sx * 0.88, 2.48, 3.52)), V((sx * 0.40, 2.48, 3.52))],
        [V((sx * 0.43, 1.94, 4.18)), V((sx * 0.85, 1.94, 4.18)), V((sx * 0.85, 2.66, 4.18)), V((sx * 0.43, 2.66, 4.18))],
    ]
    P.add(mk_loft(ex_rings), "kt_obsidian", False)
    P.box("kt_gold", (sx * 0.64, 2.30, 4.19), (0.48, 0.78, 0.07), None, 0.015)
    P.box("kt_interior", (sx * 0.64, 2.30, 4.22), (0.32, 0.58, 0.05))
    for rx in (-0.08, 0.08):
        P.box("kt_gold_dark", (sx * 0.64 + rx, 2.30, 4.23), (0.04, 0.58, 0.04))

# --- 7. Cantilevered Flared Luminous Art Deco Dragon Wings (`team_color_glow`) ---
for sx in (-1, 1):
    # Cylindrical armored shoulder trunnion pylon + vivid team_color end cap
    P.cyl("kt_obsidian", (sx * 1.48, 1.72, 2.74), (sx * 1.92, 1.72, 2.86), 0.26, 0.22, seg=12)
    P.cyl("kt_gold", (sx * 1.62, 1.72, 2.78), (sx * 1.84, 1.72, 2.84), 0.28, seg=12)
    P.cyl("team_color", (sx * 1.90, 1.72, 2.85), (sx * 1.98, 1.72, 2.87), 0.18, seg=12)

    # Wing spar tips flaring upward, outward, and aft (well clear of trackbed: Z >= 2.38)
    root_pt = V((sx * 1.78, 1.76, 2.82))
    tips = [
        V((sx * 2.52, 5.22, 4.56)),  # upper primary talon spar tip
        V((sx * 2.46, 4.96, 3.92)),  # 2nd pinion rib tip
        V((sx * 2.36, 4.62, 3.32)),  # 3rd pinion rib tip
        V((sx * 2.20, 4.16, 2.76)),  # 4th lower pinion rib tip
        V((sx * 1.92, 3.55, 2.46)),  # trailing inner edge anchor
    ]
    mid_inner = [root_pt.lerp(tip, 0.22) for tip in tips]

    # Heavy chamfered gold leading wing spar + hooked talon tip
    P.cyl("kt_gold", root_pt, tips[0], 0.088, 0.042, seg=8)
    P.cyl("kt_gold", tips[0], tips[0] + V((sx * 0.08, 0.24, 0.16)), 0.042, 0.012, seg=6)
    P.cyl("kt_obsidian", root_pt.lerp(tips[0], 0.15), root_pt.lerp(tips[0], 0.72), 0.098, 0.068, seg=6)

    # Stepped gold pinion ribs + luminous faceted `team_color_glow` membranes!
    for i, tip in enumerate(tips[1:], start=1):
        P.cyl("kt_gold", root_pt, tip, 0.056 - i * 0.004, 0.022, seg=6)
    for i in range(len(tips) - 1):
        wing_membrane_quad(P, "team_color_glow", mid_inner[i], tips[i], tips[i + 1], mid_inner[i + 1], thick=0.046)
    # Inner wing root membrane panel
    wing_membrane_quad(P, "team_color_glow", root_pt, mid_inner[0], mid_inner[-1], root_pt + V((0.0, 0.42, -0.14)), thick=0.040)

# --- 8. Rear Armored Bulkhead & Brake Lamps ---
P.box("kt_obsidian_dark", (0.0, 5.20, 2.28), (1.72, 0.20, 1.66), None, 0.04)
P.box("kt_gold_dark", (0.0, 5.22, 3.08), (1.84, 0.22, 0.10), None, 0.02)
for sx in (-1, 1):
    P.box("kt_tail", (sx * 1.10, 5.22, 1.98), (0.30, 0.08, 0.12), None, 0.01)
    P.cyl("kt_gold_dark", (sx * 0.92, 5.22, 1.62), (sx * 0.92, 5.38, 1.62), 0.13, 0.15, seg=10)

body = fin(P, "cargo_body", T((0, 0, 2.5)), sharp=0.22)

# --- Animated Coal-Firebox Parts (parented to cargo_body for knights_train_model.gd) ---
# Origin at (0, 0, 2.24): at max 1.20x roar scale, outer face stays at X ±1.692 (behind ±1.73 sunburst spokes!)
P = Part()
for sx in (-1, 1):
    P.box("kt_fire", (sx * 1.32, 0.0, 2.24), (0.18, 1.84, 0.78))
# Dragon throat flame glow tucked cleanly inside the roaring jaw behind the fangs (max 1.20x reach Y = -4.74)
P.box("kt_fire", (0.0, -3.95, 2.38), (0.24, 0.36, 0.16), rot_x(radians(-10)))
fin(P, "firebox_glow", T((0.0, 0.0, 2.24)), body)

P = Part()
for sx in (-1, 1):
    P.box("kt_embers", (sx * 1.48, 0.0, 1.94), (0.16, 2.04, 0.42))
P.box("kt_embers", (0.0, -4.45, 2.26), (0.26, 0.46, 0.14), rot_x(radians(-12)))
fin(P, "firebox_embers", T((0.0, -0.20, 1.96)), body)

# Smoke puffs billowing alternately from the twin dorsal exhaust vents
for k in range(5):
    P = Part()
    sx_s = -0.64 if k % 2 == 0 else 0.64
    c = V((sx_s, 2.30, 4.30))
    P.add(mk_ico(c, 0.30, (1.0, 1.0, 0.82), None, 2), "kt_smoke")
    fin(P, "stack_smoke_%d" % (k + 1), T(c), body, sharp=0.87)

# ================================================================= shrouded Art Deco bogie sleds
for name, y in (("sled_cargo_front", -3.0), ("sled_cargo_rear", 3.0)):
    P = Part()
    P.box("kt_obsidian_dark", (0, y, 1.16), (2.10, 1.35, 0.24), None, 0.03)
    for sx in (-1, 1):
        P.box("kt_obsidian", (sx * 1.18, y, 0.90), (0.34, 2.65, 0.38), None, 0.04)
        P.box("kt_gold", (sx * 1.32, y, 1.02), (0.08, 2.32, 0.09), None, 0.02)
        P.box("kt_obsidian_dark", (sx * 1.32, y, 0.86), (0.10, 2.15, 0.16), None, 0.02)
        for wy in (-0.82, 0.82):
            P.cyl("kt_obsidian_dark", (sx * 1.02, y + wy, 0.84), (sx * 1.34, y + wy, 0.84), 0.34, seg=14)
            P.cyl("kt_gold_dark", (sx * 1.30, y + wy, 0.84), (sx * 1.38, y + wy, 0.84), 0.16, seg=12)
            P.cyl("kt_gold", (sx * 1.36, y + wy, 0.84), (sx * 1.40, y + wy, 0.84), 0.08, seg=10)
        P.cyl("kt_gold", (sx * 1.24, y, 0.88), (sx * 1.24, y, 1.14), 0.08, seg=8)
        for k in (-1, 0, 1):
            P.box("kt_gold_dark", (sx * 1.00, y + k * 0.78, 0.69), (0.36, 0.48, 0.05), None, 0.01)
    P.cyl("kt_gold_dark", (0, y, 1.04), (0, y, 1.36), 0.18, seg=12)
    fin(P, name, T((0, y, 1.0)), sharp=0.35)

# ================================================================= couplers & gilded Art Deco tail lantern
for name, y in (("cargo_coupler_F", -5.5), ("cargo_coupler_R", 5.5)):
    P = Part()
    s = -1 if y < 0 else 1
    P.box("kt_obsidian", (0, y - s * 0.14, 1.67), (0.34, 0.34, 0.22), None, 0.02)
    P.add(mk_annulus(V((0, y, 1.67)), 0.08, 0.16, 0.08, seg=12), "kt_gold", True)
    fin(P, name, T((0, y, 1.67)))

# Gilded Art Deco Tail Lantern (`cargo_car_indicator` at (0, 3.55, 3.60), rises +0.32 m when loaded!)
P = Part()
L = V((0, 3.55, 3.60))
P.box("kt_obsidian", L + Z * 0.14, (0.62, 0.62, 0.26), None, 0.03)
P.box("kt_gold", L + Z * 0.28, (0.68, 0.68, 0.07), None, 0.02)
P.cyl("kt_headlight", L + Z * 0.31, L + Z * 0.72, 0.24, 0.24, seg=6)
P.cyl("kt_gold", L + Z * 0.30, L + Z * 0.74, 0.28, 0.28, seg=6)
for k in range(6):
    ang = k * (pi / 3.0)
    P.cyl("kt_gold", L + V((cos(ang) * 0.27, sin(ang) * 0.27, 0.29)), L + V((cos(ang) * 0.27, sin(ang) * 0.27, 0.75)), 0.032, seg=6)
P.cyl("team_color", L + Z * 0.74, L + Z * 0.88, 0.32, 0.14, seg=6)
P.cyl("kt_gold", L + Z * 0.88, L + Z * 0.98, 0.08, 0.015, seg=6)
fin(P, "cargo_car_indicator", T(L))

bpy.context.view_layer.update()
tris = 0
for o in C.all_objects:
    if o.type == "MESH":
        o.data.calc_loop_triangles()
        tris += len(o.data.loop_triangles)
print("TRIS", tris)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("SAVED", OUT, len(C.all_objects), "objects")
