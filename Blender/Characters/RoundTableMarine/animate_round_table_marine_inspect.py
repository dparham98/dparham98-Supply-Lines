"""Author the Round Table Marine's `Inspect` action in RoundTableMarine.blend (docs/MAIN_MENU.md).

The faction preview in the main menu plays it now and then: from his rest pose (the carbine held across the body in
both hands) the Marine lifts the carbine, turns it to look over one side and then the other, and lowers it back to
the rest pose, where he holds position. The first and last frames are the rest pose exactly, so the clip joins the
rest pose without a pop. The legs and pelvis stay put.

Each key gives the carbine's place and turn relative to its rest pose; both arms are solved onto it (the right hand
on the grip, the left on the handguard, where they hold it at rest), the spine leans a little and the head looks at
a point along the barrel. Re-running replaces the action.

Run headlessly from the repo root, then export the GLB:
  blender --background Blender/Characters/RoundTableMarine/RoundTableMarine.blend --python Blender/Characters/RoundTableMarine/animate_round_table_marine_inspect.py
  blender --background Blender/Characters/RoundTableMarine/RoundTableMarine.blend --python Blender/Characters/RoundTableMarine/export_round_table_marine.py
Pass `-- --out <path>` to save elsewhere (for a look before committing to the working file).
"""

import math
import sys
from pathlib import Path
import bpy
from mathutils import Matrix, Quaternion, Vector

REPO_ROOT = Path(__file__).resolve().parents[3] if "__file__" in globals() else Path.cwd()
BLEND_PATH = REPO_ROOT / "Blender" / "Characters" / "RoundTableMarine" / "RoundTableMarine.blend"
ACTION = "Inspect"
FPS = 24

# Keys: frame, carbine grip offset from rest (m, armature space: +X his left, -Y forward, +Z up), yaw about the
# vertical (deg, + turns the muzzle to his left), pitch (deg, + muzzle up), roll about the barrel (deg), where along
# the barrel the head looks (0 grip .. 1 muzzle), spine lean forward (deg).
# None for the offset means the rest pose exactly.
KEYS = [
    (0,  None),
    # Up to port arms: the muzzle up and to his left, across the chest and clear of his face.
    (14, ((+0.00, -0.09, +0.05), +6.0, +44.0, +4.0, 0.30, 3.0)),
    # Turns it to look into one side, then holds a moment.
    (22, ((+0.00, -0.10, +0.06), +5.0, +46.0, +34.0, 0.28, 4.0)),
    (32, ((+0.00, -0.10, +0.06), +4.0, +46.0, +38.0, 0.30, 4.0)),
    # The other side.
    (42, ((+0.01, -0.10, +0.06), +2.0, +43.0, -24.0, 0.38, 3.5)),
    (50, ((+0.01, -0.10, +0.06), +2.0, +43.0, -27.0, 0.40, 3.5)),
    # Squares it up, looks up from it.
    (58, ((+0.00, -0.09, +0.05), +6.0, +44.0, +2.0, None, 1.5)),
    (64, ((+0.00, -0.09, +0.05), +6.0, +44.0, +2.0, None, 1.5)),
    # Back down to the rest pose, settling a touch past it.
    (74, ((+0.00, -0.005, -0.012), 0.0, -2.0, 0.0, None, 0.3)),
    (82, None),
]
## The most the head and neck turn to look at the carbine (deg), so the face stays in view.
LOOK_LIMIT = 26.0
UPPER_BODY_POLE_R = Vector((-0.75, +0.35, -0.55))
UPPER_BODY_POLE_L = Vector((+0.75, +0.35, -0.55))


def reset_pose(rig):
    for pb in rig.pose.bones:
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
        pb.scale = (1.0, 1.0, 1.0)
    bpy.context.view_layer.update()


def base_matrix(pb):
    """The bone's armature-space rotation with an identity basis, given its parent's current pose."""
    b = pb.bone
    if pb.parent:
        return pb.parent.matrix.to_3x3() @ (b.parent.matrix_local.to_3x3().inverted() @ b.matrix_local.to_3x3())
    return b.matrix_local.to_3x3()


def set_world_rotation(pb, m3):
    pb.rotation_quaternion = (base_matrix(pb).inverted() @ m3).to_quaternion()
    bpy.context.view_layer.update()


def swing_to(pb, direction):
    """Turn the bone so its +Y points along `direction`, with the least twist from its rest roll."""
    base = base_matrix(pb)
    y = base.col[1].normalized()
    q = y.rotation_difference(direction.normalized())
    set_world_rotation(pb, q.to_matrix() @ base)


def two_bone(shoulder, target, len1, len2, pole):
    to_t = target - shoulder
    dist = to_t.length
    d = max(abs(len1 - len2) + 0.02, min((len1 + len2) * 0.995, dist))
    fwd = to_t.normalized()
    bend = pole - fwd * pole.dot(fwd)
    bend.normalize()
    cos_a = max(-1.0, min(1.0, (len1 * len1 + d * d - len2 * len2) / (2.0 * len1 * d)))
    sin_a = math.sqrt(max(0.0, 1.0 - cos_a * cos_a))
    return shoulder + fwd * (len1 * cos_a) + bend * (len1 * sin_a), shoulder + fwd * d


def solve_arm(rig, side, wrist_target, hand_m3, pole):
    up = rig.pose.bones["upper_arm." + side]
    fo = rig.pose.bones["forearm." + side]
    hand = rig.pose.bones["hand." + side]
    len1 = (up.bone.tail_local - up.bone.head_local).length
    len2 = (fo.bone.tail_local - fo.bone.head_local).length
    shoulder = up.head.copy()
    elbow, wrist = two_bone(shoulder, wrist_target, len1, len2, pole)
    swing_to(up, elbow - shoulder)
    swing_to(fo, wrist - fo.head)
    set_world_rotation(hand, hand_m3)
    return (hand.head - wrist_target).length


def rot(axis, deg):
    return Matrix.Rotation(math.radians(deg), 3, axis)


def author(rig):
    ad = rig.animation_data or rig.animation_data_create()
    ad.use_nla = False
    old = bpy.data.actions.get(ACTION)
    if old is not None:
        bpy.data.actions.remove(old)
    action = bpy.data.actions.new(ACTION)
    action.use_fake_user = True
    ad.action = action

    reset_pose(rig)
    pose = rig.pose.bones
    # The rest pose, in armature space: the carbine, both hands relative to it, the elbows' bend.
    cb_m3 = pose["carbine"].matrix.to_3x3()
    cb_head = pose["carbine"].head.copy()
    barrel = (pose["muzzle"].tail - cb_head)
    to_cb = (cb_m3.inverted(), cb_head)
    rel = {}
    for side in ("R", "L"):
        hand = pose["hand." + side]
        rel[side] = (cb_m3.inverted() @ (hand.head - cb_head), cb_m3.inverted() @ hand.matrix.to_3x3())
    face_rest = Vector((0.0, -1.0, 0.0))
    head_rest = pose["head"].head.copy()

    bone_names = [pb.name for pb in pose]
    for frame, key in KEYS:
        bpy.context.scene.frame_set(frame)
        reset_pose(rig)
        if key is not None:
            offset, yaw, pitch, roll, look, lean = key
            # The spine leans in towards the carbine.
            for name, share in (("spine.01", 0.3), ("spine.02", 0.35), ("spine.03", 0.35)):
                set_world_rotation(pose[name], rot(Vector((1, 0, 0)), lean * share) @ base_matrix(pose[name]))
            # The carbine: rolled about its barrel, pitched about the horizontal across it, then yawed.
            axis = cb_m3.col[1].normalized()
            m = rot(axis, roll) @ cb_m3
            across = m.col[1].cross(Vector((0, 0, 1))).normalized()
            m = rot(Vector((0, 0, 1)), yaw) @ rot(across, pitch) @ m
            head = cb_head + Vector(offset)
            for side, pole in (("R", UPPER_BODY_POLE_R), ("L", UPPER_BODY_POLE_L)):
                local_pos, local_m3 = rel[side]
                err = solve_arm(rig, side, head + m @ local_pos, m @ local_m3, pole.normalized())
                if err > 0.01:
                    print(f"  f{frame:02d} hand.{side} off its grip by {err:.3f} m")
            # The head looks at a point along the barrel: a third of the turn in the neck, the rest in the head.
            if look is not None:
                target = head + m @ (cb_m3.inverted() @ barrel) * look
                want = (target - head_rest).normalized()
                q = face_rest.rotation_difference(want)
                if math.degrees(q.angle) > LOOK_LIMIT:
                    q = Quaternion().slerp(q, LOOK_LIMIT / math.degrees(q.angle))
                for name, share in (("neck", 0.35), ("head", 0.65)):
                    part = Quaternion().slerp(q, share)
                    set_world_rotation(pose[name], part.to_matrix() @ base_matrix(pose[name]))
        for name in bone_names:
            pb = pose[name]
            pb.keyframe_insert(data_path="location", frame=frame)
            pb.keyframe_insert(data_path="rotation_quaternion", frame=frame)
            pb.keyframe_insert(data_path="scale", frame=frame)
    for fc in action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'
            kp.handle_left_type = 'AUTO_CLAMPED'
            kp.handle_right_type = 'AUTO_CLAMPED'
        fc.update()

    # Its own NLA strip, as the Run and Shoot actions have, so the GLB export keeps it.
    for tr in list(ad.nla_tracks):
        if tr.name == ACTION:
            ad.nla_tracks.remove(tr)
    track = ad.nla_tracks.new()
    track.name = ACTION
    strip = track.strips.new(ACTION, 1, action)
    strip.action_frame_start = 0.0
    strip.action_frame_end = float(KEYS[-1][0])
    ad.action = bpy.data.actions.get("Shoot")
    bpy.context.scene.frame_set(0)
    reset_pose(rig)
    print(f"Authored {ACTION}: frames 0..{KEYS[-1][0]} at {FPS} fps ({KEYS[-1][0] / FPS:.2f} s).")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = Path(argv[argv.index("--out") + 1]) if "--out" in argv else BLEND_PATH
    rig = bpy.data.objects.get("Marine_Rig")
    if rig is None:
        bpy.ops.wm.open_mainfile(filepath=str(BLEND_PATH))
        rig = bpy.data.objects["Marine_Rig"]
    author(rig)
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print("SAVED", out)


if __name__ == "__main__":
    main()
