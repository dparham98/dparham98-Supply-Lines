"""Fitted sabatons, textiles and belt. Dimensions in millimetres."""
from atelier import *

def cover_source():
    # Keep every vertex and weight of the original outfit available for editing.
    o=bpy.data.objects['Armor']
    group=o.vertex_groups.get('Original trim') or o.vertex_groups.new(name='Original trim')
    ids={g.index for g in o.vertex_groups if g.name.startswith(('tabard.','foot.','toe.'))}
    masked={v.index for v in o.data.vertices if any(g.group in ids for g in v.groups)}
    for f in o.data.polygons:
        if f.material_index in (1,3,4) and all(any(o.vertex_groups[g.group].name=='pelvis' and g.weight>.5 for g in o.data.vertices[k].groups) for k in f.vertices):
            masked.update(f.vertices)
    group.add(list(masked),1,'REPLACE')
    mod=o.modifiers.get('Fitted replacements') or o.modifiers.new('Fitted replacements','MASK')
    mod.vertex_group=group.name
    mod.invert_vertex_group=True
    o.modifiers.move(list(o.modifiers).index(mod),0)
    weld=o.modifiers.get('Close split seams') or o.modifiers.new('Close split seams','WELD')
    weld.merge_threshold=.00016
    o.modifiers.move(list(o.modifiers).index(weld),1)

def blend(o,a,b,fn):
    ga=o.vertex_groups[a]
    gb=o.vertex_groups.new(name=b)
    for v in o.data.vertices:
        fac=max(0,min(1,fn(v.co)))
        if fac:
            gb.add([v.index],fac,'REPLACE')
            ga.add([v.index],1-fac,'REPLACE')

def tabard():
    p=Part()
    linen=mat('Linen • warm white',(.458,.375,.305),.06,.57,.54,1200)
    def at(u,t,dr=0):
        z=1067-299*t-63*(1-abs(u))*t**8
        x=u*(54+5*sin(t*pi)+4*t)
        fold=(2+5*t)*(cos(6.5*u+1.2*t)+.31*cos(14*u-2*t))
        y=-188-13*sin(t*pi*.68)+fold+8*u*u-dr
        return V((x,y,z))
    for lo,hi,m in [(-1,-.953,gold),(-.953,-.78,blue),(-.78,.78,linen),(.78,.953,blue),(.953,1,gold)]:
        p.loft([[at(u,v) for u in arc(lo,hi,32)] for v in arc(0,1,48)],m,False,False)
    for d,s in sides:
        for f,r,m in [(1,2.22,gold),(.782,.86,pale),(.738,.61,silver)]:
            p.tube([at(d*f,v,1) for v in arc(0,1,48)],r,m)
    for value,r,m in [(1,2.6,gold),(.994,2.22,blue),(.986,1,pale)]:
        p.tube([at(u,value,1.5) for u in arc(-1,1,60)],r,m)
    o=p.done('Standard • linen and blue selvage','tabard.01')
    blend(o,'tabard.01','tabard.02',lambda v:(.897-v.z)*7.5)

def belt():
    p=Part()
    leather=mat('Belt • cordovan',(.038,.025,.019),.07,.51,.5,870)
    def at(t,z,dr=0):return V(((197+dr)*sin(t),-(156+dr)*cos(t),z-12*cos(t)**2))
    p.loft([[at(t,z,dr) for t in angles(112)] for z,dr in
        [(1050,-8),(1053,1),(1057,4),(1102,4),(1106,1),(1109,-8)]],[black,leather,leather,leather,black])
    for z in [1061,1098]:
        loop(p,[at(t,z,4) for t in angles(112)],1.1,steel)
        for t in angles(126):
            p.tube([at(t,z+(-3 if z>1080 else 3),4),at(t+.024,z+(-3 if z>1080 else 3),4)],.62,silver,5)
    for j,t in enumerate(angles(16)):
        normal=V((sin(t),-cos(t),0))
        if j%2:
            p.loft([[at(a,z,r) for a in arc(t-.069,t+.069,7)] for z,r in
                    [(1049,2),(1053,9),(1109,9),(1113,1)]],steel,False,False)
        p.rivet(at(t,1081,9 if j%2 else 4),normal,4.4 if j%2 else 3)
    for t in (0,pi):
        p.loft([[at(t+a,z,r) for a in arc(-.195,.195,24)] for z,r in
             [(1040,4),(1044,12),(1047,15),(1115,15),(1118,12),(1122,4)]],[steel,silver,steel,silver,steel],False,False)
        for d,s in sides:p.rivet(at(t+.144*d,1081,16),V((sin(t),-cos(t),0)),3.8)
    p.star((0,-170,1068),-1,22)
    # A short rear guard bridges the two independently animated tassets.
    def bridge(u,t,dr=0):
        return V((78*u*(1-.167*t),164-7*u*u+dr+3*sin(t*pi),1086-111*t+24*u*u*t))
    p.loft([[bridge(u,t) for u in arc(-1,1,32)] for t in (.0,.21,.36,.74,.94,1)],
           [steel,black,weave,steel,silver],False,False)
    for d,s in sides:
        p.tube([bridge(d,t) for t in arc(.11,1,32)],2.68,steel)
        for v in (.45,.87):p.rivet(bridge(d*.82,v,1),Y,3.55)
    for z,depth in [(1040,2),(1019,4),(1003,2)]:
        p.tube([(x,167+depth,z+.004*x*x) for x in arc(-47,47,20)],2.4,steel)
    p.done('Girdle • cordovan and steel','pelvis')


def sabaton(d,s):
    p=Part()
    def pt(x,y,z):
        return V((d*(180+x*.991-y*.123),12+y*.991+x*.123,z))
    def sole(t,z,dr):
        sn,cs=sin(t),cos(t)
        return pt((69+dr+6*cs)*np.sign(sn)*abs(sn)**.57,-60-(156+dr)*np.sign(cs)*abs(cs)**.55,z)
    p.loft([[sole(t,z,r) for t in angles(104)] for z,r in
        [(6,-6),(10,0),(24,1),(29,0),(33,-2),(40,-3),(46,-6)]],[black,black,black,steel,black,steel])
    for j in range(15):
        y=-204+20*j
        w=67*max(.03,1-abs((y+60)/158)**3.7)**.32
        for h in (-1,1):
            p.loft([[pt(h*x,y+off+5*x/w,z) for x,off in [(2,-7),(w,-7),(w,7),(2,7)]]
                   for z in (0,14)],black)
    for k in range(38):
        p.tube([sole(tau*k/38,z,1) for z in (10,15,22)],1.8,black)
    # Overlapping instep lames, with a single continuous liner.
    def shoe(t,q,dr=0):
        w=np.interp(q,[-220,-211,-195,-167,-95,-43,-5,63,88],[22,49,62,68,69,63,61,57,42])
        h=np.interp(q,[-220,-211,-195,-167,-95,-43,-5,63,88],[49,63,77,84,113,145,158,116,86])
        return pt((w+dr)*sin(t),q,38+(h-38+dr)*max(0,cos(t))**.69)
    p.loft([[shoe(t,y) for t in arc(-1.57,1.57,38)] for y in arc(-217,35,42)],weave)
    for j,(a,b) in enumerate([(-220,-169),(-176,-129),(-137,-89),(-97,-56),(-66,-23),(-34,10)]):
        def lam(t,v,dr=0):
            q=a+(b-a)*v+13*sin(t)**2
            return shoe(t,q,dr+3+6*(1-v))
        rows=[[lam(t,v) for t in arc(-1.545,1.545,44)] for v in arc(0,1,10)]
        p.loft(rows,iv,False,False)
        p.loft([rows[0],[lam(t,0,-5) for t in arc(-1.545,1.545,44)]],steel,False,False)
        p.tube(rows[0],2.19,silver)
        p.tube([lam(t,.089,.66) for t in arc(-1.54,1.54,36)],1.16,steel)
        for h in (-1,1):p.rivet(lam(1.23*h,.3),V((h*d,-.12,.42)),2.2)
    p.loft([[pt((54+dr)*np.sign(sin(t))*abs(sin(t))**.7,y,43+(23+dr)*np.sign(cos(t))*abs(cos(t))**.78)
             for t in angles(56)] for y,dr in [(-224,-9),(-220,-2),(-212,1),(-198,0)]],[steel,silver,iv])
    # Heel cup, ankle bellows and lateral joint covers.
    def boot(t,z,w,r):return pt(w*sin(t),9-r*cos(t),z)
    p.loft([[boot(t,*row) for t in angles(72)] for row in
            [(38,54,67),(61,52,67),(84,52,63),(119,53,62),(190,55,59)]],black)
    for z in range(112,178,10):
        loop(p,[boot(t,z,61,69-(z-112)*.14) for t in angles(72)],3.17,weave)
    def heel(t,v,dr=0):
        return boot(t,35+v*(65+24*sin(t)**2),67+dr-3*v,88+dr-5*v)
    p.loft([[heel(t,v) for t in arc(1.28,5.003,48)] for v in (.01,.1,.85,.92,1)],[steel,iv,iv,silver],False,False)
    for v in (.13,.87,1):
        p.tube([heel(t,v) for t in arc(1.28,5.003,48)],1.84,silver)
    for h in (-1,1):
        for t in (2.14,2.77):p.rivet(heel(pi+h*(pi-t),.48),V((h*d*sin(t),-cos(t),0)),3.1)
        for j,m in enumerate([steel,silver,steel]):
            p.disc(pt(h*(61+5*j),6,130),X*d,36-6*j,10,m)
        p.rivet(pt(h*77,6,130),X*d*h,8)
    o=p.done('Sabaton'+s,'foot'+s)
    blend(o,'foot'+s,'toe'+s,lambda v:(-.093-v.y)*15.8)

def breeches(d,s):
    p=Part()
    def at(t,v,dr=0):
        z=550+v*429
        w=68+39*sin(1.78*v)-5*cos(v*6)
        r=82+43*sin(1.76*v)
        crease=4.25*sin(37*v+3.8*cos(t-.9)+sin(7*t+10*v))+2.34*sin(72*v+3*cos(t+.6)+sin(4*t-12*v))
        crease*=(.25+.74*abs(cos(3.6*v)))*(.46+.54*max(0,-cos(t)))
        return V((d*(170-35*v+(w+dr+crease)*sin(t)),10+6*v-(r+dr+crease)*cos(t),z))
    p.loft([[at(t,v) for t in angles(80)] for v in arc(0,1,126)],weave)
    for t in (2.22,3.92):
        for off in (0,.047):p.tube([at(t+off,v,1) for v in arc(.064,.979,126)],1.38,black)
    p.done('Arming breeches'+s,'thigh'+s)

def build():
    cover_source()
    tabard()
    belt()
    for d,s in sides:
        sabaton(d,s)
        breeches(d,s)
        gauntlet(d,s)


def gauntlet(d,s):
    p=Part()
    # Four gloved fingers. Taper each successive plate toward the fingertip.
    for j in range(4):
        if d==1:
            k=V((148-12.3*j,-376+2.3*j,1170-13*j))
            tip=V((125-12*j,-367+2*j,1193-13.35*j))
        else:
            k=V((-63-9.4*j,-317+3*j,1174+15*j))
            tip=V((-35-9.3*j,-307+3*j,1188+15.3*j))
        axis=(tip-k).normalized()
        u=V((0,-1,0)).cross(axis).normalized()
        n=u.cross(axis).normalized()
        if n.y>0:n=-n
        def f(t):
            return k+axis*t+n*(6.5-.009*(t-9)**2-.034*max(0,t-24)**2)
        p.tube([f(t) for t in arc(-19,48,19)],8.98,black,14)
        for a,b,w in [(-18,-5,8.25),(-4,11,8.91),(12.6,29,8.57),(30.6,46,7.8)]:
            def ridge(t,ang,dr=0):
                v=(t-a)/(b-a)
                r=9.58+dr+.75*sin(pi*v)
                nn=(f(t+.01)-f(t-.01)).normalized()
                return f(t)+u*(w*sin(ang))+nn.cross(u).normalized()*(r*cos(ang)*np.sign(nn.cross(u).dot(n)))
            rows=[[ridge(t,angle) for angle in arc(-1.37,1.37,16)] for t in arc(a,b,10)]
            p.loft(rows,silver if a>-10 else steel,False,False)
            p.tube(rows[0],.93,steel)
            p.tube(rows[-1],.89,silver)
            for ang in [-1.34,1.34]:
                p.tube([ridge(t,ang) for t in arc(a,b,10)],.83,steel)
            if a<0:p.rivet(ridge(a+4,.02),n,1.75)
    # Graduated dorsal plates on a leather glove.
    base=V((175,-320,1127)) if d==1 else V((-121,-262,1167))
    across=V((.697,-.094,.712)) if d==1 else V((-.513,.156,.842))
    along=V((-.684,-.291,.659)) if d==1 else V((.799,-.366,.463))
    for j in range(3):
        def shell(u,v):
            return base+along*(5+17*j+v*21)+across*u*(38+4*v)-Y*(47-9*u*u-2*j+2*v)
        rows=[[shell(u,v) for u in arc(-1,1,28)] for v in arc(0,1,8)]
        p.loft(rows,silver,False,False)
        p.tube(rows[-1],1.66,steel)
        for v in (-.81,.81):p.rivet(shell(v,.65),-Y,2.1)
    p.done('Gauntlet'+s,'hand'+s)

