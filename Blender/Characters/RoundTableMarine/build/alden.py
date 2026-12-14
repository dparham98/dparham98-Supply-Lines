"""Alden. Neutral head cage is Blender Studio's CC0 realistic male, via Deforester."""
from atelier import *
from mathutils.bvhtree import BVHTree
from random import Random
from heapq import heappop, heappush

DATA=ROOT/'build'
FACE='03 • Alden'
origin=Z*1764+Y*4
scale=1.105
def world(p):return origin+V(p)*scale
def control(name,head,length,parent='head'):
    b=rig.data.edit_bones.get(name) or rig.data.edit_bones.new(name)
    b.head=world(head)*.001
    b.tail=b.head+Z*(length*.001)
    b.parent=rig.data.edit_bones[parent]
    return b
def setup():
    bpy.context.view_layer.objects.active=rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    control('jaw',(0,-27,-31),22)
    control('lip',(0,-131,-65),7)
    control('lip.lower',(0,-131,-79),7,'jaw')
    control('tongue.base',(0,-74,-76),8,'jaw')
    control('tongue.mid',(0,-93,-75),7,'tongue.base')
    control('tongue.tip',(0,-108,-74),6,'tongue.mid')
    for d,s in sides:
        control('eye'+s,(d*33.5,-100.7,-1.25),9)
        control('brow'+s,(d*33,-118,14),12)
        control('lid'+s,(d*33,-117,3),6)
        control('lower'+s,(d*33,-117,-8),5)
        control('smile'+s,(d*30,-122,-74),8)
        control('cheek'+s,(d*46,-112,-40),10)
    bpy.ops.object.mode_set(mode='OBJECT')
    groups={}
    for b in rig.data.bones:
        name=b.name.split('.')[0]
        group=('Expression' if name in ('jaw','tongue','lip','eye','brow','lid','lower','smile','cheek') else
               'Upper body' if name in ('upper_arm','forearm','hand','clavicle','pauldron') else
               'Stride' if name in ('thigh','cuisse','shin','foot','toe','poleyn','tasset','tabard') else
               'Spine' if name in ('root','pelvis','spine','neck','head') else 'Equipment')
        if group not in groups:groups[group]=rig.data.collections.get(group) or rig.data.collections.new(group)
        groups[group].assign(b)
        b.color.palette={'Expression':'THEME09','Spine':'THEME04','Upper body':'THEME03',
                         'Stride':'THEME06','Equipment':'THEME13'}[group]
    rig.data.display_type='STICK'
    rig.show_in_front=True

def textured(m,path,tone):
    n=m.node_tree.nodes
    link=m.node_tree.links.new
    p=n.get('Principled BSDF')
    tex=n.new('ShaderNodeTexImage')
    tex.location=(-950,650)
    tex.image=bpy.data.images.load(str(DATA/path))
    tex.image.pack()
    color=n.new('ShaderNodeMixRGB')
    color.blend_type='MULTIPLY'
    color.location=(-420,610)
    color.inputs[0].default_value=1
    color.inputs[2].default_value=(*tone,1)
    link(tex.outputs[0],color.inputs[1])
    link(color.outputs[0],p.inputs['Base Color'])
    return m

def lip_distance(points,faces,seed):
    # Follow connected loops instead of assigning the two touching lips by height.
    adj=[set() for v in points]
    for f in faces:
        for i,j in zip(f,f[1:]+f[:1]):
            adj[i].add(j)
            adj[j].add(i)
    dist=np.full(len(points),200.)
    dist[seed]=0
    q=[(0,seed)]
    while q:
        k,i=heappop(q)
        if k>dist[i] or k>85:continue
        for j in adj[i]:
            t=k+np.linalg.norm(points[i]-points[j])
            if t<dist[j]:
                dist[j]=t
                heappush(q,(t,j))
    return dist

def sculpt():
    with np.load(DATA/'head_cage.npz') as data:
        raw=data['xyz'].astype(float)/100
        faces=data['faces'].tolist()
        uv=data['uv'].astype('f')/65535
    x,y,z=raw.T
    a=abs(x)
    def ramp(t):return np.clip(t,0,1)
    front=ramp((40-y)/30)
    def pull(h,k,w,l):return np.exp(-((a-h)/w)**2-((z-k)/l)**2)*front
    # Set a squarer jaw below a distinct cheekbone and straight bridge.
    u=x*(1.021-.013*pull(48,-85,33,29)+.019*pull(50,-26,21,21)+.107*pull(33,-99,26,14))
    u-=np.sign(x)*(2.87*pull(14,-41,10,11)+1.03*pull(6,-18,8,19)+.43*pull(6,-32,6,8))
    v=y-100-5.3*pull(24,14,29,8)-2.04*pull(1,-20,7,17)-2.63*pull(2,-35,9,10)
    v+=1.09*pull(49,-55,20,21)-6.2*pull(12,-100,23,15)-2.69*pull(44,-29,21,15)
    v+=1.13*pull(0,-102,5,9)+2.1*pull(31,-72,7,7)-.84*pull(9,-78,17,6)-.35*pull(8,-66,22,6)
    v+=1.19*pull(30,-58,18,17)*np.exp(-((a-21+.43*(z+43))/3.4)**2)
    v+=1.11*pull(36,-14,19,7)*np.exp(-((z+16-.017*(a-36)**2)/2.4)**2)
    h=z-1.52*pull(16,14,18,8)-2.83*pull(31,4,15,3)+.57*pull(43,0,6,6)
    h+=1.04*pull(32,-6,13,4)-1.16*pull(3,-39,13,13)+.2*pull(8,-63,12,7)
    h+=2.04*pull(31,-73,13,12)+.77*pull(25,-72,15,10)*np.sign(x)+2.12*pull(0,-103,24,19)
    h-=1.04*pull(0,-71,4,9)+.69*pull(0,-78,16,5)+2.4*pull(48,-87,17,13)
    # Ease the lips together at rest.
    h+=pull(0,-72,27,6)*.95*np.tanh((-z-71.28)*1.5)
    # Define the bridge as a continuous slope from the root to the supratip.
    # Keep the lateral walls, wings and columella independent of the tip.
    ridge=np.interp(h,[-44,-39,-35,-32,-28,-20,-12,-4,0,4,9],
                    [-139.9,-145.35,-146.24,-145.36,-142.55,-136.87,-130.98,-124.9,-122.26,-121.42,-123.6])
    blend=np.exp(-(a/7.5)**2)*ramp((h+44)/9)*ramp((8-h)/7)*ramp((-y-12)/8)
    v+=(ridge+np.interp(u*u,[0,16,64,144],[0,2.18,8.9,15.8])-v)*blend*.87
    h+=.32*pull(2,-38,10,9)
    # Compress the lips about the closed seam. Keep the inside of the mouth
    # and the weighting coordinates continuous through the speaking poses.
    seal_line=-71.5+.0018*x*x+.46*np.tanh(x/16)
    rim=ramp((-y-8)/10)
    u*=1-.122*pull(15,-71,32,14)*rim
    h+=(seal_line-h)*.216*pull(7,-72,25,13)*rim
    v+=.78*pull(13,-70,16,11)*rim
    # Wrap the visible lid surfaces over the eyeballs, preserving the tear line
    # from the original inner loops. Use a rounded transition into the cheek.
    radius_sq=(abs(u)-33.5)**2+(h+1.25)**2
    depth=np.sqrt(np.maximum(0,12.88**2-radius_sq))
    amount=ramp((-y-6.5)/3.1)*ramp((12.95**2-radius_sq)/60)*ramp((abs(z+1.25)-.4)/2.5)
    delta=v+(100.7+depth)
    v-=amount*.5*(delta+np.sqrt(delta**2+.25))
    v+=.26*pull(34,-10,16,4)*np.exp(-((z+10-.025*(a-34)**2)/1.8)**2)
    h-=.96*pull(33,-6,13,3)
    neck=ramp((-z-80)/40)*ramp((y-18)/30)
    u*=1-.23*neck
    v*=1-.25*neck
    h-=neck*26
    points=np.stack((u,v,h),axis=1)
    skinmat=textured(mat('Alden • complexion',(.531,.303,.218),0,.451,.52,1690),
                     'Alden.png',(.954,.957,.963))
    p=skinmat.node_tree.nodes.get('Principled BSDF')
    p.inputs['Subsurface Weight'].default_value=.105
    p.inputs['Subsurface Scale'].default_value=.0025
    p.inputs['Specular IOR Level'].default_value=.27
    o=finish('Alden • facial cage',points*scale+tuple(origin),faces,[skinmat],[],None,FACE,False,2)
    o.data.uv_layers.new(name='Dermis').data.foreach_set('uv',uv.ravel())
    upper=lip_distance(raw,faces,3101)
    lower=lip_distance(raw,faces,3082)
    mouth=pull(0,-71,36,22)
    seal=ramp((30-a)/11)*ramp((y*-1-10)/8)*ramp((17-abs(z+71))/6)
    jaw=ramp((-z-52)/40)*ramp((98-y)/70)
    jaw=jaw*(1-seal)+seal*ramp((upper-lower+4)/8)
    lower_lip=jaw*pull(0,-76,25,9)*ramp((-y-15)/7)
    weights={'jaw':jaw-lower_lip,'lip.lower':lower_lip,'lip':mouth*(1-jaw)*ramp((y*-1-10)/10)*ramp((-z-48)/14),
             'neck':neck*.94}
    for d,s in sides:
        side=(x*d>0)
        eye=ramp((15.5-abs(a-32.5))/6)*ramp((4-y)/10)*side
        weights['lid'+s]=eye*(z>-.8)*ramp((12-z)/7)
        weights['lower'+s]=eye*(z<=-.8)*ramp((14+z)/7)
        weights['brow'+s]=pull(30,15,26,10)*side*ramp((z-4)/8)
        weights['smile'+s]=pull(29,-72,13,14)*side
        weights['cheek'+s]=pull(44,-35,24,21)*side
    total=sum(weights.values())
    weights['head']=np.maximum(0,1-total)
    groups={k:o.vertex_groups.new(name=k) for k in weights}
    for k,w in weights.items():
        for i in np.where(w>.002)[0]:
            groups[k].add([int(i)],w[i]/max(1,total[i]),'REPLACE')
    o['Anatomy']='Reshaped CC0 Blender Studio Human Base Meshes v1.4.1, Dan Ulrich'
    return BVHTree.FromPolygons(points,faces)

def eyes(surface):
    iris=textured(mat('Slate • cornea',(.13,.08,.04),0,.16),'Slate.png',(.75,.752,.771))
    hair=mat('Umber • hair',(.075,.042,.017),0,.62)
    ash=mat('Umber • sunlit',(.195,.126,.061),0,.54)
    rng=Random(151)
    for d,s in sides:
        p=Part()
        c=V((33.5*d,-100.7,-1.25))
        rings=[]
        for a in arc(-1.56,1.56,52):
            r=12.55*cos(a)
            y=12.55*sin(a)+(.47*exp(-(r/4.8)**2) if a>0 else 0)
            rings.append([world(c+V((r*cos(t),-y,r*sin(t)))) for t in angles(64)])
        p.loft(rings,iris)
        o=p.done('Slate'+s,'eye'+s,FACE)
        uv=o.data.uv_layers.new(name='Cornea')
        for l in o.data.loops:
            q=(p.v[l.vertex_index]-origin)/scale-c
            uv.data[l.index].uv=(.5+q.x/25.2,.5+q.z/25.2)
        p=Part()
        def hit(x,z):return surface.ray_cast((d*x,-173,z),(0,1,0))[0]
        for _ in range(631):
            x=rng.uniform(11.7,56)
            z=9.87+.148*(x-14)-.019*max(0,x-39)**2+rng.gauss(0,1.55)
            a=hit(x,z)
            b=hit(x+rng.uniform(2,6),z+rng.uniform(1.3,4.1)-.135*(x-16))
            if a and b:
                p.tube([world(a)-Y*.18,world((a+b)/2)-Y*.8,world(b)-Y*.39],
                       [.136,.143,.018],hair if rng.random()<.8 else ash,4)
        p.done('Brow'+s,'brow'+s,FACE)
        p=Part()
        for x in arc(23,44,72):
            z=np.interp(x,[23,27,31,34,39,44],[.27,1.1,2,2.24,2.68,2.03])
            a=hit(x,z+.44)
            if a and a.y<-102:
                p.tube([world(a),world(a)+V((d*.4,-1,-.5)),
                        world(a)+V((d*(x-19)*.075,-rng.uniform(1.5,2.8),.04))],
                        [.093,.08,.01],hair,4)
        if p.v:p.done('Upper lashes'+s,'lid'+s,FACE)
        # Fine hairs break the perfectly smooth contour of the lower lid.
        p=Part()
        for x in arc(25,44,42):
            z=np.interp(x,[25,29,33,37,41,44],[-6.24,-6.88,-7.1,-6.98,-6.6,-5.26])
            a=hit(x,z+rng.uniform(-.34,.16))
            if a is not None and a.y<-103:
                v=V((d*(x-25)*.04,-rng.uniform(.73,1.25),-rng.uniform(.46,1.01)))
                p.tube([world(a),world(a)+v*.55,world(a)+v],[.057,.045,.009],hair,4)
        if p.v:p.done('Lower lashes'+s,'lower'+s,FACE)

def mouth():
    # The upper arch is fixed and sits slightly in front of the lower arch.
    # Roots enter the gum line. Only a narrow incisal edge shows in speech.
    upper=mat('Ivory • incisors',(.334,.289,.229),0,.42)
    lower=mat('Ivory • lower',(.224,.183,.147),0,.46)
    root=mat('Ivory • neck',(.205,.156,.102),0,.48)
    gum=mat('Gingiva',(.155,.039,.036),0,.41,.11)
    dark=mat('Oral vault',(.043,.0075,.0065),0,.63)
    rose=mat('Lingual surface',(.309,.079,.064),0,.38,.41,2700)
    for m in (upper,lower,root,rose,gum):
        bs=m.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Subsurface Weight'].default_value=.125
        bs.inputs['Subsurface Scale'].default_value=.0011
        bs.inputs['Specular IOR Level'].default_value=.18
    for d,bone in [(1,'head'),(-1,'jaw')]:
        top=d==1
        enamel=upper if top else lower
        arch=Part()
        gingiva=Part()
        # Each row follows the dental arcade, with distinct cutting edges,
        # lateral incisors, pointed canines, and more rounded posterior crowns.
        dims=([(4.15,-120.3,8.37,10.55,.095),(11.66,-118.4,7.09,9.6,.41),
               (17.83,-114.4,7.39,10.3,.81),(22.31,-108,7.82,8.9,1.12),
               (25.35,-100.8,7.7,8.55,1.28),(27.48,-92.3,9.47,7.62,1.43),
               (28.54,-82.72,9.5,7,1.5)] if top else
              [(2.8,-117,5.57,8,.06),(8.68,-116.1,6.25,8.31,.26),
               (14.72,-113.5,6.76,9.0,.65),(19.3,-108.1,7.4,8.03,1.04),
               (22.56,-101.33,7.22,7.42,1.21),(25.02,-92.7,10.6,7,1.38),
               (26.18,-82.64,9.65,6.95,1.49)])
        for sign,_ in sides:
            for i,(x,y,width,length,turn) in enumerate(dims):
                edge=(-73.62 if top else -73.45)+d*[0,.79,.18,.8,.81,1,1][i]+sign*.089
                axis=Matrix.Rotation(sign*turn,3,'Z')
                c=V((x*sign,y-(1.08 if top else .15),edge))
                layers=[]
                for u,w,r,back in [(0,.84,.43,-1.18),(.04,.98,.79,-1),(.16,1,1.6,-.55),
                                    (.54,1.015,2.52,0),(.79,.91,2.73,.23),(1,.72,2.5,.82),(1.23,.58,2,1.36)]:
                    ring=[]
                    for a in angles(28):
                        xx=math_sign_power(sin(a),.62)
                        yy=math_sign_power(cos(a),.68)
                        tip=(1.85*abs(xx) if i==2 else .31*xx*xx)*max(0,1-2*u)
                        if i>2:tip+=.78*(1-abs(yy))*max(0,1-u*2)
                        ring.append(world(c+axis@V((xx*width*w*.5,back-yy*r*(1 if i<3 else 1.34),d*(length*u+tip)))))
                    layers.append(ring)
                arch.loft(layers,[enamel]*4+[root]*2)
        rows=[]
        for t in arc(-1.49,1.49,93):
            cx=(29 if top else 26.5)*sin(t)
            cy=-80-(40.9 if top else 37.7)*cos(t)
            h=-72.8+d*(11.1+1.33*cos(t*23)-(1.8 if not top else 0))
            rows.append([world((cx+4*sin(t)*cos(a),cy-4*cos(t)*cos(a),h+4.6*sin(a))) for a in angles(16)])
        gingiva.loft(rows,gum)
        arch.done('Dental arch • '+bone,bone,FACE,1)
        gingiva.done('Gums • '+bone,bone,FACE,1)
    # A continuous, recessed throat behind the tongue. Keep the front open.
    p=Part()
    p.ball(world((0,-57,-76)),(39,16,37),dark,36)
    p.ball(world((0,-88,-54)),(29,30,11),dark,32)
    p.done('Palate and throat','head',FACE)
    p=Part()
    profile=[(-50,13,-87,9),(-61,20,-82,11),(-74,22,-78,11),(-85,21,-77,9),
             (-96,18,-76,6),(-105,14,-76,4.8),(-111,10,-74.4,3.95),(-113,6,-74.8,2.83),(-114,1,-75.3,1)]
    p.loft([[world((w*sin(t),y,z+r*cos(t)-1.25*max(0,cos(t))**20)) for t in angles(40)]
             for y,w,z,r in profile],rose)
    o=p.done('Tongue • root to tip',None,FACE,2)
    gs=[o.vertex_groups.new(name='tongue.'+n) for n in ('base','mid','tip')]
    for vert in o.data.vertices:
        y=(4-vert.co.y*1000)/scale
        a=max(0,min(1,(y-75)/21))
        b=max(0,min(1,(y-96)/14))
        for g,w in zip(gs,(1-a,a-b,b)):
            if w>0:g.add([vert.index],w,'REPLACE')

def math_sign_power(x,e):
    return abs(x)**e if x>=0 else -abs(x)**e

def upper_face():
    import groom
    face=sculpt()
    eyes(face)
    groom.build(face)

def build():
    setup()
    upper_face()
    mouth()

