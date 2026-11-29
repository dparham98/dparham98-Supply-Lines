"""Dragon standard and ceremonial arms for the Arthurian academy, in world metres."""
from math import cos, pi, sin

import bpy
import bmesh
from mathutils import Vector


GOLD = "Heraldic_Brass"
LIGHT = "Ivory_Armor"
DARK = "Graphite"
METAL = "Recessed_Steel"
BLUE = "team_color"
NAVY = "team_color_shadow"


class Metalwork:
    def __init__(self, name, origin=(0, 0, 0)):
        self.name = name
        self.origin = Vector(origin)
        self.v, self.f, self.material = [], [], []

    def solid(self, points, faces, material):
        base = len(self.v)
        self.v.extend(tuple(self.origin + Vector(p)) for p in points)
        self.f.extend(tuple(base + i for i in face) for face in faces)
        self.material.extend([material] * len(faces) if isinstance(material, str) else material)

    def panel(self, points, thickness, material):
        points = [Vector(p) for p in points]
        n = len(points)
        faces = [tuple(range(n)), tuple(reversed(range(n, n * 2)))]
        faces.extend((i, (i+1)%n, n+(i+1)%n, n+i) for i in range(n))
        self.solid(points + [p - Vector(thickness) for p in points], faces, material)

    def spine(self, path, material, count=8):
        """Closed tapered metal casting, with a ring perpendicular to its centreline."""
        points = []
        for i, (x, y, z, width, height) in enumerate(path):
            prev = Vector(path[max(0, i-1)][:3])
            nxt = Vector(path[min(len(path)-1, i+1)][:3])
            t = (nxt-prev).normalized()
            # Choose a constant guide for this whole casting to avoid twisted sections.
            guide = Vector((0, 1, 0)) if abs(path[0][2]-path[-1][2]) > abs(path[0][1]-path[-1][1]) + abs(path[0][0]-path[-1][0]) else Vector((0, 0, 1))
            u = t.cross(guide)
            if u.length < .0001: u = t.cross(Vector((1,0,0)))
            u.normalize()
            v = u.cross(t).normalized()
            p = Vector((x,y,z))
            for k in range(count):
                a = 2*pi*k/count
                points.append(p + u*(cos(a)*width) + v*(sin(a)*height))
        n = len(path)
        faces = [tuple(range(count)), tuple(range((n-1)*count, n*count))]
        for j in range(n-1):
            for k in range(count):
                a=j*count+k
                b=j*count+(k+1)%count
                faces.append((a,b,b+count,a+count))
        self.solid(points,faces,material)

    def create(self):
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.v, [], self.f)
        materials = list(dict.fromkeys(self.material))
        for key in materials:
            mesh.materials.append(bpy.data.materials[key])
        for face, key in zip(mesh.polygons, self.material):
            face.material_index = materials.index(key)
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.collection.objects.link(obj)
        return obj


def deck(p, x, y, sx, sy, z, thickness, mat):
    c = min(.075, sx*.20, sy*.20)
    pts = [(-sx+c,-sy),(sx-c,-sy),(sx,-sy+c),(sx,sy-c),(sx-c,sy),
           (-sx+c,sy),(-sx,sy-c),(-sx,-sy+c)]
    p.panel([(x+a,y+b,z) for a,b in pts],(0,0,thickness),mat)


def dragon():
    p = Metalwork("Roof_Dragon_in_Flight",(-.34,1.26,3.015))
    deck(p,0,.04,.31,.37,.045,.045,DARK)
    deck(p,0,.04,.286,.343,.060,.015,GOLD)
    # The two swept supports form the dragon's legs and hold the body clear of its plinth.
    for s in (-1,1):
        p.spine([(s*.104,.12,.325,.067,.070),(s*.182,.230,.230,.055,.061),
                 (s*.150,.174,.155,.031,.042),(s*.168,.256,.066,.033,.030),
                 (s*.169,.146,.067,.044,.025)],GOLD)
    p.spine([(0,.260,.305,.047,.058),(0,.172,.360,.108,.092),(0,.044,.398,.150,.126),
             (0,-.114,.425,.170,.139),(.025,-.217,.493,.120,.112),
             (.071,-.319,.599,.092,.090),(.144,-.393,.682,.077,.081),
             (.242,-.440,.729,.075,.075)],GOLD,10)
    p.spine([(0,.185,.338,.085,.067),(-.042,.316,.329,.064,.051),
             (-.149,.438,.359,.041,.034),(-.202,.551,.392,.028,.024),
             (-.166,.642,.434,.016,.015),(-.069,.702,.478,.003,.003)],GOLD)
    # Broad folded wings have four radiating digits and three scalloped bays per side.
    for s in (-1,1):
        def mirror(a): return (s*a[0],a[1],a[2])
        shoulder=(.108,-.136,.455)
        elbow=(.350,.004,.573)
        wrist=(.496,-.186,.750)
        fingers=[(1.091,.160,.881),(.886,.387,.629),(.641,.465,.476),(.354,.446,.363),(.154,.215,.328)]
        for j,(outer,inner) in enumerate(zip(fingers,fingers[1:])):
            mid = Vector(outer).lerp(Vector(inner),.50).lerp(Vector(wrist),.19)
            ridge = Vector(wrist).lerp(mid,.49)
            ridge.z+=.041
            w, a, b, m, r=map(mirror,(wrist,outer,inner,mid,ridge))
            for tri,mat in [((w,a,r),GOLD),((a,m,r),GOLD),((m,b,r),GOLD),((b,w,r),GOLD)]:
                p.panel(tri,(0,0,.010),mat)
            # Enamel on a large facet, bordered by raised metal fingers.
            if j in (1,2):
                interior=[Vector(v) for v in (b,w,r)]
                center=sum(interior,Vector())/3
                p.panel([v.lerp(center,.22)+Vector((0,0,.009)) for v in interior],
                        (0,0,.005),NAVY)
        p.panel([mirror(a) for a in (shoulder,elbow,wrist,fingers[-1])],(0,0,.025),GOLD)
        chain=[(*mirror(shoulder),.070,.060),(*mirror(elbow),.060,.051),
               (*mirror(wrist),.049,.047),(*mirror(fingers[0]),.004,.004)]
        p.spine(chain,GOLD)
        for tip in fingers[1:]:
            p.spine([(*mirror(wrist),.024,.025),(*mirror(tip),.004,.004)],GOLD,6)
        # Compact forward talons beneath the wing root.
        p.spine([(s*.112,-.13,.411,.045,.046),(s*.175,-.156,.326,.033,.034),
                 (s*.225,-.250,.319,.022,.023),(s*.213,-.279,.347,.003,.003)],GOLD)
    # The head breaks the body outline at a three-quarter angle even from the map camera.
    def head(a,b,h):
        return (.241+.897*a+.443*b,-.440-.443*a+.897*b,.736+h)
    def cast_head(rows,mat):
        p.spine([(*head(a,b,h),w,d) for a,b,h,w,d in rows],mat)
    cast_head([(-.043,0,-.010,.070,.063),(.035,0,.015,.111,.087),
               (.115,0,.017,.106,.064),(.184,0,-.001,.066,.041),
               (.277,0,-.008,.065,.036),(.337,0,.002,.052,.032)],GOLD)
    cast_head([(.056,0,-.045,.081,.040),(.108,0,-.090,.068,.027),
               (.216,0,-.108,.047,.021),(.305,0,-.100,.026,.014)],GOLD)
    for s in (-1,1):
        cast_head([(.009,s*.070,.048,.047,.045),(-.064,s*.111,.087,.039,.030),
                   (-.170,s*.152,.127,.020,.015),(-.219,s*.165,.165,.003,.003)],GOLD)
        cast_head([(.030,s*.083,-.014,.045,.034),(-.021,s*.142,-.035,.034,.024),
                   (-.095,s*.169,-.067,.004,.004)],GOLD)
        cast_head([(.059,s*.101,.041,.016,.019),(.111,s*.100,.025,.016,.012),
                   (.144,s*.086,.022,.009,.007)],DARK)
        cast_head([(.115,s*.063,-.033,.012,.012),(.124,s*.059,-.071,.003,.003)],LIGHT)
    for x,y,z in ((.000,.091,.510),(.000,.012,.539),(.012,-.070,.565),(.025,-.154,.586),
                  (.034,-.223,.617),(.071,-.304,.680),(.127,-.370,.747)):
        p.spine([(x,y,z,.021,.028),(x-.008,y+.042,z+.068,.002,.002)],GOLD,5)
    return p.create()


def sword(p, x,y,z, angle, h):
    def at(a,b,c): return (x+cos(angle)*a-sin(angle)*b, y+sin(angle)*a+cos(angle)*b,z+c*h)
    p.spine([(*at(0,0,.008),.037,.040),(*at(0,0,.185),.030,.033)],DARK)
    for height in (.023,.162):
        p.spine([(*at(0,0,height),.040,.039),(*at(0,0,height+.024),.037,.039)],GOLD)
    guard=[(-.183,.193),(-.158,.232),(-.040,.220),(0,.237),(.040,.220),
           (.158,.232),(.183,.193),(.040,.174),(-.040,.174)]
    p.panel([at(a,-.026,c) for a,c in guard],(-sin(angle)*-.052,cos(angle)*-.052,0),GOLD)
    rows=[(.220,.047),(.275,.067),(.336,.058),(.865,.036),(.989,.006)]
    verts=[at(a,b,c) for c,w in rows for a,b in ((-w,0),(0,-.022),(w,0),(0,.022))]
    verts.append(at(0,0,1.004))
    faces=[(0,1,2,3)]
    mats=[METAL]
    for n in range(len(rows)-1):
        for j,mat in enumerate((LIGHT,DARK,LIGHT,METAL)):
            i=n*4+j; k=n*4+(j+1)%4
            faces.append((i,k,k+4,i+4)); mats.append(mat)
    for j,mat in enumerate((LIGHT,METAL,LIGHT,METAL)):
        faces.append((16+j,16+(j+1)%4,20)); mats.append(mat)
    p.solid(verts,faces,mats)


def shield(p,x,y,z,angle):
    def at(a,b,c):
        depth = b + .31*c
        return Vector((x+cos(angle)*a-sin(angle)*depth,y+sin(angle)*a+cos(angle)*depth,z+c))
    border=[(-.214,.561),(-.161,.644),(.138,.644),(.215,.586),(.184,.269),
            (.094,.139),(0,.058),(-.118,.155),(-.190,.274)]
    thickness=at(0,-.042,0)-at(0,0,0)
    p.panel([at(a,0,c) for a,c in border],thickness,GOLD)
    field=[(a*.867,.365+(c-.365)*.875) for a,c in border]
    ridge=at(0,-.084,.361)
    for i,(a,c) in enumerate(field):
        b,d=field[(i+1)%len(field)]
        p.panel([ridge,at(a,-.015,c),at(b,-.015,d)],thickness*.18,BLUE if i<5 else NAVY)
    # Open chevron laid onto the two shield planes for a bold upward insignia.
    for s in (-1,1):
        p.panel([at(0,-.083,.434),at(s*.141,-.037,.359),
                 at(s*.134,-.039,.394),at(0,-.087,.49)],thickness*.13,LIGHT)
    p.spine([(*at(0,.037,.040),.045,.045),(*at(0,.037,.406),.032,.032)],METAL)


def court():
    p=Metalwork("Court_Formation_Marks_and_Honors")
    for side in (-1,1):
        x=side*1.287
        deck(p,x,-1.56,.205,.66,.219,.089,DARK)
        deck(p,x,-1.56,.188,.63,.237,.018,GOLD)
        deck(p,x,-1.56,.172,.609,.264,.027,METAL)
    for i,(cy,height) in enumerate(((-1.92,.91),(-1.49,1.03),(-1.04,1.13))):
        sword(p,1.286,cy-.08,.265,-.48,height)
    for cy in (-2.04,-1.33):
        shield(p,-1.275,cy,.265,-.20)
    # Inlaid split rank lines frame the clear central route to the doors.
    for s in (-1,1):
        for y in (-2.20,-1.69,-1.18):
            x=s*.64
            poly=[(-.185,-.085),(.185,-.085),(.185,.085),(.115,.085),(.115,-.015),
                  (-.115,-.015),(-.115,.085),(-.185,.085)]
            p.panel([(x+a,y+b,.137) for a,b in poly],(0,0,.006),LIGHT)
    return p.create()


def build():
    return dragon(),court()
