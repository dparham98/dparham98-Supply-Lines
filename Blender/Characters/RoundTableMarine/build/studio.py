"""Disposable studio for design comparison. Run after refine.py or on the packed file."""
from pathlib import Path
import bpy,sys
from math import pi,sin,cos
from mathutils import Vector as V
sys.path.insert(0,str(Path(__file__).resolve().parent))
import review
s=bpy.context.scene
flags=review.args
out=Path(flags[-1])
def stage():
    bg=next(n for n in s.world.node_tree.nodes if n.type=='MIX_SHADER')
    s.world.node_tree.links.remove(bg.inputs[0].links[0])
    bg.inputs[0].default_value=0
    bg.inputs[1].links[0].from_node.inputs[0].default_value=(.101,.095,.093,1)
    wall=bpy.data.materials.new('Mocha • cyc')
    wall.use_nodes=True
    bs=wall.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(.122,.107,.10,1)
    bs.inputs['Roughness'].default_value=.85
    bs.inputs['Emission Color'].default_value=(.088,.07,.064,1)
    bs.inputs['Emission Strength'].default_value=.52
    path=[(-8,0),(1,0)]+[(1+1.15*sin(i*pi/64),1.15*(1-cos(i*pi/64))) for i in range(1,33)]+[(2.15,6)]
    mesh=bpy.data.meshes.new('Cyc')
    mesh.from_pydata([(x,y,z-.001) for y,z in path for x in (-10,10)],[],
                     [(i,i+1,i+3,i+2) for i in range(0,len(path)*2-2,2)])
    for p in mesh.polygons:p.use_smooth=True
    mesh.materials.append(wall)
    c=bpy.data.objects.new('Cyclorama',mesh)
    s.collection.objects.link(c)
    return c

def render(cam,w,h,spp,tag):
    review.render(cam,w,h,spp,out/(tag+'.png'),0)
if __name__=='__main__':
    review.select('Rest')
    if 'eyes' in flags:render('Portrait',600,712,14,'test')
    c=stage()
    if 'proof' in flags:
        from mathutils import Matrix
        rig=review.r
        def transform(x,angle):return Matrix.Translation((x,0,0)) @ Matrix.Rotation(angle*pi/180,4,'Z')
        # Keep the live rig and performance untouched. A second rig instance is
        # only used in memory while rendering the simultaneous back view.
        rig2=rig.copy()
        s.collection.objects.link(rig2)
        for obj in list(rig.children):
            if obj.type!='MESH':continue
            twin=obj.copy()
            s.collection.objects.link(twin)
            twin.parent=rig2
            for mod in twin.modifiers:
                if mod.type=='ARMATURE':mod.object=rig2
        rig2.matrix_world=transform(.65,146)
        rig.matrix_world=transform(-.651,-13.5)
        cam=bpy.data.objects['Harness']
        cam.location=(0,-8.9,1.28)
        cam.rotation_euler=(V((0,0,.939))-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.lens=106
        def point(name,location,target,energy,size):
            o=bpy.data.objects[name]
            o.location=location
            o.rotation_euler=(V(target)-o.location).to_track_quat('-Z','Y').to_euler()
            o.data.energy=energy
            o.data.size=size
        point('Silk',(-2.11,-1.62,2.94),(-.37,0,1.11),104,1.37)
        point('Fill',(2.3,-1.96,2.48),(.6,.17,1.33),35,1.84)
        point('Edge',(1.67,.74,2.75),(.55,.1,1.46),82,.9)
        point('Strip',(-1.9,.9,1.78),(-.6,0,1.4),54,1.24)
        point('Eyes',(-.617,-1.02,1.76),(-.665,0,1.73),.53,.17)
        bpy.data.objects['Strip'].data.color=(.96,.93,1)
        bpy.data.objects['Fill'].data.color=(1,.965,.933)
        if 'large' in flags:render('Harness',2700,1800,52,'Turnaround')
        else:render('Harness',1230,820,14,'study')
    for cam,tag in [('Performance','face'),('Harness','front'),('Reverse','back')]:
        if tag in flags:
            c.rotation_euler.z=bpy.data.objects[cam].rotation_euler.z
            if 'large' in flags:
                render(cam,1200,1200 if tag=='face' else 1800,40,cam)
            else:render(cam,720 if tag=='face' else 650,720 if tag=='face' else 990,16,tag)


    if 'poses' in flags:
        for act,cam,i,f in [('Run','Harness','stride',5),('Portrait_Command','Performance','command',55),('Portrait_Inspect','Portrait','inspect',31)]:
            review.select(act)
            c.rotation_euler.z=bpy.data.objects[cam].rotation_euler.z
            review.render(cam,510,720 if cam=='Harness' else 510,10,out/(i+'.png'),f)


    if 'angles' in flags or 'dialogue' in flags:
        from math import radians
        cam=bpy.data.objects['Performance']
        def view(deg,pitch=0):
            a=radians(deg)
            cam.location=(1.105*sin(a),-.051-1.105*cos(a),1.753+pitch)
            cam.rotation_euler=(V((0,-.051,1.749))-cam.location).to_track_quat('-Z','Y').to_euler()
            c.rotation_euler.z=cam.rotation_euler.z
        if 'angles' in flags:
            review.select('Rest')
            for deg,tag in [(0,'FrontFace'),(34,'ThreeQuarter'),(83,'Profile')]:
                view(deg,.019)
                dim=1050 if 'large' in flags else 540
                render('Performance',dim,dim,36 if 'large' in flags else 14,tag)
        if 'dialogue' in flags:
            view(17,.017)
            for act,f in [('Command',9),('Command',16),('Command',27),('Command',35),('Command',55),('Inspect',32)]:
                review.select('Portrait_'+act)
                review.render('Performance',420,420,10,out/(act+str(f)+'.png'),f)

