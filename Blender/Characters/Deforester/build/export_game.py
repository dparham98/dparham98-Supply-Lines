"""Run on Deforester.blend in a disposable Blender background session."""
import bpy, sys, json, struct
from pathlib import Path
from mathutils import Vector
import numpy as np
base=Path(__file__).resolve().parents[4]
target=base/'assets/models/units/infantry.glb'
scene=bpy.context.scene
rig=bpy.data.objects['Deforester']
rig.animation_data.action=None
rig.data.pose_position='REST'
scene.frame_set(0)
bpy.ops.object.select_all(action='DESELECT')
parts=[ob for ob in rig.children if ob.type=='MESH']
# Bake all final render subdivisions and garment thickness, preserving the rest skin.
for ob in parts:
    bpy.context.view_layer.objects.active=ob
    ob.select_set(True)
    for mod in list(ob.modifiers):
        if mod.type=='ARMATURE':ob.modifiers.remove(mod)
        else:
            if mod.type=='SUBSURF':mod.levels=mod.render_levels
            bpy.ops.object.modifier_apply(modifier=mod.name)
    if not ob.data.uv_layers:ob.data.uv_layers.new(name='UVMap')
    ob.data.uv_layers.active.name='UVMap'
bpy.context.view_layer.objects.active=bpy.data.objects['chainsaw_rig']
bpy.ops.object.join()
body=bpy.context.object
body.name='Deforester_Body'
mesh=body.data
mesh.name='Deforester_Body'
body.modifiers.new('Skin','ARMATURE').object=rig
# Store the original linear color at each face corner. UV2 encodes PBR parameters
# or selects a facial map. This leaves just one body surface plus faction paint.
materials=list(mesh.materials)
palette=[]
for m in materials:
    bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs
    rgb=bs['Base Color'].default_value[:3]
    rough=bs['Roughness'].default_value
    metal=bs['Metallic'].default_value
    power=bs['Emission Strength'].default_value
    if m.name.startswith('Skin '):metal=2
    elif m.name.startswith('Eye • glacier'):metal=3
    elif power>0:metal=4+power
    palette.append((*rgb,1,metal,rough))
idx=np.empty(len(mesh.polygons),dtype=np.int32)
mesh.polygons.foreach_get('material_index',idx)
sizes=np.empty_like(idx)
mesh.polygons.foreach_get('loop_total',sizes)
attrs=np.array(palette,dtype='f')[np.repeat(idx,sizes)]
colors=mesh.color_attributes.new(name='Pigment',type='FLOAT_COLOR',domain='CORNER')
colors.data.foreach_set('color',attrs[:,:4].copy().ravel())
mesh.color_attributes.active_color=colors
mesh.uv_layers.new(name='Finish').data.foreach_set('uv',attrs[:,4:].copy().ravel())
mesh.uv_layers.active_index=0
team=bpy.data.materials['team_color']
flags=(idx==materials.index(team)).astype(np.int32)
m=bpy.data.materials.new('Deforester_PBR')
m.use_nodes=True
mesh.materials.clear()
mesh.materials.append(m)
mesh.materials.append(team)
mesh.polygons.foreach_set('material_index',flags)
mesh.update()
print('BEFORE EXPORT',len(mesh.vertices),len(mesh.loop_triangles),flush=True)
rig.data.pose_position='POSE'
rig.animation_data.action=bpy.data.actions['Rest']
rig.select_set(True)
scene.frame_set(0)
bpy.ops.export_scene.gltf(filepath=str(target),export_format='GLB',use_selection=True,
    export_animations=True,export_animation_mode='ACTIONS',export_force_sampling=True,
    export_frame_range=False,export_optimize_animation_size=True,
    export_vertex_color='ACTIVE',export_all_vertex_colors=True,export_active_vertex_color_when_no_material=True,
    export_texcoords=True,export_skins=True,export_yup=True,export_apply=False)
blob=target.read_bytes()
g=json.loads(blob[20:20+struct.unpack_from('<I',blob,12)[0]])
print('animations',[a['name'] for a in g['animations']])
prim=g['meshes'][0]['primitives']
print('attributes',prim[0]['attributes'],[a['name'] for a in g['materials']])
count=sum(g['accessors'][p['indices']]['count']//3 for p in prim)
print('geometry',len(g['meshes']),count)
assert len(g['meshes'])==1 and len(prim)==2 and count>=188512
assert {'COLOR_0','TEXCOORD_0','TEXCOORD_1','WEIGHTS_0'}<=prim[0]['attributes'].keys()
assert len(g['animations'])==9
