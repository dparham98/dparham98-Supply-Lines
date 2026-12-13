"""Mesh construction in metres, in the character's rest space."""
import bpy, bmesh
from mathutils import Matrix, Vector as V, Quaternion as Q
from math import *
from collections import defaultdict

X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))
O=V((0,0,0))
def sat(x): return min(1,max(0,x))
def ease(x):
    t=sat(x)
    return t*t*(3-2*t)
def sgnpow(a,e): return copysign(abs(a)**e,a)
def rgb(h):
    return tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4))
def mix(a,b,w):
    return {a:1-w,b:w}
def rot(axis,d): return Q(axis,radians(d))
def lerp(a,b,t): return a*(1-t)+b*t

def mat(name,h,metal=0,rough=.54,grain=0,emit=0,nap=0):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    col=rgb(h)
    m.diffuse_color=(*col,1)
    m.roughness=rough
    m.metallic=metal
    n=m.node_tree.nodes
    link=m.node_tree.links.new
    shader=next(no for no in n if no.type=='BSDF_PRINCIPLED')
    def node(typ,x,y):
        no=n.new('ShaderNode'+typ)
        no.location=(x,y)
        return no
    s=shader.inputs
    s['Base Color'].default_value=(*col,1)
    s['Roughness'].default_value=rough
    s['Metallic'].default_value=metal
    s['Sheen Weight'].default_value=nap
    s['Sheen Tint'].default_value=(*[a**.53 for a in col],1)
    if name=='team_color':
        s['Specular IOR Level'].default_value=.24
    if name[:2] in ('01','02'):
        s['Specular IOR Level'].default_value=.26
    if emit:
        s['Emission Color'].default_value=(*col,1)
        s['Emission Strength'].default_value=emit
    if grain:
        coord=node('TexCoord',-1090,10)
        def noise(freq,y):
            no=node('TexNoise',-840,y)
            no.inputs['Scale'].default_value=freq
            no.inputs['Detail'].default_value=3.0
            no.inputs['Roughness'].default_value=.69
            link(coord.outputs['Generated'],no.inputs[0])
            return no.outputs[0]
        base=noise(7,350)
        fine=noise(grain,-50)
        t=node('MixRGB',-605,320)
        t.inputs[0].default_value=.45
        link(base,t.inputs[1])
        link(fine,t.inputs[2])
        ramp=node('ValToRGB',-380,390)
        a,b=ramp.color_ramp.elements
        a.position=.29
        a.color=(*[x*.43 for x in col],1)
        b.position=.72
        b.color=(*[x*1.6+.003 for x in col],1)
        link(t.outputs[0],ramp.inputs[0])
        link(ramp.outputs[0],s['Base Color'])
        bump=node('Bump',-315,-245)
        bump.inputs['Strength'].default_value=.29 if metal<.3 else .17
        bump.inputs['Distance'].default_value=.00065
        link(fine,bump.inputs['Height'])
        link(bump.outputs[0],s['Normal'])
        remap=node('MapRange',-330,90)
        remap.inputs[3].default_value=max(.07,rough-.28)
        remap.inputs[4].default_value=min(1,rough+.28)
        link(t.outputs[0],remap.inputs[0])
        link(remap.outputs[0],s['Roughness'])
    return m

def palette():
    global cloth,lapel,welt,thread,hide,edge,rubber,iron,steel,silver,gold,oxide,black,team,amber,red,arc,hot,flame,glove
    cloth=mat('01 | Black waxed twill','181b1f',0,.69,242,nap=.15)
    lapel=mat('02 | Graphite whipcord','23252a',0,.57,170,nap=.15)
    welt=mat('Seams | burnished piping','383835',.08,.42,105)
    thread=mat('Thread | flax','837965',.05,.65)
    hide=mat('Harness | black bridle leather','221c19',.02,.39,144)
    edge=mat('Harness | rubbed edges','594336',.06,.48,104)
    rubber=mat('Gaiter | ribbed rubber','171719',.08,.6,64)
    glove=mat('Glove | black nappa','282524',0,.49,120)
    iron=mat('Armour | charcoal enamel','2c3337',.57,.37,185)
    steel=mat('Metal | parkerised steel','535b60',.74,.39,116)
    silver=mat('Metal | worn edges','abb0ae',.88,.32,145)
    gold=mat('Trim | tarnished brass','b48b55',.77,.38,128)
    oxide=mat('Conduit | copper','994725',.52,.39,82)
    black=mat('Recesses | blued','0f1317',.44,.45)
    team=mat('team_color','2973f2',.1,.6)
    amber=mat('Safety | ochre enamel','e79625',.36,.44,110)
    red=mat('Status | ruby','ff1604',.05,.18,emit=4)
    arc=mat('Build | welding arc','74eaff',0,.3,emit=20)
    hot=mat('Build | sparks','ff961b',0,.4,emit=9)
    flame=mat('Shot | flare','ffb349',0,.35,emit=9)

def collection(name):
    global coll
    coll=bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(coll)
    return coll

class Part:
    """One editable part, grouped by function, with per-vertex skin influences."""
    def __init__(self,name,bone=None,at=None):
        self.name,self.default,self.at=name,bone,at or (lambda p:p)
        self.v,self.f,self.s,self.ids,self.m,self.w=[],[],[],[],[],[]
    def vert(self,p,w=None):
        p=V(p)
        h=w or self.default
        if callable(h): h=h(p)
        if isinstance(h,str): h={h:1}
        self.w.append(h)
        self.v.append(tuple(self.at(p)))
        return len(self.v)-1
    def face(self,indices,m,s=True):
        if m not in self.m: self.m.append(m)
        self.ids.append(self.m.index(m))
        self.f.append(indices)
        self.s.append(s)
    def link(self,a,b,m,close=True,s=True):
        for i in range(len(a) if close else len(a)-1):
            j=(i+1)%len(a)
            self.face([a[i],a[j],b[j],b[i]],m(i) if callable(m) else m,s)
    def loft(self,rings,m,w=None,caps=True,close=True,s=True):
        ids=[]
        for i,row in enumerate(rings):
            cur=[self.vert(v,w) for v in row]
            if i: self.link(ids[-1],cur,(lambda j:m(i-1,j)) if callable(m) else m,close,s)
            ids.append(cur)
        if caps:
            self.face(ids[0][::-1],m(0,0) if callable(m) else m,False)
            self.face(ids[-1],m(len(rings)-2,0) if callable(m) else m,False)
        return ids
    def tube(self,points,r,m,n=8,w=None,closed=False):
        pts=list(map(V,points))
        last=None
        rings=[]
        for i,p in enumerate(pts):
            d=(pts[(i+1)%len(pts) if closed else min(i+1,len(pts)-1)]-pts[i-1 if closed else max(0,i-1)]).normalized()
            a=(last-d*last.dot(d)).normalized() if last is not None else d.orthogonal().normalized()
            b=d.cross(a)
            last=a
            rad=r[i] if isinstance(r,(list,tuple)) else r
            rings.append([p+rad*(a*cos(t)+b*sin(t)) for t in angles(n)])
        ids=self.loft(rings,m,w,not closed)
        if closed: self.link(ids[-1],ids[0],m)
    def cyl(self,a,b,r,m,n=16,bevel=.001,w=None):
        a,b=V(a),V(b)
        d=(b-a).normalized()
        u=d.orthogonal().normalized()
        v=d.cross(u)
        e=min(bevel,(b-a).length*.36,r*.35)
        spec=[(a,r-e),(a+d*e,r),(b-d*e,r),(b,r-e)] if e else [(a,r),(b,r)]
        self.loft([[p+rad*(u*cos(t)+v*sin(t)) for t in angles(n)] for p,rad in spec],m,w,s=n>8)
    def orb(self,p,rad,m,n=16,k=10,w=None,q=None):
        p=V(p)
        q=q or Q()
        self.loft([[p+q@V((rad[0]*sin(a)*cos(t),rad[1]*sin(a)*sin(t),rad[2]*cos(a))) for t in angles(n)] for a in [.019+(pi-.038)*i/k for i in range(k+1)]],m,w)
    def box(self,p,size,m,b=.002,q=None,w=None):
        p=V(p)
        q=q or Q()
        x,y,z=[d*.5 for d in size]
        b=min(b,min(x,y,z)*.8)
        rings=[]
        for h,e in [(-z,b),(-z+b,0),(z-b,0),(z,b)]:
            rings.append([p+q@V((sx*a,sy*c,h)) for sx,sy in [(1,1),(-1,1),(-1,-1),(1,-1)] for a,c in ([(x-e,y-b*1.25),(x-b*1.25,y-e)] if sx*sy>0 else [(x-b*1.25,y-e),(x-e,y-b*1.25)])])
        self.loft(rings,m,w,s=False)
    def plate(self,outline,d,m,w=None):
        self.loft([outline,[V(p)+V(d) for p in outline]],m,w,s=False)
    def done(self,sub=0):
        mesh=bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.v,[],self.f)
        for m in self.m: mesh.materials.append(m)
        for f,sm,mi in zip(mesh.polygons,self.s,self.ids):
            f.use_smooth=sm
            f.material_index=mi
        bm=bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(mesh)
        bm.free()
        ob=bpy.data.objects.new(self.name,mesh)
        coll.objects.link(ob)
        groups=defaultdict(list)
        for i,w in enumerate(self.w):
            if w is None:continue
            for name,value in w.items():
                if value>.00001: groups[(name,round(value,5))].append(i)
        for (name,value),indices in groups.items():
            (ob.vertex_groups.get(name) or ob.vertex_groups.new(name=name)).add(indices,value,'REPLACE')
        if sub:
            mod=ob.modifiers.new('Tailoring','SUBSURF')
            mod.levels=1
            mod.render_levels=sub
        return ob

def angles(n):return [tau*i/n for i in range(n)]
def profile(rows,z):
    for a,b in zip(rows,rows[1:]):
        if b[0]>=z:
            t=sat((z-a[0])/(b[0]-a[0]))
            return [lerp(i,j,t) for i,j in zip(a[1:],b[1:])]
    return rows[-1][1:]
def path(a,b,count):return [lerp(a,b,i/count) for i in range(count+1)]
def bezier(a,b,c,d,n=12):
    return [V(a)*(1-t)**3+V(b)*3*t*(1-t)**2+V(c)*3*(1-t)*t*t+V(d)*t**3 for t in path(0,1,n)]
def stud(p,at,normal,r,finish=None,w=None):
    n=V(normal).normalized()
    v=V(at)
    p.cyl(v-n*r*.25,v+n*r*.22,r,black,16,w=w)
    p.cyl(v+n*r*.15,v+n*r*.48,r*.85,finish or silver,12,w=w)
    p.cyl(v+n*r*.47,v+n*r*.50,r*.35,black,6,w=w)
