"""Run with Blender 4.5 background, factory startup."""
from pathlib import Path
import bpy,sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
sys.dont_write_bytecode=True
bpy.ops.wm.read_factory_settings(use_empty=True)
import workshop as lib
lib.palette()
import greatcoat,kit,studio,legs
lib.collection('02   /   Greatcoat and field gear')
greatcoat.build()
lib.collection('03   /   Shoulder plates and sleeves')
kit.build()
def collect_new(module,group,bone=None):
    before=set(bpy.data.objects)
    module.build()
    for ob in set(bpy.data.objects)-before:
        if ob.type!='MESH': continue
        if group not in list(ob.users_collection):
            for c in list(ob.users_collection):c.objects.unlink(ob)
            group.objects.link(ob)
        if bone:
            ob.vertex_groups.new(name=bone).add(list(range(len(ob.data.vertices))),1,'REPLACE')
collect_new(legs,lib.collection('04   /   Trousers and boots'))
import props,portrait
lib.collection('05   /   Prosthesis, glove and props')
props.build()
collect_new(portrait,lib.collection('01   /   Head and optics'),'head')
import motion
rig=motion.build()
studio.setup()
sc=bpy.context.scene
sc.name='Deforester   /   Cyborgs'
sc.render.filepath='//previews/Deforester'
sc.frame_start=0
sc.frame_end=72
from mathutils import Vector as V
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.region_3d.view_rotation=V((.36,1,-.14)).to_track_quat('-Z','Y')
            space.region_3d.view_perspective='ORTHO'
            space.region_3d.view_distance=3.36
            space.region_3d.view_location=(0,-.06,.967)
            space.overlay.show_overlays=False
            space.shading.type='MATERIAL'
            space.shading.studiolight_background_alpha=0
            space.shading.studiolight_rotate_z=.46
        elif area.type=='DOPESHEET_EDITOR' and screen.name=='Layout':
            area.spaces.active.ui_mode='ACTION'
            area.spaces.active.show_region_channels=True
rig.data.collections['Body'].is_visible=True
bpy.ops.object.select_all(action='DESELECT')
rig.select_set(True)
bpy.context.view_layer.objects.active=rig
guide=bpy.data.texts.new('START HERE')
guide.write("""DEFORESTER    /    SUPPLY LINES
The Deforester armature is selected. Toggle overlays with Shift Alt Z, then use Pose Mode.
Choose an action in the Action Editor, then set the end frame to the value below.
All actions start on frame 0 at 24 fps.

Rest      72    Breathing and scan
Shoot     14    Shot on frame 3
Rev       48    Two revs and a complete revolution of the chain
Build     64    Two welds on frames 10–25 and 39–53
Hack      30    Felling swing
Run       20    In-place locomotion
Carry     24    Loaded stride
CarryIdle 72    Loaded rest
Die      100    One-shot fall

The chain and effects bone collections start hidden. The links are fully keyed.
Change team_color on the helmet, shoulders or yoke to update all three.
F12 renders the current frame with the hidden studio. The complexion and iris
are packed into this file. The male anatomical base is Dan Ulrich's CC0 mesh
from Blender Studio Human Base Meshes v1.4.1.
""")
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(here.parent/'Deforester.blend'),compress=True)
