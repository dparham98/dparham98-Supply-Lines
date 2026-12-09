"""Stage 2 for Forge.blend: Idle, Research, Build, Die, and forge_death_fx Death clips.

  blender Forge.blend --background --python animate_forge.py

Every part is keyed in every clip at 24 fps as per-object NLA tracks.
Die is pushed last, so frame 0 (the exported rest pose) is the finished building.
In the game scripts/components/research_rig.gd plays them:
  Idle      4 s loop: calm coal brazier embers, slow reactor core rotation, 2 light smoke puffs.
  Research  4 s loop: roaring coal brazier, rapid sintering reactor core spin, pulsing plasma
            column, pumping Art Deco blast-tower thermal dampers, chimney flare, heavy smoke.
  Build     4.2 s, scrubbed by construction progress (production_rig.gd show_construction).
  Die       2.7 s, with forge_death_fx on the same timeline.
"""
import bpy
import importlib
import os
import random
import sys
from math import cos, pi, radians, sin
from mathutils import Matrix, Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.environ.get("SL_BUILDING_KIT") or os.path.normpath(os.path.join(HERE, "..", "..", "Foundry", "build"))
sys.path.insert(0, KIT)
import building_kit
importlib.reload(building_kit)
from building_kit import *  # noqa: F401,F403

random.seed(31)
scene = bpy.context.scene
scene.render.fps = FPS
for c in bpy.context.view_layer.layer_collection.children:
    c.exclude = False
scene.frame_set(0)
clear_animation()

PARTS = [o for o in bpy.data.collections["forge"].all_objects]
HOME = {o.name: o.matrix_basis.copy() for o in PARTS + list(bpy.data.collections["forge_death_fx"].all_objects)}


def hidden(name):
    return Tm(HOME[name].translation) @ Sc(NIL)


def home(name):
    return lambda t: HOME[name]


def puff(name, phase, period, rise, s0, s1):
    """A smoke puff on a loop: rises `rise` and swells s0 -> s1 over each period, gone at both ends."""
    def fn(t):
        u = (t / period + phase) % 1.0
        s = (s0 + (s1 - s0) * u) * ramp(u, 0.0, 0.15) * (1 - ramp(u, 0.75, 1.0))
        drift = V((0.35 * u, 0.22 * u, rise * u))
        return Tm(HOME[name].translation + drift) @ Sc(ONE * max(s, 0.001))
    return fn


SMOKE = ["smoke_%d" % (k + 1) for k in range(8)]
QUIET = SMOKE + ["reactor_pulse"]


def clip(name, frames, fns):
    """Bakes `fns` (part name -> fn(t)) and holds every other part still; QUIET parts are hidden."""
    for o in PARTS:
        fn = fns.get(o.name)
        if fn is None:
            fn = (lambda t, n=o.name: hidden(n)) if o.name in QUIET else home(o.name)
        bake(o, name, frames, fn)


# ================================================================= Idle (4 s loop)
IDLE = 96
LOOP = IDLE / FPS
idle = {
    "brazier_fire": lambda t: HOME["brazier_fire"] @ Sc((0.78, 0.78, 0.55 + 0.10 * sin(2 * pi * t / LOOP * 3))),
    "chimney_glow": lambda t: HOME["chimney_glow"] @ Sc((0.80, 0.80, 0.50 + 0.08 * sin(2 * pi * t / LOOP * 2))),
    "reactor_core": lambda t: HOME["reactor_core"] @ Rz(2 * pi * t / LOOP),
}
for k in range(2):
    idle[SMOKE[k]] = puff(SMOKE[k], k / 2.0, LOOP, 1.45, 0.30, 0.78)
clip("Idle", IDLE, idle)

# ================================================================= Research (4 s loop)
RES = 96


def pulse_wave(t):
    """Crisp rhythmic sintering surge every 1.0 s (peaks sharply around 0.98 s, low around 0.55 s)."""
    u = t % 1.0
    return 0.5 + 0.5 * cos(2 * pi * (u - 0.96))


research = {
    "reactor_core": lambda t: HOME["reactor_core"]
    @ Tm(V((0.0, 0.0, 0.10 * pulse_wave(t))))
    @ Rz(2 * pi * (t / LOOP) * 4.0),
    "reactor_pulse": lambda t: HOME["reactor_pulse"]
    @ Rz(2 * pi * (t / LOOP) * -6.0)
    @ Sc((0.88 + 0.16 * pulse_wave(t), 0.88 + 0.16 * pulse_wave(t), 0.72 + 0.48 * pulse_wave(t))),
    "tower_damper_L": lambda t: HOME["tower_damper_L"] @ Ry(radians(-28.0 * pulse_wave(t))),
    "tower_damper_R": lambda t: HOME["tower_damper_R"] @ Ry(radians(28.0 * pulse_wave(t))),
    "brazier_fire": lambda t: HOME["brazier_fire"]
    @ Rz(sin(2 * pi * t * 2.0) * 0.25)
    @ Sc((1.22 + 0.14 * pulse_wave(t), 1.22 + 0.14 * pulse_wave(t), 1.18 + 0.45 * pulse_wave(t))),
    "chimney_glow": lambda t: HOME["chimney_glow"]
    @ Sc((1.15 + 0.15 * pulse_wave(t), 1.15 + 0.15 * pulse_wave(t), 1.05 + 0.65 * pulse_wave(t))),
}
for k in range(8):
    research[SMOKE[k]] = puff(SMOKE[k], k / 8.0, LOOP / 2.0, 2.55, 0.52, 1.55)
clip("Research", RES, research)

# ================================================================= Build (scrubbed by construction progress)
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


def lower(name, a, b, land, drop):
    def fn(t):
        p = t / BT
        k = lin(p, a, b)
        if k <= 0:
            return hidden(name)
        return Tm(Z * drop * (1.0 - ramp(p, b, land))) @ HOME[name] @ Sc(ONE * sm(k))
    return fn


build = {
    "plinth": grow_z("plinth", 0.00, 0.14),
    "hall_body": grow_z("hall_body", 0.10, 0.48),
    "blast_tower": grow_z("blast_tower", 0.22, 0.64),
    "reactor_turret": grow_z("reactor_turret", 0.36, 0.68),
    "reactor_core": lower("reactor_core", 0.60, 0.70, 0.80, 0.90),
    "tower_damper_L": pop("tower_damper_L", 0.66, 0.78),
    "tower_damper_R": pop("tower_damper_R", 0.68, 0.80),
    "dragon_statue_L": lower("dragon_statue_L", 0.72, 0.82, 0.92, 0.75),
    "dragon_statue_R": lower("dragon_statue_R", 0.75, 0.85, 0.95, 0.75),
    "ordnance_crates": pop("ordnance_crates", 0.80, 0.92),
    "brazier_fire": pop("brazier_fire", 0.86, 0.96),
    "chimney_glow": pop("chimney_glow", 0.88, 0.98),
}
clip("Build", BUILD, build)

# ================================================================= Die (2.7 s) and its effects
DIE = 64
SINK0, SINK1, SINK = 1.8, 2.62, 5.0


def sink(t):
    return -SINK * ramp(t, SINK0, SINK1)


def wreck(name, t0, t1, d_loc, d_rot):
    def fn(t):
        k = ramp(t, t0, t1)
        R = Matrix.Identity(4).lerp(d_rot, k)
        return Tm(V(d_loc) * k + Z * sink(t)) @ HOME[name] @ R
    return fn


def gone(name, at):
    return lambda t: hidden(name) if t > at else HOME[name]


die = {
    "plinth": lambda t: Tm(Z * (sink(t) - 0.08 * ramp(t, 0.2, 1.0))) @ HOME["plinth"],
    "hall_body": wreck("hall_body", 0.15, 0.95, (0.15, 0.10, -1.2), Rx(radians(-10)) @ Ry(radians(6))),
    "blast_tower": wreck("blast_tower", 0.18, 1.15, (-0.35, 0.25, -0.7), Ry(radians(-14)) @ Rx(radians(8))),
    "reactor_turret": wreck("reactor_turret", 0.12, 0.88, (0.30, -0.15, -0.9), Ry(radians(15)) @ Rx(radians(-9))),
    "reactor_core": wreck("reactor_core", 0.08, 0.65, (0.45, -0.35, -1.3), Rx(radians(-38)) @ Rz(radians(65))),
    "tower_damper_L": wreck("tower_damper_L", 0.10, 0.70, (-0.55, 0.10, -1.8), Ry(radians(-65))),
    "tower_damper_R": wreck("tower_damper_R", 0.12, 0.72, (0.45, 0.15, -1.6), Ry(radians(55))),
    "dragon_statue_L": wreck("dragon_statue_L", 0.10, 0.78, (-0.32, -0.35, -0.15), Rx(radians(-72)) @ Ry(radians(-22))),
    "dragon_statue_R": wreck("dragon_statue_R", 0.14, 0.82, (0.34, -0.35, -0.15), Rx(radians(-68)) @ Ry(radians(24))),
    "ordnance_crates": wreck("ordnance_crates", 0.12, 0.68, (0.35, -0.30, -0.12), Rz(radians(35)) @ Rx(radians(-25))),
    "brazier_fire": gone("brazier_fire", 0.45),
    "chimney_glow": gone("chimney_glow", 0.40),
}
clip("Die", DIE, die)

# Death effects on Die's timeline
FXO = list(bpy.data.collections["forge_death_fx"].all_objects)
G = 9.8
for o in FXO:
    n = o.name
    h = HOME[n]
    if n == "Flash_Forge":
        fn = lambda t, h=h: h @ Sc(ONE * (ramp(t, 0.0, 0.05) * (1 - ramp(t, 0.1, 0.45)) * 2.6 + 0.001))
    elif n.startswith("fx_fire"):
        late = random.uniform(0.0, 0.5)
        fn = lambda t, h=h, late=late: Tm(Z * 1.2 * ramp(t, late, late + 1.5)) @ h @ Sc(
            ONE * (ramp(t, late, late + 0.25) * (1 - ramp(t, late + 1.1, late + 1.9)) * 1.3 + 0.001))
    elif n.startswith("fx_smoke"):
        late = random.uniform(0.1, 0.8)
        fn = lambda t, h=h, late=late: Tm(V((0.4, 0.3, 2.5)) * ramp(t, late, DIE / FPS)) @ h @ Sc(
            ONE * (ramp(t, late, late + 0.6) * (1 - ramp(t, 2.2, DIE / FPS)) * 2.0 + 0.001))
    elif n.startswith("fx_debris"):
        a = random.uniform(0, 2 * pi)
        vr, vz = random.uniform(2.5, 5.0), random.uniform(3.5, 7.0)
        spin = V((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1))).normalized()

        def fn(t, h=h, a=a, vr=vr, vz=vz, spin=spin):
            z = max(-1.5, vz * t - 0.5 * G * t * t)
            land = min(t, 2 * vz / G)
            q = Matrix.Rotation(10 * land, 4, spin)
            return Tm(V((cos(a) * vr * land, sin(a) * vr * land, z))) @ h @ q @ Sc(ONE * (1 - ramp(t, 2.2, DIE / FPS) + 0.001))
    else:
        fn = lambda t, h=h: h
    bake(o, "Death", DIE, fn)

bpy.context.view_layer.layer_collection.children["forge_death_fx"].exclude = True
scene.frame_start, scene.frame_end = 0, DIE
scene.frame_set(0)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_mainfile()
print("SAVED clips Idle", IDLE, "Research", RES, "Build", BUILD, "Die", DIE)
