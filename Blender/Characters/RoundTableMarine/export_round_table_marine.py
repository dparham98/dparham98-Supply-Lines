"""Export RoundTableMarine.blend -> assets/models/units/round_table_marine.glb
and render a matching 860x1000 transparent studio bust portrait -> assets/ui/portraits/round_table_marine.png.

Run headlessly from the repo root:
  blender --background Blender/Characters/RoundTableMarine/RoundTableMarine.blend --python Blender/Characters/RoundTableMarine/export_round_table_marine.py
"""

import json
import struct
import sys
from pathlib import Path
import bpy
from mathutils import Quaternion, Vector

REPO_ROOT = Path(__file__).resolve().parents[3]
LIB_DIR = REPO_ROOT / "Blender" / "lib"
if str(LIB_DIR) not in sys.path:
    sys.path.insert(0, str(LIB_DIR))
import painterly_bake

BLEND_PATH = REPO_ROOT / "Blender" / "Characters" / "RoundTableMarine" / "RoundTableMarine.blend"
GLB_OUT = REPO_ROOT / "assets" / "models" / "units" / "round_table_marine.glb"
PORTRAIT_OUT = REPO_ROOT / "assets" / "ui" / "portraits" / "round_table_marine.png"


def reset_pose(rig):
    for pb in rig.pose.bones:
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
        pb.scale = (1.0, 1.0, 1.0)
    bpy.context.view_layer.update()


def print_muzzle_diagnostics(rig):
    ad = rig.animation_data
    prev_action, prev_nla = ad.action, ad.use_nla
    try:
        ad.use_nla = False
        ad.action = None
        reset_pose(rig)

        mb_rest = rig.data.bones["muzzle"]
        fwd_rest = (mb_rest.tail_local - mb_rest.head_local).normalized()
        # Blender (x, y, z) -> glTF / Godot skeleton rest space (x, z, -y)
        print(
            f"BIND_POSE muzzle fwd Blender=({fwd_rest.x:+.4f}, {fwd_rest.y:+.4f}, {fwd_rest.z:+.4f}) "
            f"-> Godot gun_rest_axis = Vector3({fwd_rest.x:.4f}, {fwd_rest.z:.4f}, {-fwd_rest.y:.4f})"
        )

        if "Shoot" in bpy.data.actions:
            ad.action = bpy.data.actions["Shoot"]
            for fr in (0, 5, 6, 10):
                bpy.context.scene.frame_set(fr)
                bpy.context.view_layer.update()
                pb_m = rig.pose.bones["muzzle"]
                mh = rig.matrix_world @ pb_m.head
                md = ((rig.matrix_world @ pb_m.tail) - mh).normalized()
                print(
                    f"  Shoot f{fr:02d}: muzzle_head=({mh.x:+.3f}, {mh.y:+.3f}, {mh.z:+.3f}) "
                    f"fwd_Blender=({md.x:+.4f}, {md.y:+.4f}, {md.z:+.4f})"
                )
    finally:
        ad.use_nla = prev_nla
        ad.action = prev_action


def export_glb(rig):
    ad = rig.animation_data
    prev_action, prev_nla = ad.action, ad.use_nla
    prev_sel = [o for o in bpy.data.objects if o.select_get()]
    prev_act = bpy.context.view_layer.objects.active
    try:
        ad.use_nla = False
        ad.action = None
        reset_pose(rig)
        bpy.context.scene.frame_set(0)
        bpy.context.view_layer.update()

        export_meshes = [ch for ch in rig.children_recursive if ch.type == 'MESH']
        if "--no-bake" not in sys.argv:
            painterly_bake.bake_model(
                export_meshes,
                "round_table_marine",
                faction="knights",
                resolution=1024,
                ao_distance=0.48,
                bevel_radius=0.028,
                tile_meters=0.50,
                samples=32,
            )

        bpy.ops.object.select_all(action='DESELECT')
        export_objs = [rig] + export_meshes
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
                export_image_format='AUTO',
            )
    finally:
        ad.use_nla = prev_nla
        ad.action = prev_action
        bpy.ops.object.select_all(action='DESELECT')
        for o in prev_sel:
            if o.name in bpy.data.objects:
                o.select_set(True)
        bpy.context.view_layer.objects.active = prev_act

    with open(GLB_OUT, "rb") as f:
        f.read(12)
        chunk_len, _ = struct.unpack("<I4s", f.read(8))
        data = json.loads(f.read(chunk_len).decode("utf-8"))
    print("EXPORTED GLB:", GLB_OUT)
    print("  meshes:", [m.get("name") for m in data.get("meshes", [])])
    print("  animations:", [a.get("name") for a in data.get("animations", [])])
    print("  joints:", len(data["skins"][0]["joints"]) if data.get("skins") else 0)


def render_portrait(rig):
    """Render an 860x1000 transparent studio bust portrait in bind pose using Cycles CPU."""
    scene = bpy.context.scene
    ad = rig.animation_data
    prev_action, prev_nla = ad.action, ad.use_nla
    prev_engine = scene.render.engine
    prev_device = scene.cycles.device if hasattr(scene, "cycles") else None
    prev_samples = scene.cycles.samples if hasattr(scene, "cycles") else None
    prev_denoise = scene.cycles.use_denoising if hasattr(scene, "cycles") else None
    prev_film = scene.render.film_transparent
    prev_rx, prev_ry, prev_rp = (
        scene.render.resolution_x,
        scene.render.resolution_y,
        scene.render.resolution_percentage,
    )
    prev_cam = scene.camera
    prev_world = scene.world

    temp_objs = []
    temp_world = None
    hidden_restore = []
    try:
        ad.use_nla = False
        ad.action = None
        reset_pose(rig)

        for o in bpy.data.objects:
            if o != rig and o.parent != rig and o.type == 'MESH' and not o.hide_render:
                o.hide_render = True
                hidden_restore.append(o)

        temp_world = bpy.data.worlds.new("_RTM_PortraitWorld")
        temp_world.use_nodes = True
        bg = temp_world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs["Color"].default_value = (0.38, 0.42, 0.50, 1.0)
            bg.inputs["Strength"].default_value = 0.45
        scene.world = temp_world

        def add_light(name, energy, color, loc, target_pt, size=1.4):
            ld = bpy.data.lights.new(name, type='AREA')
            ld.energy = energy
            ld.color = color
            ld.size = size
            lo = bpy.data.objects.new(name, ld)
            scene.collection.objects.link(lo)
            lo.location = Vector(loc)
            lo.rotation_euler = (Vector(target_pt) - lo.location).normalized().to_track_quat('-Z', 'Y').to_euler()
            temp_objs.append(lo)

        aim_pt = Vector((0.02, -0.02, 1.56))
        add_light("_PKey",  95.0, (1.00, 0.94, 0.86), ( 1.45, -1.95, 2.55), aim_pt, 1.4)
        add_light("_PFill", 38.0, (0.80, 0.88, 1.00), (-1.55, -1.65, 1.70), aim_pt, 1.6)
        add_light("_PRim",  72.0, (0.90, 0.94, 1.00), (-0.75, +1.55, 2.35), aim_pt, 1.2)

        cam_d = bpy.data.cameras.new("_PortraitCam")
        cam_d.lens = 72.0
        cam_o = bpy.data.objects.new("_PortraitCam", cam_d)
        scene.collection.objects.link(cam_o)
        cam_o.location = Vector((0.86, -2.24, 1.78))
        cam_o.rotation_euler = (Vector((0.06, -0.02, 1.49)) - cam_o.location).normalized().to_track_quat('-Z', 'Y').to_euler()
        temp_objs.append(cam_o)
        scene.camera = cam_o

        scene.render.engine = 'CYCLES'
        scene.cycles.device = 'CPU'
        scene.cycles.samples = 32
        scene.cycles.use_denoising = True
        scene.render.film_transparent = True
        scene.render.resolution_x = 860
        scene.render.resolution_y = 1000
        scene.render.resolution_percentage = 100
        scene.render.image_settings.file_format = 'PNG'
        scene.render.image_settings.color_mode = 'RGBA'
        PORTRAIT_OUT.parent.mkdir(parents=True, exist_ok=True)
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
        if hasattr(scene, "cycles") and prev_device is not None:
            scene.cycles.device = prev_device
            scene.cycles.samples = prev_samples
            scene.cycles.use_denoising = prev_denoise
        scene.render.film_transparent = prev_film
        scene.render.resolution_x = prev_rx
        scene.render.resolution_y = prev_ry
        scene.render.resolution_percentage = prev_rp
        ad.use_nla = prev_nla
        ad.action = prev_action


def main():
    rig = bpy.data.objects.get("Marine_Rig")
    if rig is None:
        bpy.ops.wm.open_mainfile(filepath=str(BLEND_PATH))
        rig = bpy.data.objects["Marine_Rig"]
    print_muzzle_diagnostics(rig)
    if "--skip-portrait" not in sys.argv:
        render_portrait(rig)
    export_glb(rig)


if __name__ == "__main__":
    main()
