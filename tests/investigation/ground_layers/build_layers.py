"""Ground-layer prototype: writes six tileable ground textures (colour + height in alpha, and a normal map) and the
painted control maps for one 128 m patch of Two Lakes. Everything is procedural; no outside art."""
import numpy as np, sys, os
from PIL import Image
from scipy import ndimage as ndi
OUT=os.path.join(os.path.dirname(__file__),'ground_layers')
N=1024; METRES=8.0           # one texture covers 8 m: 128 px a metre
rng=np.random.default_rng(7)
fy=np.fft.fftfreq(N)[:,None]*N; fx=np.fft.fftfreq(N)[None,:]*N; FR=np.hypot(fx,fy)
def band(lo,hi,seed,aniso=None):
    """Tileable noise with features between lo and hi metres across, 0..1."""
    r=np.random.default_rng(seed).normal(size=(N,N))
    f=np.fft.fft2(r); k_lo=METRES/hi; k_hi=METRES/lo
    fr=FR if aniso is None else np.hypot(fx*aniso[0],fy*aniso[1])
    m=np.exp(-((np.log(fr+1e-6)-np.log(np.sqrt(k_lo*k_hi)))**2)/(2*(np.log(k_hi/k_lo)/2.2)**2))
    v=np.real(np.fft.ifft2(f*m)); v=(v-v.min())/(v.max()-v.min()); return v
def norm(v): return (v-v.min())/(v.max()-v.min()+1e-9)
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def stones(count,rmin,rmax,seed):
    """Tileable scattered stones: returns height 0..1 (0 between stones) and an id map for colour."""
    r=np.random.default_rng(seed); h=np.zeros((N,N)); ident=np.zeros((N,N))
    yy,xx=np.mgrid[0:N,0:N]
    for i in range(count):
        cx,cy=r.uniform(0,N,2); rad=r.uniform(rmin,rmax)*N/METRES; ang=r.uniform(0,np.pi); sq=r.uniform(0.6,1.0)
        x0=int(cx-rad*1.5); y0=int(cy-rad*1.5); w=int(rad*3)+2
        ys=(np.arange(y0,y0+w)%N); xs=(np.arange(x0,x0+w)%N)
        dx=(np.arange(x0,x0+w)-cx)[None,:]; dy=(np.arange(y0,y0+w)-cy)[:,None]
        u=dx*np.cos(ang)+dy*np.sin(ang); v=(-dx*np.sin(ang)+dy*np.cos(ang))/sq
        d=np.sqrt(u*u+v*v)/rad; s=np.clip(1-d,0,1)**0.55*r.uniform(0.6,1.0)
        cur=h[np.ix_(ys,xs)]; new=s>cur
        cur[new]=s[new]; h[np.ix_(ys,xs)]=cur
        idc=ident[np.ix_(ys,xs)]; idc[new]=r.uniform(0.2,1.0); ident[np.ix_(ys,xs)]=idc
    return h,ident
def col(*rgb): return np.array(rgb,dtype=float)[None,None,:]
def lerp(a,b,t): return a+(b-a)*t[...,None]
def save(name,rgb,height,strength):
    height=norm(height)
    gx=(np.roll(height,-1,1)-np.roll(height,1,1)); gy=(np.roll(height,-1,0)-np.roll(height,1,0))
    n=np.dstack([-gx*strength*N/64,-gy*strength*N/64,np.ones_like(gx)]); n/=np.linalg.norm(n,axis=2,keepdims=True)
    Image.fromarray((np.clip(np.dstack([rgb,height]),0,1)*255).astype(np.uint8),'RGBA').save(f'{OUT}/{name}_albedo.png')
    Image.fromarray(((n*0.5+0.5)*255).astype(np.uint8),'RGB').save(f'{OUT}/{name}_normal.png')
def textures():
    # 0 grass: clumps half a metre to two metres across, tufts, a few darker clover patches. No single blades.
    clump=band(0.5,2.2,1); tuft=band(0.12,0.4,2); fine=band(0.03,0.09,3); patch=band(2.5,7,4)
    h=norm(clump*0.6+tuft*0.35+fine*0.12)
    g=lerp(col(0.10,0.20,0.045),col(0.26,0.40,0.10),ss(0.15,0.9,h))
    g=lerp(g,col(0.06,0.17,0.06),ss(0.62,0.8,patch)*0.6)             # clover
    g=lerp(g,col(0.33,0.36,0.12),ss(0.7,0.9,band(1.5,4,5))*0.35)     # sun-bleached tips
    g*= (0.82+0.36*fine)[...,None]
    save('0_grass',g,h,1.4)
    # 1 dry grass: straw laid in one direction, thin enough that earth shows between.
    lay=band(0.08,0.9,11,aniso=(0.25,1.6)); cl=band(0.6,2.5,12); bare=ss(0.70,0.84,band(0.25,0.9,13))
    h=norm(lay*0.55+cl*0.45)*(1-bare*0.6)
    d=lerp(col(0.34,0.29,0.11),col(0.62,0.54,0.24),ss(0.2,0.9,h)); d=lerp(d,col(0.30,0.22,0.13),bare*0.85)
    d=lerp(d,col(0.22,0.30,0.09),ss(0.68,0.9,band(1.2,3.5,14))*0.5)  # green survivors
    save('1_dry_grass',d,h,1.2)
    # 2 dirt: lumpy soil with pebbles and a few roots of darker damp earth.
    lump=band(0.25,1.4,21); grit=band(0.03,0.1,22); st,idm=stones(260,0.03,0.11,23)
    h=norm(lump*0.7+grit*0.15); h=np.maximum(h*0.75,st*0.9+0.1*(st>0))
    e=lerp(col(0.25,0.17,0.10),col(0.46,0.34,0.21),ss(0.1,0.9,lump)); e*= (0.85+0.3*grit)[...,None]
    e=lerp(e,col(0.13,0.085,0.05),ss(0.6,0.85,band(1.5,5,24))*0.6)
    e=np.where((st>0.05)[...,None],lerp(col(0.33,0.31,0.28),col(0.60,0.57,0.52),idm)*(0.6+0.5*st)[...,None],e)
    save('2_dirt',e,h,1.6)
    # 3 packed earth: a trodden track. Smooth, pale, with ruts along it and fine cracks.
    rut=band(0.3,3.0,31,aniso=(0.12,1.8)); smooth=band(1.0,4,32); fine=band(0.03,0.08,33)
    cr=band(0.25,0.7,34); crack=(1-ss(0.0,0.02,np.abs(cr-0.5)))*ss(0.45,0.7,band(1.5,4,36))
    h=norm(rut*0.6+smooth*0.4)*(1-crack*0.5)
    p=lerp(col(0.36,0.27,0.16),col(0.58,0.47,0.31),ss(0.15,0.9,h)); p*= (0.9+0.2*fine)[...,None]
    p=lerp(p,col(0.20,0.14,0.08),crack*0.7)
    st,idm=stones(60,0.025,0.07,35); p=np.where((st>0.05)[...,None],lerp(col(0.4,0.38,0.34),col(0.66,0.63,0.58),idm)*(0.65+0.45*st)[...,None],p)
    save('3_packed_earth',p,np.maximum(h,st),1.0)
    # 4 scree: broken grey rock, big stones over small, dark gaps.
    big,idb=stones(150,0.12,0.36,41); small,ids=stones(2600,0.04,0.10,42); tiny,idt=stones(5000,0.015,0.04,45)
    h=np.maximum(big,small*0.55); idm=np.where(big>small*0.55,idb,ids); idm=np.where(h>tiny*0.3,idm,idt); h=np.maximum(h,tiny*0.3)
    s=lerp(col(0.30,0.29,0.27),col(0.62,0.60,0.56),idm); s=lerp(s,col(0.46,0.40,0.32),ss(0.5,0.8,band(1,4,43))*0.5)
    s*= (0.6+0.55*ss(0.0,0.7,h))[...,None]; s=np.where((h<0.04)[...,None],col(0.21,0.18,0.15)*np.ones_like(s),s)
    s*= (0.88+0.24*band(0.03,0.08,44))[...,None]
    save('4_scree',s,h,2.2)
    # 5 meadow: taller, lusher grass with flowers, for variety inside the green.
    clump=band(0.4,1.6,51); tuft=band(0.1,0.3,52); h=norm(clump*0.55+tuft*0.45)
    m=lerp(col(0.07,0.17,0.04),col(0.20,0.36,0.07),ss(0.15,0.9,h))
    fl,idm=stones(420,0.018,0.04,53); warm=(idm>0.6)[...,None]
    m=np.where((fl>0.25)[...,None],np.where(warm,col(0.85,0.70,0.18),col(0.88,0.88,0.82))*np.ones_like(m),m)
    save('5_meadow',m,np.maximum(h,fl*0.9),1.5)
def control():
    """Paints the patch: where each layer goes, from the map's own cells. 4 px a metre, 128 m square."""
    cells=np.fromfile(sys.argv[1],dtype=np.uint8).reshape(500,500)
    X0,Z0,SIZE,PPM=10,172,128,4      # cell origin of the patch
    c=cells[Z0:Z0+SIZE,X0:X0+SIZE]; up=lambda a: ndi.zoom(a.astype(float),PPM,order=1)
    P=SIZE*PPM; r=np.random.default_rng(3)
    def dist(mask): return up(ndi.distance_transform_edt(~mask))            # metres to the nearest such cell
    def noise(scale,seed):
        n=np.random.default_rng(seed).normal(size=(P,P)); n=ndi.gaussian_filter(n,scale*PPM,mode='wrap'); return norm(n)
    rock=dist((c==4)|(c==7)); forest=dist(c==3); water=dist(c==1); desert=dist(c==2); open_=up((c==0)|(c==2)|(c==3))
    yy,xx=np.mgrid[0:P,0:P]/PPM
    def seg(ax,az,bx,bz):
        px,pz=xx-(ax-X0),yy-(az-Z0); dx,dz=bx-ax,bz-az; t=np.clip((px*dx+pz*dz)/(dx*dx+dz*dz),0,1)
        return np.hypot(px-t*dx,pz-t*dz)
    depot=(66,242); mine=(66,222)
    track=np.minimum.reduce([seg(*depot,*mine),seg(*depot,96,250),seg(96,250,138,262),seg(*depot,52,262),seg(52,262,36,292),seg(*depot,40,236)])
    wob=(noise(3,1)-0.5)*3.0
    earth=ss(2.6,1.0,track+wob)                                             # the trodden way itself
    yard=ss(13,7,np.hypot(xx-(depot[0]-X0),yy-(depot[1]-Z0))+(noise(2,2)-0.5)*7)
    earth=np.maximum(earth,yard*0.9)
    dirt=np.maximum.reduce([ss(4.5,1.5,track+wob)*0.9, ss(3.5,0.5,forest+(noise(1.5,3)-0.5)*4)*0.85, ss(0.70,0.92,noise(2.5,4)*0.7+noise(0.6,14)*0.3)*0.7, ss(3.0,0.8,water+(noise(2,9)-0.5)*2)])
    scree=ss(6.5,1.0,rock+(noise(1.2,5)-0.5)*6)
    scree=np.maximum(scree,ss(0.80,0.9,noise(1.0,6))*ss(16,6,rock)*0.9)       # stray stones further out
    dry=np.maximum(ss(0.48,0.80,noise(6,7)*0.75+noise(1.2,17)*0.25), ss(9,2,desert+(noise(2,8)-0.5)*5)*0.9)
    meadow=ss(0.60,0.78,noise(5,10))*ss(4,10,track)*ss(3,8,rock)
    rag=lambda w,seed,lo=0.45: np.clip(w*(lo+(1.15-lo)*noise(0.35,seed))+w*w*0.25,0,1)
    dry=rag(dry,21)*0.85; dirt=rag(dirt,22); scree=rag(scree,23,0.6); meadow=rag(meadow,24); earth=rag(earth,25,0.75)
    a=np.dstack([dry,dirt,earth,scree]); b=np.dstack([meadow,np.zeros((P,P)),np.zeros((P,P))])
    Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8),'RGBA').save(f'{OUT}/control_a.png')
    Image.fromarray((np.clip(b,0,1)*255).astype(np.uint8),'RGB').save(f'{OUT}/control_b.png')
    # A picture of the paint for people: one colour a layer.
    pal=[(0.20,0.36,0.09),(0.62,0.54,0.24),(0.33,0.22,0.12),(0.58,0.47,0.31),(0.5,0.5,0.5),(0.9,0.8,0.2)]
    img=np.ones((P,P,3))*np.array(pal[0])
    for w,pc in ((dry,pal[1]),(meadow,pal[5]),(dirt,pal[2]),(earth,pal[3]),(scree,pal[4])): img=img*(1-w[...,None])+np.array(pc)*w[...,None]
    img[up(c==4)>0.5]=(0.15,0.15,0.17); img[up(c==1)>0.5]=(0.1,0.25,0.45); img[up(c==3)>0.5]*=0.6
    Image.fromarray((img*255).astype(np.uint8)).save(f'{OUT}/control_preview.png')
textures(); control(); print('done')
