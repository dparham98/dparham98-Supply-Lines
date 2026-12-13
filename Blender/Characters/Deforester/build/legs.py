"""Tailored breeches and welted field boots for the Deforester's bind pose."""

from math import sin, cos, pi, exp, copysign
import bpy
from mathutils import Vector


def _smooth(lo, hi, x):
    t = min(1, max(0, (x - lo) / (hi - lo)))
    return t * t * (3 - 2*t)


def _interp(x, sections):
    for a, b in zip(sections, sections[1:]):
        if x <= b[0]:
            t = max(0, (x-a[0])/(b[0]-a[0]))
            return tuple(i + (j-i)*t for i, j in zip(a[1:], b[1:]))
    return sections[-1][1:]


def _finish(name, color, roughness, grain, relief, metal=0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = (*color, 1)
    mat.roughness, mat.metallic = roughness, metal
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Base Color'].default_value = (*color, 1)
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['Metallic'].default_value = metal

    def node(kind, x, y):
        n = nt.nodes.new('ShaderNode' + kind)
        n.location = (x+bsdf.location.x, y+bsdf.location.y)
        return n

    # Rest-space coordinates keep the grain fixed to the leather through flexion.
    tex = node('TexCoord', -1060, -30)
    size = node('VectorMath', -850, -30)
    size.operation = 'MULTIPLY'
    size.inputs[1].default_value = (.19, .32, .38) if grain != 740 else (.25, .25, .65)
    nt.links.new(tex.outputs['Generated'], size.inputs[0])
    for scale, height in [(36, 90), (grain, -420)]:
        noise = node('TexNoise', -635, height)
        noise.inputs['Scale'].default_value = scale
        noise.inputs['Detail'].default_value = 3.0
        nt.links.new(size.outputs[0], noise.inputs['Vector'])
        if height > 0:
            ramp = node('ValToRGB', -360, height)
            for point, location, amount in zip(ramp.color_ramp.elements, (.22, .78), (.66, 1.46)):
                point.position = location
                point.color = (*(c*amount for c in color), 1)
            nt.links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
            nt.links.new(ramp.outputs[0], bsdf.inputs['Base Color'])
            wear = node('MapRange', -320, -145)
            wear.inputs['From Min'].default_value = .27
            wear.inputs['From Max'].default_value = .77
            wear.inputs['To Min'].default_value = roughness*.76
            wear.inputs['To Max'].default_value = min(1, roughness*1.42)
            nt.links.new(noise.outputs['Fac'], wear.inputs['Value'])
            nt.links.new(wear.outputs[0], bsdf.inputs['Roughness'])
        else:
            bump = node('Bump', -300, height)
            bump.inputs['Strength'].default_value = .48
            bump.inputs['Distance'].default_value = relief
            nt.links.new(noise.outputs['Fac'], bump.inputs['Height'])
            nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


class _Part:
    """Build in millimetres in a right-handed left boot frame, mirroring on finish."""

    def __init__(self, side, materials):
        self.side, self.materials = side, materials
        self.verts, self.faces, self.regions = [], [], []

    def surface(self, rows, material, closed=True, caps=False, smooth=True):
        m, n, start = len(rows), len(rows[0]), len(self.verts)
        self.verts.extend(v for row in rows for v in row)
        for j in range(m-1):
            offset = start + j*n
            for i in range(n if closed else n-1):
                a, b = offset + i, offset + (i+1)%n
                self.faces.append((a,b,b+n,a+n))
                self.regions.append((material(j,i) if callable(material) else material, smooth))
        if caps:
            self.faces.append(tuple(reversed(range(start,start+n))))
            self.faces.append(tuple(range(start+(m-1)*n, start+m*n)))
            self.regions.extend((material(j,0) if callable(material) else material, False)
                                for j in (0,m-2))

    def piping(self, positions, radius, mat, sides=6):
        points = list(map(Vector, positions))
        axis = None
        rows = []
        for i, p in enumerate(points):
            tangent = (points[min(i+1, len(points)-1)]-points[max(i-1,0)]).normalized()
            if axis is None:
                axis = tangent.orthogonal().normalized()
            else:
                axis = (axis - tangent*axis.dot(tangent)).normalized()
            b = tangent.cross(axis)
            rows.append([p + radius*(axis*cos(a)+b*sin(a)) for a in _angles(sides)])
        self.surface(rows, mat, caps=True)

    def finish(self, name, is_boot):
        side = self.side
        suffix = '.L' if side > 0 else '.R'
        # At the ankle the last points out by 9 degrees. The calf slopes to the
        # knee and then to the hip without translating the planted sole.
        points, weights = [], []
        for x,y,z in self.verts:
            dx, dy = _interp(z, [(105,166,8),(515,142,-45),(935,107,0)])
            a = .157 * (1 - _smooth(125,510,z))
            points.append((side*(dx + x*cos(a)-y*sin(a))*.001,
                           (dy + x*sin(a)+y*cos(a))*.001, z*.001))
            if is_boot:
                weights.append(_smooth(68, 169, z + .27*min(y, 0)))
            else:
                weights.append(_smooth(449, 589, z))
        data = bpy.data.meshes.new(name + suffix)
        data.from_pydata(points, [], self.faces if side > 0 else [f[::-1] for f in self.faces])
        data.update()
        slots = {}
        for p, (material, smooth) in zip(data.polygons, self.regions):
            if material not in slots:
                slots[material] = len(slots)
                data.materials.append(self.materials[material])
            p.material_index = slots[material]
            p.use_smooth = smooth
        ob = bpy.data.objects.new(name + suffix, data)
        bpy.context.collection.objects.link(ob)
        names = ('foot','shin') if is_boot else ('shin','thigh')
        low, high = [ob.vertex_groups.new(name=n+suffix) for n in names]
        for i, w in enumerate(weights):
            if w < 1:
                low.add([i], 1-w, 'REPLACE')
            if w > 0:
                high.add([i], w, 'REPLACE')
        return ob


def _angles(count):
    return [i*(2*pi/count) for i in range(count)]


def _power(x, power):
    return copysign(abs(x)**power, x)


# height, width radius, front reach, back reach, roundness
_LAST = [
    (31,64,217,77,.67), (44,64,217,77,.67), (53,65,216,76,.67),
    (65,64,212,75,.67), (76,63,203,74,.71), (83,62,188,73,.74),
    (87,62,161,72,.75), (88,62,149,72,.77), (91,61,139,72,.78),
    (95,62,130,71,.78), (98,60,120,71,.8), (103,59,113,69,.8),
    (111,56,103,68,.82), (124,54,85,65,.86), (138,53,71,61,.91),
    (149,54,66,59,.95), (157,51,62,56,.96), (164,55,63,58,.96),
    (174,54,60,59,.96), (184,53,60,58,.96), (194,54,59,58,.96),
    (208,56,61,60,.97), (235,58,62,65,.97), (266,62,63,72,.97),
    (298,65,64,78,.97), (321,67,65,80,.97), (352,69,68,80,.97),
    (365,69,68,80,.97), (369,68,67,79,.97)
]


def _leather(a, z, extra=0):
    rx, front, rear, k = _interp(z, _LAST)
    y = (rear-front)*.5 - (rear+front)*.5*_power(cos(a), k)
    foot = 1-_smooth(64, 146, z)
    # Rounded heels, narrow waists and a slightly asymmetric toe box.
    width = 1 - foot*(.14*_smooth(-112,-38,y) + .09*exp(-((y+40)/39)**2))
    x = rx*_power(sin(a), k)*width - 6*(1-_smooth(-225,-131,y))*foot
    wrinkles = exp(-((z-171)/55)**2) * (
        2.5*sin(.231*z + 2*sin(a*2 + 1)) + 1.1*cos(z*.314+5*a))
    wrinkles *= .35 + .65*sin(a)**2
    r = extra + wrinkles
    return Vector((x+r*sin(a), y-r*cos(a), z))


def _sole(boot):
    def welt(a, z, extra):
        p = _leather(a, 31, extra)
        p.z = z + 12*(1-_smooth(-225,-170,p.y)) + 5*exp(-((p.y+39)/31)**2)
        return p

    layers = [(9,3),(11,7),(24,7),(26,6),(27,3),(29,6),(33,6),(35,3),
              (37,5),(41,5),(43,2),(44,-3)]
    mats = ['rubber']*5 + ['edge','edge','rubber','rubber','rubber','rubber']
    boot.surface([[welt(a, z, r) for a in _angles(40)] for z,r in layers],
                 lambda j,i: mats[j], caps=True)
    # Segmented rubber tread with an arch break and heel block.
    for y, width in [(-192,51), (-161,66), (-130,68), (-99,66), (-68,58),
                     (-8,53), (24,57), (56,52)]:
        for sign in (-1,1):
            outline = [(5,-11), (width-7,-15), (width,-10),
                       (width,6),(width-8,11),(6,15)]
            def lug(x,dy,z,shrink):
                x += shrink*(width*.5-x)
                return (sign*x, y+dy*(1-shrink), z + 10*(1-_smooth(-225,-164, y+dy)))
            if sign < 0:
                outline.reverse()
            boot.surface([[lug(x,dy,z,shrink) for x,dy in outline]
                          for z,shrink in [(0,.1),(2,0),(15,0)]],
                         'rubber', caps=True, smooth=False)


def _hardware(boot, a, z, r, size, material='bronze'):
    center = _leather(a,z,r)
    tangent = (_leather(a+.01,z,r)-_leather(a-.01,z,r)).normalized()
    up = (_leather(a,z+.2,r)-_leather(a,z-.2,r)).normalized()
    normal = tangent.cross(up).normalized()
    up = normal.cross(tangent)
    rows = [[center + normal*h + size*ratio*(tangent*cos(t)+up*sin(t))
             for t in _angles(8)] for ratio, h in [(1,-1),(1,1),(.73,2),(.44,2)]]
    boot.surface(rows, lambda j,i: 'rubber' if j == 2 and material == 'grommet' else
                 ('bronze' if material == 'grommet' else material), caps=True)


def _strap(boot, z, half):
    # Rolled strap edge and a bent brass buckle following the outer calf.
    profile = [(-half,1),(-half,6),(-half+2,8),(half-2,8),(half,6),(half,1)]
    boot.surface([[_leather(a,z+dz,r) for a in _angles(28)] for dz,r in profile],
                 'strap')
    az = 1.07
    buckle = [(-.19,-1),(.19,-1),(.25,-.83),(.25,.83),(.19,1),
              (-.19,1),(-.25,.83),(-.25,-.83),(-.19,-1)]
    boot.piping([_leather(az+da,z+frac*(half+2),11) for da,frac in buckle], 2.65, 'bronze')
    boot.piping([_leather(az+da,z,rad) for da,rad in
                 [(.25,11),(.07,14),(-.14,14),(-.24,9)]], 2, 'bronze')
    for a in (.34,.57,1.72):
        _hardware(boot, a, z, 8, 3.3, 'bronze' if a>1 else 'rubber')
    boot.surface([[_leather(1.51+t, z+dz, r) for t in (-.08,0,.08)]
                  for dz,r in [(-half-4,1),(-half-2,11),(half+2,11),(half+4,1)]],
                 'strap', closed=False)


def _boot(side, materials):
    b = _Part(side, materials)
    _sole(b)
    b.surface([[_leather(a, z) for a in _angles(32)] for z,*_ in _LAST],
              lambda j,i: 'rubber' if j>=10 and (i<2 or i>=30) else 'hide', caps=True)

    # Toe guard and rolled seam sweeping from the welt over the vamp.
    cap = [(43,1.8),(55,2.3),(66,2.5),(76,2.6),(83,2.5),(87,2.4),
           (88,2.3),(89,1.6),(89.5,-1)]
    def toe(a,z,r):
        t = (z-43)/46.5
        p = _leather(a,z,r)
        p.z += 2.25*t*t
        return p
    b.surface([[toe(a,z,r) for a in _angles(36)] for z,r in cap], 'polish')
    b.piping([toe(a,86.8,2.4) for a in _angles(40)+[0]], 1.1, 'edge', 5)

    # Winged facings and inset tongue. A brass eyelet sits under every lace pass.
    steps = [95,99,106,114,124,138,149,157,164,174,184,194,208,235,266,298,321,352,365]
    for sign in (-1,1):
        angles = [.23,.26,.43,.7,1.03,1.19,1.25]
        if sign < 0:
            angles.reverse()
        def facing(a,z):
            thickness = 2.8 if .24<a<1.22 else .1
            thickness *= _smooth(95,100,z)
            return _leather(sign*a,z + (a-.23)*min(31,max(0,(160-z)*.5)),thickness)
        b.surface([[facing(a,z) for a in angles] for z in steps], 'strap', closed=False)
        b.piping([facing(1.13,z) for z in steps], 1.0,'edge',5)
        b.piping([facing(.29,z) for z in steps], 1.0,'edge',5)

    laces = [110,124,141,157,174,212,234,255,277,298,319]
    for i, z in enumerate(laces):
        for sign in (-1,1):
            _hardware(b, .385*sign, z, 3.15, 5.4, 'grommet')
            if i == 0 and sign < 0:
                b.piping([_leather(a,z,5) for a in (-.385,-.19,0,.19,.385)], 2.7, 'cord')
            if i:
                start = laces[i-1]
                pts = []
                for f in (0,.17,.33,.5,.67,.83,1):
                    t = sin(pi*f)
                    # Draw this lower pass tight enough to run under the ankle strap.
                    lift = 5.4 - 3*t if z == 212 else 5.4 + t*(3.6 + sign*2.9)
                    pts.append(_leather(.385*(1-2*f)*sign,start+(z-start)*f,lift))
                b.piping(pts, 2.65,'cord')

    _strap(b, 192, 13)
    _strap(b, 338, 16)
    # Backstay with rolled edges and a narrow pull loop tucked behind the cuff.
    stay = [80,88,95,103,111,124,138,149,157,164,174,184,194,208,235,266,298,321,352,365]
    b.surface([[_leather(pi+a,z,(3.4 if abs(a)<.23 else .1)*_smooth(80,91,z))
                for a in (-.24,-.2,0,.2,.24)] for z in stay], 'strap', closed=False)
    for a in (-.15,.15):
        b.piping([_leather(pi+a,z,3.3) for z in stay[2:]], .87,'edge',5)
    loop = [(354,2),(361,10),(379,13),(387,12),(390,7),(387,2),(375,-2),(365,-4)]
    b.surface([[_leather(pi+a,z,r) for a in (-.13,0,.13)] for z,r in loop],
              'strap', closed=False)
    # Padded boot opening around the tucked cloth.
    rim = [(352,0),(354,4),(358,6),(369,6),(375,2),(375,-6),(369,-11),(350,-12)]
    b.surface([[_leather(a,z,r) for a in _angles(28)] for z,r in rim], 'hide')
    return b.finish('Welted field boot', True)


def _breeches(side, materials):
    b = _Part(side, materials)
    # Closely-spaced, off-axis rings create the gather where the twill is tucked.
    rings = [(328,53,57,6),(350,54,61,7),(369,61,68,6),(378,65,72,5),
             (382,75,80,6),(389,80,85,6),(400,81,87,6),(413,79,85,5),
             (422,72,77,4),(428,71,76,3),(432,78,83,3),(440,80,85,2),
             (449,78,82,1),(457,73,78,1),(467,75,80,1),(479,81,83,0),
             (489,80,83,0),(505,76,78,0),(517,77,80,0),(533,79,81,3),
             (547,82,83,5),(558,79,82,5),(570,84,90,6),(591,87,95,6),
             (624,83,89,6),(663,82,87,6),(719,83,85,4),(765,83,86,3),
             (828,84,87,2),(878,86,90,2),(939,88,95,1),(968,84,94,2)]

    def twill(a, row, extra=0):
        z, rx, ry, cy = row
        fold = _smooth(356,397,z)*(1-_smooth(557,691,z))
        phase = side*.8 + .019*z
        dz = fold*(17*sin(a+phase) + 7*cos(2*a-.025*z) + 2*sin(4*a+.04*z))
        dr = fold*(2.4*sin(4*a+.032*z) + 1.6*sin(8*a + phase))
        dr += 2*sin(a*5 + phase) + extra
        return ((rx+dr)*sin(a), cy-(ry+dr)*cos(a), z+dz)

    b.surface([[twill(a,row) for a in _angles(30)] for row in rings], 'wool', caps=True)
    for offset in (-.046,.046):
        b.piping([twill(pi*.5+offset,row,.45) for row in rings],1.35,'wool',5)
    return b.finish('Tucked breeches', False)


def build():
    materials = {
        'wool': _finish('Breeches | olive charcoal twill',(.034,.037,.031),.82,740,.00082),
        'hide': _finish('Boot | stove black hide',(.016,.015,.014),.49,420,.00079),
        'polish': _finish('Boot | burnished toe',(.012,.011,.010),.36,490,.00033),
        'strap': _finish('Boot | worn straps',(.024,.021,.019),.48,395,.00069),
        'rubber': _finish('Boot | carbon tread',(.009,.009,.009),.7,320,.00038),
        'edge': _finish('Boot | welt',(.058,.044,.031),.54,390,.00051),
        'cord': _finish('Boot | cotton laces',(.051,.045,.038),.78,550,.00055),
        'bronze': _finish('Boot | tarnished brass',(.28,.161,.065),.39,290,.00024,.79)
    }
    return [maker(side, materials) for side in (-1,1) for maker in (_breeches, _boot)]
