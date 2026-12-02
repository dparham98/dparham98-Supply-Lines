"""Render the Grail Sentinel's composed HUD portrait or full-figure review from its saved Blender model.

blender -b GrailSentinel.blend -P render_sentinel.py -- portrait output.png
blender -b GrailSentinel.blend -P render_sentinel.py -- figure output.png
"""
from pathlib import Path
import argparse
import math
import sys

import bpy
from mathutils import Vector


def area(scene, name, location, focus, power, width, height, color):
    lamp = bpy.data.lights.new(name, 'AREA')
    lamp.shape = 'RECTANGLE'
    lamp.size, lamp.size_y = width, height
    lamp.energy, lamp.color = power, color
    obj = bpy.data.objects.new(name, lamp)
    scene.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = (focus - obj.location).to_track_quat('-Z', 'Y').to_euler()


def floor_sweep(scene):
    profile = [(-8, -.012), (1.1, -.012)]
    for i in range(1, 17):
        angle = i * math.pi / 32
        profile.append((1.1 + math.sin(angle), .988 - math.cos(angle)))
    profile.append((2.1, 8))
    vertices = [(x, y, z) for y, z in profile for x in (-8, 8)]
    faces = [(i, i + 1, i + 3, i + 2) for i in range(0, len(vertices) - 2, 2)]
    mesh = bpy.data.meshes.new('Curved floor')
    mesh.from_pydata(vertices, [], faces)
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    sweep = bpy.data.objects.new('Slate studio floor', mesh)
    scene.collection.objects.link(sweep)
    material = bpy.data.materials.new('Matte slate')
    material.diffuse_color = (.064, .086, .118, 1)
    material.use_nodes = True
    shader = material.node_tree.nodes['Principled BSDF']
    shader.inputs['Base Color'].default_value = material.diffuse_color
    shader.inputs['Roughness'].default_value = .91
    sweep.data.materials.append(material)


def render(view, destination, draft):
    scene = bpy.context.scene
    rig = bpy.data.objects['Marine_Rig']
    rig.animation_data.use_nla = False
    portrait = view == 'portrait'
    rig.animation_data.action = bpy.data.actions['Mist' if portrait else 'Rest']
    scene.frame_set(5 if portrait else 1)
    if portrait:
        for mesh in rig.children_recursive:
            if mesh.type == 'MESH' and any(mat and mat.name.startswith('fx_') for mat in mesh.data.materials):
                mesh.hide_render = True
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 8 if draft else 48
    scene.cycles.use_denoising = True
    scene.cycles.seed = 19
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = -.52
    world = bpy.data.worlds.new('Cool ambient')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (.38, .48, .64, 1)
    world.node_tree.nodes['Background'].inputs[1].default_value = .16
    scene.world = world
    focus = Vector((.025, -.07, 1.50) if portrait else (0, -.07, 1.07))
    direction = Vector((-.49, -1, .12) if portrait else (-.36, -1, .13)).normalized()
    data = bpy.data.cameras.new('Portrait lens')
    cam = bpy.data.objects.new('Studio camera', data)
    scene.collection.objects.link(cam)
    cam.location = focus + direction * 4
    cam.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler()
    data.type = 'ORTHO'
    data.ortho_scale = 1.54 if portrait else 2.58
    scene.camera = cam
    key = Vector((0, -.03, 1.56))
    area(scene, 'Warm softbox', (-1.55,-1.85,3.15), key, 175, 1.05, 1.8, (1,.83,.66))
    area(scene, 'Cool fill', (1.4,-1.35,2.1), key, 51, 1.0, 1.4, (.67,.80,1))
    area(scene, 'Gold rim', (.65,1.15,2.95), key, 205, .9, 1.25, (1,.77,.46))
    area(scene, 'Left rim', (-1.3,.68,2.4), key, 105, .64, 1.35, (.52,.71,1))
    scene.render.film_transparent = portrait
    if not portrait:
        floor_sweep(scene)
    scene.render.resolution_x, scene.render.resolution_y = (860,1000) if portrait else (800,900)
    scene.render.resolution_percentage = 75 if draft else 100
    scene.render.image_settings.color_mode = 'RGBA' if portrait else 'RGB'
    scene.render.filepath = str(destination.resolve())
    destination.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('view', choices=('portrait','figure'))
    parser.add_argument('output', type=Path)
    parser.add_argument('--draft', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    render(args.view, args.output, args.draft)
