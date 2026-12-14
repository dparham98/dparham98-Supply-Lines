"""All controls and actions are native pose channels. No runtime drivers."""
from atelier import *

def reset():
    rig.animation_data.action=None
    for pb in rig.pose.bones:
        pb.rotation_mode='QUATERNION'
        pb.matrix_basis=Matrix.Identity(4)

def select(name,f=0):
    reset()
    ad=rig.animation_data
    ad.action=bpy.data.actions[name]
    if ad.action.slots:ad.action_slot=ad.action.slots[0]
    scene.frame_set(f)
    bpy.context.view_layer.update()

def act(name,length):
    reset()
    a=bpy.data.actions.new(name)
    a.use_fake_user=True
    rig.animation_data.action=a
    a.use_frame_range=True
    a.frame_start=0
    a.frame_end=length
    return a

def move(bone,f,x=0,y=0,z=0,dx=0,dy=0,dz=0):
    b=rig.pose.bones[bone]
    q=b.bone.matrix_local.to_quaternion()
    b.rotation_quaternion=q.inverted() @ Quaternion(Z,radians(z)) @ Quaternion(Y,radians(y)) @ Quaternion(X,radians(x)) @ q
    b.location=q.inverted()@V((dx,dy,dz))*.001
    for key in ['rotation_quaternion','location']:
        b.keyframe_insert(data_path=key,frame=f,group=bone)

def key(f,yaw=0,nod=0,tilt=0,look=0,pitch=0,brow=0,smile=0,
        opening=0,rounding=0,spread=0,tip=0,lift=0,press=0):
    move('head',f,nod*.74-1.65,tilt-.77,yaw*.73-2.35)
    move('neck',f,nod*.26,0,yaw*.27)
    move('jaw',f,opening*7.15,dy=-opening*1.1)
    move('lip',f,dy=-rounding*4.5-press*.63,dz=lift*3.05-rounding*1.18-press*.7)
    move('lip.lower',f,dy=-rounding*4.12+press*.41,dz=opening*2.55+rounding*1.47+press*1.15)
    move('tongue.base',f,-tip*2.1,dz=opening*1.25)
    move('tongue.mid',f,-tip*7.6,dy=-tip*1.4,dz=tip*1.21)
    move('tongue.tip',f,-tip*14,dy=-tip*1.2,dz=tip*1.85)
    for d,s in sides:
        move('eye'+s,f,-pitch-2.17,0,look-d*.65-.48)
        move('brow'+s,f,0,-d*brow*4,0,dx=d*min(brow,0),dz=brow*(3.6+d*.7))
        move('smile'+s,f,dx=d*(smile*3.3+spread*3.5-rounding*10.8),
             dy=smile*2.3-rounding*3.1,dz=(5.3+d*.75)*smile-opening*2.18+spread*.8+.49+d*.34)
        move('cheek'+s,f,dy=-.94*smile-rounding*.8,dz=smile*2.8+spread*.55)
        # Neutral eyelids follow the gaze slightly, with no blink keys.
        move('lid'+s,f,dz=min(0,pitch*.099))
        move('lower'+s,f,dz=smile*.46+.13)

def breath(n):
    for f in range(0,n+1,3):
        t=sin(pi*f/n)**2
        move('spine.03',f,x=-.68*t,dz=4.5*t,dy=-1.5*t)
        for d,s in sides:move('clavicle'+s,f,y=-d*.33*t)

def speak():
    # Silent guide phrase "By my oath, my lord". Jaw, pucker, spread,
    # tongue, upper lip and lip compression have separate timings.
    action=act('Portrait_Command',72)
    breath(72)
    beats=[
        (0,  0,0,0,0,0,0),
        (5,  0,0,0,0,0,.93),
        (9,  .82,0,.18,0,.51,0),
        (13, .31,0,.69,0,.52,0),
        (16, 0,0,0,0,0,1),
        (20, .6,.06,.14,0,.22,0),
        (23, .34,0,.36,0,.2,0),
        (27, .69,.94,0,0,.12,0),
        (32, .55,1,0,.2,.12,0),
        (35, .32,.23,0,.83,.5,0),
        (38, .16,0,0,.35,.21,0),
        (41, 0,0,0,0,0,.83),
        (45, .63,0,.15,0,.3,0),
        (48, .28,0,.47,.19,.44,0),
        (51, .27,.12,0,1,.48,0),
        (55, .91,.57,0,.22,.71,0),
        (59, .51,.62,0,.14,.32,0),
        (62, .18,.12,0,.83,.31,0),
        (66, 0,0,0,0,0,0),
        (72, 0,0,0,0,0,0)]
    def interp(f,vals):return float(np.interp(f,[0,5,13,23,32,39,48,56,66,72],vals))
    for f,jaw,purse,wide,tongue,lip,press in beats:
        key(f,yaw=interp(f,[0,-2,-4,-3,-1,-1,2,3,1,0]),
            nod=interp(f,[0,1,-1,-2,1,2,-1,2,1,0]),tilt=sin(f*pi/36)*.83,
            look=interp(f,[0,4,4,3,2,2,-2,-3,-1,0]),
            brow=interp(f,[0,.17,.34,.13,-.4,-.21,.22,-.31,0,0]),
            opening=jaw,rounding=purse,spread=wide,tip=tongue,lift=lip,press=press)
    for f,label in [(5,'B · press'),(16,'M · close'),(27,'O · round'),(35,'TH'),(41,'M'),(51,'L'),(55,'OR'),(62,'D')]:
        action.pose_markers.new(label).frame=f

def pose_arm(s,f,transform):
    # Analytic two-link arm solve. The shared rigid transform keeps both wrists
    # in the original relative pose throughout the inspection gesture.
    bones=[rig.pose.bones[k+s] for k in ('upper_arm','forearm','hand')]
    a,b,c=[p.bone.head_local.copy() for p in bones]
    wrist=transform@c
    axis=(wrist-a).normalized()
    dist=(wrist-a).length
    l1,l2=(b-a).length,(c-b).length
    offset=(l1*l1-l2*l2+dist*dist)/(2*dist)
    pole=(b-a)-axis*(b-a).dot(axis)
    elbow=a+axis*offset+pole.normalized()*sqrt(max(0,l1*l1-offset*offset))
    assert abs((wrist-elbow).length-l2)<.0001
    parent=Matrix.Identity(4)
    for pb,start,end in zip(bones,[a,elbow,wrist],[elbow,wrist,None]):
        bind=pb.bone.matrix_local
        target=transform@bind if end is None else Matrix.LocRotScale(
            start,(pb.bone.tail_local-pb.bone.head_local).rotation_difference(end-start)@bind.to_quaternion(),V((1,1,1)))
        pb.matrix_basis=(parent@bind).inverted()@target
        parent=target@bind.inverted()
        for channel in ('rotation_quaternion','location'):
            pb.keyframe_insert(data_path=channel,frame=f,group=pb.name)

def inspect_pose():
    act('Portrait_Inspect',72)
    for f in (0,6,10,14,18,22,26,31,36,41,45,48,52,56,60,64,68,72):
        def sample(values):
            return float(np.interp(f,[0,6,10,18,26,36,45,52,60,68,72],values))
        t=sample([0,0,.07,.57,.96,1,.99,.84,.23,0,0])
        sweep=sample([0,0,0,0,0,.33,1,.83,.14,0,0])
        nod=sample([0,.6,4,12,16,17,16,12,4,0,0])
        look=sample([0,-6,-9,-8,-9,6,10,4,0,0,0])
        key(f,yaw=-6*t+12*sweep,nod=nod,tilt=-4*t+6*sweep,look=look,
            pitch=sample([0,-8,-15,-19,-19,-18,-19,-12,1,0,0]),brow=-.31*t+.41*sweep,smile=.15*sweep)
        center=V((.02,-.32,1.19))
        delta=V((-.027*t,-.049*t,.232*t+.006*sweep))
        transform=(Matrix.Translation(center+delta)@Matrix.Rotation(radians(-10*t+15*sweep),4,'X')
                   @Matrix.Rotation(radians(-11*t+4*sweep),4,'Y')@Matrix.Translation(-center))
        for d,s in sides:
            pose_arm(s,f,transform)
            move('pauldron'+s,f,x=-10*t,y=-d*4*t)
def build():
    act('Rest',72)
    breath(72)
    key(0)
    key(17,-2,1,0,-3,0,.08)
    key(35,-3,-.8,1,0,1,.12)
    key(48,0,-1,0,3)
    key(61,1,.5,0,0)
    key(72)
    act('Portrait_Listen',48)
    breath(48)
    key(0)
    key(4,1,0,0,13,2,.4)
    key(13,16,-2,-4,8,1,.68)
    key(26,17,0,-3,6,0,.4,.12)
    key(31,15,0,-2,-8,0,.1,.12)
    key(41,1,1,0,-2)
    key(48)
    act('Portrait_Nod',36)
    breath(36)
    key(0)
    key(6,-2,-2,-1,1,0,.28,.38)
    key(14,-3,8,-2,1,-3,.08,.72)
    key(18,-2,7,-2,2,1,.1,.83)
    key(26,0,-1,0,0,0,.18,.54)
    key(36)
    speak()
    inspect_pose()
    for a in bpy.data.actions:
        a.use_fake_user=True
        if a.name in ('Run','Shoot'):
            continue
        # Neutral transforms prevent a held gesture leaking into the next take.
        select(a.name)
        curves={fc.data_path for fc in a.fcurves}
        for b in rig.pose.bones:
            for channel in ('rotation_quaternion','location'):
                if b.path_from_id(channel) not in curves:
                    b.keyframe_insert(data_path=channel,frame=0,group=b.name)
                    b.keyframe_insert(data_path=channel,frame=a.frame_end,group=b.name)
    select('Rest')
    scene.frame_start=0
    scene.frame_end=72

