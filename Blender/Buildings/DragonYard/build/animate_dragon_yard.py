"""Bake the Yard's four NLA tracks and the separate Death effects at 24 fps.

Run on the freshly built DragonYard.blend. Idle is on top for viewport playback.
Solo a named track across the dragon_yard objects to inspect another clip.
"""
import bpy
from pathlib import Path
import random
import sys
from math import sin, cos, radians, pi
from mathutils import Vector as V, Matrix
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'Foundry' / 'build'))
from building_kit import FPS, Z, ONE, Sc, Tm, Rx, Ry, Rz, ramp, bake, clear_animation

random.seed(43)
scene = bpy.context.scene
scene.render.fps = FPS
bpy.context.view_layer.layer_collection.children["dragon_yard_death_fx"].exclude = False
scene.frame_set(0)
clear_animation()
parts = list(bpy.data.collections["dragon_yard"].all_objects)
fx = list(bpy.data.collections["dragon_yard_death_fx"].all_objects)
HOME = {ob.name: ob.matrix_basis.copy() for ob in parts + fx}
IDLE = WORK = 96
BUILD = 100
DIE = 64


def duty(name, t, working):
    h = HOME[name]
    if name.startswith('louver_'):
        j = int(name[-2:])
        wave = .5 - .5*cos(pi*t*(1 if working else .5) - j*.32)
        angle = 24 + 37*wave if working else 5*wave*(.5-.5*cos(pi*t*.5))
        # Lift off the heat exchanger as the vane tilts.
        return Tm(Z*(.00081*angle)) @ h @ Rx(radians(-angle))
    if name.startswith('thermal_core'):
        wave = .5 - .5*cos(pi*t*(2 if working else .5))
        intensity = .72+.28*wave if working else .14+.16*wave
        return h @ Sc((1,1,intensity/.14))
    return h


def stage(name):
    if name.startswith('louver_'):
        i = int(name[-2:])
        return .72+i*.008, .84+i*.008
    if name.startswith('thermal_core'):
        return .83, .97
    return {
        'plinth': (0,.12), 'assembly_hall': (.09,.54),
        'west_pylon': (.13,.49), 'central_pylon': (.16,.52), 'east_pylon': (.19,.47),
        'radiators_port': (.14,.45), 'radiators_starboard': (.18,.49),
        'aft_cooling': (.18,.47), 'dragon_shutter': (.25,.51),
        'cargo_shutter': (.28,.49), 'cargo_header': (.47,.59),
        'frieze': (.47,.66), 'wyvern_relief': (.82,1),
        'cornice': (.41,.7), 'heat_exchangers': (.59,.78),
        'dorsal_spine': (.72,.93), 'freight_cases': (.88,1)
    }[name]


def construct(name,t):
    h = HOME[name]
    start,end = stage(name)
    k = ramp(t*FPS/BUILD,start,end)
    if name.startswith('louver_') or name in ('heat_exchangers','dorsal_spine','cornice'):
        return Tm(Z*(.57*(1-k))) @ h @ Sc(ONE*k)
    if name in ('wyvern_relief','freight_cases','frieze','cargo_header'):
        return h @ Sc(ONE*k)
    if name.startswith('thermal_core'):
        return h @ Sc(ONE*k)
    return h @ Sc((max(.001,min(1,k*9)),)*2+(k,))


def collapse(name,t):
    h = HOME[name]
    shift = Z*(-5.0*ramp(t,1.8,2.62))
    drop = ramp(t,.12,1.23)
    if name.startswith('louver_') or name in ('heat_exchangers','dorsal_spine','cornice'):
        pivot = V((-.5,0,3.2))
        return (Tm(shift+pivot+V((.22,.25,-2.37))*drop) @
                Rx(-.23*drop) @ Ry(.29*drop) @ Tm(-pivot) @ h)
    if name in ('frieze','wyvern_relief'):
        pivot = V((-.935,-2.53,2.46))
        return Tm(shift+pivot+V((.1,-.36,-2.16))*drop) @ Rx(.71*drop) @ Tm(-pivot) @ h
    if name.endswith('pylon'):
        return Tm(shift) @ h @ Ry((-.48 if name.startswith('west') else .36)*drop)
    if name == 'freight_cases':
        return Tm(shift + V((.4,.12,0))*drop) @ h @ Rz(.23*drop)
    return Tm(shift) @ Sc((1,1,1-.67*drop)) @ h


for ob in parts:
    n = ob.name
    bake(ob,'Build',BUILD,lambda t: construct(n,t))
    bake(ob,'Die',DIE,lambda t: collapse(n,t))
    bake(ob,'Work',WORK,lambda t: duty(n,t,True))
    bake(ob,'Idle',IDLE,lambda t: duty(n,t,False))

# the death effects on Die's timeline
FXO = fx
G = 9.8
for o in FXO:
    n = o.name
    h = HOME[n]
    if n == "Flash_DragonYard":
        fn = lambda t, h=h: h @ Sc(ONE * (ramp(t, 0.0, 0.05) * (1 - ramp(t, 0.1, 0.45)) * 2.4 + 0.001))
    elif n.startswith("fx_fire"):
        late = random.uniform(0.0, 0.5)
        fn = lambda t, h=h, late=late: Tm(Z * 1.4 * ramp(t, late, late + 1.5)) @ h @ Sc(
            ONE * (ramp(t, late, late + 0.25) * (1 - ramp(t, late + 1.1, late + 1.9)) * 1.4 + 0.001))
    elif n.startswith("fx_smoke"):
        late = random.uniform(0.1, 0.8)
        fn = lambda t, h=h, late=late: Tm(V((0.4, 0.3, 3.0)) * ramp(t, late, DIE / FPS)) @ h @ Sc(
            ONE * (ramp(t, late, late + 0.6) * (1 - ramp(t, 2.2, DIE / FPS)) * 2.2 + 0.001))
    elif n.startswith("fx_debris"):
        a = random.uniform(0, 2 * pi)
        vr, vz = random.uniform(2.5, 5.5), random.uniform(3.5, 7.5)
        spin = V((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1))).normalized()

        def fn(t, h=h, a=a, vr=vr, vz=vz, spin=spin):
            z = max(-1.8, vz * t - 0.5 * G * t * t)
            land = min(t, 2 * vz / G)
            q = Matrix.Rotation(10 * land, 4, spin)
            return Tm(V((cos(a) * vr * land, sin(a) * vr * land, z))) @ h @ q @ Sc(ONE * (1 - ramp(t, 2.2, DIE / FPS) + 0.001))
    else:
        fn = lambda t, h=h: h
    bake(o, "Death", DIE, fn)

bpy.context.view_layer.layer_collection.children["dragon_yard_death_fx"].exclude = True
scene.frame_start, scene.frame_end = 0, IDLE
scene.frame_set(0)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_mainfile(compress=True)
print("SAVED clips Idle", IDLE, "Work", WORK, "Build", BUILD, "Die", DIE)
