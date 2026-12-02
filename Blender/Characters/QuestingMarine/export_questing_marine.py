"""Export QuestingMarine.blend -> assets/models/units/questing_marine.glb
and render the matching 860x1000 transparent bust portrait -> assets/ui/portraits/questing_marine.png.
"""

import json
import math
import struct
from pathlib import Path
import bpy
from mathutils import Vector

REPO_ROOT = Path(__file__).resolve().parents[3]
BLEND_PATH = REPO_ROOT / "Blender" / "Characters" / "QuestingMarine" / "QuestingMarine.blend"
GLB_OUT = REPO_ROOT / "assets" / "models" / "units" / "questing_marine.glb"
PORTRAIT_OUT = REPO_ROOT / "assets" / "ui" / "portraits" / "questing_marine.png"


def export_glb(rig):
    ad = rig.animation_data
    prev_action, prev_nla = ad.action, ad.use_nla
    prev_sel = [o for o in bpy.data.objects if o.select_get()]
    prev_act = bpy.context.view_layer.objects.active
    try:
        # Ensure Rest is the default pose on frame 0 during export
        ad.use_nla = False
        ad.action = bpy.data.actions["Rest"]
        bpy.context.scene.frame_set(0)
        bpy.context.view_layer.update()

        bpy.ops.object.select_all(action='DESELECT')
        export_objs = [rig] + [ch for ch in rig.children_recursive if ch.type == 'MESH']
        for o in export_objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = rig

        GLB_OUT.parent.mkdir(parents=True, exist_ok=True)
        with bpy.context.temp_override(object=rig, active_object=rig, selected_objects=export_objs):
            bpy.ops.export_scene.gltf(
                filepath=str(GLB_OUT),
                export_format='GLB',
                use_selection=True,
                export_apply=True,
                export_yup=True,
                export_lights=False,
                export_cameras=False,
                export_animations=True,
                export_animation_mode='ACTIONS',
                export_def_bones=False,
                export_force_sampling=True,
                export_optimize_animation_size=False,
                export_skins=True,
                export_materials='EXPORT',
            )
    finally:
        ad.use_nla = prev_nla
        ad.action = prev_action
        bpy.ops.object.select_all(action='DESELECT')
        for o in prev_sel:
            if o.name in bpy.data.objects:
                o.select_set(True)
        bpy.context.view_layer.objects.active = prev_act

    # Verify glTF JSON chunk
    with open(GLB_OUT, "rb") as f:
        f.read(12)
        chunk_len, _ = struct.unpack("<I4s", f.read(8))
        data = json.loads(f.read(chunk_len).decode("utf-8"))
    print("EXPORTED GLB:", GLB_OUT)
    print("  meshes:", [m.get("name") for m in data.get("meshes", [])])
    print("  animations:", [a.get("name") for a in data.get("animations", [])])
    print("  joints:", len(data["skins"][0]["joints"]) if data.get("skins") else 0)
    for m in data.get("materials", []):
        if "Flash" in m.get("name", "") or "Amber" in m.get("name", ""):
            print("  mat:", m.get("name"), "alphaMode:", m.get("alphaMode"), "emissive:", m.get("emissiveFactor"), "ext:", m.get("extensions"))


def render_portrait(rig):
    """Render clean 860x1000 transparent studio bust portrait matching existing HUD portrait style."""
    scene = bpy.context.scene
    ad = rig.animation_data
    prev_action = ad.action
    prev_engine = scene.render.engine
    prev_film = scene.render.film_transparent
    prev_rx, prev_ry, prev_rp = scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage
    prev_cam = scene.camera
    prev_world = scene.world

    temp_objs = []
    temp_world = None
    try:
        ad.use_nla = False
        ad.action = bpy.data.actions["Rest"]
        bpy.context.scene.frame_set(0)
        bpy.context.view_layer.update()

        # Hide stray unparented helpers like Icosphere during portrait render
        hidden_restore = []
        for o in bpy.data.objects:
            if o != rig and o.parent != rig and o.type == 'MESH' and not o.hide_render:
                o.hide_render = True
                hidden_restore.append(o)

        # Studio neutral world with subtle fill
        temp_world = bpy.data.worlds.new("_PortraitWorld")
        temp_world.use_nodes = True
        bg = temp_world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs["Color"].default_value = (0.36, 0.38, 0.42, 1.0)
            bg.inputs["Strength"].default_value = 0.65
        scene.world = temp_world

        # Three-point studio lighting (warm key, cool rim, gentle front-bottom fill)
        def add_light(name, ltype, energy, color, loc, target_pt, size=1.2):
            ld = bpy.data.lights.new(name, type=ltype)
            ld.energy = energy
            ld.color = color
            if ltype == 'AREA':
                ld.size = size
            lo = bpy.data.objects.new(name, ld)
            scene.collection.objects.link(lo)
            lo.location = Vector(loc)
            lo.rotation_euler = (Vector(target_pt) - lo.location).normalized().to_track_quat('-Z', 'Y').to_euler()
            temp_objs.append(lo)

        aim_pt = Vector((0.02, -0.02, 1.62))
        add_light("_PKey",  'AREA', 75.0, (1.00, 0.96, 0.90), ( 1.45, -1.75, 2.35), aim_pt, 1.4)
        add_light("_PFill", 'AREA', 26.0, (0.82, 0.90, 1.00), (-1.50, -1.45, 1.65), aim_pt, 1.6)
        add_light("_PRim",  'AREA', 48.0, (0.85, 0.92, 1.00), (-0.85, +1.55, 2.25), aim_pt, 1.2)

        # Crisp portrait bust camera (3/4 heroic bust showing full Option B Sallet, fin, chest core & full starburst emblem!)
        cam_d = bpy.data.cameras.new("_PortraitCam")
        cam_d.lens = 82.0
        cam_o = bpy.data.objects.new("_PortraitCam", cam_d)
        scene.collection.objects.link(cam_o)
        cam_o.location = Vector((0.62, -2.35, 1.78))
        cam_o.rotation_euler = (Vector((0.06, -0.02, 1.65)) - cam_o.location).normalized().to_track_quat('-Z', 'Y').to_euler()
        temp_objs.append(cam_o)
        scene.camera = cam_o

        scene.render.engine = 'BLENDER_EEVEE_NEXT'
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = 64
        scene.render.film_transparent = True
        scene.render.resolution_x = 860
        scene.render.resolution_y = 1000
        scene.render.resolution_percentage = 100
        scene.render.image_settings.file_format = 'PNG'
        scene.render.image_settings.color_mode = 'RGBA'
        scene.render.filepath = str(PORTRAIT_OUT)
        bpy.ops.render.render(write_still=True)
        print("RENDERED PORTRAIT:", PORTRAIT_OUT)
    finally:
        for o in hidden_restore:
            o.hide_render = False
        for o in temp_objs:
            data = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            if isinstance(data, bpy.types.Light):
                bpy.data.lights.remove(data)
            elif isinstance(data, bpy.types.Camera):
                bpy.data.cameras.remove(data)
        scene.world = prev_world
        if temp_world:
            bpy.data.worlds.remove(temp_world)
        scene.camera = prev_cam
        scene.render.engine = prev_engine
        scene.render.film_transparent = prev_film
        scene.render.resolution_x = prev_rx
        scene.render.resolution_y = prev_ry
        scene.render.resolution_percentage = prev_rp
        ad.action = prev_action


def main():
    rig = bpy.data.objects.get("Marine_Rig")
    if rig is None:
        bpy.ops.wm.open_mainfile(filepath=str(BLEND_PATH))
        rig = bpy.data.objects["Marine_Rig"]
    export_glb(rig)
    render_portrait(rig)


if __name__ == "__main__":
    main()
