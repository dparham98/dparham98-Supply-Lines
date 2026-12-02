"""Rebuild the Sentinel's two battlefield casts on the finished working model, then save it.

blender -b GrailSentinel.blend -P upgrade_grail_sentinel.py
"""
import math

import bpy
from mathutils import Euler, Matrix, Quaternion, Vector


def update():
    bpy.context.view_layer.update()


def aim(bone, direction):
    """Swing a bone in armature space, retaining its roll."""
    swing = (bone.tail - bone.head).normalized().rotation_difference(Vector(direction).normalized())
    turn(bone, swing @ bone.matrix.to_quaternion())


def turn(bone, rotation):
    pos, _, scale = bone.matrix.decompose()
    bone.matrix = Matrix.LocRotScale(pos, rotation, scale)
    update()


def tilt(x=0, y=0, z=0):
    return Euler(tuple(math.radians(a) for a in (x, y, z))).to_quaternion()


def planted_leg(bones, side, ankle, foot_rotation):
    # Two-link leg with a forward knee. Keep the armored soles on the ground through the lunge.
    thigh, shin, foot = (bones[n + '.' + side] for n in ('thigh', 'shin', 'foot'))
    to_foot = ankle - thigh.head
    line = to_foot.normalized()
    a, b = thigh.length, shin.length
    reach = min(to_foot.length, a + b - 1e-6)
    along = (a*a + reach*reach - b*b)/(2*reach)
    outward = -.06 if side == 'R' else .06
    pole = Vector((outward, -1, 0))
    knee = thigh.head + line * along + (pole - pole.dot(line)*line).normalized()*math.sqrt(max(0, a*a - along*along))
    aim(thigh, knee - thigh.head)
    aim(shin, ankle - shin.head)
    turn(foot, foot_rotation)


# frame, body drop (m), body lean, raised-cup arm, forward pour, trailing cloth, halo scale
MIST = [
    (1, 0, 0, 0, 0, 0, .001),
    (3, .070, -.20, .10, 0, -.12, .001),
    (6, .032, -.34, .91, .07, -.32, .68),
    (9, .007, .63, 1, .87, .38, 1.04),
    (13, .019, 1, .94, 1, .93, 1.09),
    (17, .021, .88, .82, .96, 1, .93),
    (22, .014, .40, .37, .48, .56, .32),
    (26, .005, -.06, .08, .10, -.12, .001),
    (31, 0, 0, 0, 0, 0, .001),
]
# frame, body drop (m), shield advance, backward cloth impulse, hourglass flip (deg), halo scale
SLOW = [
    (1, 0, 0, 0, 0, .001),
    (3, .045, -.13, -.15, 0, .001),
    (6, .085, .92, .28, 32, .77),
    (8, .093, 1, .85, 105, 1.10),
    (12, .084, .98, 1.0, 180, 1.04),
    (16, .072, .93, .83, 180, .72),
    (21, .064, .88, .50, 180, .001),
    (26, .032, .56, .30, 233, .001),
    (31, .008, .14, -.12, 330, .001),
    (36, 0, 0, 0, 360, .001),
]


def rebuild_clips(rig):
    anim = rig.animation_data
    bones = rig.pose.bones
    anim.use_nla = False
    anim.action = bpy.data.actions['Rest']
    bpy.context.scene.frame_set(1)
    basis = {b.name: b.matrix_basis.copy() for b in bones}
    rest = {b.name: b.matrix.copy() for b in bones}
    def arm_direction(name):
        return rest[name].to_quaternion() @ Vector((0,1,0))
    def curve_arm(side, amount, upper_goal, fore_goal):
        for part, destination in (('upper_arm', upper_goal), ('forearm', fore_goal)):
            name = part + '.' + side
            direction = arm_direction(name).slerp(Vector(destination).normalized(), amount)
            aim(bones[name], direction)

    for name, beats in [('Mist', MIST), ('Slow', SLOW)]:
        action = bpy.data.actions[name]
        anim.action = action
        for fc in list(action.fcurves):
            action.fcurves.remove(fc)
        previous = {}
        for beat in beats:
            frame, drop = beat[:2]
            bpy.context.scene.frame_set(frame)
            for bone in bones:
                bone.matrix_basis = basis[bone.name]
            update()
            if name == 'Mist':
                _, _, lean, lift, pour, cloth, halo = beat
                offset = Vector((-.024*lift, -.048*lean, -drop))
                twist = -10*lean + 5*lift
            else:
                _, _, lean, cloth, flip, halo = beat
                offset = Vector((.063*lean, -.145*lean, -drop))
                twist = -15*lean
            hip = bones['pelvis'].matrix.copy()
            hip.translation += offset
            bones['pelvis'].matrix = hip
            update()
            for side in ('L','R'):
                foot = rest['foot.'+side]
                planted_leg(bones, side, foot.translation, foot.to_quaternion())

            for index in range(1,4):
                bone = bones[f'spine.{index:02}']
                turn(bone, tilt(4.3*lean*index, -lean, twist*index/3) @ rest[bone.name].to_quaternion())
            turn(bones['head'], tilt(4.5*lean, 2*lean, twist*.28) @ rest['head'].to_quaternion())

            if name == 'Mist':
                high_upper = Vector((-.65,-.28,.71))
                high_fore = Vector((-.20,-.29,.94))
                curve_arm('R', lift, high_upper.lerp(Vector((-.34,-.91,.32)),pour),
                          high_fore.lerp(Vector((-.12,-.97,.28)),pour))
                high_axis = Vector((-.23,-.32,.92)).lerp(Vector((-.10,-.94,-.30)),pour)
                cup_axis = arm_direction('GrailLip').slerp(high_axis.normalized(), lift)
                before = (bones['GrailLip'].tail-bones['GrailLip'].head).normalized()
                turn(bones['hand.R'], before.rotation_difference(cup_axis) @ bones['hand.R'].matrix.to_quaternion())
                curve_arm('L', lift*.77, (.18,-.32,-.94), (-.70,-.56,.44))
                turn(bones['hand.L'], tilt(-5*lift,6*lift,-9*lift) @ rest['hand.L'].to_quaternion())
            else:
                amount = max(0,lean)
                curve_arm('L', amount, (.36,-.89,-.27), (-.14,-.73,.69))
                turn(bones['hand.L'], tilt(-8*lean, -7*lean, -9*lean) @ rest['hand.L'].to_quaternion())
                bones['Hourglass'].rotation_quaternion = Quaternion((0,0,1), math.radians(-flip))
                curve_arm('R', amount*.78, (-.80,.18,-.58), (-.21,-.90,.38))
                turn(bones['hand.R'], tilt(6*lean,-8*lean,-14*lean) @ rest['hand.R'].to_quaternion())

            for i in range(1,4):
                bone = bones[f'cape.{i:02}']
                bone.rotation_quaternion = basis[bone.name].to_quaternion() @ tilt(-cloth*(6+3*i),0,cloth*(2+2*i))
            for i in range(1,3):
                bone = bones[f'tabard.{i:02}']
                bone.rotation_quaternion = basis[bone.name].to_quaternion() @ tilt(cloth*(4+3*i),0,-4*cloth)
            bones['HealStream'].scale = (.001,)*3
            bones['HaloEnergy'].scale = (halo,)*3
            for bone in bones:
                q = bone.rotation_quaternion.copy()
                if bone.name in previous:
                    q.make_compatible(previous[bone.name])
                    bone.rotation_quaternion = q
                previous[bone.name] = q
                for path in ('location','rotation_quaternion','scale'):
                    bone.keyframe_insert(data_path=path,frame=frame,group=bone.name)
        for fc in action.fcurves:
            for key in fc.keyframe_points:
                key.interpolation = 'BEZIER'
                key.handle_left_type = key.handle_right_type = 'AUTO_CLAMPED'
        strip = anim.nla_tracks[name].strips[0]
        strip.action_frame_start, strip.action_frame_end = beats[0][0], beats[-1][0]
        strip.frame_start, strip.frame_end = beats[0][0], beats[-1][0]
    anim.action = bpy.data.actions['Rest']
    bpy.context.scene.frame_set(1)


def make_translucent_energy_mat(old_name, name, tint, opacity, strength):
    material = bpy.data.materials.get(name) or bpy.data.materials[old_name]
    material.name = name
    material.use_nodes = True
    nodes = material.node_tree.nodes
    nodes.clear()
    p = nodes.new('ShaderNodeBsdfPrincipled')
    p.inputs['Base Color'].default_value = (*tint, 1)
    p.inputs['Emission Color'].default_value = (*tint, 1)
    p.inputs['Emission Strength'].default_value = strength
    p.inputs['Roughness'].default_value = .38
    p.inputs['Alpha'].default_value = opacity
    material.diffuse_color = (*tint, opacity)
    material.surface_render_method = 'BLENDED'
    material.use_backface_culling = True
    material.node_tree.links.new(p.outputs['BSDF'],nodes.new('ShaderNodeOutputMaterial').inputs['Surface'])


if __name__ == '__main__':
    rebuild_clips(bpy.data.objects['Marine_Rig'])
    make_translucent_energy_mat('Halo_Energy_Glow','fx_halo_energy',(1,.51,.13),.055,1.25)
    make_translucent_energy_mat('Heal_Stream_Core','fx_heal_stream_core',(1,.78,.33),.85,3.2)
    make_translucent_energy_mat('Heal_Stream_Outer','fx_heal_stream_outer',(1,.58,.13),.12,1.6)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
