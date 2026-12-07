"""Pose and bake the Forester's in-place work and travel cycles at 24 fps."""
from math import cos, pi, radians, sin, sqrt

import bpy
from mathutils import Matrix, Quaternion, Vector

from arms_axe import AXIS, WING, centerline, workpiece

FPS = 24
PERIODS = {
    "Walk": 28, "Chop": 42, "Mine": 44, "Gather": 56,
    "Carry": 32, "Build": 44, "Till": 48, "CarryFood": 32, "PickFruit": 24,
}
SPEEDS = {"Walk": 1.16, "Carry": .84, "CarryFood": .84}
GRIPS = {"R": centerline(.235), "L": centerline(.648)}
V = Vector
I = Matrix.Identity(4)


def rx(angle):
    return Matrix.Rotation(radians(angle), 4, 'X')


def ry(angle):
    return Matrix.Rotation(radians(angle), 4, 'Y')


def rz(angle):
    return Matrix.Rotation(radians(angle), 4, 'Z')


def trans(point):
    return Matrix.Translation(V(point))


def pivot(point, rotation):
    return trans(point) @ rotation @ trans(-point)


def align(source, target, rotation):
    return trans(target) @ rotation @ trans(-source)


def frame_axes(axis, blade):
    y = V(axis).normalized()
    x = (V(blade) - y * V(blade).dot(y)).normalized()
    return Matrix((x, y, x.cross(y))).transposed()


def oriented(source, target, axis, blade):
    rotation = frame_axes(axis, blade) @ frame_axes(AXIS, WING).transposed()
    return align(source, target, rotation.to_4x4())


def sample(frame, points):
    """Cubic ease between distinct action landmarks, including scalar tuples."""
    for (a, start), (b, end) in zip(points, points[1:]):
        if frame <= b:
            t = min(1, max(0, (frame - a) / (b - a)))
            t = t * t * (3 - 2 * t)
            return tuple(v + (w - v) * t for v, w in zip(start, end))
    return points[-1][1]


def two_bone(a, c, pole, upper, lower):
    line = c - a
    d = line.length
    if d > upper + lower + .0003 or d < abs(upper - lower) - .0003:
        raise ValueError(f"Target distance {d:.4f}, permitted {abs(upper - lower):.4f}–{upper + lower:.4f}")
    axis = line.normalized()
    center = (upper * upper - lower * lower + d * d) / (2 * d)
    toward = pole - a
    normal = (toward - axis * toward.dot(axis)).normalized()
    return a + axis * center + normal * sqrt(max(0, upper * upper - center * center))


class Pose:
    """Build a single frame in armature space; local channels stay editable."""
    def __init__(self, rig):
        self.rig = rig
        self.bones = rig.data.bones
        self.rest = {b.name: b.matrix_local.copy() for b in self.bones}
        self.inv = {name: m.inverted() for name, m in self.rest.items()}
        self.previous = {}
        self.world = {}

    def parent(self, name):
        p = self.bones[name].parent
        return self.get(p.name) @ self.inv[p.name] @ self.rest[name] if p else self.rest[name]

    def get(self, name):
        return self.world[name] if name in self.world else self.parent(name)

    def delta(self, name):
        return self.get(name) @ self.inv[name]

    def bend(self, name, pitch=0, yaw=0, roll=0):
        if name in self.rest:
            rot = rz(yaw) @ ry(roll) @ rx(pitch)
            self.world[name] = self.parent(name) @ self.inv[name] @ pivot(self.rest[name].translation, rot) @ self.rest[name]

    def aim(self, name, start, end, transport):
        bone = self.bones[name]
        r = transport.to_3x3()
        direction = r @ (bone.tail_local - bone.head_local)
        out = (direction.rotation_difference(end - start).to_matrix() @ r @ self.rest[name].to_3x3()).to_4x4()
        out.translation = start
        self.world[name] = out

    def limb(self, names, end, pole, transport):
        a, b, c = names
        start = self.parent(a).translation
        try:
            joint = two_bone(start, end.translation, pole, self.bones[a].length, self.bones[b].length)
        except ValueError as err:
            raise ValueError(f"{a} from {start[:]} to {end.translation[:]}: {err}") from err
        self.aim(a, start, joint, transport)
        self.aim(b, joint, end.translation, transport)
        self.world[c] = end

    def record(self, frame):
        for name, world in self.world.items():
            local = self.parent(name).inverted() @ world
            loc, q, _ = local.decompose()
            if name in self.previous:
                q.make_compatible(self.previous[name])
            self.previous[name] = q.copy()
            pb = self.rig.pose.bones[name]
            pb.rotation_mode = 'QUATERNION'
            pb.rotation_quaternion = q
            pb.keyframe_insert("rotation_quaternion", frame=frame, group=name)
            if name in {"pelvis", "tool", "hammer", "load", "skirt.front", "skirt.back"}:
                pb.location = loc
                pb.keyframe_insert("location", frame=frame, group=name)


def footstep(pose, side, time, name):
    phase = (time / PERIODS[name] + (.5 if side == "L" else 0)) % 1.
    stride = SPEEDS[name] * PERIODS[name] / FPS
    contact = .555
    ankle = pose.rest["foot." + side].translation
    ball = pose.rest["toe." + side].translation
    if phase <= contact:
        offset = stride * (phase - contact / 2)
        turn = max(0, (phase - .48) / (contact - .48))
        pitch = 19 * turn * turn
        roll = pivot(ball, rx(pitch))
        return trans((0, offset, 0)) @ roll, trans((0, offset, 0))
    u = (phase - contact) / (1 - contact)
    blend = u * u * (3 - 2 * u)
    offset = stride * (contact / 2 + (1 - contact) * u - blend)
    h = (.130 if name == "Walk" else .090) * sin(pi * u) ** 1.4
    pitch, = sample(u, [(0, (19,)), (.32, (31,)), (.65, (6,)), (.81, (-10,)), (1, (0,))])
    s = 1 if side == "L" else -1
    turn = pivot(ball, rx(19)) @ ankle - ankle
    offset_y = offset + turn.y * (1 - blend)
    d = trans((s * .012 * sin(pi * u) ** 2, offset_y, h + turn.z * (1 - blend))) @ pivot(ankle, rx(pitch))
    toe = pivot(d @ ball, rx(-19 * (1 - blend))) @ d
    return d, toe


def body(p, d, spine, look, follow):
    x, y, z, pitch, yaw, roll = d
    hips = p.rest["pelvis"].translation
    p.world["pelvis"] = trans((x, y, z)) @ pivot(hips, rz(yaw) @ ry(roll) @ rx(pitch)) @ p.rest["pelvis"]
    bend, twist, sway = spine
    for name, portion in [("spine.01", .36), ("spine.02", .39), ("chest", .25)]:
        p.bend(name, bend * portion, twist * portion, sway * portion)
    nod, turn = look
    p.bend("neck", nod * .55, turn * .43)
    p.bend("head", nod * .45, turn * .57)
    drag, lateral = follow
    for i, name in enumerate(["braid.01", "braid.02", "braid.03"]):
        p.bend(name, drag * (.47 - .07 * i), 0, lateral * (.43 + .045 * i))


def stance(p, feet, close_squat=False):
    for side, (foot, toe) in feet.items():
        s = 1 if side == "L" else -1
        end = foot @ p.rest["foot." + side]
        low = min(1, max(0, (.57 - p.get("pelvis").translation.z) / .215))
        pole = V((s * ((.22 if side == "L" else .25) + (.19 if close_squat else .58) * low),
                  -.93 + (.08 if close_squat else .45) * low, .48 + .58 * low))
        p.limb(("thigh." + side, "shin." + side, "foot." + side), end, pole, I)
        p.world["toe." + side] = toe @ p.rest["toe." + side]
    hips = p.delta("pelvis")
    slopes = []
    for side in ["L", "R"]:
        a = p.world["thigh." + side].translation
        b = p.world["shin." + side].translation
        direction = hips.to_3x3().inverted() @ (b - a).normalized()
        slopes.append(min(0, direction.y))
    lead = -min(slopes)
    p.bend("skirt.front", -5 - 52 * lead, 0, (slopes[0] - slopes[1]) * 2.8)
    p.bend("skirt.back", 4 + 8 * lead)


def clamp_reach(p, side, target, margin=.008):
    shoulder = p.parent("upper_arm." + side).translation
    offset = target - shoulder
    u = p.bones["upper_arm." + side].length
    l = p.bones["forearm." + side].length
    min_r = abs(u - l) + .015
    max_r = u + l - margin
    if offset.length < 1e-5:
        return shoulder + V((0, -min_r, 0))
    if offset.length < min_r:
        return shoulder + offset.normalized() * min_r
    if offset.length > max_r:
        return shoulder + offset.normalized() * max_r
    return target


def arms(p, grips, lift=0, pole_mode="natural"):
    """Solve arm IK with anatomically tucked elbows (or legacy food-basket poles)."""
    chest = p.delta("chest")
    for side, (point, hand_delta) in grips.items():
        s = 1 if side == "L" else -1
        p.bend("clavicle." + side, -lift * .12, 0, -s * lift * .34)
        wrist = hand_delta @ p.rest["hand." + side]
        wrist.translation = clamp_reach(p, side, V(point), .008)
        if pole_mode == "legacy":
            pole = chest @ V((s * .59, .025, 1.02)) + V((0, lift * .0007, 0))
        elif pole_mode == "swing":
            # Elbows stay naturally down and slightly back/out beneath the shoulders during swings.
            pole = chest @ V((s * .34, .32, .72)) + V((0, -lift * .004, lift * .003))
        elif pole_mode == "carry":
            # Elbows tucked close behind ribs to support heavy carried loads cleanly.
            pole = chest @ V((s * .25, .48, .78))
        else:
            # Natural relaxed human elbow drop: down and behind the torso.
            pole = chest @ V((s * .28, .44, .78))
        p.limb(("upper_arm." + side, "forearm." + side, "hand." + side), wrist, pole, chest)


def haft_grips(p, delta, t_r=.235, t_l=.648):
    """Place both hands along the tool haft at custom ergonomic stations (t_r, t_l)."""
    out = {}
    for side, t, base_t in (("R", t_r, .235), ("L", t_l, .648)):
        rest_wrist = p.rest["hand." + side].translation + AXIS * (t - base_t)
        pt = delta @ rest_wrist
        out[side] = (pt, delta)
    return out


def stride_body(phase, loaded):
    w = cos(phase)
    s = sin(phase)
    if loaded:
        return ((-.020 * cos(phase - .40), -.014,
                 -.096 - .024 * cos(2 * phase - .36),
                 5.0, -4.4 * w, 2.2 * s),
                (8.0, 6.0 * w, -2.0 * s), (-4.0, -2.0 * w),
                (3.0 + 3.4 * sin(2 * phase - .2), 4.4 * sin(phase - .4)))
    return ((-.018 * cos(phase - .44), -.007,
             -.090 - .019 * cos(2 * phase - .39),
             2.0, -3.8 * w, 1.7 * s),
            (3.0, 5.8 * w, -1.6 * s), (-2.2, -2.0 * w),
            (2.2 + 2.9 * sin(2 * phase - .2), 3.8 * sin(phase - .4)))


def lower_stance(p, name, t):
    phase = 2 * pi * t / PERIODS[name]
    body(p, *stride_body(phase, name != "Walk"))
    stance(p, {s: footstep(p, s, t, name) for s in ("R", "L")})
    return phase


def fixed_feet(mode):
    marks = {"Chop": (.024, -.095, .082), "Build": (.017, -.060, .065), "Till": (.035, -.115, .10)}
    widen, right, left = marks[mode]
    return {s: (trans(((1 if s == "L" else -1) * widen, left if s == "L" else right, 0)),) * 2 for s in ("L", "R")}


def axe_walk_carry(p, phase):
    """Natural relaxed waist-level trail carry with elbows tucked smoothly by her sides."""
    chest = p.delta("chest")
    # Place the right hand naturally at right-front hip/waist height, haft angled gently down-left
    r_pt = chest @ V((-.22, -.26 + .018 * sin(phase), .97 + .010 * cos(2 * phase)))
    axis = (chest.to_3x3() @ V((.78, .08 + .06 * sin(phase), -.34))).normalized()
    blade = (chest.to_3x3() @ V((.08, -.82, -.56))).normalized()
    d = oriented(centerline(.28), r_pt, axis, blade)
    p.world["tool"] = d @ p.rest["tool"]
    arms(p, haft_grips(p, d, .28, .64), pole_mode="natural")


# ------------------------------------------------------------------------------
# CHOP (42 frames): Forward lumberjack felling stroke into a tree straight ahead (-Y)
# ------------------------------------------------------------------------------
def chop_work(p, t):
    # Landmarks: ready -> high right-shoulder windup -> powerful forward swing -> bite -> recover
    body_pts = [
        (0,  (.00, -.02, -.09,  6.,  -6.,  1.,  6.)),
        (12, (-.03, .03, -.06, -4., -24., -2., -5.)),
        (15, (-.03, .02, -.07,  0., -22., -2., -2.)),
        (20, (.01, -.07, -.15, 17.,  14.,  3., 15.)),
        (24, (.01, -.07, -.16, 18.,  15.,  3., 16.)),
        (32, (.00, -.03, -.11,  9.,   2.,  2.,  9.)),
        (42, (.00, -.02, -.09,  6.,  -6.,  1.,  6.)),
    ]
    x, y, z, pitch, yaw, roll, bend = sample(t, body_pts)
    w = 2 * pi * t / PERIODS["Chop"]
    body(p, (x, y, z, pitch, yaw, roll), (bend, -yaw * .32, -roll * .25),
         (5. - .38 * pitch, -yaw * .30), (3. * sin(w - .5) + .12 * bend, 3.8 * cos(w - .4)))
    # Planted wide lumberjack stance with subtle rear heel pivot on windup/drive
    drive, = sample(t, [(0, (0.,)), (13, (-1.,)), (21, (1.,)), (26, (.8,)), (42, (0.,))])
    l_foot = trans((.065, -.145, 0.))
    r_lift = max(0., drive)
    r_foot = trans((-.075, .135, .024 * r_lift)) @ pivot(V((-.074, -.105, .010)), rx(14. * r_lift))
    stance(p, {"L": (l_foot, l_foot), "R": (r_foot, trans((-.075, .135, 0.)))})

    # Right hand (t=0.32) + haft axis (head->butt) + blade (+WING cutting edge)
    tool_pts = [
        (0,  (-.16, -.30, 1.08,  .74,  .22, -.64,  .15, -.92, -.34)),
        (12, (-.23, -.17, 1.48,  .70, -.12, -.70,  .22, -.92,  .32)),
        (15, (-.22, -.20, 1.50,  .68, -.06, -.73,  .24, -.94,  .24)),
        (18, (-.14, -.40, 1.24,  .46,  .74, -.48,  .62, -.68, -.38)),
        (20, (-.04, -.43,  .97,  .32,  .93, -.16,  .90, -.36, -.22)),
        (24, (-.04, -.42,  .96,  .34,  .92, -.18,  .88, -.38, -.26)),
        (32, (-.12, -.35, 1.03,  .60,  .62, -.50,  .52, -.76, -.38)),
        (42, (-.16, -.30, 1.08,  .74,  .22, -.64,  .15, -.92, -.34)),
    ]
    path = sample(t, tool_pts)
    d = oriented(centerline(.32), V(path[:3]), path[3:6], path[6:9])
    p.world["tool"] = d @ p.rest["tool"]
    lift = max(0., (path[2] - 1.18) * 32.)
    arms(p, haft_grips(p, d, .32, .62), lift, pole_mode="swing")


# ------------------------------------------------------------------------------
# MINE (44 frames): Overhead two-handed pickaxe swing into Iron/Coal seam ahead (-Y)
# ------------------------------------------------------------------------------
def mine_work(p, t):
    body_pts = [
        (0,  (.00, -.02, -.10,  8.,  -4., 0.,  8.)),
        (14, (-.01, .04, -.05, -8.,  -6., 0., -8.)),
        (17, (-.01, .03, -.06, -5.,  -4., 0., -5.)),
        (22, (.01, -.08, -.23, 28.,   4., 1., 24.)),
        (26, (.01, -.08, -.24, 29.,   4., 1., 25.)),
        (35, (.00, -.04, -.14, 14.,  -2., 0., 13.)),
        (44, (.00, -.02, -.10,  8.,  -4., 0.,  8.)),
    ]
    x, y, z, pitch, yaw, roll, bend = sample(t, body_pts)
    w = 2 * pi * t / PERIODS["Mine"]
    body(p, (x, y, z, pitch, yaw, roll), (bend, -yaw * .25, -roll * .2),
         (6. - .42 * pitch, -yaw * .20), (3.5 * sin(w - .5) + .15 * bend, 2.5 * cos(w - .4)))
    drive, = sample(t, [(0, (0.,)), (15, (0.,)), (23, (1.,)), (29, (.6,)), (44, (0.,))])
    l_foot = trans((.075, -.140, 0.))
    r_foot = trans((-.075, .130, .022 * drive)) @ pivot(V((-.074, -.105, .010)), rx(12. * drive))
    stance(p, {"L": (l_foot, l_foot), "R": (r_foot, trans((-.075, .130, 0.)))})

    # Right hand (t=0.34), left hand (t=0.62) — high overhead hoist down to ground/seam strike
    tool_pts = [
        (0,  (-.09, -.34, 1.06,  .46,  .74, -.48,  .06, -.54, -.84)),
        (14, (-.08, -.15, 1.62,  .42, -.16, -.89, -.05, -.96,  .28)),
        (17, (-.08, -.18, 1.64,  .40, -.12, -.91, -.05, -.97,  .22)),
        (20, (-.07, -.38, 1.20,  .36,  .74, -.56,  .04, -.64, -.76)),
        (22, (-.06, -.50,  .78,  .28,  .90,  .32,  .02, -.35, -.94)),
        (26, (-.06, -.49,  .77,  .28,  .90,  .32,  .02, -.35, -.94)),
        (35, (-.08, -.37,  .96,  .44,  .80, -.40,  .05, -.50, -.86)),
        (44, (-.09, -.34, 1.06,  .46,  .74, -.48,  .06, -.54, -.84)),
    ]
    path = sample(t, tool_pts)
    d = oriented(centerline(.34), V(path[:3]), path[3:6], path[6:9])
    p.world["tool"] = d @ p.rest["tool"]
    lift = max(0., (path[2] - 1.20) * 35.)
    arms(p, haft_grips(p, d, .34, .62), lift, pole_mode="swing")


# ------------------------------------------------------------------------------
# TILL (48 frames): Broad field hoe chopping into soil & drawing furrow back
# ------------------------------------------------------------------------------
def till_work(p, t):
    # Ready -> lift & step forward -> plant broad hoe blade into soil -> draw furrow back -> lift
    body_pts = [
        (0,  (.00, -.02, -.12, 12.,  -4., 0., 10.)),
        (10, (-.01, -.04, -.10,  8.,  -6., 0.,  8.)),
        (17, (-.01, -.09, -.28, 30.,  -4., 1., 26.)),
        (21, (-.01, -.09, -.29, 31.,  -3., 1., 27.)),
        (33, (.01, -.02, -.20, 22.,   8., -1., 18.)),
        (40, (.01, -.02, -.14, 15.,   2., 0., 13.)),
        (48, (.00, -.02, -.12, 12.,  -4., 0., 10.)),
    ]
    x, y, z, pitch, yaw, roll, bend = sample(t, body_pts)
    w = 2 * pi * t / PERIODS["Till"]
    body(p, (x, y, z, pitch, yaw, roll), (bend, -yaw * .30, -roll * .25),
         (8. - .40 * pitch, -yaw * .22), (3. * sin(w - .6) + .12 * bend, 3. * cos(w - .45)))
    # Step forward into the hoe strike, shift weight back onto rear heel while drawing dirt back
    lunge, = sample(t, [(0, (0.,)), (14, (1.,)), (21, (1.,)), (33, (-.25,)), (48, (0.,))])
    heel_lift = max(0., lunge)
    l_foot = trans((.060, -.145 - .055 * heel_lift, 0.))
    r_foot = trans((-.065, .130, .024 * heel_lift)) @ pivot(V((-.074, -.105, .010)), rx(14. * heel_lift))
    stance(p, {"L": (l_foot, l_foot), "R": (r_foot, trans((-.065, .130, 0.)))})

    # Broad hoe held at t_r=0.30, t_l=0.64. Blade (+WING) faces down-and-slightly-back to pull soil.
    tool_pts = [
        (0,  (-.09, -.36,  .96,  .44,  .82,  .36,  .04,  .38, -.92)),
        (10, (-.10, -.40, 1.14,  .46,  .86,  .22,  .04,  .24, -.97)),
        (17, (-.09, -.46,  .60,  .34,  .74,  .58,  .02,  .60, -.80)),
        (21, (-.08, -.44,  .58,  .34,  .72,  .60,  .02,  .62, -.78)),
        (33, (-.05, -.28,  .68,  .46,  .52,  .72,  .05,  .70, -.71)),
        (40, (-.08, -.33,  .86,  .46,  .74,  .48,  .04,  .50, -.86)),
        (48, (-.09, -.36,  .96,  .44,  .82,  .36,  .04,  .38, -.92)),
    ]
    path = sample(t, tool_pts)
    d = oriented(centerline(.30), V(path[:3]), path[3:6], path[6:9])
    p.world["tool"] = d @ p.rest["tool"]
    lift = max(0., (path[2] - 1.05) * 28.)
    arms(p, haft_grips(p, d, .30, .64), lift, pole_mode="swing")


# ------------------------------------------------------------------------------
# CARRY (32 frames): Natural cradled carry for Wood (MaterialLoad), IronLoad, CoalLoad
# ------------------------------------------------------------------------------
BUNDLE = V((0, -.282, 1.130))
BUNDLE_GRIP = {s: V((x, -.305, 1.080)) for s, x in [("L", .180), ("R", -.180)]}
HAMMER_FACE = workpiece(.008, .138, 0)


def loaded_hands(p, delta):
    towards_load = frame_axes((1, 0, 0), (0, 0, -1)) @ frame_axes(AXIS, WING).transposed()
    targets = {}
    for side in ["R", "L"]:
        hand = align(GRIPS[side], BUNDLE_GRIP[side], towards_load.to_4x4())
        hand = delta @ hand
        targets[side] = ((hand @ p.rest["hand." + side]).translation, hand)
    return targets


def carry_delta(p, phase):
    # Comfortable mid-chest cradle with stride-lagged roll and heave, elbows tucked behind ribs.
    return (p.delta("chest") @ trans((-.005 * sin(phase - .4), -.012, .055 + .010 * sin(2 * phase - .65)))
            @ pivot(BUNDLE, rz(2.8 * sin(phase - .55)) @ ry(2.4 * sin(phase - .3)) @ rx(-5.5 + 1.6 * sin(2 * phase - .3))))


def carry_food(p, phase, picking=False):
    from harvest_trug import CENTER, GRIP
    hip = p.get("pelvis").translation - p.rest["pelvis"].translation
    delta = trans((hip.x * .65, -.006, hip.z * .54 + .006 * cos(2 * phase - .4))) @ pivot(
        CENTER, rz(1.3 * cos(phase - .30)) @ rx(-.8 + .7 * sin(2 * phase)) @ ry(.95 * sin(phase - .15)))
    if picking:
        delta = trans((.055, -.065, hip.z * .45)) @ delta
    p.world["load"] = delta @ p.rest["load"]
    grip_rotation = frame_axes((1, 0, 0), (0, 0, -1)) @ frame_axes(AXIS, WING).transposed()
    hands = {}
    for s in ("R", "L"):
        hand = delta @ align(GRIPS[s], GRIP[s], grip_rotation.to_4x4())
        hands[s] = ((hand @ p.rest["hand." + s]).translation, hand)
    arms(p, hands, pole_mode="legacy")


# ------------------------------------------------------------------------------
# GATHER (56 frames): Grounded half-kneel bare-hand pickup for loose piles & crates
# ------------------------------------------------------------------------------
def gather(p, t):
    kneel, = sample(t, [(0, (.70,)), (8, (1.,)), (20, (1.,)), (27, (.60,)),
                        (33, (.96,)), (45, (1.,)), (51, (.74,)), (56, (.70,))])
    yaw, pitch = sample(t, [(0, (4., 34.)), (8, (11., 45.)), (17, (-4., 42.)), (26, (2., 28.)),
                            (33, (-12., 45.)), (43, (4., 42.)), (50, (-2., 30.)), (56, (4., 34.))])
    pelvis_z = -.38 - .12 * kneel
    body(p, (.012, -.08 - .04 * kneel, pelvis_z, pitch, yaw, 1.2),
         (26. + 12. * kneel, -yaw * .32, 0.), (-16. - 6. * kneel, -yaw * .35),
         (4., 2.8 * sin(2 * pi * t / PERIODS["Gather"])))
    left_foot = trans((.060, -.235, 0.))
    right_foot = trans((-.060, .165, .046)) @ pivot(V((-.074, -.105, .010)), rx(25))
    stance(p, {"L": (left_foot, left_foot), "R": (right_foot, trans((-.060, .165, 0.)))}, close_squat=True)
    l_pts = sample(t, [(0, (.14, -.32, .56)), (8, (.20, -.44, .24)), (15, (.08, -.42, .22)), (24, (.12, -.28, .62)),
                       (31, (.18, -.42, .25)), (38, (.06, -.41, .22)), (46, (.11, -.28, .62)), (56, (.14, -.32, .56))])
    r_pts = sample(t, [(0, (-.14, -.32, .56)), (9, (-.19, -.44, .23)), (16, (-.07, -.42, .21)), (25, (-.12, -.28, .62)),
                       (32, (-.21, -.44, .24)), (40, (-.08, -.41, .21)), (48, (-.12, -.28, .62)), (56, (-.14, -.32, .56))])
    hp, = sample(t, [(0, (-18.,)), (10, (-48.,)), (24, (-14.,)), (36, (-48.,)), (48, (-14.,)), (56, (-18.,))])
    targets = {}
    for side, pt in (("L", l_pts), ("R", r_pts)):
        s = 1 if side == "L" else -1
        hand_d = align(p.rest["hand." + side].translation, V(pt), rx(hp) @ rz(s * 12))
        targets[side] = (pt, hand_d)
    arms(p, targets, 1.5, pole_mode="natural")
    openness, = sample(t, [(0, (.25,)), (8, (.88,)), (16, (.08,)), (25, (.15,)),
                           (32, (.88,)), (40, (.08,)), (48, (.20,)), (56, (.25,))])
    return {"R": openness, "L": openness}


def pick_fruit(p, frame):
    reach, fingers = sample(frame, [
        (0, (.0, .35)), (7, (.88, .95)), (10, (1., .9)),
        (13, (.96, .12)), (21, (.0, .13)), (24, (.0, .35))])
    body(p, (0, -.05 - .05 * reach, -.16 - .19 * reach, 11 + 21 * reach, 0, 0),
         (10 + 13 * reach, -3 * reach, 0), (10 + 12 * reach, 2), (3, 0))
    stance(p, fixed_feet("Build"))
    carry_food(p, 0, picking=True)
    wrist = p.world["hand.R"].translation
    target = wrist.lerp(V((-.18, -.53, .57)), reach)
    target = clamp_reach(p, "R", target, .004)
    delta = p.delta("hand.R")
    arms(p, {"R": (target, delta)}, pole_mode="legacy")
    return {"L": 0., "R": fingers}


# ------------------------------------------------------------------------------
# BUILD (44 frames): Clean steel framing hammer cycle with natural tucked elbows
# ------------------------------------------------------------------------------
def build_work(p, t):
    up, = sample(t, [(0, (.22,)), (9, (1.0,)), (11, (.96,)), (16, (0.,)), (19, (.05,)),
                     (24, (.72,)), (26, (.70,)), (31, (0.,)), (34, (.04,)), (39, (.16,)), (44, (.22,))])
    lean = 1. - up
    yaw = -16. * up + 10. * lean
    body(p, (-.012 - .014 * lean, -.040 - .022 * lean, -.095 - .052 * lean, 10. + 10. * lean, yaw, 2.0 - 3.2 * up),
         (9. + 9. * lean, -yaw * .38, -2.0), (7. - 5. * lean, -yaw * .32), (3. + 4.5 * up, 2. - 3. * lean))
    l_foot = trans((.058, -.130, 0.))
    r_lift = max(0., up - .25)
    r_foot = trans((-.065, .110, .022 * r_lift)) @ pivot(V((-.074, -.105, .010)), rx(12. * r_lift))
    stance(p, {"L": (l_foot, l_foot), "R": (r_foot, trans((-.065, .110, 0.)))})

    # Framing hammer held cleanly in right hand (t=0.255): clear windup outside right shoulder -> crisp strike forward
    strike_pt = V((-.05, -.54, .82))
    head = strike_pt + V((-.29 * up, .20 * up, .66 * up))
    axis = (.26, .92 - .44 * up, -.16 - .76 * up)
    blade = (-.10 * up, -.36 * up, -1.)
    d = oriented(HAMMER_FACE, head, axis, blade)
    p.world["hammer"] = d @ p.rest["hammer"]
    grips = {"R": haft_grips(p, d, .255, .648)["R"]}
    # Left bracing hand holds/steadies timber naturally in front with tucked elbow
    brace_shift = sample(t, [(0, (0., 0., 0.)), (18, (.012, -.018, -.010)), (33, (-.008, -.012, 0.)), (44, (0., 0., 0.))])
    l_target = V((.14 + brace_shift[0], -.40 + brace_shift[1], .86 + brace_shift[2]))
    left = align(p.rest["hand.L"].translation, l_target, rx(14) @ ry(-36) @ rz(-14))
    grips["L"] = (l_target, left)
    arms(p, grips, 6. * up, pole_mode="natural")
    return {"L": .58, "R": 0.}


def set_digits(p, openness, frame):
    from rig import open_hand
    for side, amount in openness.items():
        open_hand(p.rig, side, amount)
        for bone in p.rig.pose.bones:
            if bone.name.endswith("." + side) and bone.name.split(".")[0] in {"thumb", "index", "middle", "ring", "pinky"}:
                q = bone.rotation_quaternion.copy()
                if bone.name in p.previous:
                    q.make_compatible(p.previous[bone.name])
                p.previous[bone.name] = q.copy()
                bone.rotation_quaternion = q
                bone.keyframe_insert("rotation_quaternion", frame=frame, group=bone.name)


def make_pose(p, name, t):
    p.world.clear()
    if name in SPEEDS:
        wave = lower_stance(p, name, t)
        if name == "Walk":
            axe_walk_carry(p, wave)
        elif name == "CarryFood":
            carry_food(p, wave)
        else:
            d = carry_delta(p, wave)
            p.world["load"] = d @ p.rest["load"]
            arms(p, loaded_hands(p, d), pole_mode="carry")
    elif name == "Chop":
        chop_work(p, t)
    elif name == "Mine":
        mine_work(p, t)
    elif name == "Till":
        till_work(p, t)
    elif name == "PickFruit":
        return pick_fruit(p, t)
    elif name == "Gather":
        return gather(p, t)
    elif name == "Build":
        return build_work(p, t)
    return {"R": 0., "L": 0.}


def build_actions(rig):
    scene = bpy.context.scene
    scene.render.fps, scene.render.fps_base = FPS, 1.
    data = rig.animation_data_create()
    actions = {}
    for name, period in PERIODS.items():
        pose = Pose(rig)
        existing = data.nla_tracks.get(name)
        if existing:
            prior = existing.strips[0].action if existing.strips else None
            data.nla_tracks.remove(existing)
            if prior and prior.name == name:
                prior.use_fake_user = False
                if prior.users == 0:
                    bpy.data.actions.remove(prior)
        for pb in rig.pose.bones:
            pb.matrix_basis = I
        action = bpy.data.actions.new(name)
        data.action = action
        for frame in range(1, period + 2):
            try:
                opened = make_pose(pose, name, (frame - 1) % period)
                pose.record(frame)
                if any(pb.name.startswith("index.") for pb in rig.pose.bones):
                    set_digits(pose, opened, frame)
            except Exception as err:
                raise RuntimeError(f"{name} frame {frame}: {err}") from err
        for curve in action.fcurves:
            for key in curve.keyframe_points:
                key.interpolation = 'LINEAR'
        action.use_fake_user = True
        action.use_cyclic = True
        if name in SPEEDS:
            action["forward_speed_mps"] = SPEEDS[name]
        actions[name] = action
        data.action = None
        track = data.nla_tracks.new()
        track.name = name
        strip = track.strips.new(name, 1, action)
        strip.extrapolation = 'NOTHING'
        track.mute = True
    for pb in rig.pose.bones:
        pb.matrix_basis = I
    scene.frame_start, scene.frame_end = 1, max(PERIODS.values())
    scene.frame_set(0)
    bpy.context.view_layer.update()
    return actions
