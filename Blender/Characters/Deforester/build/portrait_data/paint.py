"""Generate the Deforester's complexion on the supplied, adapted CC0 head UVs.

Run once with Blender in background to regenerate windburn.png. The character
builder loads the finished map directly, so the painter is optional.
"""
from pathlib import Path
import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
W, H = 2048, 1024
rng = np.random.default_rng(1007)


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


def pigment(points, valid):
    x, y, z = points.T
    a = abs(x)
    n1 = rng.standard_normal(len(x), dtype='f')
    n2, n3, n4, n5 = [field(s)[valid] for s in (2, 5, 12, 32)]

    def ramp(t):
        t = np.clip(t, 0, 1)
        return t*t*(3-2*t)

    def falloff(t):
        return np.exp(-t*t)

    def spot(px, pz, w, h):
        return falloff((a-px)/w)*falloff((z-pz)/h)

    # Sun damage, faint freckles, capillaries and cold-reddened skin. Colours
    # here are sRGB, written straight to the non-float image's pixel buffer.
    front = ramp((43-y)/33)
    complexion = np.empty((len(x), 3), dtype='f')
    complexion[:] = [155, 103, 76]
    complexion += (n1*3.8 + n2*4 + n3*3.1 + n4*2.3 + n5*3.5)[:, None]
    complexion += (n4*2.6+n3*1.9+n5*2.8)[:,None]*[1,-.55,-.64]
    cheek = spot(46, -31, 26, 19)
    nose = spot(0, -37, 16, 11)
    ears = ramp((a - 74)/10)*ramp((12-z)/17)
    flush = front*(cheek + nose) + ears
    complexion += flush[:, None]*[10, -11, -4]
    complexion -= (ramp((n2 + n3*.44 - 1.11)/.8)*front*(1+cheek+nose))[:,None]*[18, 16, 14]
    # Eyelids, hollows of the orbit, short wrinkles and atrophic scar.
    eye = spot(33, -1, 23, 15)
    lid_h = -1.4 + .05*(a - 29)
    lashes = ramp((49-a)/5)*ramp((a-18)/4)
    lid = falloff((z - lid_h - 4 + .015*(a-33)**2)/1.6)*lashes
    bag = falloff((z + 16 - .017*(a-36)**2 + n3*.17)/.98)*spot(37, -14, 18, 6)
    complexion -= (front*(eye+bag*.54))[:, None]*[44, 38, 24]
    complexion -= (front*lid)[:, None]*[72, 62, 49]
    lower = falloff((z + 7.5 - .02*(a-35)**2)/1.05)*lashes
    crease = falloff((z - 7.2 - .115*(a-30) + .013*(a-33)**2)/.87)*lashes
    trough = falloff((z + 14.1 - .017*(a-36)**2)/.98)*spot(37,-13,18,6)
    complexion -= (front*(.69*lower + crease + .4*trough))[:, None]*[37,29,23]
    complexion -= (front*(spot(48,-2.2,5.3,4) + spot(20,-3.1,4.5,3.6)))[:, None]*[41,22,15]
    # Short broken folds radiate from the brow and sink into the tear ducts.
    for offset, angle in [(5, .18), (11, .32)]:
        crease = falloff((a-offset - angle*(z-17) + .27*n4)/1.12)*falloff((z-23)/12)
        complexion -= (front*crease)[:,None]*[30,24,20]
    for offset, angle in [(21,.09), (26,.11), (33,.07)]:
        crease = falloff((z - offset - angle*a + .37*n4 + .09*n3 + .7*np.cos(a*.19))/.74)
        complexion -= (front*crease*falloff(a/33))[:,None]*[17,13,11]
    for level, slope in [(-5,-.30), (-2,.15), (-7,-.69), (4,.42)]:
        line = falloff((z - level - slope*(a-48)+n3*.28)/.63)*spot(53, level, 8, 5)
        complexion -= (line*front)[:,None]*[28, 24, 20]
    brow = 10 + .35*(a-14) - .021*np.maximum(0,a-37)**2
    ridge = (falloff(((z-brow)+n1*.68+n3*.49)/(4-.066*np.maximum(0,a-29))) *
             ramp((a-10)/8)*ramp((58-a)/7))
    complexion -= (front*ridge)[:, None]*[110, 79, 58]
    scar = falloff((x-45 + .225*(z+27) + .45*np.sin(z*.8) + n2*.22)/.87)*spot(45,-29,10,15)
    complexion += (front*scar)[:, None]*[16, 19, 19]
    # Nasolabial folds, tip of the nose, eyelid creases, compressed lips.
    crease = falloff((a - 20 - .51*(-z-43) + .006*(-z-43)**2 + n2*.18)/1.1)*spot(28,-59,17,17)
    complexion -= (front*crease)[:, None]*[29, 26, 20]
    nostril = spot(11,-44,6,3.4)*ramp((y+36)/6)
    complexion -= (front*nostril)[:, None]*[97, 75, 56]
    d = z + 71.1 + .002*a**2
    half = np.maximum(0, 8.1 - .009*a*a)
    mouth = ramp((half + 1.5 - abs(d-.6) + n2*.28 + n4*.36)/3.6)*ramp((31-a)/7)*front
    complexion += mouth[:, None]*[-18,-31,-17]
    complexion -= (spot(29,-73,4,4)*front)[:,None]*[42,28,23]
    complexion -= (spot(18,-87,3,9)*front)[:,None]*[7,5,6]
    complexion -= (spot(0,-86,18,3.2)*front)[:,None]*[17,12,11]
    complexion -= (mouth*ramp(d/5))[:,None]*[13,9,7]
    complexion -= (falloff(d/.82)*ramp((31-a)/7)*front)[:,None]*[53, 38, 24]

    # Five o'clock shadow. Isolate the moustache and soul patch with areas
    # of lighter hair growth. Individual follicles run in the grain direction.
    line = -65 + np.maximum(0, a-31)*.56 + .27*np.maximum(0,y+10)
    sideburn = ramp((a-60)/9)*ramp((72-y)/12)*ramp((y-15)/30)
    beard = ramp((line-z + n5*2 + n4 + n3*.4)/12)*ramp((a-14)/23)
    beard += (1-beard)*ramp((-z-84 + n4*1.2)/9)
    moustache = ramp((28-a)/7)*ramp((-z-51 + .087*a + n4*.74)/6)*ramp((z+66+a*.12)/6)
    beard = np.maximum.reduce([beard,moustache*.94,sideburn])
    beard *= ramp((80-y)/24)*ramp((13-z)/19)*(1-mouth)
    beard *= (1 - .37*spot(16,-85,10,10))*(1-.32*spot(0,-54,3,9))
    beard *= np.clip(1+n3*.08+n4*.12+.045*n5, .33, 1.4)
    complexion -= beard[:,None]*[46,27,17]
    follicles = ramp((n1*.88+n2*.4-.32)/1.04)*beard
    complexion -= follicles[:,None]*[61,52,48]
    silver = ramp((n1 + .36*n3 - 1.69)/.87)*beard
    complexion += silver[:,None]*[63,68,64]
    return np.clip(complexion, 1, 255)/255


grid = surface_xyz(np.load(HERE/'head_cage.npz'))
valid = np.any(grid != 0, axis=2)
rgba = np.zeros((H, W, 4), dtype='f')
rgba[valid, :3] = pigment(grid[valid], valid)
for step in range(10):
    for axis in (0, 1):
        for shift in (-1, 1):
            grow = np.roll(valid, shift, axis) & ~valid
            rgba[grow] = np.roll(rgba, shift, axis)[grow]
            valid |= grow
rgba[~valid, :3] = (.52, .36, .29)
rgba[:,:,3] = 1
image = bpy.data.images.new('windburn',width=W,height=H,alpha=False)
image.pixels.foreach_set(rgba.ravel())
image.filepath_raw = str(HERE/'windburn.png')
image.file_format = 'PNG'
image.save()


# The exposed iris and sclera use an independent, frontal 25.2 mm chart.
N = 256
x, z = np.meshgrid(np.linspace(-12.6,12.6,N), np.linspace(-12.6,12.6,N))
angle = np.arctan2(z,x)
r = np.sqrt(x*x+z*z)
rng = np.random.default_rng(7502)
fibres = np.zeros_like(x)
for j in (24, 51, 72, 98, 134, 161, 201):
    fibres += np.sin(angle*j + rng.uniform(0,6.28) + np.sin(r*r*.065+j)*.68)
fibres = fibres*.113
fibres += rng.standard_normal(fibres.shape)*.072
iris = np.full((N,N,3), (42.,68.,70.))
iris += (np.exp(-((r-4.3)/1.15)**2)*(1+fibres))[:,:,None]*[17,27,27]
iris += (np.exp(-((r-3.4+fibres)/.54)**2))[:,:,None]*[53,29,11]
iris *= np.maximum(.23,1+fibres)[:,:,None]
sclera = np.full((N,N,3),(145.,133.,119.))
sclera -= np.clip((r-6.4)/6,0,1)[:,:,None]*[38,57,54]
sclera += rng.standard_normal((N,N,1))*3.2
# A narrow, dark limbal ring and partial shade from the upper eyelid.
iris *= (1 - .74*np.exp(-((r-5.98)/.48)**2))[:,:,None]
iris[r < 2.83] = (6,7,6)
color = np.where((r<6.22)[:,:,None],iris,sclera)
color *= (.48 + .52*np.clip((2+.09*x-z)/3.5,0,1))[:,:,None]
color *= (.7 + .3*np.clip((z+5.1)/1.6,0,1))[:,:,None]
out = np.ones((N,N,4),dtype='f')
out[:,:,:3] = np.clip(color, 0, 255)/255
image = bpy.data.images.new('iris',width=N,height=N,alpha=False)
image.pixels.foreach_set(out.ravel())
image.filepath_raw = str(HERE/'iris.png')
image.file_format = 'PNG'
image.save()
