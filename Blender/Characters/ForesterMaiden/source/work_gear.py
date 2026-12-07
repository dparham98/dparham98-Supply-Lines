"""Optional farm hat, powered hand cultivator, bundle of billets and building mallet."""
from math import cos, exp, pi, sin

import bpy
import numpy as np
from mathutils import Vector

from art import cord, loops, mat, mesh
from arms_axe import AXIS, FRONT, WING, centerline, haft_ring, ring_mesh, tint


TAU = 2*pi
V = Vector


def bitmap(name, rgb, data=False):
    h,w,_=rgb.shape
    image=bpy.data.images.new(name,w,h,alpha=False)
    if data:
        image.colorspace_settings.name="Non-Color"
    rgba=np.ones((h,w,4),np.float32)
    rgba[:,:,:3]=np.clip(rgb,0,1)
    image.pixels.foreach_set(rgba.ravel())
    image.pack()
    return image


def textured(name, swatch, roughness, rgb, relief=None, strength=.38):
    material=tint(name,swatch,0,roughness)
    nodes=material.node_tree.nodes
    bsdf=nodes["Principled BSDF"]
    sampler=nodes.new("ShaderNodeTexImage")
    sampler.image=bitmap(name+" colour",rgb)
    material.node_tree.links.new(sampler.outputs["Color"],bsdf.inputs["Base Color"])
    if relief is not None:
        dx=(np.roll(relief,-1,1)-np.roll(relief,1,1))*8
        dy=(np.roll(relief,-1,0)-np.roll(relief,1,0))*8
        vectors=np.stack((-dx,-dy,np.ones_like(dx)),axis=-1)
        vectors/=np.linalg.norm(vectors,axis=-1,keepdims=True)
        bump=nodes.new("ShaderNodeTexImage")
        bump.image=bitmap(name+" relief",.5+.5*vectors,True)
        normals=nodes.new("ShaderNodeNormalMap")
        normals.inputs["Strength"].default_value=strength
        material.node_tree.links.new(bump.outputs["Color"],normals.inputs["Color"])
        material.node_tree.links.new(normals.outputs["Normal"],bsdf.inputs["Normal"])
    return material


def surface_uv(obj,coords):
    data=obj.data
    uv=data.uv_layers.new(name="UVMap")
    for poly in data.polygons:
        values=coords(poly,list(poly.vertices))
        for idx,value in zip(poly.loop_indices,values):
            uv.data[idx].uv=value


def circular_uv(obj,count,v_positions,repeats=1):
    def mapped(poly,indices):
        ang=[i%count for i in indices]
        cross=max(ang)-min(ang)>count//2
        return [((k+(count if cross and k<count//2 else 0))/count*repeats,
                 v_positions[v//count]) for v,k in zip(indices,ang)]
    surface_uv(obj,mapped)


def straw_hat():
    n=192
    yy,xx=np.mgrid[0:n,0:n].astype(np.float32)/n
    side=np.cos(TAU*yy)
    drift=.32*np.sin(TAU*yy)
    slant=xx+drift
    reeds=np.cos(TAU*slant)
    split=np.cos(TAU*(slant*5+.12*np.sin(xx*TAU)))**4
    seam=np.exp(-((1+side)/.18)**2)
    row=.48*reeds+.12*split+.23*side-.36*seam
    grain=np.random.default_rng(293).uniform(-.1,.1,(n,n))
    tone=.98+.20*row+.05*grain
    straw=textured("Sunhat | plaited rye straw","d4a866",.78,
                  np.array((.80,.637,.391))*tone[:,:,None],row,.36)
    reed=tint("Sunhat | toasted binding","9e723f",.015,.60)
    light=tint("Sunhat | pale reeds","d6b27c",0,.76)
    count=80
    def rim(t,u):
        # The front dips away from the face; the sides turn up independently.
        a=TAU*t
        ripple=.0026*sin(3*a+.6)+.0014*cos(5*a)
        rx=.0855+(.199+ripple-.0855)*u
        ry=.104+(.189+ripple-.104)*u
        x=rx*sin(a)-.003*u*u
        y=.008-ry*cos(a)
        h=1.667+.006*sin(a)-.002*cos(a)
        fall=-.023*u+.013*u*u +u*u*(.014*sin(a)**2+.006*sin(3*a+.44)-.003*cos(a))
        return V((x,y,h+fall))
    # Brim is a thin closed annulus; the crown and liner have a genuine head opening.
    path=[(i/32,-.0029) for i in range(33)]+[(1,.0001)]+[(i/32,0) for i in range(31,-1,-1)]
    rows=[[rim(j/count,u)+V((0,0,d+.00045*cos(u*TAU*16))) for j in range(count)] for u,d in path]
    nrows=len(rows)
    faces=[(i*count+j,i*count+(j+1)%count,((i+1)%nrows)*count+(j+1)%count,
            ((i+1)%nrows)*count+j) for i in range(nrows) for j in range(count)]
    brim=mesh("Sunhat | sweeping field brim",[p for row in rows for p in row],faces,straw,True)
    circular_uv(brim,count,[u*24 for u,d in path],77)
    # Bound rolled hem; very fine individual reed lashes catch the sun at its edge.
    hem=[rim(j/120,1)+V((0,0,-.0010)) for j in range(121)]
    cord("Sunhat | bound brim edge",hem,.00225,reed,8)
    for dx,height in [(.010,.0008),(.022,.0007)]:
        cord("Sunhat | brim braid",[rim(j/144,1-dx)+V((0,0,.00065)) for j in range(145)],
             height,light,6)
    def crown_point(a,z,rx,ry,t):
        dent=(exp(-((a%(2*pi)-.63)/.36)**2)+exp(-((a%(2*pi)-5.61)/.36)**2))
        pinch=.006*exp(-((t-.71)/.25)**2)*dent
        top=.004*t*t*sin(a-.4)-.006*t**3*cos(a)**2
        return V(((rx-pinch)*sin(a)-.004*t,.008-(ry-pinch)*cos(a),
                  z+.005*sin(a)*(1-t)+top))
    profile=[(1.663,.084,.101),(1.669,.085,.103),(1.676,.084,.102),
             (1.689,.083,.100),(1.712,.078,.094),(1.730,.073,.087),
             (1.742,.063,.078),(1.750,.048,.061),(1.754,.027,.040),(1.752,.006,.010)]
    crown=[]; vrow=[]
    for i,(a,b) in enumerate(zip(profile,profile[1:])):
        for j in range(4):
            f=j/4
            z,rx,ry=(a[k]*(1-f)+b[k]*f for k in range(3))
            t=(i+f)/(len(profile)-1)
            rip=.00048*cos(2*pi*4*t*5)
            crown.append([crown_point(TAU*k/count,z,rx+rip,ry+rip,t) for k in range(count)])
            vrow.append((z-1.663)*205)
    z,rx,ry=profile[-1]
    crown.append([crown_point(TAU*k/count,z,rx,ry,1) for k in range(count)])
    vrow.append(vrow[-1]+.45)
    # Only the top of the crown is capped, leaving a real head opening.
    faces=[(i*count+j,i*count+(j+1)%count,(i+1)*count+(j+1)%count,
            (i+1)*count+j) for i in range(len(crown)-1) for j in range(count)]
    faces.append(tuple(range((len(crown)-1)*count,len(crown)*count)))
    shell=mesh("Sunhat | pinched straw crown",[p for row in crown for p in row],faces,straw,True)
    circular_uv(shell,count,vrow,45)

    def hatband(z,rx,ry):
        return [V((rx*sin(j*TAU/count),.008-ry*cos(j*TAU/count),
                   z+.005*sin(j*TAU/count))) for j in range(count)]
    band_rows=[hatband(z,rx,ry) for z,rx,ry in [
        (1.668,.0868,.1046),(1.670,.0876,.1055),(1.674,.0871,.1052),
        (1.685,.0859,.1042),(1.689,.0850,.1031),(1.690,.0841,.1022)]]
    loops("Sunhat | dark leather hatband",band_rows,"leather_dark",cap=False)
    for level,rx,ry in [(1.671,.088,.1059),(1.687,.086,.1041)]:
        points=hatband(level,rx,ry)
        cord("Sunhat | welted band border",points+[points[0]],.00075,"leather",6)
    # The woven bronze keeper and buckle sit near her anatomical left temple.
    a=.92
    center=V((.0875*sin(a),.008-.105*cos(a),1.681+.005*sin(a)))
    lateral=V((cos(a),sin(a),.03)).normalized()
    up=V((0,0,1))
    face=V((sin(a),-cos(a),0))
    coords=[(-.012,-.0085),(.011,-.0085),(.014,-.005),(.014,.006),(.011,.008),(-.011,.008),(-.014,.005),(-.014,-.005),(-.012,-.0085)]
    cord("Sunhat | brass slide buckle",[center+lateral*x+up*z+face*.002 for x,z in coords],.00145,"gold",8)
    cord("Sunhat | buckle tongue",[center+up*.006+face*.003,center-up*.003+face*.004,
                                   center-lateral*.007-up*.004+face*.003],.00085,"gold",6)
    liner=[hatband(z,rx,ry) for z,rx,ry in [(1.663,.083,.100),(1.668,.083,.098),
                                            (1.680,.082,.098),(1.682,.081,.097)]]
    loops("Sunhat | inner sweatband",liner,"leather_dark",cap=False)


def workpoint(t,w=0,f=0):
    return centerline(t)+WING*w+FRONT*f


def pin(name,p,axis,radius,height,finish):
    v=axis.cross(V((1,0,0)))
    if v.length<.1: v=axis.cross(V((0,0,1)))
    v.normalize()
    w=axis.cross(v).normalized()
    return ring_mesh(name,[[p+axis*z+(v*cos(TAU*k/12)+w*sin(TAU*k/12))*r for k in range(12)]
                           for z,r in [(0,radius),(.65*height,radius),(height,radius*.68)]],finish)


def shaft(labels,profile,finish):
    return ring_mesh(labels,[haft_ring(t,r,n=24) for t,r in profile],finish)


def collar(name,start,end,radius,finish):
    shaft(name,[(start,radius-.0013),(start+.0013,radius),(end-.0014,radius),(end,radius-.0012)],finish)


def farmer_grip(name,start,end,radius=.0228):
    shaft(name,[(start,radius*.89),(start+.006,radius),(end-.007,radius),(end,radius*.89)],"leather_dark")
    for i in range(7):
        t=start+.008+i*(end-start-.022)/6
        rows=[]
        for off,r in [(0,radius-.0003),(.0012,radius+.0007),(.0036,radius+.0007),(.0048,radius-.0003)]:
            rows.append([workpoint(t+off+.0025*sin(a*TAU/24),r*cos(a*TAU/24),r*.86*sin(a*TAU/24))
                         for a in range(24)])
        ring_mesh(name+" | seam",rows,"leather")


def farmtool():
    """Classic broad field hoe for breaking and developing farm soil."""
    silver=tint("Hoe | honed edge","cfd8de",.85,.22)
    steel=tint("Hoe | forged steel","5b6770",.80,.36)
    dark=tint("Hoe | wrought iron","3b434b",.74,.44)
    wood=tint("Work gear | oiled hickory","87613f",0,.50)
    shaft("Hoe | long hickory haft",[(-.02,.019),(.06,.022),(.18,.020),
          (.32,.0205),(.56,.021),(.72,.020),(.88,.022),(.96,.0235)],wood)
    farmer_grip("Hoe | upper grip",.187,.300)
    farmer_grip("Hoe | lower grip",.572,.713)
    for a,b,r,finish in [(-.022,.068,.0255,"gold"),(.070,.085,.0235,"iron"),
                         (.915,.962,.0255,"gold")]:
        collar("Hoe | ferrule",a,b,r,finish)
    # Curved forged swan-neck tang sweeping cleanly from haft tip out into the broad blade.
    neck_pts=[(-.020,.000),(-.036,.018),(-.044,.044),(-.038,.072),(-.018,.094),(.006,.110)]
    neck_rows=[]
    for t,w in neck_pts:
        neck_rows.append([workpoint(t+dt,w+dw,f) for dt,dw,f in
                          [(-.009,-.007,-.011),(.009,-.007,-.011),(.009,.007,-.011),(-.009,.007,-.011),
                           (-.009,.007,.011),(.009,.007,.011),(.009,-.007,.011),(-.009,-.007,.011)]])
    # Extrude clean rectangular tang loops along the curve
    tang_rows=[]
    for i,(t,w) in enumerate(neck_pts):
        t0,w0=neck_pts[max(0,i-1)]
        t1,w1=neck_pts[min(len(neck_pts)-1,i+1)]
        tang=V((t1-t0,w1-w0)).normalized()
        nrm=V((-tang.y,tang.x))
        hw=.011 if i<4 else .016
        ht=.0075
        tang_rows.append([workpoint(t+nrm.x*u,w+nrm.y*u,f) for u,f in
                          [(-ht,-hw),(ht,-hw),(ht,hw),(-ht,hw)]])
    ring_mesh("Hoe | forged swan neck",tang_rows,dark,False,.0008)
    # Broad flat-curved steel field hoe blade (0.20 m wide across FRONT, 0.145 m deep along WING).
    # Slight cup toward the worker makes it instantly unmistakable as a soil-working hoe.
    w_levels=[(.062,.072,.0042),(.092,.088,.0040),(.130,.098,.0036),(.172,.102,.0030),(.206,.100,.0013)]
    blade_rows=[]
    for w,half_f,half_t in w_levels:
        cup=-.012*((w-.062)/.144)**1.5
        t_c=.004+cup
        ring=[]
        # Front face (6 verts) + back face (6 verts)
        fs=[-1.,-.6,-.2,.2,.6,1.]
        for ff in fs:
            arch=.006*(1.-ff*ff)
            ring.append(workpoint(t_c-half_t-arch,w,ff*half_f))
        for ff in reversed(fs):
            arch=.006*(1.-ff*ff)
            ring.append(workpoint(t_c+half_t-arch,w,ff*half_f))
        blade_rows.append(ring)
    blade=ring_mesh("Hoe | broad steel blade",blade_rows,steel,False,.0006)
    blade.data.materials.append(silver)
    for poly in blade.data.polygons:
        c=sum((blade.data.vertices[v].co for v in poly.vertices),V())/len(poly.vertices)
        # Bright honed silver bevel along the bottom digging edge
        if (c-workpoint(0,.172,0)).dot(WING) > 0.0:
            poly.material_index=1
    # Forged central reinforcement rib + brass rivets where tang joins blade
    rib_rows=[[workpoint(.004+dt,w,f) for dt,f in [(-.011,-.015),(.006,-.015),(.006,.015),(-.011,.015)]]
              for w in (.074,.106,.142)]
    ring_mesh("Hoe | blade spine rib",rib_rows,dark,False,.0007)
    for w in (.088,.116):
        pin("Hoe | brass rivet",workpoint(-.008,w,0),-AXIS,.0052,.0032,"gold")


def mining_pick():
    """Classic double-ended forged steel mining pickaxe/mattock for Iron and Coal."""
    silver=tint("Pick | honed tip","cfd8de",.85,.22)
    steel=tint("Pick | forged steel","4f5963",.80,.36)
    dark=tint("Pick | wrought iron","323940",.74,.44)
    wood=tint("Work gear | oiled hickory","87613f",0,.50)
    shaft("Pick | hickory haft",[(-.045,.020),(.010,.0245),(.085,.0235),(.19,.0205),
          (.34,.0205),(.56,.021),(.72,.0205),(.86,.0225),(.92,.0245)],wood)
    farmer_grip("Pick | upper grip",.187,.300)
    farmer_grip("Pick | lower grip",.572,.713)
    for a,b,r,finish in [(.048,.094,.0265,"gold"),(.872,.922,.026,"gold")]:
        collar("Pick | ferrule",a,b,r,finish)
    # Forged central eye collar around the top of the haft (t around 0.01)
    eye_rows=[[workpoint(t,w,f) for w,f in [(-.036,-.026),(.036,-.026),(.040,0.),(.036,.026),
                                            (-.036,.026),(-.040,0.)]]
              for t in (-.036,-.028,.044,.052)]
    ring_mesh("Pick | forged eye",eye_rows,dark,False,.0012)
    # Forward curved diamond-section mining pick spike (+WING: w = 0.03 .. 0.275)
    pick_stations=[
        (.032,.010,.022,.020), (.078,.014,.019,.017), (.132,.025,.015,.014),
        (.188,.044,.011,.010), (.238,.070,.0065,.006), (.276,.096,.0018,.0018),
    ]
    pick_rows=[]
    for w,t_off,rt,rf in pick_stations:
        pick_rows.append([workpoint(.008+t_off+dt,w,df) for dt,df in
                          [(-rt,0.),(0.,-rf),(rt,0.),(0.,rf)]])
    spike=ring_mesh("Pick | curved pick spike",pick_rows,steel,False,.0007)
    spike.data.materials.append(silver)
    for poly in spike.data.polygons:
        c=sum((spike.data.vertices[v].co for v in poly.vertices),V())/len(poly.vertices)
        if (c-workpoint(0,.19,0)).dot(WING) > 0.0:
            poly.material_index=1
    # Rear mattock chisel/adze blade (-WING: w = -0.032 .. -0.205, flared wide across FRONT)
    adze_stations=[
        (-.032,.010,.021,.019), (-.078,.015,.016,.024), (-.132,.028,.010,.032),
        (-.180,.048,.006,.038), (-.206,.064,.0016,.040),
    ]
    adze_rows=[]
    for w,t_off,rt,rf in adze_stations:
        adze_rows.append([workpoint(.008+t_off+dt,w,df) for dt,df in
                          [(-rt,-rf),(rt,-rf),(rt,rf),(-rt,rf)]])
    adze=ring_mesh("Pick | mattock chisel",adze_rows,steel,False,.0007)
    adze.data.materials.append(silver)
    for poly in adze.data.polygons:
        c=sum((adze.data.vertices[v].co for v in poly.vertices),V())/len(poly.vertices)
        if (c-workpoint(0,-.15,0)).dot(-WING) > 0.0:
            poly.material_index=1
    for s in (-1,1):
        pin("Pick | cheek rivet",workpoint(.008,0.,s*.026),FRONT*s,.0055,.0025,"gold")


def mallet():
    """Classic forged-steel carpenter's framing claw hammer with Arthurian brass ferrule."""
    silver=tint("Hammer | machined face","d0dae0",.88,.18)
    steel=tint("Hammer | forged steel","4a545e",.82,.34)
    wood=tint("Work gear | oiled hickory","87613f",0,.50)
    shaft("Hammer | hickory handle",[(-.025,.018),(.048,.0215),(.120,.0185),
                                   (.210,.0195),(.300,.021),(.410,.023),(.460,.0245)],wood)
    farmer_grip("Hammer | leather grip",.195,.335,.0225)
    collar("Hammer | butt cap",.430,.460,.0252,"brass_dark")
    collar("Hammer | brass neck",.045,.076,.024,"gold")
    # Bold central eye block around handle top
    eye_rows=[[workpoint(t,w,f) for w,f in [(-.032,-.024),(.032,-.024),(.032,.024),(-.032,.024)]]
              for t in (-.030,.046)]
    ring_mesh("Hammer | forged eye",eye_rows,steel,False,.0014)
    # Bold striking poll & flared round machined face (+WING: w = 0.030 .. 0.140)
    face_stations=[(.030,.022),(.058,.018),(.088,.0195),(.114,.027),(.136,.0285),(.142,.025)]
    face_rows=[]
    for w,r in face_stations:
        face_rows.append([workpoint(.008+r*cos(TAU*k/16),w,r*sin(TAU*k/16)) for k in range(16)])
    poll=ring_mesh("Hammer | striking head",face_rows,steel,True,.0006)
    poll.data.materials.append(silver)
    for poly in poll.data.polygons:
        c=sum((poll.data.vertices[v].co for v in poly.vertices),V())/len(poly.vertices)
        if (c-workpoint(0,.108,0)).dot(WING) > 0.0:
            poly.material_index=1
    # Bold curved twin rip-claws (-WING: w = -0.030 .. -0.132, sweeping back toward handle)
    for s in (-1,1):
        claw_stations=[
            (-.030,.005,.018,.004,.022), (-.064,.016,.015,.005,.021),
            (-.100,.040,.011,.006,.018), (-.132,.076,.0045,.007,.014),
        ]
        claw_rows=[]
        for w,t_off,rt,f0,f1 in claw_stations:
            claw_rows.append([workpoint(.008+t_off+dt,w,s*df) for dt,df in
                              [(-rt,f0),(rt,f0),(rt,f1),(-rt,f1)]])
        ring_mesh(f"Hammer | rip claw {s}",claw_rows,steel,False,.0006)
    for s in (-1,1):
        pin("Hammer | brass pin",workpoint(.008,0.,s*.0245),FRONT*s,.0058,.0026,"gold")


def bark_finishes():
    n=256
    v,u=np.mgrid[0:n,0:n].astype(np.float32)/n
    x,y=TAU*u,TAU*v
    ridges=18*x+1.4*np.sin(3*x+2*y)+.8*np.sin(5*x-3*y)
    clefts=np.exp(-((1-np.cos(ridges))/.19)**2)
    small=.5+.5*np.cos(41*x+.95*np.sin(4*y+2*x))
    pores=np.random.default_rng(632).uniform(0,1,(n,n))
    flake=.5+.5*np.sin(12*x+3*y)*np.sin(11*y-3*x)
    height=.37*small-.70*clefts+.18*flake+.18*pores
    bark=textured("Timber | split oak bark","725440",.83,
        np.array((.372,.292,.208))*(1+.40*height[:,:,None]),height,.48)
    x,y=(u-.53)*2,(v-.47)*2
    r=np.sqrt(x*x+(y*1.04)**2)
    a=np.arctan2(y,x)
    deformed=r+.014*np.sin(3*a)*r+.01*np.cos(7*a)*r+.02*np.sin(3*r)
    growth=np.exp(-((np.cos(TAU*deformed*12)-.85)/.22)**2)
    split=np.zeros((n,n))
    for angle in [-1.45,.16,2.68]:
        distance=np.arctan2(np.sin(a-angle-.055*np.sin(6*r)),np.cos(a-angle-.055*np.sin(6*r)))
        split+=np.exp(-(distance/.012)**2)*np.clip((r-.62)*7,0,1)
    tone=1.06-.19*growth-.37*split+.05*pores-.085*(1-r)
    cut=textured("Timber | sawn oak rings","c69866",.73,np.array((.79,.608,.415))*tone[:,:,None])
    return bark,cut


def timber():
    bark,cut=bark_finishes()
    count=24
    # The thin lower billet is the true two-hand contact for carrying this load.
    specs=[(-.295,.293,-.307,1.114,.045),(-.258,.273,-.236,1.103,.041),
           (-.281,.303,-.264,1.169,.0385),(-.268,.248,-.319,1.159,.0245),
           (-.285,.285,-.327,1.065,.0185),(-.25,.235,-.251,1.062,.021)]
    for i,(x0,x1,y,z,rad) in enumerate(specs):
        rings=[]
        levels=[0,.008,.072,.22,.40,.59,.76,.934,.991,1]
        for f in levels:
            x=x0+(x1-x0)*f
            bend=sin(pi*f)
            cy=y+(.0027*sin(i*2.1+.6)*bend if i!=4 else 0)
            cz=z+(.0039*cos(i+.3)*bend if i!=4 else 0)
            row=[]
            for k in range(count):
                a=TAU*k/count
                variation=1+.040*sin(5*a+i)+.028*cos(7*a+.7*i)+.026*sin(3*a+i+f)
                r=rad*variation*(1-.055*f)
                edge=(-.0017 if f in (0,1) else 0)
                row.append(V((x if f not in (0,1) else x+.0015*sin(a*4+i),
                              cy+(r+edge)*cos(a),cz+(r+edge)*sin(a))))
            rings.append(row)
        log=ring_mesh("Timber | billet "+str(i+1),rings,bark,False,.0008)
        log.data.materials.append(cut)
        for poly in log.data.polygons:
            if len(poly.vertices)>4:poly.material_index=1
            else:poly.use_smooth=True
        def coords(poly,indices):
            if poly.material_index:
                return [(.5+(log.data.vertices[k].co.y-y)/rad*.47,
                         .5+(log.data.vertices[k].co.z-z)/rad*.47) for k in indices]
            angular=[j%count for j in indices]
            seam=max(angular)-min(angular)>count//2
            return [((j+(count if seam and j<count//2 else 0))/count,(.23*i+levels[k//count]*1.9))
                    for k,j in zip(indices,angular)]
        surface_uv(log,coords)
    # Taut lashings span the convex hull of the different round sections.
    rope=tint("Timber | weathered hemp","ae9165",0,.85)
    for center in [-.224,.220]:
        for winding in range(3):
            loop=[]
            for j in range(97):
                a=TAU*j/96
                ny,nz=cos(a),sin(a)
                winner=max(specs,key=lambda q:q[2]*ny+q[3]*nz+q[4])
                y,z,rad=winner[2:]
                rad=rad*1.025+.003
                x=center+(winding-1)*.0065+.001*sin(a+.5*winding)
                loop.append(V((x,y+ny*rad,z+nz*rad)))
            cord("Timber | hemp lashing",loop,.0038,rope,9)
        base=V((center,-.353,1.12))
        for s in (-1,1):
            path=[base+V((s*x,y,z)) for x,y,z in [(-.012,-.002,-.012),(-.005,-.004,-.008),
                  (.006,-.007,-.001),(.008,-.005,.004),(.003,-.004,.006),(-.004,-.006,.002),
                  (-.006,-.009,-.005),(-.014,-.013,-.018),(-.023,-.011,-.031)]]
            cord("Timber | square hitch",path,.00355,rope,8)


def _box_mesh(name, center, size, finish, bevel_amt=.002):
    cx,cy,cz=center
    sx,sy,sz=size[0]*.5,size[1]*.5,size[2]*.5
    rows=[
        [V((cx-sx,cy-sy,cz-sz)),V((cx+sx,cy-sy,cz-sz)),V((cx+sx,cy+sy,cz-sz)),V((cx-sx,cy+sy,cz-sz))],
        [V((cx-sx,cy-sy,cz+sz)),V((cx+sx,cy-sy,cz+sz)),V((cx+sx,cy+sy,cz+sz)),V((cx-sx,cy+sy,cz+sz))],
    ]
    return ring_mesh(name,rows,finish,False,bevel_amt)


def _chunk_mesh(name, center, rx, ry, rz, seed, finish):
    rng=np.random.default_rng(seed)
    cx,cy,cz=center
    rows=[]
    lat_levels=[(-.95,.18),(-.55,.78),(0.,1.0),(.52,.82),(.96,.22)]
    segs=7
    for zf,rf in lat_levels:
        row=[]
        for k in range(segs):
            a=TAU*k/segs+zf*.35
            jit=.78+float(rng.random())*.44
            row.append(V((cx+rx*rf*jit*cos(a),cy+ry*rf*jit*sin(a),cz+rz*zf*(.85+float(rng.random())*.30))))
        rows.append(row)
    return ring_mesh(name,rows,finish,False,.0012)


def iron_load():
    """Wood-and-brass riveted ore carrier crate packed with gleaming iron ore and forged bars."""
    oak=tint("IronCrate | oiled oak","755233",0,.56)
    ore=tint("IronCrate | raw iron ore","7d8d9b",.82,.38)
    ingot=tint("IronCrate | forged iron ingot","b9c8d4",.92,.22)
    cy,cz=-.282,1.115
    # Open-top reinforced wooden ore tray matching the carry grip footprint
    _box_mesh("IronLoad | crate base",(0,cy,cz-.052),(.38,.20,.020),oak,.002)
    _box_mesh("IronLoad | front wall",(0,cy-.092,cz+.010),(.38,.018,.115),oak,.002)
    _box_mesh("IronLoad | back wall",(0,cy+.092,cz+.010),(.38,.018,.115),oak,.002)
    for s in (-1,1):
        _box_mesh(f"IronLoad | side wall {s}",(s*.182,cy,cz+.010),(.018,.20,.115),oak,.002)
        _box_mesh(f"IronLoad | brass strap {s}",(s*.184,cy,cz+.012),(.022,.206,.024),"gold",.001)
        # Side handgrip rail right at the carrying grip zone
        _box_mesh(f"IronLoad | grip bar {s}",(s*.198,cy-.015,cz-.035),(.016,.095,.018),"brass_dark",.002)
    # Chunky metallic blue-grey iron ore rocks mounded above the rim
    ore_specs=[
        (-.10,cy-.02,cz+.075,.075,.060,.055,101), (.02,cy+.01,cz+.088,.082,.066,.062,102),
        (.11,cy-.01,cz+.072,.070,.058,.052,103), (-.05,cy+.03,cz+.105,.068,.055,.052,104),
        (.06,cy-.03,cz+.100,.065,.052,.048,105), (0.,cy-.01,cz+.125,.058,.048,.042,106),
    ]
    for i,(x,y,z,rx,ry,rz,sd) in enumerate(ore_specs):
        _chunk_mesh(f"IronLoad | ore chunk {i+1}",(x,y,z),rx,ry,rz,sd,ore)
    # Three bright forged silver-steel iron ingots angled clearly on top
    for i,(x,y,z,yaw) in enumerate([(-.06,cy-.035,cz+.132,.18),(.055,cy-.025,cz+.136,-.22),(0.,cy+.028,cz+.145,.08)]):
        bar=_box_mesh(f"IronLoad | ingot {i+1}",(0,0,0),(.125,.046,.028),ingot,.003)
        bar.location=(x,y,z)
        bar.rotation_euler=(.12,-.08,yaw)


def coal_load():
    """Riveted dark-steel coal hod heaped high with glossy black anthracite chunks."""
    hod=tint("CoalHod | riveted dark steel","2e3339",.78,.42)
    anthracite=tint("CoalHod | anthracite coal","0b0d10",.22,.26)
    coal_hi=tint("CoalHod | glossy coal seam","181c22",.32,.18)
    cy,cz=-.282,1.115
    # Flared dark-steel coal trough with brass rim trim
    rows=[
        [V((-.175,cy-.088,cz-.058)),V((.175,cy-.088,cz-.058)),V((.175,cy+.088,cz-.058)),V((-.175,cy+.088,cz-.058))],
        [V((-.205,cy-.108,cz+.062)),V((.205,cy-.108,cz+.062)),V((.205,cy+.108,cz+.062)),V((-.205,cy+.108,cz+.062))],
    ]
    ring_mesh("CoalLoad | steel hod body",rows,hod,False,.002)
    _box_mesh("CoalLoad | rim front",(0,cy-.106,cz+.064),(.416,.014,.016),"gold",.001)
    _box_mesh("CoalLoad | rim back",(0,cy+.106,cz+.064),(.416,.014,.016),"gold",.001)
    for s in (-1,1):
        _box_mesh(f"CoalLoad | rim side {s}",(s*.204,cy,cz+.064),(.014,.220,.016),"gold",.001)
        _box_mesh(f"CoalLoad | grip {s}",(s*.208,cy-.015,cz-.028),(.018,.095,.018),"leather_dark",.002)
    # High mound of angular jet-black coal lumps rising cleanly above the hod rim
    coal_specs=[
        (-.115,cy-.030,cz+.085,.072,.058,.055,201), (-.035,cy-.035,cz+.098,.076,.062,.060,202),
        (.055,cy-.028,cz+.095,.074,.060,.058,203), (.125,cy-.015,cz+.082,.066,.056,.050,204),
        (-.085,cy+.032,cz+.095,.070,.058,.055,205), (.015,cy+.030,cz+.105,.078,.064,.060,206),
        (.100,cy+.035,cz+.088,.068,.056,.052,207), (-.045,cy+.000,cz+.132,.068,.056,.052,208),
        (.048,cy+.004,cz+.128,.065,.054,.048,209), (.002,cy-.008,cz+.154,.056,.046,.042,210),
    ]
    for i,(x,y,z,rx,ry,rz,sd) in enumerate(coal_specs):
        _chunk_mesh(f"CoalLoad | coal chunk {i+1}",(x,y,z),rx,ry,rz,sd,coal_hi if i%3==0 else anthracite)


def build():
    from harvest_trug import build as harvest_trug
    result=[]
    for group,builder in [("Sunhat",straw_hat),("FarmingTool",farmtool),
                          ("MiningPick",mining_pick),
                          ("MaterialLoad",timber),("IronLoad",iron_load),("CoalLoad",coal_load),
                          ("BuildingHammer",mallet),("FoodBasket",harvest_trug)]:
        before=set(bpy.context.scene.objects)
        builder()
        created=set(bpy.context.scene.objects)-before
        for obj in created:
            obj["part"]="HarvestGrapes" if group=="FoodBasket" and obj.name.startswith("Harvest |") else group
        result.extend(sorted(created,key=lambda o:o.name))
    return result
