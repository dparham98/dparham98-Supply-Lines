import math,re,sys
D="scenes/gameplay/"
S=0.6; LEN=10.0*S; R=25.0*S; W=4.0*S/ (0.6*5*0.6) # unused
SX=0.6*0.8; SZ=0.75   # width 4 of authored 5; length 10 of authored 8
STEP=LEN/2; OVER=1.06
def fmt(v):
    s=("%.6f"%v).rstrip("0").rstrip("."); return s if s not in("-0","") else "0"
def xf(rows,o): return "Transform3D(%s)"%",".join(fmt(v) for v in rows+list(o))
def chord(side,start,end):
    # model placed at start, pointing along the chord, length OVER*chord
    dx=end[0]-start[0]; dz=end[1]-start[1]; c=math.hypot(dx,dz)
    sn=dx/c*1.0; cs=dz/c   # tangent (side*sin, cos) already includes side
    sl=OVER*c/8.0
    # z column = sl*(sn,0,cs); x column = SX*(cs,0,-sn)
    rows=[SX*cs,0,sl*sn, 0,0.6,0, -SX*sn,0,sl*cs]
    return xf(rows,(start[0],0,start[1]))
OV='straight_length = 10.0\ncurve_radius = 25.0\ntrack_width = 4.0\nfork_straight_length = 30.0\n'
def cname(path): return path.replace("track_","track_compact_")
def header(path):
    t=open(D+path).read(); i=t.index('[node name="Visuals"'); h=t[:i]
    h=re.sub(r'(kind = "[a-z0-9_]+"\n)',lambda m:m.group(1)+OV,h,1)
    return h,t
def write(path,models,owner,rot):
    h,_=header(path)
    h=h.replace('maglev_track_curve.glb','maglev_track_straight.glb')
    out=h+'[node name="Visuals" type="Node3D" parent="."]\n'
    for i,m in enumerate(models):
        out+='[node name="Model%d" parent="Visuals" instance=ExtResource("model")]\ntransform = %s\n'%(i,m)
    out+='[node name="Owner" type="MeshInstance3D" parent="Visuals"]\nposition = Vector3(%s,0.332,%s)\n'%(fmt(owner[0]),fmt(owner[1]))
    if rot: out+='rotation = Vector3(0,%s,0)\n'%fmt(rot)
    out+='mesh = SubResource("owner_mesh")\n'
    open(D+cname(path),"w").write(out)
def arcpts(side,radius,turn,n):
    return [(side*(radius-radius*math.cos(turn*i/n)),radius*math.sin(turn*i/n)) for i in range(n+1)]
def owner_at(side,pt,a): return (pt[0]+side*(-math.cos(a))*1.0,pt[1]+math.sin(a)*1.0)
# curve
n=12; pts=arcpts(1,R,math.pi/2,n)
write("track_curve.tscn",[chord(1,pts[i],pts[i+1]) for i in range(n)],owner_at(1,pts[n//2],math.pi/4),math.pi/4)
# turn45
a,b=2.0,4.0
r=a*STEP/(math.sqrt(2)-1); arc=r*math.pi/4; run=b*STEP*math.sqrt(2)-r
for name,side in(("left",1),("right",-1)):
    pts=arcpts(side,r,math.pi/4,6)
    end=pts[-1]; K=6; endpt=(end[0]+side*run*math.sin(math.pi/4),end[1]+run*math.cos(math.pi/4))
    ms=[chord(side,pts[i],pts[i+1]) for i in range(6)]+[chord(side,pts[6],endpt)]
    mid=arcpts(side,r,math.pi/8,1)[1]
    write("track_turn45_%s.tscn"%name,ms,owner_at(side,mid,math.pi/8),0)
# diagonal
h,_=header("track_diagonal.tscn"); L=STEP*math.sqrt(2)
write("track_diagonal.tscn",[xf([SX,0,0,0,0.6,0,0,0,L/8],(0,0,0))],(-1.0,L/2),0)
# straight, forks: rescale model node and owner
def sub(path,old,new):
    t=open(D+cname(path)).read() if __import__("os").path.exists(D+cname(path)) else header(path)[1]
    if "straight_length = 10.0" not in t: t=re.sub(r'(kind = "[a-z0-9_]+"\n)',lambda m:m.group(1)+OV,t,1)
    assert old in t,(path,old); open(D+cname(path),"w").write(t.replace(old,new))
sub("track_straight.tscn","Transform3D(0.6,0,0,0,0.6,0,0,0,0.6,0,0,0)","Transform3D(%s,0,0,0,0.6,0,0,0,%s,0,0,0)"%(fmt(SX),fmt(SZ)))
sub("track_straight.tscn","Vector3(-1.257,0.332,2.4)","Vector3(-1,0.332,3)")
for f in("left","right"):
    p="track_fork_%s.tscn"%f
    sub(p,"Transform3D(0.6,0,0,0,0.6,0,0,0,0.6,0,0,0)","Transform3D(0.75,0,0,0,0.75,0,0,0,0.75,0,0,0)")
    t=open(D+cname(p)).read(); m=re.search(r'position = Vector3\(([-\d.]+),0.332,([-\d.]+)\)',t)
    x=float(m.group(1))*1.25; z=float(m.group(2))*1.25
    open(D+cname(p),"w").write(t.replace(m.group(0),"position = Vector3(%s,0.332,%s)"%(fmt(x),fmt(z))))
