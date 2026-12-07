"""Stage 2 for Railhead.blend: the clips Idle, Run, Build and Die, and the railhead_death_fx Death clip.

  blender Railhead.blend --background --python-exit-code 1 --python animate_railhead.py

Clears any prior animation so it can be re-run cleanly. Every part is keyed in every clip at 24 fps
as per-object NLA tracks starting on frame 0. Die is pushed last so frame 0 (rest pose) is the finished building.

In the game scripts/components/generator_rig.gd plays them:
  Idle      4 s loop: pennant flutters gently, crane hook sways softly, lantern drifts subtly in the breeze.
  Run       4 s loop (while a train is docked at the Railhead): jib crane swivels smoothly between the
            canvas bales and the track side while raising and lowering its hook, pennant stirs briskly,
            and the station signal lantern bobs slightly.
  Build     4.2 s, scrubbed by construction progress (construction_plan.gd -> show_construction).
  Die       2.7 s, with railhead_death_fx playing Death on the same timeline.
"""
import bpy
import os
import sys
import random
from math import sin, cos, radians, pi
from mathutils import Vector as V, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.environ.get("SL_BUILDING_KIT") or os.path.normpath(os.path.join(HERE, "..", "..", "Foundry", "build"))
sys.path.insert(0, KIT)
import importlib
import building_kit
importlib.reload(building_kit)
from building_kit import *  # noqa: F401,F403

random.seed(73)
scene = bpy.context.scene
scene.render.fps = FPS
for c in bpy.context.view_layer.layer_collection.children:
    c.exclude = False
scene.frame_set(0)
clear_animation()

PARTS = [o for o in bpy.data.collections["railhead"].all_objects]
FXO = list(bpy.data.collections["railhead_death_fx"].all_objects)
HOME = {}
for o in PARTS + FXO:
    loc, rot, _sc = o.matrix_basis.decompose()
    HOME[o.name] = Matrix.Translation(loc) @ rot.to_matrix().to_4x4()
    o.matrix_basis = HOME[o.name].copy()


def hidden(name):
    return Tm(HOME[name].translation) @ Sc(NIL)


def home(name):
    return lambda t: HOME[name]


def clip(name, frames, fns, default=None):
    """Bakes `fns` (part name -> fn(t)) and holds every other part still."""
    for o in PARTS:
        fn = fns.get(o.name)
        if fn is None and default is not None:
            fn = default(o)
        if fn is None:
            fn = home(o.name)
        bake(o, name, frames, fn)


def flutter(name, phase, amp_z, amp_y):
    """Whole-cycle breeze flutter about the pennant hinge so 4 s loops meet seamlessly."""
    return lambda t: HOME[name] @ Rz(amp_z * sin(2 * pi * (t / 2.0 + phase))) @ Ry(amp_y * sin(2 * pi * (t / 4.0 + phase + 0.25)))


def sway(name, phase, amp_x, amp_y, cycles=1):
    """Gentle pendulum sway about a hanger pivot."""
    return lambda t: HOME[name] @ Rx(amp_x * sin(2 * pi * (cycles * t / 4.0 + phase))) @ Ry(amp_y * cos(2 * pi * (cycles * t / 4.0 + phase)))


# ================================================================= Idle (4 s loop)
IDLE = 96
idle = {
    "pennant": flutter("pennant", 0.0, radians(8.5), radians(4.0)),
    "signal_lantern": sway("signal_lantern", 0.15, radians(2.4), radians(1.8), 1),
    "crane_hook": sway("crane_hook", 0.4, radians(3.2), radians(2.2), 1),
}
clip("Idle", IDLE, idle)

# ================================================================= Run (4 s loop — train docked at Railhead)
RUN = 96


def crane_swing(t):
    """Smooth jib slew: swings 24 deg toward the front track edge and back over 4 s."""
    return radians(-26.0) * (0.5 - 0.5 * cos(2 * pi * t / 4.0))


def boom_luff(t):
    """Slight luffing lift as the jib swings out toward the track."""
    return radians(-7.5) * (0.5 - 0.5 * cos(2 * pi * t / 4.0))


def hook_hoist(t):
    """Counter-rotates the boom luff so the cable stays plumb while hoisting up/down 0.14 m."""
    luff = boom_luff(t)
    lift = 0.14 * (0.5 - 0.5 * cos(2 * pi * t / 2.0))
    pend = radians(4.5) * sin(2 * pi * t / 4.0)
    return HOME["crane_hook"] @ Ry(-luff) @ Rx(pend) @ Tm(V((0, 0, lift)))


run = {
    "crane_turret": lambda t: HOME["crane_turret"] @ Rz(crane_swing(t)),
    "crane_boom": lambda t: HOME["crane_boom"] @ Ry(boom_luff(t)),
    "crane_hook": hook_hoist,
    "pennant": flutter("pennant", 0.0, radians(11.0), radians(5.0)),
    "signal_lantern": sway("signal_lantern", 0.0, radians(3.6), radians(2.6), 2),
}
clip("Run", RUN, run)

# ================================================================= Build (4.2 s, scrubbed by construction progress)
BUILD = 100
BT = BUILD / FPS


def grow_z(name, a, b):
    def fn(t):
        k = lin(t / BT, a, b)
        return hidden(name) if k <= 0 else HOME[name] @ Sc((1, 1, max(sm(k), 0.001)))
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
    "plinth": grow_z("plinth", 0.00, 0.18),
    "shelter_frame": grow_z("shelter_frame", 0.16, 0.46),
    "signal_mast": grow_z("signal_mast", 0.24, 0.56),
    "canopy": lower("canopy", 0.44, 0.56, 0.68, 0.85),
    "crane_base": grow_z("crane_base", 0.52, 0.64),
    "crane_turret": pop("crane_turret", 0.60, 0.72),
    "crane_boom": pop("crane_boom", 0.66, 0.78),
    "crane_hook": pop("crane_hook", 0.74, 0.84),
    "signal_lantern": pop("signal_lantern", 0.70, 0.80),
    "pennant": pop("pennant", 0.76, 0.86),
    "cargo_crates": pop("cargo_crates", 0.80, 0.94),
    "cargo_bales": pop("cargo_bales", 0.86, 1.00),
}
clip("Build", BUILD, build)

# ================================================================= Die (2.7 s) & Death FX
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


def wreck_child(name, t0, t1, d_loc, d_rot):
    """Child part wreck transform (parent already carries sink)."""
    def fn(t):
        k = ramp(t, t0, t1)
        R = Matrix.Identity(4).lerp(d_rot, k)
        return Tm(V(d_loc) * k) @ HOME[name] @ R
    return fn


def gone(name, at):
    return lambda t: hidden(name) if t > at else HOME[name]


die = {
    "plinth": lambda t: Tm(Z * (sink(t) - 0.06 * ramp(t, 0.2, 1.0))) @ HOME["plinth"],
    "shelter_frame": wreck("shelter_frame", 0.08, 0.72, (0.08, -0.18, -1.45), Rx(radians(-20)) @ Ry(radians(8))),
    "canopy": wreck("canopy", 0.06, 0.74, (0.12, -0.36, -1.28), Rx(radians(-18)) @ Ry(radians(10))),
    "signal_mast": wreck("signal_mast", 0.10, 0.95, (0.18, -0.06, -0.15), Ry(radians(74)) @ Rx(radians(-14))),
    "signal_lantern": gone("signal_lantern", 0.42),
    "pennant": gone("pennant", 0.55),
    "crane_base": wreck("crane_base", 0.18, 0.85, (-0.12, -0.14, -0.12), Ry(radians(-18)) @ Rx(radians(12))),
    "crane_turret": wreck_child("crane_turret", 0.12, 0.78, (0.0, 0.0, -0.05), Rz(radians(35))),
    "crane_boom": wreck_child("crane_boom", 0.14, 0.72, (0.0, 0.0, 0.0), Ry(radians(54))),
    "crane_hook": gone("crane_hook", 0.55),
    "cargo_crates": wreck("cargo_crates", 0.18, 0.85, (0.28, 0.20, -0.10), Rx(radians(24)) @ Rz(radians(-28))),
    "cargo_bales": wreck("cargo_bales", 0.14, 0.76, (-0.22, -0.28, -0.08), Ry(radians(-26)) @ Rz(radians(22))),
}


def die_default(o):
    if o.parent is not None and o.parent.name != "railhead_root":
        return home(o.name)
    if o.name == "railhead_root":
        return home(o.name)
    return lambda t, n=o.name: Tm(Z * sink(t)) @ HOME[n]


clip("Die", DIE, die, die_default)

# Death effects on Die's exact timeline
G = 9.8
for o in FXO:
    n = o.name
    h = HOME[n]
    if n == "Flash_Railhead":
        fn = lambda t, h=h: h @ Sc(ONE * (ramp(t, 0.0, 0.05) * (1.0 - ramp(t, 0.10, 0.42)) * 2.2 + 0.001))
    elif n.startswith("fx_fire"):
        late = random.uniform(0.0, 0.45)
        fn = lambda t, h=h, late=late: Tm(Z * 1.2 * ramp(t, late, late + 1.4)) @ h @ Sc(
            ONE * (ramp(t, late, late + 0.24) * (1.0 - ramp(t, late + 1.0, late + 1.85)) * 1.35 + 0.001))
    elif n.startswith("fx_smoke"):
        late = random.uniform(0.1, 0.75)
        fn = lambda t, h=h, late=late: Tm(V((0.32, 0.22, 2.4)) * ramp(t, late, DIE / FPS)) @ h @ Sc(
            ONE * (ramp(t, late, late + 0.55) * (1.0 - ramp(t, 2.2, DIE / FPS)) * 1.65 + 0.001))
    elif n.startswith("fx_debris"):
        a = random.uniform(0, 2 * pi)
        vr, vz = random.uniform(2.0, 4.6), random.uniform(3.2, 6.8)
        spin = V((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1))).normalized()

        def fn(t, h=h, a=a, vr=vr, vz=vz, spin=spin):
            z = max(-1.5, vz * t - 0.5 * G * t * t)
            land = min(t, 2 * vz / G)
            q = Matrix.Rotation(9 * land, 4, spin)
            return Tm(V((cos(a) * vr * land, sin(a) * vr * land, z))) @ h @ q @ Sc(ONE * (1.0 - ramp(t, 2.2, DIE / FPS) + 0.001))
    else:
        fn = lambda t, h=h: h
    bake(o, "Death", DIE, fn)

bpy.context.view_layer.layer_collection.children["railhead_death_fx"].exclude = True
scene.frame_start, scene.frame_end = 0, DIE
scene.frame_set(0)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_mainfile()
print("SAVED clips Idle", IDLE, "Run", RUN, "Build", BUILD, "Die", DIE)
