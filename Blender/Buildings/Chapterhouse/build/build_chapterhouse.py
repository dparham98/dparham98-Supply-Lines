"""Build the Knights Academy, animate its training gates, save the source and export the game model.

    blender -b --factory-startup -P build/build_chapterhouse.py
"""
from pathlib import Path
from math import cos, sin, pi, atan2
import sys
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
PACKAGE = HERE.parent
sys.path.insert(0, str(HERE))
from animate_chapterhouse import animate
from export_chapterhouse import export_main

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
collection = bpy.data.collections.new("chapterhouse")
scene.collection.children.link(collection)


def material(name, color, metallic=0, rough=.4, glow=0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    for slot, val in (("Base Color", (*color,1)), ("Metallic",metallic), ("Roughness",rough)):
        bsdf.inputs[slot].default_value = val
    if glow:
        bsdf.inputs["Emission Color"].default_value = (*color,1)
        bsdf.inputs["Emission Strength"].default_value = glow
    return mat


IV = material("Ivory_Armor", (.80,.78,.67),.18,.34)
WH = material("Porcelain", (.90,.90,.82),.18,.31)
CON = material("Limestone", (.48,.47,.39),.06,.53)
ST = material("Recessed_Steel", (.13,.168,.18),.55,.38)
GRAPH = material("Graphite", (.045,.061,.072),.38,.42)
TEAM = material("team_color",(.025,.082,.38),.23,.38)
SHADOW = material("team_color_shadow",(.014,.034,.13),.23,.42)
BR = material("Heraldic_Brass",(.69,.38,.095),.66,.32)
GL = material("Glass",(.008,.052,.077),.46,.24)
GL2 = material("Glass_sky",(.027,.110,.139),.42,.25)
SKY = material("Daylight",(.38,.83,.88),.15,.32,.65)
AMB = material("Visor_Amber",(.96,.44,.115),.12,.28,1.25)
COURT = material("Court",(.19,.22,.225),.09,.60)
LEAF = material("Olive_canopy",(.14,.23,.10),.03,.77)
LEAF2 = material("Silver_sage",(.28,.36,.19),.04,.72)

# Each architectural assembly is a single editable multi-material mesh. Dimensions are world metres.
class Assembly:
    def __init__(self, name, origin=(0,0,0)):
        self.name, self.origin = name, Vector(origin)
        self.coords, self.polys, self.mats, self.ids = [], [], [], []

    def solid(self, rows, faces, materials):
        start = len(self.coords)
        self.coords.extend([Vector(v)-self.origin for v in rows])
        for face, mat in zip(faces, materials):
            self.polys.append(tuple(start+i for i in face))
            if mat not in self.mats: self.mats.append(mat)
            self.ids.append(self.mats.index(mat))

    def layers(self, poly, stages, sides, cap=None):
        # poly goes counterclockwise viewed from above.
        n = len(poly)
        cx = sum(v[0] for v in poly)/n
        cy = sum(v[1] for v in poly)/n
        rows = [(cx+(x-cx)*sx,cy+(y-cy)*sy,z) for z,sx,sy in stages for x,y in poly]
        faces = [tuple(reversed(range(n)))]
        mats = [sides[0]]
        for k, surface in enumerate(sides):
            for i in range(n):
                j = (i+1)%n
                faces.append((k*n+i,k*n+j,(k+1)*n+j,(k+1)*n+i))
                mats.append(surface)
        faces.append(tuple(range(len(rows)-n,len(rows))))
        self.solid(rows, faces, mats+[cap or sides[-1]])

    def plate(self, poly, z0, z1, mat):
        self.layers(poly,[(z0,1,1),(z1,1,1)],[mat])

    def rect(self, x0,x1,y0,y1,z0,z1,mat,r=0):
        self.plate(rounded(x0,x1,y0,y1,r),z0,z1,mat)

    def bar(self, a,b,width,depth,mat):
        a,b=Vector(a),Vector(b)
        t=(b-a).normalized()
        cross = Vector((0,0,1)) if abs(t.z)<.9 else Vector((0,1,0))
        u=t.cross(cross).normalized()*width/2
        v=t.cross(u).normalized()*depth/2
        rows=[p+k*u+j*v for p in [a,b] for k,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        self.solid(rows,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)], [mat]*6)

    def object(self):
        me=bpy.data.meshes.new(self.name)
        me.from_pydata(self.coords,[],self.polys)
        for m in self.mats: me.materials.append(m)
        me.polygons.foreach_set("material_index",self.ids)
        me.update()
        ob=bpy.data.objects.new(self.name,me)
        collection.objects.link(ob)
        ob.location=self.origin
        return ob


def rounded(x0,x1,y0,y1,r):
    if r<=0: return [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
    r=min(r,(x1-x0)*.49,(y1-y0)*.49)
    out=[]
    for x,y,start in [(x1-r,y0+r,-pi/2),(x1-r,y1-r,0),(x0+r,y1-r,pi/2),(x0+r,y0+r,pi)]:
        for i in range(6):
            t=start+i*pi/10
            out.append((x+r*cos(t),y+r*sin(t)))
    return out


def contour(poly, scale, cx=None, cy=None):
    cx = sum(x for x,y in poly)/len(poly) if cx is None else cx
    cy = sum(y for x,y in poly)/len(poly) if cy is None else cy
    return [(cx+(x-cx)*scale, cy+(y-cy)*scale) for x,y in poly]


def polyline(part, pts, z, width, height, mat, closed=False):
    for a,b in zip(pts, pts[1:]+([pts[0]] if closed else [])):
        part.bar((*a,z),(*b,z),width,height,mat)


base=Assembly("plinth")
outer=rounded(-2.88,2.88,-2.87,2.87,.32)
base.layers(outer, [(0,.975,.975),(.038,1,1),(.097,1,1),(.13,.992,.992)], [ST,GRAPH,IV],COURT)
# Large slabs, staggered joints cut across the parade-ground apron.
for y in (-2.62,-1.84,-1.06,-.28,.50):
    base.rect(-2.66,2.66,y-.008,y+.008,.130,.133,ST)
for i,x in enumerate((-1.66,-.55,.56,1.67)):
    for j in range(3):
        y0=-2.60+.78*j+(.39 if i%2 else 0)
        base.rect(x-.007,x+.007,y0,y0+.73,.131,.134,ST)
# Two flush, pale side bands frame the processional court.
for sign in (-1,1):
    path=[(sign*1.68,-2.66),(sign*1.68,-1.20),(sign*1.31,-.82)]
    polyline(base,path,.136,.035,.008,IV)
    base.rect(sign*1.64-.07,sign*1.64+.07,-2.66,-2.59,.136,.143,BR)
base.object()

# A true open hall: the front-center is hollow until the rear briefing wall.
hall=Assembly("Teaching_hall", (0,.98,.13))
hall.rect(-2.64,2.64,1.84,2.65,.13,2.31,CON,.19)
hall.rect(-2.48,-.946,-.38,2.42,.13,2.31,IV,.12)
hall.rect(.946,2.48,-.38,2.42,.13,2.31,IV,.12)
hall.rect(-.98,.98,-.42,1.85,.13,.151,ST)
hall.rect(-.97,.97,1.58,1.85,.15,2.17,GRAPH)
hall.rect(-.87,.87,1.56,1.58,.49,1.75,GL)
for x in (-.68,-.34,0,.34,.68):
    hall.rect(x-.02,x+.02,1.53,1.57,.62,1.67,GL2)
for x in (-.915,.915):
    for y in (.15,.76,1.37):
        hall.rect(x-.015,x+.015,y-.044,y+.044,.18,2.00,AMB)
# A tactical instruction table at the far end of the briefing room.
hall.rect(-.52,.52,.98,1.48,.155,.22,GRAPH,.14)
hall.rect(-.28,.28,1.10,1.39,.22,.74,ST,.105)
hall.rect(-.67,.67,.93,1.54,.72,.79,IV,.16)
hall.rect(-.61,.61,.965,1.50,.79,.81,GL2,.13)
for dx,dy in [(-.29,.03),(.04,.14),(.23,-.05)]:
    outline=[(dx-.11,1.19+dy),(dx-.06,1.11+dy),(dx+.10,1.12+dy),(dx+.13,1.21+dy),(dx+.04,1.27+dy)]
    hall.layers(outline,[(.814,1,1),(.875,.8,.78),(.908,.46,.42)],[GL2,SKY],SKY)
hall.rect(-1.17,1.17,-.46,.09,2.12,2.25,ST,.05)
for s in (-1,1):
    # full-height service bays around the doors; shutters recess into their pockets.
    hall.rect(s*1.50-.48,s*1.50+.48,-.44,-.37,.18,2.16,GRAPH,.045)
    for z in (.43,.71,.99,1.27,1.55,1.83):
        hall.rect(s*1.54-.40,s*1.54+.40,-.457,-.438,z,z+.028,ST)
    hall.rect(s*.992-.061,s*.992+.061,-.468,-.37,.14,2.12,IV,.035)
    hall.rect(s*.992-.012,s*.992+.012,-.472,-.466,.37,1.87,AMB)
hall.object()

# A continuous cantilevered glass gallery spans the entry. Its bowed outline
# opens towards the court rather than dividing the frontage into towers.
gallery=Assembly("Command_gallery",(0,.85,2.14))
gallery_plan=rounded(-2.62,2.63,-.75,2.69,.57)
gallery.layers(gallery_plan,[(2.105,.93,.91),(2.175,1,1),(2.249,1,1),(2.272,.964,.96)],
               [ST,WH,BR],ST)
window=contour(gallery_plan,.942)
gallery.plate(window,2.249,2.744,GL)
for i,(a,b) in enumerate(zip(window,window[1:]+[window[0]])):
    dx,dy=b[0]-a[0],b[1]-a[1]
    span=(dx*dx+dy*dy)**.5
    count=max(1,round(span/.52))
    for j in range(count):
        f=j/count
        x=a[0]+f*dx; y=a[1]+f*dy
        gallery.bar((x,y,2.258),(x+.015*dx,y+.015*dy,2.739),.033,.043,ST)
        if span>.65 and j%3==1:
            a2=(x+.032*dx,y+.032*dy,2.36)
            b2=(x+.07*dx,y+.07*dy,2.36)
            gallery.bar(a2,b2,.019,.012,SKY)
polyline(gallery,window,2.32,.033,.025,GL2,True)
gallery.rect(-.69,.69,-.714,-.625,2.37,2.67,GRAPH,.025)
for x in (-.624,.624):
    gallery.rect(x-.012,x+.012,-.719,-.711,2.422,2.621,BR)
gallery.object()

roof=Assembly("Sky_canopy",(-.15,1.0,2.72))
roof.layers(gallery_plan,[(2.712,.943,.947),(2.752,1,1),(2.806,1.018,1.018),(2.846,.99,.991)],
            [GRAPH,WH,IV],IV)
# A raised leading rim and a long central aperture of faction-colored enamel.
deck=rounded(-1.88,1.27,.27,2.34,.37)
roof.layers(deck,[(2.847,.95,.94),(2.93,1,1),(2.99,.987,.985),(3.015,.955,.949)],
            [GRAPH,IV,BR],TEAM)
for x0,x1 in [(-2.23,-1.94),(1.44,2.12)]:
    roof.rect(x0,x1,.52,2.06,2.846,2.872,GRAPH,.07)
    for j in range(8):
        y=.61+.17*j
        roof.rect(x0+.044,x1-.044,y,y+.055,2.872,2.91,IV,.016)
# blade-like canopy over the entrance with a dark shadow line at its leading edge.
visor=[(-1.48,-.53),(-1.33,-.95),(-1.09,-1.04),(1.04,-1.04),(1.29,-.96),(1.53,-.53)]
roof.layers(visor,[(2.19,.92,.92),(2.233,1,1),(2.297,1,1),(2.322,.966,.957)],[ST,IV,WH],IV)
roof.object()

# A sweep of north-facing teaching-studio windows lifts the rear roofline.
# Each section leans toward the next, from a low feathered tip to a high lantern.
lantern=Assembly("Northlight_studio",(.12,2.29,2.83))
sections=[(-2.32,2.28,.08,2.875),(-1.94,2.31,.24,2.957),(-1.16,2.36,.34,3.122),
          (-.18,2.39,.39,3.341),(.81,2.36,.43,3.565),(1.57,2.29,.44,3.685),
          (2.09,2.14,.37,3.72),(2.34,2.00,.18,3.625)]
def sweep_crosses(bands,side_mats,end_mat):
    rows=[v for row in bands for v in row]
    ring=len(bands[0])
    faces=[tuple(range(ring))]
    mats=[end_mat]
    for i in range(len(bands)-1):
        for j in range(ring):
            k=(j+1)%ring
            faces.append((i*ring+j,(i+1)*ring+j,(i+1)*ring+k,i*ring+k))
            mats.append(side_mats[j])
    faces.append(tuple(reversed(range(len(rows)-ring,len(rows)))))
    lantern.solid(rows,faces,mats+[end_mat])
glass_sections=[]
shade_sections=[]
for x,y,w,h in sections:
    g=.83*w
    glass_sections.append([(x,y-g,2.847),(x,y-g*.76,h-.052),(x,y+g*.70,h-.115),(x,y+g,2.847)])
    shade_sections.append([(x,y-w,h-.038),(x,y-w,h+.02),(x,y+w*.67,h-.04),(x,y+w*.88,h-.066),(x,y+w*.88,h-.12)])
    if h>3:
        lantern.bar((x,y-g,2.849),(x+.018,y-g*.76,h-.052),.039,.040,ST)
        lantern.bar((x,y+g,2.849),(x+.018,y+g*.70,h-.115),.038,.04,ST)
sweep_crosses(glass_sections,[GL,GRAPH,GL,ST],ST)
sweep_crosses(shade_sections,[BR,WH,IV,IV,ST],IV)
lantern.object()

# Deploying pocket doors with a high glazed strip, center-seam amber and dark kick plates.
for s,suffix in [(-1,"L"),(1,"R")]:
    x=s*.466
    d=Assembly("portal_door_"+suffix,(x,-.292,.145))
    d.rect(x-.466,x+.466,-.337,-.249,.145,2.135,GRAPH,.028)
    for z,h,m in [(.31,.27,ST),(.80,.65,TEAM),(1.30,.29,SHADOW),(1.69,.40,GL),(1.99,.117,IV)]:
        d.rect(x-.435,x+.435,-.353,-.335,z-h/2,z+h/2,m,.014)
    d.rect(s*.075-.017,s*.075+.017,-.361,-.345,.50,1.51,AMB)
    d.rect(x-.366,x+.366,-.364,-.347,1.595,1.617,SKY)
    d.object()

lamps=Assembly("Entry_lamps",(0,-.46,1.94))
for x in (-1.09,1.09):
    lamps.rect(x-.065,x+.065,-.466,-.44,1.911,1.969,SKY,.010)
lamps.object()

# Repeating folded sunshades over the briefing wings; the forward tips curl
# in towards the training yard and step down to open the visible courtyard.
def side_wing(s,front,height,name):
    w=Assembly(name,(s*2.20,.10,.13))
    def zone(inner,outer,y0,y1,r):
        return rounded(*sorted((s*inner,s*outer)),y0,y1,r)
    lower=zone(1.72,2.78,front,2.25,.29)
    w.layers(lower,[(.13,.97,.97),(.20,1,1),(.33,1,1),(.51,.96,.965)],[ST,IV,CON],ST)
    glass=contour(lower,.94)
    w.plate(glass,.50,height-.16,GL)
    # Alternating lighter glass along the inner and outer frontage.
    for x in (s*1.74,s*2.755):
        for j in range(int((2.15-front)/.50)):
            y=front+.37+.49*j
            w.bar((x,y,.51),(x,y+.09,height-.15),.045,.052,ST)
    for z in (.62,height-.20):
        polyline(w,glass,z,.032,.031,GL2,True)
    hood=zone(1.67,2.81,front-.075,2.34,.32)
    w.layers(hood,[(height-.17,.91,.98),(height-.114,1,1),(height-.026,1,1),(height,.958,.987)],
             [GRAPH,WH,IV],IV)
    # A tapered inset of team enamel emphasizes the wings' long axes.
    stripe=zone(1.80,2.69,front+.09,.62,.27)
    w.layers(stripe,[(height,.962,.984),(height+.03,1,1),(height+.058,.955,.97)],[ST,BR],TEAM)
    for j in range(4):
        yy=front+.38+j*.32
        w.bar((s*2.43,yy,height+.061),(s*2.58,yy+.07,height+.061),.026,.012,SHADOW)
    for lateral in (0,.085):
        edge=[(s*(2.52+lateral),front+.26),(s*(2.28+lateral),front+.52),(s*(2.28+lateral),front+1.10)]
        polyline(w,edge,height+.059,.027,.009,BR if lateral==0 else SHADOW)
    # Distinct sloping external structural ribs span the glass ribbon.
    for j in range(5):
        y=front+.36+j*.69
        if y>1.9: continue
        for edge in (1.71,2.78):
            x=s*edge
            w.bar((x,y,.32),(x,y+.27,height-.15),.091,.102,IV)
    w.object()

side_wing(-1,-2.22,1.18,"West_simulation_wing")
side_wing(1,-1.90,1.51,"East_tactics_wing")

# Observation classrooms extend along the rear facade, above a sheltered walkway.
rear=Assembly("Rear_learning_gallery",(0,2.45,.17))
for x in (-1.77,-.57,.63,1.83):
    rear.rect(x-.50,x+.50,2.602,2.72,.52,1.82,GRAPH,.048)
    rear.rect(x-.44,x+.44,2.708,2.736,.68,1.72,GL,.023)
    rear.rect(x-.012,x+.012,2.732,2.751,.66,1.76,ST)
    rear.rect(x-.46,x+.46,2.738,2.774,.64,.69,IV)
rear.object()

# Flush crest bed and controlled lettering at the brow of the academy gallery.
def title():
    curve=bpy.data.curves.new("Academy frieze","FONT")
    curve.body="A C A D E M Y"
    curve.align_x="CENTER";curve.align_y="CENTER"
    curve.size=.135;curve.extrude=.002
    ob=bpy.data.objects.new("Academy_fascia_lettering",curve)
    collection.objects.link(ob)
    ob.location=(0,-.721,2.524)
    ob.rotation_euler.x=pi/2
    curve.materials.append(WH)
    bpy.context.view_layer.objects.active=ob;ob.select_set(True)
    bpy.ops.object.convert(target="MESH")
    ob.select_set(False)
    return ob
title()

if "--bare" not in sys.argv:
    import academy_herald
    previous=set(scene.objects)
    academy_herald.build()
    for ob in set(scene.objects)-previous:
        if collection not in ob.users_collection:
            for c in list(ob.users_collection): c.objects.unlink(ob)
            collection.objects.link(ob)

animate(collection)
# The reusable death VFX remain editable in a separate excluded collection in the native source.
fx_path=PACKAGE/"export"/"chapterhouse_death_fx.glb"
if fx_path.is_file():
    prior=set(scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(fx_path))
    fx=bpy.data.collections.new("chapterhouse_death_fx")
    scene.collection.children.link(fx)
    for ob in set(scene.objects)-prior:
        for old in list(ob.users_collection): old.objects.unlink(ob)
        fx.objects.link(ob)
    bpy.context.view_layer.layer_collection.children[fx.name].exclude=True

bpy.ops.object.select_all(action="DESELECT")
bpy.context.view_layer.objects.active=None
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=="VIEW_3D":
            sp=area.spaces.active
            sp.region_3d.view_rotation=Vector((.57,1,-.65)).to_track_quat("-Z","Y")
            sp.region_3d.view_distance=10.4
            sp.region_3d.view_location=(0,0,1.1)
            sp.overlay.show_overlays=False
            sp.shading.color_type="MATERIAL"
bpy.context.preferences.filepaths.save_version=0
scene.frame_set(0)
bpy.ops.wm.save_as_mainfile(filepath=str(PACKAGE/"Chapterhouse.blend"),compress=True)
export_main(PACKAGE)
