"""Render matched HUD loops, using the game dam and a wooded shoreline."""
import bpy, sys, random, numpy as np
from math import *
from mathutils import Vector as V, Quaternion as Q
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
sys.dont_write_bytecode=True
import studio, workshop as w
from mouth import Mouth
scene=bpy.context.scene
rig=bpy.data.objects['Deforester']
base=here.parents[3]
out=base/'.godot/deforester_frames'
out.mkdir(exist_ok=True)
test='test' in sys.argv
random.seed(41)
cam=scene.camera
aim=V((-.015,-.06,1.713))
direction=V((-.255,-1,.078)).normalized()
side=V((-direction.y,direction.x,0)).normalized()
up=direction.cross(side)
def place(x,y,z):
    return aim+side*x-direction*y+up*z
studio.view(cam,direction,aim,.568,360,427)
cam.data.dof.use_dof=True
cam.data.dof.focus_distance=6.965
cam.data.dof.aperture_fstop=14
bpy.data.objects['Sweep'].hide_render=True
scene.render.use_persistent_data=True
studio.gpu()
scene.cycles.samples=24
if scene.cycles.device=='GPU':scene.cycles.denoiser='OPTIX'
# Import the same spillways and turbine hall as Two Lakes, isolated from the character actions.
existing=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=str(base/'assets/models/buildings/hydro_dam.glb'))
scene.frame_set(170)
dam=set(bpy.data.objects)-existing
mount=bpy.data.objects.new('Dam',None)
scene.collection.objects.link(mount)
for ob in dam:
    if ob.parent is None:ob.parent=mount
    ob.animation_data_clear()
    if ob.type=='MESH':
        for m in ob.data.materials:
            if m:
                for n in m.node_tree.nodes:
                    if n.type=='BSDF_PRINCIPLED' and not n.inputs['Base Color'].is_linked:
                        n.inputs['Base Color'].default_value=(.18,.24,.24,1)
mount.location=place(.186,1.52,-.102)
mount.rotation_euler.z=.12
mount.scale=(.066,)*3
w.collection('Forested shore')
p=w.Part('Spruce')
sea=w.mat('Reservoir','337373',.26,.21,55)
bark=w.mat('Pine bark','483927')
needles=[w.mat('Pines',c,0,.82,56) for c in ['153c31','2e553d','45634a','66805a','344e3a']]
haze=w.mat('Mist','abcfdf',emit=1.34)
p.box(place(0,3,0),(.99,.01,1.4),haze)
p.box(place(0,1.52,-.083),(1,1.3,.012),sea)
for i in range(84):
    x=random.uniform(-.4,.41)
    y=random.uniform(1.87,2.38) if i<64 else random.uniform(.65,1.22)
    if i>=64 and x>-.085 and x<.24:continue
    h=random.uniform(.16,.39) if i<64 else random.uniform(.23,.51)
    bottom=place(x,y,-.124)
    p.cyl(bottom,bottom+h*w.Z,.004,bark,6)
    for j in range(10):
        center=bottom+w.Z*(.17+.08*j)*h
        rad=h*(.168-j*.013)
        p.loft([[center+w.Z*h*dz+V((cos(a),sin(a),0))*rad*factor*random.uniform(.58,1.32)+w.Z*random.uniform(-.008,.008) for a in w.angles(18)] for dz,factor in [(0,1),(.06,.64),(.19,.03)]],random.choice(needles[:3] if i>=64 else needles[1:]),s=False)
p.done()
sun=bpy.data.lights.new('Daylight','SUN')
sun.energy=1.34
sun.angle=.18
light=bpy.data.objects.new('Sun',sun)
scene.collection.objects.link(light)
light.rotation_euler=(.67,-.6,.03)
# Head mesh poses in local rest coordinates. Open the jaw at the lip seam and
# compress the eyelids around the cornea without warping the hard implant.
skin=bpy.data.objects['Deforester • portrait']
points=np.array([v.co[:] for v in skin.data.vertices])
x,y,z=points.T
face=np.clip((-y-.05)/.04,0,1)
jaw=np.clip((1.68136-z-.0016*(x/.025)**2+.001*np.exp(-((x-.024)/.017)**2))/.00072,0,1)*np.exp(-(x/.029)**4)*face
# Relax the jaw weights along the lip surface. Opposing lip edges almost
# touch at rest, so a height threshold alone can pull the upper lip down.
edges=np.array([e.vertices[:] for e in skin.data.edges])
src,dst=np.concatenate((edges,edges[:,::-1])).T
for _ in range(6):
    jaw=np.bincount(src,weights=jaw[dst])/np.bincount(src)
mouth=Mouth(rig)
lids=np.exp(-((x-.034)/.017)**4-((z-1.754)/.012)**2)*face
eye=bpy.data.objects['Eye • natural']
eyebase=np.array([v.co[:] for v in eye.data.vertices])
rig.animation_data.action=bpy.data.actions['Rest']
scene.frame_set(0)
neutral={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
def animate(kind,i):
    t=i/29
    phase=t*tau
    amp=sin(pi*t)**2
    turn=sin(phase)
    talk=kind=='talking'
    rev=kind=='revving'
    rig.animation_data.action=bpy.data.actions['Rev' if rev else 'Rest']
    scene.frame_set(round((48 if rev else 72)*t))
    rig.animation_data.action=None
    for b in rig.pose.bones:
        if rev and not b.name.startswith('link.'):
            b.matrix_basis=neutral[b.name].lerp(b.matrix_basis,min(1,amp*3))
    def orient(bone,axis,d):
        b=rig.pose.bones[bone]
        a=b.bone.matrix_local.to_quaternion()
        b.rotation_quaternion=b.rotation_quaternion@Q(a.inverted()@axis,radians(d))
    if rev:
        lift=min(1,amp*2.1)
        orient('upper_arm.R',w.X,-24*lift)
        orient('forearm.R',w.X,-70*lift)
        orient('forearm.R',w.Y,-5*lift)
        orient('head',w.Z,-7*lift)
    if talk:
        orient('head',w.X,amp*(2+3*sin(phase*3)))
        orient('head',w.Z,-7*amp)
    if not rev and not talk:orient('head',w.Z,-7*amp)
    blink=exp(-((t-(.74 if talk else .29))/.038)**2)
    opened=amp**.43*(.55+.38*sin(phase*5.4)+.18*cos(phase*8.1)) if talk else 0
    mouth.pose(opened,phase)
    v=points.copy()
    v[:,2]-=.016*opened*jaw
    v[:,1]+=.002*opened*jaw
    v[:,2]+=(1.754-z)*lids*blink
    v[:,1]-=.004*lids*blink
    skin.data.vertices.foreach_set('co',v.astype('f').ravel())
    skin.data.update()
    ev=eyebase.copy()
    ev[:,1]+=.012*blink
    eye.data.vertices.foreach_set('co',ev.astype('f').ravel())
    eye.data.update()
    scene.render.filepath=str(out/f'{kind}_{i:02}.png')
    bpy.ops.render.render(write_still=True)
if 'talking-only' in sys.argv:
    # Reuse the identical neutral endpoints from a previous complete render.
    if not (out/'idle_00.png').exists():
        raise RuntimeError('Render all HUD clips first')
    for i in range(1,29):animate('talking',i)
elif test:
    for k,i in [('idle',0),('talking',12),('revving',14)]:animate(k,i)
else:
    from shutil import copyfile
    animate('idle',0)
    for kind in ['idle','talking','revving']:
        for i in range(1,29):animate(kind,i)
        for i in [0,29]:
            if kind!='idle' or i:copyfile(out/'idle_00.png',out/f'{kind}_{i:02}.png')
