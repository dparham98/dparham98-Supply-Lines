"""Character props, right prosthesis and the articulated loop of cutters."""
from workshop import *

elbow=V((-.315,-.01,1.144))
wrist=V((.315,-.01,.86))
roll=rot(Z,-42)
def sawspace(p):return elbow+roll@V(p)
def palm(p):return wrist+rot(X,90)@V(p)
def right(name,bone='forearm.R'):return Part(name,bone,sawspace)
N=36
length=.411
radius=.062
perimeter=length*2+tau*radius
start=-.323
def track(u):
    t=(u%1)*perimeter
    if t<length:return V((radius,0,start-t)),0
    t-=length
    if t<pi*radius:
        a=t/radius
        return V((radius*cos(a),0,start-length-radius*sin(a))),a
    t-=pi*radius
    if t<length:return V((-radius,0,start-length+t)),pi
    a=pi+(t-length)/radius
    return V((radius*cos(a),0,start-radius*sin(a))),a
def linkname(i):return 'link.%02d'%(i+1)
def chain():
    p=right('chainsaw_teeth_rig')
    for i in range(N):
        v,a=track(i/N)
        q=Q(Y,a)
        w=linkname(i)
        def loc(x,y,z):return v+q@V((x,y,z))
        p.box(v,(.017,.032,.032),steel,.002,q,w)
        for s in [-1,1]:
            p.cyl(loc(0,.016*s,0),loc(0,.02*s,0),.005,gold,8,.0009,w)
        if i%2==0:
            off=.007 if i%4 else -.007
            pts=[loc(x,off-.008,z) for x,z in [(.005,.014),(.02,.012),(.031,-.015),(.016,-.006),(.004,-.01)]]
            p.plate(pts,(0,.016,0),silver,w)
    p.done()
def blade():
    p=right('chainsaw_rig','chainsaw')
    def pill(rad,depth,mat,dz=0):
        outline=[(rad*cos(t),depth,start+dz-rad*sin(t)) for t in path(pi,tau,16)]+[(rad*cos(t),depth,start-length+dz-rad*sin(t)) for t in path(0,pi,16)]
        p.plate(outline,(0,-2*depth,0),mat)
    pill(.057,.013,black)
    pill(.051,.015,steel)
    pill(.044,.016,silver)
    pill(.041,.017,iron)
    for s in (-1,1):
        p.box((0,s*.018,-.51),(.03,.003,.287),steel,.001)
        for x in (-.024,.024):
            p.box((x,s*.018,-.51),(.004,.004,.304),black,.001)
        for r,d,m in [(.036,.019,black),(.031,.02,steel),(.025,.021,iron),(.014,.022,gold),(.009,.023,black)]:
            p.cyl((0,s*.016,start-length),(0,s*d,start-length),r,m,24)
        for t in angles(6):
            stud(p,(.026*cos(t),s*.02,start-length+.026*sin(t)),Y*s,.0037,silver)
        for i in range(3):
            z=-.433-.024*i
            p.plate([(-.015,s*.020,z),(.015,s*.020,z-.01),(.015,s*.020,z-.022),(-.015,s*.020,z-.012)],(0,s*.0009,0),amber)
    p.done()
    chain()

def arm():
    p=right('Prosthesis | articulated socket')
    p.orb((0,0,.005),(.085,.082,.082),rubber,24,14)
    for s in (-1,1):
        for r,d,m in [(.065,.081,steel),(.057,.089,iron),(.044,.095,black),(.034,.1,gold),(.025,.103,iron)]:
            p.cyl((0,0,-.007),(0,s*d,-.007),r,m,24,.0025)
        stud(p,(0,.105*s,-.007),Y*s,.015,silver)
    for z in path(-.204,-.055,12):
        p.cyl((0,0,z),(0,0,z+.012),.058,rubber,24)
    for x in [-1,1]:
        p.cyl((x*.048,0,-.075),(x*.048,0,-.229),.021,silver)
        p.cyl((x*.048,0,-.058),(x*.048,0,-.149),.026,steel)
        for z in [-.151,-.1,-.073]:
            p.cyl((x*.048,0,z),(x*.048,0,z+.009),.028,gold)
    p.done()
    p=right('Prosthesis | cowling')
    for s in [-1,1]:
        points=[(-.068,.048*s,-.042),(-.078,.048*s,-.089),(-.062,.048*s,-.178),(.039,.048*s,-.191),(.076,.048*s,-.136),(.069,.048*s,-.046)]
        p.plate(points,(0,s*.035,0),iron)
        points=[(x,.084*s,z) for x,z in [(-.055,-.062),(-.064,-.09),(-.047,-.163),(.032,-.174),(.061,-.132),(.054,-.062)]]
        p.plate(points,(0,s*.006,0),steel)
        p.box((-.017,s*.092,-.112),(.065,.006,.089),black,.002,rot(Y,-9))
        for i in range(6):
            p.box((-.021+i*.002,.096*s,-.081-i*.012),(.053,.008,.006),steel,.001,rot(Y,-9))
        for i in range(3):p.box((.039,.091*s,-.082-i*.015),(.013,.005,.007),red if i==0 else gold,.001)
        for x,z in [(-.043,-.066),(.044,-.065),(-.04,-.154),(.025,-.159)]:
            stud(p,(x,s*.092,z),s*Y,.0058,silver)
        hose=bezier((.035*s,.01,.015),(.124*s,-.023,-.012),(.116*s,.03,-.182),(.057*s,.023,-.235),19)
        p.tube(hose,.012,rubber,12)
        p.tube([v-.009*Y+X*.009*s for v in hose],.0045,oxide,8)
        for i in [5,9,12,15]:
            p.cyl(hose[i],hose[i].lerp(hose[i+1],.45),.014,steel,12)
    p.cyl((0,0,-.194),(0,0,-.222),.071,iron,24)
    p.cyl((0,0,-.2),(0,0,-.209),.073,gold,24)
    p.done()
    p=right('Prosthesis | motor carriage','chainsaw')
    p.box((0,0,-.273),(.184,.146,.127),iron,.023)
    p.box((0,0,-.23),(.189,.148,.022),steel,.009)
    p.box((0,0,-.316),(.192,.145,.027),steel,.01)
    for s in (-1,1):
        for i in range(6):
            x=i*.027-.071
            p.plate([(x-.012,s*.074,-.302),(x+.003,s*.074,-.302),(x+.026,s*.074,-.241),(x+.011,s*.074,-.241)],(0,.002*s,0),amber)
        p.box((0,.08*s,-.31),(.092,.021,.08),iron,.009)
        for r,d,m in [(.038,.094,black),(.033,.097,steel),(.026,.1,iron),(.018,.104,silver),(.011,.105,black)]:
            p.cyl((0,s*.087,-.31),(0,s*d,-.31),r,m,16)
        for x in (-.073,.073):
            stud(p,(x,.074*s,-.266),Y*s,.009,silver)
    p.done()
    blade()
    # Fold-out construction arc and flecks have independent keyed joints.
    p=right('Build | arc tracer','welder')
    p.cyl((-.038,0,-.715),(-.038,0,-.842),.014,steel)
    p.cyl((-.038,0,-.824),(-.038,0,-.864),.012,oxide)
    p.cyl((-.038,0,-.852),(-.038,0,-.883),.005,arc)
    p.done()
    p=right('Build | molten droplets','arc')
    c=V((-.038,0,-.892))
    p.orb(c,(.021,.026,.034),arc)
    for i in range(15):
        t=i*2.4
        d=V((sin(t),cos(t),.3+.5*cos(t*3.5))).normalized()
        p.tube([c+d*a for a in [.014,.033+.05*abs(sin(t)),.087+.096*abs(sin(t))]],[.0003,.002,.0002],hot,5)
    p.done()

def hand():
    p=Part('Glove | palm and fourchettes','hand.L',palm)
    p.orb((0,.004,.0),(.052,.068,.054),glove,20,14)
    p.orb((.016,-.049,-.002),(.041,.068,.062),glove,20,14)
    for i in range(4):
        z=.036-i*.027
        x=.036-.005*i
        y=-.151 if i==0 else -.111+.004*i
        w='index.L' if not i else 'hand.L'
        pts=[(.034,-.047,z),(.047,-.072,z+.004),(.045,y+.019,z),(.029,y,z-.003),(-.002,y-.005,z-.006),(-.023,y+.001,z-.006),(-.031,y+.016,z-.004)]
        if i==0:pts=[(.038,-.051,z),(.047,-.087,z+.004),(.042,-.113,z+.01),(.032,-.137,z+.011),(.013,-.148,z+.008),(.003,-.147,z+.01)]
        radii=[.019,.017,.015,.014,.013,.012,.008][:len(pts)]
        p.tube(pts,radii,glove,12,w)
        for j in [1,2,3]:
            p.orb(pts[j],(radii[j],)*3,glove,12,7,w)
        p.orb((.053,-.073,z+.003),(.009,.019,.012),iron,12,8,w)
        p.tube([V(v)+X*.012 for v in pts[:3]],.0014,edge,6,w)
    thumb=bezier((-.019,-.007,.008),(-.055,-.054,.066),(-.046,-.086,.045),(-.034,-.12,.042))
    p.tube(thumb,path(.026,.013,len(thumb)-1),glove,14)
    p.orb(thumb[-1],(.014,.016,.014),glove)
    p.box((.052,-.031,-.001),(.012,.06,.075),hide,.005,rot(Z,-8))
    p.box((.06,-.033,.001),(.01,.048,.062),iron,.004,rot(Z,-8))
    p.done()
    # Nonfunctional outer silhouette of the fictional sidearm.
    p=Part('Sidearm | field casting','pistol',palm)
    p.box((0,-.074,-.009),(.053,.072,.164),black,.008,rot(X,15))
    p.box((0,-.055,-.088),(.061,.085,.021),steel,.005,rot(X,8))
    p.box((0,-.14,.065),(.062,.219,.047),iron,.009)
    p.box((0,-.161,.098),(.065,.274,.066),steel,.009)
    p.box((0,-.204,.104),(.066,.171,.056),iron,.007)
    p.box((0,-.227,.046),(.051,.087,.035),black,.005)
    p.box((0,-.269,.135),(.021,.025,.015),iron,.003)
    p.box((0,-.046,.135),(.053,.026,.014),black,.003)
    p.cyl((0,-.286,.094),(0,-.319,.094),.026,black,16,.003)
    p.cyl((0,-.316,.094),(0,-.32,.094),.017,steel,16)
    p.cyl((0,-.319,.094),(0,-.321,.094),.013,black,16)
    p.tube([(0,-.105,.004),(0,-.159,.004),(0,-.172,.013),(0,-.172,.051)],.006,iron)
    for s in [-1,1]:
        for i in range(5):
            p.box((.033*s,-.046-.013*i,.1),(.005,.006,.042),black,.001,rot(X,19))
        p.box((s*.033,-.196,.098),(.004,.118,.019),steel,.001)
        p.box((s*.036,-.195,.098),(.002,.089,.009),black,.0006)
        for i in range(3):
            p.box((s*.036,-.254-i*.01,.099),(.004,.005,.018),gold,.0008,rot(X,-16))
    p.done()
    p=Part('Muzzle flash','flash',palm)
    c=V((0,-.322,.094))
    for i in range(9):
        t=i*2.4
        d=V((.42*sin(t),-1,.42*cos(t)))
        if not i:d=-Y*2
        p.tube([c,c+.039*d,c+(.11+.029*sin(t*4))*d],[.008,.014,.0008],flame if i else hot,7)
    p.done()

def build():
    arm()
    hand()
