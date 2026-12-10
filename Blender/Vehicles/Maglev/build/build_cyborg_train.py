"""Builds MaglevTrain.blend from nothing: the Cyborgs' transferred armored bullet streamliner.

  blender --background --python-exit-code 1 --python build_cyborg_train.py

Everything is rebuilt each run. The car keeps the Astra Streamliner's exact runtime contract
(Blender/Vehicles/Maglev/Astra_Streamliner/validation/audit/accepted_contract.md), so scripts/rails/train_consist.gd
places it unchanged. The nose is to -Y, Z is up, and all sizes are authored metres (the game scales the car by 0.6).
The contract's nodes, all direct children of train_cargo_root with identity rotation, are at:
  cargo_body (0, 0, 2.5); sled_cargo_front (0, -3, 1) and sled_cargo_rear (0, 3, 1); cargo_coupler_F (0, -5.5, 1.67)
  and cargo_coupler_R (0, 5.5, 1.67); cargo_car_indicator (0, 3.55, 3.6). Nothing here is keyed, so no clips.

Visual identity — Cyborg Brutalist Dieselpunk-Cybernetics (transferred from the former Knights bullet streamliner):
  - Dark olive-charcoal & weathered gunmetal faceted aerodynamic bullet hull with bolted rust-brown patch plates
  - Raked panoramic armored dark-glass cockpit with glowing crimson cybernetic visor & twin crimson sensor headlights
  - Safety-yellow and black hazard stripes on the lower plow chin and boarding bay sill
  - Exposed copper heat-exchanger cooling louvers & high-voltage ceramic insulators on the rear power shoulders
  - Embossed jet-black Cyborg Wolf-Fang emblems on the side & roof team_color plates
  - Shrouded heavy bogie sleds with under-rail maglev induction shoes and retracted/raised amber load pylon.
"""
import bmesh
import bpy
import importlib
import os
import sys
from math import radians
from mathutils import Matrix, Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.environ.get("SL_BUILDING_KIT") or os.path.normpath(
    os.path.join(HERE, "..", "..", "..", "Buildings", "Foundry", "build")
)
DRONE = os.environ.get("SL_DRONE_BLEND") or os.path.normpath(
    os.path.join(HERE, "..", "..", "Drone", "Drone.blend")
)
sys.path.insert(0, KIT)
import building_kit

importlib.reload(building_kit)
from building_kit import *  # noqa: F401,F403

OUT = os.path.normpath(os.path.join(HERE, "..", "MaglevTrain.blend"))
bpy.ops.wm.read_factory_settings(use_empty=True)
FANG = load_fang(DRONE)

# ---------------------------------------------------------------------------
# Cyborg Brutalist Dieselpunk Palette (matches Barracks, Tank Factory, Foundry)
# ---------------------------------------------------------------------------
material("cyb_armour", (0.095, 0.088, 0.064), 0.36, 0.72)
material("cyb_plate2", (0.128, 0.116, 0.084), 0.36, 0.68)
material("cyb_gunmetal", (0.110, 0.106, 0.100), 0.54, 0.46)
material("cyb_iron_dark", (0.048, 0.050, 0.054), 0.62, 0.48)
material("cyb_steel", (0.260, 0.250, 0.240), 0.66, 0.38)
material("cyb_rust", (0.155, 0.062, 0.025), 0.24, 0.80)
material("cyb_copper", (0.520, 0.220, 0.085), 0.78, 0.32)
material("cyb_ceramic", (0.740, 0.720, 0.660), 0.04, 0.28)
material("cyb_black", (0.022, 0.022, 0.024), 0.12, 0.66)
material("cyb_hazard", (0.740, 0.490, 0.030), 0.06, 0.54)
material("cyb_glass", (0.025, 0.035, 0.045), 0.35, 0.12)
material("cyb_interior", (0.020, 0.020, 0.022), 0.18, 0.82)
material("team_color", (0.260, 0.032, 0.022), 0.18, 0.50)

# Emissives (saturated to avoid Filmic blowout)
material("cyb_redglow", (0.38, 0.02, 0.01), 0.0, 0.18, (1.00, 0.06, 0.02), 2.6)
material("cyb_amber", (0.72, 0.34, 0.04), 0.05, 0.22, (1.00, 0.48, 0.06), 2.2)
material("cyb_tail", (0.85, 0.08, 0.04), 0.10, 0.25, (0.95, 0.12, 0.05), 2.4)
material("cyb_maglev", (0.14, 0.68, 0.92), 0.0, 0.20, (0.18, 0.76, 1.00), 2.4)

C = bpy.data.collections.new("maglev_train")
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


def mount_fang(name, centre, normal, tip_dir, height, parent):
    """Places, solidifies, and black-paints a crisp Cyborg Wolf-Fang emblem over a team_color shield."""
    nrm = V(normal).normalized()
    ob = fang(C, FANG, name, centre, nrm, tip_dir, height, parent)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    for f in bm.faces:
        if f.normal.dot(nrm) < 0.0:
            f.normal_flip()
    ret = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
    ext_verts = [g for g in ret["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=ext_verts, vec=nrm * 0.020)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()
    for i_m, mat_f in enumerate(ob.data.materials):
        if mat_f is not None and mat_f.name == "team_color":
            ob.data.materials[i_m] = MATS["cyb_black"]
    return ob


# ================================================================= body (fixed), origin at (0, 0, 2.5)
P = Part()

# --- 1. Heavy Gunmetal Lower Chassis, Hazard Plow & Armored Skirts ---
P.box("cyb_gunmetal", (0, 0.05, 1.28), (2.96, 9.70, 0.34), None, 0.03)
plow_rings = [
    sym_ring([(0.54, -5.36, 0.94), (1.06, -5.18, 0.96), (1.28, -4.85, 1.18), (0.94, -5.20, 1.48), (0.48, -5.32, 1.48)]),
    sym_ring([(0.68, -4.55, 0.96), (1.42, -4.45, 0.98), (1.58, -4.35, 1.24), (1.56, -4.35, 1.54), (0.68, -4.55, 1.54)]),
]
P.add(mk_loft(plow_rings), "cyb_gunmetal", False)
# Dark armored lower chin lip + crisp hazard chevron bumper blocks & recessed vents
P.box("cyb_iron_dark", (0, -5.16, 0.94), (2.06, 0.46, 0.12), None, 0.02)
for k in range(7):
    hx = -0.78 + k * 0.26
    hy = -5.32 + abs(hx) * 0.14
    P.box("cyb_hazard" if k % 2 == 0 else "cyb_black", (hx, hy, 1.00), (0.24, 0.12, 0.10), None, 0.01)
for sx in (-1, 1):
    P.box("cyb_iron_dark", (sx * 0.44, -5.26, 1.24), (0.14, 0.06, 0.30), rot_z(radians(-sx * 14)))
    P.box("cyb_iron_dark", (sx * 0.86, -5.10, 1.24), (0.14, 0.06, 0.30), rot_z(radians(-sx * 28)))

# Side lower armored skirt panels, rust patch armor & beltline trim
for sx in (-1, 1):
    P.box("cyb_gunmetal", (sx * 1.56, 0.0, 1.34), (0.20, 3.25, 0.36), None, 0.02)
    P.box("cyb_plate2", (sx * 1.62, 0.0, 1.44), (0.10, 3.20, 0.14), None, 0.01)
    P.box("cyb_rust", (sx * 1.63, -0.82, 1.36), (0.09, 0.92, 0.22), None, 0.01)
    P.box("cyb_gunmetal", (sx * 1.56, 4.78, 1.34), (0.20, 0.88, 0.36), None, 0.02)
    P.box("cyb_iron_dark", (sx * 1.65, 0.95, 1.54), (0.08, 8.65, 0.12), None, 0.01)

# --- 2. Unified Full-Length Faceted Dark-Olive Armored Bullet Streamliner Hull (Y = -5.42 .. +5.22) ---
hull_rings = [
    sym_ring([(0.56, -5.40, 1.50), (1.04, -5.22, 1.76), (1.06, -5.16, 2.26), (0.76, -4.82, 2.74), (0.46, -4.64, 2.90)]),
    sym_ring([(1.18, -4.78, 1.50), (1.52, -4.62, 1.84), (1.56, -4.50, 2.52), (1.18, -4.18, 3.06), (0.84, -4.02, 3.26)]),
    sym_ring([(1.56, -3.55, 1.50), (1.68, -3.50, 1.88), (1.68, -3.45, 2.74), (1.56, -3.28, 3.38), (1.16, -3.18, 3.64)]),
    sym_ring([(1.58, -2.20, 1.50), (1.68, -2.20, 1.88), (1.68, -2.20, 3.28), (1.56, -2.20, 3.44), (1.18, -2.20, 3.64)]),
    sym_ring([(1.58,  5.20, 1.50), (1.68,  5.20, 1.88), (1.68,  5.20, 3.28), (1.56,  5.20, 3.44), (1.18,  5.20, 3.64)]),
]
P.add(mk_loft(hull_rings), "cyb_armour", False)

# --- 3. Continuous Team-Color Faceted Dorsal Roof Cowling (Y = -4.55 .. +5.20) ---
roof_rings = [
    sym_ring([(0.44, -4.52, 2.88), (0.64, -4.38, 3.02), (0.34, -4.26, 3.16)]),
    sym_ring([(0.82, -3.96, 3.24), (1.02, -3.86, 3.42), (0.64, -3.76, 3.62)]),
    sym_ring([(1.16, -3.10, 3.60), (1.28, -3.05, 3.74), (0.86, -2.98, 4.02)]),
    sym_ring([(1.20, -1.80, 3.60), (1.30, -1.80, 3.76), (0.88, -1.80, 4.04)]),
    sym_ring([(1.20,  5.18, 3.60), (1.30,  5.18, 3.76), (0.88,  5.18, 4.04)]),
]
P.add(mk_loft(roof_rings), "team_color", False)

# Crisp gunmetal & steel dorsal seam rails + dorsal Wolf-Fang crest mount pad
for sx in (-1, 1):
    P.box("cyb_steel", (sx * 1.24, 1.15, 3.63), (0.08, 8.15, 0.08), None, 0.01)
P.box("cyb_gunmetal", (0.0, -0.82, 4.02), (1.26, 1.20, 0.09), None, 0.02)
P.box("team_color", (0.0, -0.82, 4.06), (1.10, 1.04, 0.04), None, 0.01)

# --- 4. Raked Panoramic Armored Cockpit & Glowing Crimson Cybernetic Sensor Optics ---
wind_rings = [
    sym_ring([(0.56, -5.06, 2.52), (1.06, -4.82, 2.56), (1.46, -4.22, 2.66), (1.64, -3.48, 2.74)]),
    sym_ring([(0.44, -4.54, 3.04), (0.86, -4.34, 3.10), (1.24, -3.82, 3.24), (1.48, -3.32, 3.34)]),
]
P.add(mk_loft(wind_rings), "cyb_glass", False)
wind_sill_lo = [
    sym_ring([(0.58, -5.09, 2.46), (1.09, -4.84, 2.50), (1.49, -4.23, 2.60), (1.66, -3.48, 2.68)]),
    sym_ring([(0.56, -5.05, 2.56), (1.06, -4.81, 2.60), (1.46, -4.21, 2.70), (1.64, -3.48, 2.78)]),
]
P.add(mk_loft(wind_sill_lo), "cyb_iron_dark", False)
for sx in (-1, 1):
    P.cyl("cyb_gunmetal", (sx * 0.62, -5.04, 2.54), (sx * 0.50, -4.52, 3.06), 0.055, seg=6)
    P.cyl("cyb_gunmetal", (sx * 1.12, -4.78, 2.58), (sx * 0.92, -4.30, 3.12), 0.055, seg=6)
# Glowing crimson central cockpit sensor/visor bar directly under the brow
P.box("cyb_redglow", (0, -4.56, 3.00), (0.64, 0.14, 0.10), rot_x(radians(-38)), 0.01)

# Recessed dark front light-bar groove & twin glowing crimson LED cybernetic headlights
nose_band = [
    sym_ring([(0.54, -5.42, 1.66), (1.10, -5.22, 1.72), (1.48, -4.72, 1.80)]),
    sym_ring([(0.56, -5.36, 1.88), (1.14, -5.16, 1.94), (1.52, -4.66, 2.02)]),
]
P.add(mk_loft(nose_band), "cyb_iron_dark", False)
for sx in (-1, 1):
    P.box("cyb_redglow", (sx * 0.72, -5.32, 1.80), (0.44, 0.14, 0.12), rot_z(radians(-sx * 20)), 0.02)
    P.box("cyb_redglow", (sx * 1.24, -5.02, 1.86), (0.24, 0.12, 0.10), rot_z(radians(-sx * 48)), 0.01)
nose_seam = [
    sym_ring([(0.58, -5.30, 2.18), (1.14, -5.10, 2.22), (1.56, -4.54, 2.28)]),
    sym_ring([(0.58, -5.28, 2.24), (1.14, -5.08, 2.28), (1.56, -4.52, 2.34)]),
]
P.add(mk_loft(nose_seam), "cyb_iron_dark", False)
# Small nose rust & rivet accents
P.box("cyb_steel", (0, -5.29, 2.21), (0.42, 0.14, 0.08), None, 0.01)

# --- 5. Side Crew Cab Doors, Rust Patches, Hazard Sill & Hydraulic Boarding Vestibule ---
for sx in (-1, 1):
    for y in (-2.75, -1.15, 1.78, 4.45):
        P.box("cyb_iron_dark", (sx * 1.685, y, 2.48), (0.02, 0.04, 1.74))
    P.box("cyb_iron_dark", (sx * 1.685, 1.45, 2.04), (0.02, 7.20, 0.04))

    # Front crew cab door (Y = -2.42 .. -1.62)
    P.box("cyb_gunmetal", (sx * 1.68, -2.02, 2.38), (0.05, 0.78, 1.56), None, 0.01)
    P.box("cyb_plate2", (sx * 1.70, -2.02, 2.38), (0.04, 0.68, 1.46), None, 0.01)
    P.box("cyb_glass", (sx * 1.715, -2.02, 2.74), (0.03, 0.42, 0.46), None, 0.01)
    P.box("cyb_copper", (sx * 1.72, -1.78, 2.24), (0.03, 0.10, 0.05))

    # Bolted rust-brown repair patch plates on flank
    P.box("cyb_rust", (sx * 1.69, -2.92, 1.92), (0.03, 0.56, 0.46), None, 0.01)
    P.box("cyb_rust", (sx * 1.69, 3.85, 2.86), (0.03, 0.82, 0.42), None, 0.01)

    # Wide Hydraulic Troop / Cargo Boarding Vestibule (Y = -0.35 .. +1.55)
    P.box("team_color", (sx * 1.69, 0.60, 2.48), (0.10, 1.98, 1.92), None, 0.02)
    P.box("cyb_interior", (sx * 1.72, 0.60, 2.44), (0.08, 1.64, 1.72))
    for sy_d in (-1, 1):
        P.box("cyb_plate2", (sx * 1.71, 0.60 + sy_d * 0.62, 2.44), (0.06, 0.36, 1.66), None, 0.01)
        P.box("team_color", (sx * 1.73, 0.60 + sy_d * 0.62, 2.44), (0.03, 0.24, 1.48))
    P.box("cyb_redglow", (sx * 1.74, 0.60, 3.34), (0.05, 1.10, 0.07))
    # Ribbed boarding ramp sill with hazard stripes
    P.box("cyb_steel", (sx * 1.72, 0.60, 1.54), (0.16, 1.68, 0.12), None, 0.02)
    for k in range(6):
        ry = -0.10 + k * 0.28
        P.box("cyb_hazard" if k % 2 == 0 else "cyb_black", (sx * 1.78, ry, 1.54), (0.06, 0.24, 0.12))

    # Side Wolf-Fang mounting shield forward of the boarding vestibule
    P.box("cyb_gunmetal", (sx * 1.685, -0.76, 2.66), (0.04, 0.62, 0.50), None, 0.01)
    P.box("team_color", (sx * 1.705, -0.76, 2.66), (0.03, 0.54, 0.42), None, 0.01)

# --- 6. Rear Copper Heat-Exchanger Louver Nacelles & High-Voltage Power Deck (Y = +2.10 .. +4.70) ---
for sx in (-1, 1):
    P.box("cyb_gunmetal", (sx * 1.36, 3.40, 3.56), (0.34, 2.58, 0.56), rot_y(radians(sx * 36)), 0.03)
    P.box("cyb_interior", (sx * 1.44, 3.40, 3.58), (0.20, 2.32, 0.40), rot_y(radians(sx * 36)))
    P.box("cyb_redglow", (sx * 1.42, 3.40, 3.56), (0.10, 2.04, 0.16), rot_y(radians(sx * 36)))
    for k in range(7):
        y = 2.36 + k * 0.346
        P.box("cyb_copper", (sx * 1.48, y, 3.60), (0.18, 0.11, 0.48), rot_y(radians(sx * 36)), 0.01)
    # Side power service panel + copper conduit bar
    P.box("cyb_plate2", (sx * 1.69, 3.40, 2.38), (0.05, 2.15, 1.28), None, 0.02)
    P.box("cyb_iron_dark", (sx * 1.71, 3.40, 2.38), (0.03, 1.98, 0.04))
    P.box("cyb_copper", (sx * 1.70, 3.40, 3.06), (0.05, 2.20, 0.06), None, 0.01)

# Dorsal high-voltage power manifold, copper busbars & ceramic insulator collars
P.box("cyb_gunmetal", (0, 3.35, 4.02), (1.64, 2.40, 0.18), None, 0.03)
P.box("cyb_iron_dark", (0, 2.65, 4.08), (1.18, 0.76, 0.14), None, 0.02)
P.box("cyb_iron_dark", (0, 4.18, 4.08), (1.18, 0.52, 0.14), None, 0.02)
for sx in (-1, 1):
    P.cyl("cyb_copper", (sx * 0.72, 2.28, 4.13), (sx * 0.72, 4.42, 4.13), 0.042, seg=8)
    for cy_c in (2.46, 3.02, 4.12):
        P.cyl("cyb_ceramic", (sx * 0.72, cy_c - 0.06, 4.13), (sx * 0.72, cy_c + 0.06, 4.13), 0.068, seg=10)
for y in (2.42, 2.65, 2.88, 4.05, 4.30):
    P.box("cyb_steel", (0, y, 4.12), (1.28, 0.07, 0.08))

# --- 7. Rear Armored Bulkhead & Corridor Vestibule Diaphragm ---
P.box("cyb_gunmetal", (0, 5.26, 2.48), (1.56, 0.22, 1.96), None, 0.04)
P.box("cyb_interior", (0, 5.34, 2.46), (1.18, 0.10, 1.68))
for sx in (-1, 1):
    P.box("cyb_tail", (sx * 1.24, 5.22, 2.04), (0.32, 0.08, 0.12), None, 0.01)
    P.cyl("cyb_copper", (sx * 1.04, 5.24, 1.62), (sx * 1.04, 5.42, 1.62), 0.14, 0.16, seg=10)

body = fin(P, "cargo_body", T((0, 0, 2.5)), sharp=0.22)

# Embossed jet-black Cyborg Wolf-Fang emblems (named *_fang so painterly_bake preserves crisp contrast)
mount_fang("left_fang", (-1.735, -0.76, 2.66), (-1.0, 0.0, 0.0), (0.0, 0.0, 1.0), 0.42, body)
mount_fang("right_fang", (1.735, -0.76, 2.66), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), 0.42, body)
mount_fang("roof_fang", (0.0, -0.82, 4.09), (0.0, 0.0, 1.0), (0.0, -1.0, 0.0), 0.92, body)

# ================================================================= shrouded heavy maglev bogie sleds
for name, y in (("sled_cargo_front", -3.0), ("sled_cargo_rear", 3.0)):
    P = Part()
    P.box("cyb_iron_dark", (0, y, 1.16), (2.10, 1.35, 0.24), None, 0.03)
    for sx in (-1, 1):
        P.box("cyb_gunmetal", (sx * 1.18, y, 0.90), (0.34, 2.65, 0.38), None, 0.04)
        P.box("cyb_iron_dark", (sx * 1.32, y, 0.90), (0.10, 2.20, 0.22), None, 0.02)
        for wy in (-0.82, 0.82):
            P.cyl("cyb_iron_dark", (sx * 1.02, y + wy, 0.84), (sx * 1.34, y + wy, 0.84), 0.34, seg=14)
            P.cyl("cyb_steel", (sx * 1.30, y + wy, 0.84), (sx * 1.38, y + wy, 0.84), 0.16, seg=12)
            P.cyl("cyb_copper", (sx * 1.36, y + wy, 0.84), (sx * 1.40, y + wy, 0.84), 0.08, seg=10)
        P.cyl("cyb_copper", (sx * 1.24, y, 0.88), (sx * 1.24, y, 1.14), 0.08, seg=8)
        for k in (-1, 0, 1):
            P.box("cyb_copper", (sx * 1.00, y + k * 0.78, 0.69), (0.36, 0.48, 0.05), None, 0.01)
            P.box("cyb_maglev", (sx * 1.00, y + k * 0.78, 0.67), (0.24, 0.34, 0.02))
    P.cyl("cyb_copper", (0, y, 1.04), (0, y, 1.36), 0.18, seg=12)
    fin(P, name, T((0, y, 1.0)), sharp=0.35)

# ================================================================= couplers & retractable dorsal telemetry indicator
for name, y in (("cargo_coupler_F", -5.5), ("cargo_coupler_R", 5.5)):
    P = Part()
    s = -1 if y < 0 else 1
    P.box("cyb_gunmetal", (0, y - s * 0.14, 1.67), (0.34, 0.34, 0.22), None, 0.02)
    P.add(mk_annulus(V((0, y, 1.67)), 0.08, 0.16, 0.08, seg=12), "cyb_copper", True)
    fin(P, name, T((0, y, 1.67)))

# Retractable dorsal telemetry indicator pylon at (0, 3.55, 3.60) (rises +0.32 m when loaded)
P = Part()
L = V((0, 3.55, 3.60))
P.box("cyb_gunmetal", L + Z * 0.24, (0.64, 0.56, 0.48), None, 0.03)
P.box("cyb_copper", L + Z * 0.48, (0.70, 0.62, 0.08), None, 0.02)
P.box("cyb_amber", L + Z * 0.34, (0.68, 0.40, 0.16), None, 0.01)
P.box("team_color", L + Z * 0.54, (0.54, 0.46, 0.08), None, 0.02)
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
