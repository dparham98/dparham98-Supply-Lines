"""Export RoundTableMarine.blend -> assets/models/units/round_table_marine.glb.
The animated portrait and matching still are built separately by build/pack.py.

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
BLEND_PATH = REPO_ROOT / "Blender" / "Characters" / "RoundTableMarine" / "RoundTableMarine.blend"
GLB_OUT = REPO_ROOT / "assets" / "models" / "units" / "round_table_marine.glb"
PORTRAIT_OUT = REPO_ROOT / "assets" / "ui" / "portraits" / "round_table_marine.png"
# The game's clips: Run, Shoot and the menu's Inspect. Idle is the bind pose, which the Inspect clip ends on and the
# animator measures the rifle's aim from, so the Rest take stays out (as in the earlier model). The Portrait_* takes
# are for the HUD clips that build/pack.py renders.
GAME_CLIPS = {"Run", "Shoot", "Inspect"}
# The mouth's interior is never seen from the game camera.
HIDDEN_PREFIXES = ("Dental arch", "Gums", "Palate", "Tongue")
# Codex's sculpt is portrait weight (about 1.6 million triangles once the face's subdivision is applied). For the game
# camera the export thins it to about GAME_TRIANGLES (the earlier game model had 88,000): subdivision off, the hair
# (mostly under the sallet) to HAIR triangles a part, then every other part over SMALL triangles shares the rest by the
# square root of its size, so the big sculpted parts (the shoulder dragons, the greaves) keep enough to hold their
# shape. Parts with shape keys or a vertex-group mask keep theirs.
GAME_TRIANGLES = 80000
SMALL = 2000
HAIR = {"Alden • swept crown": 4000, "Alden • sideburn.L": 600, "Alden • sideburn.R": 600}


def mesh_triangles(ob):
    graph = bpy.context.evaluated_depsgraph_get()
    mesh = ob.evaluated_get(graph).to_mesh()
    mesh.calc_loop_triangles()
    count = len(mesh.loop_triangles)
    ob.evaluated_get(graph).to_mesh_clear()
    return count


def reduce_for_game(objects):
    for ob in objects:
        for mod in ob.modifiers:
            if mod.type == 'SUBSURF':
                mod.show_viewport = mod.show_render = False
    bpy.context.view_layer.update()
    counts = {ob: mesh_triangles(ob) for ob in objects}
    before = sum(counts.values())
    fixed = [ob for ob in objects if counts[ob] <= SMALL or (ob.data.shape_keys is not None)
             or any(m.type == 'MASK' for m in ob.modifiers)]
    thin = [ob for ob in objects if ob not in fixed]
    targets = {ob: HAIR[ob.name] for ob in thin if ob.name in HAIR}
    rest = [ob for ob in thin if ob not in targets]
    budget = GAME_TRIANGLES - sum(counts[ob] for ob in fixed) - sum(targets.values())
    scale = budget / max(1.0, sum(counts[ob] ** 0.5 for ob in rest))
    for ob in rest:
        targets[ob] = scale * counts[ob] ** 0.5
    share = min(targets[ob] / counts[ob] for ob in thin) if thin else 1.0
    for ob in thin:
        ratio = max(0.01, min(1.0, targets[ob] / counts[ob]))
        if ratio >= 1.0:
            continue
        if ob.data.users > 1:
            ob.data = ob.data.copy()
        collapse = ob.modifiers.new("game_collapse", 'DECIMATE')
        collapse.ratio = ratio
        collapse.use_collapse_triangulate = True
        # Collapse the rest mesh, before the armature, so the weights are carried onto the kept vertices.
        with bpy.context.temp_override(object=ob, active_object=ob):
            bpy.ops.object.modifier_move_to_index(modifier=collapse.name, index=0)
            bpy.ops.object.modifier_apply(modifier=collapse.name)
    bpy.context.view_layer.update()
    print("REDUCED marine", before, "->", sum(mesh_triangles(ob) for ob in objects), "triangles; smallest share", round(share, 4))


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


# Codex's harness is 44 skinned parts; each would be its own node and draw calls in the game. The export joins them
# into the earlier model's pieces: the face and hair as Head, the rifle and sword alone, everything else as Armor.
HEAD_PREFIXES = ("Alden", "Brow", "Upper lashes", "Lower lashes", "Slate")
ALONE = ("Rifle", "Sword")


def join_for_game(objects):
    for ob in objects:
        for mod in [m for m in ob.modifiers if m.type != 'ARMATURE']:
            if not mod.show_viewport:
                ob.modifiers.remove(mod)
                continue
            with bpy.context.temp_override(object=ob, active_object=ob):
                bpy.ops.object.modifier_apply(modifier=mod.name)
    groups = {"Head": [], "Armor": []}
    for ob in objects:
        if ob.name in ALONE:
            continue
        groups["Head" if ob.name.startswith(HEAD_PREFIXES) else "Armor"].append(ob)
    joined = [ob for ob in objects if ob.name in ALONE]
    for name, members in groups.items():
        if not members:
            continue
        target = next((ob for ob in members if ob.name == name), members[0])
        if len(members) > 1:
            with bpy.context.temp_override(active_object=target, object=target, selected_objects=members,
                                           selected_editable_objects=members):
                bpy.ops.object.join()
        target.name = name
        target.data.name = name
        joined.append(target)
    print("JOINED marine", len(objects), "parts ->", sorted(o.name for o in joined))
    return joined


# Codex's finishes run their colour, roughness and metal through node graphs (noise, mixes, ramps), which glTF exports
# as plain white. The export resolves each to one flat value, the infantry's flat look: mixes by their blend mode and
# factor, ramps read at their input, ranges by their middle, noise as 0.5. Finishes built on an image (the face, the eyes)
# are left to the exporter, which follows the image.
def _value(socket, depth=0):
    if not socket.is_linked or depth > 12:
        v = socket.default_value
        return tuple(v) if hasattr(v, "__len__") else v
    link = socket.links[0]
    node, out = link.from_node, link.from_socket
    def inp(*names):
        for name in names:
            for s in node.inputs:
                if s.name == name and s.enabled:
                    return _value(s, depth + 1)
        return None
    def blend(mode, a, b, t):
        ca = a if isinstance(a, tuple) else (a, a, a, 1.0)
        cb = b if isinstance(b, tuple) else (b, b, b, 1.0)
        ops = {
            'MULTIPLY': lambda x, y: x * y,
            'ADD': lambda x, y: x + y,
            'SUBTRACT': lambda x, y: x - y,
            'SCREEN': lambda x, y: 1 - (1 - x) * (1 - y),
            'DARKEN': min,
            'LIGHTEN': max,
        }
        op = ops.get(mode)
        mixed = tuple(op(x, y) for x, y in zip(ca, cb)) if op else cb
        return tuple(x + (y - x) * t for x, y in zip(ca, mixed))
    def lerp(a, b, t):
        if isinstance(a, tuple) and isinstance(b, tuple):
            return tuple(x + (y - x) * t for x, y in zip(a, b))
        if isinstance(a, tuple):
            a = a[0]
        if isinstance(b, tuple):
            b = b[0]
        return a + (b - a) * t
    t = node.type
    if t in ('MIX_RGB', 'MIX'):
        fac = inp("Fac", "Factor")
        fac = fac[0] if isinstance(fac, tuple) else (fac if fac is not None else 0.5)
        if t == 'MIX':
            a = [s for s in node.inputs if s.name == "A" and s.enabled]
            b = [s for s in node.inputs if s.name == "B" and s.enabled]
            va, vb = _value(a[0], depth + 1), _value(b[0], depth + 1)
            if node.data_type != 'RGBA':
                return lerp(va, vb, fac)
            return blend(node.blend_type, va, vb, fac)
        return blend(node.blend_type, inp("Color1"), inp("Color2"), fac)
    if t == 'VALTORGB':
        at = inp("Fac")
        at = at[0] if isinstance(at, tuple) else (at if at is not None else 0.5)
        c = tuple(node.color_ramp.evaluate(at))
        return c[3] if out.name == "Alpha" else c
    if t == 'MAP_RANGE':
        lo, hi = inp("To Min"), inp("To Max")
        return lerp(lo, hi, 0.5) if lo is not None else 0.5
    if t == 'RGB':
        return tuple(out.default_value)
    if t == 'VALUE':
        return out.default_value
    if t in ('BRIGHTCONTRAST', 'HUE_SAT', 'GAMMA', 'INVERT', 'CURVE_RGB'):
        return inp("Color")
    if t == 'MATH':
        return inp("Value")
    return 0.5 if out.type == 'VALUE' else (0.5, 0.5, 0.5, 1.0)


def _uses_image(socket, depth=0):
    if not socket.is_linked or depth > 12:
        return False
    node = socket.links[0].from_node
    return node.type == 'TEX_IMAGE' or any(_uses_image(s, depth + 1) for s in node.inputs)


def flatten_finishes(objects):
    done = set()
    for ob in objects:
        for slot in ob.material_slots:
            m = slot.material
            if m is None or m in done or not m.use_nodes:
                continue
            done.add(m)
            bsdf = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if bsdf is None:
                continue
            for name in ("Base Color", "Roughness", "Metallic"):
                sock = bsdf.inputs[name]
                if not sock.is_linked or _uses_image(sock):
                    continue
                v = _value(sock)
                for link in list(sock.links):
                    m.node_tree.links.remove(link)
                if name == "Base Color":
                    sock.default_value = v if isinstance(v, tuple) else (v, v, v, 1.0)
                else:
                    sock.default_value = max(0.0, min(1.0, v[0] if isinstance(v, tuple) else v))
            normal = bsdf.inputs["Normal"]
            if normal.is_linked and not _uses_image(normal):
                for link in list(normal.links):
                    m.node_tree.links.remove(link)
    print("FLATTENED marine finishes", len(done))


def export_glb(rig):
    ad = rig.animation_data
    prev_action, prev_nla = ad.action, ad.use_nla
    # Kept by name: background runs remove the takes the game does not use, which may include this one.
    prev_action = prev_action.name if prev_action else None
    prev_sel = [o for o in bpy.data.objects if o.select_get()]
    prev_act = bpy.context.view_layer.objects.active
    try:
        ad.use_nla = False
        ad.action = None
        reset_pose(rig)
        bpy.context.scene.frame_set(0)
        bpy.context.view_layer.update()

        bpy.ops.object.select_all(action='DESELECT')
        export_objs = [rig] + [ch for ch in rig.children_recursive
                               if ch.type == 'MESH' and not ch.name.startswith(HIDDEN_PREFIXES)]
        # Only the game clips go into the GLB. In background runs (nothing is saved) the portrait takes are
        # removed from memory first, since the exporter writes every action the rig can play.
        if bpy.app.background:
            for action in [a for a in bpy.data.actions if a.name not in GAME_CLIPS]:
                bpy.data.actions.remove(action)
            if "--full-detail" not in sys.argv:
                reduce_for_game([o for o in export_objs if o.type == 'MESH'])
            flatten_finishes([o for o in export_objs if o.type == 'MESH'])
            meshes = join_for_game([o for o in export_objs if o.type == 'MESH'])
            export_objs = [rig] + meshes
            bpy.ops.object.select_all(action='DESELECT')
            for o in export_objs:
                o.select_set(True)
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
        ad.action = bpy.data.actions.get(prev_action) if prev_action else None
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
    # Checked before export_glb, which drops the portrait takes from memory in background runs.
    has_portrait = "Portrait_Inspect" in bpy.data.actions
    export_glb(rig)
    # Preserve the matching lakeside still when exporting the updated rig.
    if not has_portrait:
        render_portrait(rig)


if __name__ == "__main__":
    main()
