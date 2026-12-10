"""Stage 2 for HydroDam.blend: Idle, Run, Build, Die, and hydro_dam_death_fx Death clips.

  blender HydroDam.blend --background --python-exit-code 1 --python animate_hydro_dam.py

Every part is keyed in every clip at 24 fps as per-object NLA tracks.
Die is pushed last, so frame 0 (the exported rest pose) is the finished building.
"""
import bpy
import importlib
import os
import random
import sys
from math import cos, pi, radians, sin
from mathutils import Matrix, Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.environ.get("SL_BUILDING_KIT") or os.path.normpath(
    os.path.join(HERE, "..", "..", "Foundry", "build")
)
sys.path.insert(0, KIT)
import building_kit

importlib.reload(building_kit)
from building_kit import *  # noqa: F401,F403

random.seed(43)
scene = bpy.context.scene
scene.render.fps = FPS
for c in bpy.context.view_layer.layer_collection.children:
    c.exclude = False
scene.frame_set(0)
clear_animation()

PARTS = [o for o in bpy.data.collections["hydro_dam"].all_objects]
HOME = {
    o.name: o.matrix_basis.copy()
    for o in PARTS + list(bpy.data.collections["hydro_dam_death_fx"].all_objects)
}


def hidden(name):
    return Tm(HOME[name].translation) @ Sc(NIL)


def home(name):
    return lambda t: HOME[name]


SPRAYS = [f"spray_{i}" for i in range(1, 7)]
GATES = [f"gate_{i}" for i in range(1, 4)]
CHUTES = [f"water_chute_{i}" for i in range(1, 4)]


def clip(name, frames, fns):
    """Bakes `fns` (part name -> fn(t)) and holds every other part still; SPRAYS default hidden."""
    for o in PARTS:
        fn = fns.get(o.name)
        if fn is None:
            fn = (lambda t, n=o.name: hidden(n)) if o.name in SPRAYS else home(o.name)
        bake(o, name, frames, fn)


# ===========================================================================
# 1. IDLE (2.0 s loop): floodgates lowered, turbine stopped, calm water, sprays hidden
# ===========================================================================
IDLE = 48
idle = {
    g: (lambda t, g=g: Tm(Z * -0.18) @ HOME[g]) for g in GATES
}
idle["water_reservoir"] = lambda t: Tm(Z * (0.015 * sin(2 * pi * t / 2.0))) @ HOME["water_reservoir"]
idle["water_tailrace"] = lambda t: Tm(Z * (0.010 * sin(2 * pi * t / 2.0 + 1.1))) @ HOME["water_tailrace"]
for ch in CHUTES:
    idle[ch] = lambda t, ch=ch: HOME[ch] @ Sc((0.88, 1.0, 0.92))
clip("Idle", IDLE, idle)

# ===========================================================================
# 2. RUN (2.0 s seamless loop): gates lifted open, rotor spinning -360°, sprays boiling
# ===========================================================================
RUN = 48
RLOOP = RUN / FPS


def spray_boil(name, phase):
    def fn(t):
        u = (t / RLOOP + phase) % 1.0
        pulse = 0.72 + 0.42 * sin(2 * pi * u)
        rise = 0.08 * sin(2 * pi * u)
        return Tm(HOME[name].translation + V((0.04 * cos(2 * pi * u), -0.10 * u, rise))) @ Rz(0.6 * u) @ Sc(
            (0.90 + 0.25 * pulse, 0.90 + 0.25 * pulse, max(0.35, pulse))
        )
    return fn


run = {
    "turbine_rotor": lambda t: HOME["turbine_rotor"] @ Rx(-2.0 * pi * (t / RLOOP)),
    "hoist_carriage": lambda t: Tm(Z * (0.14 * sin(2 * pi * t / RLOOP))) @ HOME["hoist_carriage"],
    "water_reservoir": lambda t: Tm(Z * (0.018 * sin(2 * pi * t / RLOOP * 2.0))) @ HOME["water_reservoir"],
    "water_tailrace": lambda t: Tm(Z * (0.022 * sin(2 * pi * t / RLOOP * 3.0))) @ HOME["water_tailrace"],
}
for idx, g in enumerate(GATES):
    run[g] = lambda t, g=g, ph=idx * 0.33: Tm(Z * (0.16 + 0.02 * sin(2 * pi * (t / RLOOP + ph)))) @ HOME[g]
for idx, sp in enumerate(SPRAYS):
    run[sp] = spray_boil(sp, idx / float(len(SPRAYS)))
clip("Run", RUN, run)

# ===========================================================================
# 3. BUILD (3.0 s scrubbed by construction progress)
# ===========================================================================
BUILD = 72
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


build = {
    "plinth": grow_z("plinth", 0.00, 0.16),
    "spillway_wall": grow_z("spillway_wall", 0.14, 0.46),
    "surge_tower": grow_z("surge_tower", 0.18, 0.56),
    "dam_fang": pop("dam_fang", 0.58, 0.72),
    "hoist_carriage": pop("hoist_carriage", 0.58, 0.74),
    "turbine_house": grow_z("turbine_house", 0.38, 0.64),
    "turbine_rotor": pop("turbine_rotor", 0.58, 0.76),
    "water_reservoir": grow_z("water_reservoir", 0.74, 0.92),
    "water_tailrace": grow_z("water_tailrace", 0.80, 0.96),
}
for idx, g in enumerate(GATES):
    st = 0.62 + idx * 0.05
    build[g] = pop(g, st, st + 0.14)
for idx, ch in enumerate(CHUTES):
    st = 0.78 + idx * 0.04
    build[ch] = grow_z(ch, st, st + 0.14)
clip("Build", BUILD, build)

# ===========================================================================
# 4. DIE (2.2 s): Catastrophic Structural Dam Breach & Surge Collapse!
# ===========================================================================
DIE = 54
SINK0, SINK1, SINK = 1.45, 2.20, 5.2


def sink(t):
    return -SINK * ramp(t, SINK0, SINK1)


def wreck(name, t0, t1, d_loc, d_rot):
    def fn(t):
        k = ramp(t, t0, t1)
        R = Matrix.Identity(4).lerp(d_rot, k)
        return Tm(V(d_loc) * k + Z * sink(t)) @ HOME[name] @ R
    return fn


die = {
    "plinth": lambda t: Tm(Z * (sink(t) - 0.10 * ramp(t, 0.20, 0.95))) @ HOME["plinth"],
    "spillway_wall": wreck("spillway_wall", 0.06, 0.92, (0.14, -0.45, -0.38), Rx(radians(-24)) @ Ry(radians(10))),
    "surge_tower": wreck("surge_tower", 0.14, 1.15, (-0.52, -0.56, -0.82), Rx(radians(-34)) @ Ry(radians(-28))),
    "dam_fang": home("dam_fang"),
    "hoist_carriage": wreck("hoist_carriage", 0.08, 0.75, (-0.22, -0.52, -1.25), Rx(radians(-48))),
    "turbine_house": wreck("turbine_house", 0.10, 0.88, (0.28, -0.42, -0.28), Rx(radians(-18)) @ Rz(radians(-12))),
    "turbine_rotor": wreck("turbine_rotor", 0.04, 0.82, (0.44, -0.88, -0.18), Rx(radians(-210)) @ Rz(radians(22))),
    "water_reservoir": lambda t: Tm(Z * (-1.45 * ramp(t, 0.05, 0.75) + sink(t))) @ HOME["water_reservoir"],
    "water_tailrace": lambda t: Tm(Z * (0.14 * ramp(t, 0.05, 0.35) * (1.0 - ramp(t, 0.45, 1.1)) + sink(t))) @ HOME["water_tailrace"],
}
for idx, g in enumerate(GATES):
    die[g] = wreck(g, 0.02 + idx * 0.04, 0.68 + idx * 0.06, (0.18 * (idx - 1), -1.15, 0.25), Rx(radians(-95 + idx * 24)))
for ch in CHUTES:
    die[ch] = lambda t, ch=ch: HOME[ch] @ Sc(ONE * max(0.001, 1.0 - ramp(t, 0.12, 0.55)))
for sp in SPRAYS:
    die[sp] = lambda t, sp=sp: hidden(sp)
clip("Die", DIE, die)

# ===========================================================================
# 5. HYDRO DAM BREACH FX (`hydro_dam_death_fx` -> `Death`)
# ===========================================================================
FXO = list(bpy.data.collections["hydro_dam_death_fx"].all_objects)
G = 9.8
for o in FXO:
    n = o.name
    h = HOME[n]
    if n == "Flash_Dam":
        fn = lambda t, h=h: h @ Sc(ONE * (ramp(t, 0.0, 0.04) * (1.0 - ramp(t, 0.08, 0.28)) * 1.9 + 0.001))
    elif n == "fx_surge_wave":
        fn = lambda t, h=h: Tm(V((0.0, -0.95 * ramp(t, 0.03, 0.75), 0.12 * ramp(t, 0.03, 0.30) - 0.55 * ramp(t, 0.45, 0.98)))) @ h @ Sc((
            0.30 + 0.95 * ramp(t, 0.02, 0.25),
            0.30 + 1.10 * ramp(t, 0.02, 0.35),
            max(0.001, ramp(t, 0.02, 0.18) * (1.0 - ramp(t, 0.48, 0.92)) * 1.10),
        ))
    elif n.startswith("fx_geyser_"):
        idx = int(n.split("_")[-1]) - 1
        t0 = 0.02 + idx * 0.05
        fn = lambda t, h=h, t0=t0: Tm(Z * (0.45 * ramp(t, t0, t0 + 0.35))) @ h @ Rz(t * 2.4) @ Sc((
            0.35 + 0.90 * ramp(t, t0, t0 + 0.25) * (1.0 - ramp(t, t0 + 0.65, t0 + 1.15)),
            0.35 + 0.90 * ramp(t, t0, t0 + 0.25) * (1.0 - ramp(t, t0 + 0.65, t0 + 1.15)),
            max(0.001, ramp(t, t0, t0 + 0.22) * (1.0 - ramp(t, t0 + 0.55, t0 + 1.10)) * 1.25),
        ))
    elif n.startswith("fx_smoke_"):
        t0 = random.uniform(0.05, 0.32)
        life = random.uniform(1.10, 1.55)
        vel = V((random.uniform(-0.85, 0.85), random.uniform(-1.05, 0.65), random.uniform(1.4, 2.5)))
        spin = V((random.uniform(-1.2, 1.2), random.uniform(-1.2, 1.2), random.uniform(-1.2, 1.2)))
        fn = lambda t, h=h, t0=t0, life=life, vel=vel, spin=spin: (
            lambda u: Tm(h.translation + vel * u) @ Rx(spin.x * u) @ Ry(spin.y * u) @ Rz(spin.z * u)
            @ Sc(ONE * (ramp(u, 0.0, 0.14) * (0.5 + 1.1 * u / life) * (1.0 - ramp(u, life * 0.55, life)) + 0.001))
        )(max(0.0, t - t0))
    else:  # fx_debris_*
        t0 = random.uniform(0.02, 0.18)
        vel = V((random.uniform(-2.1, 2.1), random.uniform(-2.6, 1.4), random.uniform(3.2, 5.6)))
        spin = V((random.uniform(-7.0, 7.0), random.uniform(-7.0, 7.0), random.uniform(-7.0, 7.0)))
        fn = lambda t, h=h, t0=t0, vel=vel, spin=spin: (
            lambda u: (
                Tm(h.translation + vel * u - Z * (0.5 * G * u * u))
                @ Rx(spin.x * u) @ Ry(spin.y * u) @ Rz(spin.z * u)
                @ Sc(ONE * (ramp(u, 0.0, 0.05) * (1.0 - ramp(u, 1.15, 1.65)) + 0.001))
            )
        )(max(0.0, t - t0))
    bake(o, "Death", DIE, fn)

bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_mainfile()
print("ANIMATED HydroDam.blend (Idle/Run/Build/Die + Death FX)")
