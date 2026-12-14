"""Photorealistic Cyborg Foundry — Three 2-Joint Articulated Cybernetic Electric-Arc Electrode Arms."""

from __future__ import annotations

import math
import bpy
from mathutils import Matrix, Vector as V

from geom_utils import PartBuilder
from foundry_core_and_blockhouse import B0, CX, CY

ARM_STATIONS = [
    (1, 212.0, 1.98),  # Front-Left
    (2, 342.0, 2.02),  # Front-Right
    (3,  82.0, 1.96),  # Rear-Right
]


def build_electrode_arms(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> dict[str, bpy.types.Object]:
    """Build arm_1..3_base -> arm_1..3_upper -> arm_1..3_fore and arc_sparks_1..3 with exact pivot axes."""
    objs: dict[str, bpy.types.Object] = {}

    for arm_idx, deg, rad in ARM_STATIONS:
        az = math.radians(deg)
        bx = CX + rad * math.cos(az)
        by = CY + rad * math.sin(az)
        inward_yaw = math.atan2(CY - by, CX - bx)  # local +X points directly into crucible center!
        R_arm = Matrix.Rotation(inward_yaw, 4, "Z")

        def to_w_base(lp: tuple[float, float, float]) -> V:
            return V((bx, by, B0)) + (R_arm @ V(lp))

        # ------------------------------------------------------------------
        # 1. arm_k_base: Heavy Bolted Pylon Stanchion, Copper Feeders, Crimson Shoulder Plate & Servo Hub
        # ------------------------------------------------------------------
        pb = PartBuilder(f"arm_{arm_idx}_base", origin=(bx, by, B0), world_rot=R_arm)
        # Massive bolted cast-steel anchor baseplate + 4 corner hex anchor bolts
        pb.add_box(to_w_base((-0.05, 0.0, 0.12)), (0.96, 0.82, 0.24), "Riveted_Gunmetal", rot=R_arm, bevel=0.02)
        for ax in (-0.42, 0.34):
            for ay in (-0.34, 0.34):
                pb.add_cylinder(to_w_base((ax, ay, 0.22)), to_w_base((ax, ay, 0.29)), 0.045, 0.042, segs=6, mat="Aged_Bronze_Conduit", smooth=False)
        # Sloped heavy riveted olive-armor pylon body rising to shoulder pivot Z_local = 1.38
        pb.add_box(to_w_base((-0.06, 0.0, 0.78)), (0.64, 0.60, 1.24), "Olive_Armor", rot=R_arm @ Matrix.Rotation(math.radians(10.0), 4, "Y"), bevel=0.022)
        # Side heavy gunmetal cheek gusset plates + tarnished bronze high-voltage feeder conduits!
        for sy in (-0.32, 0.32):
            pb.add_box(to_w_base((0.02, sy, 0.72)), (0.58, 0.11, 1.18), "Riveted_Gunmetal", rot=R_arm @ Matrix.Rotation(math.radians(8.0), 4, "Y"), bevel=0.014)
            pb.add_pipe([
                to_w_base((-0.36, sy * 0.90, 0.16)),
                to_w_base((-0.36, sy * 0.90, 0.56)),
                to_w_base((-0.26, sy * 0.90, 1.02)),
                to_w_base((-0.08, sy * 0.90, 1.34)),
            ], radius=0.052, segs=10, mat="Aged_Bronze_Conduit")
        # Bold weathered oxblood-crimson `team_color` back/shoulder armor shield!
        pb.add_box(to_w_base((-0.38, 0.0, 0.84)), (0.09, 0.48, 0.76), "team_color", rot=R_arm @ Matrix.Rotation(math.radians(10.0), 4, "Y"), bevel=0.012)
        pb.add_box(to_w_base((-0.41, 0.0, 0.46)), (0.08, 0.54, 0.09), "Riveted_Gunmetal", rot=R_arm @ Matrix.Rotation(math.radians(10.0), 4, "Y"), bevel=0.008)
        # Heavy Circular Shoulder Servo Drum at local (0.0, 0.0, 1.38) with Armored Bezel & Recessed Ruby Optic!
        pb.add_cylinder(to_w_base((0.0, -0.42, 1.38)), to_w_base((0.0, 0.42, 1.38)), 0.31, 0.31, segs=22, mat="Riveted_Gunmetal")
        pb.add_cylinder(to_w_base((0.0, -0.455, 1.38)), to_w_base((0.0, 0.455, 1.38)), 0.24, 0.24, segs=22, mat="Burnished_Steel", smooth=False)
        pb.add_cylinder(to_w_base((0.0, -0.468, 1.38)), to_w_base((0.0, 0.468, 1.38)), 0.175, 0.175, segs=20, mat="Black_Faction_Emblem", smooth=False)
        pb.add_cylinder(to_w_base((0.0, -0.474, 1.38)), to_w_base((0.0, 0.474, 1.38)), 0.088, 0.088, segs=16, mat="Crimson_Optic", smooth=False)
        pb.add_cylinder(to_w_base((0.0, -0.482, 1.38)), to_w_base((0.0, 0.482, 1.38)), 0.042, 0.042, segs=10, mat="Riveted_Gunmetal", smooth=False)
        base_ob = pb.build_object(mats, col)
        objs[f"arm_{arm_idx}_base"] = base_ob

        # ------------------------------------------------------------------
        # 2. arm_k_upper: Pivoted Upper Boom, Hydraulic Ram, Ribbed Ceramic Insulators & Copper Busbars
        # ------------------------------------------------------------------
        sh_world = to_w_base((0.0, 0.0, 1.38))
        el_local = V((0.64, 0.0, 1.36))

        def to_w_sh(lp: tuple[float, float, float]) -> V:
            return sh_world + (R_arm @ V(lp))

        pb = PartBuilder(f"arm_{arm_idx}_upper", origin=(sh_world.x, sh_world.y, sh_world.z), world_rot=R_arm)
        # Twin heavy armored upper boom box girders spanning shoulder -> elbow!
        for sy in (-0.23, 0.23):
            pb.add_beam(to_w_sh((0.0, sy, 0.0)), to_w_sh((el_local.x, sy, el_local.z)), 0.22, 0.14, "Olive_Armor", bevel=0.016)
            pb.add_beam(to_w_sh((0.04, sy * 1.18, 0.08)), to_w_sh((el_local.x - 0.04, sy * 1.18, el_local.z - 0.08)), 0.10, 0.04, "Riveted_Gunmetal", bevel=0.006)
        # Inner structural web + gleaming Hydraulic_Chrome pitch actuator piston!
        pb.add_beam(to_w_sh((0.08, 0.0, 0.10)), to_w_sh((el_local.x - 0.06, 0.0, el_local.z - 0.12)), 0.18, 0.28, "Riveted_Gunmetal", bevel=0.012)
        pb.add_cylinder(to_w_sh((0.24, 0.0, 0.04)), to_w_sh((0.46, 0.0, 0.56)), 0.085, 0.085, segs=14, mat="Olive_Armor")
        pb.add_cylinder(to_w_sh((0.44, 0.0, 0.50)), to_w_sh((0.48, 0.0, 0.60)), 0.098, 0.098, segs=14, mat="Aged_Bronze_Conduit", smooth=False)
        pb.add_cylinder(to_w_sh((0.46, 0.0, 0.56)), to_w_sh((0.64, 0.0, 1.02)), 0.056, 0.056, segs=14, mat="Hydraulic_Chrome")

        # Dorsal Twin Banks of Glossy White Ribbed High-Voltage Ceramic Insulators + Copper Power Busbars!
        for ins_y in (-0.14, 0.14):
            p_s = to_w_sh((-0.08, ins_y, 0.28))
            p_e = to_w_sh((0.36, ins_y, 1.24))
            pb.add_cylinder(p_s, p_e, 0.052, 0.052, segs=14, mat="Glazed_Ceramic")
            for di in range(6):
                u = 0.14 + di * 0.145
                pb.add_cylinder(p_s.lerp(p_e, u), p_s.lerp(p_e, u + 0.062), 0.098, 0.094, segs=16, mat="Glazed_Ceramic")
            pb.add_pipe([
                to_w_sh((-0.14, ins_y, 0.10)),
                p_s,
                p_e,
                to_w_sh((el_local.x + 0.02, ins_y, el_local.z + 0.18)),
            ], radius=0.036, segs=10, mat="Aged_Bronze_Conduit")

        # Heavy Circular Elbow Servo Drum with Armored Bezel & Recessed Ruby Optical Sensor!
        pb.add_cylinder(to_w_sh((el_local.x, -0.35, el_local.z)), to_w_sh((el_local.x, 0.35, el_local.z)), 0.27, 0.27, segs=22, mat="Riveted_Gunmetal")
        pb.add_cylinder(to_w_sh((el_local.x, -0.382, el_local.z)), to_w_sh((el_local.x, 0.382, el_local.z)), 0.20, 0.20, segs=20, mat="Rust_Oxide_Iron", smooth=False)
        pb.add_cylinder(to_w_sh((el_local.x, -0.394, el_local.z)), to_w_sh((el_local.x, 0.394, el_local.z)), 0.145, 0.145, segs=18, mat="Black_Faction_Emblem", smooth=False)
        pb.add_cylinder(to_w_sh((el_local.x, -0.400, el_local.z)), to_w_sh((el_local.x, 0.400, el_local.z)), 0.072, 0.072, segs=16, mat="Crimson_Optic", smooth=False)
        pb.add_cylinder(to_w_sh((el_local.x, -0.406, el_local.z)), to_w_sh((el_local.x, 0.406, el_local.z)), 0.032, 0.032, segs=10, mat="Riveted_Gunmetal", smooth=False)
        upper_ob = pb.build_object(mats, col, parent=base_ob)
        objs[f"arm_{arm_idx}_upper"] = upper_ob

        # ------------------------------------------------------------------
        # 3. arm_k_fore: Articulated Forearm, Porcelain Insulator Stack, Copper Collar & 3-Prong Arc Claw
        # ------------------------------------------------------------------
        el_world = to_w_sh((el_local.x, el_local.y, el_local.z))

        def to_w_el(lp: tuple[float, float, float]) -> V:
            return el_world + (R_arm @ V(lp))

        tip_local = V((0.68, 0.0, -1.04))
        pb = PartBuilder(f"arm_{arm_idx}_fore", origin=(el_world.x, el_world.y, el_world.z), world_rot=R_arm)
        # Heavy armored upper forearm housing
        pb.add_beam(to_w_el((0.0, 0.0, 0.0)), to_w_el(tuple(tip_local * 0.40)), 0.27, 0.28, "Olive_Armor", bevel=0.018)
        pb.add_beam(to_w_el((0.05, 0.0, -0.05)), to_w_el(tuple(tip_local * 0.36)), 0.31, 0.16, "Riveted_Gunmetal", bevel=0.010)
        # Stacked Ribbed Glazed Ceramic High-Voltage Insulator Column around the electrode core
        sh_a = to_w_el(tuple(tip_local * 0.35))
        sh_b = to_w_el(tuple(tip_local * 0.78))
        pb.add_cylinder(sh_a, sh_b, 0.115, 0.115, segs=16, mat="Glazed_Ceramic")
        for di in range(5):
            u = 0.10 + di * 0.19
            pb.add_cylinder(sh_a.lerp(sh_b, u), sh_a.lerp(sh_b, u + 0.085), 0.178, 0.172, segs=18, mat="Glazed_Ceramic")
        # Heavy Copper/Bronze High-Current Collector Collar & 3 Articulated Electric-Arc Smelting Claws!
        collar_p = to_w_el(tuple(tip_local * 0.80))
        pb.add_cylinder(to_w_el(tuple(tip_local * 0.73)), to_w_el(tuple(tip_local * 0.87)), 0.185, 0.175, segs=18, mat="Aged_Bronze_Conduit", smooth=False)
        axis_f = (to_w_el(tuple(tip_local)) - el_world).normalized()
        u_f = axis_f.cross(V((0.0, 1.0, 0.0))).normalized()
        v_f = axis_f.cross(u_f).normalized()
        for ci in range(3):
            ca = ci * 2.0 * math.pi / 3.0 + 0.35
            rdir = u_f * math.cos(ca) + v_f * math.sin(ca)
            c0 = collar_p + rdir * 0.145
            c1 = collar_p + axis_f * 0.24 + rdir * 0.21
            c2 = collar_p + axis_f * 0.50 + rdir * 0.065
            pb.add_beam(c0, c1, 0.088, 0.075, "Riveted_Gunmetal", bevel=0.008)
            pb.add_beam(c1, c2, 0.068, 0.052, "Hot_Cast_Slab", bevel=0.006)
            # Small chrome hydraulic knuckle pin at claw knee
            pb.add_cylinder(c1 - v_f * 0.04, c1 + v_f * 0.04, 0.025, 0.025, segs=8, mat="Hydraulic_Chrome")
        # Compact glowing high-voltage arc emitter core nested cleanly inside the 3 claws (octagonal prism, ZERO icosphere!)
        pb.add_cylinder(collar_p + axis_f * 0.10, collar_p + axis_f * 0.28, 0.095, 0.055, segs=8, mat="Arc_Electric_Spark", smooth=False)
        fore_ob = pb.build_object(mats, col, parent=upper_ob)
        objs[f"arm_{arm_idx}_fore"] = fore_ob

        # ------------------------------------------------------------------
        # 4. arc_sparks_k: Crisp Sharp Electric-Arc Bolts & Molten Splash Streaks under each Claw (for Research!)
        # ------------------------------------------------------------------
        sp_pos = to_w_el(tuple(tip_local * 1.06))
        sp_pos.z = B0 + 1.06
        pb = PartBuilder(f"arc_sparks_{arm_idx}", origin=(sp_pos.x, sp_pos.y, sp_pos.z))
        for si in range(9):
            sa = si * 2.0 * math.pi / 9.0 + arm_idx * 0.45
            slen = 0.24 + 0.16 * (si % 3)
            s0 = sp_pos + V((math.cos(sa) * 0.04, math.sin(sa) * 0.04, 0.0))
            s_mid = sp_pos + V((math.cos(sa + 0.18) * slen * 0.52, math.sin(sa + 0.18) * slen * 0.52, 0.14 + 0.08 * (si % 2)))
            s1 = sp_pos + V((math.cos(sa) * slen, math.sin(sa) * slen, 0.24 + 0.14 * (si % 2)))
            mat_sp = "Arc_Electric_Spark" if si % 2 == 0 else "Furnace_Amber"
            pb.add_beam(s0, s_mid, 0.024, 0.024, mat_sp, bevel=0.0)
            pb.add_beam(s_mid, s1, 0.016, 0.016, mat_sp, bevel=0.0)
        objs[f"arc_sparks_{arm_idx}"] = pb.build_object(mats, col)

    return objs
