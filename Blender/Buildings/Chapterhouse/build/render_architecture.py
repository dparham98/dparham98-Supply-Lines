"""Render architectural plates from the playable Chapterhouse glTF in Blender 4.5."""
from math import atan2, cos, pi, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector

def material(name,color,rough):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    node=m.node_tree.nodes.get("Principled BSDF")
    node.inputs["Base Color"].default_value=(*color,1)
    node.inputs["Roughness"].default_value=rough
    return m

def lamp(name,pos,target,power,color,scale):
    data=bpy.data.lights.new(name,"AREA")
    data.shape="DISK"
    data.size=scale
    data.energy=power
    data.color=color
    ob=bpy.data.objects.new(name,data)
    bpy.context.scene.collection.objects.link(ob)
    ob.location=pos
    ob.rotation_euler=(Vector(target)-ob.location).to_track_quat("-Z","Y").to_euler()

def pose(scene,objects,clip,time):
    for ob in objects:
        ad=ob.animation_data
        if not ad: continue
        ad.action=None
        tracks=list(ad.nla_tracks)
        key=clip if any(t.name==clip for t in tracks) else "Idle"
        for t in tracks:
            t.is_solo=False
            t.mute=t.name!=key
    scene.frame_set(round(time*scene.render.fps/scene.render.fps_base))
    bpy.context.view_layer.update()

def render(source,dest,shots,draft):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(source))
    scene=bpy.context.scene
    objects=list(scene.objects)
    scene.render.fps=24
    scene.render.engine="CYCLES"
    scene.cycles.samples=10 if draft else 40
    scene.cycles.use_denoising=True
    scene.cycles.seed=11
    scene.view_settings.view_transform="AgX"
    scene.view_settings.look="AgX - Medium High Contrast"
    scene.view_settings.exposure=-.23
    world=bpy.data.worlds.new("Architectural studio skylight")
    world.use_nodes=True
    scene.world=world
    sun=world.node_tree.nodes.get("Background")
    sun.inputs[0].default_value=(.53,.65,.85,1)
    sun.inputs[1].default_value=.36
    lamp("Soft afternoon key",(-5,-6.4,10.5),(0,0,2.7),3600,(1.,.85,.66),7.2)
    lamp("North window",(6,-3.5,6.6),(0,0,2.5),2050,(.65,.79,1.),6.3)
    lamp("Lantern rim",(2.5,6,9.8),(0,0,3.4),4350,(1.,.82,.58),5.2)
    lamp("West clerestory",(-6.5,4.5,5.2),(0,0,2.3),1350,(.68,.87,1.),4.5)
    lamp("Entry fill",(0,-7,3.5),(0,-1.5,1.7),300,(1.,.86,.70),3.9)
    # A seamless slate sweep provides a horizon for hero and elevation views.
    profile=[(-50,-.006),(5,-.006)]
    for j in range(1,23):
        a=pi*j/44
        profile.append((5+4*sin(a),4*(1-cos(a))-.006))
    profile.append((9,30))
    mesh=bpy.data.meshes.new("Studio sweep")
    mesh.from_pydata([(x,y,z) for y,z in profile for x in (-45,45)],[],
                     [(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(profile)-1)])
    for f in mesh.polygons: f.use_smooth=True
    floor=bpy.data.objects.new("Slate floor",mesh)
    scene.collection.objects.link(floor)
    mesh.materials.append(material("Studio slate",(.027,.046,.064),.77))
    cam=bpy.data.objects.new("Architecture lens",bpy.data.cameras.new("Architecture lens"))
    scene.collection.objects.link(cam)
    scene.camera=cam
    settings={
        "front": ((-.55,-1,.88),"Idle",.42,(1220,1060),None,None),
        "reverse": ((.72,.95,.53),"Idle",.42,(1040,960),None,None),
        "training": ((-.13,-1,.88),"Print",1.87,(1160,980),(0,-1.00,1.24),6.95),
        "east": ((1,-.31,.29),"Idle",.42,(930,870),None,None),
        "rts": ((0,-.8391,1),"Idle",.42,(1040,960),None,None),
        "armory": ((.15,-1,.58),"Idle",.42,(1240,820),(0,-1.24,1.12),5.88),
        "heraldry": ((-.86,-.60,.91),"Idle",.42,(1040,800),(-.38,.83,3.17),5.77),
    }
    for name in shots.split(","):
        direction,clip,time,(w,h),aim,fixed=settings[name]
        pose(scene,objects,clip,time)
        d=Vector(direction).normalized()
        floor.rotation_euler.z=atan2(d.x,-d.y)
        rot=(-d).to_track_quat("-Z","Y")
        up=rot@Vector((0,1,0))
        right=rot@Vector((1,0,0))
        if aim is None:
            coords=[ob.matrix_world@v.co for ob in objects if ob.type=="MESH" for v in ob.data.vertices]
            xx=[p.dot(right) for p in coords]
            yy=[p.dot(up) for p in coords]
            aim=(max(xx)+min(xx))/2*right+(max(yy)+min(yy))/2*up+Vector((0,0,3)).dot(d)*d
            fixed=max(max(xx)-min(xx),(max(yy)-min(yy))*w/h)*1.14
        cam.location=Vector(aim)+d*25
        cam.rotation_euler=rot.to_euler()
        cam.data.type="ORTHO"
        cam.data.ortho_scale=fixed
        scene.render.resolution_x=w
        scene.render.resolution_y=h
        scene.render.resolution_percentage=43 if draft else 100
        scene.render.image_settings.file_format="PNG"
        scene.render.filepath=str(dest/(name+".png"))
        bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    args=sys.argv[sys.argv.index("--")+1:]
    render(Path(args[0]).resolve(),Path(args[1]).resolve(),args[2],"--draft" in args)
