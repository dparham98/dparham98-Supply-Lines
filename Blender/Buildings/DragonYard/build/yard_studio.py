"""Reproducible lighting and cameras, kept out of the game collections."""
import bpy
from pathlib import Path
from math import sin, cos, radians
from mathutils import Vector
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from yard_fabrication import Assembly, finish

OUT = Path(__file__).resolve().parents[3]/'Previews'/'DragonYard'
scene = bpy.context.scene


def device():
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for api in ('OPTIX','CUDA','HIP','METAL'):
        try:
            prefs.compute_device_type = api
        except TypeError:
            continue
        prefs.get_devices()
        if any(d.type == api for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == api
            scene.cycles.device = 'GPU'
            return


def setup():
    studio = bpy.data.collections['Photography']
    world = bpy.data.worlds.new('Courtyard • soft sky')
    world.use_nodes = True
    scene.world = world
    bg = world.node_tree.nodes['Background']
    path = Path(bpy.utils.system_resource('DATAFILES'))/'studiolights'/'world'/'courtyard.exr'
    if path.exists():
        hdr = world.node_tree.nodes.new('ShaderNodeTexEnvironment')
        hdr.location = (-580,300)
        hdr.image = bpy.data.images.load(str(path))
        hdr.image.pack()
        world.node_tree.links.new(hdr.outputs[0],bg.inputs[0])
        bg.inputs[1].default_value = .34
    else:
        bg.inputs[0].default_value = (.53,.64,.81,1)

    def aim(o, pos, target):
        studio.objects.link(o)
        o.location = pos
        o.rotation_euler = (Vector(target)-Vector(pos)).to_track_quat('-Z','Y').to_euler()

    def light(name, xyz, size, power, tint, sun=False):
        data = bpy.data.lights.new(name, 'SUN' if sun else 'AREA')
        data.color, data.energy = tint,power
        if sun:
            data.angle = size
        else:
            data.shape = 'DISK'
            data.size = size
        aim(bpy.data.objects.new(name,data),xyz,(0,0,1.67))

    light('Autumn sun',(-8,-9,8),.076,3.75,(1,.78,.53),True)
    light('High cloud',(5,-1,8),6,630,(.63,.76,1))
    light('Warm bounce',(-6,-6,3),4,240,(1,.8,.58))
    light('Horizon',(-6,6,6),4,460,(1,.76,.48))

    def camera(name, az, alt, distance, target, lens, ortho=None):
        az,alt = radians(az),radians(alt)
        cam = bpy.data.cameras.new(name)
        cam.lens = lens
        if ortho:
            cam.type = 'ORTHO'
            cam.ortho_scale = ortho
        loc = Vector(target)+distance*Vector((sin(az)*cos(alt),-cos(az)*cos(alt),sin(alt)))
        aim(bpy.data.objects.new(name,cam),loc,target)
    camera('Facade',25,13,20.9,(0,-.07,1.535),74)
    camera('RTS • 50 degrees',0,50,38,(0,0,1.68),65,8.5)
    camera('Rear',-137,29,20,(0,0,1.45),65)
    camera('Gilt detail',9,4,6.9,(-.945,-2.64,2.989),62)
    camera('Operating',32,32,22,(0,0,1.48),69)
    scene.camera = bpy.data.objects['Facade']

    stone = finish('Paving • honed basalt',(.215,.204,.194),.17,.41,grain=1.32)
    p = Assembly()
    p.box(stone,0,0,-.08,500,500,.139,0)
    for i in range(-14,24):
        for j in range(-12,12):
            p.box(stone,1.23*(j+i%2*.5),i*.761,-.032,1.225,.756,.06,.003)
    p.make('Apron • display only',group='Photography',segments=1)
    for ob in studio.objects:
        ob.hide_set(True)
    scene.render.engine = 'CYCLES'
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.cycles.samples = 64
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = -.39
    scene.render.resolution_x,scene.render.resolution_y = 2400,1600
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = '//../../Previews/DragonYard/DragonYard.png'
    device()
    for area in bpy.context.screen.areas:
        if area.type != 'VIEW_3D':
            continue
        space = area.spaces.active
        space.region_3d.view_rotation = scene.camera.rotation_euler.to_quaternion()
        space.region_3d.view_location = (0,0,1.78)
        space.region_3d.view_distance = 11.4
        space.region_3d.view_perspective = 'ORTHO'
        space.shading.type = 'MATERIAL'
        space.shading.use_scene_lights = True
        space.shading.use_scene_world = False
        space.shading.studiolight_background_alpha = 0.0
        space.shading.color_type = 'MATERIAL'
        space.shading.show_cavity = True
        space.shading.cavity_type = 'WORLD'
        space.overlay.show_floor = False
        space.overlay.show_axis_x = False
        space.overlay.show_axis_y = False
        space.overlay.show_relationship_lines = False


def render(name, camera, width, samples):
    OUT.mkdir(exist_ok=True,parents=True)
    device()
    scene.camera = bpy.data.objects[camera]
    scene.cycles.samples = samples
    scene.render.resolution_x = width
    scene.render.resolution_y = round(width*{'Facade':2/3,'Rear':.72,'Gilt detail':.4}.get(camera,1))
    scene.render.filepath = str(OUT/(name+'.png'))
    bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    render('DragonYard','Facade',2400,56)
    render('DragonYard_RTS','RTS • 50 degrees',1440,32)
    render('DragonYard_rear','Rear',1500,32)
    render('DragonYard_relief','Gilt detail',1800,48)
    for ob in bpy.data.collections['dragon_yard'].all_objects:
        for track in ob.animation_data.nla_tracks:
            track.mute = track.name != 'Work'
    scene.frame_set(29)
    render('DragonYard_Work','Operating',1440,32)
