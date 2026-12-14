"""Render the three HUD performances from the editable Ubermech."""
from pathlib import Path
import sys
from math import exp, sin, cos, pi, radians
from shutil import copyfile

import bpy
from mathutils import Matrix, Vector

source = Path(__file__).resolve().parent
sys.path.insert(0, str(source))
sys.dont_write_bytecode = True
import mech
import studio
import photo

scene = bpy.context.scene
out = source.parents[3]/'.godot'/('ubermech_test' if 'test' in sys.argv else 'ubermech_master')
out.mkdir(parents=True, exist_ok=True)
arm = next(o for o in scene.objects if o.type=='ARMATURE')
arm.animation_data.use_nla = False
arm.animation_data.action = bpy.data.actions['Rest']
# Sample before posing. Leaving the action bound makes render evaluation
# overwrite the head turn with the battlefield idle curve.
poses=[]
for frame in range(30):
    scene.frame_set(1+round(60*frame/29))
    poses.append({b.name:b.matrix_basis.copy() for b in arm.pose.bones})
arm.animation_data.action=None
camera = scene.camera
center = Vector((-.025,-.16,4.57))
direction = Vector((-.256,-1,-.004)).normalized()
right = Vector((-direction.y,direction.x,0)).normalized()
up = direction.cross(right)
test='test' in sys.argv
scale=1 if test else 3
studio.camera(scene,center,direction,1.48,(360*scale,427*scale))
scene.objects['Studio sweep'].hide_render = True
camera.data.type = 'PERSP'
camera.location = center+direction*5
camera.data.lens = 135
camera.data.dof.use_dof = True
camera.data.dof.focus_distance = 4.81
camera.data.dof.aperture_fstop = 2.3
scene.render.use_persistent_data = True
scene.cycles.samples = 40 if test else 72
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'
prefs.refresh_devices()
if any(d.type=='OPTIX' for d in prefs.devices):
    for d in prefs.devices:
        d.use = d.type=='OPTIX'
    scene.cycles.device='GPU'
    scene.cycles.denoiser='OPTIX'
else:
    scene.cycles.device='CPU'
    scene.cycles.denoiser='OPENIMAGEDENOISE'

photo.lighting(scene,center)
photo.covers(arm)
photo.surface()
photo.bloom(scene)

def bsdf(mat):
    return mat.node_tree.nodes.get('Principled BSDF').inputs

def lamp(name,color,strength):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    bsdf(m)['Base Color'].default_value=(*color,1)
    bsdf(m)['Emission Color'].default_value=(*color,1)
    bsdf(m)['Emission Strength'].default_value=strength
    return m

# Industrial skyline. Everything past the shoulder radiators stays out of focus.
def place(x,d,z):
    return center+right*x-direction*d+up*z

def box(x,d,z,size,mat):
    return mech.box('Foundry',place(x,d,z),size,mat,'Yard',.004)

def pipe(a,b,r,mat):
    return mech.rod('Gantry',place(*a),place(*b),r,mat,'Yard',16,.002)

haze=lamp('Blue hour',(.28,.51,.68),.48)
nodes=haze.node_tree.nodes
link=haze.node_tree.links.new
coords=nodes.new('ShaderNodeTexCoord')
split=nodes.new('ShaderNodeSeparateXYZ')
link(coords.outputs['Generated'],split.inputs[0])
gradient=nodes.new('ShaderNodeValToRGB')
link(split.outputs['Z'],gradient.inputs[0])
ramp=gradient.color_ramp
ramp.elements[0].position=.56
ramp.elements[0].color=(1,.46,.20,1)
ramp.elements[1].position=.78
ramp.elements[1].color=(.04,.105,.20,1)
ramp.elements.new(.66).color=(.25,.36,.45,1)
link(gradient.outputs[0],bsdf(haze)['Emission Color'])
bsdf(haze)['Base Color'].default_value=(.02,.03,.05,1)
heat=lamp('Furnace', (1,.29,.06),4)
beacon=lamp('Beacon',(1,.04,.012),7)
box(0,11,0,(16,.04,9),haze)
for i,(x,z) in enumerate([(-1.03,1.11),(-.78,.93),(.94,.63),(1.07,1.08)]):
    d=4.7+i*.36
    pipe((x,d,-1),(x,d,z),.082,'edge')
    for j in range(3):
        h=z-j*.135
        pipe((x,d,h-.07),(x,d,h),.086,'bone_shadow')
        pipe((x,d,h),(x,d,h+.013),.09,'joint')
    pipe((x,d,z),(x,d,z+.033),.015,beacon)
for x,d,z in [(-1.14,3,.32),(1.15,3.1,.36),(.45,6,.86),(-.6,6,.52)]:
    box(x,d,z-.57,(.68,.38,1.14),'edge')
    for i in range(4):
        for j in range(3):
            box(x+(i-1.5)*.14,d-.24,z-.09-j*.13,(.10,.04,.063),heat)
for z in (.79,.92):
    pipe((.23,3.9,z), (1.65,3.9,z),.023,'graphite')
for j in range(9):
    pipe((.23+.16*j,3.9,.79),(.39+.16*j,3.9,.92),.012,'plate')

photo.yard_detail(place,pipe,heat)

# Local transforms sit below the head bone. No change to the game skeleton.
parts=[(ob,ob.matrix_basis.copy()) for ob in scene.objects if ob.parent_bone=='Head']
head=arm.pose.bones['Head']
def pivot(center,transform):
    return Matrix.Translation(center) @ transform @ Matrix.Translation(-Vector(center))
def rot(axis,degrees):
    return Matrix.Rotation(radians(degrees),4,axis)
def pulse(t,c,w):
    return exp(-((t-c)/w)**2)
axis=Vector((-.245,-.966,.047)).normalized()
optic=Vector((-.129,-.325,4.721))+axis*.088
voice=lamp('Voice coil',(.29,.018,.002),0)
for ob,_ in parts:
    if ob.name.startswith('Vocoder | reed'):
        ob.data.materials[0]=voice
core=bsdf(bpy.data.materials['Focus spot'])['Emission Strength']
base_core=core.default_value

glow=bpy.data.objects.new('Optic spill',bpy.data.lights.new('Red spill','POINT'))
scene.collection.objects.link(glow)
glow.data.color=(1,.008,.001)
glow.data.shadow_soft_size=.052

def render(kind,i):
    t=i/29
    a=sin(pi*t)**2
    wave=sin(2*pi*t)
    talk=kind=='talking'
    scan=kind=='scan'
    for bone in arm.pose.bones:
        bone.matrix_basis=poses[i][bone.name]
    turn=a*(28*sin(2*pi*t+.46) if scan else -6 if talk else 4)
    pitch=a*((-4+5*sin(6*pi*t)) if talk else 6 if scan else 1)
    head.matrix_basis=head.bone.matrix_local.inverted() @ pivot(head.bone.head_local,
        rot('Z',turn) @ rot('X',pitch)) @ head.bone.matrix_local @ head.matrix_basis
    look=a*(16*sin(2*pi*t+.85) if scan else 10*wave-3)
    close=pulse(t,.69 if talk else .31,.032)*min(1,4*a)
    brow=close*42+a*(12 if scan else -8 if talk else 0)
    opening=sum(pulse(t,c,w)*weight for c,w,weight in [
        (.14,.044,.7),(.28,.052,.95),(.39,.035,.54),(.57,.059,1),(.72,.04,.66),(.83,.038,.82)]) if talk else 0
    focus=min(1,a*1.7)*(.72+.28*cos(4*pi*t)) if scan else 0
    core.default_value=base_core*(1+.18*a+2.2*focus)
    bpy.context.view_layer.update()
    glow.data.energy=.68+3.9*focus
    glow.location=arm.matrix_world @ head.matrix @ head.bone.matrix_local.inverted() @ (optic+axis*.049)
    bsdf(voice)['Emission Strength'].default_value=.52*opening
    for ob,rest in parts:
        n=ob.name
        if n.startswith('Mandible'):
            m=pivot((0,-.16,4.49),rot('X',7.9*opening))
        elif n.startswith('Gaze'):
            m=Matrix.Translation((look*.001,look*.00023,-.004*a))
        elif n.startswith('Shutter'):
            m=Matrix.Translation((0,-.004*close,-brow*.001))
        elif n=='Optic | hot center':
            m=pivot(optic,Matrix.Scale(1-.58*focus,4))
        elif n.startswith(('Optic | scale','Optic | iris leaf')):
            m=pivot(optic,rot(axis,45*focus))
        else:
            continue
        ob.matrix_basis=m @ rest
    scene.render.filepath=str(out/f'{kind}_{i:02}.png')
    bpy.ops.render.render(write_still=True)

render('idle',0)
if test:
    for k,i in [('talking',8),('scan',18),('scan',8)]:
        render(k,i)
else:
    for k in ['idle','talking','scan']:
        for i in range(1,29):
            render(k,i)
        for i in [0,29]:
            if k!='idle' or i:
                copyfile(out/'idle_00.png',out/f'{k}_{i:02}.png')
