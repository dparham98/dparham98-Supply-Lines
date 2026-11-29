"""Processional gate, training vestibule and heraldry of the Arthurian Chapterhouse."""
from math import acos, cos, pi, sin, sqrt
from mathutils import Vector

RIGHT=Vector((1,0,0))
UP=Vector((0,0,1))
FRONT=Vector((0,-1,0))

PALETTE = {
    "Midnight_Enamel": ((.022,.047,.094),.46,.30,None,0),
    "Azure_Enamel": ((.038,.122,.315),.40,.33,None,0),
    "Opal_Glass": ((.27,.60,.62),.32,.20,(.16,.61,.61),.31),
    "Champagne": ((.71,.48,.217),.78,.29,None,0),
    "Warm_Limestone": ((.63,.545,.407),.12,.56,None,0),
    "Pale_Stone": ((.82,.792,.68),.18,.48,None,0),
    "Lantern_Honey": ((.98,.55,.18),.13,.26,(1.0,.49,.135),1.20),
    "Graphite": ((.048,.063,.081),.64,.39,None,0),
    "Smoked_Oak": ((.184,.076,.031),.05,.49,None,0),
    "Bronze_Oak": ((.33,.16,.056),.09,.44,None,0),
}

def face(p,points,y,depth,mat):
    p.add_extruded_poly_frame(points,Vector((0,y,0)),RIGHT,UP,FRONT,0,depth,mat)

def polygon(p,points,y,depth,mat,s):
    face(p,[(s*x,z) for x,z in points],y,depth,mat)

def archpoint(width,spring,rise,t):
    center=.72*width
    radius=width+center
    angle=t*acos(center/radius)
    return (radius*cos(angle)-center, spring+rise*sin(angle)/sqrt(1-(center/radius)**2))

def wall_shell(p):
    # Actual open, walk-in vestibule. All jambs and the rear hall remain coupled to Build/Die.
    for s in (-1,1):
        p.add_span(s*1.03,s*2.14,-2.08,2.34,.28,3.08,"Pale_Stone",bevel=.024)
        p.add_span(s*1.10,s*2.22,-2.14,2.40,.26,.68,"Graphite",bevel=.021)
        p.add_span(s*1.04,s*2.26,-2.18,2.44,2.88,3.04,"Champagne",bevel=.012)
        p.add_span(s*1.03,s*2.32,-2.22,2.48,3.025,3.16,"Pale_Stone",bevel=.018)
        p.add_span(s*.989,s*1.032,-2.33,-.32,.28,2.82,"Smoked_Oak")
        for y in (-2.08,-1.53,-.98,-.45):
            p.add_box((s*.962,y,1.44),(.05,.08,2.28),"Graphite",bevel=.012)
            p.add_box((s*.929,y,1.52),(.014,.036,.75),"Lantern_Honey",bevel=.005)
    p.add_span(-1.08,1.08,-.28,2.34,.28,3.1,"Warm_Limestone")
    p.add_span(-1.10,1.10,2.16,2.40,.26,.68,"Graphite")
    p.add_span(-1.10,1.10,2.22,2.44,2.88,3.04,"Champagne")
    p.add_span(-1.10,1.10,2.28,2.48,3.025,3.16,"Pale_Stone")
    p.add_span(-1.01,1.01,-2.65,-.30,.27,.299,"Graphite")
    for x in (-.75,-.48,.48,.75):
        p.add_box((x,-1.50,.300),(.025,2.17,.006),"Champagne")
    for y in (-2.3,-1.86,-1.42,-.98,-.54):
        p.add_box((0,y,.301),(.72,.020,.006),"Satin_Silver")
    # Angled vault liner keeps the hall dark above the door when it opens.
    for s in (-1,1):
        for i in range(8):
            a,b=[archpoint(1.022,2.03,1.23,j/8) for j in (i,i+1)]
            polygon(p,[a,b,(b[0],b[1]+.095),(a[0],a[1]+.095)],-.30,2.19,"Smoked_Oak",s)
    face(p,[(-.99,.32),(.99,.32),(.99,2.43),(0,2.95),(-.99,2.43)],-.29,.05,"Midnight_Enamel")

