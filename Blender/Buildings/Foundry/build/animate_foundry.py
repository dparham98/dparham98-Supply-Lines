"""Stage 2 for Foundry.blend: Idle, Research, Build, Die, and foundry_death_fx Death clips.

  blender Foundry.blend --background --python animate_foundry.py

Every part is keyed in every clip at 24 fps as per-object NLA tracks.
Die is pushed last, so frame 0 (the exported rest pose) is the finished building.
In the game scripts/components/research_rig.gd plays them:
  Idle      4 s loop: gentle hydraulic breathing on all 3 cybernetic electrode arms, simmering
            molten cauldron swell, thin smoke from the twin exhaust stacks.
  Research  4 s loop: staggered 2-joint cybernetic arm wind-up, power plunge into the molten
            cauldron, electric-arc spark bursts, molten bath heave, continuously rolling hot
            armor slabs along the front conveyor, and heavy dark smoke from both stacks.
  Build     4.2 s, scrubbed by construction progress (production_rig.gd show_construction).
  Die       2.7 s catastrophic cauldron breach: molten geyser eruption, violent staggered
            hydraulic blowout of all 3 cybernetic arms, snapping/toppling smokestacks,
            expanding molten slag spill, flying armor plates, fireballs & billowing smoke.
"""
import bpy
import importlib
import os
import random
import sys
from math import cos, pi, radians, sin
from mathutils import Matrix, Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import building_kit
importlib.reload(building_kit)
from building_kit import *  # noqa: F401,F403

random.seed(29)
scene = bpy.context.scene
scene.render.fps = FPS
for c in bpy.context.view_layer.layer_collection.children:
    c.exclude = False
scene.frame_set(0)
clear_animation()

PARTS = [o for o in bpy.data.collections["foundry"].all_objects]
HOME = {o.name: o.matrix_basis.copy() for o in PARTS + list(bpy.data.collections["foundry_death_fx"].all_objects)}


def hidden(name):
    return Tm(HOME[name].translation) @ Sc(NIL)


def home(name):
    return lambda t: HOME[name]


def puff(name, phase, period, rise, s0, s1):
    """A smoke puff on a loop: rises `rise` and swells s0 -> s1 over each period, gone at both ends."""
    def fn(t):
        u = (t / period + phase) % 1.0
        s = (s0 + (s1 - s0) * u) * ramp(u, 0.0, 0.15) * (1.0 - ramp(u, 0.75, 1.0))
        drift = V((0.32 * u, 0.18 * u, rise * u))
        return Tm(HOME[name].translation + drift) @ Sc(ONE * max(s, 0.001))
    return fn


SMOKE = [f"smoke_{k + 1}" for k in range(9)]
SPARKS = [f"arc_sparks_{k + 1}" for k in range(3)]
QUIET = SMOKE + SPARKS


def clip(name, frames, fns):
    """Bakes `fns` (part name -> fn(t)) and holds every other part still; QUIET parts are hidden."""
    for o in PARTS:
        fn = fns.get(o.name)
        if fn is None:
            fn = (lambda t, n=o.name: hidden(n)) if o.name in QUIET else home(o.name)
        bake(o, name, frames, fn)


# ===========================================================================
# 1. IDLE (4.0 s loop): poised hydraulic breathing + simmering cauldron
# ===========================================================================
IDLE = 96
LOOP = IDLE / FPS
idle = {
    "crucible_melt": lambda t: HOME["crucible_melt"]
    @ Tm(V((0.0, 0.0, 0.03 * sin(2 * pi * t / LOOP * 2.0))))
    @ Rz(radians(6.0 * sin(2 * pi * t / LOOP)))
    @ Sc((1.0, 1.0, 0.94 + 0.08 * sin(2 * pi * t / LOOP * 2.0))),
}
for k in range(1, 4):
    ph = (k - 1) / 3.0
    # Poised resting stance slightly cocked upward, breathing subtly
    idle[f"arm_{k}_upper"] = lambda t, ph=ph: HOME[f"arm_{k}_upper"] @ Ry(radians(-6.0 + 3.2 * sin(2 * pi * (t / LOOP + ph))))
    idle[f"arm_{k}_fore"] = lambda t, ph=ph: HOME[f"arm_{k}_fore"] @ Ry(radians(-8.0 - 4.5 * sin(2 * pi * (t / LOOP + ph))))
for k in range(3):
    idle[SMOKE[k]] = puff(SMOKE[k], k / 3.0, LOOP, 1.4, 0.32, 0.86)
clip("Idle", IDLE, idle)

# ===========================================================================
# 2. RESEARCH (4.0 s loop): active 2-joint cybernetic arm plunging & arc-smelting!
# ===========================================================================
RES = 96
CYCLE = 2.0  # 2 complete staggered plunging cycles in the 4 s loop


def arm_phase(t, arm_idx):
    return ((t / CYCLE) + (arm_idx - 1) / 3.0) % 1.0


def upper_pitch(u):
    """Wind-up (-13 deg) -> forceful plunge (+18 deg) -> arc dwell with buzz -> smooth lift."""
    wind = -13.0 * ramp(u, 0.02, 0.28) * (1.0 - ramp(u, 0.28, 0.42))
    plunge = 18.0 * ramp(u, 0.30, 0.48) * (1.0 - ramp(u, 0.72, 0.94))
    buzz = 1.6 * sin(2 * pi * u * 16.0) * ramp(u, 0.46, 0.50) * (1.0 - ramp(u, 0.70, 0.76))
    return radians(wind + plunge + buzz)


def fore_pitch(u):
    """Forearm cocks upward on wind-up (-20 deg), snaps inward deep into molten pit (+22 deg)."""
    cock = -20.0 * ramp(u, 0.04, 0.30) * (1.0 - ramp(u, 0.30, 0.44))
    strike = 22.0 * ramp(u, 0.32, 0.50) * (1.0 - ramp(u, 0.72, 0.95))
    buzz = 2.4 * sin(2 * pi * u * 20.0) * ramp(u, 0.48, 0.52) * (1.0 - ramp(u, 0.70, 0.75))
    return radians(cock + strike + buzz)


def spark_burst(u):
    """Electric-arc spark flare while the electrode claws plunge into the molten iron."""
    env = ramp(u, 0.44, 0.50) * (1.0 - ramp(u, 0.70, 0.80))
    return env * (1.15 + 0.35 * abs(sin(2 * pi * u * 18.0)))


def melt_surge(t):
    """Molten bath heaves each time any of the 3 arms plunges."""
    return max(spark_burst(arm_phase(t, k)) for k in (1, 2, 3))


def conveyor_slab(name, phase):
    """Freshly cast glowing armor slab slides smoothly forward along -Y down the roller chute."""
    def fn(t):
        u = (t / CYCLE + phase) % 1.0
        # Slide from hood mouth (+0.28) out to roller front (-0.42)
        dy = 0.26 - 0.72 * u
        vis = ramp(u, 0.0, 0.12) * (1.0 - ramp(u, 0.88, 1.0))
        return Tm(HOME[name].translation + V((0.0, dy, 0.0))) @ Sc(ONE * max(vis, 0.001))
    return fn


research = {
    "crucible_melt": lambda t: HOME["crucible_melt"]
    @ Tm(V((0.0, 0.0, 0.07 * melt_surge(t))))
    @ Rz(2 * pi * t / LOOP * 0.25)
    @ Sc((1.0 + 0.03 * melt_surge(t), 1.0 + 0.03 * melt_surge(t), 1.0 + 0.28 * melt_surge(t))),
    "slab_1": conveyor_slab("slab_1", 0.0),
    "slab_2": conveyor_slab("slab_2", 0.5),
}
for k in range(1, 4):
    research[f"arm_{k}_upper"] = lambda t, k=k: HOME[f"arm_{k}_upper"] @ Ry(upper_pitch(arm_phase(t, k)))
    research[f"arm_{k}_fore"] = lambda t, k=k: HOME[f"arm_{k}_fore"] @ Ry(fore_pitch(arm_phase(t, k)))
    research[f"arc_sparks_{k}"] = lambda t, k=k: HOME[f"arc_sparks_{k}"] @ Rz(t * 7.5 + k * 2.1) @ Sc(ONE * max(spark_burst(arm_phase(t, k)), 0.001))
for k in range(9):
    research[SMOKE[k]] = puff(SMOKE[k], k / 9.0, LOOP / 2.0, 2.55, 0.48, 1.55)
clip("Research", RES, research)

# ===========================================================================
# 3. BUILD (4.2 s scrubbed by construction progress)
# ===========================================================================
BUILD = 100
BT = BUILD / FPS


def grow_z(name, a, b):
    def fn(t):
        k = lin(t / BT, a, b)
        return hidden(name) if k <= 0 else HOME[name] @ Sc((1.0, 1.0, max(sm(k), 0.001)))
    return fn


def pop(name, a, b):
    def fn(t):
        k = lin(t / BT, a, b)
        if k <= 0:
            return hidden(name)
        s = sm(k / 0.7) * 1.06 if k < 0.7 else 1.0 + 0.06 * (1.0 - sm((k - 0.7) / 0.3))
        return HOME[name] @ Sc(ONE * s)
    return fn


def unfold_rot(name, a, b, start_ry_deg):
    def fn(t):
        k = lin(t / BT, a, b)
        if k <= 0:
            return hidden(name)
        u = sm(k)
        return HOME[name] @ Ry(radians(start_ry_deg * (1.0 - u))) @ Sc(ONE * max(u, 0.001))
    return fn


build = {
    "plinth": grow_z("plinth", 0.00, 0.14),
    "crucible_ring": grow_z("crucible_ring", 0.10, 0.38),
    "blockhouse": grow_z("blockhouse", 0.18, 0.46),
    "hall_fang": pop("hall_fang", 0.44, 0.56),
    "conveyor_chute": pop("conveyor_chute", 0.34, 0.48),
    "stack_1": grow_z("stack_1", 0.46, 0.64),
    "stack_2": grow_z("stack_2", 0.50, 0.68),
    "crucible_melt": grow_z("crucible_melt", 0.76, 0.94),
    "slab_1": pop("slab_1", 0.84, 0.94),
    "slab_2": pop("slab_2", 0.88, 0.98),
}
for k in range(1, 4):
    st = 0.42 + (k - 1) * 0.06
    build[f"arm_{k}_base"] = grow_z(f"arm_{k}_base", st, st + 0.18)
    build[f"arm_{k}_upper"] = unfold_rot(f"arm_{k}_upper", st + 0.14, st + 0.30, -55.0)
    build[f"arm_{k}_fore"] = unfold_rot(f"arm_{k}_fore", st + 0.24, st + 0.40, 75.0)
clip("Build", BUILD, build)

# ===========================================================================
# 4. DRAMATIC DIE (2.7 s): Catastrophic Molten Cauldron Breach & Arm Blowout!
# ===========================================================================
DIE = 64
SINK0, SINK1, SINK = 1.80, 2.62, 5.0


def sink(t):
    return -SINK * ramp(t, SINK0, SINK1)


def wreck(name, t0, t1, d_loc, d_rot):
    def fn(t):
        k = ramp(t, t0, t1)
        R = Matrix.Identity(4).lerp(d_rot, k)
        return Tm(V(d_loc) * k + Z * sink(t)) @ HOME[name] @ R
    return fn


def arm_flail(name, t0, t1, t2, ang_recoil, ang_crash, extra_rot=None):
    """Two-stage violent hydraulic failure: sudden recoil whip -> catastrophic collapse!"""
    def fn(t):
        k_up = ramp(t, t0, t1)
        k_dn = ramp(t, t1, t2)
        ang = radians(ang_recoil * k_up * (1.0 - k_dn) + ang_crash * k_dn)
        R = Ry(ang)
        if extra_rot is not None:
            R = Matrix.Identity(4).lerp(extra_rot, k_dn) @ R
        return HOME[name] @ R
    return fn


die = {
    # Plinth cracks & sinks last
    "plinth": lambda t: Tm(Z * (sink(t) - 0.08 * ramp(t, 0.25, 1.0))) @ HOME["plinth"],

    # Central cauldron ruptures violently upward on core overload then tilts & splits!
    "crucible_ring": lambda t: Tm(
        V((0.18 * ramp(t, 0.08, 0.72), -0.14 * ramp(t, 0.08, 0.72),
           0.26 * ramp(t, 0.02, 0.16) * (1.0 - ramp(t, 0.16, 0.48)) - 0.34 * ramp(t, 0.25, 0.95) + sink(t)))
    ) @ HOME["crucible_ring"] @ Matrix.Identity(4).lerp(Rx(radians(-16)) @ Ry(radians(14)), ramp(t, 0.12, 0.85)),

    # Molten iron bath violently erupts skyward then drains out into the slag spill!
    "crucible_melt": lambda t: Tm(
        V((0.0, 0.0, 0.95 * ramp(t, 0.02, 0.22) * (1.0 - ramp(t, 0.25, 0.65)) - 0.55 * ramp(t, 0.45, 1.1) + sink(t)))
    ) @ HOME["crucible_melt"] @ Sc((
        1.0 + 0.18 * ramp(t, 0.02, 0.22),
        1.0 + 0.18 * ramp(t, 0.02, 0.22),
        max(0.05, 1.0 + 2.4 * ramp(t, 0.02, 0.24) * (1.0 - ramp(t, 0.26, 0.85)) - 0.85 * ramp(t, 0.55, 1.2)),
    )),

    # Front conveyor hood kicks forward while both glowing armor slabs fly off!
    "conveyor_chute": wreck("conveyor_chute", 0.12, 0.82, (0.08, -0.45, -0.14), Rx(radians(-22)) @ Rz(radians(12))),
    "slab_1": wreck("slab_1", 0.06, 0.72, (-0.55, -0.95, 0.35), Rx(radians(-140)) @ Ry(radians(55))),
    "slab_2": wreck("slab_2", 0.10, 0.80, (0.62, -1.10, 0.22), Rx(radians(-115)) @ Rz(radians(-85))),

    # Rear blockhouse buckles violently toward the ruptured pit; twin stacks snap & topple opposite ways!
    "blockhouse": wreck("blockhouse", 0.18, 1.02, (0.28, -0.26, -0.58), Rx(radians(-16)) @ Ry(radians(12))),
    "hall_fang": home("hall_fang"),
    "stack_1": wreck("stack_1", 0.14, 1.18, (-0.75, -0.35, -1.15), Ry(radians(-82)) @ Rx(radians(-24))),
    "stack_2": wreck("stack_2", 0.22, 1.28, (0.55, 0.58, -1.25), Rx(radians(76)) @ Ry(radians(32))),

    # ARM 1 (Front-Left): Base blows backward/tilts, upper boom whips back then smashes forward, claw snaps wild!
    "arm_1_base": wreck("arm_1_base", 0.08, 0.86, (-0.42, -0.32, -0.16), Ry(radians(-36)) @ Rx(radians(14))),
    "arm_1_upper": arm_flail("arm_1_upper", 0.06, 0.28, 0.92, -44.0, 58.0, Rz(radians(-18))),
    "arm_1_fore": arm_flail("arm_1_fore", 0.08, 0.30, 0.96, -55.0, 118.0, Rx(radians(22))),

    # ARM 2 (Front-Right): Shears clean off pad, collapses sideways with forearm whipping violently backward!
    "arm_2_base": wreck("arm_2_base", 0.14, 0.95, (0.58, -0.24, -0.22), Ry(radians(-46)) @ Rz(radians(28))),
    "arm_2_upper": arm_flail("arm_2_upper", 0.12, 0.34, 0.98, -32.0, 68.0, Rz(radians(24))),
    "arm_2_fore": arm_flail("arm_2_fore", 0.14, 0.36, 1.02, 48.0, -112.0, Rx(radians(-28))),

    # ARM 3 (Rear-Right): Secondary blast catapults upper boom straight over into the ruined cauldron!
    "arm_3_base": wreck("arm_3_base", 0.24, 1.05, (0.18, 0.36, -0.20), Ry(radians(32)) @ Rx(radians(-18))),
    "arm_3_upper": arm_flail("arm_3_upper", 0.20, 0.42, 1.08, -50.0, 74.0, Rz(radians(-14))),
    "arm_3_fore": arm_flail("arm_3_fore", 0.22, 0.44, 1.12, -40.0, 96.0, Rx(radians(18))),
}
clip("Die", DIE, die)

# ===========================================================================
# 5. DRAMATIC DEATH EFFECTS ON DIE'S TIMELINE (`foundry_death_fx` -> `Death`)
# ===========================================================================
FXO = list(bpy.data.collections["foundry_death_fx"].all_objects)
G = 9.8
for o in FXO:
    n = o.name
    h = HOME[n]
    if n == "Flash_Foundry":
        fn = lambda t, h=h: h @ Sc(ONE * (ramp(t, 0.0, 0.04) * (1.0 - ramp(t, 0.08, 0.26)) * 1.85 + 0.001))
    elif n == "fx_geyser":
        # Massive volcanic molten-iron column blasting 3.8 m straight up from the cauldron!
        fn = lambda t, h=h: Tm(Z * 0.40 * ramp(t, 0.04, 0.42)) @ h @ Rz(t * 2.6) @ Sc((
            0.35 + 0.85 * ramp(t, 0.04, 0.26) * (1.0 - ramp(t, 0.62, 1.12)),
            0.35 + 0.85 * ramp(t, 0.04, 0.26) * (1.0 - ramp(t, 0.62, 1.12)),
            max(0.001, ramp(t, 0.03, 0.24) * (1.0 - ramp(t, 0.50, 1.05)) * 1.30),
        ))
    elif n == "fx_spill":
        # Expanding glowing molten slag flood covering the ruined concrete pad!
        fn = lambda t, h=h: Tm(Z * sink(t)) @ h @ Sc((
            max(0.001, ramp(t, 0.14, 0.85) * 1.25 * (1.0 - ramp(t, 2.20, 2.65))),
            max(0.001, ramp(t, 0.14, 0.85) * 1.25 * (1.0 - ramp(t, 2.20, 2.65))),
            max(0.001, ramp(t, 0.14, 0.55) * (1.0 - ramp(t, 2.10, 2.65))),
        ))
    elif n.startswith("fx_fire"):
        late = random.uniform(0.04, 0.60)
        fn = lambda t, h=h, late=late: Tm(Z * 1.4 * ramp(t, late, late + 1.35)) @ h @ Sc(
            ONE * (ramp(t, late, late + 0.20) * (1.0 - ramp(t, late + 0.85, late + 1.65)) * 1.15 + 0.001))
    elif n.startswith("fx_smoke"):
        late = random.uniform(0.10, 0.78)
        fn = lambda t, h=h, late=late: Tm(V((0.45, 0.30, 3.0)) * ramp(t, late, DIE / FPS)) @ h @ Sc(
            ONE * (ramp(t, late, late + 0.55) * (1.0 - ramp(t, 2.15, DIE / FPS)) * 1.85 + 0.001))
    elif n.startswith("fx_plate"):
        a = random.uniform(0.0, 2.0 * pi)
        vr, vz = random.uniform(2.8, 5.8), random.uniform(4.2, 8.2)
        spin = V((random.uniform(-1.0, 1.0), random.uniform(-1.0, 1.0), random.uniform(-1.0, 1.0))).normalized()

        def fn(t, h=h, a=a, vr=vr, vz=vz, spin=spin):
            z = max(-1.6, vz * t - 0.5 * G * t * t)
            land = min(t, 2.0 * vz / G)
            q = Matrix.Rotation(12.0 * land, 4, spin)
            return Tm(V((cos(a) * vr * land, sin(a) * vr * land, z))) @ h @ q @ Sc(ONE * (1.0 - ramp(t, 2.2, DIE / FPS) + 0.001))
    else:
        fn = lambda t, h=h: h
    bake(o, "Death", DIE, fn)

bpy.context.view_layer.layer_collection.children["foundry_death_fx"].exclude = True
scene.frame_start, scene.frame_end = 0, DIE
scene.frame_set(0)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_mainfile()
print("SAVED clips Idle", IDLE, "Research", RES, "Build", BUILD, "Die", DIE)
