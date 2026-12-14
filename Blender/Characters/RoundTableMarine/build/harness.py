from atelier import *

def sallet():
    p=Part()
    # Flared nape drops behind the cheek hinges. The crown band follows the dome.
    def shell(t,v,dr=0):
        fall=1/(1+exp(16*(cos(t)-.14)))
        a=v*pi/2
        return V(((112*cos(a)+dr)*sin(t),7-(142*cos(a)+dr)*cos(t)+fall*2*(1-v)**3,
                  1805+94*sin(a)-fall*119*(1-v)**2.1))
    p.loft([[shell(t,v) for t in angles(112)] for v in arc(0,.998,32)],iv,False)
    p.loft([[shell(t,0,dr)+Z*dz for t in angles(112)] for dr,dz in
            [(0,3),(0,-2),(-5,-4),(-13,-3),(-14,6),(-14,22)]],[iv,gold,gold,steel,black],False)
    for a in (0,pi):
        band=[]
        for v in arc(0,.999,40):
            r=123*cos(v*pi/2)
            w=np.arcsin(min(.999,19/r))
            band.append([shell(t,v)+V((sin(t)*cos(pi*v/2),-cos(t)*cos(pi*v/2),sin(pi*v/2)))*.85
                         for t in arc(a-w,a+w,16)])
        p.loft(band,blue,False,False)
        for i in (0,-1):p.tube([row[i] for row in band],1.35,gold)
    for d,s in sides:
        for rad,off,width,m in [(34,109,14,steel),(31,117,10,iv),(25,123,5,silver),
                                (19,126,5,steel),(17,129,4,silver),(7,132,5,gold)]:
            p.disc((d*off,0,1785),d*X,rad,width,m,64,1.7)
        p.rivet((135*d,0,1785),d*X,5)
        # Flush cheek guard and trailing hinge seam.
        for a,dr,r,m in [(1.415,0,3.2,steel),(1.462,1,1.47,silver)]:
            p.tube([V((d*(106+dr+2*cos(t*pi)),-30+19*t,1770-t*76)) for t in arc(0,1,26)],r,m)
        for a in (1.88,2.48):
            p.tube([shell(d*(a+.15*v),v,.73) for v in arc(.136,.418,20)],.75,silver)
        p.tube([shell(t*d,.58+.122*sin((t-1.33)*2),1) for t in arc(1.36,pi-.21,60)],1.46,iv)
        for t in angles(8):
            p.rivet((122*d,28*cos(t),1785+28*sin(t)),d*X,1.65)
        for t in [1.99,2.49]:
            p.tube([shell(d*(t-.28*v),v,1) for v in arc(.008,.84,50)],1.06,silver)
        for a in (1.57,1.98,2.5,2.8):
            p.rivet(shell(d*a,.044,1),V((d*sin(a),-cos(a),.21)),1.6)
        for v in [.12,.43]:
            p.tube([shell(t*d,v,1) for t in arc(1.69,pi-.23,48)],1,gold if v==.17 else silver)
        p.tube([shell(d*(1.21+.08*sin(v*pi)),v,1) for v in arc(.12,.83,40)],1.15,gold)
        p.tube([shell(d*t,.016,1) for t in arc(1.45,pi,60)],1.5,silver)
        p.tube([shell(d*t,0,-6)-Z*3 for t in arc(1.24,pi,54)],3.5,black)
        for i in range(70):
            a=d*(1.82+i*.019)
            p.tube([V(((83+3*t)*sin(a+.035*t),4-(92-9*t)*cos(a+.035*t),1708-(31+2.12*sin(i*.85)+2.18*sin(i*.47)+1.5*sin(i*2.86))*t))
                    for t in arc(0,1,7)],[6,6,5,5,4,3.4,2,.52],black,6)
        p.ball((d*95,5,1746),(15,47,54),black,36)
        p.disc((d*96,3,1746),X,49,17,weave)
    p.done('Sallet • swept nape','head','04 • Sallet')
    # Pierced brow and rolled borders around individual recesses.
    p=Part()
    def visor(t,v,dr=0):
        return V(((124-16*v+dr)*sin(t),-(159-24*v+dr)*cos(t),
                  1798+55*v-5*abs(sin(t))-17*(abs(t)/1.55)**5))
    def web(t0,t1,low,high):
        rows=[]
        for a in arc(t0,t1,max(3,int(55*(t1-t0)))):
            rows.append([visor(a,v,dr) for v,dr in [(low,-6),(low,-.7),(low+.018,0),(high-.018,0),
                                                     (high,-.7),(high,-6)]])
        p.loft(rows,iv)
    u=-1.55
    for center in sorted([d*(.135+.228*i) for d,s in sides for i in range(6)]):
        v=center-.037
        web(u,v,0,1)
        web(v,v+.074,0,.17)
        web(v,v+.074,.815,1)
        for x in (v,v+.074):
            p.tube([visor(x,y,.05) for y in (.21,.775)],.78,iv)
            for y,sign in ((.17,1),(.815,-1)):
                p.loft([[visor(x+(.018 if x==v else -.018)*a,y+sign*.044*b,r)
                         for a,b in [(0,0),(1,0),(.43,.14),(.11,.51),(0,1)]]
                        for r in (-6,-.71,.06)],iv)
        u=v+.074
    web(u,1.55,0,1)
    for v,r,m in [(0,3,gold),(.07,.78,pale),(.975,1.45,gold)]:
        p.tube([visor(t,v) for t in arc(-1.55,1.55,130)],r,m,12)
    p.loft([[visor(t,v,-8) for t in arc(-1.55,1.55,120)] for v in (0,.5,1)],black,False,False)
    for d,s in sides:
        p.rivet(visor(1.43*d,.51),d*X,4)
        for t in [.235,.467,.695,.918,1.15]:
            p.rivet(visor(t*d,.905),V((sin(t)*d,-cos(t),.22)),1.21)
    o=p.done('Raised visor • twelve slots','head','04 • Sallet')
    o.data.set_sharp_from_angle(angle=.82)

def collar():
    p=Part()
    # High-cut arming doublet. A small peek of the neck under the jaw.
    skin=mat('Collar • neck',(.246,.116,.075),0,.55,.35,1300)
    p.loft([oval(*q) for q in [(81,77,1540,8),(75,72,1608,9),(71,70,1642,8),
                               (69,68,1670,9),(63,62,1702,9),(57,61,1725,10)]],skin)
    def hem(t,v):
        r=103-23*v+2*sin(6*t+v*2.3)+.85*sin(19*t+v*6)+.4*cos(41*t)
        return V((r*sin(t),5-(r+4)*cos(t),1564+v*(72-8*cos(t)-9*max(0,cos(t))**21)))
    p.loft([[hem(t,v) for t in angles(144)] for v in arc(0,1,21)],weave,False)
    loop(p,[hem(t,1) for t in angles(144)],3,black)
    loop(p,[hem(t,.93) for t in angles(144)],1,steel)
    for d,s in sides:
        p.tube([hem(d*(.07+.082*v*v),v) for v in arc(.25,1,18)],2,black)
    p.done('Neck • pressure seal','neck')
    p=Part()
    def at(t,v,dr=0):
        r=134-5*sin(v*pi)-6*v+dr
        return V((r*sin(t),-(r+9)*cos(t),1538+v*75-9*cos(t)))
    p.loft([[at(t,v) for t in angles(128)] for v in arc(0,1,12)]+
           [[at(t,1,-7) for t in angles(128)],[at(t,.14,-7) for t in angles(128)]],[iv]*12+[gold,steel],False)
    for v,r,m in [(.04,3.6,iv),(.145,1.2,silver),(.84,.9,darkgold),(.89,1,pale),(1,2.3,gold)]:
        loop(p,[at(t,v) for t in angles(128)],r,m,10)
    for k in range(20):
        a=k*tau/20
        p.rivet(at(a,.15),V((sin(a),-cos(a),0)),2)
        for sign in [1,-1]:
            pts=[]
            for t in arc(0,1,38):
                r=1-t*.89
                pts.append(at(a+.158+sign*.145*r*cos(t*7.8),.48+sign*.293*r*sin(t*7.8),.4))
            p.tube(pts,.93,silver,6)
            p.tube([q+Z*1.23 for q in pts],.53,iv,6)
    p.loft([oval(160,118,1493),oval(154,135,1520),oval(138,145,1531),oval(131,139,1556)],
           [iv,iv,iv],False)
    def bevel(t,off=0):
        return V(((152+off)*sin(t),-(145+off)*cos(t),1523-8*cos(t)+12*sin(t)**2))
    loop(p,[bevel(t,1) for t in angles(128)],2,silver)
    for t in angles(30):p.rivet(bevel(t,2),V((sin(t),-cos(t),.62)),2.62)
    p.done('Gorget • running scroll','spine.03')


def cuirass():
    p=Part()
    # Cross-sections of the laminated cuirass, keeled at the centre front.
    def section(t,w,r,z,d=0):
        return V(((w+d)*sin(t),9-(r+d)*cos(t)-12*max(0,cos(t))**16,z+(30+max(0,1340-z)*.32)*abs(sin(t))**1.6))
    rings=[(149,139,1210),(155,153,1220),(178,165,1300),(212,181,1394),
           (219,179,1423),(221,164,1452),(212,146,1481),(185,130,1502),(134,123,1521)]
    def row(k,d=0):return [section(t,*rings[k],d) for t in angles(104)]
    p.loft([row(k) for k in range(len(rings))]+[row(-1,-10),row(-2,-15)],iv,False)
    for k,m,r in [(0,steel,5),(1,gold,2),(4,gold,3),(7,silver,1.7),(8,iv,1)]:
        loop(p,row(k),r,m)
    def interpolate(t,k,dr=0):
        i=min(int(k),len(rings)-2)
        return section(t,*rings[i],dr).lerp(section(t,*rings[i+1],dr),k-i)
    # Keel and sculpted bevels running continuously into the raised yoke.
    p.tube([section(0,*q,.89) for q in rings[:5]],2.2,iv)
    loop(p,row(4,-.2),5,darkgold)
    loop(p,row(4,2.8),3.4,gold)
    for d,s in sides:
        for ang,bend,m1,m2 in [(.15,.398,iv,silver),(.44,.39,iv,silver),(.753,.36,silver,steel)]:
            path=[]
            for j in arc(0,1,30):
                k=.24+j*3.62
                w=ang+bend*(.66*j+.34*j**5)
                path.append([interpolate(d*(w+a),k,dr) for a,dr in [(-.061,.12),(-.022,2.6),(0,3.2),(.009,2.6),(.019,.07)]])
            p.loft(path,m1,False,False)
            p.tube([r[3] for r in path],.95,m2)
        for k in (6.73,6.86):
            p.tube([interpolate(d*t,k,.45) for t in arc(.001,.95,28)],1.5,silver if k<6.8 else pale)
        for t in (.22,.46,.72):
            p.rivet(interpolate(t*d,6.94,1.8),(d*sin(t),-cos(t),.55),2.4)
        a=section(.89*d,*rings[4],2)
        p.tube([a,section(.96*d,*rings[5],2),section(1.08*d,*rings[6],4),
                section(1.3*d,*rings[7],7),V((176*d,54,1532))],11,steel,12,.55)
        for w,r,l,m in [(0,22,9,darkgold),(5,19,7,pale),(10,15,5,blue)]:
            norm=V((d*.72,-.66,.25))
            p.disc(a+norm*w,norm,r,l,m,5)
        for k in (1,2,3,5,6):
            t=(.94+.17*max(0,4-k))*d
            p.rivet(section(t,*rings[k],2),(sin(t),-cos(t),.2),3.5)
        # Axillary seals bridge the clavicle to the sleeve.
        p.ball((206*d,7,1452),(81,113,85),weave,40)
        p.disc((d*228,0,1458),d*X,96,28,black)
    p.star((0,-183,1423),-1,29)
    p.done('Cuirass • star of the Table','spine.03')
    p=Part()
    for j in range(4):
        w=158+j*4
        z=1105+44*j
        rings=[oval(w-8,129,z+1),oval(w,142+j*3,z+7),oval(w+1,141+j*3,z+13),oval(w,136+j*3,z+66)]
        for row in rings:
            for v in row:v.z+=27*(v.x/w)**2
        p.loft(rings,[steel,iv,iv],False)
        loop(p,rings[1],1.8,gold)
        for t in angles(18):p.rivet(rings[2][int(80*t/tau)],V((sin(t),-cos(t),0)),2.93)
    p.done('Plackart • sliding bands','spine.02')
    p=Part()

def backpack():
    p=Part()
    def case(w,r,z):
        return [V((w*np.sign(sin(t))*abs(sin(t))**.35,207-r*np.sign(cos(t))*abs(cos(t))**.35,z))
                for t in angles(64)]
    p.loft([case(*q) for q in [(105,70,1201),(124,77,1211),(132,82,1234),(132,82,1486),
                                      (123,77,1518),(91,70,1535)]],[steel,silver,iv,iv,silver])
    for z in (1235,1250,1470,1485):
        loop(p,case(133,83,z),2.5,gold if z in (1235,1485) else silver)
    for d,s in sides:
        cx=111*d
        p.loft([oval(r,r,z,214,cx,48) for r,z in [(31,1187),(37,1194),(37,1224),(48,1235),(49,1449),
                 (52,1453),(52,1470),(48,1475),(47,1502),(38,1518)]],
                 [steel,silver,steel,iv,gold,gold,silver,iv,iv])
        for z in range(1195,1223,6):
            loop(p,oval(38,38,z,214,cx,48),1.4,steel)
        for j in range(8):
            p.tube([(d*97,282,1284+j*12),(d*121,275,1284+j*12),(d*141,259,1284+j*12)],3,steel)
    # Eight rays on a recessed rectangular field.
    def panel(w,y,z,h,depth,m,b=4):
        def rim(r,dy):
            return [(sx*(w-r-ax),y+dy,z+sz*(h-r-az))
                   for sx,sz in ((1,1),(-1,1),(-1,-1),(1,-1))
                   for ax,az in ([(0,b),(b,0)] if sx==sz else [(b,0),(0,b)])]
        p.loft([rim(b,-depth),rim(0,-depth+b),rim(0,-b),rim(b,0)],m)
    panel(89,304,1358,129,22,iv,5)
    panel(71,311,1358,97,16,darkgold)
    panel(68,315,1358,94,11,pale,3)
    panel(62,317,1358,88,10,blue,2)
    panel(61,292,1510,17,28,steel)
    panel(51,295,1510,11,8,black,2)
    panel(35,307,1471,9,8,silver,2)
    a=len(p.v)
    p.v.append(V((0,330,1358)))
    for j,t in enumerate(angles(16)):
        r=(.96 if j%4==0 else .72 if j%2==0 else .223)
        p.v.append(V((sin(t)*50*r,318,1358+cos(t)*67*r)))
    for j in range(16):p.face((a,a+1+j,a+1+(j+1)%16),gold if j%2 else pale)
    for d,s in sides:
        for z in (1249,1272,1443,1467):
            p.rivet((78*d,304,z),Y,2.6)
        p.tube([(d*86,289,1230),(d*86,289,1479),(d*78,282,1515)],4,silver)
        x=d*116
        p.loft([oval(r,r,z,240,x,60) for r,z in [(32,1180),(34,1183),(35,1214),(46,1224),
            (48,1234),(48,1395),(50,1402),(50,1414),(47,1419),(46,1468),(40,1480)]],
            [silver,steel,silver,gold,iv,silver,gold,pale,iv,silver])
        for z in (1190,1196,1202,1237,1314,1396):
            r=49 if z>1220 else 36
            loop(p,oval(r,r,z,240,x,60),1.66,silver)
        for j,(rad,m) in enumerate([(65,steel),(64,gold),(61,iv),(60,iv),(58,gold),(52,silver),(45,steel),(38,black),(32,steel)]):
            p.disc((d*(98+10*j),231,1461),d*X,rad,24 if j<4 else 12,m,64,2)
        for t in angles(12):
            p.rivet((d*154,231+49*cos(t),1461+49*sin(t)),d*X,2.3)
        for z in (1269,1293):
            p.disc((d*161,240,z),X*d,13,9,steel,20)
            p.rivet((d*167,240,z),X*d,7)
        for z in (1264,1369,1385):p.rivet((x,288,z),Y,2.3)
        p.tube([(d*70,212,1526),(d*70,234,1542),(d*70,251,1541),(d*70,268,1527)],7,gold)
        # A pair of tension bands returning to the waist behind the pack.
        def strap(t,a):
            return V((d*(128+27*t-19*t*t+a*14),105+31*sin(t*pi)-49*t+a*(-15),1361-247*t))
        p.loft([[strap(t,a) for a in arc(-1,1,8)] for t in arc(0,1,38)],weave,False,False)
        for a in (-1,1):
            p.tube([strap(t,a) for t in arc(0,1,38)],2,steel)
        for z in (1287,1360):
            p.disc((d*142,276,z),V((d*.62,.84,0)),12,7,steel)
            p.rivet((d*145,280,z),V((d*.62,.84,0)),6)
    p.done('Life support • paired cells','spine.03')

def dragon(d,s):
    # Local +Y sweeps back, muzzle points forward and slightly outboard.
    p=Part()
    def cap(t,v,dr=0):
        a=v*(1.647+.31*abs(sin(t))-.256*cos(t)+.31*abs(sin(2*t))**2)
        return V(((133+dr)*sin(a)*sin(t),-(152+dr)*sin(a)*cos(t),(122+dr)*cos(a)))
    p.loft([[cap(t,v) for t in angles(96)] for v in arc(.005,1,26)]+
           [[cap(t,1,-8) for t in angles(96)],[cap(t,.73,-10) for t in angles(96)]],
           [blue]*26+[gold,steel],False)
    for v,r,m in [(1,4.2,pale),(.967,6,gold),(.922,1.9,pale),(.897,1.1,gold),(.449,2,gold)]:
        loop(p,[cap(t,v,1) for t in angles(96)],r,m)
    for k in range(44):
        a=k*tau/44
        p.tube([cap(a+.13*j,.93+.017*sin(j*tau),2) for j in arc(0,1,12)],1.05,pale,6)
    for h in (-1,1):
        path=[cap(h*(.41+2.3*v),.34+.139*sin(v*pi),1) for v in arc(0,1,60)]
        p.tube(path,[1.8+4.7*sin(pi*t) for t in arc(0,1,60)],gold,10)
        for i in range(10):
            a=h*(1.61+i*.108)
            p.tube([cap(a+h*.69*v,.22+.202*v,1) for v in arc(0,1,14)],1.55,gold)
    # Tiered scalloped lames peeking from the outer edge.
    for j in range(3):
        for k in range(6):
            t=.669+k*.383+(j%2)*.125
            def scale(u,v,dr=0):
                a=t+u*.214
                r=129-6.1*j-6*v+5.5*(1-u*u)+dr
                return V((r*sin(a),-1.175*r*cos(a),-41-j*27-v*(47-17*u*u)+19*cos(a)))
            rows=[[scale(u,v) for u in arc(-1,1,14)] for v in [0,.26,.53,.94,1]]
            p.loft(rows,[darkgold,gold,gold,pale],False,False)
            p.tube(rows[-1],1.77,darkgold)
            p.tube([scale(u,.94,.5) for u in arc(-1,1,14)],1.15,pale)
            for h in (-1,1):
                p.tube([scale(h*(1-v)**.8*.84,v,1) for v in arc(.1,.94,11)],.71,pale)
                p.tube([scale(h*(1-v)**.8*.64,v,1) for v in arc(.12,.9,11)],.69,darkgold)
            p.tube([row[7] for row in rows],[.6,1.4,2,1,.1],pale)
    # Tapered skull and extended snout.
    skull=len(p.v)
    profiles=[(-195,7,6,2),(-192,24,11,7),(-181,30,17,18),(-161,31,20,35),
              (-131,33,24,52),(-113,49,27,65),(-95,63,32,75),(-69,68,35,84),
              (-45,63,30,96),(-13,45,23,109),(22,17,14,116)]
    p.loft([[(w*sin(t),y,z+r*cos(t)) for t in angles(52)] for y,w,r,z in profiles],gold)
    p.tube([(0,y-1,z+r) for y,w,r,z in profiles],[.5,2,3,4,5,6,8,8,6,5,.4],pale,10)
    # Ridge plates down the forehead, with engraved central keels.
    for j in range(4):
        y=-128+j*19
        z=[79,96,111,122][j]
        for h in (-1,1):
            p.tube([(0,y-10,z-6),(h*13,y,z),(h*22,y+13,z+1)],[1,4,.2],pale,8)
    for h in (-1,1):
        def mirror(pts):return [(h*x,y,z) for x,y,z in pts]
        def horn(pts,r,m=gold):
            path=cubic(mirror(pts),26)
            p.tube(path,[r*(1-t)**1.11+.23 for t in arc(0,1,26)],m,16)
            return path
        path=horn([(38,-49,104),(67,-3,152),(92,74,173),(93,149,134)],21)
        for i in range(2,17,3):
            p.disc(path[i],path[i+1]-path[i],21.8*(1-i/26)**1.11,1.6,pale,24)
        horn([(27,-35,109),(40,-9,135),(47,34,163),(54,90,154)],13,pale)
        for k in range(3):
            horn([(53,-82,93-15*k),(80,-58,114-17*k),(96,-29,120-21*k),
                  (109,15-12*k,119-24*k)],14-k*2)
        # Recessed orbit and brow, glass cabochon, tapered jaw and nostril.
        rot=Matrix.Rotation(-h*.68,3,'Z')@Matrix.Rotation(h*-.3,3,'Y')
        for x,y,z,sz,m in [(46,-114,76,(11,22,12),darkgold),(48,-116,76,(9,18,9),steel),
                            (50,-118,76,(8,11,7),sapphire),(54,-124,78,(2,2,2),pale)]:
            p.ball((h*x,y,z),sz,m,24,rot)
        p.tube(cubic(mirror([(24,-142,66),(44,-107,91),(83,-90,103),(89,-39,131)]),20),
               [.6+10*sin(pi*t)**.74 for t in arc(0,1,20)],pale,12)
        p.tube(cubic(mirror([(23,-157,46),(62,-113,40),(78,-74,68),(94,-61,89)]),18),
               [.45+7*sin(pi*t) for t in arc(0,1,18)],pale,10)
        # Chased cheek planes carry the orbital setting into the wing.
        rows=[]
        for t in arc(0,1,34):
            a=cubic(mirror([(23,-157,46),(62,-113,40),(78,-74,68),(94,-61,89)]),34)[len(rows)]
            b=cubic(mirror([(21,-151,57),(51,-117,72),(63,-99,95),(67,-50,104)]),34)[len(rows)]
            rows.append([a.lerp(b,v)+X*h*4.5*sin(v*pi) for v in arc(0,1,10)])
        p.loft(rows,gold,False,False)
        for n in (1,4,7):
            p.tube([r[n]+X*h*.4 for r in rows],1.11,darkgold)
        p.ball((h*19,-188,20),(6,5,8),darkgold,16,rot)
        p.ball((h*19,-191,21),(4,4,5),black,16)
        for off,m,r in [(0,black,4),(-6,gold,4.7),(-10,pale,1.4)]:
            p.tube(cubic(mirror([(0,-196,-1+off),(32,-196,-6+off),(32,-162,12+off),
                                   (47,-107,46+off)])),r,m)
        # Pierced jaw, curved fangs and a chased edge on each swept cheek.
        for j in range(8):
            t=.07+.097*j
            a=cubic(mirror([(0,-196,0),(32,-196,-5),(32,-162,13),(47,-107,47)]),100)[round(100*t)]
            p.tube([a+Z*2.4,a,a-Z*(3.3+2.7*(j==3))+Y*1.5],[2.35,1.85,.22],pale,7)
        for j in range(3):
            path=cubic(mirror([(33,-145,46-j*8),(50,-126,49-j*6),(61,-99,72-j*7),(81,-75,83-j*8)]),18)
            p.tube(path,[.18+1.3*sin(t*pi) for t in arc(0,1,18)],darkgold,6)
        for j in range(4):
            k=9*j
            horn([(57,-68+k,85),(76,-41+k,99),(78,-19+k,102),(86,14+k,102)],10,darkgold if j==0 else gold)
    turn=Matrix.Rotation(.13,3,'Z')
    inward=Matrix.Rotation(-.268,3,'Z')
    for i,q in enumerate(p.v):
        v=turn@V(q)
        if i>=skull:
            v=inward@V(q)
            weight=exp(-((v.y+104)/92)**2)
            v.y-=12*weight
            v.z+=12*weight+13*max(0,-v.y/200)**2
        p.v[i]=(d*(273+v.x*.937),v.y-11,1459+v.z)
    p.done('Pendragon'+s,'pauldron'+s,'01 • Pendragon')

def build():
    cuirass()
    backpack()
    for d,s in sides:dragon(d,s)


def foundation():
    # Keep the existing lower harness and the bound pressure suit.
    o=bpy.data.objects['Armor']
    bm=bmesh.new()
    bm.from_mesh(o.data)
    layer=bm.verts.layers.deform.active
    remove=[]
    for f in bm.faces:
        weights=f.verts[0][layer]
        key=o.vertex_groups[max(weights.keys(),key=lambda k:weights[k])].name
        name=o.material_slots[f.material_index].name
        if ((key.startswith(('spine','upper_arm','forearm')) and name!='Flexible_Undersuit')
                or (key.startswith('shin') and name=='Flexible_Undersuit')
                or key.startswith(('cuisse','poleyn','tasset')) or
                (key.startswith('shin') and name in ('Ivory_Armor','Recessed_Steel'))):
            remove.append(f)
    bmesh.ops.delete(bm,geom=remove,context='FACES')
    bm.to_mesh(o.data)
    bm.free()
    for slot in o.material_slots:
        m={'Ivory_Armor':iv,'Heraldic_Brass':gold,'Recessed_Steel':steel,
           'Satin_Silver':silver,'Flexible_Undersuit':black,'Graphite_Gambeson':weave,
           'Charcoal_Arming_Breeches':weave}.get(slot.name)
        if m:slot.material=m
    bevel=o.modifiers.new('Rolled edges','BEVEL')
    bevel.width=.0025
    bevel.segments=3
    bevel.limit_method='ANGLE'
    bevel.angle_limit=.37
    bevel.use_clamp_overlap=True
    bevel.harden_normals=True
    o.modifiers.new('Plate normals','WEIGHTED_NORMAL')


def limbs(d,s):
    # Armour whose cross-sections follow the wrist and elbow axes at bind.
    for key,r0,r1 in [('upper_arm',85,70),('forearm',78,53)]:
        p=Part()
        bone=rig.data.bones[key+s]
        start,end=bone.head_local*1000,bone.tail_local*1000
        axis=(end-start).normalized()
        u=axis.cross(Y).normalized()
        v=u.cross(axis)
        def ring(t,extra=0):
            r=r0+(r1-r0)*t+extra
            return [start.lerp(end,t)+(u*sin(a)-v*cos(a))*r for a in angles(56)]
        p.loft([ring(t,-7) for t in (0,.18,.8,1)],weave)
        if key=='upper_arm':
            for j in range(3):
                def lam(a,v,dr=0):
                    t=.257+.198*j+.248*v-.079*abs(sin(a))**2+.035*cos(3*a+.19)
                    r=r0+(r1-r0)*t+dr+9*v+4*abs(sin(a))**2
                    return start.lerp(end,t)+(u*sin(a)-side*cos(a))*r
                side=v
                rows=[[lam(a,t) for a in angles(72)] for t in (.0,.13,.56,.945,1)]
                p.loft(rows,[steel,silver,silver,steel],False)
                loop(p,rows[-1],2.72,steel)
                loop(p,[lam(a,.912,1) for a in angles(72)],1.5,silver)
                for a in (1.21,4.52,.44,-.44):
                    p.rivet(lam(a,.704,1),u*sin(a)-side*cos(a),3.42)
                    p.tube([lam(a+.17*t,t,1) for t in arc(.1,.58,12)],1,silver)
        else:
            p.loft([ring(t,ex) for t,ex in [(.04,-8),(.15,1),(.25,7),(.39,6),(.79,0),(.94,3),(.97,0)]],
                   [steel,silver,iv,iv,iv,gold])
            for j in (0,1,2):
                loop(p,ring(.74+j*.082,3),2.4,gold if j==2 else silver)
            for i in range(6):
                a=i*tau/6
                def inset(t,b,dr):
                    rad=r0+(r1-r0)*t+float(np.interp(t,[.22,.29,.42,.737],[7,8,7,2]))+dr
                    return start.lerp(end,t)+(u*sin(a+b)-v*cos(a+b))*rad
                p.loft([[inset(t,b,dr) for b,dr in [(-.5,0),(-.43,2),(-.06,4),(0,5),(.06,4),(.43,2),(.5,0)]]
                          for t in arc(.262,.734,18)],iv,False,False)
                for b in (-.488,.488):p.tube([inset(t,b,1) for t in arc(.263,.734,22)],1.3,silver)
                for t in (.337,.674):p.rivet(inset(t,.38,3),u*sin(a+.38)-v*cos(a+.38),2.78)
            loop(p,ring(.259,9),2.7,silver)
            p.ball(start,(73,74,74),steel,28)
            for j,(r,m) in enumerate([(55,steel),(49,silver),(39,iv),(30,gold),(26,steel)]):
                p.disc(start+X*d*(61+j*4),X*d,r,9,m)
            for a in angles(6):p.rivet(start+X*d*82+(Y*sin(a)+Z*cos(a))*22,X*d,2.5)
        p.done('Vambrace'+s if key=='forearm' else 'Rerebrace'+s,key+s)
    for thigh in (True,False):
        p=Part()
        # Continuous profiles for the lower armours, including the posterior splints.
        dims=([(594,79,92),(625,91,101),(691,105,126),(800,122,144),(884,121,143),(964,106,133)]
              if thigh else [(136,68,78),(167,64,77),(230,63,79),(315,80,96),(388,91,105),(443,91,105),(516,81,92)])
        def pt(a,t,dr=0):
            z=dims[0][0]+(dims[-1][0]-dims[0][0])*t
            w,r=[float(np.interp(z,[q[0] for q in dims],[q[j] for q in dims])) for j in (1,2)]
            dz=0
            if thigh:
                cx=170-(z-560)*.078
                y=13
                dz=(33*abs(sin(a))**2+21*max(0,cos(a))**8)*(1-t)**2
            else:
                cx=170+(560-z)*.025
                y=10
                dz=(17*max(0,cos(a))**10-6*sin(a)**2)*(1-t)**4+17*cos(a)*t**4
            return V((d*(cx+(w+dr)*sin(a)),y-(r+dr)*cos(a)-9*max(0,cos(a))**14,z+dz))
        def plate(lo,hi,z0,z1,depth,m,border=steel):
            def at(a,t,dr=0):
                return pt(a,z0(a)+(z1(a)-z0(a))*t,depth+dr)
            ts=arc(lo,hi,60)
            rows=[[at(a,t) for a in ts] for t in arc(0,1,32)]
            p.loft(rows,m,False,False)
            for v in (0,1):
                face=[at(a,v) for a in ts]
                p.loft([face,[at(a,v,-7) for a in ts]],border,False,False)
                p.tube(face,2.27,border)
                p.tube([at(a,.024+.952*v,.24) for a in ts],1,iv if m==iv else silver)
            for a in (lo,hi):
                p.tube([at(a,t) for t in arc(0,1,32)],2.38,border)
                p.loft([[at(a,t,r) for t in arc(0,1,32)] for r in (0,-6)],steel,False,False)
            return at
        if thigh:
            sh=plate(-.78,2.23,lambda a:.026+.046*sin(a*2),lambda a:.87,2,iv,silver)
            # Embossed outer cuisse with nested mitred borders.
            top=plate(.31,2.12,lambda a:.196+.139*exp(-((a-.33)/.38)**2),lambda a:.873,8,iv,gold)
            for off,m in [(.053,silver),(.089,iv),(.134,silver)]:
                p.tube([top(.31+off*2.1,t,.5) for t in arc(off,.92,40)],1.13,m)
                p.tube([top(a,off,.5) for a in arc(.31+off*2.1,2.09,34)],1.13,m)
            for a in (-.63,.138,1.98):
                for v in (.11,.47,.68):p.rivet(sh(a,v,7 if a>1 else 1),V((d*sin(a),-cos(a),0)),3.02)
            for k in range(13):
                p.tube([top(.44+.128*k+.101*t,.069+.029*sin(tau*t),.84) for t in arc(0,1,16)],.8,silver,6)
        else:
            p.loft([[pt(a,t,-4) for a in angles(84)] for t in arc(.008,1,29)],weave)
            sh=plate(-1.32,1.44,lambda a:.009,lambda a:.965,0,iv,silver)
            for lo,hi in [(1.48,2.43),(3.89,4.91)]:
                plate(lo,hi,lambda a:.051,lambda a:.937,0,iv,silver)
            for a in (-1.19,1.32,1.62,2.31,4.06,4.78):
                for v in (.13,.35,.71,.88):p.rivet(pt(a,v,1),V((d*sin(a),-cos(a),0)),2.51)
            for sign in (-1,1):
                p.tube([pt(sign*(.34+.246*sin(t*pi)),t,1) for t in arc(.03,.91,40)],1.24,iv)
            p.tube([pt(0,t,1) for t in arc(.027,.91,41)],2.1,iv)
            for j in range(2):
                cap=plate(-1.28,1.33,lambda a:.654+.122*j+.106*abs(sin(a))**1.12,
                          lambda a:.848+.09*j+.105*abs(sin(a)),5+6*j,iv,silver if j else gold)
                for a in (.9,-.9):p.rivet(cap(a,.32,1),V((d*sin(a),-cos(a),0)),3.26)
            for j in range(3):
                p.disc((d*(241+5*j),15,175),d*X,36-8*j,10,[steel,silver,steel][j])
        p.done(('Cuisses' if thigh else 'Greaves')+s,('cuisse' if thigh else 'shin')+s)
    p=Part()
    c=V((d*170,-4,560))
    p.ball(c,(83,85,86),weave,36)
    for k in (-1,1):
        for j,m in enumerate([steel,silver,steel,silver]):
            p.disc(c+X*d*k*(78+4*j),d*X,55-8*j,11,m)
        p.rivet(c+X*d*k*96,d*X,10)
    def knee(t,r):
        x=sin(t)*r
        z=cos(t)*r
        xx=np.sign(x)*abs(x)**.77
        zz=np.sign(z)*abs(z)**.8
        return c+V((d*87*xx,-137+37*r**2+42*xx**2+16*abs(xx),79*zz+10*xx**2-9*max(0,-z)**8))
    p.loft([[knee(t,r) for t in angles(72)] for r in [.01,.3,.55,.71,.82,.85,.91,.99,1.1]],
           [iv,iv,iv,iv,gold,steel,silver,steel])
    for r in (.82,.866):loop(p,[knee(t,r)-Y for t in angles(72)],2.23,gold)
    for t in (.97,2.17,-.97,-2.17):p.rivet(knee(t,.75),V((d*sin(t),-1,cos(t))),3.24)
    p.done('Poleyn'+s,'poleyn'+s)
    p=Part()
    for j in range(3):
        def panel(t,v,dr=0):
            a=.301+2.475*t
            w=228+23*j+19*v+dr
            y=176+16*j+13*v+46*sin(2*a)**2+dr+7*t
            z=1065-52*j-(72+3*j)*v-39*sin(t*pi)**1.5+16*cos(3*pi*t+.4)
            return V((d*w*sin(a),-y*cos(a),z))
        rows=[[panel(t,v) for t in arc(0,1,84)] for v in (0,.11,.27,.64,.95,1)]
        p.loft(rows,[steel,iv,iv,iv,iv],False,False)
        p.loft([rows[-1],[panel(t,1,-7) for t in arc(0,1,84)]],steel,False,False)
        p.tube(rows[-1],2.68,gold)
        for h in (.58,.87):
            p.tube([panel(t,h,1) for t in arc(.007,.993,86)],.98,silver)
        for k in (0,-1):p.tube([q[k] for q in rows],2.38,silver)
        for t in (.064,.303,.696,.94):
            p.rivet(panel(t,.398),V((d*sin(t*2.54+.29),-cos(t*2.54+.29),0)),3.64)
        for k in range(24):
            p.tube([panel(.008+.041*k+.039*t,.73+.114*sin(t*tau),1) for t in arc(0,1,16)],.89,silver,6)
    o=p.done('Fauld'+s,'tasset'+s)
    # Flexible front of the skirt follows the raised thigh. Leave the rear on
    # the existing separate tasset tracks, keeping the torso actions intact.
    thigh=o.vertex_groups.new(name='cuisse'+s)
    skirt=o.vertex_groups['tasset'+s]
    for vert in o.data.vertices:
        x,y,z=vert.co
        blend=min(1,max(0,(-y+.044)*7.8))*min(.98,max(.14,(1.065-z)*8.7))
        thigh.add([vert.index],blend,'REPLACE')
        skirt.add([vert.index],1-blend,'REPLACE')

