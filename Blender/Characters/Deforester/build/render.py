"""Render stills or motion clips from the saved asset."""
import bpy,sys
from pathlib import Path
from math import *
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.dont_write_bytecode=True
import studio
sc=bpy.context.scene
rig=bpy.data.objects['Deforester']
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
folder=Path(args[1]) if len(args)>1 else studio.out
folder.mkdir(exist_ok=True,parents=True)
sc.render.use_persistent_data=True
def frame(name,f):
    rig.animation_data.action=bpy.data.actions[name]
    sc.frame_set(f)
def test():
    views=[('Shoot',3,.89),('Rev',22,-1.18),('Build',15,-1.41),('Hack',14,-1.4),('Run',4,1.5),('Die',38,1.1),('Rest',0,0),('Rest',40,2.91)]
    for name,f,x in views:
        frame(name,f)
        rig.rotation_euler.z=pi if x>2 else 0
        h=.38 if x>2 else x
        aim=(0,-.37,.936) if name not in ['Rest','Die','Run'] else (0,0,.96)
        if name=='Die':aim=(0,.56,.36)
        studio.shot(name+str(f),(h,-1,.22),aim,2.27,520,570,4,folder)
def final():
    frame('Rest',0)
    studio.shot('Deforester',(-.46,-1,.13),(0,-.073,.96),2.119,1296,1728,36,folder)
    studio.shot('Portrait',(-.355,-1,.025),(0,-.062,1.702),.52,1248,1200,44,folder)
    rig.rotation_euler.z=radians(158)
    studio.shot('Rear',(0,-1,.19),(0,0,.965),2.13,900,1200,20,folder)
def teams():
    team=bpy.data.materials['team_color']
    shader=next(n for n in team.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    frame('Rest',0)
    sc.render.film_transparent=True
    sc.render.image_settings.color_mode='RGBA'
    bpy.data.objects['Sweep'].hide_render=True
    for label,h in [('Blue','2973f2'),('Red','9e2921')]:
        shader.inputs['Base Color'].default_value=(*studio.rgb(h),1)
        for i,az in enumerate([20,106,201,302]):
            rig.rotation_euler.z=radians(az)
            studio.shot(label+str(i),(0,-cos(radians(50)),sin(radians(50))),(0,-.018,1.04),2.0,360,480,16,folder)
def clips():
    # One complete cycle of each action. The editor duplicates the short actions.
    studio.gpu()
    if sc.cycles.device=='GPU':sc.cycles.denoiser='OPTIX'
    views=[
        ('Rest',(-.39,-1,.105),(0,-.075,.966),2.127),
        ('Shoot',(1.32,-1,.165),(0,-.368,.967),2.147),
        ('Rev',(-1.27,-1,.18),(0,-.349,.914),2.176),
        ('Build',(-1.65,-1,.19),(0,-.476,.896),2.25),
        ('Hack',(-1.18,-1,.21),(0,-.394,.986),2.288),
        ('Run',(-.76,-1,.16),(0,-.287,.935),2.165),
        ('Die',(.98,-1,.21),(0,.63,.846),2.45)]
    for name,direction,aim,ortho in views:
        if 'primary' in args and name=='Die':continue
        last=round(bpy.data.actions[name].frame_range.y)
        if 'bounds' in args:
            import numpy as np
            from mathutils import Vector
            studio.view(sc.camera,direction,aim,ortho,864,960)
            pts=[]
            for f in range(last+1):
                frame(name,f)
                dg=bpy.context.evaluated_depsgraph_get()
                mat=np.array(sc.camera.matrix_world.inverted())[:2]
                for obj in rig.children:
                    if obj.type!='MESH':continue
                    ob=obj.evaluated_get(dg)
                    a=np.empty(len(ob.data.vertices)*3,dtype=np.float32)
                    ob.data.vertices.foreach_get('co',a)
                    xy=(a.reshape(-1,3)@mat[:,:3].T + mat[:,3])*(960/ortho)
                    pts.append(np.abs(xy).max(axis=0))
            print(name,'safe border (x,y)',[432,480]-np.max(pts,axis=0))
            continue
        for f in range(last+(name=='Die')):
            label=name+'_%03d'%f
            if (folder/(label+'.png')).exists() and 'resume' in args:continue
            if len(args)>2 and args[2] not in ('resume',name,'all'):continue
            frame(name,f)
            studio.shot(label,direction,aim,ortho,864,960,6,folder)
if 'test' in args:test()
elif 'teams' in args:teams()
elif 'clips' in args or 'primary' in args or 'bounds' in args:clips()
else:final()
