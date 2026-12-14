"""Review the packed rig and produce 24 fps masters for the existing portrait player."""
import sys, bpy, math
from pathlib import Path
from mathutils import Matrix

s=bpy.context.scene
r=bpy.data.objects['Marine_Rig']
out=Path(__file__).resolve().parents[1]/'previews'
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
clips={'Rest':72,'Portrait_Command':72,'Portrait_Inspect':72,
       'Portrait_Listen':48,'Portrait_Nod':36,'Run':20,'Shoot':10,
       # The game's menu flourish (animate_round_table_marine_inspect.py, PR #275), not a portrait take.
       'Inspect':82}
GAME_CLIPS=('Run','Shoot','Inspect')
hud={'idle':'Rest','talking':'Portrait_Command','rifle':'Portrait_Inspect'}
def select(name):
    ad=r.animation_data
    ad.use_nla=False
    ad.action=None
    for b in r.pose.bones:b.matrix_basis=Matrix.Identity(4)
    ad.action=bpy.data.actions[name]
    ad.action_slot=ad.action.slots[0]
    s.frame_set(0)

def verify():
    assert r.animation_data.action.name=='Rest'
    assert len(r.data.collections['Expression'].bones)==18
    assert set(clips)==set(bpy.data.actions.keys())
    for n in ['Alden.png','Slate.png','Lakes.png']:assert bpy.data.images[n].packed_file
    meshes=[o for o in s.objects if o.type=='MESH' and o.parent==r]
    print('CHECK',len(meshes),'meshes',len(r.data.bones),'bones',sum(len(o.data.vertices) for o in meshes),'vertices')
    for o in meshes:
        assert any(m.type=='ARMATURE' and m.object==r for m in o.modifiers),o.name
        assert all(any(g.weight>0 for g in v.groups) for v in o.data.vertices),o.name
    initial=None
    bones=r.pose.bones
    for name,end in clips.items():
        select(name)
        assert r.animation_data.action.frame_range[:]==(0,end)
        motion=[]
        tip=[]
        for f in range(end+1):
            s.frame_set(f)
            state=[a for b in bones for row in b.matrix for a in row]
            assert all(map(math.isfinite,state))
            motion.append(state)
            if name not in GAME_CLIPS:
                assert all(bones['lid.'+side].location.length<.0024 for side in 'LR')
            tip.append(bones['tongue.tip'].location.length)
        assert any(v!=motion[0] for v in motion)
        if name=='Portrait_Command':assert max(tip)>.001
        if name not in GAME_CLIPS:
            if initial is None:initial=motion[0]
            assert max(abs(x-y) for x,y in zip(initial,motion[0]))<1e-5,name
            assert max(abs(x-y) for x,y in zip(initial,motion[-1]))<1e-5,name
        print('CHECK',name,'0..',end,'OK',flush=True)

if 'check' in args:verify()
if any(k in args for k in ('still','motion','portrait','studio')):
    pref=bpy.context.preferences.addons['cycles'].preferences
    try:
        pref.compute_device_type='OPTIX'
        pref.refresh_devices()
        if any(d.type=='OPTIX' for d in pref.devices):
            for d in pref.devices:d.use=d.type=='OPTIX'
            s.cycles.device='GPU'
            s.cycles.denoiser='OPTIX'
            print('CHECK OptiX')
    except (TypeError,RuntimeError):
        s.cycles.device='CPU'
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_mode='RGB'
    s.render.use_persistent_data=True
    s.render.image_settings.compression=10
    s.cycles.max_bounces=4
    s.cycles.samples=10

def render(cam,w,h,count,file,f):
    s.frame_set(f)
    s.camera=bpy.data.objects[cam]
    s.render.resolution_x=w
    s.render.resolution_y=h
    s.cycles.samples=count
    s.render.filepath=str(file)
    bpy.ops.render.render(write_still=True)

if 'motion' in args:
    frames=Path(args[args.index('motion')+1])
    frames.mkdir(parents=True,exist_ok=True)
    s.camera=bpy.data.objects['Portrait']
    s.render.resolution_x=720
    s.render.resolution_y=854
    s.frame_start=0
    s.frame_end=71
    for tag,name in hud.items():
        select(name)
        s.render.filepath=str(frames/(tag+'_####.png'))
        s.render.use_overwrite=False
        bpy.ops.render.render(animation=True)
    s.render.use_overwrite=True

if 'portrait' in args or 'still' in args:
    select('Rest')
    render('Portrait',1080,1281,40,out/'Portrait.png',0)
if 'still' in args:
    # Keep studio cameras neutral so the sky and landscape do not stretch.
    bg=next(n for n in s.world.node_tree.nodes if n.type=='MIX_SHADER')
    s.world.node_tree.links.remove(bg.inputs[0].links[0])
    bg.inputs[0].default_value=0
    for cam,w,h in [('Harness',1060,1490),('Reverse',1060,1490),('Performance',960,960)]:
        render(cam,w,h,32,out/(cam+'.png'),0)
    for name,f in [('Portrait_Listen',13),('Portrait_Nod',14),('Portrait_Command',55),('Run',5),('Shoot',5)]:
        select(name)
        if name.startswith('Portrait'):render('Performance',700,700,22,out/(name+'.png'),f)
        else:render('Harness',760,1000,16,out/(name+'.png'),f)
    bg.inputs[0].default_value=1
    select('Portrait_Inspect')
    render('Portrait',900,1068,32,out/'Portrait_Inspect.png',32)

