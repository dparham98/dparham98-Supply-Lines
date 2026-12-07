"""Build the production Wyrm-Chariot (Hearth-Wain) levitating 6-unit transport platform
and export assets/models/units/hearth_wain.glb.

Orientation:
  Blender +Y = Forward (exports to Godot -Z, matching Supply Lines vehicles)
  Blender +X = Right   (exports to Godot +X)
  Blender +Z = Up      (exports to Godot +Y)

Usage:
  blender -b --factory-startup --python-exit-code 1 -P Blender/Vehicles/HearthWain/build/build_hearth_wain.py
"""
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Vector

ROOT_DIR = Path(__file__).resolve().parents[4]
BLEND_OUT = Path(__file__).resolve().parents[1] / "HearthWain.blend"
GLB_OUT = ROOT_DIR / "assets" / "models" / "units" / "hearth_wain.glb"


def make_mat(name, color, rough=0.35, metal=0.0, emit=None, emit_str=0.0, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if "Coat Weight" in bsdf.inputs and coat > 0.0:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.08
    if emit is not None and emit_str > 0.0:
        bsdf.inputs["Emission Color"].default_value = (*emit, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_str
    m.diffuse_color = (*color, 1.0)
    return m


def build_materials():
    return {
        "ivory":       make_mat("hw_ivory",          (0.88, 0.87, 0.82), rough=0.26, metal=0.08, coat=0.45),
        "pearl":       make_mat("hw_pearl_armor",    (0.93, 0.94, 0.97), rough=0.16, metal=0.22, coat=0.80),
        "slate":       make_mat("hw_slate",          (0.11, 0.13, 0.17), rough=0.36, metal=0.70),
        "deck":        make_mat("hw_deck",           (0.22, 0.25, 0.30), rough=0.55, metal=0.35),
        "glass":       make_mat("hw_glass",          (0.02, 0.15, 0.22), rough=0.06, metal=0.35, coat=0.75),
        "team":        make_mat("team_color",        (0.08, 0.32, 0.78), rough=0.18, metal=0.32, coat=0.75),
        "team_shadow": make_mat("team_color_shadow", (0.04, 0.18, 0.48), rough=0.24, metal=0.28, coat=0.55),
        "gold":        make_mat("brass",             (0.90, 0.70, 0.23), rough=0.18, metal=0.94, coat=0.35),
        "cyan":        make_mat("hw_grav_cyan",      (0.18, 0.90, 1.00), rough=0.12, metal=0.0,
                                emit=(0.15, 0.88, 1.00), emit_str=4.5),
        "amber":       make_mat("hw_hearth_amber",   (1.00, 0.65, 0.18), rough=0.16, metal=0.0,
                                emit=(1.00, 0.62, 0.16), emit_str=4.2),
    }


def link_to(obj, col, parent=None):
    col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def finalize_mesh(obj, col, parent=None, sharp=True):
    for p in obj.data.polygons:
        p.use_smooth = True
    if sharp:
        es = obj.modifiers.new("SharpArch", "EDGE_SPLIT")
        es.split_angle = math.radians(36.0)
    return link_to(obj, col, parent)


def add_box(col, parent, name, loc, size, mat, rot=(0, 0, 0), bevel=0.02):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(bevel, min(size) * 0.35),
                        segments=2, affect="EDGES", clamp_overlap=True)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    return finalize_mesh(obj, col, parent)


def add_cyl(col, parent, name, loc, r1, r2, h, segs, mat, rot=(0, 0, 0), bevel=0.0, sharp=True):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=h)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    return finalize_mesh(obj, col, parent, sharp=sharp)


def add_torus(col, parent, name, loc, major_r, minor_r, maj_seg, min_seg, mat, rot=(0, 0, 0)):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    rings = []
    for i in range(maj_seg):
        ang = 2.0 * math.pi * i / maj_seg
        ca, sa = math.cos(ang), math.sin(ang)
        ring = []
        for j in range(min_seg):
            phi = 2.0 * math.pi * j / min_seg
            rr = major_r + minor_r * math.cos(phi)
            ring.append(bm.verts.new((rr * ca, rr * sa, minor_r * math.sin(phi))))
        rings.append(ring)
    for i in range(maj_seg):
        r0, r1 = rings[i], rings[(i + 1) % maj_seg]
        for j in range(min_seg):
            jn = (j + 1) % min_seg
            bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    return finalize_mesh(obj, col, parent, sharp=False)


def add_poly(col, parent, name, pts_2d, depth, mat, loc=(0, 0, 0), rot=(0, 0, 0), axis="Y", bevel=0.015):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    if axis == "Z":
        v0 = [bm.verts.new((x, y, -depth * 0.5)) for x, y in pts_2d]
        v1 = [bm.verts.new((x, y,  depth * 0.5)) for x, y in pts_2d]
    elif axis == "Y":
        v0 = [bm.verts.new((x, -depth * 0.5, z)) for x, z in pts_2d]
        v1 = [bm.verts.new((x,  depth * 0.5, z)) for x, z in pts_2d]
    else:
        v0 = [bm.verts.new((-depth * 0.5, y, z)) for y, z in pts_2d]
        v1 = [bm.verts.new(( depth * 0.5, y, z)) for y, z in pts_2d]
    bm.faces.new(v0[::-1])
    bm.faces.new(v1)
    n = len(pts_2d)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((v0[i], v0[j], v1[j], v1[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    return finalize_mesh(obj, col, parent)


def add_brilliant_dragon_gate(col, parent, prefix, center, rot_euler, width, height, main_mat, sub_mat, M):
    """Multi-layered gated dragon-armor bulwark panel with proud gold crest & cyan lock seam."""
    rot_m = Euler(rot_euler, "XYZ").to_matrix()
    out_n = rot_m @ Vector((0, 1, 0))   # outward normal (+Y in panel local space)
    up_v = rot_m @ Vector((0, 0, 1))
    rt_v = rot_m @ Vector((1, 0, 0))
    c = Vector(center)
    hw, hh = width * 0.5, height * 0.5

    # Gate frame sill, top gold parapet rail, and vertical armored stanchions
    add_box(col, parent, f"{prefix}_FrameB", c - up_v * (hh * 0.86), (width * 1.02, 0.11, 0.12), M["slate"], rot=rot_euler, bevel=0.014)
    add_box(col, parent, f"{prefix}_FrameT", c + up_v * (hh * 0.90) - out_n * 0.02, (width * 0.96, 0.085, 0.075), M["gold"], rot=rot_euler, bevel=0.012)
    for sx in (-0.46, 0.46):
        add_box(col, parent, f"{prefix}_Post_{sx}", c + rt_v * (width * sx), (0.09, 0.12, height * 1.04), M["gold"], rot=rot_euler, bevel=0.014)
    add_box(col, parent, f"{prefix}_Lock", c - up_v * (hh * 0.68) + out_n * 0.055, (width * 0.78, 0.03, 0.045), M["cyan"], rot=rot_euler, bevel=0.005)

    # Lower overlapping dragon-scale apron
    low_pts = [(-hw * 0.86, -hh * 0.72), (hw * 0.86, -hh * 0.72), (hw * 0.92, hh * 0.18), (0.0, hh * 0.58), (-hw * 0.92, hh * 0.18)]
    add_poly(col, parent, f"{prefix}_BaseScale", low_pts, 0.052, sub_mat, loc=c + out_n * 0.02, rot=rot_euler, bevel=0.012)

    # Main faceted dragon-scale armor shield
    top_pts = [
        (-hw * 0.74, -hh * 0.42), (0.0, -hh * 0.64), (hw * 0.74, -hh * 0.42),
        (hw * 0.82, hh * 0.32), (hw * 0.46, hh * 0.84), (0.0, hh * 1.02),
        (-hw * 0.46, hh * 0.84), (-hw * 0.82, hh * 0.32),
    ]
    add_poly(col, parent, f"{prefix}_MainScale", top_pts, 0.055, main_mat, loc=c + out_n * 0.068, rot=rot_euler, bevel=0.014)

    # Proud mirror-gold dragon chevron & central dorsal spine ridge
    gold_v = [
        (-hw * 0.66, -hh * 0.12), (0.0, hh * 0.92), (hw * 0.66, -hh * 0.12),
        (hw * 0.50, -hh * 0.26), (0.0, hh * 0.60), (-hw * 0.50, -hh * 0.26),
    ]
    add_poly(col, parent, f"{prefix}_GoldCrest", gold_v, 0.038, M["gold"], loc=c + out_n * 0.105, rot=rot_euler, bevel=0.008)
    add_box(col, parent, f"{prefix}_GoldSpine", c + out_n * 0.115 + up_v * (hh * 0.12), (0.065, 0.045, height * 0.68), M["gold"], rot=rot_euler, bevel=0.01)


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    col = bpy.data.collections.new("HearthWain")
    scene.collection.children.link(col)
    M = build_materials()

    root = bpy.data.objects.new("chariot_root", None)
    link_to(root, col)

    # Floating main hull assembly at Z = 0.66 m hover clearance
    hz = 0.66
    hull = bpy.data.objects.new("hull", None)
    hull.location = (0.0, 0.0, hz)
    link_to(hull, col, root)

    # 1. Twin Forward-Swept Future-Tech Anti-Grav Catamaran Pontoons (Y = -2.45..+2.90, +Y = Forward)
    pontoon_profile = [
        (2.90, 0.14), (2.35, 0.50), (-2.15, 0.58), (-2.48, 0.44),
        (-2.36, 0.06), (2.46, 0.00),
    ]
    for side in (-1, 1):
        px = side * 1.56
        add_poly(col, hull, f"Pontoon_{side}", pontoon_profile, 0.60, M["ivory"], loc=(px, 0.0, 0.04), axis="X", bevel=0.04)
        add_box(col, hull, f"PontoonStripe_{side}", (px + side * 0.29, 0.12, 0.36), (0.06, 4.55, 0.14), M["team"], bevel=0.01)
        add_box(col, hull, f"PontoonGold_{side}",   (px + side * 0.30, 0.12, 0.48), (0.08, 4.72, 0.07), M["gold"], bevel=0.01)
        # Forward sculpted gold prow fin & cyan sensor slit
        add_box(col, hull, f"ProwFin_{side}",   (px, 2.74, 0.44), (0.12, 0.72, 0.32), M["gold"], rot=(math.radians(-24), 0, 0), bevel=0.02)
        add_box(col, hull, f"ProwLamp_{side}",  (px, 2.78, 0.24), (0.34, 0.08, 0.08), M["cyan"], bevel=0.01)
        # Full-length underside glowing cyan anti-grav levitation strip
        add_box(col, hull, f"GravStrip_{side}", (px, 0.16, 0.02), (0.26, 4.55, 0.06), M["cyan"], bevel=0.01)
        # Brass thermal cooling louvers on rear outer flanks
        for li in range(4):
            add_box(col, hull, f"Louver_{side}_{li}", (px + side * 0.31, -1.65 - li * 0.18, 0.28),
                    (0.05, 0.10, 0.24), M["gold"], rot=(0, 0, side * math.radians(12)), bevel=0.006)
        # Rear vectored plasma-cyan thruster ring
        add_cyl(col, hull, f"RearJet_{side}",  (px, -2.52, 0.34), 0.30, 0.24, 0.30, 16, M["slate"], rot=(math.radians(90), 0, 0), bevel=0.02)
        add_torus(col, hull, f"RearGlow_{side}", (px, -2.67, 0.34), 0.20, 0.042, 20, 8, M["cyan"], rot=(math.radians(90), 0, 0))
        # Deployable stabilizer anchors (front & rear) under each pontoon
        for tag, ay in (("F", 1.55), ("R", -1.45)):
            anc = bpy.data.objects.new(f"anchor_{tag}_{'L' if side < 0 else 'R'}", None)
            anc.location = (px, ay, 0.04)
            link_to(anc, col, hull)
            add_box(col, anc, f"AnchorFin_{tag}_{side}", (0.0, 0.0, -0.14), (0.24, 0.36, 0.28), M["slate"], bevel=0.02)
            add_box(col, anc, f"AnchorPad_{tag}_{side}", (0.0, 0.0, -0.28), (0.30, 0.42, 0.06), M["gold"], bevel=0.01)

    # 2. Spacious 6-Unit Open Armored Battle Deck (2.80 m wide x 4.42 m long, deck top at Z_local = 0.60 m)
    deck_z = 0.60
    add_box(col, hull, "DeckUnder", (0.0, 0.02, deck_z - 0.18), (2.96, 4.48, 0.24), M["slate"], bevel=0.03)
    add_box(col, hull, "DeckTop",   (0.0, 0.02, deck_z - 0.03), (2.82, 4.38, 0.06), M["deck"], bevel=0.01)
    # Recessed cyan tactical guide lanes along deck edges
    for side in (-1, 1):
        add_box(col, hull, f"DeckCyan_{side}", (side * 1.18, 0.02, deck_z + 0.008), (0.06, 4.10, 0.015), M["cyan"], bevel=0.002)

    # 6 Tactical Standing Pads + Named Anchor Empties (Slot_1..Slot_6) in clean 2 x 3 firing formation!
    slot_coords = [
        (-0.74,  1.26), ( 0.74,  1.26),
        (-0.74,  0.00), ( 0.74,  0.00),
        (-0.74, -1.26), ( 0.74, -1.26),
    ]
    for idx, (sx, sy) in enumerate(slot_coords, start=1):
        add_torus(col, hull, f"PadRing_{idx}", (sx, sy, deck_z + 0.012), 0.36, 0.022, 20, 6, M["gold"])
        add_cyl(col, hull, f"PadInner_{idx}", (sx, sy, deck_z + 0.006), 0.32, 0.32, 0.012, 16, M["slate"])
        slot = bpy.data.objects.new(f"Slot_{idx}", None)
        slot.location = (sx, sy, deck_z + 0.015)
        slot.empty_display_size = 0.25
        link_to(slot, col, hull)

    # 3. Brilliant Plated Dragon Armor Gated Flank Walls (4 overlapping swept dragon-scale shields per side!)
    for side in (-1, 1):
        wx = side * 1.56
        # Outward normal is (-1,0,0) for left (side=-1 -> rz=+90) and (+1,0,0) for right (side=+1 -> rz=-90)
        rz = math.radians(90) if side < 0 else math.radians(-90)
        for pi, py in enumerate((1.56, 0.52, -0.52, -1.56)):
            m1, m2 = (M["team"], M["pearl"]) if pi % 2 == 0 else (M["pearl"], M["team"])
            add_brilliant_dragon_gate(col, hull, f"FlankGate_{side}_{pi}",
                                      (wx, py, deck_z + 0.50),
                                      (math.radians(-20), 0.0, rz),
                                      0.98, 0.90, m1, m2, M)

    # 4. Forward Dragon-Jaw Prow Bulwark + Sensor Visor (+Y front)
    add_brilliant_dragon_gate(col, hull, "ProwGate", (0.0, 2.24, deck_z + 0.48),
                              (math.radians(-20), 0.0, 0.0), 2.38, 0.88, M["team"], M["pearl"], M)
    add_box(col, hull, "ProwGlassVisor", (0.0, 2.44, 0.44), (1.42, 0.36, 0.14), M["glass"], rot=(math.radians(20), 0, 0), bevel=0.02)

    # 5. Articulated Rear Dragon-Armor Boarding Gate (pivots at bottom rear edge to drop flush!)
    rear_gate = bpy.data.objects.new("rear_gate", None)
    rear_gate.location = (0.0, -2.20, deck_z)
    link_to(rear_gate, col, hull)
    add_brilliant_dragon_gate(col, rear_gate, "RearRamp", (0.0, -0.06, 0.42),
                              (math.radians(-14), 0.0, math.radians(180)), 2.42, 0.82, M["pearl"], M["team"], M)
    # Interior ramp grip treads on the inside face of the gate
    for ti in range(3):
        add_box(col, rear_gate, f"RampTread_{ti}", (0.0, 0.04, 0.20 + ti * 0.22), (2.10, 0.04, 0.06), M["slate"], bevel=0.008)

    # 6. Deployable Field-Hearth Supply Core Pylon (rear center, rises & flares amber when pitched!)
    hearth = bpy.data.objects.new("hearth_pylon", None)
    hearth.location = (0.0, -1.96, deck_z)
    link_to(hearth, col, hull)
    add_cyl(col, hearth, "HearthPedestal", (0.0, 0.0, 0.32), 0.30, 0.22, 0.64, 8, M["gold"], bevel=0.02)
    add_cyl(col, hearth, "HearthCage",     (0.0, 0.0, 0.72), 0.24, 0.24, 0.10, 8, M["slate"], bevel=0.01)
    add_cyl(col, hearth, "HearthGlow",     (0.0, 0.0, 0.88), 0.18, 0.15, 0.34, 12, M["amber"], sharp=False)
    add_cyl(col, hearth, "HearthCap",      (0.0, 0.0, 1.08), 0.22, 0.06, 0.12, 8, M["gold"], bevel=0.01)

    # 7. Ground Hover-Wash Glow Strips (stays near ground level at Z = 0.03)
    wash = bpy.data.objects.new("ground_wash", None)
    wash.location = (0.0, 0.0, 0.03)
    link_to(wash, col, root)
    for side in (-1, 1):
        add_box(col, wash, f"HoverWash_{side}", (side * 1.56, 0.14, 0.0), (0.30, 4.45, 0.018), M["cyan"], bevel=0.004)

    # Apply modifiers cleanly before export so Godot receives crisp flat/beveled normals
    bpy.context.view_layer.update()
    for obj in list(col.objects):
        if obj.type == "MESH" and obj.modifiers:
            bpy.ops.object.select_all(action="DESELECT")
            obj.select_set(True)
            bpy.context.view_layer.objects.active = obj
            for mod in list(obj.modifiers):
                bpy.ops.object.modifier_apply(modifier=mod.name)

    BLEND_OUT.parent.mkdir(parents=True, exist_ok=True)
    GLB_OUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT), compress=True)

    bpy.ops.object.select_all(action="DESELECT")
    for obj in col.objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = root
    bpy.ops.export_scene.gltf(
        filepath=str(GLB_OUT),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_animations=False,
        export_cameras=False,
        export_lights=False,
        export_apply=True,
    )
    tris = sum(len(o.data.polygons) * 2 for o in col.objects if o.type == "MESH")
    print(f"Saved {BLEND_OUT} and exported {GLB_OUT} (~{tris} tris)")


if __name__ == "__main__":
    build()
