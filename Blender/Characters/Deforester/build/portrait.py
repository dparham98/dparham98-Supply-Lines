"""The Deforester's facial sculpt and ocular implant.

The included head cage derives from Blender Studio's CC0 Human Base Meshes
v1.4.1. See portrait_data/README.md. Dimensions here are millimetres relative
to the eye line, with the camera looking down +Y.
"""
from pathlib import Path
from math import sin, cos, pi, tau
from random import Random

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

DATA = Path(__file__).resolve().parent / "portrait_data"


def material(name, color, metal=0, rough=.4, glow=0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = (*color, 1)
    mat.roughness, mat.metallic = rough, metal
    s = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs
    s['Base Color'].default_value = (*color, 1)
    s['Metallic'].default_value = metal
    s['Roughness'].default_value = rough
    if glow:
        s['Emission Color'].default_value = (*color, 1)
        s['Emission Strength'].default_value = glow
    return mat


def skin_material():
    face = material('Skin • smoke & windburn', (.425, .206, .121), rough=.54)
    nodes, link = face.node_tree.nodes, face.node_tree.links.new
    base = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    base.inputs['Subsurface Weight'].default_value = .09
    base.inputs['Subsurface Scale'].default_value = .0019
    base.inputs['Specular IOR Level'].default_value = .29
    tex = nodes.new('ShaderNodeTexImage')
    tex.location = (-790, 340)
    tex.image = bpy.data.images.load(str(DATA/'windburn.png'))
    tex.image.name = 'Deforester • complexion and stubble'
    tex.image.pack()
    link(tex.outputs[0], base.inputs['Base Color'])
    noise = nodes.new('ShaderNodeTexNoise')
    noise.location = (-800, -50)
    noise.inputs['Scale'].default_value = 306
    noise.inputs['Detail'].default_value = 2.5
    bump = nodes.new('ShaderNodeBump')
    bump.location = (-475, -30)
    bump.inputs['Strength'].default_value = .36
    bump.inputs['Distance'].default_value = .00028
    link(noise.outputs[0], bump.inputs['Height'])
    link(bump.outputs[0], base.inputs['Normal'])
    return face


def mesh(name, points, faces, materials, slots=None):
    world = np.asarray(points, dtype='f') * .001 + (0, 0, 1.755)
    data = bpy.data.meshes.new(name)
    data.from_pydata(world.tolist(), [], faces)
    for m in materials:
        data.materials.append(m)
    if slots is not None:
        data.polygons.foreach_set("material_index", np.array(slots, dtype=np.int32))
    data.polygons.foreach_set("use_smooth", np.ones(len(faces), dtype=bool))
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    return obj


def sculpt():
    with np.load(DATA/'head_cage.npz') as cage:
        x, y, z = cage['xyz'].astype('f').T / 100
        faces = cage['faces'].tolist()
        uv = cage['uv'].astype('f') / 65535
    a = abs(x)
    front = np.clip((48-y)/23, 0, 1)

    def bell(t):
        return np.exp(-t*t)

    def pull(xx, zz, w, h):
        return bell((a-xx)/w)*bell((z-zz)/h)

    # Set the orbits deep into the upper cheek. The raised outside corner of
    # the good eye and low inner brow give the face its set expression.
    X = x * (1.052 + .126*pull(48,-91,37,38) + .047*pull(55,-25,27,19))
    Z = z * np.where(z > 0, 1.15, 1.04)
    Z += front * (-4.8*pull(14,16,20,11) - 2.32*pull(30,4,14,3) +
                  1.36*pull(38,-6,12,4) + .92*pull(46,0,8,5) -
                  1.65*pull(29,-74,14,13) - 2.1*pull(46,-88,16,20))
    Y = y * np.where(y > 0, 1.057, 1.02) - 100
    Y += front * (-5.7*pull(25,17,26,9) - 3.2*pull(9,-20,10,17) -
                  3.35*pull(46,-24,17,14) + 3.85*pull(49,-57,15,19) -
                  8.3*pull(12,-102,27,16) + 1.55*pull(0,-100,4,10) +
                  2.85*pull(23,-77,15,9) - 3.7*pull(46,-94,23,20) +
                  2.2*pull(12,-69,20,13))
    # Nasolabial creases, a mid-brow furrow, tear trough and subtle asymmetry.
    fold = a - 20 - .51*(-z-43) + .006*(-z-43)**2
    Y += front*(2.7*bell(fold/3.8)*pull(28,-59,17,17) +
                1.6*bell((a-6-.2*(z-20))/2.5)*bell((z-21)/11) +
                1.85*bell((z+16-.017*(a-36)**2)/2.7)*pull(37,-14,18,7))
    X -= 1.86*front*pull(0,-32,12,13)
    Z += .97*front*bell((x-24)/19)*bell((z+70)/11)
    # Recess the blind orbit beneath the flange, while retaining continuous
    # cheek geometry for posing. Taper the cut neck into the uniform collar.
    Y += 8.4*front*bell((x+34)/20)*bell(z/15)
    base = np.clip((-z-81)/42, 0, 1)*np.clip((y-21)/32, 0, 1)
    X *= 1-.23*base
    Y -= .17*base*Y
    Z += front*1.65*bell((z+73)/10)*np.tanh((-z-71)/6)
    P = np.column_stack((X, Y, Z))
    skin = mesh('Deforester • portrait', P, faces, [skin_material()])
    skin.data.uv_layers.new(name='Complexion').data.foreach_set('uv', uv.ravel())
    # The only open ring is the neck. Close its underside inside the collar.
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(skin.data)
    edges = [e for e in bm.edges if e.is_boundary]
    for v in {v for e in edges for v in e.verts}:
        v.co.z = 1.620
        v.co.x *= .86
        v.co.y *= .72
    cap = bmesh.ops.holes_fill(bm, edges=edges)['faces']
    for f in cap:
        f.smooth = False
    bmesh.ops.triangulate(bm, faces=cap)
    bm.to_mesh(skin.data)
    bm.free()
    skin['Anatomy'] = 'Custom sculpt over Blender Studio Human Base Meshes v1.4.1 (CC0)'
    return BVHTree.FromPolygons(P, faces)


class Detail:
    """Combine separate solids which will move with the same bone."""
    def __init__(self):
        self.points, self.faces, self.indices, self.materials = [], [], [], []

    def face(self, face, mat):
        if mat not in self.materials:
            self.materials.append(mat)
        self.indices.append(self.materials.index(mat))
        self.faces.append(face)

    def loft(self, layers, bands, start_mat=None, end_mat=None):
        count = len(layers[0])
        offset = len(self.points)
        for layer in layers:
            self.points.extend(layer)
        if start_mat:
            self.face(tuple(reversed(range(offset, offset+count))), start_mat)
        for m in bands:
            for i in range(count):
                a, b = offset+i, offset+(i+1)%count
                self.face((a, b, b+count, a+count), m)
            offset += count
        if end_mat:
            self.face(tuple(range(offset, offset+count)), end_mat)

    def turn(self, origin, profiles, bands, n=48, angle=0, spin=0, end=None):
        # Surface of revolution about the forward-facing axis.
        origin = Vector(origin)
        U, V = Vector((cos(angle), sin(angle), 0)), Vector((0, 0, 1))
        N = U.cross(V)
        ring = [U*cos(tau*i/n+spin)+V*sin(tau*i/n+spin) for i in range(n)]
        self.loft([[origin+N*h+rad*p for p in ring] for rad,h in profiles],
                  bands, bands[0], end or bands[-1])

    def finish(self, name):
        return mesh(name, self.points, self.faces, self.materials, self.indices)


def organic_eye(sculpt):
    eye = Detail()
    iris = material('Eye • glacier grey', (.071,.096,.088), 0, .21)
    tex = iris.node_tree.nodes.new('ShaderNodeTexImage')
    tex.location = (-520, 180)
    tex.image = bpy.data.images.load(str(DATA/'iris.png'))
    tex.image.name = 'Deforester • iris'
    tex.image.pack()
    s = next(n for n in iris.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    iris.node_tree.links.new(tex.outputs[0], s.inputs['Base Color'])
    s.inputs['Specular IOR Level'].default_value = .23
    glint = material('Eye • corneal catchlight', (.83,.93,1), 0, .09, .44)
    ball = (34.22, -100.15, -.79)
    profile = [(12.54*cos(ang*.105),12.54*sin(ang*.105)) for ang in range(-13,10)]
    profile.extend([(6.28,10.95),(5.64,11.5),(4.9,11.9),(3.47,12.55),
                    (2.97,12.75),(.88,12.98)])
    eye.turn(ball, profile, [iris]*(len(profile)-1), n=44)
    eye.turn((32.25,-112.92,.26),[(.53,0),(.44,.31),(.12,.45)],[glint,glint],n=10)
    sphere = eye.finish("Eye • natural").data
    uv = sphere.uv_layers.new(name='Cornea')
    for loop, item in zip(sphere.loops, uv.data):
        x,y,z = eye.points[loop.vertex_index]
        item.uv = (.5 + (x - ball[0])/25.2, .5 + (z - ball[2])/25.2)
    # Each brow hair follows the actual curved orbital ridge and tapers at
    # its outer end. A sparse touch of grey breaks up the silhouette.
    brow = Detail()
    umber = material('Brow • umber', (.026,.014,.009), 0, .68)
    ash = material('Brow • ash', (.114,.077,.049), 0, .63)
    rng = Random(91)

    def at(x,z):
        return sculpt.ray_cast((x,-170,z), (0,1,0))[0]

    for _ in range(380):
        x = rng.uniform(12,57)
        h = 8 + .406*(x-14) - .022*max(0,x-39)**2
        z = h + rng.gauss(-1,1.6) - 2.5*max(0,(32-x)/20)
        p = at(x,z)
        q = at(x+rng.uniform(2.8,6), z+rng.uniform(1.6,4.1)-.13*(x-16))
        if not p or not q:
            continue
        mid = at(.5*(p.x+q.x), .5*(p.z+q.z))
        k = len(brow.points)
        w = Vector((0,0,rng.uniform(.13,.33)))
        p.y -= .19
        q.y -= .24
        mid.y -= rng.uniform(.5,1.05)
        brow.points.extend([p-w, mid-w, q, mid+w, p+w])
        m = umber if rng.random() < .92 else ash
        brow.face((k,k+1,k+3,k+4),m)
        brow.face((k+1,k+2,k+3),m)
    # A fine lash line at the shadow edge of the upper lid. For each sample,
    # intersect with the orbital mesh rather than a duplicate copy of the eye.
    for j in range(92):
        x = 24.5 + 22*j/92
        h = np.interp(x, [24,26,29,31,34,38,41,44,46,47],
                         [-1.5,-.4,.5,.9,1.4,1.8,1.9,1.8,1.2,.5])
        p = at(x,h+.37)
        if p is None or p.y > -102:
            continue
        w = rng.uniform(.05, .15)
        q = p+Vector((.45 + .068*(x-23),-rng.uniform(1.11,2.36),rng.uniform(-.6,.11)))
        k = len(brow.points)
        brow.points.extend([p+Vector((-w,.38,.22)),q,p+Vector((w,.24,.22))])
        brow.face((k,k+1,k+2), umber)
    brow.finish('Brow and lashes • left')


def implant(sculpt):
    black = material("Orbital • carbon gasket", (.008,.009,.011), .12, .48)
    gunmetal = material("Orbital • blued steel", (.037,.048,.059), .68, .34)
    nickel = material("Orbital • nickel", (.235,.252,.255), .84, .26)
    brass = material("Orbital • brass", (.34,.158,.065), .78, .3)
    red = material("Orbital • ruby glass", (.30,.002,.001), .23, .14, .41)
    ring = material("Orbital • red diode", (1,.002,.001), .14, .18, 3.2)
    core = material("Orbital • emitter", (1,.041,.013), .08, .13, 8.6)
    socket = Detail()
    center = (-36, -124, .6)
    angle = -.212
    U = Vector((cos(angle), sin(angle), 0))
    V = Vector((0,0,1))
    N = U.cross(V)

    def around(x,z,depth):
        return Vector(center) + x*U + z*V + depth*N

    # Unequal cheek and temple flanges. The outer return curves back into
    # the skin while the circular objective is set into a flat bearing.
    outline = [(-12,11),(-19,21),(-37,25),(-57,22),(-67,13),
               (-71,-4),(-65,-16),(-54,-18),(-47,-27),
               (-34,-29),(-25,-25),(-15,-16),(-12,-6)]
    rim = []
    for i,(x,z) in enumerate(outline):
        u,v = outline[(i+1)%len(outline)]
        for t in (0,.2,.4,.6,.8):
            xx,zz = x*(1-t)+u*t, z*(1-t)+v*t
            loc = sculpt.ray_cast((xx,-180,zz), (0,1,0))[0]
            if loc:
                rim.append(loc)
    layers = []
    for w,h in [(0,-3),(0,.9),(.04,1.8),(.11,2.1),(.11,3.5),(.17,4.3),(.48,4.6),(.86,4.8)]:
        row = []
        for p in rim:
            x,z = p.x-center[0], p.z-center[2]
            v = Vector((x,0,z)).normalized()
            q = around(v.x*11, v.z*11, 1)
            a = p.lerp(q,w)
            a.y -= h
            a.y = max(a.y, center[1] + (a.x-center[0]) * sin(angle) - 1.45)
            row.append(a)
        layers.append(row)
    backing = [Vector((p.x, -62, p.z)) for p in rim]
    socket.loft([backing] + layers, [black,black,black,black,nickel,gunmetal,gunmetal,gunmetal],
                None, gunmetal)
    socket.points.append(Vector((-36,-62,0)))
    for i in range(len(backing)):
        socket.face((len(socket.points)-1, (i+1)%len(backing), i), black)
    # Rear stepped shell and index collar.
    socket.turn(center,[(18,-22),(21,-14),(21,-1),(19.7,1),(19.4,3),
                        (17.9,4.1),(17.7,4.26),(17.3,4.32),(16.3,4.24),
                        (15.6,3.3),(15.22,2.98)],
                [black,gunmetal,nickel,gunmetal,gunmetal,nickel,nickel,gunmetal,gunmetal,black],
                n=60,angle=angle)
    for i in range(8):
        a = tau*(i+.5)/8
        socket.turn(around(18*cos(a),18*sin(a),3.95),
                    [(1.04,-.5),(1.06,.15),(.84,.37),(.54,.39),(.45,.12)],
                    [black,nickel,nickel,black],n=8,angle=angle,spin=a)
    for x,z in [(-27,-20),(-47,-20),(-20,15),(-55,14),(-61,-9)]:
        p = sculpt.ray_cast((x,-180,z), (0,1,0))[0]
        socket.turn(p, [(2.6,-4),(2.6,5.8),(2.15,6.7),(1.54,6.9),(.92,6.88),(.82,6.62)],
                    [gunmetal,gunmetal,brass,brass,black], n=8,angle=angle)
    socket.finish('Orbital • titanium socket')
    # A convex ruby objective set behind the threaded outer collar. A dark
    # secondary ring delineates the emissive core even without bloom.
    lens=Detail()
    lens.turn(center,[(15.6,2),(15.2,4.68),(14.9,5),(13.16,5),(12.9,4.65),
                      (12.5,4.45),(12.04,4.7),(11.72,5.33),(11.6,6.32),
                      (11.14,6.77),(10.76,6.73),(10.28,6.28),(9.3,6.25),
                      (8.45,6.98),(7.21,7.93),(5.93,8.58),(4.1,9.16),
                      (3.58,9.37),(2.5,9.63),(1.3,9.8)],
              [black,red,ring,red,black,black,black,brass,nickel,brass,black,black,
               red,red,ring,ring,red,core,core],n=60,angle=angle)
    lens.finish('eye_lens_rig')


def build():
    head = sculpt()
    organic_eye(head)
    implant(head)
