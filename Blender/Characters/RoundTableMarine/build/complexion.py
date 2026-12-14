"""Alden skin and iris materials. UV rasterizer adapted from Deforester portrait_data/paint.py."""
from pathlib import Path
import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
W, H = 2048, 1024
rng = np.random.default_rng(2819)


def surface_xyz(mesh):
    """Rasterize the bind pose in UV space, including a gutter for filtering."""
    coords = mesh['xyz'].astype('f') * .01
    uv = mesh['uv'].astype('f') * np.array([[W, H]], dtype='f') / 65535 - .5
    corners = [0, 1, 2, 0, 2, 3]
    points = uv[:, corners].reshape(-1, 3, 2)
    xyz = coords[mesh['faces'][:, corners]].reshape(-1, 3, 3)
    out = np.zeros((H, W, 3), dtype='f')
    left, bottom = np.floor(points.min(axis=1)).astype(int).T
    right, top = np.ceil(points.max(axis=1)).astype(int).T
    size = np.maximum(right - left, top - bottom)
    for span in [4, 8, 16, 32, 64]:
        ids = np.where((size > (span / 2 if span > 4 else -1)) & (size <= span))[0]
        ij = np.arange(span + 1)
        for start in range(0, len(ids), 1024):
            block = ids[start:start+1024]
            a, b, c = points[block].transpose(1, 0, 2)
            u, v = b - a, c - a
            det = u[:, 0]*v[:, 1] - u[:, 1]*v[:, 0]
            det[abs(det) < 1e-5] = 1e-5
            x = left[block, None, None] + ij[None, None, :]
            y = bottom[block, None, None] + ij[None, :, None]
            px, py = x - a[:, 0, None, None], y - a[:, 1, None, None]
            w1 = (px*v[:, 1, None, None] - py*v[:, 0, None, None]) / det[:, None, None]
            w2 = (py*u[:, 0, None, None] - px*u[:, 1, None, None]) / det[:, None, None]
            k, r, s = np.where((w1 >= 0) & (w2 >= 0) & (w1 + w2 <= 1))
            a, b, c = xyz[block[k]].transpose(1, 0, 2)
            out[bottom[block[k]] + r, left[block[k]] + s] = (
                a + (b - a)*w1[k, r, s, None] + (c - a)*w2[k, r, s, None])
    return out


def field(scale):
    grid = rng.standard_normal((H//scale+2, W//scale+2), dtype='f')
    y, x = np.arange(H, dtype='f')[:, None]/scale, np.arange(W, dtype='f')[None, :]/scale
    i, j = y.astype(int), x.astype(int)
    u, v = y % 1, x % 1
    return ((1-v)*grid[i, j] + v*grid[i, j+1])*(1-u) + ((1-v)*grid[i+1, j] + v*grid[i+1, j+1])*u




def pigment(points,valid):
    x,y,z=points.T
    a=abs(x)
    def sat(t):return np.clip(t,0,1)
    def bell(t):return np.exp(-t*t)
    def wash(cx,cz,w,h):return bell((a-cx)/w)*bell((z-cz)/h)
    face=sat((48-y)/36)
    n=rng.standard_normal(len(x),dtype='f')
    fine,medium,large,cloud=[field(k)[valid] for k in (2,5,16,32)]
    value=(4.3*n+3.95*fine+3.05*medium+2.35*large+2*cloud)*(.75+.25*sat((z+68)/35))
    rgb=np.array([194,149,126],dtype='f')+value[:,None]
    rgb+=(large*1.6+medium*1.8+cloud*1.8)[:,None]*[1,-.42,-.88]
    def tint(mask,delta):
        rgb[:]+=(mask*face)[:,None]*delta
    tint(wash(48,-29,21,15)+.65*wash(3,-37,11,10),[10,-4,-2])
    tint(wash(35,-20,22,7),[-3,-5,-4])
    tint(wash(0,-16,5,23),[6,5,3])
    tint(wash(49,-63,30,18),[-4,-3,-1])
    # Sparse sun freckles confined to high cheeks and bridge.
    tint(sat((fine+.52*medium-1.43)/.78)*(wash(43,-26,27,13)+wash(4,-22,18,9)),[-31,-24,-19])
    tint(bell((z+9.45-.021*(a-34)**2)/1.12)*wash(33,-9,16,6),[-21,-17,-14])
    tint(bell((z+8.02-.016*(a-34)**2)/.93)*wash(33,-8,13,6),[13,8,5])
    tint(wash(32,1,23,12),[-43,-43,-38])
    tint(wash(19,-3,4,3)+wash(47,-3,5,3),[-27,-25,-14])
    tint(bell((z-7-.087*(a-34)+.016*(a-34)**2)/.96)*wash(34,6,15,7),[-34,-29,-24])
    tint(bell((z+7.1-.015*(a-34)**2)/.82)*wash(33,-7,14,5),[-34,-27,-23])
    tint(bell((z+14-.013*(a-37)**2)/1.25)*wash(33,-14,19,6),[-14,-13,-11])
    brow=11+.138*(a-14)-.018*np.maximum(0,a-39)**2
    tint(bell((z-brow+fine*.42+n*.42)/3)*sat((a-11)/6)*sat((58-a)/12),[-71,-58,-45])
    tint(wash(11,-44,5.3,3.6)*sat((y+36)/6),[-105,-79,-58])
    tint(bell((a-21+.43*(z+43)+fine*.25)/2)*wash(27,-56,14,14),[-17,-14,-11])
    tint(bell((a-6-.21*(z-18)+medium*.34)/1.37)*wash(6,18,8,10),[-14,-13,-10])
    tint(bell((z+1.8+.27*(a-46)+fine*.28)/.74)*wash(50,-3,7,6),[-19,-17,-13])
    tint(wash(1,-58,6.5,7),[-5,-5,-4])
    tint(wash(5,-58,2.9,6),[9,6,4])
    tint(wash(12,-97,17,7),[6,5,3])
    tint(wash(0,-48,6,4),[-22,-14,-10])
    tint(wash(0,-54,2.8,6),[-12,-7,-6])
    height=z+71.22+.0019*a*a
    edge=7.45-.0078*a*a-1.21*bell(a/3.7)
    lips=sat((edge+1.55-abs(height+.3)+fine*.25+medium*.24)/2.7)*sat((32-a)/7)
    tint(lips,[-17,-33,-22])
    tint(lips*sat((.37+np.sin(x*2.6+.5*medium+height*.16))*.72),[-7,-6,-4])
    tint(lips*sat(height/4),[-21,-16,-12])
    tint(wash(28,-73,4,3),[-44,-35,-26])
    tint(wash(0,-86,16,3.5),[-22,-17,-14])
    tint(bell(height/.9)*sat((31-a)/7),[-71,-51,-38])
    return np.clip(rgb,1,255)/255

def save(name,pixels):
    h,w,_=pixels.shape
    image=bpy.data.images.new(name,width=w,height=h,alpha=False)
    image.pixels.foreach_set(pixels.astype('f').ravel())
    image.filepath_raw=str(HERE/(name+'.png'))
    image.file_format='PNG'
    image.save()

grid=surface_xyz(np.load(HERE/'head_cage.npz'))
valid=np.any(grid!=0,axis=2)
rgba=np.ones((H,W,4),dtype='f')
rgba[valid,:3]=pigment(grid[valid],valid)
for i in range(8):
    for ax in (0,1):
        for shift in (-1,1):
            add=np.roll(valid,shift,ax)&~valid
            rgba[add]=np.roll(rgba,shift,ax)[add]
            valid|=add
rgba[~valid,:3]=(.76,.58,.49)
save('Alden',rgba)

x,z=np.meshgrid(*[np.linspace(-12.6,12.6,512)]*2)
r=np.hypot(x,z)
a=np.arctan2(z,x)
strand=np.zeros_like(x)
for f in [13,26,39,63,117,131,169,237]:
    strand+=np.sin(a*f+np.sin(r*.8+f)*.8+rng.uniform(0,6.28))
strand=strand*.097+rng.normal(0,.055,x.shape)
iris=np.empty((*x.shape,3))
iris[:]=[46,48,38]
iris+=np.exp(-((r-3.35+strand)/.91)**2)[:,:,None]*[73,39,19]
iris+=np.exp(-((r-4.6)/1.18)**2)[:,:,None]*[29,29,23]
iris*=np.maximum(.31,1+strand)[:,:,None]
iris*=1-.79*np.exp(-((r-5.86)/.52)**2)[:,:,None]
iris[r<2.7]=[6,5,4]
sclera=np.array([138,129,123])-np.clip((r-6.2)/5,0,1)[:,:,None]*[38,58,57]
colors=np.where((r<6.12)[:,:,None],iris,sclera)
colors*=(.54+.46*np.clip((2-z)/4,0,1))[:,:,None]
rgba=np.ones((*x.shape,4))
rgba[:,:,:3]=np.clip(colors,0,255)/255
save('Slate',rgba)

