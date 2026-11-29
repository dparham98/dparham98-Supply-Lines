"""Low, faceted range-control booth and shuttered ready signal."""
from mathutils import Vector


STATION_PALETTE = {
    "Officer_Visor": ((.036,.112,.144),.52,.21,(.022,.115,.145),.16),
    "Officer_Visor_Light": ((.094,.246,.261),.46,.24,(.045,.18,.19),.14),
}

Y_CENTER = .14
PLAN = [(-.69,-1),(.69,-1),(1,-.68),(1,.68),(.69,1),(-.69,1),(-1,.68),(-1,-.68)]


def ring(width,depth,z):
    return [Vector((x*width,Y_CENTER+y*depth,z)) for x,y in PLAN]


def loft(part,rings,materials):
    for a,b,mat in zip(rings,rings[1:],materials):
        part.add_frustum_shell(a,b,mat)


def decorate_station(rf,api):
    # The tapered socket disappears into the pitch. The steel reveal meets the ridge cap.
    loft(rf,[ring(.86,.99,4.17),ring(.93,1.05,4.75),ring(.973,1.10,4.83),
             ring(.973,1.10,4.90),ring(.928,1.048,5.00),ring(.911,1.037,5.075)],
         ["Warm_Limestone","Pale_Stone","Graphite","Pale_Stone","Champagne"])

    bottom=ring(.918,1.05,5.052)
    top=ring(1.010,1.164,5.502)
    for i in range(8):
        j=(i+1)%8
        a,b=bottom[i],bottom[j]
        c,d=top[i],top[j]
        plane=(b-a).cross(c-a).normalized()
        def point(u,t,offset=0):
            return a.lerp(b,u).lerp(c.lerp(d,u),t)+plane*offset

        def pane(uv,mat,depth,back):
            rf.add_frustum_shell([point(u,t,back) for u,t in uv],[point(u,t,depth) for u,t in uv],mat)

        def band(lo,hi,low,high,mat,depth,back):
            pane([(lo,low),(hi,low),(hi,high),(lo,high)],mat,depth,back)

        # Front and rear mullions are broad enough to survive a game-camera render.
        # The centre of the forward face is a recessed, open signal housing.
        spans=[(0,.34),(.66,1)] if i==0 else [(0,1)]
        for lo,hi in spans:
            band(lo,hi,0,1,"Graphite",.0,-.037)
            span=hi-lo
            for u0,u1 in ([(lo,hi)] if i!=4 else [(lo,.495),(.505,hi)]):
                l,r=u0+.037*span,u1-.037*span
                pts=[(l,.17),(r-.030*span,.17),(r,.25),(r,.88),(l+.041*span,.88),(l,.77)]
                pane(pts,"Officer_Visor_Light" if i%2 else "Officer_Visor",.012,.001)
                # A slim inner reflection under the eave describes the glazing at distance.
                pane([(l+.02*span,.775),(r-.015*span,.775),(r-.015*span,.829),(l+.043*span,.829)],
                     "Opal_Glass",.014,.011)
        if i==0:
            for l,r in ((.34,.369),(.631,.66)):
                band(l,r,.0,1,"Satin_Silver",.023,-.035)
            band(.34,.66,.0,.16,"Graphite",.012,-.110)
            band(.34,.66,.84,1.,"Graphite",.012,-.110)
            # Opaque backing lies far behind the moving indicator.
            band(.355,.645,.02,.98,"Graphite",-.28,-.31)
        rf.add_cyl(a+plane*.003,c+plane*.003,.028,.035,seg=6,mat="Graphite")

    loft(rf,[ring(1.026,1.185,5.467),ring(1.107,1.27,5.508),ring(1.102,1.26,5.568),
             ring(1.065,1.223,5.601),ring(.810,.943,5.742),ring(.766,.877,5.765)],
         ["Graphite","Pale_Stone","Champagne","Midnight_Enamel","Azure_Enamel"])
    # An offset vent bank and diagonal squad flashes give the booth an asymmetric roof plan.
    tab=ring(.649,.756,5.775)
    rf.add_frustum_shell(ring(.690,.791,5.746),tab,"Graphite")
    for xx,mat in ((-.22,"Pale_Stone"),(-.019,"Champagne")):
        flash=[(xx-.28,-.480),(xx-.125,-.480),(xx+.195,.016),(xx+.162,.088),(xx+.048,.088)]
        pts=[(x,Y_CENTER+y,5.776) for x,y in flash]
        rf.add_frustum_shell(pts,[(x,y,5.786) for x,y,z in pts],mat)
    rf.add_box((.137,Y_CENTER+.405,5.807),(.874,.435,.086),"Midnight_Enamel",bevel=.033)
    for xx in (-.160,-.042,.076,.194,.312,.430):
        rf.add_box((xx,Y_CENTER+.405,5.852),(.039,.307,.024),"Recessed_Steel",bevel=.008)

def decorate_signal(beacon,api):
    # An amber shutter rides the existing alert animation, protected behind the forward lip.
    # Its width fits the front aperture at the largest animated scale and tilt.
    y=Y_CENTER-.955
    beacon.add_box((0,y+.030,5.30),(.322,.124,.218),"Graphite",bevel=.023)
    beacon.add_box((0,y-.038,5.303),(.284,.025,.163),"Champagne",bevel=.018)
    beacon.add_box((0,y-.056,5.303),(.250,.027,.125),"Lantern_Honey",bevel=.015)
    for xx in (-.0625,.0625):
        beacon.add_box((xx,y-.073,5.303),(.016,.012,.114),"Graphite",bevel=.003)
