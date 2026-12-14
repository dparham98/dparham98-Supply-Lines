"""Bake a shallow-focus Two Lakes portrait set with the game Keep and conifers."""
import bpy, math, random
from mathutils import Vector, noise
from pathlib import Path
from math import sin, cos, exp
base=Path(__file__).resolve().parent
assets=base.parents[3]/'assets/models'
rng=random.Random(62)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene

def finish(name,color,rough=.75):
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    p=mat.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*color,1)
    p.inputs['Roughness'].default_value=rough
    return mat

def terrain(name,origin,step,counts,height,material):
    nx,ny=counts
    v=[]
    f=[]
    for i in range(nx):
        for j in range(ny):
            x=origin[0]+step*i
            y=origin[1]+step*j
            v.append((x,y,height(x,y)))
            k=i*ny+j
            if i*j:f.append((k-ny-1,k-1,k,k-ny))
    m=bpy.data.meshes.new(name)
    m.from_pydata(v,[],f)
    m.update()
    m.materials.append(material)
    o=bpy.data.objects.new(name,m)
    scene.collection.objects.link(o)
    return m

def noise3(x,y,z):
    return noise.noise(Vector((x,y,z)),noise_basis='PERLIN_ORIGINAL')

def meadow(x,y):
    return .19+.06*noise3(x*.7,y*.7,5)+.14*sin(x*.8+y*.32)-1.13*max(0,min(1,(y-9-.63*x)*.6))*max(0,min(1,(-x-.4)*.7))
g=terrain('The near meadow',(-20,1),.22,(206,169),meadow,finish('Grass',(.22,.31,.06)))
g.materials.append(finish('Trail',(.44,.31,.16)))
for f in g.polygons:
    x,y,z=f.center
    if abs(x-4.8-1.5*sin(y*.4))<.98 or abs(y-8-.45*x)<1.12:f.material_index=1
water=finish('Glacial water',(.035,.29,.42),.32)
terrain('Lake',(-25,9),.22,(172,177),lambda x,y: .011*noise3(x*2,y*16,1),water)
for j in range(3):
    def mountain(x,y):
        u=(y-44-23*j)/10
        z=3.9+j*6.2+2*sin(x*.38+j*1.8)+2.1*noise3(x*.21,y*.31,3)+1.6*noise3(x*.44,y*.38,6)
        return z*exp(-((u-.78)**2)*1.87)+.34*noise3(x*1.56,y*1.32,1)
    m=terrain('Far ridge',(-45,41+j*23),.31,(300,88),mountain,finish('Granite',(.16+.04*j,.194+.052*j,.245+.074*j)))
    m.materials.append(finish('Snow',(.91,.94,1)))
    for f in m.polygons:
        if f.center.z>10.5+.6*sin(f.center.x*.8) and f.normal.z>.56:f.material_index=1

bpy.ops.import_scene.gltf(filepath=str(assets/'buildings/keep.glb'),import_shading='NORMALS',import_pack_images=True)
keep=list(scene.objects)
for o in keep:
    if o.name.startswith(('The near','Lake','Far ridge')):continue
    if not o.parent:
        o.location+=(Vector((6.4,33,.22)))
        o.rotation_euler.z-=.22
    o.animation_data_clear()
for m in bpy.data.materials:
    if 'team_color' in m.name:
        p=m.node_tree.nodes.get('Principled BSDF')
        if p:p.inputs['Base Color'].default_value=(.025,.078,.29,1)
bark=finish('Red pine',(.11,.042,.012))
pine=[finish('Spruce',c) for c in [(.12,.201,.039),(.072,.163,.058),(.108,.219,.079),(.037,.13,.08)]]
crowns=[]
for k in range(5):
    points=[]
    faces=[]
    slots=[]
    def branch(base,top,r,slot,n=8):
        root=len(points)
        for j in range(n):
            angle=math.tau*j/n
            size=r*rng.uniform(.71,1.26)
            points.append((base[0]+size*cos(angle),base[1]+size*sin(angle),base[2]+rng.uniform(-.22,.22)*r))
        points.append(top)
        for j in range(n):
            faces.append((root+j,root+(j+1)%n,root+n))
            slots.append(slot)
        faces.append(tuple(range(root+n-1,root-1,-1)))
        slots.append(slot)
    branch((0,0,0),(0,0,6.8),.16,0)
    for tier in range(17):
        h=.88+.36*tier
        radius=1.31*(1-tier/19)**.78
        branch((0,0,h),(0,0,h+1.8*radius),radius*.8,1+tier%3,15)
        for j in range(11):
            t=j*math.tau/11+tier
            reach=radius*rng.uniform(.74,1.1)
            branch((reach*cos(t),reach*sin(t),h+rng.uniform(-.26,.26)),
                   (reach*.32*cos(t),reach*.32*sin(t),h+.86*radius),.35*radius,rng.randrange(1,5),7)
    mesh=bpy.data.meshes.new('Alpine spruce')
    mesh.from_pydata(points,[],faces)
    for m in [bark]+pine:mesh.materials.append(m)
    for f,i in zip(mesh.polygons,slots):f.material_index=i
    mesh.update()
    crowns.append(mesh)

def tree(x,y,z,h):
    ob=bpy.data.objects.new('Spruce',rng.choice(crowns))
    scene.collection.objects.link(ob)
    ob.location=(x,y,z-.09)
    ob.scale=(h,h,h)
    ob.rotation_euler.z=rng.random()*6.28

for _ in range(160):
    tree(rng.uniform(-19,16),rng.uniform(37,48),-.32,rng.uniform(.41,.79))
for _ in range(25):
    x,y=rng.uniform(-.03,1.9),rng.uniform(15,33)
    tree(x,y,meadow(x,y),rng.uniform(.37,.87))
for _ in range(32):
    tree(rng.uniform(-12,-7),rng.uniform(10,33),-.29,rng.uniform(.45,.91))
tree(-3.1,10.4,.06,.79)
tree(-2.33,9.3,.1,.61)
tree(-1.24,8.4,.1,.35)
tree(1.54,13,.14,.61)
tree(4,13,.14,.45)

scene.world=bpy.data.worlds.new('Daylight')
scene.world.use_nodes=True
nodes=scene.world.node_tree.nodes
link=scene.world.node_tree.links.new
tex=nodes.new('ShaderNodeTexCoord')
split=nodes.new('ShaderNodeSeparateXYZ')
link(tex.outputs['Generated'],split.inputs[0])
grad=nodes.new('ShaderNodeValToRGB')
grad.color_ramp.elements[0].color=(.91,1.19,1.52,1)
grad.color_ramp.elements[1].position=.33
grad.color_ramp.elements[1].color=(.126,.43,.84,1)
link(split.outputs['Z'],grad.inputs[0])
link(grad.outputs[0],nodes['Background'].inputs[0])
bpy.ops.object.light_add(type='SUN',location=(-5,-8,10))
lamp=bpy.context.object
lamp.data.energy=4.5
lamp.data.angle=.14
lamp.data.color=(1,.85,.64)
lamp.rotation_euler=(-lamp.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(0,0,3.85))
cam=bpy.context.object
scene.camera=cam
cam.rotation_euler=Vector((0,1,-.064)).to_track_quat('-Z','Y').to_euler()
cam.data.lens=56
cam.data.dof.use_dof=True
cam.data.dof.focus_distance=1.45
cam.data.dof.aperture_fstop=5.2
scene.render.engine='CYCLES'
scene.cycles.samples=16
scene.cycles.use_denoising=True
scene.render.resolution_x=900
scene.render.resolution_y=1068
scene.render.resolution_percentage=100
scene.render.filepath=str(base/'Lakes.png')
scene.render.image_settings.file_format='PNG'
bpy.ops.render.render(write_still=True)

