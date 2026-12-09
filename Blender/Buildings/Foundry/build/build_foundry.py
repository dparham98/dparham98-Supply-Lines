"""Builds Foundry.blend from scratch: the Cyborg Ring-Crucible Smelter (docs/FOUNDRY_MODEL.md).

  blender --background --python build_foundry.py

Rebuilds both `foundry` and `foundry_death_fx` collections cleanly from nothing:
- Footprint: 6 x 6 m (chamfered concrete/steel plinth 5.90 x 5.90 m, Z = 0 base, Z up).
- Facing: front armor-slab roller chute faces -Y in Blender (+Z in Godot, toward camera).
- Visual identity: Brutalist dieselpunk military-cybernetics matching the Cyborg Barracks,
  Tank Factory, Depot, and Generator (dark olive-charcoal riveted armor, weathered rust,
  chamfered concrete, exposed copper high-voltage busbars, white ceramic insulators,
  safety-yellow hazard stripes, glowing crimson sensor optics, and the jagged black Cyborg
  Wolf-Fang on a bold canted team_color roof shield).
- Layout (Concept A2 — The Ring-Crucible Smelter):
  1. Central massive circular riveted gunmetal molten-iron cauldron (`crucible_ring` + `crucible_melt`).
  2. Three radial 2-joint articulated cybernetic electric-arc electrode arms
     (`arm_1..3_base` -> `arm_1..3_upper` -> `arm_1..3_fore`) with ceramic insulators,
     copper busbars, crimson joint optics, team-painted shoulder plates, and 3-prong arc claws.
  3. Front hazard-striped blast hood & steel roller conveyor (`conveyor_chute` + `slab_1..2`).
  4. Rear-left armored exhaust blockhouse (`blockhouse` + `hall_fang`) with twin detachable
     finned exhaust stacks (`stack_1`, `stack_2`) venting `smoke_1`..`smoke_9`.
  5. Dramatic meltdown death effects (`foundry_death_fx`: Flash_Foundry, fx_geyser, fx_spill,
     fx_fire_1..8, fx_smoke_1..10, fx_plate_1..12).
"""

import bpy
import importlib
import os
import random
import sys
from math import atan2, cos, pi, radians, sin
from mathutils import Matrix, Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import building_kit
importlib.reload(building_kit)
from building_kit import *  # noqa: F401,F403

OUT = os.path.normpath(os.path.join(HERE, "..", "Foundry.blend"))
DRONE = os.environ.get("SL_DRONE_BLEND") or os.path.normpath(os.path.join(HERE, "..", "..", "..", "Vehicles", "Drone", "Drone.blend"))
random.seed(23)
bpy.ops.wm.read_factory_settings(use_empty=True)
FANG = load_fang(DRONE)

# ---------------------------------------------------------------------------
# Cyborg Brutalist Dieselpunk Palette (matches Barracks & Tank Factory)
# ---------------------------------------------------------------------------
material("fdy_concrete", (0.20, 0.20, 0.185), 0.05, 0.86)
material("fdy_concrete_dark", (0.115, 0.115, 0.108), 0.08, 0.88)
material("fdy_armour", (0.092, 0.082, 0.056), 0.36, 0.64)
material("fdy_plate2", (0.115, 0.100, 0.068), 0.36, 0.62)
material("fdy_gunmetal", (0.105, 0.100, 0.092), 0.50, 0.50)
material("fdy_steel", (0.22, 0.21, 0.195), 0.62, 0.42)
material("fdy_rust", (0.145, 0.058, 0.024), 0.22, 0.82)
material("fdy_copper", (0.48, 0.20, 0.078), 0.76, 0.34)
material("fdy_ceramic", (0.72, 0.70, 0.65), 0.04, 0.30)
material("fdy_black", (0.022, 0.022, 0.024), 0.12, 0.68)
material("fdy_hazard", (0.72, 0.48, 0.030), 0.06, 0.56)
material("fdy_interior", (0.025, 0.022, 0.020), 0.25, 0.75)
material("team_color", (0.26, 0.032, 0.022), 0.18, 0.52)
# Emissive & alpha materials (auto-preserved unbaked by painterly_bake)
material("fdy_redglow", (0.35, 0.02, 0.01), 0.0, 0.35, (1.0, 0.05, 0.02), 2.1)
material("fdy_amber", (0.62, 0.22, 0.02), 0.0, 0.38, (1.0, 0.38, 0.05), 1.65)
material("fdy_molten", (0.76, 0.11, 0.01), 0.05, 0.44, (0.96, 0.15, 0.01), 1.35)
material("fdy_ember", (0.95, 0.30, 0.02), 0.0, 0.36, (1.0, 0.34, 0.03), 1.95)
material("fdy_spark", (1.0, 0.62, 0.16), 0.0, 0.30, (1.0, 0.58, 0.14), 3.1)
material("fdy_smoke", (0.14, 0.14, 0.15), 0.0, 1.0, alpha=0.28)

C = bpy.data.collections.new("foundry")
bpy.context.scene.collection.children.link(C)
B0 = 0.22
CX, CY = 0.24, -0.14  # Central Ring-Crucible center


def fin(P, name, world, parent=None):
    return finish(C, P, name, world, parent)


def hazard_strip(P, p0, p1, z, width, count):
    """Lays alternating crisp black-and-yellow hazard blocks along a plinth or hood edge."""
    span = V(p1) - V(p0)
    length = span.length
    if length < 0.05:
        return
    ang = atan2(span.y, span.x)
    step = length / count
    for k in range(count):
        c = V(p0) + span * ((k + 0.5) / count)
        P.box(
            "fdy_hazard" if k % 2 == 0 else "fdy_black",
            (c.x, c.y, z),
            (step * 0.96, width, 0.028),
            rot_z(ang),
            0.004,
        )


def bolted_ring(P, cx, cy, r_in, r_out, z0, z1, segs, mat):
    """Hollow cylindrical ring wall built from extruded radial wall segments."""
    for i in range(segs):
        a0 = 2.0 * pi * i / segs
        a1 = 2.0 * pi * (i + 1) / segs
        pts = [
            (cx + r_in * cos(a0), cy + r_in * sin(a0)),
            (cx + r_out * cos(a0), cy + r_out * sin(a0)),
            (cx + r_out * cos(a1), cy + r_out * sin(a1)),
            (cx + r_in * cos(a1), cy + r_in * sin(a1)),
        ]
        P.add(mk_prism(pts, (0.0, 0.0, 0.0), X, Y, z0, z1), mat, True)


# ===========================================================================
# 1. PLINTH: Chamfered Concrete & Steel Pad, Hazard Edging, Grates & Plate Stacks
# ===========================================================================
P = Part()
R_SQ = 2.90
CHAMF = 0.66
oct_outer = [
    (-R_SQ + CHAMF, -R_SQ), (R_SQ - CHAMF, -R_SQ),
    (R_SQ, -R_SQ + CHAMF), (R_SQ, R_SQ - CHAMF),
    (R_SQ - CHAMF, R_SQ), (-R_SQ + CHAMF, R_SQ),
    (-R_SQ, R_SQ - CHAMF), (-R_SQ, -R_SQ + CHAMF),
]
oct_inner = [(x * 0.91, y * 0.91) for x, y in oct_outer]
P.add(mk_prism(oct_outer, (0, 0, 0), X, Y, 0.0, B0), "fdy_concrete", True)
P.add(mk_prism(oct_inner, (0, 0, 0), X, Y, B0 - 0.02, B0 + 0.025), "fdy_concrete_dark", True)

# Crisp black-and-yellow hazard edging along front & side perimeters
hazard_strip(P, (-2.15, -2.76, 0), (2.15, -2.76, 0), B0 + 0.008, 0.18, 12)
hazard_strip(P, (2.76, -2.15, 0), (2.76, 2.15, 0), B0 + 0.008, 0.18, 12)
hazard_strip(P, (-2.76, -2.15, 0), (-2.76, 2.15, 0), B0 + 0.008, 0.18, 12)
hazard_strip(P, (-2.15, 2.76, 0), (2.15, 2.76, 0), B0 + 0.008, 0.18, 12)

# Two front-left steel maintenance stairways cutting into the concrete curb
for sx, sy, s_yaw in ((-1.05, -2.72, 0.0), (-2.38, -1.78, radians(-45.0))):
    rm = rot_z(s_yaw)
    for st in range(3):
        off = rm @ V((0.0, -0.14 * st, B0 - 0.04 - 0.065 * st))
        P.box("fdy_gunmetal", V((sx, sy, 0.0)) + off, (0.68, 0.15, 0.06), rm, 0.008)
    for side in (-0.36, 0.36):
        off = rm @ V((side, -0.14, B0 * 0.52))
        P.box("fdy_concrete_dark", V((sx, sy, 0.0)) + off, (0.09, 0.44, B0 + 0.04), rm, 0.01)

# Recessed cast-iron drainage grilles along front & right edges
for gx, gy, gang in ((1.45, -2.42, 0.0), (2.42, -1.62, radians(90.0)), (-2.28, -0.32, radians(90.0))):
    rm = rot_z(gang)
    P.box("fdy_black", (gx, gy, B0 + 0.012), (0.66, 0.32, 0.03), rm)
    for k in range(6):
        bar = rm @ V((-0.25 + k * 0.10, 0.0, 0.024))
        P.box("fdy_steel", V((gx, gy, B0)) + bar, (0.045, 0.28, 0.02), rm)

# Bolted steel corner anchor bollards
for bx, by in ((-2.48, -2.48), (2.48, -2.48), (2.48, 2.48), (-2.48, 2.48)):
    P.box("fdy_gunmetal", (bx, by, B0 + 0.04), (0.28, 0.28, 0.08), rot_z(radians(45)), 0.015)
    P.cyl("fdy_steel", (bx, by, B0 + 0.06), (bx, by, B0 + 0.15), 0.065, seg=8)

# Stacked rolled tank-armor plates beside the front conveyor apron
for px, py, yaw_s in ((-0.46, -2.26, 12.0), (1.06, -2.08, -16.0)):
    for layer in range(4):
        rm = rot_z(radians(yaw_s + layer * 3.5))
        mat_s = "fdy_rust" if layer == 3 else ("fdy_armour" if layer % 2 else "fdy_gunmetal")
        P.box(mat_s, (px, py, B0 + 0.055 + layer * 0.058), (0.52, 0.42, 0.050), rm, 0.008)

plinth = fin(P, "plinth", Matrix.Identity(4))

# ===========================================================================
# 2. CENTRAL RING-CRUCIBLE CAULDRON & BUBBLING MOLTEN IRON BATH
# ===========================================================================
P = Part()
# Lower stepped concrete/steel ring skirt
P.cyl("fdy_concrete_dark", (CX, CY, B0), (CX, CY, B0 + 0.24), 1.56, 1.46, seg=18)
# Thick hollow cylindrical gunmetal smelting cauldron wall (r_in=1.02, r_out=1.34, Z=0.22..1.38)
bolted_ring(P, CX, CY, 1.02, 1.34, B0, B0 + 1.16, 18, "fdy_gunmetal")
# Dark inner refractory lining & glowing heat lip
bolted_ring(P, CX, CY, 0.98, 1.04, B0 + 0.30, B0 + 1.14, 18, "fdy_interior")
# Heavy bolted top flange ring
bolted_ring(P, CX, CY, 0.99, 1.45, B0 + 1.08, B0 + 1.24, 18, "fdy_steel")
# Mid-height heavy copper induction collar wrapping the cauldron exterior
bolted_ring(P, CX, CY, 1.33, 1.40, B0 + 0.56, B0 + 0.72, 18, "fdy_copper")
# 12 radial cast-iron structural buttress fins & rust armor patches around the cauldron
for k in range(12):
    a = 2.0 * pi * k / 12.0
    if abs(a - 1.5 * pi) < 0.35:  # keep front conveyor mouth clean
        continue
    rx, ry = CX + 1.42 * cos(a), CY + 1.42 * sin(a)
    P.box("fdy_armour" if k % 3 else "fdy_rust", (rx, ry, B0 + 0.52), (0.30, 0.16, 0.96), rot_z(a), 0.015)
    # Raised top rim hex bolts
    bx, by = CX + 1.32 * cos(a), CY + 1.32 * sin(a)
    P.cyl("fdy_black", (bx, by, B0 + 1.23), (bx, by, B0 + 1.28), 0.045, seg=6)
# Solid dark pit floor inside crucible under melt
P.cyl("fdy_black", (CX, CY, B0), (CX, CY, B0 + 0.55), 1.03, seg=16)
crucible_ring = fin(P, "crucible_ring", T((CX, CY, B0)))

# Bubbling molten iron pool inside the crucible with dark floating slag crust islands
P = Part()
P.cyl("fdy_molten", (CX, CY, B0 + 0.76), (CX, CY, B0 + 0.96), 1.01, seg=18)
P.cyl("fdy_ember", (CX, CY, B0 + 0.92), (CX, CY, B0 + 0.99), 0.72, seg=16)
P.cyl("fdy_amber", (CX, CY, B0 + 0.96), (CX, CY, B0 + 1.02), 0.36, seg=12)
for k in range(6):
    a = k * 2.0 * pi / 6.0 + 0.35
    r_sl = 0.68 if k % 2 == 0 else 0.46
    P.add(mk_ico((CX + cos(a) * r_sl, CY + sin(a) * r_sl, B0 + 0.985), 0.16 if k % 2 == 0 else 0.12, (1.45, 0.95, 0.22)),
          "fdy_black" if k % 2 == 0 else "fdy_molten", True)
crucible_melt = fin(P, "crucible_melt", T((CX, CY, B0 + 0.94)))

# ===========================================================================
# 3. FRONT HAZARD-STRIPED ARMOR-SLAB ROLLER CONVEYOR CHUTE + HOT SLABS
# ===========================================================================
CHUTE_X, CHUTE_Y = CX, CY - 1.38
P = Part()
# Heavy riveted gunmetal discharge hood hugging the cauldron front lip
P.box("fdy_gunmetal", (CHUTE_X, CHUTE_Y, B0 + 0.50), (0.98, 0.68, 0.98), None, 0.025)
P.box("fdy_interior", (CHUTE_X, CHUTE_Y - 0.12, B0 + 0.36), (0.68, 0.56, 0.62))
P.box("fdy_molten", (CHUTE_X, CHUTE_Y + 0.16, B0 + 0.34), (0.62, 0.08, 0.52))
# Crisp hazard stripe bar across the top lintel of the chute hood
hazard_strip(P, (CHUTE_X - 0.46, CHUTE_Y - 0.35, 0), (CHUTE_X + 0.46, CHUTE_Y - 0.35, 0), B0 + 0.88, 0.14, 6)
# Twin steel side rails of the roller conveyor extending forward to Y = -2.60
for sx in (-0.38, 0.38):
    P.box("fdy_gunmetal", (CHUTE_X + sx, CHUTE_Y - 0.68, B0 + 0.18), (0.10, 1.12, 0.28), None, 0.012)
    P.box("fdy_steel", (CHUTE_X + sx, CHUTE_Y - 0.68, B0 + 0.33), (0.12, 1.14, 0.04), None, 0.006)
P.box("fdy_black", (CHUTE_X, CHUTE_Y - 0.68, B0 + 0.12), (0.68, 1.06, 0.16))
# 7 steel conveyor rollers
for k in range(7):
    ry = CHUTE_Y - 0.28 - k * 0.15
    P.cyl("fdy_steel", (CHUTE_X - 0.33, ry, B0 + 0.24), (CHUTE_X + 0.33, ry, B0 + 0.24), 0.048, seg=10)
conveyor_chute = fin(P, "conveyor_chute", T((CHUTE_X, CHUTE_Y, B0)))

# Two glowing freshly-cast armor slabs rolling out on the conveyor
for idx, sy_slab in enumerate((CHUTE_Y - 0.36, CHUTE_Y - 0.92)):
    P = Part()
    P.box("fdy_gunmetal", (CHUTE_X, sy_slab, B0 + 0.33), (0.56, 0.44, 0.075), None, 0.012)
    P.box("fdy_ember" if idx == 0 else "fdy_molten", (CHUTE_X, sy_slab, B0 + 0.365), (0.48, 0.36, 0.028), None, 0.006)
    fin(P, f"slab_{idx + 1}", T((CHUTE_X, sy_slab, B0 + 0.33)))

# ===========================================================================
# 4. THREE 2-JOINT ARTICULATED CYBERNETIC ELECTRIC-ARC ELECTRODE ARMS
# ===========================================================================
# Radial mounting stations around (CX, CY): Front-Left, Front-Right, Rear-Right
ARM_STATIONS = [
    (1, 212.0, 1.98),  # Front-Left
    (2, 342.0, 2.02),  # Front-Right
    (3, 82.0,  1.96),  # Rear-Right
]

for arm_idx, deg, rad in ARM_STATIONS:
    az = radians(deg)
    bx = CX + rad * cos(az)
    by = CY + rad * sin(az)
    inward_yaw = atan2(CY - by, CX - bx)  # local +X points directly into crucible center!
    R_arm = rot_z(inward_yaw)

    def to_world_base(lp):
        return V((bx, by, B0)) + (R_arm @ V(lp))

    # --- 4a. arm_k_base: Heavy Bolted Pylon Stanchion + Team Shoulder Plate ---
    P = Part()
    # Base anchor footplate
    P.box("fdy_gunmetal", to_world_base((-0.05, 0.0, 0.12)), (0.92, 0.78, 0.24), R_arm, 0.02)
    # Angled dark olive-charcoal stanchion body rising to shoulder pivot Z_local = 1.38
    P.box("fdy_armour", to_world_base((-0.06, 0.0, 0.78)), (0.64, 0.62, 1.24), R_arm @ rot_y(radians(10)), 0.025)
    # Heavy side cheek gussets
    for sy in (-0.32, 0.32):
        P.box("fdy_gunmetal", to_world_base((0.02, sy, 0.72)), (0.58, 0.10, 1.18), R_arm @ rot_y(radians(8)), 0.015)
        # Exposed copper power conduit running up pylon flank
        P.tube("fdy_copper", [to_world_base((-0.34, sy * 0.9, 0.18)), to_world_base((-0.26, sy * 0.9, 0.98)),
                              to_world_base((-0.08, sy * 0.9, 1.32))], 0.048, 8)
    # Bold team_color painted armor plate on outer back & upper flank of each electrode pylon!
    P.box("team_color", to_world_base((-0.38, 0.0, 0.84)), (0.08, 0.48, 0.74), R_arm @ rot_y(radians(10)), 0.01)
    # Circular shoulder rotary hub drum at local (0.0, 0.0, 1.38) with crimson optical rings
    P.cyl("fdy_gunmetal", to_world_base((0.0, -0.40, 1.38)), to_world_base((0.0, 0.40, 1.38)), 0.30, seg=14)
    P.cyl("fdy_steel", to_world_base((0.0, -0.42, 1.38)), to_world_base((0.0, 0.42, 1.38)), 0.22, seg=14)
    P.cyl("fdy_redglow", to_world_base((0.0, -0.44, 1.38)), to_world_base((0.0, 0.44, 1.38)), 0.13, seg=12)
    base_ob = fin(P, f"arm_{arm_idx}_base", T((bx, by, B0)) @ R_arm)

    # --- 4b. arm_k_upper: Pivoted Upper Boom + Ceramic Insulators + Copper Busbars ---
    sh_world = to_world_base((0.0, 0.0, 1.38))
    el_local = V((0.64, 0.0, 1.36))  # elbow joint offset from shoulder in arm frame

    def to_world_sh(lp):
        return sh_world + (R_arm @ V(lp))

    P = Part()
    # Twin heavy upper boom girders from shoulder (0,0,0) to elbow (0.64,0,1.36)
    for sy in (-0.22, 0.22):
        P.beam("fdy_armour", to_world_sh((0.0, sy, 0.0)), to_world_sh((el_local.x, sy, el_local.z)), 0.22, 0.14, 0.018)
    # Center armored web + hydraulic brace piston
    P.beam("fdy_gunmetal", to_world_sh((0.08, 0.0, 0.10)), to_world_sh((el_local.x - 0.06, 0.0, el_local.z - 0.12)), 0.18, 0.28, 0.015)
    P.cyl("fdy_steel", to_world_sh((0.22, 0.0, 0.05)), to_world_sh((0.62, 0.0, 0.96)), 0.065, seg=10)
    # Dorsal bank of stacked white ceramic high-voltage electrical insulators + copper busbars!
    for ins_y in (-0.13, 0.13):
        p_s = to_world_sh((-0.08, ins_y, 0.28))
        p_e = to_world_sh((0.36, ins_y, 1.24))
        P.cyl("fdy_ceramic", p_s, p_e, 0.052, seg=10)
        for disc_i in range(5):
            u = 0.18 + disc_i * 0.16
            dp0 = p_s.lerp(p_e, u)
            dp1 = p_s.lerp(p_e, u + 0.07)
            P.cyl("fdy_ceramic", dp0, dp1, 0.092, seg=10)
        # Exposed copper busbar arcing from insulators into elbow
        P.tube("fdy_copper", [to_world_sh((-0.14, ins_y, 0.10)), p_s, p_e, to_world_sh((el_local.x + 0.02, ins_y, el_local.z + 0.18))], 0.036, 8)
    # Circular elbow rotary drum with glowing crimson cybernetic joint optic!
    P.cyl("fdy_gunmetal", to_world_sh((el_local.x, -0.34, el_local.z)), to_world_sh((el_local.x, 0.34, el_local.z)), 0.26, seg=14)
    P.cyl("fdy_rust", to_world_sh((el_local.x, -0.36, el_local.z)), to_world_sh((el_local.x, 0.36, el_local.z)), 0.18, seg=14)
    P.cyl("fdy_redglow", to_world_sh((el_local.x, -0.38, el_local.z)), to_world_sh((el_local.x, 0.38, el_local.z)), 0.11, seg=12)
    upper_ob = fin(P, f"arm_{arm_idx}_upper", T(sh_world) @ R_arm, base_ob)

    # --- 4c. arm_k_fore: Pivoted Forearm + Ceramic Insulator Stack + 3-Prong Arc Claw ---
    el_world = to_world_sh(el_local)

    def to_world_el(lp):
        return el_world + (R_arm @ V(lp))

    tip_local = V((0.68, 0.0, -1.04))  # reaches right over the bubbling molten cauldron!
    P = Part()
    # Heavy forearm chassis from elbow (0,0,0) toward electrode collar
    mid_local = tip_local * 0.42
    P.beam("fdy_armour", to_world_el((0.0, 0.0, 0.0)), to_world_el(mid_local), 0.26, 0.28, 0.02)
    # 5 stacked ribbed white ceramic high-voltage insulator rings around the electrode shaft
    sh_a = to_world_el(tip_local * 0.36)
    sh_b = to_world_el(tip_local * 0.78)
    P.cyl("fdy_ceramic", sh_a, sh_b, 0.11, seg=10)
    for disc_i in range(4):
        u = 0.14 + disc_i * 0.22
        P.cyl("fdy_ceramic", sh_a.lerp(sh_b, u), sh_a.lerp(sh_b, u + 0.10), 0.165, seg=10)
    # Copper power collar & menacing 3-prong electric-arc claw tips!
    collar_p = to_world_el(tip_local * 0.80)
    P.cyl("fdy_copper", to_world_el(tip_local * 0.74), to_world_el(tip_local * 0.86), 0.175, seg=10)
    axis_f = (to_world_el(tip_local) - el_world).normalized()
    ref_v = V((0.0, 1.0, 0.0))
    u_f = axis_f.cross(ref_v).normalized()
    v_f = axis_f.cross(u_f).normalized()
    for claw_i in range(3):
        ca = claw_i * 2.0 * pi / 3.0 + 0.35
        rad_dir = u_f * cos(ca) + v_f * sin(ca)
        c0 = collar_p + rad_dir * 0.14
        c1 = collar_p + axis_f * 0.24 + rad_dir * 0.20
        c2 = collar_p + axis_f * 0.50 + rad_dir * 0.07
        P.beam("fdy_gunmetal", c0, c1, 0.085, 0.075, 0.008)
        P.beam("fdy_ember", c1, c2, 0.068, 0.055, 0.006)
    # Glowing hot plasma emitter node nested inside the 3 claws
    P.add(mk_ico(collar_p + axis_f * 0.22, 0.11, (1.0, 1.0, 1.0)), "fdy_amber", True)
    fore_ob = fin(P, f"arm_{arm_idx}_fore", T(el_world) @ R_arm, upper_ob)

    # --- 4d. arc_sparks_k: Electric-Arc & Molten Splash Burst under each Claw ---
    sp_pos = to_world_el(tip_local * 1.08)
    sp_pos.z = B0 + 1.08
    P = Part()
    for s_i in range(7):
        sa = s_i * 2.0 * pi / 7.0 + arm_idx * 0.5
        s_len = 0.22 + 0.14 * (s_i % 3)
        s0 = sp_pos + V((cos(sa) * 0.04, sin(sa) * 0.04, 0.0))
        s1 = sp_pos + V((cos(sa) * s_len, sin(sa) * s_len, 0.18 + 0.12 * (s_i % 2)))
        P.beam("fdy_spark" if s_i % 2 == 0 else "fdy_ember", s0, s1, 0.036, 0.036)
    fin(P, f"arc_sparks_{arm_idx}", T(sp_pos))

# ===========================================================================
# 5. REAR-LEFT ARMORED EXHAUST BLOCKHOUSE, CYBORG FANG SHIELD & TWIN STACKS
# ===========================================================================
BKX, BKY = -1.52, 1.38
P = Part()
# Main brutalist riveted dark-olive & rust-patched bunker mass
P.box("fdy_armour", (BKX, BKY, B0 + 0.88), (2.14, 1.88, 1.76), None, 0.03)
P.box("fdy_gunmetal", (BKX, BKY, B0 + 0.14), (2.24, 1.98, 0.28), None, 0.025)
# Chamfered sloped roof blockhouse shoulder
P.add(mk_loft([
    [V((BKX - 1.08, BKY - 0.94, B0 + 1.74)), V((BKX + 1.08, BKY - 0.94, B0 + 1.74)),
     V((BKX + 1.08, BKY + 0.94, B0 + 1.74)), V((BKX - 1.08, BKY + 0.94, B0 + 1.74))],
    [V((BKX - 0.82, BKY - 0.68, B0 + 2.26)), V((BKX + 0.82, BKY - 0.68, B0 + 2.26)),
     V((BKX + 0.82, BKY + 0.68, B0 + 2.26)), V((BKX - 0.82, BKY + 0.68, B0 + 2.26))],
]), "fdy_plate2", True)
P.box("fdy_gunmetal", (BKX, BKY, B0 + 2.29), (1.68, 1.40, 0.07), None, 0.015)

# Weathered rust-brown patch plates on walls
P.box("fdy_rust", (BKX - 1.08, BKY - 0.35, B0 + 1.15), (0.04, 0.56, 0.44), None, 0.008)
P.box("fdy_rust", (BKX + 0.42, BKY - 0.95, B0 + 1.28), (0.58, 0.04, 0.42), None, 0.008)

# Armored side service door & glowing orange horizontal heat louvers on front/left faces
P.box("fdy_gunmetal", (BKX - 0.45, BKY - 0.96, B0 + 0.58), (0.68, 0.10, 1.08), None, 0.015)
P.box("fdy_black", (BKX - 0.45, BKY - 1.00, B0 + 0.58), (0.52, 0.06, 0.94))
for lx in (-0.62, 0.12):
    P.box("fdy_gunmetal", (BKX + lx, BKY - 0.97, B0 + 1.38), (0.48, 0.10, 0.18), None, 0.012)
    P.box("fdy_amber", (BKX + lx, BKY - 1.01, B0 + 1.38), (0.38, 0.05, 0.10))
for ly in (-0.36, 0.36):
    P.box("fdy_gunmetal", (BKX - 1.09, BKY + ly, B0 + 1.38), (0.10, 0.46, 0.18), None, 0.012)
    P.box("fdy_amber", (BKX - 1.13, BKY + ly, B0 + 1.38), (0.05, 0.36, 0.10))

# Exposed heavy copper power/coolant pipes linking blockhouse to crucible & Arm 1
P.tube("fdy_copper", [(-2.62, 0.88, B0 + 0.25), (-2.62, 0.88, B0 + 1.05), (-2.54, 0.88, B0 + 1.12)], 0.065, 8)
P.tube("fdy_copper", [(-0.56, 0.72, B0 + 1.45), (-0.18, 0.54, B0 + 1.25), (-0.12, 0.36, B0 + 0.95)], 0.085, 8)
# Small rooftop cooling vent drums
for vx in (0.32, 0.64):
    P.cyl("fdy_gunmetal", (BKX + vx, BKY + 0.42, B0 + 2.30), (BKX + vx, BKY + 0.42, B0 + 2.54), 0.15, seg=10)
    P.cyl("fdy_black", (BKX + vx, BKY + 0.42, B0 + 2.52), (BKX + vx, BKY + 0.42, B0 + 2.57), 0.11, seg=10)

# Bold Canted `team_color` Armor Shield mounted cleanly ABOVE the blockhouse roof deck (zero clipping!)
SH_POS = V((BKX + 0.26, BKY - 0.18, B0 + 2.54))
SH_ROT = rot_z(radians(18.0)) @ rot_x(radians(24.0))
# Sturdy dark gunmetal support struts lifting the angled shield above the roof deck
for sx_s in (-0.42, 0.42):
    P.box("fdy_gunmetal", (SH_POS.x + sx_s, SH_POS.y + 0.14, B0 + 2.38), (0.14, 0.54, 0.28), rot_z(radians(18.0)), 0.012)
P.box("fdy_gunmetal", SH_POS, (1.28, 1.16, 0.09), SH_ROT, 0.018)
P.box("team_color", SH_POS + (SH_ROT @ V((0.0, 0.0, 0.055))), (1.16, 1.04, 0.05), SH_ROT, 0.010)
for cx_s in (-0.54, 0.54):
    for cy_s in (-0.48, 0.48):
        P.cyl("fdy_steel", SH_POS + (SH_ROT @ V((cx_s, cy_s, 0.04))), SH_POS + (SH_ROT @ V((cx_s, cy_s, 0.095))), 0.032, seg=6)

blockhouse = fin(P, "blockhouse", T((BKX, BKY, B0)))

# Iconic Jagged Black Cyborg Wolf-Fang Emblem mounted proudly on top of the canted team_color shield!
sh_normal = (SH_ROT @ V((0.0, 0.0, 1.0))).normalized()
sh_up = (SH_ROT @ V((0.0, -1.0, 0.0))).normalized()
fang_pos = SH_POS + sh_normal * 0.088
hall_fang = fang(C, FANG, "hall_fang", fang_pos, sh_normal, sh_up, 0.90, blockhouse)
# Solidify & orient outward toward sh_normal, and paint body jet-black (matching Barracks roof_fang: black + sensor_red)
bm_f = bmesh.new()
bm_f.from_mesh(hall_fang.data)
for f in bm_f.faces:
    if f.normal.dot(sh_normal) < 0.0:
        f.normal_flip()
ret = bmesh.ops.extrude_face_region(bm_f, geom=bm_f.faces[:])
ext_verts = [g for g in ret["geom"] if isinstance(g, bmesh.types.BMVert)]
bmesh.ops.translate(bm_f, verts=ext_verts, vec=sh_normal * 0.024)
bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces[:])
bm_f.to_mesh(hall_fang.data)
bm_f.free()
hall_fang.data.update()
for i_m, mat_f in enumerate(hall_fang.data.materials):
    if mat_f is not None and mat_f.name == "team_color":
        hall_fang.data.materials[i_m] = MATS["fdy_black"]

# Twin Tall Finned Exhaust Stacks (separate objects so they snap off & topple dramatically in Die!)
STACK_SPECS = [
    ("stack_1", BKX - 0.52, BKY + 0.32, B0 + 2.26, 2.38, 0.25),
    ("stack_2", BKX - 0.06, BKY + 0.54, B0 + 2.26, 2.04, 0.22),
]
STACK_TOPS = []
for sname, sx, sy, sz0, sh, sr in STACK_SPECS:
    P = Part()
    P.cyl("fdy_gunmetal", (sx, sy, sz0 - 0.08), (sx, sy, sz0 + 0.34), sr * 1.32, sr * 1.12, seg=14)
    P.cyl("fdy_armour", (sx, sy, sz0 + 0.32), (sx, sy, sz0 + sh), sr * 1.06, sr * 0.90, seg=14)
    # 5 finned cooling collars + copper band + team_color identification stripe!
    for f_i in range(5):
        fz = sz0 + 0.55 + f_i * 0.24
        if fz < sz0 + sh - 0.32:
            P.cyl("fdy_steel" if f_i % 2 else "fdy_copper", (sx, sy, fz), (sx, sy, fz + 0.055), sr * 1.18, seg=14)
    P.cyl("team_color", (sx, sy, sz0 + sh - 0.48), (sx, sy, sz0 + sh - 0.22), sr * 0.98, sr * 0.95, seg=14)
    P.cyl("fdy_gunmetal", (sx, sy, sz0 + sh - 0.14), (sx, sy, sz0 + sh + 0.04), sr * 1.08, seg=14)
    P.cyl("fdy_black", (sx, sy, sz0 + sh - 0.02), (sx, sy, sz0 + sh + 0.05), sr * 0.78, seg=14)
    # Copper feed pipe elbow into stack base
    P.tube("fdy_copper", [(sx - 0.34, sy - 0.12, sz0 + 0.02), (sx - 0.34, sy - 0.12, sz0 + 0.68), (sx - sr * 0.8, sy, sz0 + 0.72)], 0.048, 8)
    fin(P, sname, T((sx, sy, sz0)))
    STACK_TOPS.append(V((sx, sy, sz0 + sh + 0.12)))

# ===========================================================================
# 6. SMOKE PUFFS (smoke_1..smoke_9 — required by tests/playtest_fixes_nov29_test.gd)
# ===========================================================================
for k in range(9):
    st_pos = STACK_TOPS[k % 2]
    P = Part()
    P.add(mk_ico(st_pos, 0.30, (1.0, 1.0, 0.85)), "fdy_smoke", True)
    fin(P, f"smoke_{k + 1}", T(st_pos))

# ===========================================================================
# 7. DRAMATIC MELTDOWN DEATH EFFECTS (`foundry_death_fx` collection)
# ===========================================================================
FX = bpy.data.collections.new("foundry_death_fx")
bpy.context.scene.collection.children.link(FX)


def fin_fx(P, name, world):
    return finish(FX, P, name, world, None)


# Crisp core breach flash (referenced by FoundryDeathFx.flash_path = Model/Flash_Foundry)
P = Part()
P.add(mk_ico((CX, CY, 1.65), 0.78, (1.05, 1.05, 0.90)), "fdy_spark", True)
fin_fx(P, "Flash_Foundry", T((CX, CY, 1.65)))

# Towering volcanic molten-iron geyser erupting straight out of the ruptured cauldron!
P = Part()
P.cyl("fdy_molten", (CX, CY, 0.9), (CX, CY, 3.8), 0.68, 0.24, seg=10)
P.cyl("fdy_ember", (CX, CY, 1.0), (CX, CY, 3.3), 0.42, 0.12, seg=8)
for k in range(6):
    a = k * 2.0 * pi / 6.0
    P.beam("fdy_molten" if k % 2 == 0 else "fdy_ember", (CX + cos(a) * 0.30, CY + sin(a) * 0.30, 1.3),
           (CX + cos(a) * 1.45, CY + sin(a) * 1.45, 2.9), 0.16, 0.12)
fin_fx(P, "fx_geyser", T((CX, CY, 1.0)))

# Massive glowing molten slag spill flooding out across the entire concrete pad!
P = Part()
spill_pts = [
    (CX + cos(2.0 * pi * i / 14.0) * (1.85 + 0.55 * ((i * 5) % 3) / 2.0),
     CY + sin(2.0 * pi * i / 14.0) * (1.85 + 0.45 * ((i * 3) % 3) / 2.0))
    for i in range(14)
]
P.add(mk_prism(spill_pts, (0, 0, 0), X, Y, B0 + 0.04, B0 + 0.14), "fdy_molten", True)
inner_spill = [(CX + (x - CX) * 0.58, CY + (y - CY) * 0.58) for x, y in spill_pts]
P.add(mk_prism(inner_spill, (0, 0, 0), X, Y, B0 + 0.10, B0 + 0.19), "fdy_ember", True)
fin_fx(P, "fx_spill", T((CX, CY, B0 + 0.10)))

# 8 sleeker staggered fiery blasts around cauldron, blockhouse & blown arm sockets (keeps arms visible!)
fire_coords = [
    (CX, CY, 1.5), (CX - 1.1, CY - 0.8, 1.1), (CX + 1.2, CY - 0.5, 1.2), (CX + 0.4, CY + 1.2, 1.3),
    (BKX, BKY, 1.9), (BKX - 0.4, BKY + 0.3, 2.7), (CX, CY - 1.4, 0.8), (CX + 0.5, CY + 0.1, 2.1),
]
for k, fc in enumerate(fire_coords):
    P = Part()
    P.add(mk_ico(fc, random.uniform(0.36, 0.60), (1.02, 1.02, 1.22)), "fdy_ember" if k % 2 == 0 else "fdy_molten", True)
    fin_fx(P, f"fx_fire_{k + 1}", T(fc))

# 10 billowing dark diesel smoke plumes
for k in range(10):
    a = k * 2.0 * pi / 10.0
    r = random.uniform(0.4, 1.8)
    sc = (CX + cos(a) * r, CY + sin(a) * r, random.uniform(1.1, 2.8))
    P = Part()
    P.add(mk_ico(sc, random.uniform(0.45, 0.72), (1.08, 1.08, 0.85)), "fdy_smoke", True)
    fin_fx(P, f"fx_smoke_{k + 1}", T(sc))

# 12 flying armor plates, insulator rings & steel wreckage hurled skyward
debris_mats = ["fdy_armour", "fdy_gunmetal", "fdy_rust", "fdy_copper", "fdy_ceramic", "fdy_hazard"]
for k in range(12):
    a = k * 2.0 * pi / 12.0
    r = random.uniform(0.4, 1.7)
    dc = (CX + cos(a) * r, CY + sin(a) * r, random.uniform(0.9, 2.6))
    P = Part()
    P.box(debris_mats[k % len(debris_mats)], dc,
          (random.uniform(0.24, 0.56), random.uniform(0.18, 0.44), random.uniform(0.08, 0.24)), None, 0.012)
    fin_fx(P, f"fx_plate_{k + 1}", T(dc))

# Save Foundry.blend
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_mainfile(filepath=OUT)
total_tris = sum(len(o.data.polygons) * 2 for o in C.all_objects if o.type == "MESH")
print(f"SAVED {OUT} ({len(C.all_objects)} foundry objects, ~{total_tris} tris; {len(FX.all_objects)} death_fx objects)")
