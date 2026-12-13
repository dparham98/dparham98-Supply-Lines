"""Self-contained Cycles lighting. The review collection is hidden in the modelling viewport."""
from workshop import *
import workshop as lib
from pathlib import Path
sc=bpy.context.scene
out=Path(__file__).resolve().parents[1]/'previews'

def view(cam,direction,aim,ortho,w,h):
    cam.location=V(aim)+V(direction).normalized()*7
    cam.rotation_euler=(V(aim)-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=ortho
    sc.render.resolution_x=w
    sc.render.resolution_y=h
    sc.render.resolution_percentage=100

def setup():
    stage=collection('90   /   Studio   •   F12')
    sc.render.engine='CYCLES'
    sc.cycles.samples=32
    sc.cycles.use_denoising=True
    sc.cycles.max_bounces=5
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.view_settings.exposure=-.64
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB'
    sc.render.fps=24
    sc.world=bpy.data.worlds.new('Pewter')
    sc.world.use_nodes=True
    bg=next(n for n in sc.world.node_tree.nodes if n.type=='BACKGROUND')
    bg.inputs[0].default_value=(.32,.379,.46,1)
    bg.inputs[1].default_value=.38
    # A continuous cyclorama and a soft warm rim outline the dark coat.
    backdrop=mat('Studio | khaki grey','706e68',rough=.89)
    p=Part('Sweep')
    profile=[(-15,-.001),(0,-.001),(1.6,-.001)]+[(1.6+1.7*sin(a),1.699-1.7*cos(a)) for a in path(.01,pi/2,36)]+[(3.3,15)]
    p.loft([[(x,y,z) for x in [-25,25]] for y,z in profile],backdrop,caps=False,close=False)
    p.done()
    def soft(name,pos,aim,watts,size,col,height=None):
        data=bpy.data.lights.new(name,'AREA')
        data.shape='DISK' if height is None else 'RECTANGLE'
        data.energy=watts
        data.size=size
        if height:data.size_y=height
        data.color=col
        obj=bpy.data.objects.new(name,data)
        stage.objects.link(obj)
        obj.location=pos
        obj.rotation_euler=(V(aim)-V(pos)).to_track_quat('-Z','Y').to_euler()
    soft('Key | parchment',(2,-2.7,3.5),(0,0,1.15),345,2,(1,.844,.674),2.8)
    soft('Fill | skylight',(-2.9,-1.9,2.3),(0,0,1.15),202,1.8,(.65,.807,1),3.5)
    soft('Rim | amber',(-1,1.65,2.8),(0,0,1.32),330,1.2,(1,.745,.473),2.3)
    soft('Top | steel',(1.4,.83,3.9),(0,0,1.1),164,1.9,(.71,.849,1))
    soft('Eye | bounce',(.1,-2.5,1.5),(0,0,1.6),56,1.8,(1,.91,.86))
    cam=bpy.data.objects.new('Character camera',bpy.data.cameras.new('Orthographic'))
    stage.objects.link(cam)
    cam.data.type='ORTHO'
    sc.camera=cam
    view(cam,(-.42,-1,.16),(0,-.065,.963),2.168,1050,1400)
    for obj in stage.objects:obj.hide_set(True)

def gpu():
    try:
        pref=bpy.context.preferences.addons['cycles'].preferences
        pref.compute_device_type='OPTIX'
        pref.get_devices()
        if any(d.type=='OPTIX' for d in pref.devices):
            for d in pref.devices:d.use=d.type=='OPTIX'
            sc.cycles.device='GPU'
    except Exception as e:print('CPU render',e)

def shot(name,direction,aim,ortho,w,h,samples=20,folder=out):
    gpu()
    view(sc.camera,direction,aim,ortho,w,h)
    sc.cycles.samples=samples
    sc.render.filepath=str(folder/(name+'.png'))
    bpy.ops.render.render(write_still=True)
