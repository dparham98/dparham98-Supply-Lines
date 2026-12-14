"""Run on the original Marine in Blender 4.5. Use -- save only after review."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from atelier import *
import harness, alden, portrait

flags=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
out=ROOT/'previews'
out.mkdir(exist_ok=True)
assert 'eye.L' not in rig.data.bones, 'Use the original bind file'
rig.animation_data.action=None
rig.animation_data.use_nla=False
for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
for name in ['Head','RoundTableGear']:
    bpy.data.objects.remove(bpy.data.objects[name],do_unlink=True)
for m in bpy.data.materials:
    if m.name=='team_color':m.name='Enamel • old'
blue.name='team_color'
alden.build()
harness.sallet()
harness.collar()
import groom
groom.match()
harness.foundation()
harness.build()
for d,s in sides:harness.limbs(d,s)
import performance
performance.build()

studio=collection('05 • Review studio')
scene.world=bpy.data.worlds.new('Slate')
scene.world.color=(.055,.064,.08)
def point(obj,pos,target):
    obj.location=pos
    obj.rotation_euler=(V(target)-V(pos)).to_track_quat('-Z','Y').to_euler()
def light(name,p,energy,size,rgb):
    a=bpy.data.lights.new(name,'AREA')
    a.energy=energy
    a.color=rgb
    a.shape='DISK'
    a.size=size
    o=bpy.data.objects.new(name,a)
    studio.objects.link(o)
    point(o,p,(0,0,1.45))
for params in [('Silk',(-1.22,-1.55,2.48),78,1.34,(1,.85,.73)),
               ('Fill',(1.32,-1.8,1.92),27,1.4,(.73,.84,1)),
               ('Edge',(1.1,.77,2.47),106,.94,(1,.88,.71)),
               ('Strip',(-1.5,1,1.6),65,1.0,(.67,.78,1)),
               ('Eyes',(.04,-1,1.77),.87,.24,(1,.94,.87))]:light(*params)
def camera(name,p,target,lens):
    cam=bpy.data.cameras.new(name)
    cam.lens=lens
    cam.clip_start=.02
    o=bpy.data.objects.new(name,cam)
    studio.objects.link(o)
    point(o,p,target)
    return o
portrait=camera('Portrait',(.45,-1.63,1.79),(0,-.045,1.664),87)
full=camera('Harness',(2.45,-5.26,1.64),(0,0,.965),97)
rear=camera('Reverse',(-3.7,4.55,1.99),(0,0,.965),97)
close=camera('Performance',(0,-1.11,1.76),(0,-.08,1.752),101)
scene.camera=portrait
scene.render.engine='CYCLES'
scene.cycles.samples=24
scene.cycles.use_denoising=True
scene.render.resolution_percentage=100
scene.render.resolution_x=1120
scene.render.resolution_y=900
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.render.image_settings.file_format='PNG'
scene.render.fps=24
portrait.stage()
for o in studio.objects:o.hide_set(True)
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        sp=a.spaces.active
        sp.overlay.show_overlays=False
        sp.shading.type='SOLID'
        sp.shading.color_type='TEXTURE'
        sp.shading.light='STUDIO'
        sp.shading.show_cavity=True
        sp.shading.cavity_type='WORLD'
        sp.region_3d.view_rotation=full.rotation_euler.to_quaternion()
        sp.region_3d.view_location=(0,0,1)
        sp.region_3d.view_distance=3.2
        sp.region_3d.view_perspective='ORTHO'
bpy.ops.object.select_all(action='DESELECT')
rig.select_set(True)
bpy.context.view_layer.objects.active=rig
bpy.context.view_layer.update()
if 'save' in flags:
    for obj in rig.children:
        if obj.type=='MESH' and obj.name in ('Armor','Rifle','Sword'):
            for c in list(obj.users_collection):c.objects.unlink(obj)
            collection('02 • Harness').objects.link(obj)
    # Display packed portrait maps in Solid texture view, even without Cycles.
    for mat in bpy.data.materials:
        if mat.use_nodes:
            for n in mat.node_tree.nodes:
                if n.type=='TEX_IMAGE':mat.node_tree.nodes.active=n


    rig['Editing']='Enable overlays for the skeleton. Filter by the Expression bone collection.'
    scene.frame_set(0)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'RoundTableMarine.blend'),compress=True)
for cam in [portrait,full,rear,close]:
    if cam.name in flags:
        scene.camera=cam
        scene.render.resolution_x,scene.render.resolution_y=(650,900) if cam in (full,rear) else (690,690)
        scene.cycles.samples=5
        scene.render.filepath=str(out/(cam.name+'.png'))
        bpy.ops.render.render(write_still=True)

if 'poses' in flags:
    for name,fr in [('Portrait_Nod',14),('Portrait_Command',20),('Portrait_Listen',13),('Run',5),('Shoot',5)]:
        performance.select(name,fr)
        scene.camera=close if name.startswith('Portrait') else full
        scene.render.resolution_x,scene.render.resolution_y=(500,500) if scene.camera==close else (500,650)
        scene.cycles.samples=4
        scene.render.filepath=str(out/(name+'.png'))
        bpy.ops.render.render(write_still=True)
