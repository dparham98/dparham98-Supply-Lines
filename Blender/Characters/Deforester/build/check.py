"""Reopen the saved character in Blender background mode before running."""
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
from math import isfinite

sc=bpy.context.scene
rig=bpy.data.objects['Deforester']
meshes=[ob for ob in rig.children if ob.type=='MESH']
verts=tris=0
for ob in meshes:
    assert not ob.data.validate(verbose=True),ob.name
    verts+=len(ob.data.vertices)
    tris+=sum(len(p.vertices)-2 for p in ob.data.polygons)
    assert any(mod.type=='ARMATURE' and mod.object==rig for mod in ob.modifiers)
    for v in ob.data.vertices:
        assert abs(sum(w.weight for w in v.groups)-1)<1.e-4,ob.name
        assert all(ob.vertex_groups[w.group].name in rig.data.bones for w in v.groups)
        assert all(map(isfinite,v.co))
assert all(i.packed_file for i in bpy.data.images if i.source=='FILE' and i.type=='IMAGE')
print('MESH',len(meshes),'VERTS',verts,'BASE TRIANGLES',tris,'BONES',len(rig.data.bones))
print('TEAM', [o.name for o in meshes if 'team_color' in o.data.materials])
assert all(d.driver.is_valid for light in bpy.data.lights if light.animation_data for d in light.animation_data.drivers)

for clip,end in [('Rest',72),('Shoot',14),('Rev',48),('Build',64),('Hack',30),('Run',20),('Carry',24),('CarryIdle',72),('Die',100)]:
    action=rig.animation_data.action=bpy.data.actions[clip]
    assert tuple(action.frame_range)==(0,end)
    assert action.use_fake_user
    samples=[]
    contacts=[]
    chain=[]
    minimum={}
    for f in range(end+1):
        sc.frame_set(f)
        dg=bpy.context.evaluated_depsgraph_get()
        bones=rig.pose.bones
        samples.append(np.array([list(b.matrix) for b in bones]))
        space=bones['chainsaw'].matrix.inverted()
        chain.append(np.array([tuple(space@b.head) for b in bones if b.name.startswith('link.')]))
        assert (bones['flash'].scale.x>.01)==(clip=='Shoot' and f==3)
        assert (bones['arc'].scale.x>.01)==(clip=='Build' and (10<=f<=25 or 39<=f<=53))
        def trees(prefix):
            return [BVHTree.FromObject(o,dg) for o in meshes if o.name.startswith(prefix)]
        thighs=trees('Tucked breeches')
        skirts=trees('Greatcoat | vented')
        assert len(thighs)==len(skirts)==2
        if any(a.overlap(b) for a in thighs for b in skirts):contacts.append(f)
        for o in meshes:
            obj=o.evaluated_get(dg)
            value=min(v[2] for v in obj.bound_box)
            minimum[o.name]=min(minimum.get(o.name,100),value)
    assert np.all(np.isfinite(samples))
    error=np.max(np.abs(samples[-1]-samples[0]))
    if clip!='Die':assert error<.0001,(clip,error)
    travel=np.sum(np.linalg.norm(np.diff(np.array(chain)[:,0],axis=0),axis=1))
    if clip in ['Rev','Hack']:assert 1.16<travel<1.23,(clip,travel)
    else:assert travel<.001,(clip,travel)
    print(clip,'frames',end+1,'closure',round(error,6),'travel',round(travel,4),'trouser contacts',contacts,'minima',sorted(minimum.items(),key=lambda item:item[1])[:4])
    assert not contacts,(clip,contacts)
    assert not any(v<-.002 for v in minimum.values()),(clip,minimum)
print('Checked all actions.')
