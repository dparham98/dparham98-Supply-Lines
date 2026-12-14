"""Photorealistic Academy (Chapterhouse) — Realistic Idle, Build, Print, Die & Zero-Icosphere Death FX."""

from __future__ import annotations

import math
import random
from math import cos, pi, radians, sin

import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector as V, noise

from geom_utils import PartBuilder

FPS = 24
FX_COLL = "chapterhouse_death_fx"
X = V((1.0, 0.0, 0.0))
Y = V((0.0, 1.0, 0.0))
Z = V((0.0, 0.0, 1.0))
NIL = V((0.001, 0.001, 0.001))
ONE = V((1.0, 1.0, 1.0))


def sm(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def smoother(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * x * (x * (x * 6.0 - 15.0) + 10.0)


def ramp(t: float, a: float, b: float) -> float:
    return sm((t - a) / max(1e-6, b - a))


def lin(t: float, a: float, b: float) -> float:
    return max(0.0, min(1.0, (t - a) / max(1e-6, b - a)))


def ease_out_bounce_settle(k: float, amp: float = 0.03) -> float:
    if k <= 0.0:
        return 0.0
    if k >= 1.0:
        return 1.0
    if k < 0.82:
        u = k / 0.82
        return u * u
    u = (k - 0.82) / 0.18
    return 1.0 - amp * sin(u * pi) * (1.0 - u)


def Tm(v) -> Matrix:
    return Matrix.Translation(V(v))


def Rx(a: float) -> Matrix:
    return Matrix.Rotation(a, 4, "X")


def Ry(a: float) -> Matrix:
    return Matrix.Rotation(a, 4, "Y")


def Rz(a: float) -> Matrix:
    return Matrix.Rotation(a, 4, "Z")


def Sc(v) -> Matrix:
    vv = V(v)
    return Matrix.Diagonal((vv.x, vv.y, vv.z, 1.0))


def _push_nla(ob: bpy.types.Object, clip: str) -> None:
    ad = ob.animation_data
    act = ad.action
    act.name = f"{ob.name} | {clip}"
    track = ad.nla_tracks.new()
    track.name = clip
    strip = track.strips.new(clip, 0, act)
    strip.name = clip
    strip.extrapolation = "NOTHING"
    ad.action = None


def _bake(ob: bpy.types.Object, clip: str, frames: int, fn) -> None:
    ob.rotation_mode = "QUATERNION"
    rest = ob.matrix_basis.copy()
    prev = None
    for f in range(frames + 1):
        loc, q, sc = fn(f / FPS).decompose()
        sc = V((max(sc.x, 0.001), max(sc.y, 0.001), max(sc.z, 0.001)))
        if prev is not None and prev.dot(q) < 0.0:
            q.negate()
        prev = q.copy()
        ob.location, ob.rotation_quaternion, ob.scale = loc, q, sc
        ob.keyframe_insert("location", frame=f)
        ob.keyframe_insert("rotation_quaternion", frame=f)
        ob.keyframe_insert("scale", frame=f)
    _push_nla(ob, clip)
    ob.matrix_basis = rest


def _build_scaffold_rig(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Build 2 sleek temporary industrial steel-and-timber flanking crane scaffolding towers for Build."""
    timber_mat = bpy.data.materials.get("Academy_Scaffold_Timber")
    if timber_mat is None:
        timber_mat = bpy.data.materials.new("Academy_Scaffold_Timber")
        timber_mat.use_nodes = True
        bsdf = next(n for n in timber_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Base Color"].default_value = (0.22, 0.14, 0.07, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.78
        timber_mat.diffuse_color = (0.22, 0.14, 0.07, 1.0)
    mats["Academy_Scaffold_Timber"] = timber_mat

    scaffolds: list[bpy.types.Object] = []
    for sname, sx in (("build_scaffold_W", -1.0), ("build_scaffold_E", +1.0)):
        pb = PartBuilder(sname, origin=(sx * 2.74, 0.25, 0.0))
        # Flanking perimeter steel scaffold tower along outer edge of hall (strictly inside ±2.88 m!)
        xs = [sx * 2.66, sx * 2.86]
        ys = [-0.25, 2.25]
        for px in xs:
            for py in (-0.25, 1.00, 2.25):
                pb.add_box((px, py, 1.72), (0.044, 0.044, 3.44), "Anodized_Obsidian_Steel", bevel=0.003, segments=1)
        # High corner hoist-crane mast rising to Z = 4.25 m with inward-reaching gold jib boom!
        pb.add_box((sx * 2.86, 0.45, 2.12), (0.058, 0.058, 4.24), "Anodized_Obsidian_Steel", bevel=0.004, segments=1)
        pb.add_box((sx * 2.18, 0.45, 4.16), (1.42, 0.052, 0.062), "Brushed_Sovereign_Gold", bevel=0.004, segments=1)
        pb.add_box((sx * 2.48, 0.45, 3.82), (0.98, 0.026, 0.026), "Dark_Bronze_Recess", rot=Ry(sx * radians(-38.0)), bevel=0.003, segments=1)
        # Work catwalks & X-bracing
        for hz in (1.45, 2.75):
            for px in xs:
                pb.add_box((px, 1.00, hz), (0.032, 2.54, 0.032), "Anodized_Obsidian_Steel", bevel=0.003, segments=1)
            pb.add_box((sx * 2.76, 1.00, hz + 0.028), (0.14, 2.46, 0.026), "Academy_Scaffold_Timber", bevel=0.003, segments=1)
        for ym in (0.38, 1.62):
            for sgn in (-1.0, +1.0):
                pb.add_box((sx * 2.86, ym, 2.10), (0.024, 1.72, 0.024), "Dark_Bronze_Recess", rot=Rx(sgn * radians(46.0)), bevel=0.002, segments=1)
        pb.add_box((sx * 2.86, -0.25, 3.52), (0.075, 0.075, 0.10), "Amber_Light_Flute", bevel=0.004, segments=1)
        scaffolds.append(pb.build_object(mats, col))
    return scaffolds


# ===========================================================================
# ZERO-ICOSPHERE VOLUMETRIC-LOOK DEATH FX SHADERS & SCULPTED MESHES
# ===========================================================================


def _build_fx_materials() -> dict[str, bpy.types.Material]:
    fmats: dict[str, bpy.types.Material] = {}

    def new_mat(name: str) -> tuple[bpy.types.Material, bpy.types.NodeTree]:
        m = bpy.data.materials.new("ch_fx_" + name)
        m.use_nodes = True
        m.node_tree.nodes.clear()
        return m, m.node_tree

    # 1. Soft Fresnel-Feathered Turbulent Smoke Billow with warm firelight under-glow
    m, nt = new_mat("smoke_billow")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.96
    bsdf.inputs["Specular IOR Level"].default_value = 0.02

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    n_sm = nt.nodes.new("ShaderNodeTexNoise")
    n_sm.inputs["Scale"].default_value = 2.0
    n_sm.inputs["Detail"].default_value = 9.0
    n_sm.inputs["Roughness"].default_value = 0.68
    n_sm.inputs["Distortion"].default_value = 0.55
    nt.links.new(geom.outputs["Position"], n_sm.inputs["Vector"])

    r_col = nt.nodes.new("ShaderNodeValToRGB")
    r_col.color_ramp.elements[0].position = 0.25
    r_col.color_ramp.elements[0].color = (0.028, 0.026, 0.028, 1.0)
    r_col.color_ramp.elements[1].position = 0.80
    r_col.color_ramp.elements[1].color = (0.14, 0.13, 0.12, 1.0)
    nt.links.new(n_sm.outputs["Fac"], r_col.inputs["Fac"])
    nt.links.new(r_col.outputs["Color"], bsdf.inputs["Base Color"])

    map_z = nt.nodes.new("ShaderNodeMapRange")
    map_z.clamp = True
    map_z.inputs["From Min"].default_value = 0.6
    map_z.inputs["From Max"].default_value = 3.4
    map_z.inputs["To Min"].default_value = 1.15
    map_z.inputs["To Max"].default_value = 0.0
    nt.links.new(sep.outputs["Z"], map_z.inputs["Value"])
    mul_ug = nt.nodes.new("ShaderNodeMath")
    mul_ug.operation = "MULTIPLY"
    nt.links.new(map_z.outputs["Result"], mul_ug.inputs[0])
    nt.links.new(n_sm.outputs["Fac"], mul_ug.inputs[1])
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.30, 0.02, 1.0)
    nt.links.new(mul_ug.outputs["Value"], bsdf.inputs["Emission Strength"])

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.42
    inv_f = nt.nodes.new("ShaderNodeMath")
    inv_f.operation = "SUBTRACT"
    inv_f.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs["Facing"], inv_f.inputs[1])
    pow_f = nt.nodes.new("ShaderNodeMath")
    pow_f.operation = "POWER"
    pow_f.inputs[1].default_value = 1.65
    nt.links.new(inv_f.outputs["Value"], pow_f.inputs[0])

    map_n = nt.nodes.new("ShaderNodeMapRange")
    map_n.clamp = True
    map_n.inputs["From Min"].default_value = 0.28
    map_n.inputs["From Max"].default_value = 0.72
    map_n.inputs["To Min"].default_value = 0.14
    map_n.inputs["To Max"].default_value = 0.94
    nt.links.new(n_sm.outputs["Fac"], map_n.inputs["Value"])

    mul_a = nt.nodes.new("ShaderNodeMath")
    mul_a.operation = "MULTIPLY"
    mul_a.use_clamp = True
    nt.links.new(pow_f.outputs["Value"], mul_a.inputs[0])
    nt.links.new(map_n.outputs["Result"], mul_a.inputs[1])

    nt.links.new(mul_a.outputs["Value"], mix_sh.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    m.diffuse_color = (0.09, 0.085, 0.085, 0.65)
    fmats["smoke"] = m

    # 2. Pulverized Limestone Shockwave Dust
    m_d = m.copy()
    m_d.name = "ch_fx_dust_cloud"
    nt_d = m_d.node_tree
    for n in nt_d.nodes:
        if n.type == "VALTORGB":
            n.color_ramp.elements[0].color = (0.28, 0.24, 0.19, 1.0)
            n.color_ramp.elements[1].color = (0.58, 0.52, 0.42, 1.0)
        elif n.type == "BSDF_PRINCIPLED":
            for lnk in list(nt_d.links):
                if lnk.to_socket == n.inputs["Emission Strength"]:
                    nt_d.links.remove(lnk)
            n.inputs["Emission Strength"].default_value = 0.0
    m_d.diffuse_color = (0.48, 0.43, 0.36, 0.55)
    fmats["dust"] = m_d

    # 3. Blackbody Jagged Fire Plumes & Flash Burst
    m, nt = new_mat("fire_plume")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n_fl = nt.nodes.new("ShaderNodeTexNoise")
    n_fl.inputs["Scale"].default_value = 2.8
    n_fl.inputs["Detail"].default_value = 8.0
    n_fl.inputs["Distortion"].default_value = 1.05
    nt.links.new(tc.outputs["Object"], n_fl.inputs["Vector"])

    r_fire = nt.nodes.new("ShaderNodeValToRGB")
    r_fire.color_ramp.elements[0].position = 0.16
    r_fire.color_ramp.elements[0].color = (0.48, 0.04, 0.002, 1.0)
    e1 = r_fire.color_ramp.elements.new(0.48)
    e1.color = (1.0, 0.30, 0.015, 1.0)
    r_fire.color_ramp.elements[2].position = 0.78
    r_fire.color_ramp.elements[2].color = (1.0, 0.88, 0.38, 1.0)
    nt.links.new(n_fl.outputs["Fac"], r_fire.inputs["Fac"])
    nt.links.new(r_fire.outputs["Color"], em.inputs["Color"])
    em.inputs["Strength"].default_value = 34.0

    lw_fl = nt.nodes.new("ShaderNodeLayerWeight")
    lw_fl.inputs["Blend"].default_value = 0.42
    inv_fl = nt.nodes.new("ShaderNodeMath")
    inv_fl.operation = "SUBTRACT"
    inv_fl.inputs[0].default_value = 1.0
    nt.links.new(lw_fl.outputs["Facing"], inv_fl.inputs[1])
    ramp_fa = nt.nodes.new("ShaderNodeValToRGB")
    ramp_fa.color_ramp.elements[0].position = 0.34
    ramp_fa.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_fa.color_ramp.elements[1].position = 0.76
    ramp_fa.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(n_fl.outputs["Fac"], ramp_fa.inputs["Fac"])
    mul_fa = nt.nodes.new("ShaderNodeMath")
    mul_fa.operation = "MULTIPLY"
    mul_fa.use_clamp = True
    nt.links.new(inv_fl.outputs["Value"], mul_fa.inputs[0])
    nt.links.new(ramp_fa.outputs["Color"], mul_fa.inputs[1])
    nt.links.new(mul_fa.outputs["Value"], mix_sh.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(em.outputs["Emission"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    m.diffuse_color = (1.0, 0.38, 0.03, 0.8)
    fmats["fire"] = m

    # 4. Molten Ember Fleck & Noise-Feathered Scorch Decal
    m, nt = new_mat("ember_spark")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.56, 0.08, 1.0)
    em.inputs["Strength"].default_value = 48.0
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    m.diffuse_color = (1.0, 0.6, 0.1, 1.0)
    fmats["ember"] = m

    m, nt = new_mat("scorch_decal")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.015, 0.014, 0.013, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.94
    tc = nt.nodes.new("ShaderNodeTexCoord")
    grad = nt.nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "QUADRATIC_SPHERE"
    nt.links.new(tc.outputs["Object"], grad.inputs["Vector"])
    n_sc = nt.nodes.new("ShaderNodeTexNoise")
    n_sc.inputs["Scale"].default_value = 4.5
    n_sc.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], n_sc.inputs["Vector"])
    mul_sc = nt.nodes.new("ShaderNodeMath")
    mul_sc.operation = "MULTIPLY"
    nt.links.new(grad.outputs["Fac"], mul_sc.inputs[0])
    nt.links.new(n_sc.outputs["Fac"], mul_sc.inputs[1])
    ramp_sc = nt.nodes.new("ShaderNodeValToRGB")
    ramp_sc.color_ramp.elements[0].position = 0.04
    ramp_sc.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_sc.color_ramp.elements[1].position = 0.44
    ramp_sc.color_ramp.elements[1].color = (0.90, 0.90, 0.90, 1.0)
    nt.links.new(mul_sc.outputs["Value"], ramp_sc.inputs["Fac"])
    nt.links.new(ramp_sc.outputs["Color"], mix_sh.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    m.diffuse_color = (0.02, 0.02, 0.02, 0.8)
    fmats["scorch"] = m

    return fmats


def _make_cumulus_mesh(name: str, seed: int, mat: bpy.types.Material, n_lobes: int = 8) -> bpy.types.Mesh:
    rng = random.Random(seed)
    bm = bmesh.new()
    lobes = [(V((0.0, 0.0, 0.0)), 0.66)]
    for i in range(n_lobes - 1):
        ang = (2.0 * pi * i) / (n_lobes - 1) + rng.uniform(-0.28, 0.28)
        elev = rng.uniform(-0.35, 0.55)
        dist = rng.uniform(0.30, 0.54)
        rad = rng.uniform(0.38, 0.60)
        lobes.append((V((cos(ang) * dist, sin(ang) * dist, elev * dist)), rad))
    for idx, (pos, rad) in enumerate(lobes):
        sub = bmesh.new()
        bmesh.ops.create_uvsphere(
            sub, u_segments=14, v_segments=10, radius=rad,
            matrix=Matrix.Translation(pos) @ Matrix.Diagonal((1.0, 1.0, rng.uniform(0.84, 1.18), 1.0)),
        )
        for v in sub.verts:
            v.co += noise.turbulence_vector(v.co * 1.5 + V((seed * 2.9, idx * 1.6, 0.4)), 4, False) * (rad * 0.26)
        vmap = {v: bm.verts.new(v.co) for v in sub.verts}
        for f in sub.faces:
            nf = bm.faces.new([vmap[v] for v in f.verts])
            nf.smooth = True
        sub.free()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    return me


def _make_flame_tongue_mesh(name: str, seed: int, mat: bpy.types.Material) -> bpy.types.Mesh:
    rng = random.Random(seed)
    bm = bmesh.new()
    for k in range(3):
        ang0 = k * (2.0 * pi / 3.0) + rng.uniform(-0.3, 0.3)
        ox, oy = cos(ang0) * 0.16, sin(ang0) * 0.16
        sub = bmesh.new()
        rings = []
        n_rings, segs = 9, 10
        h_max = rng.uniform(1.35, 1.85)
        twist = rng.uniform(2.0, 3.4) * (1 if k % 2 == 0 else -1)
        for ri in range(n_rings):
            u = ri / (n_rings - 1)
            z = u * h_max
            rad = max(0.014, (0.42 * math.sin(max(0.05, min(1.0, u * 0.92 + 0.08)) * pi) ** 0.85) * (1.0 - 0.72 * u))
            cx = ox * (1.0 - u) + 0.16 * sin(u * 4.5 + seed + k) * u
            cy = oy * (1.0 - u) + 0.16 * cos(u * 4.0 + seed + k) * u
            ring = []
            for si in range(segs):
                a = (2.0 * pi * si) / segs + u * twist
                flute = 1.0 + 0.36 * sin(a * 3.0 + u * 5.0 + k)
                ring.append(sub.verts.new((cx + cos(a) * rad * flute, cy + sin(a) * rad * flute, z)))
            rings.append(ring)
        for ri in range(n_rings - 1):
            r0, r1 = rings[ri], rings[ri + 1]
            for si in range(segs):
                s2 = (si + 1) % segs
                sub.faces.new([r0[si], r0[s2], r1[s2], r1[si]])
        sub.faces.new(list(reversed(rings[0])))
        sub.faces.new(rings[-1])
        vmap = {v: bm.verts.new(v.co) for v in sub.verts}
        for f in sub.faces:
            nf = bm.faces.new([vmap[v] for v in f.verts])
            nf.smooth = True
        sub.free()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    return me


def _make_fractured_stone_mesh(name: str, seed: int, mat: bpy.types.Material) -> bpy.types.Mesh:
    rng = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((0.46, 0.36, 0.28, 1.0)))
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=2, use_grid_fill=True)
    for _ in range(5):
        n = V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))).normalized()
        bmesh.ops.bisect_plane(
            bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
            plane_co=n * rng.uniform(0.13, 0.26), plane_no=n, clear_outer=True,
        )
        open_e = [e for e in bm.edges if e.is_boundary]
        if open_e:
            bmesh.ops.contextual_create(bm, geom=open_e)
    for v in bm.verts:
        v.co += noise.noise_vector(v.co * 4.8 + V((seed, seed * 0.6, 0.0))) * 0.028
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        f.smooth = False
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    return me


def _make_roof_plate_shard_mesh(name: str, mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    pb = PartBuilder(name)
    poly = [(-0.36, -0.24), (0.32, -0.28), (0.42, 0.10), (0.14, 0.32), (-0.28, 0.22)]
    pb.add_prism_xy(poly, -0.02, 0.02, "team_color", bevel=0.004, segments=1)
    pb.add_box((0.02, 0.0, 0.032), (0.03, 0.44, 0.024), "Brushed_Sovereign_Gold", bevel=0.002)
    me = bpy.data.meshes.new(name)
    mat_order, mat_idx = [], {}
    for mn in pb.face_mats:
        if mn not in mat_idx:
            mat_idx[mn] = len(mat_order)
            mat_order.append(mn)
    pb.bm.faces.ensure_lookup_table()
    for f, mn in zip(pb.bm.faces, pb.face_mats):
        f.material_index = mat_idx[mn]
    pb.bm.to_mesh(me)
    pb.bm.free()
    for mn in mat_order:
        me.materials.append(mats[mn])
    return me


def _make_girder_mesh(name: str, mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    pb = PartBuilder(name)
    for idx, (sx, ang) in enumerate(((-0.26, radians(-5.0)), (0.26, radians(7.0)))):
        rot = Ry(ang)
        pb.add_box((sx, 0.0, 0.0), (0.54, 0.032, 0.16), "Anodized_Obsidian_Steel", rot=rot, bevel=0.004)
        pb.add_box((sx, 0.0, 0.085), (0.54, 0.12, 0.024), "Brushed_Sovereign_Gold", rot=rot, bevel=0.003)
    me = bpy.data.meshes.new(name)
    mat_order, mat_idx = [], {}
    for mn in pb.face_mats:
        if mn not in mat_idx:
            mat_idx[mn] = len(mat_order)
            mat_order.append(mn)
    pb.bm.faces.ensure_lookup_table()
    for f, mn in zip(pb.bm.faces, pb.face_mats):
        f.material_index = mat_idx[mn]
    pb.bm.to_mesh(me)
    pb.bm.free()
    for mn in mat_order:
        me.materials.append(mats[mn])
    return me


def _make_glass_shard_mesh(name: str, seed: int, mat: bpy.types.Material) -> bpy.types.Mesh:
    rng = random.Random(seed)
    bm = bmesh.new()
    pts = [(-0.18, -0.08), (0.22, -0.04), (0.06 + rng.uniform(-0.06, 0.06), 0.20), (-0.12, 0.10)]
    bot = [bm.verts.new((x, y, -0.007)) for x, y in pts]
    top = [bm.verts.new((x, y, 0.007)) for x, y in pts]
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new([bot[i], bot[j], top[j], top[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    return me


def _make_rubble_mound_mesh(name: str, seed: int, mat: bpy.types.Material) -> bpy.types.Mesh:
    rng = random.Random(seed)
    bm = bmesh.new()
    for i in range(8):
        ang = rng.uniform(0.0, 2.0 * pi)
        dist = rng.uniform(0.0, 0.52) if i > 0 else 0.0
        sx, sy, sz = rng.uniform(0.24, 0.56), rng.uniform(0.22, 0.46), rng.uniform(0.14, 0.32)
        sub = bmesh.new()
        rot = Rx(rng.uniform(-0.4, 0.4)) @ Ry(rng.uniform(-0.4, 0.4)) @ Rz(rng.uniform(0, 2 * pi))
        bmesh.ops.create_cube(sub, size=1.0, matrix=Matrix.Translation(V((cos(ang) * dist, sin(ang) * dist, sz * 0.42))) @ rot @ Matrix.Diagonal((sx, sy, sz, 1.0)))
        for v in sub.verts:
            v.co += noise.noise_vector(v.co * 4.4 + V((seed + i, i * 1.9, 0.0))) * 0.04
            v.co.z = max(0.0, v.co.z)
        vmap = {v: bm.verts.new(v.co) for v in sub.verts}
        for f in sub.faces:
            nf = bm.faces.new([vmap[v] for v in f.verts])
            nf.smooth = False
        sub.free()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    return me


def _make_ember_mesh(name: str, mat: bpy.types.Material) -> bpy.types.Mesh:
    bm = bmesh.new()
    v0, v1, v2, v3, v4 = (
        bm.verts.new((0.0, 0.0, 0.055)), bm.verts.new((0.024, 0.0, 0.0)),
        bm.verts.new((-0.014, 0.020, 0.0)), bm.verts.new((-0.014, -0.020, 0.0)), bm.verts.new((0.0, 0.0, -0.03)),
    )
    for tri in ([v0, v1, v2], [v0, v2, v3], [v0, v3, v1], [v4, v2, v1], [v4, v3, v2], [v4, v1, v3]):
        bm.faces.new(tri)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    return me


def _make_scorch_plane_mesh(name: str, mat: bpy.types.Material) -> bpy.types.Mesh:
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=12, y_segments=12, size=1.0)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    return me


# ===========================================================================
# MAIN ANIMATION GENERATOR
# ===========================================================================


def animate_all(mats: dict[str, bpy.types.Material] | None = None) -> dict:
    scene = bpy.context.scene
    scene.render.fps = FPS
    scene.render.fps_base = 1
    scene.frame_set(0)

    col = bpy.data.collections.get("chapterhouse")
    if col is None:
        raise RuntimeError("Missing 'chapterhouse' collection.")
    if mats is None:
        mats = {m.name: m for m in bpy.data.materials}

    lc = bpy.context.view_layer.layer_collection.children
    if FX_COLL in lc:
        lc[FX_COLL].exclude = False
    old_fx = bpy.data.collections.get(FX_COLL)
    if old_fx:
        for ob in list(old_fx.objects):
            bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.collections.remove(old_fx)

    for ob in list(col.objects):
        if ob.name.startswith("build_scaffold_"):
            bpy.data.objects.remove(ob, do_unlink=True)
    for ob in list(col.objects):
        if ob.animation_data:
            ob.animation_data_clear()
    for act in list(bpy.data.actions):
        if act.users == 0:
            bpy.data.actions.remove(act)
    for me in list(bpy.data.meshes):
        if me.users == 0:
            bpy.data.meshes.remove(me)
    for m in list(bpy.data.materials):
        if m.name.startswith("ch_fx_") and m.users == 0:
            bpy.data.materials.remove(m)

    scaffolds = _build_scaffold_rig(mats, col)
    bpy.context.view_layer.update()

    OB = {o.name: o for o in col.objects if o.type == "MESH"}
    HOME = {
        name: Matrix.LocRotScale(o.matrix_basis.to_translation(), o.matrix_basis.to_quaternion(), ONE)
        for name, o in OB.items()
    }

    def hidden(name: str) -> Matrix:
        return Tm(HOME[name].translation + Z * -0.06) @ Sc(NIL)

    SCAFFOLDS = [o.name for o in scaffolds]
    ACADEMY_PARTS = [n for n in OB if n not in SCAFFOLDS]

    # ------------------------------------------------------------------
    # 1. IDLE (96 frames / 4.0 s looping — Entry_lamps gently pulses)
    # ------------------------------------------------------------------
    IDLE_FRAMES = 96
    IDLE_T = IDLE_FRAMES / FPS
    for name in ACADEMY_PARTS:
        if name == "Entry_lamps":
            _bake(OB[name], "Idle", IDLE_FRAMES, lambda t, n=name: HOME[n] @ Sc((1.0, 1.0, 0.90 + 0.10 * cos(2.0 * pi * t / IDLE_T))))
        else:
            _bake(OB[name], "Idle", IDLE_FRAMES, lambda t, n=name: HOME[n])
    for name in SCAFFOLDS:
        _bake(OB[name], "Idle", IDLE_FRAMES, lambda t, n=name: hidden(n))

    # ------------------------------------------------------------------
    # 2. BUILD (100 frames / 4.17 s — ZERO taffy stretching, scaffolding & crane seating!)
    # ------------------------------------------------------------------
    BUILD_FRAMES = 100
    BUILD_T = BUILD_FRAMES / FPS

    def rigid_rise(name: str, a: float, b: float, depth_z: float):
        def fn(t: float) -> Matrix:
            p = t / BUILD_T
            if p <= a:
                return hidden(name)
            k = lin(p, a, b)
            ease = smoother(k)
            sc_u = sm(min(1.0, k / 0.06))
            return Tm(Z * (-depth_z * (1.0 - ease))) @ HOME[name] @ Sc(ONE * sc_u)
        return fn

    def crane_lower(name: str, a: float, b: float, drop_z: float, offset_xy: V = V((0.0, 0.0, 0.0))):
        def fn(t: float) -> Matrix:
            p = t / BUILD_T
            if p <= a:
                return hidden(name)
            k = lin(p, a, b)
            sc_u = sm(min(1.0, k / 0.16))
            land = ease_out_bounce_settle(k, amp=0.025)
            return Tm((Z * drop_z + offset_xy) * (1.0 - land)) @ HOME[name] @ Sc(ONE * sc_u)
        return fn

    def scaffold_life(name: str, delay: float):
        def fn(t: float) -> Matrix:
            p = t / BUILD_T
            if p <= 0.02 + delay or p >= 0.96 - delay * 0.4:
                return hidden(name)
            up = ramp(p, 0.02 + delay, 0.15 + delay)
            down = 1.0 - ramp(p, 0.80 + delay * 0.4, 0.95 - delay * 0.3)
            k = up * down
            if k <= 0.005:
                return hidden(name)
            return Tm(Z * (-4.30 * (1.0 - k))) @ HOME[name]
        return fn

    _bake(OB["plinth"], "Build", BUILD_FRAMES, rigid_rise("plinth", 0.005, 0.14, 0.14))
    for idx, sname in enumerate(SCAFFOLDS):
        _bake(OB[sname], "Build", BUILD_FRAMES, scaffold_life(sname, 0.015 * idx))

    _bake(OB["Teaching_hall"], "Build", BUILD_FRAMES, rigid_rise("Teaching_hall", 0.10, 0.42, 2.85))
    _bake(OB["West_simulation_wing"], "Build", BUILD_FRAMES, rigid_rise("West_simulation_wing", 0.14, 0.44, 1.45))
    _bake(OB["East_tactics_wing"], "Build", BUILD_FRAMES, rigid_rise("East_tactics_wing", 0.18, 0.48, 1.45))
    _bake(OB["Rear_learning_gallery"], "Build", BUILD_FRAMES, rigid_rise("Rear_learning_gallery", 0.16, 0.46, 2.85))

    _bake(OB["portal_door_L"], "Build", BUILD_FRAMES, crane_lower("portal_door_L", 0.38, 0.52, 0.0, offset_xy=V((-0.62, 0.0, 0.0))))
    _bake(OB["portal_door_R"], "Build", BUILD_FRAMES, crane_lower("portal_door_R", 0.38, 0.52, 0.0, offset_xy=V((+0.62, 0.0, 0.0))))
    _bake(OB["Entry_lamps"], "Build", BUILD_FRAMES, rigid_rise("Entry_lamps", 0.40, 0.54, 1.25))

    _bake(OB["Command_gallery"], "Build", BUILD_FRAMES, crane_lower("Command_gallery", 0.44, 0.64, 0.72))
    _bake(OB["Sky_canopy"], "Build", BUILD_FRAMES, crane_lower("Sky_canopy", 0.54, 0.74, 0.78))
    _bake(OB["Northlight_studio"], "Build", BUILD_FRAMES, crane_lower("Northlight_studio", 0.60, 0.78, 0.68))

    _bake(OB["Court_Formation_Marks_and_Honors"], "Build", BUILD_FRAMES, rigid_rise("Court_Formation_Marks_and_Honors", 0.64, 0.78, 0.06))
    _bake(OB["Academy_fascia_lettering"], "Build", BUILD_FRAMES, crane_lower("Academy_fascia_lettering", 0.68, 0.84, 0.35, offset_xy=V((0.0, -0.32, 0.0))))
    _bake(OB["Roof_Dragon_in_Flight"], "Build", BUILD_FRAMES, crane_lower("Roof_Dragon_in_Flight", 0.72, 0.92, 0.68))

    # ------------------------------------------------------------------
    # 3. PRINT (72 frames / 3.0 s — Pocket doors slide smoothly apart, fully open frames 42..52!)
    # ------------------------------------------------------------------
    PRINT_FRAMES = 72
    for name in ACADEMY_PARTS:
        if name in ("portal_door_L", "portal_door_R"):
            sgn = -1.0 if name.endswith("_L") else +1.0
            def door_print(t: float, s=sgn, n=name) -> Matrix:
                f = t * FPS
                op = ramp(f, 16.0, 42.0) * (1.0 - ramp(f, 52.0, 71.0))
                return Tm(X * (s * 0.62 * op)) @ HOME[n]
            _bake(OB[name], "Print", PRINT_FRAMES, door_print)
        else:
            _bake(OB[name], "Print", PRINT_FRAMES, lambda t, n=name: HOME[n])
    for name in SCAFFOLDS:
        _bake(OB[name], "Print", PRINT_FRAMES, lambda t, n=name: hidden(n))

    # ------------------------------------------------------------------
    # 4. DIE (64 frames / 2.67 s — Progressive Roof/Dragon Collapse & Clean Subsidence!)
    # ------------------------------------------------------------------
    DIE_FRAMES = 64
    SINK0, SINK1 = 1.68, 2.64
    SINK_D = 5.4

    def sink_dz(t: float) -> float:
        return -SINK_D * smoother(lin(t, SINK0, SINK1))

    def ballistic_fall(name: str, t0: float, vel_xy: V, vz0: float, ground_z: float, spin_euler: tuple[float, float, float]):
        p0_z = HOME[name].translation.z
        g = 9.81
        disc = vz0 * vz0 + 2.0 * g * max(0.05, p0_z - ground_z)
        t_hit = (vz0 + math.sqrt(disc)) / g

        def fn(t: float) -> Matrix:
            dz_s = sink_dz(t)
            if t <= t0:
                return Tm(Z * dz_s) @ HOME[name]
            dt = t - t0
            if dt <= t_hit:
                pos_off = vel_xy * dt + Z * (vz0 * dt - 0.5 * g * dt * dt)
                sk = dt / max(0.1, t_hit)
            else:
                dt2 = dt - t_hit
                bt = 0.22
                sl = min(dt2, 0.25) * 0.22
                bz = 0.18 * sin(pi * min(1.0, dt2 / bt)) * (1.0 - min(1.0, dt2 / bt)) if dt2 < bt else 0.0
                pos_off = vel_xy * (t_hit + sl) + Z * ((ground_z - p0_z) + bz)
                sk = 1.0 + 0.08 * min(1.0, dt2 / bt)
            rot = Rx(spin_euler[0] * sk) @ Ry(spin_euler[1] * sk) @ Rz(spin_euler[2] * sk)
            return Tm(pos_off + Z * dz_s) @ HOME[name] @ rot
        return fn

    def topple_fall(name: str, t0: float, dur: float, d_loc: V, d_rot: Matrix):
        def fn(t: float) -> Matrix:
            dz_s = sink_dz(t)
            if t <= t0:
                return Tm(Z * dz_s) @ HOME[name]
            k = lin(t, t0, t0 + dur)
            fall = ease_out_bounce_settle(k, amp=0.04)
            return Tm(d_loc * fall + Z * dz_s) @ HOME[name] @ (Matrix.Identity(4).lerp(d_rot, fall))
        return fn

    for sname in SCAFFOLDS:
        _bake(OB[sname], "Die", DIE_FRAMES, lambda t, n=sname: hidden(n))

    _bake(OB["plinth"], "Die", DIE_FRAMES, lambda t: Tm(Z * sink_dz(t)) @ HOME["plinth"])
    _bake(OB["Court_Formation_Marks_and_Honors"], "Die", DIE_FRAMES, lambda t: Tm(Z * sink_dz(t)) @ HOME["Court_Formation_Marks_and_Honors"])

    # 1. Gilded Dragon shears off the exploding canopy & crashes into the center of the parade court!
    _bake(
        OB["Roof_Dragon_in_Flight"], "Die", DIE_FRAMES,
        ballistic_fall("Roof_Dragon_in_Flight", 0.06, V((0.18, -1.85, 0.0)), 1.95, 0.24, (radians(-54.0), radians(16.0), radians(-18.0))),
    )
    # 2. Northlight skylights & sloped blue canopy cave deeply into the shattered Command Gallery!
    _bake(OB["Northlight_studio"], "Die", DIE_FRAMES, topple_fall("Northlight_studio", 0.08, 0.72, V((-0.22, 0.16, -1.55)), Rx(radians(18.0)) @ Ry(radians(-12.0))))
    _bake(OB["Sky_canopy"], "Die", DIE_FRAMES, topple_fall("Sky_canopy", 0.12, 0.76, V((0.18, -0.32, -1.45)), Rx(radians(-24.0)) @ Ry(radians(11.0))))
    _bake(OB["Command_gallery"], "Die", DIE_FRAMES, topple_fall("Command_gallery", 0.16, 0.78, V((-0.14, -0.22, -1.05)), Rx(radians(-14.0)) @ Ry(radians(-8.0))))

    # 3. ACADEMY marquee tears loose onto the front court; pocket doors blow outward!
    _bake(
        OB["Academy_fascia_lettering"], "Die", DIE_FRAMES,
        ballistic_fall("Academy_fascia_lettering", 0.14, V((-0.12, -1.35, 0.0)), 0.95, 0.16, (radians(-62.0), radians(-10.0), radians(14.0))),
    )
    _bake(OB["portal_door_L"], "Die", DIE_FRAMES, topple_fall("portal_door_L", 0.16, 0.56, V((-0.42, -0.95, -0.05)), Rx(radians(-82.0)) @ Rz(radians(-18.0))))
    _bake(OB["portal_door_R"], "Die", DIE_FRAMES, topple_fall("portal_door_R", 0.18, 0.56, V((0.46, -0.88, -0.05)), Rx(radians(-78.0)) @ Rz(radians(22.0))))
    _bake(OB["Entry_lamps"], "Die", DIE_FRAMES, lambda t: Tm(Z * (sink_dz(t) - 1.2)) @ Sc(NIL) if t > 0.25 else HOME["Entry_lamps"])

    # 4. Flanking curved wings cant outward & crack; main hall and rear gallery slump into ruin!
    _bake(OB["West_simulation_wing"], "Die", DIE_FRAMES, topple_fall("West_simulation_wing", 0.24, 0.78, V((-0.34, -0.10, -0.28)), Ry(radians(-26.0)) @ Rz(radians(8.0))))
    _bake(OB["East_tactics_wing"], "Die", DIE_FRAMES, topple_fall("East_tactics_wing", 0.28, 0.78, V((0.36, -0.08, -0.28)), Ry(radians(24.0)) @ Rz(radians(-10.0))))
    _bake(OB["Teaching_hall"], "Die", DIE_FRAMES, topple_fall("Teaching_hall", 0.26, 0.82, V((0.0, 0.0, -0.95)), Rx(radians(-8.0))))
    _bake(OB["Rear_learning_gallery"], "Die", DIE_FRAMES, topple_fall("Rear_learning_gallery", 0.30, 0.82, V((0.08, 0.22, -1.05)), Rx(radians(14.0)) @ Ry(radians(-6.0))))

    # ------------------------------------------------------------------
    # 5. ZERO-ICOSPHERE DEATH FX (`chapterhouse_death_fx`, track `"Death"`, 0..64 frames!)
    # ------------------------------------------------------------------
    rng = random.Random(31)
    fmats = _build_fx_materials()

    me_smoke = [_make_cumulus_mesh(f"chfx_smoke_{i}", 120 + i * 7, fmats["smoke"], n_lobes=8) for i in range(4)]
    me_dust = [_make_cumulus_mesh(f"chfx_dust_{i}", 220 + i * 11, fmats["dust"], n_lobes=7) for i in range(3)]
    me_fire = [_make_flame_tongue_mesh(f"chfx_fire_{i}", 320 + i * 13, fmats["fire"]) for i in range(3)]
    me_stones = [_make_fractured_stone_mesh(f"chfx_stone_{i}", 520 + i * 17, mats["Weathered_Travertine"]) for i in range(5)]
    me_roof = _make_roof_plate_shard_mesh("chfx_roof_shard", mats)
    me_girder = _make_girder_mesh("chfx_girder", mats)
    me_glass = [_make_glass_shard_mesh(f"chfx_glass_{i}", 620 + i * 19, mats["Gallery_Tinted_Glass"]) for i in range(3)]
    me_mounds = [_make_rubble_mound_mesh(f"chfx_mound_{i}", 720 + i * 23, mats["Travertine_Plinth"]) for i in range(3)]
    me_ember = _make_ember_mesh("chfx_ember", fmats["ember"])
    me_scorch = _make_scorch_plane_mesh("chfx_scorch", fmats["scorch"])

    fx_col = bpy.data.collections.new(FX_COLL)
    scene.collection.children.link(fx_col)

    def spawn_fx(name: str, mesh: bpy.types.Mesh, fn) -> None:
        ob = bpy.data.objects.new(name, mesh)
        fx_col.objects.link(ob)
        ob.rotation_mode = "QUATERNION"
        prev = None
        for f in range(DIE_FRAMES + 1):
            res = fn(f / FPS)
            if res is None:
                loc, q, sc = V((0.0, 0.0, -6.0)), Quaternion(), NIL
            else:
                loc, q, sc = res
                q = q if q is not None else Quaternion()
                sc = V((max(sc.x, 0.001), max(sc.y, 0.001), max(sc.z, 0.001))) if isinstance(sc, V) else V((max(sc, 0.001),) * 3)
            if prev is not None and prev.dot(q) < 0.0:
                q.negate()
            prev = q.copy()
            ob.location, ob.rotation_quaternion, ob.scale = loc, q, sc
            ob.keyframe_insert("location", frame=f)
            ob.keyframe_insert("rotation_quaternion", frame=f)
            ob.keyframe_insert("scale", frame=f)
        _push_nla(ob, "Death")
        ob.location, ob.scale = V((0.0, 0.0, 0.0)), ONE

    def fx_fade(t: float) -> float:
        return 1.0 - smoother(lin(t, 1.85, 2.60))

    # A. Primary Roof Detonation (`Flash_Spire` — exact contract name!) & Entry Breach Flash
    spawn_fx(
        "Flash_Spire",
        me_fire[0],
        lambda t: None
        if t < 0.02 or t > 0.50
        else (
            V((0.0, 0.85, 2.55)),
            Quaternion(Z, t * 6.0),
            V((2.4, 2.2, 1.85)) * sin(pi * (t - 0.02) / 0.48),
        ),
    )
    spawn_fx(
        "Flash_Entry",
        me_fire[1],
        lambda t: None
        if t < 0.10 or t > 0.56
        else (
            V((0.0, -0.05, 0.85)),
            Quaternion(X, radians(-78.0)) @ Quaternion(Z, t * 4.5),
            V((1.6, 1.4, 1.4)) * sin(pi * (t - 0.10) / 0.46),
        ),
    )

    # B. Noise-Feathered Courtyard Scorch Decal (clears cleanly underground without shrinking to a dot!)
    spawn_fx(
        "Scorch_Blast_Decal",
        me_scorch,
        lambda t: None
        if t < 0.08 or t > 2.48
        else (
            V((0.0, 0.35, 0.018 - 0.20 * ramp(t, 2.05, 2.48))),
            Quaternion(Z, 0.2),
            V((5.8 * ramp(t, 0.08, 0.85), 5.8 * ramp(t, 0.08, 0.85), 1.0)),
        ),
    )

    # C. 4 Craggy Travertine Rubble Mounds emerging cleanly at collapsing walls
    mound_locs = [V((0.0, 0.05, 0.0)), V((-2.2, -1.0, 0.0)), V((2.2, -1.0, 0.0)), V((0.0, 2.4, 0.0))]
    for idx, mp in enumerate(mound_locs):
        yw, sc_m, te = rng.uniform(0, 2 * pi), rng.uniform(0.95, 1.3), 0.14 + 0.06 * idx
        spawn_fx(
            f"Rubble_Mound_{idx + 1:02d}", me_mounds[idx % len(me_mounds)],
            lambda t, p=mp, y=yw, s=sc_m, t0=te: None if t < t0 else (p + Z * sink_dz(t), Quaternion(Z, y), V((s * ramp(t, t0, t0 + 0.45),) * 2 + (s * 0.8 * ramp(t, t0, t0 + 0.45),))),
        )

    # D. 12 Rolling Limestone Dust Shockwave Billows
    for i in range(12):
        ang = (2.0 * pi * i) / 12.0 + rng.uniform(-0.14, 0.14)
        dv = V((cos(ang), sin(ang), 0.0))
        sz = rng.uniform(1.05, 1.65)
        ts = rng.uniform(0.14, 0.32)
        du = rng.uniform(1.4, 1.95)
        sp = rng.uniform(-1.2, 1.2)

        def dust_fn(t: float, d=dv, s=sz, t0=ts, dur=du, spr=sp):
            if t < t0 or t > t0 + dur or t > 2.42:
                return None
            k = (t - t0) / dur
            r_cur = 2.1 + 3.2 * (1.0 - (1.0 - k) ** 2.2)
            z_cur = 0.34 + 1.05 * (k ** 0.85)
            sc = s * (0.35 + 1.05 * sm(k * 2.2)) * (1.0 - smoother(lin(k, 0.56, 1.0))) * (1.0 - smoother(lin(t, 1.90, 2.40)))
            if sc < 0.14:
                return None
            return V((d.x * r_cur, d.y * r_cur + 0.25, z_cur)), Quaternion(Z, spr * k + ang), V((sc * 1.2, sc * 1.2, sc * 0.78))

        spawn_fx(f"Dust_Wave_{i + 1:02d}", me_dust[i % len(me_dust)], dust_fn)

    # E. Real Ballistic Fractured Architectural Debris (34 pieces with gravity + bounce!)
    def make_debris_fn(p0: V, ang: float, spd: float, vz: float, t0: float, sc_v: V, ax: V, sp_s: float, gz: float):
        g = 9.81
        disc = vz * vz + 2.0 * g * max(0.05, p0.z - gz)
        t_hit = (vz + math.sqrt(disc)) / g

        def fn(t: float):
            if t < t0:
                return None
            dt = t - t0
            if dt <= t_hit:
                px, py, pz = p0.x + cos(ang) * spd * dt, p0.y + sin(ang) * spd * dt, p0.z + vz * dt - 0.5 * g * dt * dt
                rot = Quaternion(ax, dt * sp_s)
            else:
                dt2 = dt - t_hit
                bt = 0.20
                sl = min(dt2, 0.22) * 0.22
                bz = 0.18 * sin(pi * min(1.0, dt2 / bt)) * (1.0 - min(1.0, dt2 / bt)) if dt2 < bt else 0.0
                px, py, pz = p0.x + cos(ang) * spd * (t_hit + sl), p0.y + sin(ang) * spd * (t_hit + sl), gz + bz
                rot = Quaternion(ax, (t_hit + min(dt2, bt) * 0.2) * sp_s)
            return V((px, py, pz + sink_dz(t))), rot, sc_v * fx_fade(t)
        return fn

    for i in range(12):
        ang = (2.0 * pi * i) / 12.0 + rng.uniform(-0.2, 0.2)
        p0 = V((cos(ang) * rng.uniform(0.9, 2.1), sin(ang) * rng.uniform(0.5, 1.8) + 0.5, rng.uniform(1.6, 3.4)))
        spawn_fx(
            f"Rubble_Stone_{i + 1:02d}", me_stones[i % len(me_stones)],
            make_debris_fn(p0, ang, rng.uniform(1.8, 4.0), rng.uniform(2.6, 5.8), rng.uniform(0.06, 0.24),
                           V((rng.uniform(0.65, 1.25),) * 3), V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))).normalized(), rng.uniform(4, 9), 0.12),
        )
    for i in range(8):
        ang = (2.0 * pi * i) / 8.0 + 0.25
        p0 = V((cos(ang) * rng.uniform(0.8, 1.8), sin(ang) * rng.uniform(0.4, 1.2) + 0.8, rng.uniform(2.6, 3.5)))
        spawn_fx(
            f"Debris_RoofPlate_{i + 1:02d}", me_roof,
            make_debris_fn(p0, ang, rng.uniform(2.0, 4.4), rng.uniform(3.2, 6.2), rng.uniform(0.05, 0.20),
                           V((1.0, 1.0, 1.0)), V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))).normalized(), rng.uniform(5, 10), 0.06),
        )
    for i in range(6):
        ang = (2.0 * pi * i) / 6.0 + rng.uniform(-0.25, 0.25)
        p0 = V((cos(ang) * rng.uniform(0.8, 1.8), sin(ang) * rng.uniform(0.4, 1.2) + 0.8, rng.uniform(2.2, 3.3)))
        spawn_fx(
            f"Debris_Girder_{i + 1:02d}", me_girder,
            make_debris_fn(p0, ang, rng.uniform(1.8, 3.8), rng.uniform(3.0, 5.4), rng.uniform(0.08, 0.22),
                           V((1.0, 1.0, 1.0)), V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))).normalized(), rng.uniform(4, 8), 0.10),
        )
    for i in range(8):
        ang = radians(-150.0 + i * (120.0 / 7.0))
        p0 = V((cos(ang) * 1.8, -0.18, rng.uniform(1.8, 2.4)))
        spawn_fx(
            f"Debris_Glass_{i + 1:02d}", me_glass[i % len(me_glass)],
            make_debris_fn(p0, ang, rng.uniform(2.6, 5.0), rng.uniform(1.8, 4.2), rng.uniform(0.04, 0.16),
                           V((1.1, 1.1, 1.0)), V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))).normalized(), rng.uniform(9, 15), 0.04),
        )

    # F. 8 Sculpted Roaring Fire Plumes inside breached command gallery & entry!
    fire_sites = [
        (V((0.0, 0.85, 1.95)), 1.05, 1.65, 0.08),
        (V((-0.95, 0.65, 1.85)), 0.85, 1.45, 0.12),
        (V((0.95, 0.65, 1.85)), 0.85, 1.45, 0.14),
        (V((0.0, 0.10, 0.55)), 0.90, 1.45, 0.14),
        (V((-1.75, -0.65, 0.55)), 0.65, 1.15, 0.22),
        (V((1.75, -0.65, 0.55)), 0.65, 1.15, 0.24),
        (V((-0.55, 1.65, 2.05)), 0.82, 1.40, 0.16),
        (V((0.55, 1.65, 2.05)), 0.82, 1.40, 0.18),
    ]
    for idx, (fp, fw, fh, ts) in enumerate(fire_sites):
        fr, ph = rng.uniform(10.0, 16.0), rng.uniform(0.0, 6.28)

        def fi_fn(t: float, p=fp, w=fw, h=fh, t0=ts, f_=fr, phase=ph):
            if t < t0 or t > 2.35:
                return None
            b = ramp(t, t0, t0 + 0.25) * (1.0 - smoother(lin(t, 1.70, 2.32)))
            if b <= 0.01:
                return None
            lick = 0.78 + 0.26 * sin(t * f_ + phase)
            return p + Z * sink_dz(t), Quaternion(Z, t * 1.8 + phase), V((w * b, w * b, h * b * lick))

        spawn_fx(f"Fire_Plume_{idx + 1:02d}", me_fire[idx % len(me_fire)], fi_fn)

    # G. 16 Towering Soft Volumetric-Look Smoke Billows clearing cleanly before frame 60!
    for i in range(16):
        t_emit = 0.10 + 0.08 * i
        life = rng.uniform(1.25, 1.65)
        src = V((rng.uniform(-1.5, 1.5), rng.uniform(-0.4, 1.8), rng.uniform(1.6, 3.1)))
        drift = V((rng.uniform(0.4, 1.4), rng.uniform(0.2, 1.0), rng.uniform(3.2, 5.2)))
        sz = rng.uniform(1.15, 1.85)
        sp = rng.uniform(-1.2, 1.2)

        def sm_fn(t: float, te=t_emit, lf=life, s0=src, dr=drift, s=sz, spr=sp):
            if t < te or t > te + lf or t > 2.42:
                return None
            k = (t - te) / lf
            grow = 0.35 + 1.15 * sm(k * 1.6)
            dissolve = 1.0 - smoother(lin(k, 0.68, 1.0))
            end_clear = 1.0 - smoother(lin(t, 1.88, 2.40))
            sc = s * grow * dissolve * end_clear
            if sc < 0.15:
                return None
            return s0 + dr * (k ** 0.90) + Z * sink_dz(t) * 0.15, Quaternion(Z, spr * k + te), V((sc * 1.12, sc * 1.12, sc * 0.96))

        spawn_fx(f"Smoke_Billow_{i + 1:02d}", me_smoke[i % len(me_smoke)], sm_fn)

    # H. 20 Swirling Incandescent Embers
    for i in range(20):
        t_em = 0.06 + rng.uniform(0.0, 1.0)
        life = rng.uniform(0.9, 1.4)
        ang0 = rng.uniform(0.0, 2.0 * pi)
        r0 = rng.uniform(0.4, 1.9)
        zb = rng.uniform(1.0, 3.2)
        rh = rng.uniform(3.2, 5.6)
        s_e = rng.uniform(0.8, 1.4)

        def em_fn(t: float, te=t_em, lf=life, a0=ang0, rad0=r0, z0=zb, r_h=rh, sc_=s_e):
            if t < te or t > te + lf or t > 2.38:
                return None
            k = (t - te) / lf
            a = a0 + k * 5.2
            r = rad0 + 1.0 * k
            return V((cos(a) * r + 0.5 * k, sin(a) * r + 0.4 + 0.3 * k, z0 + r_h * k)), Quaternion(V((1, 1, 0)).normalized(), k * 14.0), sc_ * sin(pi * k) * fx_fade(t)

        spawn_fx(f"Ember_{i + 1:02d}", me_ember, em_fn)

    # Reset cleanly to Idle frame 0 (FX excluded)
    lc = bpy.context.view_layer.layer_collection.children
    if FX_COLL in lc:
        lc[FX_COLL].exclude = True
    scene.frame_start = 0
    scene.frame_end = IDLE_FRAMES
    for ob in col.objects:
        if ob.animation_data:
            for tr in ob.animation_data.nla_tracks:
                tr.mute = tr.name != "Idle"
    scene.frame_set(0)
    bpy.context.view_layer.update()

    summary = {
        "academy_animated_objects": len(OB),
        "clips": ["Idle", "Build", "Print", "Die"],
        "death_fx_objects": len(fx_col.objects),
        "icospheres_used": 0,
    }
    print("PHOTOREALISTIC_ACADEMY_ANIMATED:", summary)
    return summary


def preview_clip(clip_name: str, frame: int = 0) -> None:
    scene = bpy.context.scene
    lc = bpy.context.view_layer.layer_collection.children
    if FX_COLL in lc:
        lc[FX_COLL].exclude = (clip_name != "Die")
    col = bpy.data.collections.get("chapterhouse")
    if col:
        for ob in col.objects:
            if ob.animation_data:
                ob.animation_data.action = None
                for tr in ob.animation_data.nla_tracks:
                    tr.mute = (tr.name != clip_name)
    fx_col = bpy.data.collections.get(FX_COLL)
    if fx_col:
        for ob in fx_col.objects:
            if ob.animation_data:
                ob.animation_data.action = None
                for tr in ob.animation_data.nla_tracks:
                    tr.mute = (tr.name != "Death")
    ends = {"Idle": 96, "Build": 100, "Print": 72, "Die": 64}
    scene.frame_start = 0
    scene.frame_end = ends.get(clip_name, 96)
    scene.frame_set(frame)
    bpy.context.view_layer.update()
