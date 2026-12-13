"""Bake Deforester oil and arcs from the evaluated death pose. Run on the working file."""
from pathlib import Path
import sys, bpy, random
from math import *
from mathutils import Vector as V
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
sys.dont_write_bytecode=True
import workshop as w
scene=bpy.context.scene
rig=bpy.data.objects['Deforester']
rig.animation_data.action=bpy.data.actions['Die']
def joint(f,bone):
    scene.frame_set(f)
    return rig.pose.bones[bone].head.copy()
arm=joint(24,'forearm.R')
center=joint(38,'chest')
spray=[joint(f,'forearm.R') for f in range(5,15)]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.fps=24
scene.frame_start=0
scene.frame_end=100
w.collection('Seal failure')
oil=w.mat('Hydraulic oil','101318',.28,.19)
glaze=w.mat('Oil film','222332',.35,.22)
spark=w.mat('Electrical arc','ffaf4f',emit=6)
rng=random.Random(83)
def key(o,f,at,size):
    o.location=at
    o.scale=(size,)*3 if type(size)!=tuple else size
    for prop in ['location','scale']:o.keyframe_insert(data_path=prop,frame=f)
def track(o):
    ad=o.animation_data
    act=ad.action
    for fc in act.fcurves:
        for pt in fc.keyframe_points:pt.interpolation='LINEAR'
    ad.action=None
    tr=ad.nla_tracks.new()
    tr.name='Death'
    tr.strips.new('Death',0,act)
for i,source in enumerate([center,arm]):
    p=w.Part('Oil_Pool' if i==0 else 'Seal_Pool')
    a,b=(.55,.61) if i==0 else (.28,.32)
    def edge(t):return 1+.054*cos(5*t)+.074*sin(9*t)+.03*sin(17*t)
    p.loft([[(r*a*edge(t)*cos(t),r*b*edge(t)*sin(t),z) for t in w.angles(72)]
        for r,z in [(1,0),(.99,.003),(.93,.004),(.77,.005),(.16,.006)]],lambda j,k:glaze if j==1 else oil)
    o=p.done()
    pos=V((source.x,source.y,.018+i*.007))
    for f,k in [(0,.001),(24,.001),(31,.26),(48,.51),(82,.96),(93,1),(100,.001)]:key(o,f,pos,k)
    track(o)
for i in range(36):
    hot=i<15
    f=24+i%4 if hot or i>=25 else 5+i%10
    start=arm.copy() if f>=24 else spray[f-5].copy()
    start.x-=.069
    t=rng.uniform(0,tau)
    speed=rng.uniform(.5,2.5) if hot else rng.uniform(.45,1.6)
    v=V((speed*cos(t)-.53,speed*sin(t),rng.uniform(1,2.4) if f>=24 else rng.uniform(.18,.89)))
    p=w.Part('Spark_Main' if i==0 else ('Arc_' if hot else 'Oil_Drop_')+str(i))
    r=.006 if hot else rng.uniform(.009,.022)
    p.orb((0,0,0),(r,r,r*(7 if hot else 2.15)),spark if hot else oil,10,6)
    o=p.done()
    key(o,0,start,.0001)
    key(o,f-1,start,.0001)
    for k in range(26):
        dt=k/24
        pos=start+v*dt-V((0,0,4.905*dt**2))
        if pos.z<.019 or (hot and k>7):
            pos.z=max(pos.z,.019)
            if not hot:
                o.rotation_euler=(0,0,t)
                o.keyframe_insert(data_path='rotation_euler',frame=f+k)
                key(o,f+k,pos,(1.65,1.39,.12))
                key(o,87,pos,(1.92,1.62,.11))
            key(o,f+k if hot else 99,pos,.0001)
            break
        o.rotation_euler=(v-V((0,0,9.81*dt))).to_track_quat('Z','Y').to_euler()
        o.keyframe_insert(data_path='rotation_euler',frame=f+k)
        key(o,f+k,pos,(1-k/9) if hot else 1)
    key(o,100,pos,.0001)
    track(o)
scene.frame_set(0)
bpy.ops.export_scene.gltf(filepath=str(here.parents[3]/'assets/models/effects/infantry_death_oil.glb'),
    export_format='GLB',export_animation_mode='NLA_TRACKS',export_frame_range=True,export_force_sampling=True)
