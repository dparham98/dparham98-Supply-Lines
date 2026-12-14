"""Small-scale armour construction in mm. All meshes use the Marine's bind space."""
from pathlib import Path
from math import sin, cos, pi, tau, sqrt, atan2, exp, radians
import bpy, bmesh
from mathutils import Vector as V, Matrix, Quaternion
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
rig = bpy.data.objects['Marine_Rig']
scene = bpy.context.scene
sides = [(1,'.L'),(-1,'.R')]
X,Y,Z = V((1,0,0)),V((0,1,0)),V((0,0,1))
def mat(name, rgb, metal=0, rough=.4, grain=0, size=500):
    m = bpy.data.materials.new(name)
    m.use_nodes=True
    m.diffuse_color=(*rgb,1)
    m.roughness,m.metallic=rough,metal
    nodes=m.node_tree.nodes
    link=m.node_tree.links.new
    p=nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=m.diffuse_color
    p.inputs['Roughness'].default_value=rough
    p.inputs['Metallic'].default_value=metal
    if grain:
        n=nodes.new('ShaderNodeTexNoise')
        n.location=(-740,180)
        n.inputs['Scale'].default_value=size
        n.inputs['Detail'].default_value=3.4
        uv=nodes.new('ShaderNodeTexCoord')
        uv.location=(-1000,150)
        link(uv.outputs['Object'],n.inputs[0])
        bump=nodes.new('ShaderNodeBump')
        bump.location=(-300,-100)
        bump.inputs['Strength'].default_value=grain
        bump.inputs['Distance'].default_value=.00018
        link(n.outputs[0],bump.inputs['Height'])
        link(bump.outputs[0],p.inputs['Normal'])
        ramp=nodes.new('ShaderNodeMapRange')
        ramp.location=(-310,310)
        ramp.inputs[3].default_value=rough-.14
        ramp.inputs[4].default_value=rough+.15
        link(n.outputs[0],ramp.inputs[0])
        link(ramp.outputs[0],p.inputs['Roughness'])
    return m

iv=mat('Pearl • fired ivory',(.606,.524,.435),.59,.352,.29,810)
gold=mat('Chased gold',(.73,.415,.14),.9,.326,.29)
darkgold=mat('Incised bronze',(.24,.094,.019),.81,.38,.25)
pale=mat('Gilt highlights',(.937,.626,.285),.91,.28,.18)
silver=mat('Brushed nickel',(.356,.321,.291),.83,.338,.26)
steel=mat('Blued steel',(.105,.099,.096),.79,.367,.29)
black=mat('Gaskets',(.011,.013,.016),.09,.49,.19)
weave=mat('Carbon • pressure suit',(.023,.022,.026),.05,.62,.77,1250)
blue=mat('team_color',(.019,.028,.102),.454,.337,.25)
sapphire=mat('Sapphire',(.01,.15,.286),.54,.163)
def collection(name):
    c=bpy.data.collections.get(name)
    if not c:
        c=bpy.data.collections.new(name)
        scene.collection.children.link(c)
    return c

def skin(o,bone):
    o.parent=rig
    if bone:
        o.vertex_groups.new(name=bone).add(list(range(len(o.data.vertices))),1,'REPLACE')
    o.modifiers.new('Marine • deformation','ARMATURE').object=rig
    return o

def finish(name,verts,faces,mats,slots,bone,group='02 • Harness',recalc=True,sub=0):
    m=bpy.data.meshes.new(name)
    m.from_pydata((np.asarray(verts)*.001).tolist(),[],faces)
    for matl in mats: m.materials.append(matl)
    if slots: m.polygons.foreach_set('material_index',np.asarray(slots,dtype='i'))
    if recalc:
        bm=bmesh.new()
        bm.from_mesh(m)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(m)
        bm.free()
    m.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
    m.update()
    o=bpy.data.objects.new(name,m)
    collection(group).objects.link(o)
    skin(o,bone)
    if sub:
        mod=o.modifiers.new('Fine surface','SUBSURF')
        mod.levels=1
        mod.render_levels=sub
    return o

class Part:
    def __init__(self):
        self.v,self.f,self.m,self.i=[],[],[],[]
    def face(self,indices,m):
        if m not in self.m:self.m.append(m)
        self.i.append(self.m.index(m))
        self.f.append(indices)
    def loft(self,rings,m,cap=True,wrap=True):
        start=len(self.v)
        n=len(rings[0])
        for row in rings:self.v.extend(row)
        bands=m if isinstance(m,list) else [m]*(len(rings)-1)
        if cap:self.face(tuple(range(start+n-1,start-1,-1)),bands[0])
        for j,material in enumerate(bands):
            for i in range(n if wrap else n-1):
                a,b=start+i,start+(i+1)%n
                self.face((a,b,b+n,a+n),material)
            start+=n
        if cap:self.face(tuple(range(start,start+n)),bands[-1])
    def done(self,name,bone,group='02 • Harness',sub=0,recalc=True):
        return finish(name,self.v,self.f,self.m,self.i,bone,group,recalc,sub)
    def ball(self,p,d,m,n=20,rot=None):
        p=V(p)
        rot=rot if rot is not None else Matrix.Identity(3)
        def row(a):
            return [p+rot@V((d[0]*cos(a)*cos(t),d[1]*cos(a)*sin(t),d[2]*sin(a))) for t in angles(n)]
        self.loft([row(3.12*(j/(n//2)-.5)) for j in range(n//2+1)],m)
    def disc(self,p,normal,rad,length,m,n=40,bevel=.7):
        p=V(p)
        w=V(normal).normalized()
        u=w.orthogonal().normalized()
        v=w.cross(u)
        r=rad
        h=length/2
        b=min(bevel,h*.75,r*.33)
        self.loft([[p+w*z+(u*cos(t)+v*sin(t))*a for t in angles(n)] for a,z in
                   [(r-b,-h),(r,-h+b),(r,h-b),(r-b,h)]],m)
    def rivet(self,p,w,r=2.5):
        w=V(w).normalized()
        self.disc(p,w,r*1.27,r*.62,darkgold,16)
        self.disc(V(p)+w*r*.36,w,r,r*.66,pale,16)
        self.disc(V(p)+w*r*.705,w,r*.39,r*.07,steel,6)
    def tube(self,pts,r,m,n=8,flat=1):
        pts=list(map(V,pts))
        rings=[]
        u=None
        for j,p in enumerate(pts):
            w=(pts[min(j+1,len(pts)-1)]-pts[max(0,j-1)]).normalized()
            if u is None:u=w.orthogonal().normalized()
            u=(u-w*w.dot(u)).normalized()
            v=w.cross(u)
            rad=r[j] if isinstance(r,(list,tuple)) else r
            rings.append([p+rad*(u*cos(t)+flat*v*sin(t)) for t in angles(n)])
        self.loft(rings,m)
    def star(self,c,sign,r):
        c=V(c)
        w=Y*sign
        self.disc(c,w,r*1.15,7,darkgold,80)
        self.disc(c+w*3,w,r*1.11,5,pale,80)
        self.disc(c+w*5,w,r,4,blue,80)
        a=len(self.v)
        self.v.append(c+w*12)
        for j,t in enumerate(angles(16)):
            self.v.append(c+w*7.2+(X*sin(t)+Z*cos(t))*r*(.96 if j%4==0 else .68 if j%2==0 else .23))
        for j in range(16):self.face((a,a+1+j,a+1+(j+1)%16),gold if j%2 else pale)

def angles(n):
    return [tau*i/n for i in range(n)]
def arc(start,end,n):
    return [start+(end-start)*i/n for i in range(n+1)]
def cubic(points,n=16):
    a,b,c,d=map(V,points)
    return [a*(1-t)**3+b*3*t*(1-t)**2+c*3*t*t*(1-t)+d*t**3 for t in arc(0,1,n)]
def oval(rx,ry,z,cy=0,cx=0,n=80):
    return [V((cx+rx*sin(t),cy-ry*cos(t),z)) for t in angles(n)]
def loop(part,pts,r,m,n=8):
    part.tube(pts+[pts[0]],r,m,n)

