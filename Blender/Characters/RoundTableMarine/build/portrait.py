"""Refresh the face and portrait performances on the existing 2026-12-12 rig."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from atelier import *
import alden,performance

def stage():
    cam=bpy.data.objects['Portrait']
    cam.location=(.485,-1.756,1.764)
    cam.rotation_euler=(V((0,-.046,1.628))-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=78
    scene.camera=cam
    scene.render.resolution_x=720
    scene.render.resolution_y=854
    scene.render.resolution_percentage=100
    scene.render.fps=24
    scene.world.use_nodes=True
    nodes=scene.world.node_tree.nodes
    link=scene.world.node_tree.links.new
    nodes.clear()
    previous=bpy.data.images.get('Lakes.png')
    if previous and not previous.users:bpy.data.images.remove(previous)
    def add(typ,x,y):
        n=nodes.new(typ)
        n.location=(x,y)
        return n
    coord=add('ShaderNodeTexCoord',-970,360)
    picture=add('ShaderNodeTexImage',-730,360)
    picture.image=bpy.data.images.load(str(ROOT/'build/Lakes.png'))
    picture.image.pack()
    link(coord.outputs['Window'],picture.inputs[0])
    surface=add('ShaderNodeBackground',-380,180)
    link(picture.outputs[0],surface.inputs[0])
    surface.inputs[1].default_value=1.13
    fill=add('ShaderNodeBackground',-360,400)
    fill.inputs[0].default_value=(.071,.078,.093,1)
    rays=add('ShaderNodeLightPath',-400,660)
    mix=add('ShaderNodeMixShader',-55,360)
    mix.label='Two Lakes • portrait backdrop'
    link(rays.outputs['Is Camera Ray'],mix.inputs[0])
    link(fill.outputs[0],mix.inputs[1])
    link(surface.outputs[0],mix.inputs[2])
    link(mix.outputs[0],add('ShaderNodeOutputWorld',220,360).inputs[0])
    bpy.data.objects['Silk'].data.energy=63
    bpy.data.objects['Fill'].data.energy=8.7
    bpy.data.objects['Strip'].data.energy=26
    bpy.data.objects['Silk'].data.size=.92
    bpy.data.objects['Silk'].location=(-1.36,-1.41,2.46)
    bpy.data.objects['Eyes'].data.energy=.41
    bpy.data.objects['Eyes'].data.size=.152
    bpy.data.objects['Edge'].data.energy=83
    bpy.data.objects['Edge'].data.size=1.18
    scene.world.name='Two Lakes • Keep shore'
    rig['Performance']='Rest, Portrait_Command and Portrait_Inspect 0–72 | Portrait_Listen 0–48 | Portrait_Nod 0–36'
    rig['Facial controls']='Rotate eyes, jaw and tongue, translate brows, lids, cheeks, upper lip, lower lip and corners.'
    for mat in bpy.data.materials:
        if mat.use_nodes:
            for n in mat.node_tree.nodes:
                if n.type=='TEX_IMAGE':mat.node_tree.nodes.active=n
    bpy.ops.object.select_all(action='DESELECT')
    rig.select_set(True)
    bpy.context.view_layer.objects.active=rig
    scene.frame_set(0)

def update_likeness():
    """Replace the sculpt and groom only. Preserve action edits and the mouth rig."""
    assert rig.animation_data.action.name=='Rest'
    old=set()
    group=bpy.data.collections[alden.FACE]
    for obj in list(group.objects):
        if not obj.name.startswith(('Alden • ','Slate.','Brow.','Upper lashes.','Lower lashes.','Dark curls •')):continue
        mesh=obj.data
        old.update(mesh.materials)
        bpy.data.objects.remove(obj,do_unlink=True)
        if not mesh.users:bpy.data.meshes.remove(mesh)
    for material in old:
        if not material.users:bpy.data.materials.remove(material)
    for name in ('Slate.png','Alden.png'):
        image=bpy.data.images.get(name)
        if image and not image.users:bpy.data.images.remove(image)
    alden.upper_face()
    for o in group.objects:
        for m in o.data.materials:
            for n in m.node_tree.nodes:
                if n.type=='TEX_IMAGE':m.node_tree.nodes.active=n
    scene.frame_set(0)
    bpy.context.view_layer.update()
    assert all(bpy.data.images[n].packed_file for n in ('Alden.png','Slate.png','Lakes.png'))

def update():
    assert len(rig.data.bones)>=54 and 'Alden • facial cage' in bpy.data.objects
    performance.reset()
    for a in list(bpy.data.actions):
        if a.name=='Rest' or a.name.startswith('Portrait_'):bpy.data.actions.remove(a)
    for o in list(bpy.data.collections[alden.FACE].objects):
        mesh=o.data
        bpy.data.objects.remove(o,do_unlink=True)
        if mesh.users==0:bpy.data.meshes.remove(mesh)
    for material in list(bpy.data.materials):
        if not material.users and not material.use_fake_user:bpy.data.materials.remove(material)
    for n in ('Alden.png','Hazel.png','Slate.png','Lakes.png'):
        image=bpy.data.images.get(n)
        if image and not image.users:bpy.data.images.remove(image)
    alden.build()
    performance.build()
    stage()

if __name__=='__main__':
    flags=sys.argv[sys.argv.index('--')+1:]
    if 'likeness' in flags:update_likeness()
    else:update()
    if 'save' in flags:
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'RoundTableMarine.blend'),compress=True)
    if 'try' in flags:
        for name,f,tag in [('Rest',0,'rest'),('Portrait_Inspect',29,'look'),('Portrait_Command',55,'or'),
                            ('Portrait_Command',9,'aa'),('Portrait_Command',35,'th'),('Portrait_Command',27,'o')]:
            performance.select(name,f)
            scene.camera=bpy.data.objects['Performance' if name=='Portrait_Command' else 'Portrait']
            scene.render.use_persistent_data=True
            scene.render.resolution_x=600
            scene.render.resolution_y=712 if name!='Portrait_Command' else 600
            scene.cycles.samples=5
            scene.render.filepath=str(Path(flags[-1])/(tag+'.png'))
            bpy.ops.render.render(write_still=True)

