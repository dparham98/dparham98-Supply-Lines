"""Rebuild the closed Art Deco Dragon Yard in Blender 4.5 LTS.

Run with --background --factory-startup --python build_dragon_yard.py.
Use -- --preview for a quick unsaved lighting test. No Godot files are written.
"""
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector as V

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(ROOT.parent / 'Foundry' / 'build')]
import building_kit as kit
from yard_fabrication import Assembly, finish, octagon
from wyvern import relief


bpy.ops.wm.read_factory_settings(use_empty=True)
import yard_studio
scene = bpy.context.scene
for group in ['dragon_yard', 'dragon_yard_death_fx', 'Photography']:
    scene.collection.children.link(bpy.data.collections.new(group))

ivory = finish('Pearl • enamel', (.79,.739,.633), .24,.33, grain=.69)
stone = finish('Pale alloy • sill', (.48,.455,.405), .49,.39)
dark = finish('Obsidian_Dark', (.026,.033,.046), .64,.34)
slate = finish('Obsidian_Roof', (.073,.086,.12), .64,.35)
metal = finish('Graphite • rolled steel', (.124,.133,.155), .72,.36)
edge = finish('Titanium • lip', (.25,.26,.28), .82,.27)
seal = finish('Gasket', (.009,.012,.019), .21,.55, grain=.3)
gold = finish('Sovereign gold', (.88,.468,.105), .89,.285, grain=.43)
champagne = finish('Pale gilding', (1,.68,.265), .89,.225, grain=.28)
bronze = finish('Smoked bronze', (.38,.163,.045), .85,.33)
blue = finish('team_color', (.015,.067,.43), .36,.255, grain=.44)
blue_lit = finish('team_color_glow', (.025,.16,.89), .24,.22,.85,0)
amber = finish('Visor_Amber', (1,.34,.028), .09,.23,5.5,0)
heat = finish('Ember glass', (1,.185,.012), .32,.26,2.4,0)
warm = finish('Smoked amber', (.32,.075,.009), .46,.3,.4,0)
LEFT, RIGHT = -.935, 1.608

# Continuous foundations, sealed hull and inset service joints.
p = Assembly()
p.box(dark, -.055,.235,.061,5.59,5.315,.122,.018,.15)
p.box(edge, -.055,.235,.123,5.56,5.29,.045,.008,.15)
p.box(slate, -.055,.235,.163,5.54,5.265,.047,.008,.15)
p.make('plinth')
p = Assembly()
p.box(dark, -.09,.119,1.122,5.33,5.39,2.156,.045,.16)
p.box(slate, -.97,-1.73,1.759,3.63,1.71,3.41,.026,.09)
p.box(slate, 1.58,-1.76,1.15,1.99,1.87,2.21,.022,.09)
p.box(dark, -.255,.531,2.633,4.92,4.49,1.05,.025,.25)
p.make('assembly_hall')

# Each door fits behind an independent chamfered jamb and has a clear threshold.
def portal(name, x, y, width, height):
    p = Assembly()
    a = width/2
    c = width*.079

    def opening(inset):
        b = a+inset
        h = height+inset
        k = c+inset*.55
        return [(x-b,.009),(x-b,h-k),(x-b+k,h),(x+b-k,h),(x+b,h-k),(x+b,.009)]

    def surround(mat, outer, inner, depth, r):
        p.face(mat, opening(outer)+opening(inner)[::-1], y-depth, y+.044, r)

    p.face(seal, opening(.028), y+.005,y+.14)
    surround(ivory,.186,.112,.118,.009)
    surround(gold,.117,.085,.132,.006)
    surround(metal,.088,.015,.082,.006)
    surround(edge,.021,.0,.094,.003)
    n = 7 if width > 2 else 6
    pitch = (height-.025)/n
    for j in range(n):
        z = j*pitch+.02
        top = z+pitch-.008
        outline = [(x-a+.005,z),(x+a-.005,z)]
        if j == n-1:
            outline.extend([(x+a-.005,top-c),(x+a-c-.005,top),
                            (x-a+c+.005,top),(x-a+.005,top-c)])
        else:
            outline.extend([(x+a-.005,top),(x-a+.005,top)])
        p.face(metal if j%3 else slate,outline,y-.025,y+.012,.004)
        p.box(edge,x,y-.026,z+.009,width-.02,.009,.012,.0015)
        for s in (-1,1):
            u = x+s*(a-.045)
            p.stud(dark,u,y-.028,z+.046,.009,.006)
            if j < n-1:
                p.stud(dark,u,y-.028,top-.032,.009,.006)
    # Flush end plates with recessed witness marks on the lower blades.
    for side in (-1,1):
        for j in range(n-1):
            z = (j+.5)*pitch
            u = x+side*(a-.094)
            p.box(dark,u,y-.027,z,.009,.005,pitch-.018,.001)
            p.box(edge,u-side*.011,y-.027,z,.005,.005,pitch-.025,.001)
            p.stud(edge,u+side*.049,y-.029,z+pitch*.31,.008,.006)
    for j in (-1,0,1):

        # Keep the badges within their moving shutter slats.
        z = (int(n/2)+j+.54)*pitch
        w = width*.078
        p.face(gold,[(x-w,z+.04),(x-.59*w,z+.04),(x,z-.01),
                     (x+.59*w,z+.04),(x+w,z+.04),(x,z-.057)], y-.043,y-.022,.003)
    for s in (-1,1):
        u = x+s*(a+.052)
        for j in range(4):
            z = height*(.155+.20*j)
            p.box(seal,u,y-.086,z,.047,.017,.171,.005)
            for k in (-1,0,1):
                p.box(amber,u,y-.097,z+.046*k,.018,.009,.039,.003)
    p.box(dark,x,y-.035,.022,width,.067,.035)
    p.make(name,(x,y,0))


portal('dragon_shutter',LEFT,-2.625,2.86,2.353)
portal('cargo_shutter',RIGHT,-2.779,1.48,1.64)

# Fluted supports have projecting feet, pitched shoulders and inset bands of enamel.
def pillar(name, x, y, w, h):
    p = Assembly()
    p.tier(ivory,x,y,[(0,w+.074,.62,.062),(.31,w+.074,.62,.062),
                      (.48,w,.546,.058),(h-.82,w,.546,.058),
                      (h-.53,w-.06,.425,.047),(h-.045,w-.06,.425,.047),
                      (h,w-.115,.365,.036)],.008)
    for s in (-1,1):
        for z in (.655,1.17,h-.943,h-.981):
            u = x+s*.301*w
            p.stud(bronze,u,y-.274,z,.008,.004)
    p.box(stone,x,y,.071,w+.092,.636,.14,.009,.07)
    p.box(bronze,x,y,.146,w+.091,.635,.016,.003,.07)
    profile = [(0,-.315),(.31,-.315),(.48,-.278),(h-.82,-.278),
               (h-.53,-.217),(h-.045,-.217),(h+.012,-.179)]
    for m, u, width, depth in [(dark,0,w*.55,.005),(blue,0,w*.46,.011),
                               (gold,-w*.208,w*.075,.026),(gold,w*.208,w*.075,.026),
                               (gold,0,w*.09,.038),(amber,-w*.102,w*.026,.024),
                               (amber,w*.102,w*.026,.024)]:
        p.loft(m, [[(a,b,z) for a,b in octagon(x+u,y+v-depth,width,.057,0)]
                   for z,v in profile], min(.003,width*.21))
    for z in (.312,.825,1.41,2.01,2.618,3.16):
        if z >= h-.07:
            continue
        dep = .548 if z < h-.82 else .425
        wid = w if z < h-.82 else w-.06
        if h-.82 < z < h-.53:
            continue
        p.box(stone,x,y,z,wid+.002,dep+.002,.006,.001,.058 if dep>.5 else .047)
    p.make(name,(x,y,0))


pillar('west_pylon',-2.695,-2.54,.465,3.591)
pillar('central_pylon',.705,-2.602,.398,3.591)
pillar('east_pylon',2.541,-2.602,.424,2.369)

# Recessed dark face, sun rays and stepped stone coping of the main frieze.
p = Assembly()
p.box(ivory,LEFT,-2.57,2.991,3.394,.19,1.08,.016)
p.box(dark,LEFT,-2.662,2.993,3.128,.041,.946,.005)
for s in (-1,1):
    p.box(gold,LEFT,-2.691,2.99+s*.458,3.14,.036,.026,.003)
    p.box(gold,LEFT+s*1.556,-2.689,2.992,.022,.028,.928,.002)
for x,z in [(-2.474,2.735),(-2.474,2.936),(-2.474,3.166),(-2.461,3.43),
            (-2.167,3.43),(-1.864,3.43),(-1.516,3.43),
            (.61,2.697),(.61,2.941),(.61,3.162),(.61,3.431),(.15,3.431)]:
    dx = .017 if z>3.42 else 0
    dz = 0 if dx else .012
    p.face(gold,[(-1.995,2.553),(x-dx,z-dz),(x+dx,z+dz)],-2.689,-2.679,.0007)
p.box(ivory,LEFT,-2.168,3.502,3.572,1.084,.085,.009,.097)
p.box(champagne,LEFT,-2.164,3.545,3.564,1.054,.021,.004,.095)
p.box(slate,LEFT,-2.123,3.572,3.485,1.067,.046,.006,.095)
for mat,w,drop,y in [(gold,.45,.355,-2.729),(blue,.391,.31,-2.74),(gold,.281,.22,-2.751)]:
    p.face(mat,[(LEFT-w,3.583),(LEFT+w,3.583),(LEFT,3.583-drop)],y,-2.68,.004)
p.make('frieze', (LEFT,-2.53,2.46))
relief(gold,champagne,bronze,seal,amber)

p = Assembly()
p.box(ivory,RIGHT,-2.77,2.033,1.756,.19,.447,.011)
p.box(gold,RIGHT,-2.78,2.271,1.732,.204,.035,.004)
p.box(slate,RIGHT,-2.766,2.312,1.748,.194,.051,.005)
for j in range(2):
    z = 2.231-j*.147
    for m,offset,y in [(blue,0,-2.877),(gold,.057,-2.884)]:
        p.face(m,[(RIGHT-.385,z+offset),(RIGHT,z-.19+offset),(RIGHT+.385,z+offset),
                  (RIGHT+.241,z+offset),(RIGHT,z-.119+offset),(RIGHT-.241,z+offset)],y,-2.862,.003)
p.make('cargo_header',(RIGHT,-2.77,1.824))

# Wraparound streamlines above a lower ring of recessed industrial radiator bays.
p = Assembly()
p.tier(slate,-.082,.12,[(2.137,5.442,5.41,.182),(2.287,5.44,5.41,.182),
                         (2.34,5.314,5.35,.19)],.012)
p.box(gold,-.082,.12,2.255,5.45,5.43,.023,.004,.187)
p.box(dark,-.245,.49,2.573,5.067,4.769,.593,.022,.267)
for j in range(3):
    p.box(gold,-.245,.49,2.554+j*.143,5.135,4.82,.045,.007,.284)
p.tier(slate,-.245,.49,[(2.884,5.133,4.82,.284),(3.113,5.133,4.82,.284),
                         (3.275,4.832,4.519,.209)],.014)
p.box(edge,-.245,.49,3.27,4.815,4.502,.04,.004,.209)
p.box(dark,-.245,.49,3.301,4.79,4.48,.031,.005,.209)
for s in (-1,1):
    # Broad enamel shoulder strips visible even from overhead.
    x = -.245+s*2.123
    for i in range(6):
        y = -1.325+i*.715
        p.box(slate,x,y,3.324,.482,.703,.043,.005,.034)
        p.box(blue,x,y,3.348,.317,.697,.011,.002,.019)
        for side in (-1,1):
            p.box(gold,x+.177*side,y,3.348,.016,.699,.016,.003)
        for k in (-1,1):
            p.box(edge,x+s*.21,y+k*.292,3.347,.023,.046,.012,.002)
for i in range(5):
    p.box(slate,1.673,-2.365+i*.951,2.331,1.836,.94,.046,.006,.046)
# Seams at the roof panel junctions, clear of the gold belt courses.
for s in (-1,1):
    x = -.245+s*2.566
    for j in range(6):
        y = -1.305+j*.712
        p.box(dark,x,y,3.004,.009,.009,.214,.0015)
        p.box(metal,x+s*.003,y+.065,2.936,.012,.083,.024,.002)
        p.box(seal,x-s*.031,y,2.44,.009,.009,.184,.0015)
p.make('cornice',(-.22,0,2.131))

# Side heat sinks: thin horizontal blades behind a series of structural fins.
for s,side in [(1,'starboard'),(-1,'port')]:
    p = Assembly()
    x = 2.566 if s>0 else -2.744
    def wall(mat, a,b,y,z,w,h,r=.005):
        p.box(mat,x+s*(a+b)/2,y,z,b-a,w,h,r)

    for i,y in enumerate([-1.147,.353,1.853]):
        outline = octagon(y,1.186,1.414,1.884,.177)
        for m,a,b in [(metal,-.013,.054),(bronze,.055,.071)]:
            p.side(m,outline,x+s*a,x+s*b,.006)
        p.side(seal,octagon(y,1.188,1.344,1.801,.157),x+s*.069,x+s*.087,.005)
        if i>0 or s<0:
            wall(warm,.088,.099,y,1.318,1.057,1.156)
            for k in range(16):
                z = .811+k*.072
                wall(dark,.108,.135,y,z,1.104,.055)
            for k in range(5):
                wall(metal,.093,.14,y,.427+k*.074,1.142,.031)
            for j in range(7):
                u = y+(j-3)*.166
                blade = [(.105,.72),(.158,.791),(.159,1.891),(.118,2.047),(.085,2.047),(.085,.72)]
                p.face(slate,[(x+s*a,b) for a,b in blade],u-.028,u+.028,.004)
                wall(gold,.156,.165,u,1.34,.028,1.094,.0015)
        else:
            p.side(slate,octagon(y,1.19,1.294,1.745,.128),x+.087,x+.112,.004)
            for j in range(2):
                wall(gold,.112,.126,y,1.609+j*.122,1.308,.048)
            # Scale reference and access controls for the personnel hatch.
            u = y-.128
            wall(metal,.102,.144,u,.516,.557,1.022)
            wall(seal,.144,.152,u,.491,.464,.982)
            wall(slate,.15,.161,u,.479,.426,.949)
            wall(gold,.161,.174,u,.894,.422,.021)
            wall(amber,.161,.173,u,.984,.183,.027)
            wall(edge,.164,.183,u-.121,.501,.117,.021)
            wall(metal,.117,.158,u+.344,.61,.093,.197)
            wall(amber,.158,.165,u+.344,.652,.057,.038)
        for k in (-1,1):
            u = y+.697*k
            p.side(ivory,[(u-.062,.097),(u+.062,.097),(u+.062,2.154),(u-.062,2.154)],
                   x-s*.04,x+s*.184,.011)
    p.make('radiators_'+side,(x,0,0))
    p = Assembly()
    for y in ([-1.147,.354,1.854] if s<0 else [.354,1.854]):

        for j in range(6):
            p.box(heat,x+s*.102,y+(j-2.5)*.166,.84+(1.352-.84)*.14,.015,.099,1.026*.14,.003)
    p.make('thermal_core_'+side,(x,.35,.84))

p = Assembly()
for j in range(4):
    x = -1.97+1.275*j
    p.face(slate,octagon(x,1.132,1.25,1.968,.103),2.795,2.864,.009)
    p.face(metal,octagon(x,1.185,1.148,1.667,.101),2.861,2.89,.006)
    p.box(seal,x,2.902,1.4,.981,.031,.927)
    for i in range(10):
        p.box(slate,x,2.931,1.007+i*.087,.974,.061,.055)
    for k in (-1,1):
        p.box(ivory,x+k*.537,2.917,1.201,.097,.109,1.649,.009)
        p.box(gold,x+k*.537,2.977,1.201,.027,.009,1.43,.002)
    p.box(blue,x,2.91,.63,.971,.063,.287,.007)
    p.box(gold,x,2.948,.627,.972,.019,.038,.004)
    p.box(amber,x,2.931,1.937,.523,.021,.026,.004)
p.make('aft_cooling', (0,2.785,0))

# Raised roof. Twin banks of motorised vanes pivot along X over amber furnace slots.
CX = -.556
p = Assembly()
p.tier(slate,CX,.21,[(3.291,3.354,4.94,.125),(3.537,3.21,4.795,.098),
                     (3.594,3.12,4.7,.08)],.009)
p.box(slate,.909,-1.972,3.313,.461,.55,.475,.024,.097)
p.box(gold,CX,.21,3.543,3.222,4.799,.03,.005,.098)
for s in (-1,1):
    x = CX+s*.943
    p.box(seal,x,.393,3.597,1.177,3.893,.039,.006,.097)
    p.box(bronze,x,.393,3.619,1.098,3.866,.021,.004,.061)
    for k in (-1,1):
        p.box(gold,x+k*.565,.393,3.706,.038,3.804,.185,.006)
    for j in range(15):
        y = -1.404+.230*j
        p.box(heat,x,y,3.638,1.04,.22,.023,.004)
        p.box(bronze,x,y,3.651,1.042,.027,.011,.002)
    # Swept open exhaust cowls with recessed dark throats and an illuminated inner rim.
    flue = [(3.524,.712,.758,.097),(3.652,.697,.739,.096),
            (3.951,.585,.518,.072),(4.00,.585,.518,.072)]
    def cowl(m, levels, r):
        p.loft(m,[[(a,b,z) for a,b in octagon(x,2.343+.44*(z-3.52),w,d,c)]
                  for z,w,d,c in levels],r)
    cowl(slate,flue,.008)
    cowl(gold,[(3.667,.705,.745,.091),(3.701,.692,.722,.09)],.004)
    p.box(bronze,x,2.554,3.997,.61,.558,.04,.006,.076)
    p.box(seal,x,2.554,4.017,.533,.478,.018,.003,.06)
    for j in range(6):
        p.box(metal,x,2.374+j*.072,4.031,.498,.033,.024,.003)
    for k in (-1,1):
        p.box(gold,x+k*.285,2.552,4.019,.034,.409,.038,.004)
p.make('heat_exchangers',(CX,.21,3.299))
for j in range(15):
    p = Assembly()
    y = -1.404+.230*j
    for s in (-1,1):
        x = CX+s*.943
        p.face(slate,[(x-.548,3.702),(x+.548,3.702),(x+.548,3.728),
                      (x+.47,3.782),(x-.47,3.782),(x-.548,3.728)],y-.105,y+.104,.006)
        p.box(metal,x,y-.088,3.778,.908,.037,.021,.003)
        p.box(bronze,x,y,3.738,1.147,.043,.043,.008)
        if j%5==0:
            p.box(gold,x,y-.093,3.778,.913,.024,.028,.004)
    p.make('louver_%02d'%j,(CX,y,3.738))

# Gold spine, enamel saddle and three illuminated identifiers visible in RTS view.
p = Assembly()
SADDLE = CX
p.tier(dark,SADDLE,.055,[(3.523,.958,5.366,.089),(3.637,.895,5.361,.067),
                         (3.845,.845,4.616,.074)],.009)
for s in (-1,1):
    p.box(gold,SADDLE+s*.401,.034,3.854,.074,4.536,.057,.007,.018)
    p.box(champagne,SADDLE+s*.32,.034,3.858,.014,4.491,.044,.002)
for j in range(7):
    y = -1.905+j*.637
    p.box(blue,SADDLE,y,3.851,.696,.627,.04,.004,.028)
    if j in (0,1,2,5):
        for mat,z,w in [(gold,3.875,.29),(blue_lit,3.883,.22)]:
            p.deck(mat,[(SADDLE-w,y+.12),(SADDLE,y-.112),(SADDLE+w,y+.12),
                        (SADDLE+w*.61,y+.12),(SADDLE,y-.011),(SADDLE-w*.61,y+.12)],
                   z-.007,z+.004,.002)
# Continue the enamel over the sloped prow of the spine.
for mat, width, dz in [(gold,.693,.009),(blue,.604,.018)]:
    p.side(mat,[(-2.621,3.628+dz),(-2.25,3.836+dz),
                (-2.25,3.85+dz),(-2.621,3.642+dz)],
           SADDLE-width/2,SADDLE+width/2,.003)
p.make('dorsal_spine',(SADDLE,0,3.528))

# Sealed transport cases against the annex wall, entirely outside the two exit lanes.
p = Assembly()
for i,(y,z) in enumerate([(-.541,.0),(.158,0),(.158,.403),(1.814,0),(2.507,0)]):
    x = 2.816
    coat = ivory if i in (0,2,4) else slate
    p.box(dark,x,y,z+.202,.317,.629,.402,.006,.04)
    p.box(coat,x,y-.318,z+.20,.266,.019,.314,.006)
    p.box(gold,x,y-.33,z+.228,.161,.009,.021,.002)
    p.box(coat,x,y,z+.21,.328,.597,.337,.006,.048)
    for k in (-1,1):
        p.box(metal,x,y+.211*k,z+.201,.345,.062,.397,.006)
        p.box(gold,x+.172,y+.211*k,z+.292,.008,.048,.071,.002)
    p.side(bronze,octagon(y,z+.204,.189,.143,.039),x+.162,x+.173,.003)
    p.side(blue,octagon(y,z+.204,.161,.112,.031),x+.17,x+.178,.002)
    p.box(amber,x+.181,y,z+.209,.005,.079,.012,.001)
p.make('freight_cases',(2.816,.4,0))

# The original detached effects collection keeps its timing and object names.
random.seed(61)
kit.MATS.update({m.name:m for m in [slate,ivory,blue,gold,metal]})
kit.material("dyd_spark",(1,.73,.22),0,.5,(1,.6,.12),8)
kit.material("dyd_fire",(1,.28,.034),0,.46,(1,.28,.034),4)
kit.material("dyd_smoke",(.117,.128,.14),0,.95)
PXC = -.56
Part, finish, mk_ico, T = kit.Part, kit.finish, kit.mk_ico, kit.T
D = bpy.data.collections['dragon_yard_death_fx']
P = Part()
P.add(mk_ico((PXC, 1.0, 1.4), 1.1, (1, 1, 0.8), None, 2), "dyd_spark")
finish(D, P, "Flash_DragonYard", T((PXC, 1.0, 1.4)), None)
for i in range(7):
    c = (random.uniform(-2.5, 2.5), random.uniform(-2.0, 2.5), 0.8)
    P = Part()
    P.add(mk_ico(c, 0.5, (1, 1, 1.3), None, 2), "dyd_fire")
    finish(D, P, "fx_fire_%d" % i, T(c), None)
for i in range(10):
    c = (random.uniform(-2.4, 2.4), random.uniform(-2.0, 2.5), 1.6)
    P = Part()
    P.add(mk_ico(c, 0.6, (1, 1, 0.9), None, 2), "dyd_smoke")
    finish(D, P, "fx_smoke_%d" % i, T(c), None)
for i in range(16):
    c = (random.uniform(-1.5, 1.5), random.uniform(-0.5, 2.0), 1.8)
    P = Part()
    P.box(random.choice([slate.name, ivory.name, blue.name, gold.name, metal.name]), c,
          (random.uniform(0.2, 0.5), random.uniform(0.08, 0.25), random.uniform(0.05, 0.14)), None, 0.01)
    finish(D, P, "fx_debris_%d" % i, T(c), None)


bpy.context.view_layer.layer_collection.children[D.name].exclude = True
yard_studio.setup()
bpy.context.view_layer.update()
if '--preview' in sys.argv:
    yard_studio.render('draft', 'Facade', 1230, 12)
    yard_studio.render('draft_detail', 'Gilt detail', 960, 8)
    yard_studio.render('draft_rts', 'RTS • 50 degrees', 730, 8)
    yard_studio.render('draft_rear', 'Rear', 820, 8)
else:
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'DragonYard.blend'), compress=True)
