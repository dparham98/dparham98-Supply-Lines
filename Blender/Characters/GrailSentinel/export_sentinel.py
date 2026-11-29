"""Export the saved Sentinel armature, meshes, material slots and five gameplay actions to Godot.

Run from this file's directory with Blender in background mode:
blender -b GrailSentinel.blend -P export_sentinel.py
"""
from pathlib import Path
import bpy

root = Path(__file__).resolve().parents[3]
rig = bpy.data.objects['Marine_Rig']
actions = {'Rest', 'Run', 'Heal', 'Mist', 'Slow'}
assert {a.name for a in bpy.data.actions} == actions
rig.animation_data.action = None
rig.animation_data.use_nla = True
for track in rig.animation_data.nla_tracks:
    track.mute = False
bpy.context.scene.frame_set(1)
bpy.ops.object.select_all(action='DESELECT')
for obj in bpy.context.scene.objects:
    if obj.type in ('ARMATURE', 'MESH'):
        obj.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.export_scene.gltf(
    filepath=str(root/'assets/models/units/grail_sentinel.glb'),
    export_format='GLB',
    use_selection=True,
    export_animations=True,
    export_animation_mode='NLA_TRACKS',
    export_frame_range=False,
    export_anim_slide_to_zero=True,
    export_force_sampling=True,
    export_reset_pose_bones=True,
    export_def_bones=False,
    export_yup=True,
    export_extras=False,
)
