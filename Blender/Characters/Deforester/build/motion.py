"""Deformation rig. World-space choreography is converted to editable local F-curves.
Foot IK is solved during authoring so animation playback has no script dependencies.
"""
from workshop import *
import props

clips={'Rest':72,'Shoot':14,'Rev':48,'Build':64,'Hack':30,'Run':20,'Carry':24,'CarryIdle':72,'Die':100}
rig=None
axes={}
parents={}
bind={}
sides=[('L',1),('R',-1)]
def legpoints(s):
    return V((s*.107,0,.935)),V((s*.142,-.045,.515)),V((s*.166,.008,.105))
def setup():
    global rig
    coll=collection('00   /   Character controls')
    data=bpy.data.armatures.new('Deforester | skeleton')
    rig=bpy.data.objects.new('Deforester',data)
    coll.objects.link(rig)
    bpy.context.view_layer.objects.active=rig
    rig.select_set(True)
    data.display_type='OCTAHEDRAL'
    rig.show_in_front=True
    data.show_names=False
    groups=['Body','Arms','Legs','Coat','Equipment','Effects','Chain']
    colors=['THEME04','THEME03','THEME03','THEME09','THEME02','THEME06','THEME13']
    collections={g:data.collections.new(g) for g in groups}
    bpy.ops.object.mode_set(mode='EDIT')
    def b(name,parent,head,tail,group='Body'):
        bone=data.edit_bones.new(name)
        bone.head,bone.tail=head,tail
        if parent:bone.parent=data.edit_bones[parent]
        bone.use_deform=name not in ['root']
        parents[name]=parent
        bind[name]=V(head)
        collections[group].assign(bone)
        bone.color.palette=colors[groups.index(group)]
    b('root',None,O,(0,-.28,0))
    b('pelvis','root',(0,0,.935),(0,0,1.06))
    b('spine','pelvis',(0,0,1.06),(0,0,1.25))
    b('chest','spine',(0,0,1.25),(0,0,1.515))
    b('neck','chest',(0,0,1.515),(0,-.004,1.642))
    b('head','neck',(0,-.004,1.642),(0,-.012,1.864))
    for k,s in sides:
        sh=V((.232*s,0,1.443))
        el=V((.315*s,-.01,1.144))
        wr=V((.315*s,-.01,.86))
        hip,knee,ankle=legpoints(s)
        b('clavicle.'+k,'chest',(.052*s,0,1.481),sh,'Arms')
        b('pauldron.'+k,'clavicle.'+k,sh,sh+V((s*.109,0,.016)),'Equipment')
        b('upper_arm.'+k,'clavicle.'+k,sh,el,'Arms')
        b('forearm.'+k,'upper_arm.'+k,el,wr,'Arms')
        b('thigh.'+k,'pelvis',hip,knee,'Legs')
        b('shin.'+k,'thigh.'+k,knee,ankle,'Legs')
        b('foot.'+k,'shin.'+k,ankle,(s*.187,-.149,.04),'Legs')
        b('tail.'+k,'pelvis',(s*.128,.019,.976),(s*.208,.018,.592),'Coat')
    b('hand.L','forearm.L',props.wrist,props.palm((0,-.09,0)),'Arms')
    b('index.L','hand.L',props.palm((.044,-.052,.04)),props.palm((.02,-.14,.04)),'Arms')
    b('pistol','hand.L',props.palm((0,-.074,.094)),props.palm((0,-.322,.094)),'Equipment')
    b('flash','pistol',props.palm((0,-.322,.094)),props.palm((0,-.43,.094)),'Effects')
    b('chainsaw','forearm.R',props.sawspace((0,0,-.215)),props.sawspace((0,0,-.722)),'Equipment')
    b('welder','chainsaw',props.sawspace((-.038,0,-.713)),props.sawspace((-.038,0,-.883)),'Equipment')
    b('arc','chainsaw',props.sawspace((-.038,0,-.892)),props.sawspace((-.038,0,-.952)),'Effects')
    for i in range(props.N):
        v,a=props.track(i/props.N)
        b(props.linkname(i),'chainsaw',props.sawspace(v),props.sawspace(v+Y*.02),'Chain')
    bpy.ops.object.mode_set(mode='OBJECT')
    for b in data.bones:axes[b.name]=b.matrix_local.to_quaternion()
    collections['Chain'].is_visible=False
    collections['Effects'].is_visible=False
    for ob in list(bpy.context.scene.objects):
        if ob.type!='MESH':continue
        assert ob.vertex_groups and all(v.groups for v in ob.data.vertices),ob.name
        for g in ob.vertex_groups:assert g.name in data.bones,g.name
        ob.parent=rig
        mod=ob.modifiers.new('Deforester | skin','ARMATURE')
        mod.object=rig
        bpy.context.view_layer.objects.active=ob
        bpy.ops.object.modifier_move_to_index(modifier=mod.name,index=0)
    bpy.context.view_layer.objects.active=rig
    rig.animation_data_create()
    rig['Action guide']='Rest 72  /  Shoot 14  /  Rev 48  /  Build 64  /  Hack 30  /  Run 20  /  Carry 24  /  CarryIdle 72  /  Die 100'
    rig['Rig guide']='FK controls with baked leg IK and tooth travel. Expand Chain and Effects bone collections for individual keys.'
    return rig

def curve(frame,keys):
    for (a,x),(b,y) in zip(keys,keys[1:]):
        if frame<=b:return lerp(x,y,ease((frame-a)/(b-a)))
    return keys[-1][1]

def pose(name,f,end):
    t=f/end
    phase=t*tau
    wave=sin(phase)
    breath=1-cos(phase)
    hip=V((.006*wave,0,-.009+.003*breath))
    flex=1.5-.58*breath
    yaw=5+1.25*wave
    lean=-1
    gaze=-6+5.8*wave
    nod=1.1+.92*wave
    left=(4+wave*1.5,-34+wave*2,-48+wave*2,17)
    right=(1-wave,-14+wave,-16+wave,-8)
    shoulder=0
    flash=.0001
    weld=.0001
    sparks=.0001
    lower=0
    fall=0
    knee_bend=0
    trigger=0
    if name=='Shoot':
        kick=curve(f,[(0,0),(3,0),(4,1),(6,.59),(9,-.11),(14,0)])
        hip=V((-.01,.02+.009*kick,-.039))
        flex=7-4*kick
        yaw=-22+3*kick
        lean=-2
        gaze=-2
        nod=3-2*kick
        shoulder=5-2*kick
        left=(-73+12*kick,-89-12*kick,-90-19*kick,-7)
        right=(6,-8,-10,-14)
        flash=1 if f==3 else .0001
        trigger=curve(f,[(0,0),(3,15),(6,6),(10,0)])
    if name=='Rev':
        drive=curve(f,[(0,0),(10,.86),(15,.66),(23,1),(31,.89),(39,.55),(48,0)])
        shiver=sin(pi*.75*f)*drive
        hip=V((.02*drive,.009*drive,-.02-.019*drive))
        flex=4-4*drive
        yaw=5+13*drive
        lean=2+3*drive
        gaze=-3-13*drive
        nod=4+8*drive
        right=(3-28*drive,-19-80*drive+shiver,-20-88*drive+1.8*shiver,-6+20*drive)
        left=(8+8*drive,-25,-42,11)
    if name=='Hack':
        wind=curve(f,[(0,0),(7,1),(10,.86),(15,-.6),(21,-.52),(25,-.39),(30,0)])
        hip=V((-.022,.01*wind,-.048+.026*wind))
        flex=14-13*wind
        yaw=13-17*wind
        lean=-6+3*wind
        gaze=-6
        nod=14-4*wind
        right=(-42+17*wind,-72-43*wind,-74-48*wind+sin(f*pi*.8)*1.4,9+6*wind)
        left=(16-14*wind,-24-8*wind,-34-12*wind,18)
    if name=='Build':
        h=curve(f,[(0,0),(10,1),(25,1),(32,.63),(39,1),(53,1),(64,0)])
        sweep=curve(f,[(0,0),(10,-1),(25,.8),(33,1),(39,.75),(53,-.77),(64,0)])
        hip=V((-.016+.02*sweep,.056*h,-.035-.105*h))
        flex=9+20*h
        yaw=7+9*h+5*sweep
        lean=-3+2*sweep
        gaze=-6+12*sweep
        nod=12+23*h
        right=(-16-31*h,-43-20*h+3*sweep,-42-18*h+4*sweep,2+13*h+7*sweep)
        left=(6+7*h,-27-25*h,-45-9*h,8)
        weld=curve(f,[(0,.0001),(5,.0001),(9,1),(55,1),(59,.0001),(64,.0001)])
        if (10<=f<=25 or 39<=f<=53):
            sparks=.7+.34*cos(f*3.12)+.49*sin(f*1.5)**2
    if name in ('Run','Carry'):
        hip=V((.021*sin(phase),0,-.064+.028*cos(phase*2)))
        flex=11+1.6*sin(2*phase)
        yaw=7*cos(phase)
        lean=-3*sin(phase)
        gaze=1
        nod=7
        right=(-7-27*cos(phase),-50-25*cos(phase),-55-24*cos(phase),-3)
        left=(-4+29*cos(phase),-60+24*cos(phase),-65+24*cos(phase),7)
    if name in ('Carry','CarryIdle'):
        moving=name=='Carry'
        stride=cos(phase) if moving else 0
        hip=V((.014*wave,.024,-.074+.018*cos(2*phase))) if moving else V((.006*wave,.029,-.039+.005*breath))
        flex=21+(2*sin(phase*2) if moving else -breath)
        yaw=4*stride if moving else 2*wave
        nod=6+1.8*wave
        gaze=2*wave
        right=(-11-14*stride,-40-16*stride,-41-14*stride,-5)
        left=(-13+19*stride,-56+19*stride,-54+21*stride,9)
    if name=='Die':
        fall=curve(f,[(0,0),(7,.12),(12,.09),(24,1),(28,.94),(35,1)])
        knee_bend=curve(f,[(0,0),(10,.3),(15,.38),(20,.12),(24,0)])
        hip=V((0,.78*fall+.056*knee_bend,-.014-.694*fall-.142*knee_bend*(1-fall)))
        flex=-88*fall+20*knee_bend
        yaw=5-5*fall
        lean=0
        nod=-78*fall-20*knee_bend
        gaze=-12*fall
        right=(2-68*fall,-14-69*fall,-16-69*fall,-6-27*fall)
        left=(4-69*fall,-29-55*fall,-46-37*fall,9+24*fall)
    qs={}
    loc={}
    def setq(b,q):qs[b]=q
    qpel=rot(X,-81*fall)
    setq('root',Q())
    setq('pelvis',qpel)
    loc['pelvis']=hip
    setq('spine',rot(Z,yaw*.42)@rot(Y,lean*.5)@rot(X,flex*.53-40*fall))
    chest=rot(Z,yaw)@rot(Y,lean)@rot(X,flex)
    setq('chest',chest)
    head=rot(Z,gaze)@rot(X,nod)@rot(Y,lean*.35)
    setq('neck',chest.slerp(head,.53))
    setq('head',head)
    for k,s in sides:
        # Contact IK is baked in the same world basis used for the costume.
        a,b,c=legpoints(s)
        target=c.copy()
        pitch=0
        if name in ('Run','Carry'):
            u=(t+(0 if k=='L' else .5))%1
            target.y+=curve(u,[(0,-.16),(.32,.25),(.47,.32),(.91,-.195),(1,-.16)])
            target.z+=curve(u,[(0,0),(.26,0),(.42,.133),(.57,.216),(.81,.082),(1,0)])
            pitch=curve(u,[(0,0),(.25,0),(.43,47),(.6,59),(.84,1),(.94,-9),(1,0)])
            target.z=max(target.z,.105+.214*sin(radians(max(pitch,0)))+.10*sin(radians(max(-pitch,0)))-.103*(1-cos(radians(pitch))))
        if name=='Die':
            target.y-=.03*fall
            pitch=-80*fall
            target.z+=.077*sin(radians(-pitch))-.098*(1-cos(radians(pitch)))
        top=a+hip
        d=(target-top).normalized()
        l1=(b-a).length
        l2=(c-b).length
        reach=min(l1+l2-.0002,(target-top).length)
        offset=(l1*l1-l2*l2+reach*reach)/(2*reach)
        pole=V((s*.09,-1,.25*fall))
        p=(pole-d*pole.dot(d)).normalized()
        mid=top+d*offset+p*sqrt(max(0,l1*l1-offset*offset))
        thigh=(b-a).rotation_difference(mid-top)
        shin=(c-b).rotation_difference(target-mid)
        setq('thigh.'+k,thigh)
        setq('shin.'+k,shin)
        setq('foot.'+k,rot(X,pitch))
        setq('tail.'+k,rot(Y,-s*(1.1+abs(wave)))@qpel.slerp(thigh,.9))
        loc['tail.'+k]=qpel.inverted()@(Z*(.046*fall**4))
        alpha,beta,theta,spread=left if s==1 else right
        setq('clavicle.'+k,chest@rot(Y,-shoulder if s>0 else 0))
        armrot=rot(Z,spread*.38)@rot(X,alpha)@rot(Y,-s*(5.8 if name!='Shoot' or s<0 else 0))
        setq('upper_arm.'+k,armrot)
        cap=qs['clavicle.'+k].slerp(armrot,.235)
        setq('pauldron.'+k,cap@rot(Y,-s*(1+ease((-alpha+flex)/67)*7)))
        fore=rot(Z,spread)@rot(X,beta)
        setq('forearm.'+k,fore)
        hand=rot(Z,spread)@rot(X,theta)
        if k=='L':
            if name=='Shoot':hand=rot(X,theta)
            setq('hand.L',hand)
            setq('index.L',hand@rot(X,trigger))
            setq('pistol',hand)
            setq('flash',hand)
        else:
            setq('chainsaw',hand)
            setq('welder',hand)
            setq('arc',hand@rot(Z,37*f if sparks>.001 else 0))
    scales={'flash':flash,'arc':sparks,'welder':weld}
    return qs,loc,scales

def animate(name,end):
    ad=rig.animation_data
    action=bpy.data.actions.new(name)
    ad.action=action
    action.use_fake_user=True
    action.use_frame_range=True
    action.frame_start=0
    action.frame_end=end
    action.use_cyclic=name not in ['Die','Shoot']
    cache={}
    def key(b,q,v=None,scale=None):
        bone=rig.pose.bones[b]
        old=cache.get(b)
        if old is not None and q.dot(old)<0:q.negate()
        cache[b]=q.copy()
        bone.rotation_quaternion=q
        bone.keyframe_insert(data_path='rotation_quaternion',frame=f,group=b)
        if v is not None:
            bone.location=v
            bone.keyframe_insert(data_path='location',frame=f,group=b)
        if scale is not None:
            bone.scale=(scale,)*3
            bone.keyframe_insert(data_path='scale',frame=f,group=b)
    for f in range(end+1):
        qs,loc,scales=pose(name,f,end)
        for b,q in qs.items():
            parent=qs.get(parents[b],Q())
            key(b,axes[b].inverted()@parent.inverted()@q@axes[b],
                axes[b].inverted()@loc[b] if b in loc else None,scales.get(b))
        # A complete revolution returns each named cutter to the identical position.
        if name not in ['Rev','Hack'] and f not in [0,end]:continue
        u=f/end
        travel=u-sin(tau*u)/tau*.84 if name=='Rev' else u if name=='Hack' else 0
        for i in range(props.N):
            b=props.linkname(i)
            v,a=props.track(i/props.N)
            now,r=props.track(i/props.N+travel)
            q=Q(props.roll@Y,r-a)
            key(b,axes[b].inverted()@q@axes[b],axes[b].inverted()@(props.roll@(now-v)))
    for fc in action.fcurves:
        # Keep the baked contacts. Simplify redundant samples into animator-friendly keys.
        points=fc.keyframe_points
        samples=[tuple(p.co) for p in points]
        retained={0,len(samples)-1}
        eps=.00018 if fc.data_path.endswith('location') else .00065
        def simplify(a,b):
            if b-a<2:return
            x0,y0=samples[a]
            x1,y1=samples[b]
            err,i=max((abs(samples[i][1]-lerp(y0,y1,(samples[i][0]-x0)/(x1-x0))),i) for i in range(a+1,b))
            if err>eps:
                retained.add(i)
                simplify(a,i)
                simplify(i,b)
        simplify(0,len(samples)-1)
        for i in reversed(range(len(samples))):
            if i not in retained:points.remove(points[i],fast=True)
        for point in points:point.interpolation='LINEAR'
        fc.update()
    ad.action=None
    return action

def activate(name):
    sc=bpy.context.scene
    rig.animation_data.action=bpy.data.actions[name]
    sc.frame_start=0
    sc.frame_end=clips[name]
    sc.frame_set(0)

def practicals():
    # The glow follows the same joint as the corresponding emissive mesh.
    lighting=collection('06   /   Practical lights')
    for name,bone,pos,color,energy,size in [
        ('Implant bounce','head',(-.042,-.151,1.755),(1,.006,.001),.055,.016),
        ('Arc bounce','arc',props.sawspace((-.038,0,-.892)),(.32,.76,1),9,.038),
        ('Muzzle light','flash',props.palm((0,-.356,.094)),(1,.49,.14),14,.041)]:
        data=bpy.data.lights.new(name,'POINT')
        data.color=color
        data.shadow_soft_size=size
        data.energy=energy
        ob=bpy.data.objects.new(name,data)
        lighting.objects.link(ob)
        ob.parent=rig
        ob.parent_type='BONE'
        ob.parent_bone=bone
        ob.location=axes[bone].inverted()@(V(pos)-rig.data.bones[bone].tail_local)
        if bone!='head':
            driver=data.driver_add('energy').driver
            var=driver.variables.new()
            var.name='pulse'
            var.type='SINGLE_PROP'
            var.targets[0].id=rig
            var.targets[0].data_path=f'pose.bones["{bone}"].scale[0]'
            driver.expression=f'{energy} * pulse * pulse'
        ob.hide_set(True)

def build():
    setup()
    practicals()
    for name,end in clips.items():
        action=animate(name,end)
        action.asset_mark()
        action.asset_data.description={'Shoot':'Single shot, flash on frame 3','Rev':'Two throttle pulses with travelling chain','Hack':'Felling swing','Build':'Crouch, extend torch and weld two passes','Run':'In-place gait','Carry':'Loaded walk','CarryIdle':'Brace under cargo','Die':'Fall backward and linger','Rest':'Breathing and scanning'}[name]
    activate('Rest')
    return rig
