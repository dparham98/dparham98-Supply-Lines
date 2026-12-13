"""Geometry and finishes for the Knights' heavy works. Coordinates in Blender metres."""
import bpy
import bmesh
from math import sin, cos, tau
from mathutils import Vector


def finish(name, color, metal, rough, glow=0, grain=1.0):
    """Subtle brushed surfaces, rain streaks and small-scale pitting in local space."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = (*color, 1)
    mat.metallic = metal
    mat.roughness = rough
    tree = mat.node_tree
    shader = tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (*color, 1)
    shader.inputs['Metallic'].default_value = metal
    shader.inputs['Roughness'].default_value = rough
    if glow:
        shader.inputs['Emission Color'].default_value = (*color, 1)
        shader.inputs['Emission Strength'].default_value = glow
    if not grain:
        return mat

    def node(kind, x, y):
        n = tree.nodes.new('ShaderNode' + kind)
        n.location = (x, y)
        return n

    def ramp(src, low, high, x, y):
        n = node('ValToRGB', x, y)
        tree.links.new(src, n.inputs['Fac'])
        for e, p, c in zip(n.color_ramp.elements, (.26, .73), (low, high)):
            e.position = p
            e.color = (*c, 1)
        return n.outputs[0]

    def noise(src, scale, y):
        n = node('TexNoise', -930, y)
        n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = 5
        n.inputs['Roughness'].default_value = .67
        tree.links.new(src, n.inputs[0])
        return n.outputs[0]

    uv = node('TexCoord', -1480, 0).outputs['Object']
    stretch = node('VectorMath', -1220, 430)
    stretch.operation = 'MULTIPLY'
    stretch.inputs[1].default_value = (1, 1, .12)
    tree.links.new(uv, stretch.inputs[0])
    rain = noise(stretch.outputs[0], 32, 430)
    patina = noise(uv, 4, 70)
    micro = noise(uv, 280, -320)
    mix = node('MixRGB', -700, 410)
    mix.inputs[0].default_value = .52
    tree.links.new(rain, mix.inputs[1])
    tree.links.new(patina, mix.inputs[2])
    pigment = ramp(mix.outputs[0], [c*(1-.56*grain) for c in color],
                   [min(1,c*(1+.28*grain)) for c in color], -415, 490)
    gloss = ramp(rain, [rough+.15*grain]*3, [rough-.09*grain]*3, -410, 180)
    tree.links.new(pigment, shader.inputs['Base Color'])
    tree.links.new(gloss, shader.inputs['Roughness'])
    bump = node('Bump', -360, -180)
    bump.inputs['Strength'].default_value = .24*grain
    bump.inputs['Distance'].default_value = .00085
    tree.links.new(micro, bump.inputs['Height'])
    tree.links.new(bump.outputs[0], shader.inputs['Normal'])
    return mat


def octagon(x, y, w, h, cut):
    a, b = w/2, h/2
    c = min(cut, a*.95, b*.95)
    if not c:
        return [(x-a,y-b),(x+a,y-b),(x+a,y+b),(x-a,y+b)]
    return [(x+u, y+v) for u,v in [(-a+c,-b),(a-c,-b),(a,-b+c),(a,b-c),
                                   (a-c,b),(-a+c,b),(-a,b-c),(-a,-b+c)]]


class Assembly:
    """One named, editable assembly of closed shells with per-edge finish radii."""
    def __init__(self):
        self.v, self.f, self.slots, self.indices, self.radii = [], [], [], [], []

    def loft(self, mat, loops, radius=.006):
        if mat not in self.slots:
            self.slots.append(mat)
        k, n = len(self.v), len(loops[0])
        start = len(self.f)
        self.f.append(tuple(reversed(range(k, k+n))))
        for i, loop in enumerate(loops):
            assert len(loop) == n
            self.v.extend(loop)
            self.radii.extend([radius]*n)
            if i:
                for j in range(n):
                    a, b = k+j, k+(j+1)%n
                    self.f.append((a-n,b-n,b,a))
            k += n
        self.f.append(tuple(range(k-n, k)))
        self.indices.extend([self.slots.index(mat)]*(len(self.f)-start))

    def deck(self, mat, outline, z1, z2, r=.006):
        self.loft(mat, [[(x,y,z) for x,y in outline] for z in (z1,z2)], r)

    def face(self, mat, outline, y1, y2, r=.006):
        self.loft(mat, [[(x,y,z) for x,z in outline] for y in (y2,y1)], r)

    def side(self, mat, outline, x1, x2, r=.006):
        self.loft(mat, [[(x,y,z) for y,z in outline] for x in (x1,x2)], r)

    def box(self, mat, x,y,z, w,d,h, r=.006, cut=0):
        self.deck(mat, octagon(x,y,w,d,cut), z-h/2, z+h/2, min(r, .39*min(w,d,h)))

    def tier(self, mat, x,y, levels, r=.009):
        self.loft(mat, [[(u,v,z) for u,v in octagon(x,y,w,d,c)] for z,w,d,c in levels], r)

    def stud(self, mat, x,y,z, rad=.012, depth=.012):
        self.face(mat, [(x+rad*cos(i*tau/8),z+rad*sin(i*tau/8)) for i in range(8)],
                  y-depth/2, y+depth/2, .0013)

    def make(self, name, origin=(0,0,0), group='dragon_yard', segments=2):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([Vector(v)-Vector(origin) for v in self.v], [], self.f)
        for mat in self.slots:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set('material_index', self.indices)
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        weights = bm.edges.layers.float.new('bevel_weight_edge')
        bm.verts.index_update()
        for edge in bm.edges:
            if edge.calc_face_angle(0) > .19:
                edge[weights] = self.radii[edge.verts[0].index]/.06
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        bpy.data.collections[group].objects.link(obj)
        obj.location = origin
        bevel = obj.modifiers.new('Machined edges', 'BEVEL')
        bevel.limit_method = 'WEIGHT'
        bevel.width = .06
        bevel.segments = segments
        bevel.use_clamp_overlap = False
        bevel.harden_normals = True
        normals = obj.modifiers.new('Panel normals', 'WEIGHTED_NORMAL')
        normals.keep_sharp = True
        return obj
