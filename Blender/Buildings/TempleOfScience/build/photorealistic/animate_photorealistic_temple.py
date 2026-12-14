"""Photorealistic Temple of Science — Realistic Idle, Build, Research, Die & Zero-Icosphere Plasma-Overload Death FX."""

from __future__ import annotations

import math
import random
from math import cos, pi, radians, sin

import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector as V, noise

from geom_utils import PartBuilder

FPS = 24
FX_COLL = "temple_death_fx"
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


def ease_out_bounce_settle(k: float, amp: float = 0.032) -> float:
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
    act.name = f"{clip}_{ob.name}"
    track = ad.nla_tracks.new()
    track.name = clip
    strip = track.strips.new(clip, 0, act)
    strip.name = clip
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


def _build_scaffold_rig(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    root: bpy.types.Object,
) -> list[bpy.types.Object]:
    """Build 4 octagonal industrial steel-and-timber scaffolding towers with high hoist-crane booms for Build."""
    timber_mat = bpy.data.materials.get("Temple_Scaffold_Timber")
    if timber_mat is None:
        timber_mat = bpy.data.materials.new("Temple_Scaffold_Timber")
        timber_mat.use_nodes = True
        nt = timber_mat.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Base Color"].default_value = (0.20, 0.13, 0.065, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.80
        timber_mat.diffuse_color = (0.20, 0.13, 0.065, 1.0)
    mats["Temple_Scaffold_Timber"] = timber_mat

    scaffolds: list[bpy.types.Object] = []
    # 4 corner scaffold gantry towers sitting cleanly on the 4 diagonal faces (45, 135, 225, 315 deg), inside ±2.88 m!
    for idx, deg in enumerate((-135.0, -45.0, 45.0, 135.0)):
        sname = f"build_scaffold_{idx + 1:02d}"
        pb = PartBuilder(sname, origin=(0.0, 0.0, 0.0))
        ang = radians(deg)
        rot = Rz(ang + math.pi * 0.5)  # Local -Y points outward along deg!

        def sbox(cx: float, cy: float, cz: float, sx: float, sy: float, sz: float, mat: str, extra_rot: Matrix | None = None) -> None:
            r = rot @ (extra_rot if extra_rot else Matrix.Identity(4))
            pb.add_box(rot @ V((cx, cy, cz)), (sx, sy, sz), mat, rot=r, bevel=0.004, segments=1)

        xs = [-0.56, 0.56]
        ys = [-2.64, -2.86]
        for px in xs:
            for py in ys:
                sbox(px, py, 1.72, 0.048, 0.048, 3.44, "Riveted_Gunmetal")
                sbox(px, py, 0.022, 0.12, 0.12, 0.044, "Aged_Bronze_Conduit")
        # High corner hoist-crane mast rising to Z = 6.55 m with inward-reaching jib boom over Armillary!
        sbox(xs[1], ys[1], 3.28, 0.060, 0.060, 6.56, "Riveted_Gunmetal")
        sbox(xs[1], ys[1] + 0.68, 6.46, 0.055, 1.45, 0.068, "Aged_Bronze_Conduit")
        sbox(xs[1], ys[1] + 0.42, 6.08, 0.028, 1.05, 0.028, "Riveted_Gunmetal", Rx(radians(36.0)))
        # Work catwalks & X-bracing
        for hz in (1.28, 2.52, 3.36):
            for py in ys:
                sbox(0.0, py, hz, 1.18, 0.036, 0.036, "Riveted_Gunmetal")
            for px in xs:
                sbox(px, -2.75, hz, 0.036, 0.24, 0.036, "Riveted_Gunmetal")
            for dy_p in (-0.05, 0.0, 0.05):
                sbox(0.0, -2.75 + dy_p, hz + 0.03, 1.10, 0.046, 0.028, "Temple_Scaffold_Timber")
        for zm in (0.65, 1.90, 2.94):
            for sgn in (-1.0, +1.0):
                sbox(0.0, ys[1], zm, 1.48, 0.024, 0.024, "Aged_Bronze_Conduit", Ry(sgn * radians(44.0)))
        # Construction red/amber safety beacon atop scaffold tower
        sbox(xs[0], ys[1], 3.52, 0.075, 0.075, 0.10, "Red_Status_Glow")

        scaffolds.append(pb.build_object(mats, col, parent=root))
    return scaffolds


# ===========================================================================
# ZERO-ICOSPHERE SUPERCRITICAL PLASMA & INDUSTRIAL DEMOLITION VFX SHADERS/MESHES
# ===========================================================================


def _build_fx_materials() -> dict[str, bpy.types.Material]:
    fmats: dict[str, bpy.types.Material] = {}

    def new_mat(name: str) -> tuple[bpy.types.Material, bpy.types.NodeTree]:
        m = bpy.data.materials.new("temple_fx_" + name)
        m.use_nodes = True
        m.node_tree.nodes.clear()
        return m, m.node_tree

    # 1. Volumetric-Look Billowing Smoke with DUAL Under-Glow (Cyan Plasma + Warm Fire!)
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
    n_sm.inputs["Scale"].default_value = 1.85
    n_sm.inputs["Detail"].default_value = 9.0
    n_sm.inputs["Roughness"].default_value = 0.68
    n_sm.inputs["Distortion"].default_value = 0.55
    nt.links.new(geom.outputs["Position"], n_sm.inputs["Vector"])

    r_col = nt.nodes.new("ShaderNodeValToRGB")
    r_col.color_ramp.elements[0].position = 0.25
    r_col.color_ramp.elements[0].color = (0.024, 0.026, 0.030, 1.0)
    r_col.color_ramp.elements[1].position = 0.80
    r_col.color_ramp.elements[1].color = (0.125, 0.130, 0.140, 1.0)
    nt.links.new(n_sm.outputs["Fac"], r_col.inputs["Fac"])
    nt.links.new(r_col.outputs["Color"], bsdf.inputs["Base Color"])

    # Lower smoke softly lit with eerie electric-cyan/amber breach under-glow!
    map_z = nt.nodes.new("ShaderNodeMapRange")
    map_z.clamp = True
    map_z.inputs["From Min"].default_value = 0.8
    map_z.inputs["From Max"].default_value = 4.4
    map_z.inputs["To Min"].default_value = 1.10
    map_z.inputs["To Max"].default_value = 0.0
    nt.links.new(sep.outputs["Z"], map_z.inputs["Value"])
    mul_ug = nt.nodes.new("ShaderNodeMath")
    mul_ug.operation = "MULTIPLY"
    nt.links.new(map_z.outputs["Result"], mul_ug.inputs[0])
    nt.links.new(n_sm.outputs["Fac"], mul_ug.inputs[1])
    bsdf.inputs["Emission Color"].default_value = (0.12, 0.55, 0.95, 1.0)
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
    m.diffuse_color = (0.08, 0.085, 0.095, 0.65)
    fmats["smoke"] = m

    # 2. Pulverized Concrete Shockwave Dust Cloud
    m_d = m.copy()
    m_d.name = "temple_fx_dust_cloud"
    nt_d = m_d.node_tree
    for n in nt_d.nodes:
        if n.type == "VALTORGB":
            n.color_ramp.elements[0].color = (0.16, 0.155, 0.15, 1.0)
            n.color_ramp.elements[1].color = (0.38, 0.37, 0.35, 1.0)
        elif n.type == "BSDF_PRINCIPLED":
            for lnk in list(nt_d.links):
                if lnk.to_socket == n.inputs["Emission Strength"]:
                    nt_d.links.remove(lnk)
            n.inputs["Emission Strength"].default_value = 0.0
    m_d.diffuse_color = (0.32, 0.31, 0.30, 0.55)
    fmats["dust"] = m_d

    # 3. Supercritical Cyan-Electric Plasma Breach Burst & Residual Plasma Tongues!
    m, nt = new_mat("plasma_burst")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    n_p = nt.nodes.new("ShaderNodeTexNoise")
    n_p.inputs["Scale"].default_value = 3.2
    n_p.inputs["Detail"].default_value = 9.0
    n_p.inputs["Distortion"].default_value = 1.25
    nt.links.new(tc.outputs["Object"], n_p.inputs["Vector"])

    r_p = nt.nodes.new("ShaderNodeValToRGB")
    r_p.color_ramp.elements[0].position = 0.18
    r_p.color_ramp.elements[0].color = (0.02, 0.32, 0.85, 1.0)
    e_m = r_p.color_ramp.elements.new(0.52)
    e_m.color = (0.18, 0.82, 1.0, 1.0)
    r_p.color_ramp.elements[2].position = 0.80
    r_p.color_ramp.elements[2].color = (0.85, 0.98, 1.0, 1.0)
    nt.links.new(n_p.outputs["Fac"], r_p.inputs["Fac"])
    nt.links.new(r_p.outputs["Color"], em.inputs["Color"])
    em.inputs["Strength"].default_value = 38.0

    lw_p = nt.nodes.new("ShaderNodeLayerWeight")
    lw_p.inputs["Blend"].default_value = 0.44
    inv_p = nt.nodes.new("ShaderNodeMath")
    inv_p.operation = "SUBTRACT"
    inv_p.inputs[0].default_value = 1.0
    nt.links.new(lw_p.outputs["Facing"], inv_p.inputs[1])

    ramp_pa = nt.nodes.new("ShaderNodeValToRGB")
    ramp_pa.color_ramp.elements[0].position = 0.30
    ramp_pa.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_pa.color_ramp.elements[1].position = 0.72
    ramp_pa.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(n_p.outputs["Fac"], ramp_pa.inputs["Fac"])

    mul_pa = nt.nodes.new("ShaderNodeMath")
    mul_pa.operation = "MULTIPLY"
    mul_pa.use_clamp = True
    nt.links.new(inv_p.outputs["Value"], mul_pa.inputs[0])
    nt.links.new(ramp_pa.outputs["Color"], mul_pa.inputs[1])

    nt.links.new(mul_pa.outputs["Value"], mix_sh.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(em.outputs["Emission"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    m.diffuse_color = (0.20, 0.80, 1.0, 0.85)
    fmats["plasma_burst"] = m

    # 4. Fiery Secondary Industrial Transformer Fire Plumes
    m, nt = new_mat("fire_plume")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    n_fl = nt.nodes.new("ShaderNodeTexNoise")
    n_fl.inputs["Scale"].default_value = 2.8
    n_fl.inputs["Detail"].default_value = 8.0
    n_fl.inputs["Distortion"].default_value = 1.0
    nt.links.new(tc.outputs["Object"], n_fl.inputs["Vector"])

    r_fire = nt.nodes.new("ShaderNodeValToRGB")
    r_fire.color_ramp.elements[0].position = 0.16
    r_fire.color_ramp.elements[0].color = (0.45, 0.04, 0.002, 1.0)
    e1 = r_fire.color_ramp.elements.new(0.48)
    e1.color = (1.0, 0.28, 0.015, 1.0)
    r_fire.color_ramp.elements[2].position = 0.78
    r_fire.color_ramp.elements[2].color = (1.0, 0.86, 0.36, 1.0)
    nt.links.new(n_fl.outputs["Fac"], r_fire.inputs["Fac"])
    nt.links.new(r_fire.outputs["Color"], em.inputs["Color"])
    em.inputs["Strength"].default_value = 32.0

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
    m.diffuse_color = (1.0, 0.36, 0.03, 0.8)
    fmats["fire"] = m

    # 5. Incandescent Orange Embers & Electric Cyan Plasma Sparks
    for nm, col_em in (("ember_orange", (1.0, 0.50, 0.06, 1.0)), ("spark_cyan", (0.35, 0.90, 1.0, 1.0))):
        m, nt = new_mat(nm)
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = col_em
        em.inputs["Strength"].default_value = 50.0
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
        m.diffuse_color = col_em
        fmats[nm] = m

    # 6. Noise-Feathered Wet-Concrete Blast Scorch Decal
    m, nt = new_mat("scorch_decal")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.012, 0.012, 0.014, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.85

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
    lobes = [(V((0.0, 0.0, 0.0)), 0.68)]
    for i in range(n_lobes - 1):
        ang = (2.0 * pi * i) / (n_lobes - 1) + rng.uniform(-0.28, 0.28)
        elev = rng.uniform(-0.35, 0.55)
        dist = rng.uniform(0.30, 0.56)
        rad = rng.uniform(0.40, 0.62)
        lobes.append((V((cos(ang) * dist, sin(ang) * dist, elev * dist)), rad))
    for idx, (pos, rad) in enumerate(lobes):
        sub = bmesh.new()
        bmesh.ops.create_uvsphere(
            sub, u_segments=14, v_segments=10, radius=rad,
            matrix=Matrix.Translation(pos) @ Matrix.Diagonal((1.0, 1.0, rng.uniform(0.84, 1.18), 1.0)),
        )
        for v in sub.verts:
            tvec = noise.turbulence_vector(v.co * 1.5 + V((seed * 2.9, idx * 1.6, 0.4)), 4, False)
            v.co += tvec * (rad * 0.26)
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
        ox, oy = cos(ang0) * 0.18, sin(ang0) * 0.18
        sub = bmesh.new()
        rings = []
        n_rings, segs = 9, 10
        h_max = rng.uniform(1.45, 1.95)
        twist = rng.uniform(2.0, 3.4) * (1 if k % 2 == 0 else -1)
        for ri in range(n_rings):
            u = ri / (n_rings - 1)
            z = u * h_max
            rad = max(0.014, (0.44 * math.sin(max(0.05, min(1.0, u * 0.92 + 0.08)) * pi) ** 0.85) * (1.0 - 0.72 * u))
            cx = ox * (1.0 - u) + 0.18 * sin(u * 4.5 + seed + k) * u
            cy = oy * (1.0 - u) + 0.18 * cos(u * 4.0 + seed + k) * u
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


def _make_plasma_arc_burst_mesh(name: str, seed: int, mat: bpy.types.Material) -> bpy.types.Mesh:
    """Sculpt a multi-branching 3D jagged high-voltage electric discharge burst (ZERO spheres!)."""
    rng = random.Random(seed)
    pb = PartBuilder(name)
    for i in range(14):
        z_d = 1.0 - 2.0 * (i + 0.5) / 14.0
        r_xy = math.sqrt(max(0.0, 1.0 - z_d * z_d))
        ang = i * 2.39996
        d = V((r_xy * cos(ang), r_xy * sin(ang), z_d)).normalized()
        up = V((0, 0, 1)) if abs(d.z) < 0.85 else V((1, 0, 0))
        u = d.cross(up).normalized()
        v = d.cross(u).normalized()
        pts = [V((0, 0, 0))]
        length = rng.uniform(1.1, 1.95)
        for s in range(1, 7):
            t = s / 6.0
            jit = 0.24 * sin(t * pi)
            pts.append(d * (length * t) + u * rng.uniform(-jit, jit) + v * rng.uniform(-jit, jit))
        pb.add_lightning_arc(pts, radius=0.032, mat="spark_cyan")
    me = bpy.data.meshes.new(name)
    pb.bm.to_mesh(me)
    pb.bm.free()
    me.materials.append(mat)
    return me


def _make_fractured_concrete_mesh(name: str, seed: int, mat: bpy.types.Material) -> bpy.types.Mesh:
    rng = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((0.55, 0.42, 0.32, 1.0)))
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=2, use_grid_fill=True)
    for _ in range(5):
        n = V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))).normalized()
        bmesh.ops.bisect_plane(
            bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
            plane_co=n * rng.uniform(0.15, 0.30), plane_no=n, clear_outer=True,
        )
        open_e = [e for e in bm.edges if e.is_boundary]
        if open_e:
            bmesh.ops.contextual_create(bm, geom=open_e)
    for v in bm.verts:
        v.co += noise.noise_vector(v.co * 4.8 + V((seed, seed * 0.6, 0.0))) * 0.032
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        f.smooth = False
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    return me


def _make_pipe_elbow_debris_mesh(name: str, mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    pb = PartBuilder(name)
    pts = [V((-0.34, 0.0, -0.18)), V((-0.14, 0.0, 0.08)), V((0.16, 0.0, 0.16)), V((0.36, 0.0, 0.08))]
    pb.add_pipe_path(pts, radius=0.11, segs=12, mat="Aged_Bronze_Conduit", flange_indices=(1, 2), flange_mat="Riveted_Gunmetal")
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


def _make_dome_shard_mesh(name: str, mat: bpy.types.Material) -> bpy.types.Mesh:
    pb = PartBuilder(name)
    poly = [(-0.38, -0.26), (0.34, -0.32), (0.44, 0.10), (0.14, 0.34), (-0.30, 0.24)]
    pb.add_prism_xy(poly, -0.022, 0.022, "dummy", bevel=0.004, segments=1)
    me = bpy.data.meshes.new(name)
    pb.bm.to_mesh(me)
    pb.bm.free()
    me.materials.append(mat)
    return me


def _make_glass_shard_mesh(name: str, seed: int, mat: bpy.types.Material) -> bpy.types.Mesh:
    rng = random.Random(seed)
    bm = bmesh.new()
    pts = [(-0.18, -0.08), (0.22, -0.04), (0.06 + rng.uniform(-0.06, 0.06), 0.20), (-0.12, 0.10)]
    bot = [bm.verts.new((x, y, -0.008)) for x, y in pts]
    top = [bm.verts.new((x, y, 0.008)) for x, y in pts]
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
        dist = rng.uniform(0.0, 0.56) if i > 0 else 0.0
        sx, sy, sz = rng.uniform(0.28, 0.64), rng.uniform(0.24, 0.52), rng.uniform(0.16, 0.38)
        sub = bmesh.new()
        rot = Rx(rng.uniform(-0.4, 0.4)) @ Ry(rng.uniform(-0.4, 0.4)) @ Rz(rng.uniform(0, 2 * pi))
        bmesh.ops.create_cube(sub, size=1.0, matrix=Matrix.Translation(V((cos(ang) * dist, sin(ang) * dist, sz * 0.42))) @ rot @ Matrix.Diagonal((sx, sy, sz, 1.0)))
        for v in sub.verts:
            v.co += noise.noise_vector(v.co * 4.2 + V((seed + i, i * 1.9, 0.0))) * 0.045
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


def _make_spark_fleck_mesh(name: str, mat: bpy.types.Material) -> bpy.types.Mesh:
    bm = bmesh.new()
    v0 = bm.verts.new((0.0, 0.0, 0.06))
    v1 = bm.verts.new((0.026, 0.0, 0.0))
    v2 = bm.verts.new((-0.015, 0.022, 0.0))
    v3 = bm.verts.new((-0.015, -0.022, 0.0))
    v4 = bm.verts.new((0.0, 0.0, -0.035))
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

    col = bpy.data.collections.get("temple_of_science")
    if col is None:
        raise RuntimeError("Missing 'temple_of_science' collection.")
    root = bpy.data.objects.get("temple_root")
    if root is None:
        raise RuntimeError("Missing 'temple_root' empty.")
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

    for ob in list(col.all_objects):
        if ob.name.startswith("build_scaffold_"):
            bpy.data.objects.remove(ob, do_unlink=True)
    for ob in list(col.all_objects):
        if ob.animation_data:
            ob.animation_data_clear()
    for act in list(bpy.data.actions):
        if act.users == 0:
            bpy.data.actions.remove(act)
    for me in list(bpy.data.meshes):
        if me.users == 0:
            bpy.data.meshes.remove(me)
    for m in list(bpy.data.materials):
        if m.name.startswith("temple_fx_") and m.users == 0:
            bpy.data.materials.remove(m)

    scaffolds = _build_scaffold_rig(mats, col, root)
    bpy.context.view_layer.update()

    # Animate all top-level temple objects + Armillary children (`Orb`, `RingA`, `RingB`)
    # Note: `pediment_fang` rides cleanly with `entablature` as its child!
    OB = {o.name: o for o in col.all_objects if o.name not in ("temple_root", "pediment_fang")}
    HOME = {
        name: Matrix.LocRotScale(o.matrix_basis.to_translation(), o.matrix_basis.to_quaternion(), ONE)
        for name, o in OB.items()
    }

    def hidden(name: str) -> Matrix:
        return Tm(HOME[name].translation + Z * -0.06) @ Sc(NIL)

    PYLONS = ["pylon_01", "pylon_02", "pylon_03", "pylon_04"]
    SCAFFOLDS = [o.name for o in scaffolds]
    STATIC_BASE = [n for n in OB if n not in SCAFFOLDS]

    # ------------------------------------------------------------------
    # 1. IDLE (96 frames / 4.0 s seamlessly looping)
    # ------------------------------------------------------------------
    IDLE_FRAMES = 96
    IDLE_T = IDLE_FRAMES / FPS
    for name in STATIC_BASE:
        if name == "RingB":
            _bake(OB[name], "Idle", IDLE_FRAMES, lambda t, n=name: HOME[n] @ Rz(2.0 * pi * t / IDLE_T))
        elif name == "Orb":
            _bake(OB[name], "Idle", IDLE_FRAMES, lambda t, n=name: HOME[n] @ Rz(-2.0 * pi * t / IDLE_T) @ Sc(ONE * (1.0 + 0.025 * sin(4.0 * pi * t / IDLE_T))))
        elif name == "telescope":
            _bake(OB[name], "Idle", IDLE_FRAMES, lambda t, n=name: HOME[n] @ Rx(radians(4.0) * sin(2.0 * pi * t / IDLE_T)))
        else:
            _bake(OB[name], "Idle", IDLE_FRAMES, lambda t, n=name: HOME[n])
    for name in SCAFFOLDS:
        _bake(OB[name], "Idle", IDLE_FRAMES, lambda t, n=name: hidden(n))

    # ------------------------------------------------------------------
    # 2. RESEARCH (96 frames / 4.0 s active high-energy spin!)
    # ------------------------------------------------------------------
    for name in STATIC_BASE:
        if name == "RingA":
            _bake(OB[name], "Research", IDLE_FRAMES, lambda t, n=name: HOME[n] @ Rz(2.0 * pi * t / IDLE_T))
        elif name == "RingB":
            _bake(OB[name], "Research", IDLE_FRAMES, lambda t, n=name: HOME[n] @ Rz(-4.0 * pi * t / IDLE_T) @ Rx(radians(18.0) * sin(2.0 * pi * t / IDLE_T)))
        elif name == "Orb":
            _bake(OB[name], "Research", IDLE_FRAMES, lambda t, n=name: HOME[n] @ Rz(4.0 * pi * t / IDLE_T) @ Sc(ONE * (1.0 + 0.06 * sin(8.0 * pi * t / IDLE_T))))
        elif name == "telescope":
            _bake(OB[name], "Research", IDLE_FRAMES, lambda t, n=name: HOME[n] @ Rx(radians(10.0) + radians(6.0) * sin(2.0 * pi * t / IDLE_T)))
        else:
            _bake(OB[name], "Research", IDLE_FRAMES, lambda t, n=name: HOME[n])
    for name in SCAFFOLDS:
        _bake(OB[name], "Research", IDLE_FRAMES, lambda t, n=name: hidden(n))

    # ------------------------------------------------------------------
    # 3. BUILD (240 frames / 10.0 s — ZERO taffy stretching, octagonal crane rig!)
    # ------------------------------------------------------------------
    BUILD_FRAMES = 240
    BUILD_T = BUILD_FRAMES / FPS

    def rigid_rise(name: str, a: float, b: float, depth_z: float):
        def fn(t: float) -> Matrix:
            p = t / BUILD_T
            if p <= a:
                return hidden(name)
            k = lin(p, a, b)
            ease = smoother(k)
            sc_u = sm(min(1.0, k / 0.04))
            return Tm(Z * (-depth_z * (1.0 - ease))) @ HOME[name] @ Sc(ONE * sc_u)
        return fn

    def crane_lower(name: str, a: float, b: float, drop_z: float, offset_xy: V = V((0.0, 0.0, 0.0))):
        def fn(t: float) -> Matrix:
            p = t / BUILD_T
            if p <= a:
                return hidden(name)
            k = lin(p, a, b)
            sc_u = sm(min(1.0, k / 0.14))
            land = ease_out_bounce_settle(k, amp=0.025)
            d_pos = (Z * drop_z + offset_xy) * (1.0 - land)
            return Tm(d_pos) @ HOME[name] @ Sc(ONE * sc_u)
        return fn

    def scaffold_life(name: str, delay: float):
        def fn(t: float) -> Matrix:
            p = t / BUILD_T
            if p <= 0.02 + delay or p >= 0.96 - delay * 0.4:
                return hidden(name)
            up = ramp(p, 0.02 + delay, 0.14 + delay)
            down = 1.0 - ramp(p, 0.82 + delay * 0.4, 0.95 - delay * 0.3)
            k = up * down
            if k <= 0.005:
                return hidden(name)
            return Tm(Z * (-6.60 * (1.0 - k))) @ HOME[name]
        return fn

    # Stage 1: Concrete Plinth + 4 Octagonal Corner Scaffolding & Crane Masts
    _bake(OB["plinth"], "Build", BUILD_FRAMES, rigid_rise("plinth", 0.005, 0.12, 0.38))
    for idx, sname in enumerate(SCAFFOLDS):
        _bake(OB[sname], "Build", BUILD_FRAMES, scaffold_life(sname, 0.012 * idx))

    # Stage 2: Battered Concrete Drum & 8 Corner Buttress Piers rise solidly
    _bake(OB["drum"], "Build", BUILD_FRAMES, rigid_rise("drum", 0.10, 0.38, 2.45))
    _bake(OB["columns"], "Build", BUILD_FRAMES, rigid_rise("columns", 0.16, 0.44, 2.45))

    # Stage 3: Armored Blast Door, Octagonal Entablature (+ Pediment Fang) & 4 Bronze Conduit Pylons!
    _bake(OB["door"], "Build", BUILD_FRAMES, crane_lower("door", 0.38, 0.50, 0.35, offset_xy=V((0.0, -0.42, 0.0))))
    _bake(OB["entablature"], "Build", BUILD_FRAMES, crane_lower("entablature", 0.40, 0.56, 0.88))
    pylon_dirs = [V((-1, -0.4, 0)).normalized(), V((1, -0.4, 0)).normalized(), V((-1, 0.4, 0)).normalized(), V((1, 0.4, 0)).normalized()]
    for idx, (pname, pdir) in enumerate(zip(PYLONS, pylon_dirs)):
        a = 0.46 + 0.03 * idx
        _bake(OB[pname], "Build", BUILD_FRAMES, crane_lower(pname, a, a + 0.13, 0.48, offset_xy=pdir * 0.42))

    # Stage 4: Riveted Armored Observatory Dome, Telescope & Mast Crown Pedestal crane down!
    _bake(OB["dome"], "Build", BUILD_FRAMES, crane_lower("dome", 0.54, 0.72, 1.05))
    _bake(OB["telescope"], "Build", BUILD_FRAMES, crane_lower("telescope", 0.66, 0.78, 0.45, offset_xy=V((0.0, -0.35, 0.0))))
    _bake(OB["mast"], "Build", BUILD_FRAMES, crane_lower("mast", 0.70, 0.81, 0.65))

    # Stage 5: Armillary Gyroscope & Plasma Containment Orb lower cleanly & spin up!
    _bake(OB["Armillary"], "Build", BUILD_FRAMES, lambda t: HOME["Armillary"])
    _bake(OB["RingA"], "Build", BUILD_FRAMES, crane_lower("RingA", 0.75, 0.86, 0.72))
    _bake(OB["RingB"], "Build", BUILD_FRAMES, crane_lower("RingB", 0.80, 0.90, 0.58))
    def orb_build(t: float) -> Matrix:
        p = t / BUILD_T
        if p <= 0.84:
            return hidden("Orb")
        k = lin(p, 0.84, 0.94)
        return HOME["Orb"] @ Rz((1.0 - k) * pi) @ Sc(ONE * sm(k))
    _bake(OB["Orb"], "Build", BUILD_FRAMES, orb_build)

    # ------------------------------------------------------------------
    # 4. DIE (132 frames / 5.5 s) — Supercritical Plasma Overload & Bunker Collapse!
    # ------------------------------------------------------------------
    DIE_FRAMES = 132
    SINK0, SINK1 = 3.85, 5.45
    SINK_D = 7.4

    def sink_dz(t: float) -> float:
        return -SINK_D * smoother(lin(t, SINK0, SINK1))

    def ballistic_fall(name: str, t0: float, vel_xy: V, vz0: float, ground_z: float, spin_euler: tuple[float, float, float], world_z0: float | None = None):
        p0_z = HOME[name].translation.z if world_z0 is None else world_z0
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
                spin_k = dt / max(0.1, t_hit)
            else:
                dt2 = dt - t_hit
                bounce_t = 0.25
                slide = min(dt2, 0.30) * 0.22
                bz = 0.24 * sin(pi * min(1.0, dt2 / bounce_t)) * (1.0 - min(1.0, dt2 / bounce_t)) if dt2 < bounce_t else 0.0
                pos_off = vel_xy * (t_hit + slide) + Z * ((ground_z - p0_z) + bz)
                spin_k = 1.0 + 0.08 * min(1.0, dt2 / bounce_t)
            rot = Rx(spin_euler[0] * spin_k) @ Ry(spin_euler[1] * spin_k) @ Rz(spin_euler[2] * spin_k)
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

    _bake(OB["plinth"], "Die", DIE_FRAMES, lambda t: Tm(Z * (sink_dz(t) - 0.06 * ramp(t, 0.25, 1.1))) @ HOME["plinth"])
    _bake(OB["Armillary"], "Die", DIE_FRAMES, lambda t: HOME["Armillary"])

    # 1. Plasma Containment Orb goes supercritical (0.00 -> 0.22s violent swell) and SHATTERS!
    def orb_die(t: float) -> Matrix:
        if t < 0.22:
            k = t / 0.22
            shudder = 0.04 * sin(t * 90.0)
            return Tm(V((shudder, -shudder, 0.0))) @ HOME["Orb"] @ Rz(t * 25.0) @ Sc(ONE * (1.0 + 0.55 * k * k))
        return Tm(V((0.0, 0.0, -8.0))) @ Sc(NIL)

    _bake(OB["Orb"], "Die", DIE_FRAMES, orb_die)

    # 2. RingA & RingB blow cleanly off their trunnions with real gravity & courtyard bounce!
    _bake(
        OB["RingA"], "Die", DIE_FRAMES,
        ballistic_fall("RingA", 0.16, V((2.4, -1.6, 0.0)), 3.8, 0.16, (radians(210.0), radians(-150.0), radians(95.0)), world_z0=5.76),
    )
    _bake(
        OB["RingB"], "Die", DIE_FRAMES,
        ballistic_fall("RingB", 0.14, V((-2.6, -1.8, 0.0)), 4.4, 0.12, (radians(-260.0), radians(190.0), radians(-140.0)), world_z0=5.76),
    )

    # 3. Mast & Telescope blast off the breached dome!
    _bake(
        OB["mast"], "Die", DIE_FRAMES,
        ballistic_fall("mast", 0.20, V((-1.4, 1.5, 0.0)), 2.8, 0.26, (radians(140.0), radians(-115.0), radians(75.0)), world_z0=4.54),
    )
    _bake(
        OB["telescope"], "Die", DIE_FRAMES,
        ballistic_fall("telescope", 0.22, V((0.35, -2.55, 0.0)), 2.4, 0.26, (radians(-115.0), radians(32.0), radians(-18.0)), world_z0=3.86),
    )

    # 4. Riveted Armored Dome kicks upward from the plasma overpressure, then implodes sideways into the bunker!
    def dome_die(t: float) -> Matrix:
        dz_s = sink_dz(t)
        kick = 0.34 * sin(pi * lin(t, 0.16, 0.44)) if 0.16 < t < 0.44 else 0.0
        cave = ease_out_bounce_settle(lin(t, 0.26, 1.18), amp=0.04)
        rot = Rx(radians(-22.0) * cave) @ Ry(radians(18.0) * cave) @ Rz(radians(-10.0) * cave)
        return Tm(V((0.32 * cave, -0.28 * cave, kick - 1.72 * cave + dz_s))) @ HOME["dome"] @ rot

    _bake(OB["dome"], "Die", DIE_FRAMES, dome_die)

    # 5. All 4 Bronze Conduit Pylons snap & topple outward radially!
    pylon_tilts = [
        Rx(radians(-36.0)) @ Ry(radians(-48.0)),  # pylon_01 (-X, -Y)
        Rx(radians(-36.0)) @ Ry(radians( 48.0)),  # pylon_02 (+X, -Y)
        Rx(radians( 36.0)) @ Ry(radians(-48.0)),  # pylon_03 (-X, +Y)
        Rx(radians( 36.0)) @ Ry(radians( 48.0)),  # pylon_04 (+X, +Y)
    ]
    for idx, (pname, pdir, ptilt) in enumerate(zip(PYLONS, pylon_dirs, pylon_tilts)):
        t0 = 0.30 + 0.08 * idx
        _bake(OB[pname], "Die", DIE_FRAMES, topple_fall(pname, t0, 0.92, pdir * 0.42 + Z * -0.42, ptilt))

    # 6. Heavy Double Blast Door blows flat onto front hazard stairs; Entablature, Drum & Buttresses collapse!
    _bake(OB["door"], "Die", DIE_FRAMES, topple_fall("door", 0.24, 0.68, V((0.12, -1.35, -0.14)), Rx(radians(-86.0)) @ Rz(radians(11.0))))
    _bake(OB["entablature"], "Die", DIE_FRAMES, topple_fall("entablature", 0.32, 1.02, V((-0.18, -0.38, -1.28)), Rx(radians(-18.0)) @ Ry(radians(11.0))))
    _bake(OB["drum"], "Die", DIE_FRAMES, topple_fall("drum", 0.38, 1.05, V((0.08, -0.12, -1.25)), Rx(radians(-8.0)) @ Ry(radians(-6.0))))
    _bake(OB["columns"], "Die", DIE_FRAMES, topple_fall("columns", 0.42, 1.08, V((-0.10, 0.06, -1.32)), Rx(radians(6.0)) @ Ry(radians(8.0))))

    # ------------------------------------------------------------------
    # 5. ZERO-ICOSPHERE PLASMA-OVERLOAD DEATH FX (`temple_death_fx`, track `"Death"`)
    # ------------------------------------------------------------------
    rng = random.Random(91)
    fmats = _build_fx_materials()

    me_smoke = [_make_cumulus_mesh(f"tfx_smoke_{i}", 110 + i * 7, fmats["smoke"], n_lobes=8) for i in range(4)]
    me_dust = [_make_cumulus_mesh(f"tfx_dust_{i}", 210 + i * 11, fmats["dust"], n_lobes=7) for i in range(3)]
    me_plasma = [_make_flame_tongue_mesh(f"tfx_plasma_{i}", 310 + i * 13, fmats["plasma_burst"]) for i in range(3)]
    me_fire = [_make_flame_tongue_mesh(f"tfx_fire_{i}", 350 + i * 13, fmats["fire"]) for i in range(3)]
    me_arcs = _make_plasma_arc_burst_mesh("tfx_arc_burst", 412, fmats["spark_cyan"])
    me_stones = [_make_fractured_concrete_mesh(f"tfx_concrete_{i}", 510 + i * 17, mats["Weathered_Concrete"]) for i in range(5)]
    me_pipe = _make_pipe_elbow_debris_mesh("tfx_pipe_elbow", mats)
    me_dome_r = _make_dome_shard_mesh("tfx_dome_red", mats["team_color"])
    me_dome_o = _make_dome_shard_mesh("tfx_dome_olive", mats["Olive_Dome_Armor"])
    me_glass = [_make_glass_shard_mesh(f"tfx_glass_{i}", 610 + i * 19, mats["Optical_Cyan_Lens"]) for i in range(3)]
    me_mounds = [_make_rubble_mound_mesh(f"tfx_mound_{i}", 710 + i * 23, mats["Weathered_Concrete"]) for i in range(3)]
    me_spark_c = _make_spark_fleck_mesh("tfx_spark_cyan", fmats["spark_cyan"])
    me_spark_o = _make_spark_fleck_mesh("tfx_spark_orange", fmats["ember_orange"])
    me_scorch = _make_scorch_plane_mesh("tfx_scorch", fmats["scorch"])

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
        return 1.0 - smoother(lin(t, 4.00, 5.35))

    # A. Supercritical Cyan Plasma Overload Flash + 3D Electric Arc Discharge!
    spawn_fx(
        "Flash_Plasma_Core",
        me_plasma[0],
        lambda t: None
        if t < 0.14 or t > 0.72
        else (
            V((0.0, 0.0, 4.95)),
            Quaternion(Z, t * 7.0),
            V((2.6, 2.6, 2.2)) * sin(pi * (t - 0.14) / 0.58),
        ),
    )
    spawn_fx(
        "Plasma_Arc_Discharge",
        me_arcs,
        lambda t: None
        if t < 0.12 or t > 0.66
        else (
            V((0.0, 0.0, 5.65)),
            Quaternion(Z, t * 14.0) @ Quaternion(X, t * 6.0),
            1.75 * sin(pi * (t - 0.12) / 0.54),
        ),
    )
    spawn_fx(
        "Flash_Bunker_Breach",
        me_fire[0],
        lambda t: None
        if t < 0.22 or t > 0.74
        else (
            V((0.0, -2.15, 0.85)),
            Quaternion(X, radians(-78.0)) @ Quaternion(Z, t * 5.0),
            V((1.65, 1.50, 1.45)) * sin(pi * (t - 0.22) / 0.52),
        ),
    )

    # B. Irregular Noise-Feathered Wet-Concrete Scorch Decal (clears cleanly underground at end!)
    spawn_fx(
        "Scorch_Blast_Decal",
        me_scorch,
        lambda t: None
        if t < 0.18 or t > 4.82
        else (
            V((0.0, 0.0, 0.016 - 0.22 * ramp(t, 4.30, 4.82))),
            Quaternion(Z, 0.4),
            V((5.6 * ramp(t, 0.18, 1.25), 5.6 * ramp(t, 0.18, 1.25), 1.0)),
        ),
    )

    # C. 5 Craggy Fractured Concrete Rubble Mounds around collapsing bunker base
    for idx in range(5):
        a = radians(-90.0 + idx * 72.0)
        mloc = V((cos(a) * 2.55, sin(a) * 2.55, 0.0))
        yaw = rng.uniform(0.0, 2.0 * pi)
        msc = rng.uniform(0.95, 1.35)
        te = 0.28 + 0.07 * idx

        def mound_fn(t: float, p=mloc, yw=yaw, s=msc, t_e=te):
            if t < t_e:
                return None
            g = ramp(t, t_e, t_e + 0.62)
            return p + Z * sink_dz(t), Quaternion(Z, yw), V((s * g, s * g, s * 0.85 * g))

        spawn_fx(f"Rubble_Mound_{idx + 1:02d}", me_mounds[idx % len(me_mounds)], mound_fn)

    # D. 12 Rolling Concrete Dust Shockwave Billows
    for i in range(12):
        ang = (2.0 * pi * i) / 12.0 + rng.uniform(-0.15, 0.15)
        dv = V((cos(ang), sin(ang), 0.0))
        sz = rng.uniform(1.05, 1.65)
        ts = rng.uniform(0.28, 0.54)
        dur = rng.uniform(2.1, 2.8)
        sp = rng.uniform(-1.2, 1.2)

        def dust_fn(t: float, d=dv, s=sz, t0=ts, du=dur, spr=sp):
            if t < t0 or t > t0 + du or t > 4.85:
                return None
            k = (t - t0) / du
            r_cur = 2.4 + 3.4 * (1.0 - (1.0 - k) ** 2.2)
            z_cur = 0.36 + 1.15 * (k ** 0.85)
            sc = s * (0.35 + 1.10 * sm(k * 2.2)) * (1.0 - smoother(lin(k, 0.56, 1.0))) * (1.0 - smoother(lin(t, 4.10, 4.82)))
            if sc < 0.14:
                return None
            return V((d.x * r_cur, d.y * r_cur, z_cur)), Quaternion(Z, spr * k + ang), V((sc * 1.2, sc * 1.2, sc * 0.78))

        spawn_fx(f"Dust_Wave_{i + 1:02d}", me_dust[i % len(me_dust)], dust_fn)

    # E. Real Ballistic Fractured Architectural Debris (38 pieces with gravity + bounce!)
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
                bt = 0.22
                sl = min(dt2, 0.28) * 0.22
                bz = 0.22 * sin(pi * min(1.0, dt2 / bt)) * (1.0 - min(1.0, dt2 / bt)) if dt2 < bt else 0.0
                px, py, pz = p0.x + cos(ang) * spd * (t_hit + sl), p0.y + sin(ang) * spd * (t_hit + sl), gz + bz
                rot = Quaternion(ax, (t_hit + min(dt2, bt) * 0.2) * sp_s)
            return V((px, py, pz + sink_dz(t))), rot, sc_v * fx_fade(t)

        return fn

    for i in range(14):
        ang = (2.0 * pi * i) / 14.0 + rng.uniform(-0.2, 0.2)
        p0 = V((cos(ang) * rng.uniform(1.0, 2.2), sin(ang) * rng.uniform(1.0, 2.2), rng.uniform(2.0, 4.4)))
        sc = V((rng.uniform(0.6, 1.25),) * 3)
        spawn_fx(
            f"Rubble_Concrete_{i + 1:02d}", me_stones[i % len(me_stones)],
            make_debris_fn(p0, ang, rng.uniform(1.8, 4.2), rng.uniform(2.8, 6.4), rng.uniform(0.18, 0.44), sc,
                           V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))).normalized(), rng.uniform(4, 9), 0.14),
        )
    for i in range(8):
        ang = (2.0 * pi * i) / 8.0 + rng.uniform(-0.25, 0.25)
        p0 = V((cos(ang) * rng.uniform(1.2, 2.1), sin(ang) * rng.uniform(1.2, 2.1), rng.uniform(2.6, 3.8)))
        spawn_fx(
            f"Debris_Pipe_{i + 1:02d}", me_pipe,
            make_debris_fn(p0, ang, rng.uniform(2.0, 4.0), rng.uniform(3.2, 5.8), rng.uniform(0.20, 0.38), V((0.9, 0.9, 0.9)),
                           V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))).normalized(), rng.uniform(3.5, 7.5), 0.12),
        )
    for i in range(8):
        ang = (2.0 * pi * i) / 8.0 + 0.3
        p0 = V((cos(ang) * rng.uniform(0.9, 1.7), sin(ang) * rng.uniform(0.9, 1.7), rng.uniform(3.4, 4.5)))
        spawn_fx(
            f"Debris_DomePlate_{i + 1:02d}", me_dome_r if i % 2 == 0 else me_dome_o,
            make_debris_fn(p0, ang, rng.uniform(2.2, 4.6), rng.uniform(3.8, 7.2), rng.uniform(0.16, 0.34), V((1.0, 1.0, 1.0)),
                           V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))).normalized(), rng.uniform(5.0, 10.0), 0.06),
        )
    for i in range(8):
        ang = (2.0 * pi * i) / 8.0 + rng.uniform(-0.2, 0.2)
        p0 = V((cos(ang) * 0.65, sin(ang) * 0.65, rng.uniform(5.3, 6.1)))
        spawn_fx(
            f"Debris_Glass_{i + 1:02d}", me_glass[i % len(me_glass)],
            make_debris_fn(p0, ang, rng.uniform(3.0, 5.6), rng.uniform(2.4, 5.4), rng.uniform(0.14, 0.24), V((1.1, 1.1, 1.0)),
                           V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))).normalized(), rng.uniform(9.0, 15.0), 0.04),
        )

    # F. Residual Electric-Cyan Plasma Tongues (inside shattered dome crater) + Secondary Orange Fires!
    plasma_sites = [
        (V((0.0, 0.0, 2.85)), 1.05, 1.75, 0.22),
        (V((-0.65, -0.40, 2.65)), 0.78, 1.35, 0.28),
        (V((0.65, 0.35, 2.65)), 0.78, 1.35, 0.32),
        (V((0.0, -1.85, 0.55)), 0.68, 1.15, 0.30),
    ]
    for idx, (fp, fw, fh, ts) in enumerate(plasma_sites):
        fr, ph = rng.uniform(11.0, 17.0), rng.uniform(0.0, 6.28)

        def pl_fn(t: float, p=fp, w=fw, h=fh, t0=ts, f_=fr, phase=ph):
            if t < t0 or t > 4.45:
                return None
            b = ramp(t, t0, t0 + 0.35) * (1.0 - smoother(lin(t, 3.25, 4.42)))
            if b <= 0.01:
                return None
            lick = 0.76 + 0.30 * sin(t * f_ + phase)
            return p + Z * sink_dz(t), Quaternion(Z, t * 2.2 + phase), V((w * b, w * b, h * b * lick))

        spawn_fx(f"Plasma_Flame_{idx + 1:02d}", me_plasma[idx % len(me_plasma)], pl_fn)

    fire_sites = [
        (V((0.55, -0.65, 2.55)), 0.92, 1.55, 0.26),
        (V((-0.75, 0.55, 2.55)), 0.88, 1.45, 0.30),
        (V((0.0, -2.05, 0.45)), 0.92, 1.50, 0.26),
        (V((1.95, -0.55, 0.50)), 0.72, 1.25, 0.36),
        (V((-1.95, -0.55, 0.50)), 0.72, 1.25, 0.38),
    ]
    for idx, (fp, fw, fh, ts) in enumerate(fire_sites):
        fr, ph = rng.uniform(9.0, 14.0), rng.uniform(0.0, 6.28)

        def fi_fn(t: float, p=fp, w=fw, h=fh, t0=ts, f_=fr, phase=ph):
            if t < t0 or t > 4.65:
                return None
            b = ramp(t, t0, t0 + 0.38) * (1.0 - smoother(lin(t, 3.65, 4.62)))
            if b <= 0.01:
                return None
            lick = 0.78 + 0.26 * sin(t * f_ + phase)
            return p + Z * sink_dz(t), Quaternion(Z, t * 1.4 + phase), V((w * b, w * b, h * b * lick))

        spawn_fx(f"Fire_Plume_{idx + 1:02d}", me_fire[idx % len(me_fire)], fi_fn)

    # G. 18 Towering Volumetric-Look Smoke Billows clearing cleanly before frame 118!
    for i in range(18):
        t_emit = 0.20 + 0.14 * i
        life = rng.uniform(2.0, 2.65)
        src = V((rng.uniform(-1.4, 1.4), rng.uniform(-1.5, 1.3), rng.uniform(2.2, 4.1)))
        drift = V((rng.uniform(0.5, 1.8), rng.uniform(0.2, 1.2), rng.uniform(4.6, 6.8)))
        sz = rng.uniform(1.25, 2.05)
        sp = rng.uniform(-1.1, 1.1)

        def sm_fn(t: float, te=t_emit, lf=life, s0=src, dr=drift, s=sz, spr=sp):
            if t < te or t > te + lf or t > 4.78:
                return None
            k = (t - te) / lf
            grow = 0.35 + 1.15 * sm(k * 1.55)
            dissolve = 1.0 - smoother(lin(k, 0.70, 1.0))
            end_clear = 1.0 - smoother(lin(t, 4.05, 4.76))
            sc = s * grow * dissolve * end_clear
            if sc < 0.16:
                return None
            return s0 + dr * (k ** 0.90) + Z * sink_dz(t) * 0.15, Quaternion(Z, spr * k + te), V((sc * 1.12, sc * 1.12, sc * 0.96))

        spawn_fx(f"Smoke_Billow_{i + 1:02d}", me_smoke[i % len(me_smoke)], sm_fn)

    # H. 24 Swirling Dual-Color Sparks (12 Electric Cyan Plasma Sparks + 12 Molten Orange Embers!)
    for i in range(24):
        is_cyan = (i % 2 == 0)
        t_em = 0.14 + rng.uniform(0.0, 2.1)
        life = rng.uniform(1.2, 2.2)
        ang0 = rng.uniform(0.0, 2.0 * pi)
        r0 = rng.uniform(0.4, 2.0)
        zb = rng.uniform(1.4, 4.4)
        rh = rng.uniform(4.0, 7.6)
        s_e = rng.uniform(0.85, 1.55)

        def sp_fn(t: float, te=t_em, lf=life, a0=ang0, rad0=r0, z0=zb, r_h=rh, sc_=s_e):
            if t < te or t > te + lf or t > 4.75:
                return None
            k = (t - te) / lf
            a = a0 + k * 5.6
            r = rad0 + 1.2 * k
            p = V((cos(a) * r + 0.6 * k, sin(a) * r + 0.3 * k, z0 + r_h * k))
            return p, Quaternion(V((1, 1, 0)).normalized(), k * 14.0), sc_ * sin(pi * k) * fx_fade(t)

        spawn_fx(
            f"{'Plasma_Spark' if is_cyan else 'Ember'}_{i + 1:02d}",
            me_spark_c if is_cyan else me_spark_o,
            sp_fn,
        )

    # Reset cleanly to Idle frame 0 (FX excluded)
    lc = bpy.context.view_layer.layer_collection.children
    if FX_COLL in lc:
        lc[FX_COLL].exclude = True
    scene.frame_start = 0
    scene.frame_end = IDLE_FRAMES
    for ob in col.all_objects:
        if ob.animation_data:
            for tr in ob.animation_data.nla_tracks:
                tr.mute = tr.name != "Idle"
    scene.frame_set(0)
    bpy.context.view_layer.update()

    summary = {
        "temple_animated_objects": len(OB),
        "clips": ["Idle", "Research", "Build", "Die"],
        "death_fx_objects": len(fx_col.objects),
        "icospheres_used": 0,
    }
    print("PHOTOREALISTIC_TEMPLE_ANIMATED:", summary)
    return summary


def preview_clip(clip_name: str, frame: int = 0) -> None:
    scene = bpy.context.scene
    lc = bpy.context.view_layer.layer_collection.children
    if FX_COLL in lc:
        lc[FX_COLL].exclude = (clip_name != "Die")
    col = bpy.data.collections.get("temple_of_science")
    if col:
        for ob in col.all_objects:
            if ob.animation_data:
                ob.animation_data.action = None
                for tr in ob.animation_data.nla_tracks:
                    tr.mute = (tr.name != clip_name)
    fx_col = bpy.data.collections.get(FX_COLL)
    if fx_col:
        for ob in fx_col.all_objects:
            if ob.animation_data:
                ob.animation_data.action = None
                for tr in ob.animation_data.nla_tracks:
                    tr.mute = (tr.name != "Death")
    ends = {"Idle": 96, "Research": 96, "Build": 240, "Die": 132}
    scene.frame_start = 0
    scene.frame_end = ends.get(clip_name, 132)
    scene.frame_set(frame)
    bpy.context.view_layer.update()
