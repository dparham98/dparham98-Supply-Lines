"""Guardroom, gallery and gatehouse for the Chapterhouse's open training court."""
from mathutils import Vector
from chapter_gate import face, polygon
from chapter_gallery import Elevation
from chapter_dragons import decorate_dragon_gate


def academy_point(point):
    """Fit the authored stonework to the north end, keeping the doorway at marine scale."""
    x,y,z=point
    if z<=3.08:
        height=.28+(z-.28)*.90
    elif z<=4.90:
        height=2.80+(z-3.08)*.57
    else:
        height=3.8374+(z-4.90)*.80
    return Vector((x,1.36+.53*y,height))


def fit_hall(part):
    # Transform the pivot as well as the vertices so the original hinges and signal
    # still animate about their real bearings. This runs before animations are baked.
    origin=academy_point(part.origin)
    for vertex in part.bm.verts:
        vertex.co=academy_point(vertex.co+part.origin)-origin
    part.origin=origin
    return part


def side_cladding(part):
    for s in (-1,1):
        wall=Elevation(part,(s*2.14,0,0),(0,1,0),(s,0,0))
        for center in (-.93,1.04):
            outline=[(center-.87,1.62),(center-.75,1.48),(center+.68,1.48),
                     (center+.87,1.66),(center+.87,2.49),(center+.72,2.64),
                     (center-.70,2.64),(center-.87,2.46)]
            wall.panel(outline,-.014,.070,"Graphite")
            wall.panel([(center+(x-center)*.9,2.06+(z-2.06)*.78) for x,z in outline],
                       .069,.091,"Officer_Visor_Light")
            # Outboard aluminum mullion and bright canopy catching the sun.
            wall.bar((center-.13,1.62),(center+.08,2.49),.099,.029,"Graphite",8)
            wall.panel([(center-.93,2.57),(center+.91,2.57),(center+.82,2.72),(center-.77,2.72)],
                       .015,.215,"Pale_Stone")
            for i in range(3):
                u=center-.43+.35*i
                wall.panel([(u,.95),(u+.18,.95),(u+.11,1.25),(u-.07,1.25)],.018,.049,"Recessed_Steel")
        for u in (-1.97,.055,2.14):
            half=.15 if u==.055 else .20
            wall.panel([(u-half-.065,.29),(u+half+.065,.29),(u+half+.065,.69),
                        (u+half,1.16),(u+half,2.7),(u+half*.6,2.91),
                        (u-half*.6,2.91),(u-half,2.68),(u-half,1.16),(u-half-.065,.69)],
                       -.03,.244,"Pale_Stone")
            wall.panel([(u-half-.07,.29),(u+half+.07,.29),(u+half+.07,.49),(u-half-.07,.49)],
                       -.03,.260,"Graphite")
    rear=Elevation(part,(0,2.34,0),(1,0,0),(0,1,0))
    for s in (-1,1):
        plate=[(.09,1.04),(.29,.86),(1.72,.86),(1.99,1.14),(1.99,2.52),
               (1.76,2.77),(.24,2.77),(.09,2.60)]
        rear.panel([(s*x,z) for x,z in plate],-.02,.078,"Warm_Limestone")
        for j in range(4):
            z=1.13+j*.295
            rear.panel([(s*.29,z),(s*1.70,z),(s*1.82,z+.117),(s*.36,z+.117)],
                       .077,.130,"Graphite")
            rear.panel([(s*.34,z+.084),(s*1.74,z+.084),(s*1.78,z+.111),(s*.36,z+.111)],
                       .129,.145,"Champagne")


def guardroom_gate(part):
    # Chamfered blast-door surround and a broad stepped lintel replace the ogival arch.
    for s in (-1,1):
        jamb=[(1.01,.294),(1.49,.294),(1.53,.51),(1.47,1.40),(1.41,2.75),
              (1.17,2.98),(.77,2.98),(.77,2.73),(1.01,2.48)]
        polygon(part,jamb,-2.06,.738,"Graphite",s)
        armor=[(1.077,.47),(1.405,.47),(1.445,.62),(1.36,1.55),(1.33,2.57),
               (1.13,2.82),(.839,2.82),(.839,2.758),(1.077,2.49)]
        polygon(part,armor,-2.799,.047,"Pale_Stone",s)
        polygon(part,[(1.14,.64),(1.305,.64),(1.315,.81),(1.22,1.47),(1.148,1.33)],
                -2.846,.017,"Midnight_Enamel",s)
        polygon(part,[(1.17,.85),(1.224,.85),(1.245,1.08),(1.197,1.19)],
                -2.865,.012,"Lantern_Honey",s)
    part.add_span(-1.18,1.18,-2.815,-2.06,2.77,3.025,"Graphite",bevel=.037)
    # Armored shade brow throws a strong horizontal shadow across the drill hall portal.
    outline=[(-1.64,-2.59),(-1.45,-3.065),(-1.24,-3.16),(1.24,-3.16),
             (1.45,-3.065),(1.64,-2.59),(1.42,-2.16),(-1.42,-2.16)]
    part.add_prism(outline,2.987,3.075,"Graphite")
    part.add_prism([(x*.985,-2.56+(y+2.56)*.98) for x,y in outline],3.075,3.135,"Champagne")
    part.add_prism([(x*.965,-2.56+(y+2.56)*.96) for x,y in outline],3.135,3.223,"Pale_Stone")
    # Warm laminated tympanum is framed in the low roof and carries one Sentinel blazon.
    face(part,[(-2.27,3.1),(2.27,3.1),(0,4.78)],-2.22,.033,"Graphite")
    for j in range(-10,11):
        x=j*.198
        a,b=x-.092,x+.092
        cap=lambda u:4.72-.742*abs(u)
        face(part,[(a,3.12),(b,3.12),(b,cap(b)),(a,cap(a))],-2.255,.020,
             "Smoked_Oak" if j%3==0 else "Bronze_Oak")
    for s in (-1,1):
        polygon(part,[(.63,3.48),(1.57,3.48),(1.43,3.59),(.70,3.59)],-2.279,.024,"Graphite",s)
        polygon(part,[(.71,3.518),(1.40,3.518),(1.35,3.55),(.74,3.55)],-2.305,.012,"Lantern_Honey",s)
    decorate_dragon_gate(part)


def inner_armory(part):
    # An illuminated issue counter is revealed when the oak and enamel gate leaves swing.
    face(part,[(-.78,.47),(.78,.47),(.78,2.22),(.65,2.36),(-.65,2.36),(-.78,2.22)],
         -.73,.096,"Midnight_Enamel")
    for s in (-1,1):
        plate=[(.044,.62),(.578,.62),(.706,.76),(.706,2.15),(.605,2.25),(.044,2.25)]
        polygon(part,plate,-.827,.031,"Smoked_Oak",s)
        for j in range(3):
            x=.135+j*.19
            polygon(part,[(x,.87),(x+.023,.90),(x+.023,1.92),(x,1.90)],
                    -.86,.013,"Champagne",s)
        polygon(part,[(.11,2.042),(.628,2.042),(.601,2.116),(.11,2.116)],-.86,.014,"Lantern_Honey",s)
        polygon(part,[(.085,1.34),(.185,1.34),(.185,1.76),(.126,1.77),(.085,1.70)],
                -.876,.033,"Graphite",s)


def armored_leaf(part,s):
    outline=[(.012,.302),(.91,.302),(.91,2.415),(.706,2.68),(.012,2.68)]
    polygon(part,outline,-2.601,.110,"Graphite",s)
    panel=[(.055,.396),(.738,.396),(.841,.54),(.841,2.37),(.659,2.584),(.055,2.584)]
    polygon(part,panel,-2.710,.026,"Bronze_Oak",s)
    for z,h,tint in ((.54,.25,"Satin_Silver"),(.84,.43,"Pale_Stone"),(1.37,.70,"Midnight_Enamel")):
        outline=[(.06,z+.08),(.55,z),(.775,z+.14),(.79,z+h),(.68,z+h+.067),(.06,z+h-.018)]
        polygon(part,outline,-2.739,.044,"Graphite",s)
        polygon(part,[(.42+(x-.42)*.92,z+.037+(y-z)*.83) for x,y in outline],-2.786,.018,tint,s)
    polygon(part,[(.065,2.009),(.713,2.102),(.69,2.146),(.065,2.072)],-2.807,.017,"Lantern_Honey",s)
    polygon(part,[(.062,2.159),(.65,2.245),(.693,2.35),(.586,2.489),(.063,2.49)],
            -2.742,.035,"team_color_shadow",s)
    polygon(part,panel,-2.574,.034,"Smoked_Oak",s)
    for z in (.68,1.43,2.19):
        polygon(part,[(.079,z),(.777,z+.12),(.777,z+.215),(.079,z+.077)],-2.549,.035,"Recessed_Steel",s)
    part.add_cyl((s*.919,-2.652,.335),(s*.919,-2.652,2.415),.043,seg=10,mat="Champagne")


def squad_standard(part,s):
    cx=1.83*s
    part.add_cyl((cx-.30,-2.22,2.85),(cx+.30,-2.22,2.85),.028,seg=10,mat="Champagne")
    pts=[(-.265,2.83),(.265,2.83),(.265,2.08),(0,1.88),(-.265,2.08)]
    face(part,[(cx+x,z) for x,z in pts],-2.217,.042,"team_color")
    face(part,[(cx+.13,2.825),(cx+.265,2.825),(cx+.265,2.08),(cx+.13,1.98)],
         -2.260,.009,"team_color_shadow")
    for z in (2.21,2.38):
        face(part,[(cx-.16,z+.016),(cx,z-.062),(cx+.16,z+.016),(cx+.16,z+.072),
                   (cx,z-.004),(cx-.16,z+.072)],-2.261,.014,"Champagne")
