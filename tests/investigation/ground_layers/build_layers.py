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
def tones(v,cols,soft=0.035):
    """Painted look: v (0..1) is cut into flat tones with soft edges, like brush shapes, instead of a smooth ramp."""
    n=len(cols); out=col(*cols[0])*np.ones((N,N,3)); qs=[np.quantile(v,(i+1)/n) for i in range(n-1)]
    for i,q in enumerate(qs): out=lerp(out,col(*cols[i+1])*np.ones((N,N,3)),ss(q-soft,q+soft,v))
    return out
def painted_stones(base,h,st,idm,dark,light,rim=0.16):
    """Stones as a painter draws them: a flat face, a lit top-left edge, a dark rim underneath."""
    face=lerp(col(*dark),col(*light),np.round(idm*3)/3)
    lit=np.clip((np.roll(st,3,0)-st)+(np.roll(st,3,1)-st),-1,1)          # light from the top left
    face=face*(1+0.9*np.clip(-lit,0,0.3)[...,None])*(1-0.8*np.clip(lit,0,0.35)[...,None])
    out=np.where((st>rim)[...,None],face,base)
    edge=(st>0.02)&(st<=rim); out=np.where(edge[...,None],base*0.55,out)
    return out,np.maximum(h,np.where(st>rim,0.6+0.4*st,h))
def textures():
    # Painted and a little exaggerated: few flat tones, shapes half a metre to three metres across, almost no fine
    # noise. The ground stays in the middle of the value range so dark and light units both stand off it.
    # 0 grass
    v=norm(band(1.6,5.5,1)*0.85+band(0.5,1.2,2)*0.15)
    g=tones(v,[(0.255,0.42,0.105),(0.285,0.455,0.115),(0.315,0.49,0.13)],0.09)
    stroke=ss(0.80,0.86,band(0.12,0.5,3,aniso=(1.8,0.35)))                 # a few darker blade strokes
    g=lerp(g,col(0.22,0.38,0.09)*np.ones_like(g),stroke*0.35)
    blade=band(0.06,0.32,6,aniso=(2.6,0.28)); g=g*(1+0.30*(ss(0.55,0.8,blade)-ss(0.2,0.45,1-blade)))[...,None]
    save('0_grass',g,norm(v+blade*0.25),0.7)
    # Exaggerated grass: tufts of a few fat tapered blades, big enough to see from the play camera. Three strengths.
    for name,count,length,width,strength in (('bold',300,(0.45,0.8),0.085,0.75),('bolder',520,(0.55,1.0),0.11,0.9),('tufts',170,(0.7,1.2),0.13,1.0)):
        r=np.random.default_rng(61); light=np.zeros((N,N)); alpha=np.zeros((N,N)); ppm=N/METRES
        for i in range(count):
            bx,by=r.uniform(0,N,2)
            for k in range(r.integers(3,6)):
                ang=r.uniform(-0.75,0.75); ln=r.uniform(*length)*ppm; wd=width*ppm*r.uniform(0.8,1.2)
                ox=bx+r.uniform(-0.12,0.12)*ppm; dx,dy=np.sin(ang),-np.cos(ang)        # blades lean up the screen
                x0=int(min(ox,ox+dx*ln)-wd-2); y0=int(by-ln-wd-2); w=int(abs(dx)*ln+2*wd+5); h=int(ln+2*wd+5)
                xs=np.arange(x0,x0+w); ys=np.arange(y0,y0+h); px=xs[None,:]-ox; py=ys[:,None]-by
                t=(px*dx+py*dy)/ln; side=np.abs(px*dy-py*dx); half=wd*0.5*(1-np.clip(t,0,1))**0.7
                a=np.clip((half-side)+0.5,0,1)*((t>=0)&(t<=1)); tone=0.25+0.75*np.clip(t,0,1)
                ix=np.ix_(ys%N,xs%N); cur=alpha[ix]; win=a>cur
                la=light[ix]; la[win]=np.broadcast_to(tone,a.shape)[win]; light[ix]=la; cur[win]=a[win]; alpha[ix]=cur
        base=tones(v,[(0.255,0.42,0.105),(0.285,0.455,0.115),(0.315,0.49,0.13)],0.09)
        blade_col=lerp(col(0.17,0.32,0.08)*np.ones_like(base),col(0.44,0.62,0.17)*np.ones_like(base),light)
        gb=lerp(base,blade_col,alpha*strength)
        save('0_grass_'+name,gb,norm(v*0.6+alpha*light*0.6),0.9)
    # 1 dry grass
    v=norm(band(1.4,5,11)*0.85+band(0.4,1.0,12,aniso=(0.4,1.5))*0.15)
    d=tones(v,[(0.50,0.47,0.17),(0.55,0.51,0.19),(0.60,0.55,0.22)],0.09)
    d=lerp(d,col(0.30,0.38,0.11)*np.ones_like(d),ss(0.70,0.85,band(1.5,4,14))*0.35)
    blade=band(0.06,0.34,16,aniso=(0.28,2.6)); d=d*(1+0.26*(ss(0.55,0.8,blade)-ss(0.2,0.45,1-blade)))[...,None]
    save('1_dry_grass',d,norm(v+blade*0.25),0.7)
    # 2 dirt
    v=norm(band(1.2,4.5,21)*0.85+band(0.4,1.0,22)*0.15)
    e=tones(v,[(0.37,0.26,0.16),(0.41,0.29,0.18),(0.45,0.32,0.20)],0.08)
    grain=band(0.02,0.05,26); e=e*(0.93+0.14*grain)[...,None]
    st,idm=stones(35,0.05,0.12,23); e,h=painted_stones(e,v*0.5,st,idm,(0.42,0.39,0.35),(0.66,0.63,0.57))
    save('2_dirt',e,h,0.8)
    # 3 rock slab: the bare stone at a mountain's foot, in big cracked plates.
    v=norm(band(1.0,3.5,31)); cr=band(0.6,1.8,34); crack=1-ss(0.0,0.03,np.abs(cr-0.5))
    r=tones(v,[(0.36,0.35,0.34),(0.43,0.42,0.40),(0.50,0.49,0.46)]); r=lerp(r,col(0.20,0.19,0.19)*np.ones_like(r),crack*0.8)
    r=lerp(r,col(0.34,0.40,0.22)*np.ones_like(r),ss(0.72,0.8,band(0.8,2.5,35))*0.5)   # moss
    save('3_rock_slab',r,v*(1-crack*0.6),0.9)
    # 4 scree
    v=norm(band(0.6,2.0,43)); base=tones(v,[(0.30,0.27,0.23),(0.36,0.33,0.28)])
    small,ids=stones(900,0.05,0.11,42); base,h=painted_stones(base,v*0.3,small,ids,(0.40,0.39,0.37),(0.56,0.55,0.52),0.2)
    big,idb=stones(110,0.16,0.38,41); sc,h=painted_stones(base,h,big,idb,(0.46,0.45,0.43),(0.68,0.67,0.63),0.12)
    save('4_scree',sc,h,1.2)
    # 5 meadow
    v=norm(band(1.4,5,51)*0.85+band(0.5,1.2,52)*0.15)
    m=tones(v,[(0.21,0.39,0.10),(0.24,0.42,0.105),(0.27,0.455,0.115)],0.09)
    fl,idm=stones(60,0.035,0.055,53); pet=(fl>0.3)[...,None]; mid=(fl>0.75)[...,None]
    m=np.where(pet,np.where((idm>0.6)[...,None],col(0.95,0.80,0.25),col(0.95,0.95,0.90))*np.ones_like(m),m); m=np.where(mid,col(0.85,0.55,0.15)*np.ones_like(m),m)
    blade=band(0.06,0.32,56,aniso=(2.6,0.28)); m=np.where(pet,m,m*(1+0.30*(ss(0.55,0.8,blade)-ss(0.2,0.45,1-blade)))[...,None])
    save('5_meadow',m,norm(v+blade*0.25),0.7)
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
    earth=ss(3.2,0.6,rock+(noise(1.0,31)-0.5)*3)                             # bare slab right at the rock
    yard=ss(13,7,np.hypot(xx-(depot[0]-X0),yy-(depot[1]-Z0))+(noise(2,2)-0.5)*7)
    dirt=np.maximum.reduce([ss(3.5,0.5,forest+(noise(1.5,3)-0.5)*4)*0.85, ss(0.70,0.92,noise(2.5,4)*0.7+noise(0.6,14)*0.3)*0.7, ss(3.0,0.8,water+(noise(2,9)-0.5)*2)])
    scree=ss(7.5,2.0,rock+(noise(1.2,5)-0.5)*6)
    scree=np.maximum(scree,ss(0.80,0.9,noise(1.0,6))*ss(16,6,rock)*0.9)       # stray stones further out
    dry=np.maximum(ss(0.48,0.80,noise(6,7)*0.75+noise(1.2,17)*0.25), ss(9,2,desert+(noise(2,8)-0.5)*5)*0.9)
    meadow=ss(0.60,0.78,noise(5,10))*ss(3,8,rock)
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
