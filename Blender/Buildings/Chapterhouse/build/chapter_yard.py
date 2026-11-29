"""Sandstone and bronze entrance court. Coordinates are in metres in Blender space."""
def clipped(x0,x1,y0,y1,c):
    return [(x0+c,y0),(x1-c,y0),(x1,y0+c),(x1,y1-c),
            (x1-c,y1),(x0+c,y1),(x0,y1-c),(x0,y0+c)]

def court_slab(p,half,front,back,corner,bottom,top,mat):
    outline=clipped(-half,half,front,back,corner)
    outline[1:1]=[(-.91,front),(-.91,-2.375),(.91,-2.375),(.91,front)]
    p.add_prism(outline,bottom,top,mat)

def decorate_floor(p):
    court_slab(p,2.85,-2.84,2.85,.105,0,.153,"Recessed_Steel")
    court_slab(p,2.67,-2.69,2.67,.075,.153,.28,"Ivory_Armor")
    court_slab(p,2.745,-2.758,-.14,.22,.271,.303,"Graphite")
    court_slab(p,2.704,-2.714,-.138,.20,.303,.317,"Pale_Stone")
    p.add_frustum_shell([(-.98,-.144,.272),(.98,-.144,.272),(.98,.018,.272),(-.98,.018,.272)],
                        [(-.98,-.144,.319),(.98,-.144,.319),(.98,.018,.298),(-.98,.018,.298)],"Recessed_Steel")
    for i in range(3):
        y=-2.884+.164*i
        h=(i+1)*.106
        p.add_prism(clipped(-.91,.91,y,-2.373,.020),h-.106,h-.021,"Warm_Limestone")
        p.add_prism(clipped(-.91,.91,y+.003,-2.373,.018),h-.021,h,"Pale_Stone")
        for side in (-1,1):
            p.add_box((side*.72,y+.056,h+.001),(.18,.023,.003),"Champagne")
    # Lighter procession stones run from the armory door to the full-width stair.
    # Wide staggered pavers give the weapon silhouettes a quiet ground.
    for row in range(5):
        y=-2.388+row*.451
        p.add_prism(clipped(-.80,.80,y,y+.441,.032),.317,.327,"Warm_Limestone")
    for s in (-1,1):
        p.add_box((s*.814,-1.26,.323),(.022,2.252,.012),"Champagne")
        for row in range(4):
            y=-2.474+row*.55
            split=1.60 if row%2==0 else 1.92
            for x1,x2,mat in ((.867,split-.008,"Ivory_Armor"),(split+.008,2.574,"Pale_Stone")):
                a,b=sorted((s*x1,s*x2))
                p.add_prism(clipped(a,b,y,y+.531,.024),.317,.323,mat)
        # Keep the gate approach open. Rails guard only the two exposed outer corners.
        points=[(s*2.72,-1.84),(s*2.72,-2.45),(s*2.47,-2.67),(s*2.24,-2.67)]
        for j in (0,2,3):
            x,y=points[j]
            p.add_box((x,y,.374),(.16,.16,.116),"Graphite",bevel=.026)
            p.add_cyl((x,y,.425),(x,y,.613),.047,.041,seg=8,mat="Graphite")
            p.add_cyl((x,y,.605),(x,y,.650),.061,.045,seg=8,mat="Champagne")
        for a,b in zip(points,points[1:]):
            p.add_cyl((*a,.609),(*b,.609),.028,seg=8,mat="Champagne")
            p.add_cyl((*a,.475),(*b,.475),.018,seg=6,mat="Graphite")
