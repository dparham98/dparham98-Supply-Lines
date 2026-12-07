"""Pose and bake the Forester's in-place work and travel cycles at 24 fps."""
from math import cos, pi, radians, sin, sqrt

import bpy
from mathutils import Matrix, Quaternion, Vector

from arms_axe import AXIS, WING, centerline

FPS = 24
PERIODS = {"Walk": 28, "Chop": 42, "Gather": 60, "Carry": 32, "Build": 48, "Till": 48, "CarryFood": 32, "PickFruit": 24}
SPEEDS = {"Walk": 1.16, "Carry": .84, "CarryFood": .84}
GRIPS = {"R": centerline(.235), "L": centerline(.648)}
V = Vector
I = Matrix.Identity(4)


def rx(angle):
    return Matrix.Rotation(radians(angle),4,'X')


def ry(angle):
    return Matrix.Rotation(radians(angle),4,'Y')


def rz(angle):
    return Matrix.Rotation(radians(angle),4,'Z')


def trans(point):
    return Matrix.Translation(V(point))


def pivot(point, rotation):
    return trans(point) @ rotation @ trans(-point)


def align(source, target, rotation):
    return trans(target) @ rotation @ trans(-source)


def frame_axes(axis, blade):
    y=V(axis).normalized()
    x=(V(blade)-y*V(blade).dot(y)).normalized()
    return Matrix((x,y,x.cross(y))).transposed()


def oriented(source, target, axis, blade):
    rotation=frame_axes(axis,blade) @ frame_axes(AXIS,WING).transposed()
    return align(source,target,rotation.to_4x4())


def sample(frame, points):
    """Cubic ease between distinct action landmarks, including scalar tuples."""
    for (a, start),(b, end) in zip(points,points[1:]):
        if frame<=b:
            t=min(1,max(0,(frame-a)/(b-a)))
            t=t*t*(3-2*t)
            return tuple(v+(w-v)*t for v,w in zip(start,end))
    return points[-1][1]


def two_bone(a, c, pole, upper, lower):
    line=c-a
    d=line.length
    if d>upper+lower+.0003 or d<abs(upper-lower)-.0003:
        raise ValueError(f"Target distance {d:.4f}, permitted {abs(upper-lower):.4f}–{upper+lower:.4f}")
    axis=line.normalized()
    center=(upper*upper-lower*lower+d*d)/(2*d)
    toward=pole-a
    normal=(toward-axis*toward.dot(axis)).normalized()
    return a+axis*center+normal*sqrt(max(0,upper*upper-center*center))


class Pose:
    """Build a single frame in armature space; local channels stay editable."""
    def __init__(self, rig):
        self.rig=rig
        self.bones=rig.data.bones
        self.rest={b.name:b.matrix_local.copy() for b in self.bones}
        self.inv={name:m.inverted() for name,m in self.rest.items()}
        self.previous={}
        self.world={}

    def parent(self, name):
        p=self.bones[name].parent
        return self.get(p.name)@self.inv[p.name]@self.rest[name] if p else self.rest[name]

    def get(self, name):
        return self.world[name] if name in self.world else self.parent(name)

    def delta(self, name):
        return self.get(name)@self.inv[name]

    def bend(self, name, pitch=0, yaw=0, roll=0):
        if name in self.rest:
            rot=rz(yaw)@ry(roll)@rx(pitch)
            self.world[name]=self.parent(name)@self.inv[name]@pivot(self.rest[name].translation,rot)@self.rest[name]

    def aim(self,name,start,end,transport):
        bone=self.bones[name]
        r=transport.to_3x3()
        direction=r@(bone.tail_local-bone.head_local)
        out=(direction.rotation_difference(end-start).to_matrix()@r@self.rest[name].to_3x3()).to_4x4()
        out.translation=start
        self.world[name]=out

    def limb(self,names,end,pole,transport):
        a,b,c=names
        start=self.parent(a).translation
        try:
            joint=two_bone(start,end.translation,pole,self.bones[a].length,self.bones[b].length)
        except ValueError as err:
            raise ValueError(f"{a} from {start[:]} to {end.translation[:]}: {err}") from err
        self.aim(a,start,joint,transport)
        self.aim(b,joint,end.translation,transport)
        self.world[c]=end

    def record(self, frame):
        for name,world in self.world.items():
            local=self.parent(name).inverted() @ world
            loc,q,_=local.decompose()
            if name in self.previous:
                q.make_compatible(self.previous[name])
            self.previous[name]=q.copy()
            pb=self.rig.pose.bones[name]
            pb.rotation_mode='QUATERNION'
            pb.rotation_quaternion=q
            pb.keyframe_insert("rotation_quaternion",frame=frame,group=name)
            if name in {"pelvis","tool","hammer","load","skirt.front","skirt.back"}:
                pb.location=loc
                pb.keyframe_insert("location",frame=frame,group=name)


def footstep(pose,side,time,name):
    phase=(time/PERIODS[name]+(.5 if side=="L" else 0))%1.
    stride=SPEEDS[name]*PERIODS[name]/FPS
    contact=.555
    ankle=pose.rest["foot."+side].translation
    ball=pose.rest["toe."+side].translation
    # Constant rearward ground speed while planted cancels the actor's travel.
    if phase<=contact:
        offset=stride*(phase-contact/2)
        turn=max(0,(phase-.48)/(contact-.48))
        pitch=19*turn*turn
        roll=pivot(ball,rx(pitch))
        return trans((0,offset,0))@roll,trans((0,offset,0))
    u=(phase-contact)/(1-contact)
    # Hermite endpoint velocities are the same as the planted velocity.
    blend=u*u*(3-2*u)
    offset=stride*(contact/2+(1-contact)*u-blend)
    h=(.130 if name=="Walk" else .090)*sin(pi*u)**1.4
    pitch,=sample(u,[(0,(19,)),(.32,(31,)),(.65,(6,)),(.81,(-10,)),(1,(0,))])
    s=1 if side=="L" else -1
    turn=pivot(ball,rx(19))@ankle-ankle
    offset_y=offset+turn.y*(1-blend)
    d=trans((s*.012*sin(pi*u)**2,offset_y,h+turn.z*(1-blend)))@pivot(ankle,rx(pitch))
    toe=pivot(d@ball,rx(-19*(1-blend)))@d
    return d,toe


def body(p,d,spine,look,follow):
    # d = lateral/fore/vertical offset, pelvic pitch/yaw/roll.
    x,y,z,pitch,yaw,roll=d
    hips=p.rest["pelvis"].translation
    p.world["pelvis"]=trans((x,y,z))@pivot(hips,rz(yaw)@ry(roll)@rx(pitch))@p.rest["pelvis"]
    bend,twist,sway=spine
    for name,portion in [("spine.01",.36),("spine.02",.39),("chest",.25)]:
        p.bend(name,bend*portion,twist*portion,sway*portion)
    nod,turn=look
    p.bend("neck",nod*.55,turn*.43)
    p.bend("head",nod*.45,turn*.57)
    drag,lateral=follow
    for i,name in enumerate(["braid.01","braid.02","braid.03"]):
        p.bend(name,drag*(.47-.07*i),0,lateral*(.43+.045*i))


def stance(p,feet,close_squat=False):
    for side,(foot,toe) in feet.items():
        s=1 if side=="L" else -1
        end=foot@p.rest["foot."+side]
        low=min(1,max(0,(.57-p.get("pelvis").translation.z)/.215))
        pole=V((s*((.22 if side=="L" else .25)+(.19 if close_squat else .58)*low),
                -.93+(.08 if close_squat else .45)*low,.48+.58*low))
        p.limb(("thigh."+side,"shin."+side,"foot."+side),end,pole,I)
        p.world["toe."+side]=toe@p.rest["toe."+side]
    hips=p.delta("pelvis")
    # The front apron always clears the leading thigh while its waist stays pinned.
    slopes=[]
    for side in ["L","R"]:
        a=p.world["thigh."+side].translation
        b=p.world["shin."+side].translation
        direction=hips.to_3x3().inverted()@(b-a).normalized()
        slopes.append(min(0,direction.y))
    lead=-min(slopes)
    p.bend("skirt.front",-5-52*lead,0,(slopes[0]-slopes[1])*2.8)
    p.bend("skirt.back",4+8*lead)


def arms(p, grips, lift=0):
    chest=p.delta("chest")
    for side,(point,hand_delta) in grips.items():
        s=1 if side=="L" else -1
        p.bend("clavicle."+side,-lift*.12,0,-s*lift*.34)
        wrist=hand_delta@p.rest["hand."+side]
        wrist.translation=point
        pole=chest@V((s*.59,.025,1.02))+V((0,lift*.0007,0))
        p.limb(("upper_arm."+side,"forearm."+side,"hand."+side),wrist,pole,chest)


def object_grips(p,delta):
    return {s:((delta@p.rest["hand."+s]).translation,delta) for s in ("R","L")}


def stride_body(phase,loaded):
    w=cos(phase)
    s=sin(phase)
    if loaded:
        return ((-.022*cos(phase-.40),-.016,
                 -.096-.024*cos(2*phase-.36),
                 5.0,-4.6*w,2.4*s),
                (8.5,6.4*w,-2.2*s),(-4.2,-2.2*w),
                (3.0+3.6*sin(2*phase-.2),4.6*sin(phase-.4)))
    return ((-.018*cos(phase-.44),-.007,
             -.092-.019*cos(2*phase-.39),
             1.8,-3.5*w,1.65*s),
            (2.7,5.5*w,-1.5*s),(-2.3,-1.8*w),
            (2+2.9*sin(2*phase-.2),3.8*sin(phase-.4)))


def lower_stance(p,name,t):
    phase=2*pi*t/PERIODS[name]
    body(p,*stride_body(phase,name!="Walk"))
    stance(p,{s:footstep(p,s,t,name) for s in ("R","L")})
    return phase


def axe_carry(p,phase):
    chest=p.delta("chest")
    anchor=(GRIPS["L"]+GRIPS["R"])*.5
    d=chest@trans((0,-.010,.012+.007*cos(2*phase-.4)))@pivot(anchor,ry(2*sin(phase))@rx(-3+2*sin(2*phase)))
    p.world["tool"]=d@p.rest["tool"]
    arms(p,object_grips(p,d))


def fixed_feet(mode):
    marks={"Chop":(.024,-.095,.082),"Build":(.017,-.060,.065),"Till":(.035,-.115,.10)}
    widen,right,left=marks[mode]
    return {s:(trans(((1 if s=="L" else -1)*widen,left if s=="L" else right,0)),)*2 for s in ("L","R")}


def till_feet(t):
    lunge,=sample(t,[(0,(0.,)),(14,(1.,)),(22,(1.,)),(34,(-.35,)),(48,(0.,))])
    ankle_r=V((-.074, .004, .113))
    ball_r=V((-.074, -.105, .010))
    heel_lift=max(0., lunge)
    right_foot=trans((-.038, .105, .022*heel_lift))@pivot(ball_r, rx(14*heel_lift))
    left_foot=trans((.042, -.135-.055*max(0.,lunge), .010*(1-max(0.,lunge))))
    return {"L":(left_foot, left_foot), "R":(right_foot, trans((-.038, .105, 0)))}


# These are upper-grip, haft-axis and blade-edge landmarks. Both closed hands
# and the two grip wraps travel under the same rigid transform through each cut.
CHOP=[
    (0,(-.12,-.29,1.16, .69,.02,-.72, 0,-.82,-.50)),
    (9,(-.19,-.22,1.48, .49,-.06,-.87, 0,-.96,.17)),
    (13,(-.19,-.15,1.55, .45,-.09,-.89, 0,-.97,.18)),
    (16,(-.18,-.33,1.43, .53,.65,-.55, 0,-.76,-.65)),
    (20,(-.14,-.47,.90, .52,.72,.46, 0,.25,-.97)),
    (22,(-.14,-.455,.89, .52,.72,.46, 0,.25,-.97)),
    (26,(-.13,-.443,.925, .52,.74,.40, 0,.21,-.98)),
    (32,(-.12,-.37,1.06, .65,.71,-.26, 0,-.63,-.78)),
    (42,(-.12,-.29,1.16, .69,.02,-.72, 0,-.82,-.50))]

TILL=[
    (0,(-.13,-.37,.91, .55,.71,.44, 0,.27,-.96)),
    (8,(-.15,-.37,1.02, .58,.76,.29, 0,.19,-.98)),
    (12,(-.16,-.42,.96, .46,.78,.42, 0,.29,-.96)),
    (17,(-.14,-.54,.407, .33,.68,.65, 0,.48,-.88)),
    (21,(-.13,-.52,.402, .31,.66,.68, 0,.43,-.90)),
    (30,(-.105,-.36,.428, .39,.50,.77, 0,.40,-.90)),
    (36,(-.12,-.31,.66, .46,.49,.74, 0,.44,-.90)),
    (43,(-.13,-.35,.83, .55,.67,.50, 0,.34,-.94)),
    (48,(-.13,-.37,.91, .55,.71,.44, 0,.27,-.96))]


def axe_work(p,name,t):
    if name=="Chop":
        points=[(0,(.00,.00,-.076,5,4,2,5)),(12,(-.042,.035,-.073,-5,13,0,-7)),
                (16,(-.028,.012,-.087,2,7,1,1)),(20,(.007,-.065,-.124,14,-11,3,12)),
                (24,(.011,-.06,-.138,15,-12,3,13)),(33,(.003,-.025,-.092,8,-2,4,8)),
                (42,(.00,.00,-.076,5,4,2,5))]
    else:
        points=[(0,(.013,-.032,-.145,17,-5,3,12)),(9,(-.007,-.055,-.170,20,0,2,14)),
                (17,(-.035,-.10,-.384,36,7,2,32)),(22,(-.04,-.11,-.385,37,6,1,33)),
                (31,(.01,-.077,-.378,33,-6,-2,29)),(38,(.029,-.04,-.186,21,-10,-3,17)),
                (48,(.013,-.032,-.145,17,-5,3,12))]
    x,y,z,pitch,yaw,roll,bend=sample(t,points)
    if name=="Till":
        z-=.043
    w=2*pi*t/PERIODS[name]
    body(p,(x,y,z,pitch,yaw,roll),(bend, -yaw*.36,-roll*.3),
         (6-.44*pitch,-yaw*.28),(3*sin(w-.6)+.12*bend,4*cos(w-.48)))
    if name=="Till":
        stance(p,till_feet(t))
    else:
        widen,right,left=(.024,-.095,.082)
        stance(p,{s:(trans(((1 if s=="L" else -1)*widen,left if s=="L" else right,0)),)*2 for s in ("L","R")})
    path=sample(t,CHOP if name=="Chop" else TILL)
    d=oriented(GRIPS["R"],V(path[:3]),path[3:6],path[6:9])
    # Turn the haft across the torso at the working hand so the long butt
    # passes outside the forward shoulder.
    if name=="Chop":
        sweep,=sample(t,[(0,(0.,)),(12,(-5.,)),(16,(-43.,)),(23,(-52.,)),
                         (30,(-49.,)),(35,(-25.,)),(42,(0.,))])
    else:
        sweep=-59.
    d=pivot(d@GRIPS["R"],rz(sweep))@d
    if name=="Till":
        d=trans((-.024,-.100,0))@d
    p.world["tool"]=d@p.rest["tool"]
    arms(p,object_grips(p,d),max(0,(path[2]-1.24)*78))


BUNDLE=V((0,-.282,1.130))
BUNDLE_GRIP={s:V((x,-.327,1.065)) for s,x in [("L",.163),("R",-.163)]}
GROUND_CENTER=V((-.003,-.636,.07950))
HAMMER_FACE=V((-.4387,-.2502,1.2761))
NAIL=V((-.14,-.492,.906))


def loaded_hands(p,delta):
    towards_log=frame_axes((1,0,0),(0,0,-1))@frame_axes(AXIS,WING).transposed()
    targets={}
    for side in ["R","L"]:
        hand=align(GRIPS[side],BUNDLE_GRIP[side],towards_log.to_4x4())
        hand=delta@hand
        targets[side]=((hand@p.rest["hand."+side]).translation,hand)
    return targets


def carry_delta(p,phase):
    # Heavy cradle against the chest/forearms with stride-lagged roll and heave.
    return (p.delta("chest")@trans((-.006*sin(phase-.4),-.018,.082+.010*sin(2*phase-.65)))
            @pivot(BUNDLE,rz(3.2*sin(phase-.55))@ry(2.6*sin(phase-.3))@rx(-7.5+1.8*sin(2*phase-.3))))


def carry_food(p,phase, picking=False):
    from harvest_trug import CENTER, GRIP
    # Keep the trug level as the hips roll and the chest counter-rotates.
    # Both palms wrap the same rigid hoop, with a small lift on the passing step.
    hip=p.get("pelvis").translation-p.rest["pelvis"].translation
    delta=trans((hip.x*.65,-.006,hip.z*.54+.006*cos(2*phase-.4)))@pivot(
        CENTER,rz(1.3*cos(phase-.30))@rx(-.8+.7*sin(2*phase))@ry(.95*sin(phase-.15)))
    if picking:
        delta = trans((.055, -.065, hip.z*.45)) @ delta
    p.world["load"]=delta@p.rest["load"]
    grip_rotation=frame_axes((1,0,0),(0,0,-1))@frame_axes(AXIS,WING).transposed()
    hands={}
    for s in ("R","L"):
        hand=delta@align(GRIPS[s],GRIP[s],grip_rotation.to_4x4())
        hands[s]=((hand@p.rest["hand."+s]).translation,hand)
    arms(p,hands)


def blend_tuples(u,a,b):
    return tuple(v+(w-v)*u for v,w in zip(a,b))


def clamp_reach(p, side, target, margin=.008):
    shoulder = p.parent("upper_arm." + side).translation
    offset = target - shoulder
    u = p.bones["upper_arm." + side].length
    l = p.bones["forearm." + side].length
    min_r = abs(u - l) + .012
    max_r = u + l - margin
    if offset.length < 1e-5:
        return shoulder + V((0, -min_r, 0))
    if offset.length < min_r:
        return shoulder + offset.normalized() * min_r
    if offset.length > max_r:
        return shoulder + offset.normalized() * max_r
    return target


def gather(p,t):
    # Athletic half-kneel gathering loose iron/coal/wood scraps with bare gloved hands.
    # Two distinct scoop-and-tuck beats so it reads clearly at RTS zoom without phantom logs.
    # t in 0..60
    kneel,=sample(t,[(0,(.65,)),(8,(1.,)),(20,(1.,)),(28,(.55,)),(34,(.95,)),(48,(1.,)),(55,(.72,)),(60,(.65,))])
    yaw,pitch=sample(t,[(0,(4.,36.)),(8,(12.,48.)),(17,(-4.,44.)),(26,(2.,30.)),
                        (34,(-14.,48.)),(44,(4.,44.)),(53,(-2.,32.)),(60,(4.,36.))])
    pelvis_z=-.40-.12*kneel
    body(p,(.015,-.09-.04*kneel,pelvis_z,pitch,yaw,1.5),(28+14*kneel,-yaw*.35,0.),(-18-8*kneel,-yaw*.4),(4.,3.*sin(2*pi*t/60.)))
    # Plant left boot forward, brace right toe behind in a grounded half-kneel.
    left_foot=trans((.055,-.24,0.))
    right_foot=trans((-.055,.17,.048))@pivot(V((-.074,-.105,.010)),rx(26))
    right_toe=trans((-.055,.17,0.))
    stance(p,{"L":(left_foot,left_foot),"R":(right_foot,right_toe)},close_squat=True)
    # Left & right hands alternate scooping from ground/pile (~z=0.16..0.24) and tucking to waist (~z=0.62)
    l_pts=sample(t,[(0,(.14,-.34,.52)),(7,(.22,-.46,.22)),(14,(.08,-.44,.19)),(23,(.12,-.28,.60)),
                    (31,(.19,-.43,.24)),(39,(.06,-.42,.20)),(48,(.11,-.28,.60)),(60,(.14,-.34,.52))])
    r_pts=sample(t,[(0,(-.14,-.34,.52)),(9,(-.20,-.46,.21)),(16,(-.07,-.43,.18)),(25,(-.12,-.28,.60)),
                    (33,(-.23,-.46,.22)),(41,(-.08,-.42,.19)),(50,(-.12,-.28,.60)),(60,(-.14,-.34,.52))])
    l_pitch,r_pitch=sample(t,[(0,(-20.,-20.)),(10,(-55.,-55.)),(24,(-15.,-15.)),(37,(-55.,-55.)),(50,(-15.,-15.)),(60,(-20.,-20.))])
    targets={}
    for side,pt,hp in (("L",l_pts,l_pitch),("R",r_pts,r_pitch)):
        s=1 if side=="L" else -1
        target=clamp_reach(p,side,V(pt),.010)
        hand_d=align(p.rest["hand."+side].translation,target,rx(hp)@rz(s*14))
        targets[side]=(target,hand_d)
    arms(p,targets,2.)
    openness,=sample(t,[(0,(.25,)),(7,(.88,)),(15,(.08,)),(25,(.15,)),(32,(.88,)),(41,(.08,)),(51,(.20,)),(60,(.25,))])
    return {"R":openness,"L":openness}


def pick_fruit(p, frame):
    # Plant both boots. Lower the basket with the left hand, pinch off a cluster
    # with the right, and release it over the basket on the return stroke.
    reach, fingers = sample(frame, [
        (0, (.0, .35)), (7, (.88, .95)), (10, (1., .9)),
        (13, (.96, .12)), (21, (.0, .13)), (24, (.0, .35))])
    body(p, (0, -.05-.05*reach, -.16-.19*reach, 11+21*reach, 0, 0),
         (10+13*reach, -3*reach, 0), (10+12*reach, 2), (3, 0))
    stance(p, fixed_feet("Build"))
    carry_food(p, 0, picking=True)
    wrist = p.world["hand.R"].translation
    target = wrist.lerp(V((-.18, -.53, .57)), reach)
    shoulder = p.parent("upper_arm.R").translation
    span = p.bones["upper_arm.R"].length + p.bones["forearm.R"].length - .003
    offset = target - shoulder
    if offset.length > span:
        target = shoulder + offset.normalized() * span
    delta = p.delta("hand.R")
    arms(p, {"R": (target, delta)})
    return {"L": 0., "R": fingers}


def build_work(p,t):
    # Bold two-beat carpenter mallet cycle (48 frames = 2.0 s) with clear overhead windup,
    # torso rotation, living weight shift, and an active bracing left hand.
    # up: 0 = strike point, 1 = high shoulder windup
    up,=sample(t,[(0,(.25,)),(10,(1.0,)),(12,(.96,)),(17,(0.,)),(20,(.06,)),
                  (26,(.72,)),(28,(.70,)),(33,(0.,)),(36,(.04,)),(42,(.18,)),(48,(.25,))])
    lean=1.-up
    yaw=-15.*up+9.*lean
    body(p,(-.015-.016*lean,-.045-.025*lean,-.095-.055*lean,11.+11.*lean,yaw,2.2-3.5*up),
         (10.+10.*lean,-yaw*.42,-2.2),(8.-6.*lean,-yaw*.35),(3.+5.*up,2.-3.5*lean))
    # Active stance: left boot stepped forward, right heel lifts slightly during high windup.
    l_foot=trans((.052,-.125,0.))
    r_lift=max(0.,up-.25)
    r_foot=trans((-.062,.105,.022*r_lift))@pivot(V((-.074,-.105,.010)),rx(12.*r_lift))
    stance(p,{"L":(l_foot,l_foot),"R":(r_foot,trans((-.062,.105,0.)))})
    # Wide, readable mallet head arc: high in clear silhouette beside/above right shoulder down to work target
    strike_pt=V((-.04,-.52,.78))
    head=strike_pt+V((-.22*up,.08*up,.64*up))
    axis=(.32,.88-.32*up,-.15-.80*up)
    blade=(-.12*up,-.32*up,-1.)
    d=oriented(HAMMER_FACE,head,axis,blade)
    p.world["hammer"]=d@p.rest["hammer"]
    grips=object_grips(p,d)
    grips["R"]=(clamp_reach(p,"R",grips["R"][0],.006),grips["R"][1])
    # Left bracing hand holds/steadies the workpiece in front of her, adjusting slightly between blows
    brace_shift=sample(t,[(0,(0.,0.,0.)),(20,(.015,-.02,-.01)),(36,(-.01,-.015,0.)),(48,(0.,0.,0.))])
    l_target=clamp_reach(p,"L",V((.14+brace_shift[0],-.41+brace_shift[1],.84+brace_shift[2])),.008)
    left=align(p.rest["hand.L"].translation,l_target,rx(18)@ry(-42)@rz(-16))
    grips["L"]=(l_target,left)
    arms(p,grips,8.*up)
    return {"L":.65,"R":0.}


def set_digits(p,openness,frame):
    from rig import open_hand
    for side,amount in openness.items():
        open_hand(p.rig,side,amount)
        for bone in p.rig.pose.bones:
            if bone.name.endswith("."+side) and bone.name.split(".")[0] in {"thumb","index","middle","ring","pinky"}:
                q=bone.rotation_quaternion.copy()
                if bone.name in p.previous:
                    q.make_compatible(p.previous[bone.name])
                p.previous[bone.name]=q.copy()
                bone.rotation_quaternion=q
                bone.keyframe_insert("rotation_quaternion",frame=frame,group=bone.name)


def make_pose(p,name,t):
    p.world.clear()
    if name in SPEEDS:
        wave=lower_stance(p,name,t)
        if name=="Walk":
            axe_carry(p,wave)
        elif name=="CarryFood":
            carry_food(p,wave)
        else:
            d=carry_delta(p,wave)
            p.world["load"]=d@p.rest["load"]
            arms(p,loaded_hands(p,d))
    elif name in {"Chop","Till"}:
        axe_work(p,name,t)
    elif name=="PickFruit":
        return pick_fruit(p,t)
    elif name=="Gather":
        return gather(p,t)
    elif name=="Build":
        return build_work(p,t)
    return {"R":0.,"L":0.}


def build_actions(rig):
    scene=bpy.context.scene
    scene.render.fps,scene.render.fps_base=FPS,1.
    data=rig.animation_data_create()
    actions={}
    for name,period in PERIODS.items():
        pose=Pose(rig)
        existing=data.nla_tracks.get(name)
        if existing:
            prior=existing.strips[0].action if existing.strips else None
            data.nla_tracks.remove(existing)
            if prior and prior.name==name:
                prior.use_fake_user=False
                if prior.users==0:
                    bpy.data.actions.remove(prior)
        for pb in rig.pose.bones:
            pb.matrix_basis=I
        action=bpy.data.actions.new(name)
        data.action=action
        for frame in range(1,period+2):
            try:
                opened=make_pose(pose,name,(frame-1)%period)
                pose.record(frame)
                if any(pb.name.startswith("index.") for pb in rig.pose.bones):
                    set_digits(pose,opened,frame)
            except Exception as err:
                raise RuntimeError(f"{name} frame {frame}: {err}") from err
        for curve in action.fcurves:
            for key in curve.keyframe_points:
                key.interpolation='LINEAR'
        action.use_fake_user=True
        action.use_cyclic=True
        if name in SPEEDS:
            action["forward_speed_mps"]=SPEEDS[name]
        actions[name]=action
        data.action=None
        track=data.nla_tracks.new()
        track.name=name
        strip=track.strips.new(name,1,action)
        strip.extrapolation='NOTHING'
        track.mute=True
    for pb in rig.pose.bones:
        pb.matrix_basis=I
    scene.frame_start,scene.frame_end=1,max(PERIODS.values())
    scene.frame_set(0)
    bpy.context.view_layer.update()
    return actions
