"""Create scrubbable construction, gate deployment, idle and destruction clips."""
from math import radians
import bpy
from mathutils import Vector

def animate(collection):
    scene=bpy.context.scene
    scene.render.fps=24
    scene.frame_start=0
    scene.frame_end=100
    scene.frame_set(0)
    for ob in collection.objects:
        ob.animation_data_clear()
    for action in list(bpy.data.actions):
        if action.users==0: bpy.data.actions.remove(action)
    for index, ob in enumerate(sorted(collection.objects,key=lambda o:o.name)):
        home=ob.location.copy()
        rotation=ob.rotation_euler.copy()
        name=ob.name
        roof=name in ("Sky_canopy","Roof_Dragon_in_Flight","Command_gallery","Academy_fascia_lettering")
        door=name.startswith("portal_door")
        direction=-1 if name.endswith("_L") else 1
        start=0 if name=="plinth" else 10 + int(roof)*28 + int(door)*5
        if name.startswith("Court_"): start=61
        if name.startswith("Roof_Dragon") or name=="Academy_fascia_lettering": start=65
        end=min(100,start + (28 if roof or name.startswith("Court_") else 43))
        normal=(tuple(home),tuple(rotation),(1,1,1))
        def transform(dx=0,dy=0,dz=0,tilt=0,roll=0,scale=(1,1,1)):
            return ((home.x+dx,home.y+dy,home.z+dz),(rotation.x+tilt,rotation.y+roll,rotation.z),scale)
        motion={
            "Idle":[(0,normal),(96,normal)],
            "Build":[(0,transform(dz=-4.5,scale=(.002,.002,.002))),
                     (start,transform(dz=-4.5,scale=(.002,.002,.002))),
                     (start+5,transform(dz=-.13-home.z,scale=(.77,.77,.012))),
                     (end,normal),(100,normal)],
            "Print":[(0,normal),(72,normal)],
            "Die":[(0,normal),(4+index%4,normal),(28,transform(dx=.076*direction,dz=-.26 if roof else -.09,
                      tilt=radians(-4 if roof else 0),roll=radians(5*direction if roof else 0))),
                   (41,transform(dx=.10*direction,dz=-.80 if roof else -.20,tilt=radians(-5 if roof else 0))),
                   (64,transform(dz=-7,scale=(.63,.63,.54)))],
        }
        if door:
            opened=transform(dx=direction*.982)
            motion["Print"]=[(0,normal),(16,normal),(42,opened),(52,opened),(71,normal),(72,normal)]
        if name=="Entry_lamps":
            motion["Idle"]=[(0,normal),(48,transform(scale=(1,1,.78))),(96,normal)]
        for label, keys in motion.items():
            for frame, (loc,rot,scale) in keys:
                ob.location=loc
                ob.rotation_euler=rot
                ob.scale=scale
                for prop in ("location","rotation_euler","scale"):
                    ob.keyframe_insert(prop,frame=frame)
            ad=ob.animation_data
            action=ad.action
            action.name=f"{name} | {label}"
            layer=ad.nla_tracks.new()
            layer.name=label
            strip=layer.strips.new(label,0,action)
            strip.name=label
            strip.extrapolation="NOTHING"
            ad.action=None
            ob.location,ob.rotation_euler,ob.scale=normal
    scene.frame_set(0)
    bpy.context.view_layer.update()

if __name__=="__main__":
    animate(bpy.data.collections["chapterhouse"])
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_mainfile()
