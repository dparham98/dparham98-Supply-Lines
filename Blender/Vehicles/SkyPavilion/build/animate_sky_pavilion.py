"""Stage 2 for SkyPavilion.blend: the NLA clips and the sky_pavilion_death_fx collection.

  blender SkyPavilion.blend --background --python-exit-code 1 --python animate_sky_pavilion.py

Run right after build_sky_pavilion.py. scripts/components/character_animator.gd and scripts/gameplay/sky_pavilion.gd
play the clips:
  Rest     3 s loop. Hovering on its three fans, the pylons down and their legs out, the cargo clamped.
  Run      1.5 s loop. Flying: nose down, the wing fans tilted forward, the pylons folded along the hull.
  Land     3.5 s, once. Over its site: the fans swing up, it flares, each pylon swings down and its leg runs out.
           Ends in Rest's first frame, so Rest carries on while it sinks to the ground.
  Deliver  3.5 s, once, from touchdown. The legs take the weight, the clamps open, and the four winches lower the
           cargo to the ground. The game sets the build site down when it ends.
  Depart   8 s, once, on the model alone. Its first frame is Deliver's last; from the second the cargo is gone (it
           is the site now). The hooks let go and wind in, the clamps close, the fans run up, it lifts, folds its
           pylons, tilts its fans and flies off ahead, climbing. It is small and far away when it ends.
  Die      2.3 s. A fan fails, it rolls over and falls, and the cargo breaks loose.
"""
import bpy
import importlib
import os
import random
import sys
from math import cos, pi, radians, sin
from mathutils import Quaternion, Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get("SL_BUILDING_KIT") or os.path.normpath(
    os.path.join(HERE, "..", "..", "..", "Buildings", "Foundry", "build")))
import building_kit

importlib.reload(building_kit)
from building_kit import FPS, NIL, ONE, Rx, Ry, Rz, Sc, Tm, bake, clear_animation, lin, push, ramp, sm

FX_COLL = "sky_pavilion_death_fx"
random.seed(77)
X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
scene = bpy.context.scene
scene.render.fps = FPS
scene.render.fps_base = 1
scene.frame_set(0)
for child in bpy.context.view_layer.layer_collection.children:
    child.exclude = False
clear_animation()
old = bpy.data.collections.get(FX_COLL)
if old:
    for ob in list(old.objects):
        bpy.data.objects.remove(ob)
    bpy.data.collections.remove(old)
for mat in list(bpy.data.materials):
    if mat.name.startswith("sp_fx_"):
        bpy.data.materials.remove(mat)
bpy.context.view_layer.update()
OB = bpy.data.objects
HOME = {o.name: o.matrix_basis.copy() for o in OB}
TAGS = ("FL", "FR", "BL", "BR")
FOLD = {"FL": 1, "FR": 1, "BL": -1, "BR": -1}        # Rx sign that lays a pylon along the hull, foot to the middle
SIDE = {"FL": -1, "FR": 1, "BL": -1, "BR": 1}
CARRY = 0.90                                          # build_sky_pavilion.py's: how far the cargo is lowered
LEG_TRAVEL = 1.50                                     # how far a leg slides up into its sleeve
TILT = radians(78)                                    # the wing fans in flight
ANIMATED = ["airframe_root", "wing_L", "wing_R", "nacelle_L", "nacelle_R", "fan_L", "fan_R", "fan_T", "cargo"] \
    + [k + "_" + t for k in ("pylon", "leg", "clamp", "cable", "hook") for t in TAGS]


def every(clip, frames, fns):
    """Keys every animated object for a clip, so no clip leaves another's pose behind."""
    for name in ANIMATED:
        bake(OB[name], clip, frames, fns.get(name, lambda t, n=name: HOME[n]))


def turns(rps, frames):
    """A fan's angle at each time, from its speed in turns a second (a number or a function of time)."""
    table = [0.0]
    for f in range(frames * 10):
        t = f / (FPS * 10)
        table.append(table[-1] + (rps(t) if callable(rps) else rps) * 2 * pi / (FPS * 10))
    return lambda t: table[min(len(table) - 1, int(round(t * FPS * 10)))]


def fans(fns, frames, wing, tail=None, left=None):
    a, b, c = turns(left if left is not None else wing, frames), turns(wing, frames), turns(tail if tail is not None else wing, frames)
    fns["fan_L"] = lambda t: HOME["fan_L"] @ Rz(a(t))
    fns["fan_R"] = lambda t: HOME["fan_R"] @ Rz(-b(t))
    fns["fan_T"] = lambda t: HOME["fan_T"] @ Rz(2.0 * c(t))


def pylon(tag, fold):
    return HOME["pylon_" + tag] @ Rx(FOLD[tag] * radians(90) * fold)


def leg(tag, up, lift=0.0):
    return HOME["leg_" + tag] @ Tm(Z * (LEG_TRAVEL * up + lift))


def clamp(tag, k):
    return HOME["clamp_" + tag] @ Ry(-SIDE[tag] * radians(55) * k)


def line(fns, drop):
    """Cargo, hooks and cables for a cargo hanging `drop(t)` below where it is clamped."""
    fns["cargo"] = lambda t: Tm(-Z * drop(t)) @ HOME["cargo"]
    for tag in TAGS:
        fns["hook_" + tag] = lambda t, tag=tag: Tm(-Z * drop(t)) @ HOME["hook_" + tag]
        fns["cable_" + tag] = lambda t, tag=tag: HOME["cable_" + tag] @ Sc((1, 1, max(0.02, drop(t) - 0.14)))


def wind_in(fns, pay):
    """Hooks and cables alone, `pay(t)` below the winch."""
    for tag in TAGS:
        fns["hook_" + tag] = lambda t, tag=tag: Tm(-Z * pay(t)) @ HOME["hook_" + tag]
        fns["cable_" + tag] = lambda t, tag=tag: HOME["cable_" + tag] @ Sc((1, 1, max(0.02, pay(t) - 0.14)))


# ----------------------------------------------------------------- Rest: hovering, pylons down
N = 72
D = N / FPS
fns = {
    "airframe_root": lambda t: Tm(Z * (0.06 * sin(2 * pi * t / D))) @ HOME["airframe_root"] @ Ry(radians(0.8) * sin(2 * pi * t / D)),
}
for w, s in (("wing_L", 1), ("wing_R", -1)):
    fns[w] = lambda t, w=w, s=s: HOME[w] @ Ry(s * radians(0.8) * sin(4 * pi * t / D))
fans(fns, N, 2.0)
every("Rest", N, fns)

# ----------------------------------------------------------------- Run: flying, pylons folded, wing fans forward
N = 36
D = N / FPS
fns = {
    "airframe_root": lambda t: Tm(Z * (0.04 * sin(2 * pi * t / D))) @ HOME["airframe_root"] @ Rx(radians(4.5 + 0.6 * sin(2 * pi * t / D))),
    "nacelle_L": lambda t: HOME["nacelle_L"] @ Rx(TILT),
    "nacelle_R": lambda t: HOME["nacelle_R"] @ Rx(TILT),
}
for tag in TAGS:
    fns["pylon_" + tag] = lambda t, tag=tag: pylon(tag, 1.0)
    fns["leg_" + tag] = lambda t, tag=tag: leg(tag, 1.0)
fans(fns, N, 10.0 / 3.0)
every("Run", N, fns)

# ----------------------------------------------------------------- Land: fans up, flare, pylons down, legs out
N = 84
D = N / FPS
SWING = {"FL": 0.45, "FR": 0.65, "BL": 0.85, "BR": 1.05}          # when each pylon begins to swing down


def swing(t, t0):
    """1 while folded, 0 once down: a one-second swing that overshoots a little and settles."""
    k = ramp(t, t0, t0 + 1.0)
    return (1.0 - k) - 0.06 * sin(pi * k) * k


def run_out(t, t0):
    """1 while the leg is in, 0 once it is out and locked, with a small check at the end of its travel."""
    k = ramp(t, t0 + 0.85, t0 + 2.0)
    return (1.0 - k) + 0.02 * sin(pi * lin(t, t0 + 1.9, t0 + 2.3))


tilt = lambda t: TILT * (1.0 - ramp(t, 0.0, 1.4))
fns = {
    "airframe_root": lambda t: Tm(Z * (0.10 * sin(pi * ramp(t, 0.0, D)))) @ HOME["airframe_root"]
    @ Rx(radians(4.5) * (1.0 - ramp(t, 0.0, 0.9)) - radians(6.5) * sin(pi * ramp(t, 0.3, 2.6))),
    "nacelle_L": lambda t: HOME["nacelle_L"] @ Rx(tilt(t)),
    "nacelle_R": lambda t: HOME["nacelle_R"] @ Rx(tilt(t)),
}
for tag in TAGS:
    fns["pylon_" + tag] = lambda t, tag=tag: pylon(tag, swing(t, SWING[tag]))
    fns["leg_" + tag] = lambda t, tag=tag: leg(tag, run_out(t, SWING[tag]))
fans(fns, N, lambda t: 10.0 / 3.0 + (2.6 - 10.0 / 3.0) * ramp(t, 0.0, 1.5) + (2.0 - 2.6) * ramp(t, 2.6, D))
every("Land", N, fns)

# ----------------------------------------------------------------- Deliver: on its legs, it lowers the cargo to the ground
N_DELIVER = 84
D_DELIVER = N_DELIVER / FPS
OPEN = (0.55, 0.95)                    # the clamps let go
LOWER = (1.00, 2.75)                   # the winches pay out
SETTLE = 0.04                          # how far the hull rises on its legs once the load is off


def squat(t):
    """The hull on its legs: it sinks as they take the weight at touchdown, and rises a little once the cargo is down."""
    return -0.11 * sin(pi * lin(t, 0.0, 0.55)) * (1.0 - 0.35 * lin(t, 0.0, 0.55)) + SETTLE * ramp(t, LOWER[1], LOWER[1] + 0.35)


def lowered(t):
    """How far the cargo hangs below its clamps: paid out at a steady rate, slowed for the last hand's breadth."""
    k = lin(t, *LOWER)
    return CARRY * (0.92 * sm(min(1.0, k / 0.86)) + 0.08 * sm(max(0.0, (k - 0.86) / 0.14)))


def deliver_drop(t):
    # Once it is on the ground the cargo stays there while the hull rises off its springs.
    return lowered(t) + SETTLE * ramp(t, LOWER[1], LOWER[1] + 0.35)


fns = {"airframe_root": lambda t: Tm(Z * squat(t)) @ HOME["airframe_root"]}
for tag in TAGS:
    fns["leg_" + tag] = lambda t, tag=tag: leg(tag, 0.0, -squat(t))
    fns["clamp_" + tag] = lambda t, tag=tag: clamp(tag, ramp(t, *OPEN))
line(fns, deliver_drop)
fans(fns, N_DELIVER, lambda t: 2.0 + (1.1 - 2.0) * ramp(t, 0.1, 1.2))
every("Deliver", N_DELIVER, fns)

# ----------------------------------------------------------------- Die: a fan fails, it rolls over and falls
N = 56


def drop(t):
    return -13.5 * ramp(t, 0.35, 2.25)


fns = {
    "airframe_root": lambda t: Tm(Z * drop(t) - X * (1.1 * ramp(t, 0.2, 2.1))) @ HOME["airframe_root"]
    @ Rx(radians(4.5 + 30.0 * ramp(t, 0.15, 1.8))) @ Ry(-radians(52.0) * ramp(t, 0.08, 1.6)),
    "nacelle_L": lambda t: HOME["nacelle_L"] @ Rx(TILT - radians(40.0) * ramp(t, 0.1, 0.7)),
    "nacelle_R": lambda t: HOME["nacelle_R"] @ Rx(TILT),
    "cargo": lambda t: Tm(-Z * (2.4 * ramp(t, 0.45, 1.9)) + X * (0.8 * ramp(t, 0.45, 1.9))) @ HOME["cargo"]
    @ Ry(radians(38.0) * ramp(t, 0.45, 2.0)) @ Rx(radians(-16.0) * ramp(t, 0.5, 2.0)),
}
for tag in TAGS:
    fns["pylon_" + tag] = lambda t, tag=tag: pylon(tag, 1.0 - (0.55 if tag in ("FL", "BL") else 0.0) * ramp(t, 0.5, 1.3))
    fns["leg_" + tag] = lambda t, tag=tag: leg(tag, 1.0)
    fns["clamp_" + tag] = lambda t, tag=tag: clamp(tag, ramp(t, 0.35, 0.55))
fans(fns, N, 10.0 / 3.0, left=lambda t: (10.0 / 3.0) * (1.0 - ramp(t, 0.0, 0.5)))
every("Die", N, fns)

# Depart is keyed last: its first frame (standing, legs out, cargo on the ground) is the pose the exporter paints.
# ----------------------------------------------------------------- Depart: it lets go, winds in and flies away
N = 192
D = N / FPS
LIFT = 1.9                             # when the feet leave the ground


def climb(t):
    """Height gained: up to a steady 7 m a second."""
    u = max(0.0, t - LIFT)
    return 0.5 * 2.4 * min(u, 2.9) ** 2 + 6.96 * max(0.0, u - 2.9)


def ahead(t):
    u = max(0.0, t - 2.9)
    return 0.5 * 7.0 * u * u


def pay(t):
    # The hooks unlatch and drop a touch, then the winches wind them home.
    return (CARRY + SETTLE) * (1.0 - ramp(t, 0.55, 1.55)) + 0.03 * sin(pi * lin(t, 0.15, 0.55))


tilt2 = lambda t: TILT * ramp(t, 2.9, 4.6)
fns = {
    "airframe_root": lambda t: Tm(Z * (SETTLE * (1.0 - lin(t, LIFT - 0.3, LIFT)) + climb(t)) - Y * ahead(t)) @ HOME["airframe_root"]
    @ Rx(-radians(5.0) * sin(pi * lin(t, LIFT, 3.4)) + radians(7.0) * ramp(t, 3.0, 4.8))
    @ Sc(ONE.lerp(NIL, ramp(t, D - 1.0, D))),
    # Whole on frame 0, which is the pose the exporter paints the model in; the game starts a frame in.
    "cargo": lambda t: Tm(-Z * (CARRY + SETTLE)) @ HOME["cargo"] @ Sc(ONE if t < 0.5 / FPS else NIL),
    "nacelle_L": lambda t: HOME["nacelle_L"] @ Rx(tilt2(t)),
    "nacelle_R": lambda t: HOME["nacelle_R"] @ Rx(tilt2(t)),
}
for tag in TAGS:
    fns["clamp_" + tag] = lambda t, tag=tag: clamp(tag, 1.0 - ramp(t, 1.45, 1.85))
    # The legs hang to their full length as the feet come off the ground, then run in; then the pylons fold.
    fns["leg_" + tag] = lambda t, tag=tag: leg(tag, ramp(t, 2.5, 3.5), -SETTLE * (1.0 - lin(t, LIFT - 0.3, LIFT)))
    fns["pylon_" + tag] = lambda t, tag=tag: pylon(tag, ramp(t, 3.4 + 0.12 * TAGS.index(tag), 4.4 + 0.12 * TAGS.index(tag)))
wind_in(fns, pay)
fans(fns, N, lambda t: 1.1 + (3.6 - 1.1) * ramp(t, 0.8, LIFT))
every("Depart", N, fns)

# ----------------------------------------------------------------- the death effects, track "Death"
import bmesh


def fx_mat(name, col, rough=0.75, emis=None, strength=0.0, met=0.0):
    m = bpy.data.materials.new("sp_fx_" + name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*col, 1.0)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = met
    if emis is not None:
        b.inputs["Emission Color"].default_value = (*emis, 1.0)
        b.inputs["Emission Strength"].default_value = strength
    return m


def fx_mesh(name, fn, mat):
    bm = bmesh.new()
    fn(bm)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    return me


from mathutils import Matrix

ME_FLASH = fx_mesh("sp_fx_flash", lambda bm: bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0),
                   fx_mat("flash", (1.0, 0.65, 0.20), 0.3, (1.0, 0.60, 0.16), 3.0))
ME_FLAME = fx_mesh("sp_fx_flame", lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.6, radius2=0.05, depth=1.5),
                   fx_mat("flame", (0.98, 0.36, 0.06), 0.4, (1.0, 0.38, 0.05), 2.8))
ME_SMOKE = fx_mesh("sp_fx_smoke", lambda bm: bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0),
                   fx_mat("smoke", (0.14, 0.14, 0.16), 0.95))
ME_PLATE = fx_mesh("sp_fx_plate", lambda bm: bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((0.5, 0.8, 0.07, 1))),
                   fx_mat("obsidian", (0.068, 0.078, 0.105), 0.4, met=0.5))
ME_IVORY = fx_mesh("sp_fx_oak", lambda bm: bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((0.2, 1.3, 0.2, 1))),
                   fx_mat("oak", (0.33, 0.20, 0.085), 0.7))
ME_GOLD = fx_mesh("sp_fx_gold", lambda bm: bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((0.1, 0.9, 0.1, 1))),
                  fx_mat("gold", (0.84, 0.64, 0.22), 0.25, met=0.85))
fx = bpy.data.collections.new(FX_COLL)
scene.collection.children.link(fx)
FXN = 64


def spawn(name, mesh, fn):
    ob = bpy.data.objects.new(name, mesh)
    fx.objects.link(ob)
    ob.rotation_mode = "QUATERNION"
    prev = None
    for f in range(FXN + 1):
        res = fn(f / FPS)
        if res is None:
            loc, q, sc = V((0, 0, -5)), Quaternion(), NIL
        else:
            loc, q, sc = res
            q = q or Quaternion()
            sc = V((max(sc, 0.001),) * 3) if not isinstance(sc, V) else V((max(sc.x, 0.001), max(sc.y, 0.001), max(sc.z, 0.001)))
        if prev is not None and prev.dot(q) < 0.0:
            q.negate()
        prev = q.copy()
        ob.location, ob.rotation_quaternion, ob.scale = loc, q, sc
        for path in ("location", "rotation_quaternion", "scale"):
            ob.keyframe_insert(path, frame=f)
    push(ob, "Death")
    ob.location, ob.scale = V((0, 0, 0)), ONE


def fade(t):
    return 1.0 - ramp(t, 1.65, 2.55)


spawn("Flash_Hull", ME_FLASH, lambda t: None if t < 0.04 or t > 0.48 else (V((-2.0, -0.1, 4.3)), None, 2.0 * sin(pi * (t - 0.04) / 0.44)))
for i, off in enumerate([V((-3.3, -0.1, 4.4)), V((-1.6, 0.2, 4.2)), V((0.2, 1.4, 4.2))]):
    w, h, fr, ph = random.uniform(0.35, 0.55), random.uniform(1.2, 1.8), random.uniform(10, 16), random.uniform(0, 6)

    def flame(t, o=off, w=w, h=h, fr=fr, ph=ph):
        b = ramp(t, 0.05, 0.30) * (1.0 - ramp(t, 1.0, 2.1))
        if b <= 0.01:
            return None
        return o + Z * (drop(t) * 0.45), Quaternion(Y, 0.15 * sin(t * fr + ph)), V((w * b, w * b, h * b * (0.8 + 0.2 * sin(t * fr + ph))))

    spawn("Fire_%02d" % (i + 1), ME_FLAME, flame)
for i in range(12):
    a, sp, vz = random.uniform(0, 2 * pi), random.uniform(1.6, 3.8), random.uniform(1.2, 3.5)
    p0 = V((random.uniform(-0.9, 0.9), random.uniform(-1.6, 1.6), random.uniform(2.2, 4.4)))
    spin = V((random.uniform(-7, 7), random.uniform(-7, 7), random.uniform(-7, 7))).normalized()
    size = random.uniform(0.8, 1.1)

    def debris(t, p0=p0, a=a, sp=sp, vz=vz, spin=spin, size=size):
        if t < 0.08 or t > 2.55:
            return None
        dt = t - 0.08
        return V((p0.x + cos(a) * sp * dt, p0.y + sin(a) * sp * dt, p0.z + vz * dt - 4.4 * dt * dt)), Quaternion(spin, dt * 5.5), fade(t) * size

    spawn("Debris_%02d" % (i + 1), (ME_PLATE, ME_IVORY, ME_GOLD)[i % 3], debris)
for i in range(9):
    te = 0.06 + 0.16 * i
    src = V((random.uniform(-3.3, -0.6), random.uniform(-1.0, 1.0), random.uniform(3.8, 4.6)))
    drift = V((random.uniform(-0.5, 0.5), random.uniform(-0.4, 0.4), random.uniform(1.8, 3.2)))
    size = random.uniform(0.65, 1.15)

    def smoke(t, te=te, src=src, drift=drift, size=size):
        if t < te or t > te + 1.6 or t > 2.60:
            return None
        k = (t - te) / 1.6
        return src + drift * k + Z * (drop(t) * 0.2), Quaternion(Z, k * 2.0 + te), size * (0.4 + 0.6 * sm(k * 1.8)) * (1.0 - ramp(k, 0.65, 1.0)) * fade(t)

    spawn("Smoke_%02d" % (i + 1), ME_SMOKE, smoke)

bpy.context.view_layer.layer_collection.children[FX_COLL].exclude = True
scene.frame_start = 0
scene.frame_end = 192
scene.frame_set(0)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_mainfile()
print("ANIMATED SkyPavilion.blend clips: Rest, Run, Land, Deliver, Depart, Die +", FX_COLL)
