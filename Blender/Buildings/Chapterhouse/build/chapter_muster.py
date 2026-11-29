"""Outdoor arms displays for the Arthurian Chapterhouse, in final Blender world space."""
from math import cos, radians, sin
from mathutils import Vector

UP = Vector((0,0,1))
X = Vector((1,0,0))
FRONT = Vector((0,-1,0))
GROUND = .324


class Frame:
    """Local planar coordinates for a reclining shield, standing blade or cased prop."""
    def __init__(self, origin, across, high):
        self.origin=Vector(origin)
        self.across=Vector(across).normalized()
        self.high=Vector(high).normalized()
        self.front=self.across.cross(self.high).normalized()

    def point(self,x,h,d=0):
        return self.origin+self.across*x+self.high*h+self.front*d

    def panel(self,part,outline,back,front,material):
        part.add_extruded_poly_frame(outline,self.origin,self.across,self.high,self.front,back,front,material)


def strut(part,a,b,r,mat,r2=None):
    part.add_cyl(a,b,r,r if r2 is None else r2,seg=8,mat=mat)


def shoe(part,x,y,width,length):
    # A beveled dark shoe and brass rim register each rack on the stone apron.
    part.add_box((x,y,GROUND+.033),(width,length,.071),"Graphite",bevel=.025)
    part.add_box((x,y,GROUND+.078),(width-.06,length-.07,.040),"Champagne",bevel=.013)


def socket(part,x,y):
    shoe(part,x,y,.42,.64)
    part.add_box((x,y,.504),(.256,.387,.192),"Midnight_Enamel",bevel=.039)


def blade(part,center,tall,bank,index):
    tilt=radians(17)
    angle=radians(bank)
    initial_up=Vector((0,sin(tilt),cos(tilt)))
    axis=initial_up*cos(angle)+X*sin(angle)
    across=X*cos(angle)-initial_up*sin(angle)
    f=Frame(center,across,axis)
    def band(h1,h2,r1,r2,mat):
        strut(part,f.point(0,h1),f.point(0,h2),r1,mat,r2)
    # The hilt is exposed above its brass docking clip.
    band(-.28,-.207,.064,.046,"Champagne")
    band(-.211,-.032,.044,.050,"Harness_Leather")
    for h in (-.174,-.113,-.055):
        band(h,h+.018,.051,.049,"Bronze_Oak")
    guard=[(-.237,-.075),(-.188,.006),(-.067,.035),(0,.064),
           (.067,.035),(.188,.006),(.237,-.075),(.154,-.044),
           (.051,-.025),(-.051,-.025),(-.154,-.044)]
    f.panel(part,guard,-.045,.051,"Champagne")
    f.panel(part,[(-.057,.057),(0,.105),(.057,.057),(0,-.012)],.048,.069,"Midnight_Enamel")
    widths=((.066,.117,.091,.065),(.085,.136,.105,.08),(.061,.109,.090,.074))[index]
    sections=[(.025,widths[0]),(.135,widths[1]),(tall*.60,widths[2]),(tall*.81,widths[3]),(tall,.0018)]
    for (h0,w0),(h1,w1) in zip(sections,sections[1:]):
        # Each blade has a crisp raised ridge, a shaded return and a light-catching cutting bevel.
        for side,face in ((-1,"Graphite"),(1,"Satin_Silver")):
            def half(h,w):
                ridge=min(.047,w*.38)
                return [f.point(0,h,-ridge*.6),f.point(side*w*.82,h,.005),
                        f.point(0,h,ridge)]
            def edge(h,w):
                return [f.point(side*w*.82,h,.005),f.point(side*w,h,0),
                        f.point(0,h,-min(.047,w*.38)*.6)]
            part.add_frustum_shell(half(h0,w0),half(h1,w1),face)
            part.add_frustum_shell(edge(h0,w0),edge(h1,w1),"Pale_Stone" if side==1 else "Recessed_Steel")
    f.panel(part,[(-.016,.177),(.016,.177),(.014,tall*.64),(0,tall*.755),(-.014,tall*.64)],
            .043,.050,"Azure_Enamel" if index!=1 else "Champagne")


def heater(part,center,yaw,roll,scale):
    # Chamfered top and long kite point follow the Grail Sentinel's worn shield.
    az=radians(yaw)
    horizontal=Vector((cos(az),sin(az),0))
    towards=horizontal.cross(UP)
    incline=radians(32)
    high=UP*cos(incline)-towards*sin(incline)
    rot=radians(roll)
    f=Frame(center,horizontal*cos(rot)-high*sin(rot),high*cos(rot)+horizontal*sin(rot))
    shape=[(-.249,.508),(.249,.508),(.346,.343),(.315,-.075),
           (.220,-.272),(0,-.573),(-.220,-.272),(-.315,-.075),(-.346,.343)]
    for factor,rear,front,material in ((1.,-.052,.018,"Graphite"),(.960,.018,.048,"Ivory_Armor"),
                                      (.862,.048,.069,"Champagne"),(.804,.069,.095,"team_color")):
        f.panel(part,[(x*scale*factor,h*scale*factor) for x,h in shape],scale*rear,scale*front,material)
    # A peaked keel and two raking wing inlays give an unmistakable heraldic face.
    for s in (-1,1):
        foot=[f.point(0,-.401*scale,.099*scale),f.point(s*.032*scale,-.071*scale,.099*scale),
              f.point(s*.034*scale,.317*scale,.099*scale),f.point(0,.361*scale,.099*scale)]
        peak=[f.point(0,-.401*scale,.102*scale),f.point(s*.008*scale,-.071*scale,.131*scale),
              f.point(s*.008*scale,.317*scale,.131*scale),f.point(0,.361*scale,.102*scale)]
        part.add_frustum_shell(foot,peak,"Champagne" if s<0 else "Ivory_Armor")
    for depth in (0,.105):
        polygon=[(-.238,.265-depth),(-.050,.165-depth),(.231,.277-depth),
                 (.171,.176-depth),(-.046,.071-depth),(-.192,.142-depth)]
        f.panel(part,[(x*scale,h*scale) for x,h in polygon],.099*scale,.112*scale,
                "Ivory_Armor" if depth==0 else "Champagne")


def sword_stand(part):
    # A stout open stand exposes the points, broad faces and gold guards of all three blades.
    y=-1.075
    for x in (-2.22,-1.36):
        socket(part,x,y)
        part.add_box((x,y+.068,.707),(.119,.118,.409),"Graphite",bevel=.016)
    part.add_box((-1.79,y+.06,.794),(1.264,.148,.121),"Bronze_Oak",bevel=.031)
    part.add_box((-1.79,y+.056,.849),(1.218,.152,.039),"Champagne",bevel=.012)
    for i,(x,lean,length) in enumerate(((-2.175,-15,1.02),(-1.79,0,1.26),(-1.39,14,1.08))):
        part.add_box((x,y,.777),(.141,.186,.131),"Graphite",bevel=.025)
        part.add_box((x,y-.056,.795),(.108,.102,.091),"Champagne",bevel=.018)
        blade(part,(x,y-.070,1.054),length,lean,i)
    # Front rail is low enough for the sword grips to read above the overlapping shields.
    sy=-2.055
    for sx in (-2.33,-1.32):
        shoe(part,sx,sy,.24,.37)
        strut(part,(sx,sy-.04,.411),(sx,sy+.13,.987),.054,"Graphite",.038)
    part.add_box((-1.825,sy+.12,.958),(1.17,.079,.069),"Bronze_Oak",bevel=.017)
    heater(part,(-2.173,-2.051,.902),-11,-11,.94)
    heater(part,(-1.584,-2.168,.903),11,9,1.01)


def longarm(part,origin,cant,finish):
    # A closed sculpted prop with the marine rifle's long stock, angular receiver
    # and flared muzzle. Both faces remain readable on the outdoor display.
    tilt=radians(30)
    transversal=Vector((0,sin(tilt),cos(tilt)))
    angle=radians(cant)
    across=X*cos(angle)+transversal*sin(angle)
    high=transversal*cos(angle)-X*sin(angle)
    f=Frame(origin,across,high)
    stock=[(-.731,-.169),(-.732,.086),(-.654,.135),(-.377,.127),
           (-.212,.071),(-.267,-.046),(-.493,-.053),(-.624,-.146)]
    grip=[(-.236,-.012),(-.098,-.040),(-.126,-.155),(-.205,-.285),
          (-.293,-.256),(-.260,-.187)]
    energy_cell=[(-.013,-.058),(.139,-.050),(.156,-.194),(.118,-.275),(-.002,-.236)]
    receiver=[(-.402,.015),(-.387,.126),(-.297,.187),(.195,.186),
              (.338,.125),(.338,-.052),(.192,-.105),(-.272,-.086)]
    shroud=[(.164,.119),(.232,.165),(.470,.145),(.530,.105),(.493,-.028),(.189,-.029)]
    f.panel(part,stock,-.059,.059,"Graphite")
    f.panel(part,[(-.715,-.117),(-.713,.054),(-.663,.084),(-.642,-.087)],.059,.072,"Recessed_Steel")
    f.panel(part,grip,-.055,.055,"Harness_Leather")
    f.panel(part,energy_cell,-.062,.064,"Graphite")
    f.panel(part,receiver,-.087,.089,"Graphite")
    f.panel(part,shroud,-.077,.080,"Midnight_Enamel")
    main_plate=[(-.349,.056),(-.307,.147),(.075,.150),(.160,.079),(.119,.001),(-.238,-.020)]
    for s in (-1,1):
        d0,d1=sorted((s*.087,s*.108))
        f.panel(part,main_plate,d0,d1,finish)
    f.panel(part,[(-.247,.043),(-.129,.064),(-.105,.102),(-.217,.092)],.107,.118,"Opal_Glass")
    # A sealed, tapered forebody, dark flared cap and raised sighting ridge.
    strut(part,f.point(.398,.057),f.point(.699,.053),.069,"Recessed_Steel",.052)
    strut(part,f.point(.682,.053),f.point(.751,.053),.084,"Graphite",.077)
    strut(part,f.point(.747,.053),f.point(.770,.053),.066,"Champagne",.059)
    f.panel(part,[(-.290,.180),(-.254,.238),(-.084,.238),(-.060,.190)],-.036,.036,"Graphite")
    f.panel(part,[(.309,.052),(.438,.069),(.424,.105),(.322,.093)],.080,.094,"Lantern_Honey")


def rifle_stand(part):
    # Two open racks are staggered in plan and height. Daylight separates the stocks,
    # projecting grips and end caps even from a steep camera.
    cx=1.775
    for idx,(y,h,cant,mat) in enumerate(((-1.941,.946,-5,"Ivory_Armor"),(-.970,1.238,7,"Azure_Enamel"))):
        for local in (-.414,.378):
            x=cx+local
            shoe(part,x,y,.258,.484)
            top=h+local*sin(radians(cant))-.025
            strut(part,(x,y-.135,.420),(x,y+.021,top-.019),.043,"Graphite",.036)
            strut(part,(x,y+.151,.420),(x,y+.021,top-.019),.051,"Bronze_Oak",.037)
            part.add_box((x,y+.021,top-.017),(.108,.225,.065),"Champagne",bevel=.012)
            # Short lips retain the art prop without hiding its profile.
            for side in (-1,1):
                part.add_box((x,y+.022+side*.093,top+.013),(.082,.039,.122),"Graphite",bevel=.009)
        part.add_box((cx-.018,y+.100,.509),(.860,.089,.091),"Bronze_Oak",bevel=.015)
        longarm(part,(cx,y,h+.024),cant,mat)


def decorate_armory(part):
    """Install the upright sword stand, Sentinel shields and mounted marine longarms."""
    sword_stand(part)
    rifle_stand(part)
