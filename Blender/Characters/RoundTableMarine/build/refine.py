"""Rebuild generated armour and portrait on the working rig, preserving its source meshes."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from atelier import *
import harness,portrait,performance,alden,lower
import finish as patina

def clear_generated():
    assert 'Alden • facial cage' in bpy.data.objects
    performance.reset()
    for o in list(rig.children):
        if o.type!='MESH' or o.name in ('Armor','Rifle','Sword'):continue
        if not any(c.name in ('01 • Pendragon','02 • Harness','04 • Sallet') for c in o.users_collection):continue
        mesh=o.data
        bpy.data.objects.remove(o,do_unlink=True)
        if not mesh.users:bpy.data.meshes.remove(mesh)
    for m in (iv,silver,steel,gold,pale,darkgold,weave,blue,black,sapphire):
        if m.name.endswith('.001'):
            name=m.name[:-4]
            prior=bpy.data.materials[name]
            prior.user_remap(m)
            bpy.data.materials.remove(prior)
            m.name=name
    for m in list(bpy.data.materials):
        if m.name.startswith(('Collar •','Belt •','Linen •')) and not m.users:bpy.data.materials.remove(m)

def update():
    clear_generated()
    harness.sallet()
    harness.collar()
    harness.build()
    for d,s in sides:harness.limbs(d,s)
    lower.build()
    patina.accessories()
    patina.bind()
    portrait.update()
    performance.select('Rest')
    point('Harness',(2.18,-7.91,1.27),(0,-.04,.956),143)
    point('Reverse',(-4.73,6.71,1.57),(0,.037,.956),143)
    point('Performance',(.286,-1.13,1.762),(0,-.084,1.749),104)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.region_3d.view_rotation=bpy.data.objects['Harness'].rotation_euler.to_quaternion()
            space.region_3d.view_location=(0,0,.965)
    bpy.context.view_layer.update()

def point(name,pos,target,lens):
    obj=bpy.data.objects[name]
    obj.location=pos
    obj.rotation_euler=(V(target)-obj.location).to_track_quat('-Z','Y').to_euler()
    obj.data.lens=lens

if __name__=='__main__':
    update()
    bpy.context.view_layer.update()
    assert rig.animation_data.action.name=='Rest'
    assert all(bpy.data.images[n].packed_file for n in ('Alden.png','Slate.png','Lakes.png'))
    assert not any(m.name.endswith('.001') for m in (iv,blue,gold,silver,black,weave))
    if 'save' in sys.argv:
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'RoundTableMarine.blend'),compress=True)

