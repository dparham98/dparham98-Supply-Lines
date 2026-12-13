"""Seeded, packed PBR maps for the face and helmet. One pixel is about 1 mm."""
from pathlib import Path
import struct
import tempfile
import zlib

import bpy
import numpy as np

SIZE = 1024


def packed(name, data, linear=False):
    def chunk(tag, value):
        return (struct.pack('>I', len(value)) + tag + value +
                struct.pack('>I', zlib.crc32(tag + value)))
    pixels = np.clip(data, 0, 255).astype('uint8')
    raw = b''.join(b'\0'+row.tobytes() for row in pixels[::-1])
    png = (b'\x89PNG\r\n\x1a\n' +
           chunk(b'IHDR', struct.pack('>IIBBBBB', SIZE, SIZE, 8, 2, 0, 0, 0)) +
           chunk(b'IDAT', zlib.compress(raw, 5)) + chunk(b'IEND', b''))
    with tempfile.TemporaryDirectory() as folder:
        file = Path(folder)/(name + '.png')
        file.write_bytes(png)
        image = bpy.data.images.load(str(file))
        image.name = name
        if linear:
            image.colorspace_settings.name = 'Non-Color'
        image.pack()
        image.filepath = '//' + file.name
    return image


def maps():
    rng = np.random.default_rng(701)
    z, x = np.indices((SIZE,SIZE),dtype='f')
    def noise(width, height=None):
        h = height or width
        field = rng.standard_normal((h,width),dtype='f')
        u, v = x*width/SIZE, z*h/SIZE
        i, j = u.astype('i'), v.astype('i')
        a, b = (i+1)%width, (j+1)%h
        tx, ty = u%1, v%1
        tx *= tx*(3-2*tx)
        ty *= ty*(3-2*ty)
        return ((1-ty)*((1-tx)*field[j,i]+tx*field[j,a]) +
                ty*((1-tx)*field[b,i]+tx*field[b,a]))
    def sat(v):
        return np.clip(v,0,1)
    def blend(a, b, t):
        return a + (np.array(b)-a)*t[:,:,None]
    grain = rng.standard_normal(x.shape, dtype='f')
    stain = noise(8)*.48 + noise(28)*.35 + noise(65)*.26 + noise(194)*.15
    streak = noise(212,7)*.48 + noise(530,12)*.22
    casting = noise(330)*.54 + noise(85)*.23 + grain*.32
    flakes = noise(126)*.62 + noise(339)*.39 + noise(52)*.33 + grain*.24
    x -= SIZE/2
    z -= 64
    # Oxidised bolt tracks and grime around the optic, lip and helmet band.
    wash = np.zeros_like(x)
    for cx,cz in [(-150,345),(150,345),(-130,149),(130,149),(-204,264),
                  (204,264),(-245,615),(245,615),(-161,130),(161,130)]:
        dx, dz = x-cx, z-cz
        wash += .8*np.exp(-(dx*dx+dz*dz)/530)
        wash += .42*np.exp(-((dx+stain*3)/6)**2+np.minimum(dz,0)/58)*(dz<0)
    wash += .84*np.exp(-((np.hypot(x+143,z-453)-92)/21)**2)
    wash += .47*np.exp(-((z-203+x*x*.0017)/35)**2)*(abs(x)<135)
    wash += .42*np.exp(-((z-582)/26)**2)
    scratches=np.zeros_like(x)
    # Interrupted, fine cuts in clusters. The exposed edges have a bright lip.
    for _ in range(810):
        angle = rng.uniform(-2,2)
        cx,cz = rng.uniform(-420,420),rng.uniform(0,880)
        length = min(rng.exponential(9)+1,73)
        for _ in range(rng.integers(1,4)):
            q = np.arange(-length/2,length/2,.37)
            angle += rng.normal(0,.05)
            xx = (cx+512+q*np.cos(angle)+rng.normal(0,2)).astype(int)
            yy = (cz+64+q*np.sin(angle)+rng.normal(0,3)).astype(int)
            scratches[yy,xx]=rng.uniform(.27,1.)*(1-(q/length)**2*3)
    cut = sat(scratches+grain*.12-.06)*np.sign(scratches)
    corrosion = sat((flakes+.32*stain+.48*wash-1.37)*2.3)
    rust = sat((flakes+.33*stain+.58*wash-1.04)*1.9)
    variation = stain*18+streak*11+casting*10+grain*4
    color = (np.array([174,162,142])+variation[:,:,None])
    color = blend(color,[57,41,27],sat(wash*.68+stain*.22))
    color = blend(color,[85,57,35],rust*.75)
    color = blend(color,[51,49,46],corrosion)
    color = blend(color,[214,207,190],cut)
    helmet = np.array([49,55,59])+variation[:,:,None]*.62
    helmet = blend(helmet,[26,23,19],sat(wash*.65+streak*.22))
    helmet = blend(helmet,[99,68,42],rust*.74)
    helmet = blend(helmet,[142,145,139],sat(.59*corrosion+cut))
    rough = sat(.41+.09*stain+.08*streak+.075*casting+.17*wash+.1*rust-cut*.23)
    metal = sat(.68-.25*wash+.2*corrosion+.26*cut)
    height = .145*casting+.047*stain-.48*corrosion-.66*cut
    dy,dx = np.gradient(height)
    normal = np.stack((-dx,-dy,np.ones_like(dx)),axis=-1)
    normal /= np.linalg.norm(normal,axis=-1,keepdims=True)
    return (packed('Nickel alloy',color), packed('Blued armor',helmet),
            packed('Cast microrelief',127.5*(1+normal),True),
            packed('Alloy response',255*np.stack((np.ones_like(x),rough,metal),axis=-1),True))


def finish(mat, albedo, normals, response):
    nodes=mat.node_tree.nodes
    link=mat.node_tree.links.new
    shader=nodes.get('Principled BSDF')
    def node(kind,x,y):
        n=nodes.new(kind)
        n.location=(x,y)
        return n
    def tex(image,y):
        n=node('ShaderNodeTexImage',-790,y)
        n.image=image
        return n.outputs['Color']
    link(tex(albedo,440),shader.inputs['Base Color'])
    split=node('ShaderNodeSeparateColor',-370,100)
    link(tex(response,100),split.inputs[0])
    link(split.outputs[1],shader.inputs['Roughness'])
    link(split.outputs[2],shader.inputs['Metallic'])
    normal=node('ShaderNodeNormalMap',-370,-240)
    link(tex(normals,-240),normal.inputs['Color'])
    link(normal.outputs[0],shader.inputs['Normal'])


def apply():
    bright,dark,normals,response=maps()
    face=bpy.data.materials['ivory']
    crown=bpy.data.materials.new('Field blue')
    crown.use_nodes=True
    crown.diffuse_color=(.036,.046,.052,1)
    finish(face,bright,normals,response)
    finish(crown,dark,normals,response)
    for ob in bpy.data.objects:
        if ob.type!='MESH':
            continue
        if ob.get('joint')=='Chest':
            # Preserve the chest UVs, including the rolled edges on the collar.
            for slot in ob.material_slots:
                if slot.material.name in ('plate','graphite'):
                    slot.material=crown
        if ob.get('joint')!='Head':
            continue
        if ob.name.startswith('Helmet') and ob.active_material.name in ('graphite','plate'):
            ob.data.materials[0]=crown
        if ob.active_material not in (face,crown):
            continue
        mesh=ob.data
        uv=mesh.uv_layers.active.data
        for poly in mesh.polygons:
            for i in poly.loop_indices:
                x,y,z=mesh.vertices[mesh.loops[i].vertex_index].co
                # Slight cant keeps the turned edges and the top from collapsing.
                u=x+.12*y if abs(poly.normal.x)>.85 else x
                v=z-4.27+.064
                if abs(poly.normal.z)>.81:
                    v+=y*.52
                uv[i].uv=(.5+u/1.024,v/1.024)
