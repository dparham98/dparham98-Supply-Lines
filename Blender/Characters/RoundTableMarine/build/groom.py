"""A short swept-back cut with a close taper in front of each ear."""
from atelier import *
from random import Random

def blond():
    palette=[]
    for name,color in [
        ('Root',(.132,.077,.032)), ('Ash',(.248,.156,.074)),
        ('Wheat',(.372,.245,.122)), ('Flax',(.55,.384,.191)),
        ('Glint',(.695,.505,.268))]:
        label='Alden • blond '+name
        m=bpy.data.materials.get(label) or mat(label,color,0,.485)
        p=m.node_tree.nodes.get('Principled BSDF')
        p.inputs['Sheen Weight'].default_value=.21
        p.inputs['Sheen Tint'].default_value=(.65,.51,.33,1)
        p.inputs['Specular IOR Level'].default_value=.247
        palette.append(m)
    return palette

def match():
    # The original nape locks share a mesh with the sallet. Select only the
    # disconnected, tapered eight-ring strands. The helmet keeps its surfaces.
    obj=bpy.data.objects.get('Sallet • swept nape')
    if obj is None:return
    mesh=obj.data
    pal=blond()
    if not any(m in pal for m in mesh.materials):
        bm=bmesh.new()
        bm.from_mesh(mesh)
        bm.faces.ensure_lookup_table()
        seen=set()
        locks=[]
        for vert in bm.verts:
            if vert in seen or abs(vert.co.z-1.708)>.002:continue
            group={vert}
            todo=[vert]
            while todo:
                for e in todo.pop().link_edges:
                    for v in e.verts:
                        if v in group:continue
                        group.add(v)
                        todo.append(v)
            seen.update(group)
            if len(group)==48 and min(v.co.z for v in group)<1.684:
                locks.append({f.index for v in group for f in v.link_faces})
        bm.free()
        if len(locks)!=140:raise ValueError('Unexpected nape strand count '+str(len(locks)))
        base=len(mesh.materials)
        for m in pal[:3]:mesh.materials.append(m)
        for j,ids in enumerate(locks):
            for i in ids:mesh.polygons[i].material_index=base+[1,0,1,2,1,0,2][j%7]
    neck=bpy.data.materials.get('Collar • neck')
    if neck:
        neck.diffuse_color=(.42,.228,.156,1)
        p=neck.node_tree.nodes.get('Principled BSDF')
        p.inputs['Base Color'].default_value=neck.diffuse_color
        p.inputs['Subsurface Weight'].default_value=.075
        p.inputs['Subsurface Scale'].default_value=.0024

def build(surface):
    from alden import FACE,world
    rng=Random(941)
    pal=blond()
    def color():return rng.choices(pal,[9,23,36,25,7])[0]
    # The hairline recedes at the temples, then drops behind the ears.
    # Keep the forehead completely open below the rim.
    p=Part()
    center=V((0,-19,19))
    def crown(a,t,dr=0):
        b=abs((a+pi)%tau-pi)
        low=float(np.interp(b,[0,.25,.47,.71,.93,1.16,1.55,1.93,2.23,2.64,pi],
                               [.254,.298,.346,.316,.081,-.023,.07,.102,-.41,-.74,-.81]))
        phi=low+(1.57-low)*t
        ray=V((.82*sin(a)*cos(phi),-cos(a)*cos(phi),.96*sin(phi))).normalized()
        pos=surface.ray_cast(center,ray)[0]
        if pos is None:raise ValueError('Open scalp')
        thickness=.1+min(1,14*t)*(1+.9*sin(t*pi))
        return world(pos+ray*(thickness+dr))
    rows=[[crown(a,t) for a in angles(144)] for t in arc(0,.999,36)]
    p.loft(rows,pal[0],False)
    for i in range(930):
        a=rng.uniform(-pi,pi)
        start=rng.uniform(0,.43)**1.69
        length=rng.uniform(.15,.34)
        turn=(1 if a>0 else -1)*rng.uniform(.235,.61)
        path=[crown(a+turn*t,start+length*t,.25+1.25*sin(pi*t)) for t in arc(0,1,14)]
        p.tube(path,[.05+(.79+.54*sin(t*pi))*(1-t)**.49 for t in arc(0,1,14)],color(),5)
    # Limit the hair volume to the inside of the original dome. This check
    # uses the shell alone, excluding the hinge, cheek pads and visor.
    from mathutils.bvhtree import BVHTree
    helmet=bpy.data.objects.get('Sallet • swept nape')
    if helmet:
        dome=helmet.data
        n=112*33
        faces=[f.vertices[:] for f in dome.polygons if max(f.vertices)<n]
        shell=BVHTree.FromPolygons([v.co*1000 for v in dome.vertices[:n]],faces)
        root=world(center)
        for i,loc in enumerate(p.v):
            ray=V(loc)-root
            limit=shell.ray_cast(root,ray.normalized())[3]
            if limit is not None and limit<ray.length+1.8:
                p.v[i]=root+ray.normalized()*(limit-1.8)
    p.done('Alden • swept crown','head',FACE)
    for d,s in sides:
        p=Part()
        # A narrow clipped outline following the side of the actual face.
        def at(u,t,dr=0):
            z=45-t*86+(-2.1*u+1.9*u*u)*t**4
            y0=float(np.interp(z,[-48,-37,-19,-9,1,11,17,25,32,45],
                                  [-57,-60,-59,-60,-62,-68,-78,-82,-86,-87]))
            y1=float(np.interp(z,[-48,-28,0,10,36],[-39,-36,-35,-29,-20]))
            y=y0+(y1-y0)*u
            hit=surface.ray_cast((d*153,y,z),(-d,0,0))[0]
            if hit is None:raise ValueError('Temple outside scalp')
            bulge=(.92+2.87*min(1,max(0,(z+34)/58)))*max(0,sin(pi*u))**.43
            depth=(bulge+.14)*min(1,(1-t)*12)+dr
            return world(hit+X*d*depth)
        p.loft([[at(u,t,-.22) for u in arc(0,1,24)] for t in arc(.01,.999,60)],pal[0],False,False)
        # Shorter, finer strokes at the cut edge, longer strokes swept behind the temple.
        for j in range(1520):
            u0=rng.random()**1.24
            t0=rng.uniform(.04,.985)
            top=min(1,max(0,(.61-t0)*4))
            du=rng.uniform(.038,.244)*(1+1.43*top)
            dt=rng.uniform(.09,.21)*(1-.74*top)
            if j<180:
                u0=rng.uniform(-.034,.086)
                t0=rng.uniform(.12,.936)
                du=rng.uniform(.047,.155)
            if t0+dt>1:
                dt=1-t0+rng.uniform(-.009,.018)
            if dt<.012:continue
            phase=rng.random()*pi
            profile=rng.uniform(.3,1)
            path=[]
            for v in arc(0,1,7):
                u=u0+du*v+.018*sin(pi*v+phase)
                t=t0+dt*v-.032*sin(v*pi)*top
                depth=.16+profile*(.58+.83*top)*sin(pi*v)**.7
                path.append(at(min(1,u),t,depth))
            r=rng.uniform(.075,.232)*(.82+.6*top)
            p.tube(path,[r*(1-.92*v**1.8) for v in arc(0,1,7)],color(),4)
        # A soft transition into the shaved cheek and a few lighter edge hairs.
        for j in range(225):
            t0=rng.uniform(.845,.958)
            u=rng.uniform(.01,.936)
            end=rng.gauss(1,.014)
            p.tube([at(u+v*.039,t0+(end-t0)*v,.28+.39*sin(pi*v)) for v in arc(0,1,6)],
                   [.125,.147,.136,.126,.092,.051,.009],color(),4)
        p.done('Alden • sideburn'+s,'head',FACE)
    match()

