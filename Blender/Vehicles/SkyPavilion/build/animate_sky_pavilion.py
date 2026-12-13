"""Stage 2 for SkyPavilion.blend: the NLA clips Rest, Run and Die, and the sky_pavilion_death_fx collection.

  blender SkyPavilion.blend --background --python-exit-code 1 --python animate_sky_pavilion.py

Run right after build_sky_pavilion.py. scripts/components/character_animator.gd plays the clips:
  Rest  3 s loop. It hovers with the four pylons swung down as legs. The game shows this while it comes down to land,
        so blending from Run is the unfolding.
  Run   1.5 s loop. Nose down in flight, the pylons folded aft and forward along the crown like tucked talons.
  Land  2.5 s, once. Over its site it flares and swings the pylons down one after another.
  Depart 2.75 s, once. Played on the model alone after the build site is set down: the crown and pylons are gone
        and the empty wyvern climbs away.
  Die   2.3 s. It banks, the wings fold up and it plunges out of the sky.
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
from building_kit import FPS, NIL, ONE, Rx, Ry, Rz, Sc, Tm, bake, clear_animation, push, ramp, sm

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
PYLONS = {"pylon_FL": 1, "pylon_FR": 1, "pylon_BL": -1, "pylon_BR": -1}     # the way each folds about X: fronts aft
WINGS = {"wing_L": 1, "wing_R": -1}                                          # Ry sign that lifts the tip
TUCK = radians(90)


def every(clip, frames, fns):
    """Keys every animated object for a clip, so no clip leaves another's pose behind."""
    for name in ("airframe_root", "hull", "crown", "lift_glow", "tail_lantern", *WINGS, *PYLONS):
        bake(OB[name], clip, frames, fns.get(name, lambda t, n=name: HOME[n]))


# ----------------------------------------------------------------- Rest: hovering, legs down
N = 72
D = N / FPS
fns = {
    "airframe_root": lambda t: Tm(Z * (0.07 * sin(2 * pi * t / D))) @ HOME["airframe_root"] @ Ry(radians(1.2) * sin(2 * pi * t / D)),
    "lift_glow": lambda t: HOME["lift_glow"] @ Sc((1.0, 1.0, 0.85 + 0.25 * sin(6 * pi * t / D))),
}
for w, s in WINGS.items():
    fns[w] = lambda t, w=w, s=s: HOME[w] @ Ry(s * radians(5.0 + 3.5 * sin(2 * pi * t / D)))
every("Rest", N, fns)

# ----------------------------------------------------------------- Run: flying, legs tucked
N = 36
D = N / FPS
fns = {
    "airframe_root": lambda t: Tm(Z * (0.05 * sin(2 * pi * t / D))) @ HOME["airframe_root"] @ Rx(radians(4.0 + 0.8 * sin(2 * pi * t / D))),
    "lift_glow": lambda t: HOME["lift_glow"] @ Sc((1.1, 1.1, 1.35 + 0.30 * sin(6 * pi * t / D))),
}
for w, s in WINGS.items():
    fns[w] = lambda t, w=w, s=s: HOME[w] @ Ry(s * radians(-2.0 + 2.5 * sin(2 * pi * t / D))) @ Rz(-s * radians(4.0))
for p, s in PYLONS.items():
    fns[p] = lambda t, p=p, s=s: HOME[p] @ Rx(s * TUCK)
every("Run", N, fns)

# ----------------------------------------------------------------- Die: banks, folds its wings and plunges
N = 56


def drop(t):
    return -13.5 * ramp(t, 0.35, 2.25)


fns = {
    "airframe_root": lambda t: Tm(Z * drop(t) + X * (0.9 * ramp(t, 0.2, 2.1))) @ HOME["airframe_root"]
    @ Rx(radians(34.0) * ramp(t, 0.15, 1.8)) @ Ry(radians(38.0) * ramp(t, 0.10, 1.7)),
    "crown": lambda t: Tm(-Z * (0.5 * ramp(t, 0.5, 1.6))) @ HOME["crown"] @ Rz(radians(24.0) * ramp(t, 0.4, 2.0)),
    "lift_glow": lambda t: HOME["lift_glow"] @ Sc(ONE.lerp(NIL, ramp(t, 0.05, 0.30))),
}
for w, s in WINGS.items():
    fns[w] = lambda t, w=w, s=s: HOME[w] @ Ry(s * radians(62.0) * ramp(t, 0.10, 1.10))
for p, s in PYLONS.items():
    fns[p] = lambda t, p=p, s=s: HOME[p] @ Rx(s * TUCK * (1.0 - ramp(t, 0.15, 0.9)) + radians(14.0) * sin(7.0 * t) * ramp(t, 0.6, 1.2))
every("Die", N, fns)

# ----------------------------------------------------------------- Land: over its site, it flares and swings its pylons down
# Starts in Run's pose and ends in Rest's first frame, so the game can go on to Rest while it sinks to the ground.
N = 60
D = N / FPS
ORDER = {"pylon_FL": 0.15, "pylon_FR": 0.40, "pylon_BL": 0.65, "pylon_BR": 0.90}        # when each begins to swing


def swing(t, t0):
    """1 while tucked, 0 once down: a 0.9 s swing that overshoots a little and settles."""
    k = ramp(t, t0, t0 + 0.9)
    return (1.0 - k) - 0.10 * sin(pi * k) * k


fns = {
    "airframe_root": lambda t: Tm(Z * (0.12 * sin(pi * ramp(t, 0.0, D)))) @ HOME["airframe_root"]
    @ Rx(radians(4.0) * (1.0 - ramp(t, 0.0, 0.8)) - radians(7.0) * sin(pi * ramp(t, 0.2, 2.2))),
    "lift_glow": lambda t: HOME["lift_glow"] @ Sc((1.0 + 0.25 * sin(pi * t / D), 1.0 + 0.25 * sin(pi * t / D),
                                                   1.2 + 0.9 * sin(pi * t / D) + (0.85 - 1.2) * ramp(t, D - 0.5, D))),
}
for w, s in WINGS.items():
    fns[w] = lambda t, w=w, s=s: HOME[w] @ Ry(s * radians(-2.0 + 7.0 * ramp(t, 0.0, D) + 16.0 * sin(pi * ramp(t, 0.1, D)))) \
        @ Rz(-s * radians(4.0) * (1.0 - ramp(t, 0.0, 1.0)))
for p, s in PYLONS.items():
    fns[p] = lambda t, p=p, s=s: HOME[p] @ Rx(s * TUCK * swing(t, ORDER[p]))
every("Land", N, fns)

# ----------------------------------------------------------------- Depart: the crown and pylons stay as the site, the wyvern leaves
# The game plays this on the model alone once the build site is down: the cargo is gone from the first frame, and
# the empty hull climbs away ahead and is gone.
N = 66
D = N / FPS


def away(t):
    k = ramp(t, 0.15, D)
    return Z * (15.0 * k * k) - Y * (16.0 * k * k)


fns = {
    "airframe_root": lambda t: Tm(away(t)) @ HOME["airframe_root"] @ Rx(-radians(16.0) * ramp(t, 0.1, 1.2))
    @ Sc(ONE.lerp(NIL, ramp(t, D - 0.6, D))),
    # Whole on frame 0, which is the pose the exporter bakes the painted material on; the game starts a frame in.
    "crown": lambda t: HOME["crown"] @ Sc(ONE if t < 0.5 / FPS else NIL),
    "lift_glow": lambda t: HOME["lift_glow"] @ Sc((1.2, 1.2, 1.6 + 0.4 * sin(8 * pi * t / D))),
}
for w, s in WINGS.items():
    fns[w] = lambda t, w=w, s=s: HOME[w] @ Ry(s * radians(5.0 + 20.0 * sin(2 * pi * t / 1.1)))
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
ME_IVORY = fx_mesh("sp_fx_ivory", lambda bm: bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((0.34, 0.5, 0.3, 1))),
                   fx_mat("ivory", (0.74, 0.71, 0.63), 0.5))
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


spawn("Flash_Hull", ME_FLASH, lambda t: None if t < 0.04 or t > 0.48 else (V((0, 0, 2.8)), None, 2.3 * sin(pi * (t - 0.04) / 0.44)))
for i, off in enumerate([V((0, -0.8, 2.9)), V((-0.7, 0.6, 2.8)), V((0.8, 1.4, 2.9))]):
    w, h, fr, ph = random.uniform(0.35, 0.55), random.uniform(1.2, 1.8), random.uniform(10, 16), random.uniform(0, 6)

    def flame(t, o=off, w=w, h=h, fr=fr, ph=ph):
        b = ramp(t, 0.05, 0.30) * (1.0 - ramp(t, 1.0, 2.1))
        if b <= 0.01:
            return None
        return o + Z * (drop(t) * 0.45), Quaternion(Y, 0.15 * sin(t * fr + ph)), V((w * b, w * b, h * b * (0.8 + 0.2 * sin(t * fr + ph))))

    spawn("Fire_%02d" % (i + 1), ME_FLAME, flame)
for i in range(12):
    a, sp, vz = random.uniform(0, 2 * pi), random.uniform(1.6, 3.8), random.uniform(1.2, 3.5)
    p0 = V((random.uniform(-0.9, 0.9), random.uniform(-1.6, 1.6), random.uniform(1.6, 3.2)))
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
    src = V((random.uniform(-0.9, 0.9), random.uniform(-1.4, 1.4), random.uniform(2.4, 3.4)))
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
scene.frame_end = 72
scene.frame_set(0)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_mainfile()
print("ANIMATED SkyPavilion.blend clips: Rest, Run, Land, Depart, Die +", FX_COLL)
