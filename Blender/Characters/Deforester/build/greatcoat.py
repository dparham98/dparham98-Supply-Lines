"""Cut panels, pressed seams and fitted leather field gear."""
from workshop import *

rows=[(.53,.291,.205,.026),(.64,.279,.197,.02),(.78,.25,.19,.006),(.94,.217,.155,.006),(1.025,.193,.132,.004),(1.08,.188,.131,.002),(1.13,.197,.136,0),(1.21,.213,.151,0),(1.31,.236,.164,-.002),(1.39,.256,.157,0),(1.46,.261,.142,.002),(1.5,.229,.123,.006),(1.54,.148,.096,.006),(1.57,.085,.075,.005)]
def body_w(p):
    if p.z>1.16:return mix('spine','chest',ease((p.z-1.16)/.16))
    return mix('pelvis','spine',ease((p.z-1.005)/.141))
def skirt_w(p):
    u=ease((1.008-p.z)/.269)
    side='L' if p.x>0 else 'R'
    t=ease((abs(p.x)-.012)/.142)*.27+.73
    return mix('pelvis','tail.'+side,t*u)
def front(x,z,extra=0,back=False):
    a,b,y=profile(rows,z)
    return V((x,y+(1 if back else -1)*(b*max(0,1-abs(x/a)**2.42)**(1/2.42)+extra),z))
def surface(t,z,delta=0):
    a,b,y=profile(rows,z)
    if z<1.035:
        u=sat((1.035-z)/.495)
        d=u*(.009*cos(t*12+1.35*z)+.006*sin(t*19-4*z)+.004*sin(t*25+z))
        d-=.012*(1-u)*cos(9*t+z*5)**12
    else:
        u=abs(sin(t))
        d=(.004*sin(26*t+z*8)+.005*sin(12*t-13*z))*exp(-((z-1.136)/.135)**2)
        d+=.007*sin(z*64-10*u+sin(3*t))*exp(-((z-1.2)/.15)**2)*u
        d+=.005*cos(z*76+19*u)*exp(-((z-1.34)/.1)**2)*u**2
        d-=.018*exp(-((z-1.386)/.06)**2)*u**10
    return V(((a+delta+d)*sgnpow(sin(t),.826),y-(b+delta+d)*sgnpow(cos(t),.826),z))

def panels():
    p=Part('Twill | fitted double breast',body_w)
    p.loft([[surface(t,z) for t in angles(72)] for z in path(1.02,1.57,39)],cloth)
    p.done(1)
    for s,k in [(-1,'R'),(1,'L')]:
        p=Part('Greatcoat | vented skirt.'+k,skirt_w)
        def hem(t,h,off=0):
            z=lerp(.577+.012*cos(t*6+.1)+.019*cos(t)+.007*s*sin(4*t),1.059,h)
            a=s*lerp(.115*(1-h)**4-.027,(pi-.13*(1-h)**3+.012),t/pi)
            v=surface(a,z,off)
            v.x-=.038*max(0,cos(t))**6*smooth(z)
            if t<.4 and s>0:v.y-=.009
            return v
        def smooth(z):return ease((z-.535)/.34)
        tt=path(0,pi,48)
        grid=[[hem(t,h) for t in tt] for h in path(0,1,21)]
        p.loft(grid,cloth,caps=False,close=False)
        ob=p.done(1)
        sol=ob.modifiers.new('Turned hem','SOLIDIFY')
        sol.thickness=.006
        sol.offset=0
        p=Part('Greatcoat | topstitch.'+k,skirt_w)
        for t in [.047,1.29,2.29,pi-.024]:
            p.tube([hem(t,h,.003) for h in path(.014,.981,28)],.0018,welt,6)
        p.tube([hem(t,.027,.003) for t in tt],.0017,welt,6)
        p.tube([hem(t,.038,.003) for t in tt],.0009,welt,5)
        p.done()
    p=Part('Placket | offset front closure',body_w)
    for x in [-.049,-.041]:
        p.tube([front(x,z,.005) for z in path(1.035,1.256,19)],.0029 if x<-.045 else .0012,welt)
    for s in (-1,1):
        p.tube([surface(s*(.84-.16*sin((z-1.14)*10)),z,.002) for z in path(1.045,1.459,38)],.0023,welt)
        p.tube([surface(s*2.45,z,.002) for z in path(1.045,1.47,40)],.002,welt)
    p.tube([surface(pi,z,.002) for z in path(1.045,1.47,36)],.0026,welt)
    p.done()
    p=Part('Brass | pressed uniform buttons')
    for z,x in [(1.334,.118),(1.237,.087),(1.135,.078),(.923,.085),(.811,.096)]:
        for s in [-1,1]:
            w=body_w if z>=1 else skirt_w
            v=front(x*s,z,.005 if z>=1 else .011)
            n=V((s*.27,-1,0)).normalized()
            p.cyl(v-.009*n,v+.002*n,.020,hide,w=w)
            p.cyl(v,v+.009*n,.016,gold,24,.003,w)
            p.cyl(v+.008*n,v+.0096*n,.012,iron,w=w)
            p.cyl(v+.009*n,v+.011*n,.0095,gold,w=w)
            p.cyl(v+.0105*n,v+.0114*n,.0057,steel,6,w=w)
    p.done()

def facing(name,spec,m,back=False,stitch=True):
    p=Part(name,body_w)
    def point(row,t):
        z,xa,xb,ea,eb,roll=row
        return front(lerp(xa,xb,t),z,lerp(ea,eb,t)+roll*sin(pi*t),back)
    # Interpolated guides support the stepped notch of the lapel.
    grids=[]
    for a,b in zip(spec,spec[1:]):
        grids.extend([tuple(lerp(i,j,t) for i,j in zip(a,b)) for t in path(0,1,4)[:-1]])
    grids.append(spec[-1])
    p.loft([[point(row,t) for t in path(0,1,16)] for row in grids],m,caps=False,close=False)
    ob=p.done(1)
    solid=ob.modifiers.new('Folded cloth','SOLIDIFY')
    solid.offset=0
    solid.thickness=.009
    edgep=Part(name+' | piping',body_w)
    for i in (0,1):
        xx=Y*(.0042 if back else -.0042)
        edgep.tube([point(row,i)+xx for row in grids],.0022,welt)
        if stitch:
            edgep.tube([point(row,.045+.91*i)+xx*1.2 for row in grids],.00095,welt,6)
    edgep.done()

def collar():
    p=Part('Neck seal | flexible ribs',body_w)
    for z in path(1.515,1.653,17):
        a=.065+.027*ease((1.628-z)/.118)
        p.loft([[V((a*cos(t),a*.96*sin(t)-.001,z+dz)) for t in angles(32)] for dz in [-.006,.001,.004]],rubber)
    p.done()
    # Extended storm collar with rolled corners
    p=Part('Storm collar | standing',body_w)
    def roll(t,h):
        a=.123+.031*h*h
        return V((a*sin(t),-.121*cos(t)+.005+.021*h*(1-cos(t)),1.473+h*(.168-.056*cos(t))))
    p.loft([[roll(t,h) for t in path(.61,tau-.61,52)] for h in path(0,1,10)],lapel,caps=False,close=False)
    o=p.done(1)
    so=o.modifiers.new('Melton lining','SOLIDIFY')
    so.thickness=.012
    so.offset=0
    p=Part('Storm collar | bound rim',body_w)
    p.tube([roll(t,1) for t in path(.61,tau-.61,52)],.005,welt)
    p.done()
    for s in (-1,1):
        facing('Gorge | turned collar '+str(s),[(1.435,.094*s,.102*s,.04,.035,.003),(1.46,.081*s,.188*s,.045,.031,.012),(1.51,.067*s,.159*s,.053,.042,.016),(1.552,.062*s,.117*s,.05,.048,.018),(1.596,.084*s,.105*s,.06,.068,.007)],lapel)
    facing('Lapel | under',[(1.305,.036,.058,.01,.012,0),(1.38,-.107,.025,.021,.026,.009),(1.432,-.171,-.015,.03,.028,.014),(1.465,-.116,-.041,.029,.03,.008),(1.535,-.083,-.066,.032,.04,.003)],lapel)
    facing('Lapel | fly',[(1.25,-.048,-.042,.015,.014,0),(1.30,-.033,.034,.026,.019,.009),(1.389,.011,.128,.038,.017,.012),(1.432,.035,.174,.044,.028,.019),(1.46,.049,.111,.046,.027,.013),(1.538,.063,.085,.045,.038,.004)],lapel)
    facing('Storm flap | back',[(1.304,-.008,.008,.016,.016,.001),(1.348,-.19,.19,.018,.018,.005),(1.437,-.224,.224,.018,.018,.006),(1.49,-.194,.194,.02,.02,.004),(1.531,-.117,.117,.014,.014,.004)],lapel,True)
    facing('Storm flap | identification',[(1.349,-.009,.009,.032,.032,0),(1.388,-.18,.18,.03,.03,.003),(1.467,-.192,.192,.03,.03,.003),(1.493,-.106,.106,.026,.026,.002)],team,True,False)
    p=Part('Back | unit mark','chest')
    # Paired fang insignia, following the yoke.
    for s in (-1,1):
        p.plate([front(x*s,z,.038,True) for x,z in [(.003,1.468),(.059,1.467),(.041,1.442),(.03,1.444),(.004,1.382)]],(0,.004,0),black)
    stud(p,front(0,1.333,.023,True),Y,.012,gold)
    p.done()

def gear():
    p=Part('Harness | waist belt','pelvis')
    def belt(t,z,ex=0):
        return V(((.208+ex)*sgnpow(sin(t),.84),-(.149+ex)*sgnpow(cos(t),.84),z))
    p.loft([[belt(t,z,e) for t in angles(64)] for z,e in [(1.005,-.004),(1.009,.003),(1.076,.003),(1.081,-.003)]],hide)
    for z in [1.012,1.074]:
        p.tube([belt(t,z,.004) for t in angles(64)],.0015,edge,6,closed=True)
    p.box((0,-.161,1.043),(.117,.024,.085),gold,.009)
    p.box((0,-.174,1.043),(.092,.01,.061),black,.004)
    p.box((.011,-.181,1.043),(.061,.006,.009),gold)
    for x in [-.08,.084]:
        p.box((x,-.146,1.044),(.024,.024,.088),edge,.004,rot(Z,x*127))
    for s in (-1,1):
        for z in [.856,.864]:
            p.tube([front(s*lerp(.143,.204,k),z+.091*k,.006) for k in path(0,1,15)],.006,hide,8,skirt_w)
        for t in [.88,1.49,2.15]:
            n=V((s*sin(t),-cos(t),0))
            q=rot(Z,s*t)
            center=belt(s*t,1.013)+n*.025
            p.box(center,(.088,.063,.128),hide,.012,q)
            p.box(center+n*.029+Z*.023,(.09,.021,.068),edge,.009,q)
            p.box(center+n*.04+Z*.024,(.085,.006,.059),hide,.004,q)
            p.box(center+n*.044,(.024,.008,.064),hide,.003,q)
            stud(p,center+n*.05-Z*.012,n,.009,gold)
    p.box((0,.175,1.023),(.202,.098,.134),hide,.017)
    p.box((0,.217,1.043),(.205,.023,.083),edge,.009)
    for x in (-.065,.065):
        p.box((x,.223,1.025),(.027,.021,.119),hide,.004)
        stud(p,(x,.235,1.01),Y,.009,gold)
    p.done()

def build():
    panels()
    collar()
    gear()
