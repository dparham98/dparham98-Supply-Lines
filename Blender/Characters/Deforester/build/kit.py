"""Helmet pressings and articulated sleeves."""
from workshop import *

def helmet():
    # front peak high over the visible eye, lower flared ears and nape
    p=Part('Field helmet | rolled shell','head')
    n=96
    def basin(t,i):
        f=ease((cos(t)-.22)/.59)
        brim=1.745+.053*f-.013*max(0,-cos(t))
        a,b,z=[(.125,.151,brim),(.126,.153,brim+.005),(.121,.148,brim+.012),(.113,.131,brim+.031),(.111,.128,1.818+.012*f),(.109,.124,1.846),(.102,.117,1.871),(.087,.1,1.895),(.067,.078,1.909),(.042,.048,1.917),(.016,.019,1.92),(.003,.0035,1.921)][i]
        return V((a*sgnpow(sin(t),.91),-.011-b*sgnpow(cos(t),.91),z))
    def paint(i,j):
        t=(j+.5)*tau/n
        mid=(basin(t,i)+basin(t,i+1))*.5
        if i<2:return steel if i==0 else iron
        x=abs(mid.x)
        if i>=4 and (x<.038 or .043<x<.048):return team
        return iron
    rings=[[basin(t,i) for t in angles(n)] for i in range(12)]
    p.loft(rings,paint,caps=False)
    ob=p.done(1)
    bpy.context.view_layer.objects.active=ob
    bpy.ops.object.modifier_apply(modifier=ob.modifiers[0].name)
    bm=bmesh.new()
    bm.from_mesh(ob.data)
    for x in (-.052,-.046,-.04,.04,.046,.052):
        bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=.000002,plane_co=(x,0,0),plane_no=(1,0,0))
    for f in bm.faces:
        if f.material_index==p.m.index(steel): continue
        mid=f.calc_center_median()
        x=abs(mid.x)
        color=team if mid.z>1.819 and (x<.04 or .046<x<.052) else iron
        f.material_index=p.m.index(color)
    bm.to_mesh(ob.data)
    bm.free()
    mod=ob.modifiers.new('Pressed shell','SOLIDIFY')
    mod.thickness=.005
    mod.offset=-1
    p=Part('Field helmet | liner, rim and fittings','head')
    p.tube(rings[0],.0035,steel,8,closed=True)
    p.tube([basin(t,0)+V((-.007*sin(t),.007*cos(t),.001)) for t in angles(n)],.0055,hide,8,closed=True)
    for s in (-1,1):
        for t in [1.28,2.16,2.77]:
            v=basin(t*s,4)
            normal=V((s*sin(t),-cos(t),.14)).normalized()
            stud(p,v,normal,.007,steel)
        for t in [1.55,1.69]:
            v=basin(t*s,5)
            u=V((s*sin(t),-cos(t),.22)).normalized()
            p.cyl(v-u*.004,v+u*.003,.0065,steel)
            p.cyl(v+u*.002,v+u*.0035,.004,black)
        nrm=X*s
        pt=V((s*.092,-.002,1.727))
        for r,offset,m in [(.042,.007,rubber),(.034,.012,iron),(.027,.0145,steel),(.022,.016,black),(.018,.018,iron)]:
            p.cyl(pt-nrm*.004,pt+nrm*offset,r,m,24)
        for i in range(-2,3):
            p.box(pt+nrm*.019+Z*i*.0055,(.003,.024-.002*abs(i),.0023),steel)
        p.tube(bezier((s*.09,-.008,1.694),(s*.086,-.014,1.643),(s*.077,.057,1.666),(s*.069,.064,1.584)),.007,rubber)
        p.tube(bezier((s*.098,.009,1.704),(s*.103,.047,1.656),(s*.084,.088,1.675),(s*.079,.08,1.603)),.0038,oxide)
    p.done()

def sleeve(side):
    s=1 if side=='L' else -1
    bone='upper_arm.'+side
    def wt(v):
        if v.z>1.368:
            return mix('clavicle.'+side,bone,ease((abs(v.x)-.153)/.15)*.64+.23)
        return mix(bone,'forearm.'+side,ease((1.226-v.z)/.144))
    p=Part('Sleeve | upper.'+side,wt)
    rows=[(1.102,.316,.064,.066),(1.123,.315,.068,.072),(1.147,.315,.073,.079),(1.169,.311,.072,.074),(1.21,.304,.068,.068),(1.29,.289,.077,.081),(1.364,.268,.087,.094),(1.419,.239,.097,.105),(1.468,.228,.09,.1),(1.502,.222,.077,.077),(1.522,.223,.048,.054),(1.53,.225,.015,.017)]
    def section(t,z,r=0):
        x,a,b=profile(rows,z)
        wrinkle=sin(z*118+cos(t)*3+1.3*sin(3*t+z*8))*.008*exp(-((z-1.198)/.096)**2)
        d=wrinkle+.004*sin(t*6+9*z)+.002*sin(t*11-z*6)+r
        return V((s*(x+(a+d)*sin(t)),-.004-(b+d)*cos(t),z))
    p.loft([[section(t,z) for t in angles(36)] for z in path(1.103,1.53,34)],cloth)
    p.done(1)
    p=Part('Sleeve | seams.'+side,wt)
    for t in (1.38,2.12):
        p.tube([section(t,z,.001) for z in path(1.115,1.42,31)],.0019,welt,6)
    for k,z in enumerate([1.25,1.313]):
        p.tube([section(t,z,.005) for t in angles(40)],.003,hide,8,closed=True)
    p.loft([[section(t,z,.005) for t in angles(40)] for z in path(1.25,1.313,8)],hide,caps=False)
    p.box((s*.375,-.003,1.282),(.013,.078,.051),steel,.005,rot(Y,-s*13))
    p.box((s*.382,-.003,1.282),(.007,.062,.037),black,.003,rot(Y,-s*13))
    for i in [-1,0,1]:
        p.box((s*.387,i*.016,1.282),(.004,.008,.025),team,.001,rot(Y,-s*13))
    p.done()
    # Deep double-wall shoulder saddle, bridge sewn to the harness.
    def capwt(v):return mix('clavicle.'+side,'pauldron.'+side,.23+.77*ease((abs(v.x)-.13)/.106))
    p=Part('Pauldron | team enamel.'+side,capwt)
    def saddle(t,u,d=0):
        x=.137+.222*t-.014*u*u
        z=1.565-.025*t-.107*t**4-.074*u*u+.02*sin(pi*t)+d
        return V((s*(x+d*t),u*(.108+.021*sin(pi*t)+d),z))
    grid=path(-1,1,20)
    p.loft([[saddle(t,u) for u in grid] for t in path(0,1,16)],lambda i,j:iron if i in [0,15] or j in [0,19] else team,caps=False,close=False)
    ob=p.done(1)
    so=ob.modifiers.new('Enamel plate','SOLIDIFY')
    so.thickness=.012
    so.offset=0
    p=Part('Pauldron | rolled trim.'+side,capwt)
    for t in (0,1):p.tube([saddle(t,u,.002) for u in grid],.0049,steel)
    for u in [-1,1]:
        p.tube([saddle(t,u,.002) for t in path(0,1,20)],.0047,steel)
        for t in [.16,.86]:
            stud(p,saddle(t,.78*u,.0035),(s*t*t,u,1),.0076,gold)
    p.done()
    if s<0:return
    p=Part('Sleeve | wrist.'+side,wt)
    def cuff(t,z,d=0):
        r=.055+.018*ease((z-.896)/.19)+d+.007*sin(95*z+3*sin(t)+.7*cos(4*t))*exp(-((z-1.055)/.092)**2)
        return V((.315+r*cos(t),-.01+r*1.14*sin(t),z))
    p.loft([[cuff(t,z) for t in angles(32)] for z in path(.868,1.17,30)],cloth)
    p.done(1)
    p=Part('Gauntlet | fastening','forearm.L')
    p.loft([[cuff(t,z,.006) for t in angles(32)] for z in path(.881,.966,12)],hide)
    for z in [.884,.949,.965]:
        p.tube([cuff(t,z,.006) for t in angles(32)],.003,edge,8,closed=True)
    for i in range(3):stud(p,cuff(-.65,.897+.022*i,.007),(.8,-.6,0),.009,gold)
    p.done()

def build():
    helmet()
    for side in ['L','R']:sleeve(side)
