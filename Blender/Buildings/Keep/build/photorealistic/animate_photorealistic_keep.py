"""Photorealistic Keep — Cinema-Grade Build, Idle, Train, LaunchBalloon, Die & Zero-Icosphere Death FX.

Generates clean per-object 24 fps NLA tracks on `keep` (`Idle`, `Build`, `Train`,
`LaunchBalloon`, `Die`) plus a companion `keep_death_fx` collection (`Death` clip)
built from procedurally fractured architectural rubble, twisted steel/gold girders,
shattered cupola glass shards, sculpted multi-lobe volumetric-look smoke & dust
billows, twisted flame plumes, and swirling incandescent embers — ZERO icospheres.
"""

from __future__ import annotations

import math
import random
from math import cos, pi, radians, sin

import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector as V, noise

from geom_utils import PartBuilder

FPS = 24
FX_COLL = "keep_death_fx"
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


def quad_in(t: float, a: float, b: float) -> float:
    k = lin(t, a, b)
    return k * k


def ease_out_bounce_settle(k: float, amp: float = 0.035) -> float:
    """Heavy architectural settle with one crisp tiny damped thud at landing."""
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
    keep_col: bpy.types.Collection,
    root: bpy.types.Object,
) -> list[bpy.types.Object]:
    """Build 4 realistic industrial steel-and-timber temporary scaffolding gantries for the Build clip."""
    # Ensure a weathered timber plank material exists for construction catwalks
    timber_mat = bpy.data.materials.get("Scaffold_Timber")
    if timber_mat is None:
        timber_mat = bpy.data.materials.new("Scaffold_Timber")
        timber_mat.use_nodes = True
        nt = timber_mat.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (12.0, 2.0, 2.0)
        nt.links.new(geom.outputs["Position"], mp.inputs["Vector"])
        n_w = nt.nodes.new("ShaderNodeTexNoise")
        n_w.inputs["Scale"].default_value = 3.5
        n_w.inputs["Detail"].default_value = 8.0
        nt.links.new(mp.outputs["Vector"], n_w.inputs["Vector"])
        ramp_w = nt.nodes.new("ShaderNodeValToRGB")
        ramp_w.color_ramp.elements[0].color = (0.14, 0.085, 0.042, 1.0)
        ramp_w.color_ramp.elements[1].color = (0.30, 0.19, 0.10, 1.0)
        nt.links.new(n_w.outputs["Fac"], ramp_w.inputs["Fac"])
        nt.links.new(ramp_w.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.78
        timber_mat.diffuse_color = (0.24, 0.15, 0.08, 1.0)
    mats["Scaffold_Timber"] = timber_mat

    scaffolds: list[bpy.types.Object] = []
    # 4 perimeter steel scaffolding towers along -Y, +X, +Y, -X (strictly inside ±4.88 m!)
    sides = [
        ("build_scaffold_S", 0.0),
        ("build_scaffold_E", math.pi * 0.5),
        ("build_scaffold_N", math.pi),
        ("build_scaffold_W", -math.pi * 0.5),
    ]
    for sname, rz in sides:
        pb = PartBuilder(sname, origin=(0.0, 0.0, 0.0))
        rot = Rz(rz)

        def sbox(cx: float, cy: float, cz: float, sx: float, sy: float, sz: float, mat: str, extra_rot: Matrix | None = None) -> None:
            r = rot @ (extra_rot if extra_rot else Matrix.Identity(4))
            pb.add_box(rot @ V((cx, cy, cz)), (sx, sy, sz), mat, rot=r, bevel=0.004, segments=1)

        # Two vertical steel truss bays flanking each facade (pushed cleanly outside Winged Sword!)
        for sx_sign in (-1.0, +1.0):
            xs = [sx_sign * 1.72, sx_sign * 3.00]
            ys = [-4.68, -4.87]
            # 4 vertical steel standards per scaffold bay (Z = 0 -> 4.95)
            for px in xs:
                for py in ys:
                    sbox(px, py, 2.48, 0.052, 0.052, 4.96, "Anodized_Obsidian_Steel")
                    sbox(px, py, 0.025, 0.14, 0.14, 0.05, "Dark_Bronze_Recess")
            # Tall slender steel hoist-crane mast at the outer corner rising to Z = 7.45 with inward jib arm!
            if sx_sign > 0:
                sbox(xs[1], ys[1], 3.72, 0.068, 0.068, 7.44, "Anodized_Obsidian_Steel")
                sbox(xs[1] - 0.55, ys[1] + 0.55, 7.36, 1.55, 0.062, 0.072, "Brushed_Sovereign_Gold", Rz(radians(-45.0)))
                # Diagonal guy-brace supporting the crane jib
                sbox(xs[1] - 0.35, ys[1] + 0.35, 6.95, 1.10, 0.032, 0.032, "Dark_Bronze_Recess", Rz(radians(-45.0)) @ Ry(radians(38.0)))
            # Horizontal ledger bars & timber plank catwalks at Z = 1.65, 3.25, 4.65
            mx = 0.5 * (xs[0] + xs[1])
            my = 0.5 * (ys[0] + ys[1])
            span_x = abs(xs[1] - xs[0])
            for hz in (1.65, 3.25, 4.65):
                for py in ys:
                    sbox(mx, py, hz, span_x + 0.06, 0.040, 0.040, "Anodized_Obsidian_Steel")
                for px in xs:
                    sbox(px, my, hz, 0.040, 0.24, 0.040, "Anodized_Obsidian_Steel")
                for dy_p in (-0.055, 0.0, 0.055):
                    sbox(mx, my + dy_p, hz + 0.034, span_x - 0.04, 0.050, 0.030, "Scaffold_Timber")
                if hz < 4.0:
                    sbox(mx, ys[1], hz + 0.82, span_x + 0.04, 0.028, 0.028, "Brushed_Sovereign_Gold")
            for z_mid in (0.85, 2.45, 3.95):
                for sgn in (-1.0, +1.0):
                    sbox(mx, ys[1], z_mid, 1.85, 0.026, 0.026, "Dark_Bronze_Recess", Ry(sgn * radians(48.0)))
            sbox(xs[1], ys[1], 5.02, 0.085, 0.085, 0.11, "Amber_Light_Flute")

        # High overhead horizontal crane tie-beam connecting the two bays at Z = 4.78
        sbox(0.0, -4.78, 4.78, 3.44, 0.075, 0.085, "Anodized_Obsidian_Steel")
        sbox(0.0, -4.78, 4.86, 3.36, 0.045, 0.038, "Brushed_Sovereign_Gold")

        obj = pb.build_object(mats, keep_col, parent=root)
        scaffolds.append(obj)

    return scaffolds


# ===========================================================================
# ZERO-ICOSPHERE PROCEDURAL VFX SHADERS & SCULPTED ORGANIC MESHES
# ===========================================================================


def _build_fx_materials() -> dict[str, bpy.types.Material]:
    """Create cinema-grade translucent smoke, dust, blackbody fire, blast flash, and scorch shaders."""
    fmats: dict[str, bpy.types.Material] = {}

    def new_mat(name: str) -> tuple[bpy.types.Material, bpy.types.NodeTree]:
        m = bpy.data.materials.new("keep_fx_" + name)
        m.use_nodes = True
        m.node_tree.nodes.clear()
        return m, m.node_tree

    # 1. Soft Edge-Feathered Volumetric-Look Turbulent Smoke Plume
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

    # 3D turbulent billowing density noise
    n_sm = nt.nodes.new("ShaderNodeTexNoise")
    n_sm.inputs["Scale"].default_value = 1.65
    n_sm.inputs["Detail"].default_value = 9.0
    n_sm.inputs["Roughness"].default_value = 0.68
    n_sm.inputs["Distortion"].default_value = 0.55
    nt.links.new(geom.outputs["Position"], n_sm.inputs["Vector"])

    # Rich charcoal-soot to warm sunlit-ash gradient
    r_col = nt.nodes.new("ShaderNodeValToRGB")
    r_col.color_ramp.elements[0].position = 0.25
    r_col.color_ramp.elements[0].color = (0.028, 0.026, 0.028, 1.0)
    r_col.color_ramp.elements[1].position = 0.80
    r_col.color_ramp.elements[1].color = (0.135, 0.125, 0.118, 1.0)
    nt.links.new(n_sm.outputs["Fac"], r_col.inputs["Fac"])
    nt.links.new(r_col.outputs["Color"], bsdf.inputs["Base Color"])

    # Subtle fire-illuminated amber under-glow inside lower smoke billows (Z = 0.5..3.5m)!
    map_fire_z = nt.nodes.new("ShaderNodeMapRange")
    map_fire_z.clamp = True
    map_fire_z.inputs["From Min"].default_value = 0.8
    map_fire_z.inputs["From Max"].default_value = 4.6
    map_fire_z.inputs["To Min"].default_value = 1.15
    map_fire_z.inputs["To Max"].default_value = 0.0
    nt.links.new(sep.outputs["Z"], map_fire_z.inputs["Value"])

    mul_ug = nt.nodes.new("ShaderNodeMath")
    mul_ug.operation = "MULTIPLY"
    nt.links.new(map_fire_z.outputs["Result"], mul_ug.inputs[0])
    nt.links.new(n_sm.outputs["Fac"], mul_ug.inputs[1])
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.28, 0.02, 1.0)
    nt.links.new(mul_ug.outputs["Value"], bsdf.inputs["Emission Strength"])

    # Soft edge-feathering via Layer Weight Facing -> ZERO hard polygonal silhouette!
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

    # Modulate edge opacity with turbulent noise for wispy realistic clouds
    map_n = nt.nodes.new("ShaderNodeMapRange")
    map_n.clamp = True
    map_n.inputs["From Min"].default_value = 0.28
    map_n.inputs["From Max"].default_value = 0.72
    map_n.inputs["To Min"].default_value = 0.15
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

    # 2. Pulverized Limestone Shockwave Dust Cloud (warm buff-beige, edge-feathered!)
    m_d = m.copy()
    m_d.name = "keep_fx_dust_cloud"
    nt_d = m_d.node_tree
    for n in nt_d.nodes:
        if n.type == "VALTORGB":
            n.color_ramp.elements[0].color = (0.28, 0.24, 0.19, 1.0)
            n.color_ramp.elements[1].color = (0.58, 0.51, 0.42, 1.0)
        elif n.type == "BSDF_PRINCIPLED":
            # Disconnect fire underglow on outer dust wave
            for lnk in list(nt_d.links):
                if lnk.to_socket == n.inputs["Emission Strength"]:
                    nt_d.links.remove(lnk)
            n.inputs["Emission Strength"].default_value = 0.0
    m_d.diffuse_color = (0.48, 0.43, 0.36, 0.55)
    fmats["dust"] = m_d

    # 3. Blackbody Turbulent Fire Plume Shader (white-gold core -> orange -> crimson, noise-eroded!)
    m, nt = new_mat("fire_plume")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep_o = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep_o.inputs["Vector"])

    mp_fl = nt.nodes.new("ShaderNodeMapping")
    mp_fl.inputs["Scale"].default_value = (2.8, 2.8, 1.1)
    nt.links.new(tc.outputs["Object"], mp_fl.inputs["Vector"])
    n_fl = nt.nodes.new("ShaderNodeTexNoise")
    n_fl.inputs["Scale"].default_value = 2.6
    n_fl.inputs["Detail"].default_value = 8.0
    n_fl.inputs["Distortion"].default_value = 0.95
    nt.links.new(mp_fl.outputs["Vector"], n_fl.inputs["Vector"])

    # Combine height + noise for flame temperature ramp
    map_h = nt.nodes.new("ShaderNodeMapRange")
    map_h.clamp = True
    map_h.inputs["From Min"].default_value = -0.6
    map_h.inputs["From Max"].default_value = 1.0
    map_h.inputs["To Min"].default_value = 0.0
    map_h.inputs["To Max"].default_value = 0.85
    nt.links.new(sep_o.outputs["Z"], map_h.inputs["Value"])

    mix_t = nt.nodes.new("ShaderNodeMix")
    mix_t.data_type = "FLOAT"
    mix_t.inputs["Factor"].default_value = 0.45
    nt.links.new(map_h.outputs["Result"], mix_t.inputs["A"])
    nt.links.new(n_fl.outputs["Fac"], mix_t.inputs["B"])

    r_fire = nt.nodes.new("ShaderNodeValToRGB")
    r_fire.color_ramp.elements[0].position = 0.08
    r_fire.color_ramp.elements[0].color = (1.0, 0.85, 0.35, 1.0)
    e1 = r_fire.color_ramp.elements.new(0.36)
    e1.color = (1.0, 0.28, 0.015, 1.0)
    e2 = r_fire.color_ramp.elements.new(0.68)
    e2.color = (0.52, 0.045, 0.002, 1.0)
    r_fire.color_ramp.elements[3].position = 0.92
    r_fire.color_ramp.elements[3].color = (0.04, 0.01, 0.005, 1.0)
    nt.links.new(mix_t.outputs["Result"], r_fire.inputs["Fac"])

    nt.links.new(r_fire.outputs["Color"], em.inputs["Color"])
    em.inputs["Strength"].default_value = 34.0

    # Stronger wispy flame noise erosion so flames look jagged & fierce, never solid peach!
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
    m.diffuse_color = (1.0, 0.35, 0.02, 0.8)
    fmats["fire"] = m

    # 4. Jagged Turbulent Thermal Breach Flash (noise-eroded fiery detonation, NEVER a white sphere!)
    m, nt = new_mat("flash_burst")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")

    tc_b = nt.nodes.new("ShaderNodeTexCoord")
    n_b = nt.nodes.new("ShaderNodeTexNoise")
    n_b.inputs["Scale"].default_value = 3.4
    n_b.inputs["Detail"].default_value = 9.0
    n_b.inputs["Distortion"].default_value = 1.1
    nt.links.new(tc_b.outputs["Object"], n_b.inputs["Vector"])

    r_b = nt.nodes.new("ShaderNodeValToRGB")
    r_b.color_ramp.elements[0].position = 0.25
    r_b.color_ramp.elements[0].color = (1.0, 0.28, 0.015, 1.0)
    r_b.color_ramp.elements[1].position = 0.72
    r_b.color_ramp.elements[1].color = (1.0, 0.82, 0.32, 1.0)
    nt.links.new(n_b.outputs["Fac"], r_b.inputs["Fac"])
    nt.links.new(r_b.outputs["Color"], em.inputs["Color"])
    em.inputs["Strength"].default_value = 46.0

    lw_b = nt.nodes.new("ShaderNodeLayerWeight")
    lw_b.inputs["Blend"].default_value = 0.48
    inv_b = nt.nodes.new("ShaderNodeMath")
    inv_b.operation = "SUBTRACT"
    inv_b.inputs[0].default_value = 1.0
    nt.links.new(lw_b.outputs["Facing"], inv_b.inputs[1])
    pow_b = nt.nodes.new("ShaderNodeMath")
    pow_b.operation = "POWER"
    pow_b.inputs[1].default_value = 2.0
    nt.links.new(inv_b.outputs["Value"], pow_b.inputs[0])

    mul_ba = nt.nodes.new("ShaderNodeMath")
    mul_ba.operation = "MULTIPLY"
    mul_ba.use_clamp = True
    nt.links.new(pow_b.outputs["Value"], mul_ba.inputs[0])
    nt.links.new(n_b.outputs["Fac"], mul_ba.inputs[1])

    nt.links.new(mul_ba.outputs["Value"], mix_sh.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(em.outputs["Emission"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    m.diffuse_color = (1.0, 0.55, 0.12, 0.8)
    fmats["flash"] = m

    # 5. Incandescent Swirling Ember Sparks
    m, nt = new_mat("ember_spark")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.56, 0.08, 1.0)
    em.inputs["Strength"].default_value = 48.0
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    m.diffuse_color = (1.0, 0.60, 0.10, 1.0)
    fmats["ember"] = m

    # 6. Irregular Blast Scorch Decal (smooth noise-feathered edge on courtyard tiles!)
    m, nt = new_mat("crater_scorch")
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
    n_sc.inputs["Scale"].default_value = 4.2
    n_sc.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], n_sc.inputs["Vector"])

    mul_sc = nt.nodes.new("ShaderNodeMath")
    mul_sc.operation = "MULTIPLY"
    nt.links.new(grad.outputs["Fac"], mul_sc.inputs[0])
    nt.links.new(n_sc.outputs["Fac"], mul_sc.inputs[1])

    ramp_sc = nt.nodes.new("ShaderNodeValToRGB")
    ramp_sc.color_ramp.elements[0].position = 0.04
    ramp_sc.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_sc.color_ramp.elements[1].position = 0.45
    ramp_sc.color_ramp.elements[1].color = (0.92, 0.92, 0.92, 1.0)
    nt.links.new(mul_sc.outputs["Value"], ramp_sc.inputs["Fac"])

    nt.links.new(ramp_sc.outputs["Color"], mix_sh.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    m.diffuse_color = (0.02, 0.02, 0.02, 0.8)
    fmats["scorch"] = m

    return fmats


def _make_cumulus_cluster_mesh(name: str, seed: int, mat: bpy.types.Material, n_lobes: int = 8) -> bpy.types.Mesh:
    """Sculpt an organic multi-lobe cauliflower cumulus cloud cluster displaced by 3D turbulence — ZERO icospheres!"""
    rng = random.Random(seed)
    bm = bmesh.new()
    # Central core lobe + 7 overlapping bulbous lobes
    lobes = [(V((0.0, 0.0, 0.0)), 0.72)]
    for i in range(n_lobes - 1):
        ang = (2.0 * pi * i) / (n_lobes - 1) + rng.uniform(-0.28, 0.28)
        elev = rng.uniform(-0.35, 0.55)
        dist = rng.uniform(0.32, 0.58)
        rad = rng.uniform(0.42, 0.64)
        pos = V((cos(ang) * dist, sin(ang) * dist, elev * dist))
        lobes.append((pos, rad))

    for idx, (pos, rad) in enumerate(lobes):
        sub = bmesh.new()
        bmesh.ops.create_uvsphere(
            sub, u_segments=14, v_segments=10, radius=rad,
            matrix=Matrix.Translation(pos) @ Matrix.Diagonal((1.0, 1.0, rng.uniform(0.82, 1.18), 1.0)),
        )
        for v in sub.verts:
            # Multi-octave 3D turbulence displacement for organic billowing cloud folds!
            tvec = noise.turbulence_vector(v.co * 1.45 + V((seed * 3.1, idx * 1.7, 0.5)), 4, False)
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


def _make_flame_plume_mesh(name: str, seed: int, mat: bpy.types.Material) -> bpy.types.Mesh:
    """Sculpt a twisted multi-tongue organic roaring flame plume — ZERO primitive cones!"""
    rng = random.Random(seed)
    bm = bmesh.new()
    # 3 interwoven curling flame tongues rising from base Z=0 to Z=1.9
    for k in range(3):
        ang0 = k * (2.0 * pi / 3.0) + rng.uniform(-0.3, 0.3)
        ox, oy = cos(ang0) * 0.22, sin(ang0) * 0.22
        sub = bmesh.new()
        rings = []
        n_rings = 9
        segs = 10
        h_max = rng.uniform(1.55, 2.05)
        twist = rng.uniform(1.8, 3.2) * (1 if k % 2 == 0 else -1)
        for ri in range(n_rings):
            u = ri / (n_rings - 1)
            z = u * h_max
            # Bulges near base (u=0.22), tapers organically into twisting lick tip!
            rad = (0.48 * math.sin(max(0.05, min(1.0, u * 0.92 + 0.08)) * pi) ** 0.85) * (1.0 - 0.72 * u)
            rad = max(0.015, rad)
            cx = ox * (1.0 - u) + 0.20 * sin(u * 4.5 + seed + k) * u
            cy = oy * (1.0 - u) + 0.20 * cos(u * 4.0 + seed + k) * u
            ring = []
            for si in range(segs):
                a = (2.0 * pi * si) / segs + u * twist
                # Star-fluted organic tongue cross-section
                flute = 1.0 + 0.34 * sin(a * 3.0 + u * 5.0 + k)
                px = cx + cos(a) * rad * flute
                py = cy + sin(a) * rad * flute
                v = sub.verts.new((px, py, z))
                ring.append(v)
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


def _make_fractured_stone_mesh(name: str, seed: int, mat: bpy.types.Material, scale_xyz=(0.65, 0.45, 0.38)) -> bpy.types.Mesh:
    """Create a realistic angular fractured limestone ashlar masonry chunk via procedural cleave planes."""
    rng = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((*scale_xyz, 1.0)))
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=2, use_grid_fill=True)
    # Apply 5 random sharp cleavage plane cuts for realistic broken masonry facets!
    for _ in range(5):
        n = V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))).normalized()
        offset = rng.uniform(0.18, 0.36)
        bmesh.ops.bisect_plane(
            bm,
            geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
            plane_co=n * offset,
            plane_no=n,
            clear_outer=True,
            use_snap_center=False,
        )
        # Cap open boundary edges so chunk stays 100% solid watertight!
        open_edges = [e for e in bm.edges if e.is_boundary]
        if open_edges:
            bmesh.ops.contextual_create(bm, geom=open_edges)
    # Subtle craggy stone micro-displacement
    for v in bm.verts:
        v.co += noise.noise_vector(v.co * 4.5 + V((seed, seed * 0.7, 0.0))) * 0.035
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        f.smooth = False
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    return me


def _make_twisted_girder_mesh(name: str, mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    """Create a bent structural I-beam / brushed-gold architectural girder fragment."""
    pb = PartBuilder(name)
    # Slightly bent 2-segment H-beam fragment with bolted end flange
    for seg_i, (sx_c, ang) in enumerate(((-0.34, radians(-5.0)), (0.34, radians(8.0)))):
        rot = Ry(ang) @ Rx(radians(4.0 if seg_i else -3.0))
        pb.add_box((sx_c, 0.0, 0.0), (0.72, 0.04, 0.22), "Anodized_Obsidian_Steel", rot=rot, bevel=0.005)
        pb.add_box((sx_c, 0.0, 0.115), (0.72, 0.16, 0.032), "Brushed_Sovereign_Gold", rot=rot, bevel=0.004)
        pb.add_box((sx_c, 0.0, -0.115), (0.72, 0.16, 0.032), "Anodized_Obsidian_Steel", rot=rot, bevel=0.004)
    # Build mesh directly
    me = bpy.data.meshes.new(name)
    mat_order, mat_idx = [], {}
    for mname in pb.face_mats:
        if mname not in mat_idx:
            mat_idx[mname] = len(mat_order)
            mat_order.append(mname)
    pb.bm.faces.ensure_lookup_table()
    for f, mname in zip(pb.bm.faces, pb.face_mats):
        f.material_index = mat_idx[mname]
    pb.bm.to_mesh(me)
    pb.bm.free()
    for mname in mat_order:
        me.materials.append(mats[mname])
    return me


def _make_roof_plate_shard_mesh(name: str, mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    """Create a jagged torn royal-blue standing-seam armor roof panel shard."""
    pb = PartBuilder(name)
    poly = [(-0.48, -0.32), (0.42, -0.38), (0.55, 0.12), (0.18, 0.42), (-0.36, 0.30)]
    pb.add_prism_xy(poly, -0.025, 0.025, "Royal_Cobalt_Enamel", bevel=0.005, segments=1)
    # Standing-seam rib + gold edge trim still attached to torn plate!
    pb.add_box((-0.14, 0.0, 0.042), (0.045, 0.56, 0.035), "Dark_Bronze_Recess", bevel=0.003)
    pb.add_box((0.22, -0.05, 0.042), (0.038, 0.52, 0.032), "Brushed_Sovereign_Gold", bevel=0.003)
    me = bpy.data.meshes.new(name)
    mat_order, mat_idx = [], {}
    for mname in pb.face_mats:
        if mname not in mat_idx:
            mat_idx[mname] = len(mat_order)
            mat_order.append(mname)
    pb.bm.faces.ensure_lookup_table()
    for f, mname in zip(pb.bm.faces, pb.face_mats):
        f.material_index = mat_idx[mname]
    pb.bm.to_mesh(me)
    pb.bm.free()
    for mname in mat_order:
        me.materials.append(mats[mname])
    return me


def _make_glass_shard_mesh(name: str, seed: int, mat: bpy.types.Material) -> bpy.types.Mesh:
    """Create a razor-sharp angular shattered cupola glass shard."""
    rng = random.Random(seed)
    bm = bmesh.new()
    pts = [
        (-0.22, -0.10),
        (0.26, -0.04),
        (0.08 + rng.uniform(-0.08, 0.08), 0.24),
        (-0.14, 0.12),
    ]
    bot = [bm.verts.new((x, y, -0.009)) for x, y in pts]
    top = [bm.verts.new((x, y, 0.009)) for x, y in pts]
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


def _make_rubble_mound_mesh(name: str, seed: int, mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    """Build a craggy pile of broken travertine masonry slabs & shattered metal beams."""
    rng = random.Random(seed)
    bm = bmesh.new()
    for i in range(9):
        ang = rng.uniform(0.0, 2.0 * pi)
        dist = rng.uniform(0.0, 0.72) if i > 0 else 0.0
        sx = rng.uniform(0.32, 0.78)
        sy = rng.uniform(0.28, 0.62)
        sz = rng.uniform(0.18, 0.44)
        sub = bmesh.new()
        rot = Rx(rng.uniform(-0.4, 0.4)) @ Ry(rng.uniform(-0.4, 0.4)) @ Rz(rng.uniform(0, 2 * pi))
        loc = V((cos(ang) * dist, sin(ang) * dist, sz * 0.42))
        bmesh.ops.create_cube(sub, size=1.0, matrix=Matrix.Translation(loc) @ rot @ Matrix.Diagonal((sx, sy, sz, 1.0)))
        for v in sub.verts:
            v.co += noise.noise_vector(v.co * 3.8 + V((seed + i, i * 2.1, 0.0))) * 0.055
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
    me.materials.append(mats["Travertine_Plinth"])
    return me


def _make_ember_mesh(name: str, mat: bpy.types.Material) -> bpy.types.Mesh:
    """Tiny sharp glowing cinder fleck (diamond tetrahedron/chip, NOT a sphere)."""
    bm = bmesh.new()
    v0 = bm.verts.new((0.0, 0.0, 0.07))
    v1 = bm.verts.new((0.032, 0.0, 0.0))
    v2 = bm.verts.new((-0.018, 0.026, 0.0))
    v3 = bm.verts.new((-0.018, -0.026, 0.0))
    v4 = bm.verts.new((0.0, 0.0, -0.04))
    bm.faces.new([v0, v1, v2])
    bm.faces.new([v0, v2, v3])
    bm.faces.new([v0, v3, v1])
    bm.faces.new([v4, v2, v1])
    bm.faces.new([v4, v3, v2])
    bm.faces.new([v4, v1, v3])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    return me


def _make_scorch_plane_mesh(name: str, mat: bpy.types.Material) -> bpy.types.Mesh:
    """High-res subdivided irregular ground scorch decal sitting cleanly at Z=0.018."""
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
    """Build all 5 Keep NLA clips + zero-icosphere `keep_death_fx` collection cleanly."""
    scene = bpy.context.scene
    scene.render.fps = FPS
    scene.render.fps_base = 1
    scene.frame_set(0)

    keep_col = bpy.data.collections.get("keep")
    if keep_col is None:
        raise RuntimeError("Missing 'keep' collection — run build_photorealistic_keep first.")
    root = bpy.data.objects.get("keep_root")
    if root is None:
        raise RuntimeError("Missing 'keep_root' empty.")

    if mats is None:
        mats = {m.name: m for m in bpy.data.materials}

    # Clean previous animations, scaffolds, and FX collection cleanly
    lc = bpy.context.view_layer.layer_collection.children
    if FX_COLL in lc:
        lc[FX_COLL].exclude = False

    old_fx = bpy.data.collections.get(FX_COLL)
    if old_fx:
        for ob in list(old_fx.objects):
            bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.collections.remove(old_fx)

    for ob in list(keep_col.objects):
        if ob.name.startswith("build_scaffold_"):
            bpy.data.objects.remove(ob, do_unlink=True)

    for ob in list(keep_col.objects):
        if ob.animation_data:
            ob.animation_data_clear()

    for act in list(bpy.data.actions):
        if act.users == 0:
            bpy.data.actions.remove(act)
    for me in list(bpy.data.meshes):
        if me.users == 0:
            bpy.data.meshes.remove(me)
    for m in list(bpy.data.materials):
        if m.name.startswith("keep_fx_") and m.users == 0:
            bpy.data.materials.remove(m)

    # Add temporary industrial construction scaffolding to `keep` collection
    scaffolds = _build_scaffold_rig(mats, keep_col, root)
    bpy.context.view_layer.update()

    OB = {o.name: o for o in keep_col.objects if o.type == "MESH"}
    HOME = {
        name: Matrix.LocRotScale(o.matrix_basis.to_translation(), o.matrix_basis.to_quaternion(), ONE)
        for name, o in OB.items()
    }

    def hidden(name: str) -> Matrix:
        # Scaffolds wait at ground level outside Build, so the Keep's bounds keep ground contact in the game.
        sink = 0.0 if name.startswith("build_scaffold_") else -0.08
        return Tm(HOME[name].translation + Z * sink) @ Sc(NIL)

    TOWERS = ["corner_tower_FL", "corner_tower_FR", "corner_tower_BL", "corner_tower_BR"]
    TOWER_CAPS = ["tower_cap_FL", "tower_cap_FR", "tower_cap_BL", "tower_cap_BR"]
    CLAMPS = [f"mooring_clamp_{i:02d}" for i in range(1, 5)]
    SCAFFOLDS = [o.name for o in scaffolds]
    KEEP_PARTS = [n for n in OB if n not in SCAFFOLDS]

    # ------------------------------------------------------------------
    # 1. IDLE (96 frames / 4.0 s)
    # ------------------------------------------------------------------
    IDLE_FRAMES = 96
    for name in KEEP_PARTS:
        _bake(OB[name], "Idle", IDLE_FRAMES, lambda t, n=name: HOME[n])
    for name in SCAFFOLDS:
        _bake(OB[name], "Idle", IDLE_FRAMES, lambda t, n=name: hidden(n))

    # ------------------------------------------------------------------
    # 2. BUILD (240 frames / 10.0 s) — Rigid Architectural Construction!
    #    ZERO taffy rubber-stretching! Ground rise + overhead crane seating + scaffolding!
    # ------------------------------------------------------------------
    BUILD_FRAMES = 240
    BUILD_T = BUILD_FRAMES / FPS

    def rigid_rise(name: str, a: float, b: float, depth_z: float):
        """Slide a solid structural tier rigidly up out of the foundation bed (never distorts arches!)."""
        def fn(t: float) -> Matrix:
            p = t / BUILD_T
            if p <= a:
                return hidden(name)
            k = lin(p, a, b)
            ease = smoother(k)
            # Tiny brisk scale-in during first 1.5% solely to unmask cleanly inside foundation bed
            sc_u = sm(min(1.0, k / 0.04))
            return Tm(Z * (-depth_z * (1.0 - ease))) @ HOME[name] @ Sc(ONE * sc_u)
        return fn

    def crane_lower(name: str, a: float, b: float, drop_z: float, offset_xy: V = V((0.0, 0.0, 0.0)), start_rot: Matrix | None = None):
        """Lower a heavy prefabricated module cleanly from overhead into place with crisp damped settle."""
        def fn(t: float) -> Matrix:
            p = t / BUILD_T
            if p <= a:
                return hidden(name)
            k = lin(p, a, b)
            sc_u = sm(min(1.0, k / 0.14))
            land = ease_out_bounce_settle(k, amp=0.025)
            d_pos = (Z * drop_z + offset_xy) * (1.0 - land)
            rot_m = Matrix.Identity(4).lerp(start_rot, 1.0 - sm(k)) if start_rot else Matrix.Identity(4)
            return Tm(d_pos) @ HOME[name] @ rot_m @ Sc(ONE * sc_u)
        return fn

    def scaffold_lifecycle(name: str, delay: float):
        """Erect perimeter scaffolding cleanly at start, hold during build, dismantle cleanly at end."""
        def fn(t: float) -> Matrix:
            p = t / BUILD_T
            if p <= 0.02 + delay or p >= 0.96 - delay * 0.5:
                return hidden(name)
            # Erect 0.02..0.14, dismantle 0.82..0.96
            up = ramp(p, 0.02 + delay, 0.14 + delay)
            down = 1.0 - ramp(p, 0.82 + delay * 0.5, 0.95 - delay * 0.4)
            k = up * down
            if k <= 0.005:
                return hidden(name)
            return Tm(Z * (-4.95 * (1.0 - k))) @ HOME[name]
        return fn

    # Stage 1: Foundation plinth & perimeter scaffolding
    _bake(OB["plinth"], "Build", BUILD_FRAMES, rigid_rise("plinth", 0.005, 0.11, 0.24))
    for idx, sname in enumerate(SCAFFOLDS):
        _bake(OB[sname], "Build", BUILD_FRAMES, scaffold_lifecycle(sname, 0.012 * idx))

    # Stage 2: Solid masonry corner towers, bastion core & front gatehouse rise rigidly
    for idx, tname in enumerate(TOWERS):
        a = 0.09 + 0.025 * idx
        _bake(OB[tname], "Build", BUILD_FRAMES, rigid_rise(tname, a, a + 0.26, 4.58))
    _bake(OB["bastion_walls"], "Build", BUILD_FRAMES, rigid_rise("bastion_walls", 0.17, 0.44, 4.38))
    _bake(OB["gatehouse_frame"], "Build", BUILD_FRAMES, rigid_rise("gatehouse_frame", 0.23, 0.49, 5.10))

    # Stage 3: Prefabricated armored tower crowns crane down tightly beneath crane masts!
    for idx, cname in enumerate(TOWER_CAPS):
        a = 0.38 + 0.032 * idx
        _bake(OB[cname], "Build", BUILD_FRAMES, crane_lower(cname, a, a + 0.13, 0.72))

    # Stage 4: Sculpted Winged Sword locks onto gable; heavy Blast Shutter descends into tracks
    _bake(
        OB["emblem_winged_sword"],
        "Build",
        BUILD_FRAMES,
        crane_lower("emblem_winged_sword", 0.48, 0.62, 0.62, offset_xy=V((0.0, -0.34, 0.0))),
    )
    _bake(
        OB["portcullis"],
        "Build",
        BUILD_FRAMES,
        crane_lower("portcullis", 0.52, 0.66, 2.05),
    )

    # Stage 5: Stepped Royal-Blue Ziggurat Roof, Glazed Observation Cupola & Octagonal Landing Deck lower home!
    _bake(OB["roof_ziggurat"], "Build", BUILD_FRAMES, crane_lower("roof_ziggurat", 0.54, 0.72, 0.92))
    _bake(OB["cupola_observatory"], "Build", BUILD_FRAMES, crane_lower("cupola_observatory", 0.66, 0.81, 0.85))
    _bake(OB["balloon_pad"], "Build", BUILD_FRAMES, crane_lower("balloon_pad", 0.74, 0.88, 0.78))

    # Stage 6: 4 Heavy Mechanical Mooring Clamps bolt down & swing shut 1-2-3-4; supply crates settle!
    for idx, cname in enumerate(CLAMPS):
        a = 0.81 + 0.025 * idx
        _bake(OB[cname], "Build", BUILD_FRAMES, crane_lower(cname, a, a + 0.11, 0.55, start_rot=Ry(radians(-58.0))))
    _bake(OB["supply_crates"], "Build", BUILD_FRAMES, crane_lower("supply_crates", 0.78, 0.90, 0.48))

    # ------------------------------------------------------------------
    # 3. TRAIN (120 frames / 5.0 s) — Blast Shutter retracts cleanly into header!
    # ------------------------------------------------------------------
    TRAIN_FRAMES = 120
    for name in KEEP_PARTS:
        if name == "portcullis":
            def gate_train(t: float) -> Matrix:
                lift = ramp(t, 1.0, 2.0) * (1.0 - ramp(t, 3.7, 4.7))
                # Lift +1.85 m (a Forester clears the 2.41 m shutter's lower edge) with upper-slat roll compression.
                return Tm(Z * (1.85 * lift)) @ HOME["portcullis"] @ Sc((1.0, 1.0, 1.0 - 0.62 * lift))
            _bake(OB[name], "Train", TRAIN_FRAMES, gate_train)
        else:
            _bake(OB[name], "Train", TRAIN_FRAMES, lambda t, n=name: HOME[n])
    for name in SCAFFOLDS:
        _bake(OB[name], "Train", TRAIN_FRAMES, lambda t, n=name: hidden(n))

    # ------------------------------------------------------------------
    # 4. LAUNCH BALLOON (96 frames / 4.0 s) — 4 Clamps hinge outward mechanically!
    # ------------------------------------------------------------------
    LAUNCH_FRAMES = 96
    for name in KEEP_PARTS:
        if name in CLAMPS:
            idx = CLAMPS.index(name)
            def clamp_launch(t: float, n=name, delay=0.06 * idx) -> Matrix:
                op = ramp(t, 0.35 + delay, 1.15 + delay) * (1.0 - ramp(t, 2.70, 3.55))
                # Local +X points radially inward, so Ry(-72 deg) swings jaw UP & OUTWARD cleanly!
                return HOME[n] @ Ry(radians(-72.0) * op)
            _bake(OB[name], "LaunchBalloon", LAUNCH_FRAMES, clamp_launch)
        else:
            _bake(OB[name], "LaunchBalloon", LAUNCH_FRAMES, lambda t, n=name: HOME[n])
    for name in SCAFFOLDS:
        _bake(OB[name], "LaunchBalloon", LAUNCH_FRAMES, lambda t, n=name: hidden(n))

    # ------------------------------------------------------------------
    # 5. DIE (132 frames / 5.5 s) — Progressive Catastrophic Structural Collapse!
    # ------------------------------------------------------------------
    DIE_FRAMES = 132
    SINK0, SINK1 = 3.85, 5.45
    SINK_D = 8.8

    def sink_dz(t: float) -> float:
        return -SINK_D * smoother(lin(t, SINK0, SINK1))

    def ballistic_fall(
        name: str,
        t0: float,
        vel_xy: V,
        vz0: float,
        ground_z: float,
        spin_euler: tuple[float, float, float],
    ):
        """Real parabolic gravity ballistic launch + ground impact bounce settle + final ruin subsidence!"""
        p0 = HOME[name].translation.copy()
        g = 9.81
        # Solve exact impact time t_hit where p0.z + vz0*dt - 0.5*g*dt^2 = ground_z
        disc = vz0 * vz0 + 2.0 * g * max(0.05, p0.z - ground_z)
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
                # One crisp ground-impact bounce & slide settle
                dt2 = dt - t_hit
                bounce_dur = 0.28
                slide = min(dt2, 0.35) * 0.22
                b_z = 0.22 * sin(pi * min(1.0, dt2 / bounce_dur)) * (1.0 - min(1.0, dt2 / bounce_dur)) if dt2 < bounce_dur else 0.0
                pos_off = vel_xy * (t_hit + slide) + Z * ((ground_z - p0.z) + b_z)
                spin_k = 1.0 + 0.08 * min(1.0, dt2 / bounce_dur)
            rot = Rx(spin_euler[0] * spin_k) @ Ry(spin_euler[1] * spin_k) @ Rz(spin_euler[2] * spin_k)
            return Tm(pos_off + Z * dz_s) @ HOME[name] @ rot

        return fn

    def topple_fall(name: str, t0: float, dur: float, d_loc: V, d_rot: Matrix):
        """Gravity-accelerated structural topple (quadratic acceleration + ground impact shudder!)."""
        def fn(t: float) -> Matrix:
            dz_s = sink_dz(t)
            if t <= t0:
                return Tm(Z * dz_s) @ HOME[name]
            k = lin(t, t0, t0 + dur)
            fall = ease_out_bounce_settle(k, amp=0.04)
            return Tm(d_loc * fall + Z * dz_s) @ HOME[name] @ (Matrix.Identity(4).lerp(d_rot, fall))
        return fn

    # Scaffolds permanently hidden during Die
    for sname in SCAFFOLDS:
        _bake(OB[sname], "Die", DIE_FRAMES, lambda t, n=sname: hidden(n))

    # Plinth cracks down slightly then subsides cleanly
    _bake(
        OB["plinth"],
        "Die",
        DIE_FRAMES,
        lambda t: Tm(Z * (sink_dz(t) - 0.08 * ramp(t, 0.25, 1.1))) @ HOME["plinth"],
    )

    # 1. Rooftop landing deck bucks upward violently from internal cupola detonation, then caves in!
    def pad_die(t: float) -> Matrix:
        dz_s = sink_dz(t)
        kick = 0.42 * sin(pi * lin(t, 0.02, 0.34)) if 0.02 < t < 0.34 else 0.0
        cave = ease_out_bounce_settle(lin(t, 0.14, 1.05), amp=0.04)
        rot = Rx(radians(24.0) * cave) @ Ry(radians(-16.0) * cave) @ Rz(radians(8.0) * cave)
        off = V((0.45 * cave, -0.35 * cave, kick - 2.35 * cave + dz_s))
        return Tm(off) @ HOME["balloon_pad"] @ rot

    _bake(OB["balloon_pad"], "Die", DIE_FRAMES, pad_die)

    # 2. All 4 Mooring Clamps blow outward off the deck with true ballistic gravity & bounce!
    clamp_dirs = [
        V((1.0, -1.0, 0.0)).normalized(),
        V((-1.0, -1.0, 0.0)).normalized(),
        V((-1.0, 1.0, 0.0)).normalized(),
        V((1.0, 1.0, 0.0)).normalized(),
    ]
    for idx, (cname, cdir) in enumerate(zip(CLAMPS, clamp_dirs)):
        _bake(
            OB[cname],
            "Die",
            DIE_FRAMES,
            ballistic_fall(
                cname,
                0.04 + 0.03 * idx,
                cdir * (2.6 + 0.35 * idx),
                3.4 + 0.4 * (idx % 2),
                0.22,
                (radians(260.0), radians(-190.0), radians(140.0 * (-1 if idx % 2 else 1))),
            ),
        )

    # 3. Glazed Cupola shears sideways & implodes deep into the breached ziggurat roof!
    _bake(
        OB["cupola_observatory"],
        "Die",
        DIE_FRAMES,
        topple_fall(
            "cupola_observatory",
            0.12,
            0.88,
            V((-0.45, -0.32, -2.35)),
            Rx(radians(-22.0)) @ Ry(radians(18.0)) @ Rz(radians(-10.0)),
        ),
    )

    # 4. Royal-Blue Ziggurat Roof buckles and caves deeply into the fortress core!
    _bake(
        OB["roof_ziggurat"],
        "Die",
        DIE_FRAMES,
        topple_fall(
            "roof_ziggurat",
            0.22,
            0.98,
            V((0.28, -0.22, -1.95)),
            Rx(radians(-15.0)) @ Ry(radians(-12.0)),
        ),
    )

    # 5. All 4 Tower Crown Caps blast off their corner towers along parabolic arcs!
    cap_dirs = {
        "tower_cap_FL": V((-1.0, -0.9, 0.0)).normalized(),
        "tower_cap_FR": V((1.0, -0.9, 0.0)).normalized(),
        "tower_cap_BL": V((-0.9, 1.0, 0.0)).normalized(),
        "tower_cap_BR": V((0.9, 1.0, 0.0)).normalized(),
    }
    for idx, cname in enumerate(TOWER_CAPS):
        _bake(
            OB[cname],
            "Die",
            DIE_FRAMES,
            ballistic_fall(
                cname,
                0.24 + 0.07 * idx,
                cap_dirs[cname] * (1.85 + 0.25 * (idx % 2)),
                2.5 + 0.35 * idx,
                0.32,
                (radians(150.0), radians(115.0 * (-1 if idx % 2 else 1)), radians(85.0)),
            ),
        )

    # 6. Heavy Armored Blast Shutter blows outward onto the courtyard apron!
    _bake(
        OB["portcullis"],
        "Die",
        DIE_FRAMES,
        topple_fall(
            "portcullis",
            0.16,
            0.74,
            V((0.12, -1.65, 0.14)),
            Rx(radians(-86.0)) @ Rz(radians(9.0)),
        ),
    )

    # 7. Sculpted Winged Sword shears off the cracked gable & slams face-down in front of the Keep!
    _bake(
        OB["emblem_winged_sword"],
        "Die",
        DIE_FRAMES,
        ballistic_fall(
            "emblem_winged_sword",
            0.28,
            V((0.25, -1.95, 0.0)),
            1.45,
            0.24,
            (radians(-88.0), radians(12.0), radians(-14.0)),
        ),
    )

    # 8. All 4 massive Corner Towers crack at their bases & topple outward (buried cleanly in rubble!)
    for idx, tname in enumerate(TOWERS):
        t0 = 0.36 + 0.11 * idx
        tilt_x = radians(-48.0 - 4.0 * (idx % 2))
        tilt_y = radians(46.0 + 5.0 * ((idx + 1) % 2))
        _bake(
            OB[tname],
            "Die",
            DIE_FRAMES,
            topple_fall(tname, t0, 0.98, V((0.0, 0.0, -0.78)), Rx(tilt_x) @ Ry(tilt_y)),
        )

    # 9. Bastion walls & gatehouse frame collapse deeply into a devastated jagged ruin!
    _bake(
        OB["bastion_walls"],
        "Die",
        DIE_FRAMES,
        topple_fall("bastion_walls", 0.40, 1.05, V((-0.18, 0.12, -2.10)), Rx(radians(-10.5)) @ Ry(radians(7.5))),
    )
    _bake(
        OB["gatehouse_frame"],
        "Die",
        DIE_FRAMES,
        topple_fall("gatehouse_frame", 0.32, 0.95, V((0.12, -0.58, -1.85)), Rx(radians(-22.0)) @ Ry(radians(-6.5))),
    )
    _bake(
        OB["supply_crates"],
        "Die",
        DIE_FRAMES,
        topple_fall("supply_crates", 0.32, 0.65, V((0.68, -0.18, 0.0)), Ry(radians(28.0)) @ Rz(radians(-12.0))),
    )

    # ------------------------------------------------------------------
    # 6. ZERO-ICOSPHERE CINEMA-GRADE DEATH FX (`keep_death_fx`, track `"Death"`)
    # ------------------------------------------------------------------
    rng = random.Random(42)
    fmats = _build_fx_materials()

    # Build reusable high-craft sculpted meshes (ZERO icospheres, ZERO primitive cones/cubes!)
    me_smoke = [_make_cumulus_cluster_mesh(f"fx_smoke_cluster_{i}", 100 + i * 7, fmats["smoke"], n_lobes=8) for i in range(4)]
    me_dust = [_make_cumulus_cluster_mesh(f"fx_dust_cluster_{i}", 200 + i * 11, fmats["dust"], n_lobes=7) for i in range(3)]
    me_flame = [_make_flame_plume_mesh(f"fx_flame_plume_{i}", 300 + i * 13, fmats["fire"]) for i in range(3)]
    # Use sculpted jagged multi-tongue flame plume for breach flash (NEVER a round white ball!)
    me_flash = _make_flame_plume_mesh("fx_flash_core", 404, fmats["flash"])
    me_stones = [_make_fractured_stone_mesh(f"fx_stone_chunk_{i}", 500 + i * 17, mats["Weathered_Travertine"]) for i in range(5)]
    me_girder = _make_twisted_girder_mesh("fx_twisted_girder", mats)
    me_roof_sh = _make_roof_plate_shard_mesh("fx_roof_shard", mats)
    me_glass = [_make_glass_shard_mesh(f"fx_glass_shard_{i}", 600 + i * 19, mats["Cupola_Tinted_Glass"]) for i in range(3)]
    me_mounds = [_make_rubble_mound_mesh(f"fx_rubble_mound_{i}", 700 + i * 23, mats) for i in range(3)]
    me_ember = _make_ember_mesh("fx_ember_fleck", fmats["ember"])
    me_scorch = _make_scorch_plane_mesh("fx_scorch_decal", fmats["scorch"])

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
        return 1.0 - smoother(lin(t, 4.05, 5.38))

    # A. Primary Cupola Detonation Burst & Secondary Sally-Port Jetting Flame Flash!
    spawn_fx(
        "Flash_Cupola",
        me_flash,
        lambda t: None
        if t < 0.02 or t > 0.56
        else (
            V((0.0, 0.0, 5.25)),
            Quaternion(Z, t * 5.0),
            V((3.2, 3.2, 2.2)) * sin(pi * (t - 0.02) / 0.54),
        ),
    )
    spawn_fx(
        "Flash_Gatehouse",
        me_flash,
        lambda t: None
        if t < 0.12 or t > 0.62
        else (
            V((0.0, -3.55, 1.15)),
            Quaternion(X, radians(-78.0)) @ Quaternion(Z, t * 4.0),
            V((2.1, 1.9, 1.65)) * sin(pi * (t - 0.12) / 0.50),
        ),
    )

    # B. Irregular Noise-Feathered Courtyard Blast Scorch Decal (clears cleanly underground without shrinking to a dot!)
    spawn_fx(
        "Scorch_Blast_Decal",
        me_scorch,
        lambda t: None
        if t < 0.10 or t > 4.85
        else (
            V((0.0, 0.0, 0.018 - 0.25 * ramp(t, 4.35, 4.85))),
            Quaternion(Z, 0.3),
            V((7.8 * ramp(t, 0.10, 1.35), 7.8 * ramp(t, 0.10, 1.35), 1.0)),
        ),
    )

    # C. Sculpted Craggy Collapsed Masonry Rubble Mounds emerging at collapsing wall bases
    mound_locs = [
        V((0.0, -4.45, 0.0)),
        V((3.85, -3.85, 0.0)),
        V((-3.85, -3.85, 0.0)),
        V((4.35, 0.0, 0.0)),
        V((-4.35, 0.0, 0.0)),
        V((0.0, 4.35, 0.0)),
    ]
    for idx, mloc in enumerate(mound_locs):
        m_yaw = rng.uniform(0.0, 2.0 * pi)
        m_sc = rng.uniform(1.15, 1.55)
        t_em = 0.28 + 0.08 * idx

        def mound_fn(t: float, p=mloc, yaw=m_yaw, sc=m_sc, te=t_em):
            if t < te:
                return None
            g = ramp(t, te, te + 0.65)
            return p + Z * sink_dz(t), Quaternion(Z, yaw), V((sc * g, sc * g, sc * 0.85 * g))

        spawn_fx(f"Rubble_Mound_{idx + 1:02d}", me_mounds[idx % len(me_mounds)], mound_fn)

    # D. 14 Rolling Ground Shockwave Dust Billows racing outward across courtyard tiles!
    for i in range(14):
        ang = (2.0 * pi * i) / 14.0 + rng.uniform(-0.14, 0.14)
        dv = V((cos(ang), sin(ang), 0.0))
        sz = rng.uniform(1.35, 2.10)
        t_st = rng.uniform(0.28, 0.56)
        dur = rng.uniform(2.3, 3.1)
        spin_s = rng.uniform(-1.2, 1.2)

        def dust_wave_fn(t: float, d=dv, s=sz, ts=t_st, du=dur, sp=spin_s):
            if t < ts or t > ts + du or t > 5.38:
                return None
            k = (t - ts) / du
            r_cur = 3.8 + 4.4 * (1.0 - (1.0 - k) ** 2.2)
            z_cur = 0.45 + 1.45 * (k ** 0.85)
            sc = s * (0.35 + 1.15 * sm(k * 2.2)) * (1.0 - ramp(k, 0.52, 1.0)) * fx_fade(t)
            return V((d.x * r_cur, d.y * r_cur, z_cur)), Quaternion(Z, sp * k + ang), V((sc * 1.25, sc * 1.25, sc * 0.78))

        spawn_fx(f"Dust_Wave_{i + 1:02d}", me_dust[i % len(me_dust)], dust_wave_fn)

    # E. Real Ballistic Fractured Debris (16 Stone Slabs, 8 Twisted Girders, 8 Blue Roof Shards, 10 Glass Shards!)
    def make_ballistic_debris_fn(p0: V, ang: float, spd: float, vz: float, t0: float, scale_v: V, spin_ax: V, spin_spd: float, ground_z: float):
        g = 9.81
        disc = vz * vz + 2.0 * g * max(0.05, p0.z - ground_z)
        t_hit = (vz + math.sqrt(disc)) / g

        def fn(t: float):
            if t < t0:
                return None
            dt = t - t0
            if dt <= t_hit:
                px = p0.x + cos(ang) * spd * dt
                py = p0.y + sin(ang) * spd * dt
                pz = p0.z + vz * dt - 0.5 * g * dt * dt
                rot = Quaternion(spin_ax, dt * spin_spd)
            else:
                dt2 = dt - t_hit
                bounce_t = 0.24
                slide = min(dt2, 0.30) * 0.25
                bz = 0.28 * sin(pi * min(1.0, dt2 / bounce_t)) * (1.0 - min(1.0, dt2 / bounce_t)) if dt2 < bounce_t else 0.0
                px = p0.x + cos(ang) * spd * (t_hit + slide)
                py = p0.y + sin(ang) * spd * (t_hit + slide)
                pz = ground_z + bz
                rot = Quaternion(spin_ax, (t_hit + min(dt2, bounce_t) * 0.2) * spin_spd)
            return V((px, py, pz + sink_dz(t))), rot, scale_v * fx_fade(t)

        return fn

    # 16 Fractured Limestone Ashlar Chunks
    for i in range(16):
        ang = (2.0 * pi * i) / 16.0 + rng.uniform(-0.22, 0.22)
        p0 = V((cos(ang) * rng.uniform(1.4, 3.6), sin(ang) * rng.uniform(1.4, 3.6), rng.uniform(2.8, 6.2)))
        sc = V((rng.uniform(0.65, 1.35), rng.uniform(0.65, 1.35), rng.uniform(0.65, 1.35)))
        fn = make_ballistic_debris_fn(
            p0, ang, rng.uniform(2.2, 5.2), rng.uniform(3.2, 7.6),
            rng.uniform(0.08, 0.42), sc,
            V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))).normalized(),
            rng.uniform(4.0, 9.0), 0.16,
        )
        spawn_fx(f"Rubble_Stone_{i + 1:02d}", me_stones[i % len(me_stones)], fn)

    # 8 Twisted Steel & Gold Structural Girders
    for i in range(8):
        ang = (2.0 * pi * i) / 8.0 + rng.uniform(-0.28, 0.28)
        p0 = V((cos(ang) * rng.uniform(1.0, 2.8), sin(ang) * rng.uniform(1.0, 2.8), rng.uniform(4.2, 6.6)))
        sc = V((rng.uniform(0.9, 1.45), rng.uniform(0.85, 1.2), rng.uniform(0.85, 1.2)))
        fn = make_ballistic_debris_fn(
            p0, ang, rng.uniform(2.4, 4.8), rng.uniform(4.2, 7.2),
            rng.uniform(0.06, 0.30), sc,
            V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))).normalized(),
            rng.uniform(3.5, 7.5), 0.14,
        )
        spawn_fx(f"Debris_Girder_{i + 1:02d}", me_girder, fn)

    # 8 Torn Royal-Blue Roof Armor Plates
    for i in range(8):
        ang = (2.0 * pi * i) / 8.0 + 0.35 + rng.uniform(-0.2, 0.2)
        p0 = V((cos(ang) * rng.uniform(1.8, 3.4), sin(ang) * rng.uniform(1.8, 3.4), rng.uniform(4.4, 5.6)))
        sc = V((rng.uniform(0.9, 1.35), rng.uniform(0.9, 1.35), 1.0))
        fn = make_ballistic_debris_fn(
            p0, ang, rng.uniform(2.6, 5.4), rng.uniform(4.6, 8.2),
            rng.uniform(0.10, 0.34), sc,
            V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))).normalized(),
            rng.uniform(5.0, 10.5), 0.08,
        )
        spawn_fx(f"Debris_RoofPlate_{i + 1:02d}", me_roof_sh, fn)

    # 10 Shattered Cupola Glass Shards exploding radially out of the window drum!
    for i in range(10):
        ang = (2.0 * pi * i) / 10.0 + rng.uniform(-0.15, 0.15)
        p0 = V((cos(ang) * 2.75, sin(ang) * 2.75, rng.uniform(5.6, 6.25)))
        sc = V((rng.uniform(0.95, 1.6), rng.uniform(0.95, 1.6), 1.0))
        fn = make_ballistic_debris_fn(
            p0, ang, rng.uniform(3.8, 6.8), rng.uniform(2.2, 5.4),
            rng.uniform(0.03, 0.16), sc,
            V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))).normalized(),
            rng.uniform(8.0, 15.0), 0.04,
        )
        spawn_fx(f"Debris_Glass_{i + 1:02d}", me_glass[i % len(me_glass)], fn)

    # F. 10 Sculpted Multi-Tongue Roaring Fire Plumes inside breached cupola & shattered gate!
    fire_sites = [
        (V((0.0, 0.0, 3.85)), 1.45, 2.25, 0.06),
        (V((-0.95, -0.55, 3.65)), 1.15, 1.85, 0.12),
        (V((0.95, 0.50, 3.65)), 1.15, 1.85, 0.15),
        (V((0.40, -1.15, 3.55)), 1.05, 1.75, 0.18),
        (V((-0.55, 1.05, 3.55)), 1.05, 1.65, 0.22),
        (V((0.0, -3.55, 0.65)), 1.15, 1.85, 0.18),
        (V((-0.75, -3.25, 0.55)), 0.85, 1.45, 0.25),
        (V((0.75, -3.25, 0.55)), 0.85, 1.45, 0.28),
        (V((3.55, 0.10, 0.65)), 0.90, 1.45, 0.32),
        (V((-3.55, -0.20, 0.65)), 0.90, 1.45, 0.35),
    ]
    for idx, (fpos, fw, fh, fstart) in enumerate(fire_sites):
        freq = rng.uniform(9.0, 15.0)
        ph = rng.uniform(0.0, 6.28)

        def flame_fn(t: float, p=fpos, w=fw, h=fh, ts=fstart, fr=freq, phase=ph):
            if t < ts:
                return None
            b = ramp(t, ts, ts + 0.42) * fx_fade(t)
            if b <= 0.01:
                return None
            lick = 0.78 + 0.28 * sin(t * fr + phase)
            sway = 0.14 * sin(t * fr * 0.45 + phase)
            return p + Z * sink_dz(t), Quaternion(Z, t * 1.4 + phase) @ Quaternion(Y, sway), V((w * b, w * b, h * b * lick))

        spawn_fx(f"Fire_Plume_{idx + 1:02d}", me_flame[idx % len(me_flame)], flame_fn)

    # G. 20 Towering Multi-Lobe Volumetric-Look Turbulent Smoke Billows rising & dissipating cleanly!
    # Timed so clouds expand naturally and clear smoothly before final subsidence (no shrinking tiny black dots!)
    for i in range(20):
        t_emit = 0.14 + 0.13 * i
        life = rng.uniform(2.1, 2.75)
        src = V((rng.uniform(-2.1, 2.1), rng.uniform(-2.4, 1.8), rng.uniform(2.6, 4.9)))
        drift = V((rng.uniform(0.6, 2.2), rng.uniform(0.3, 1.5), rng.uniform(5.2, 7.8)))
        sz = rng.uniform(1.55, 2.55)
        spin_r = rng.uniform(-1.1, 1.1)

        def smoke_billow_fn(t: float, te=t_emit, lf=life, s0=src, dr=drift, s=sz, sp=spin_r):
            if t < te or t > te + lf or t > 4.82:
                return None
            k = (t - te) / lf
            grow = 0.35 + 1.15 * sm(k * 1.55)
            dissolve = 1.0 - smoother(lin(k, 0.72, 1.0))
            end_clear = 1.0 - smoother(lin(t, 4.15, 4.80))
            sc = s * grow * dissolve * end_clear
            if sc < 0.18:
                return None
            return s0 + dr * (k ** 0.90) + Z * sink_dz(t) * 0.15, Quaternion(Z, sp * k + te), V((sc * 1.15, sc * 1.15, sc * 0.96))

        spawn_fx(f"Smoke_Billow_{i + 1:02d}", me_smoke[i % len(me_smoke)], smoke_billow_fn)

    # H. 24 Swirling Incandescent Ember Sparks rising in helical thermal updrafts!
    for i in range(24):
        t_em = 0.08 + rng.uniform(0.0, 2.2)
        life = rng.uniform(1.4, 2.4)
        ang0 = rng.uniform(0.0, 2.0 * pi)
        rad0 = rng.uniform(0.5, 2.8)
        z0 = rng.uniform(1.2, 4.8)
        rise_h = rng.uniform(4.5, 8.5)
        sc_e = rng.uniform(0.8, 1.6)

        def ember_fn(t: float, te=t_em, lf=life, a0=ang0, r0=rad0, zb=z0, rh=rise_h, s=sc_e):
            if t < te or t > te + lf or t > 5.30:
                return None
            k = (t - te) / lf
            a = a0 + k * 5.2
            r = r0 + 1.4 * k
            p = V((cos(a) * r + 0.8 * k, sin(a) * r + 0.4 * k, zb + rh * k))
            fade = sin(pi * k) * fx_fade(t)
            return p, Quaternion(V((1, 1, 0)).normalized(), k * 12.0), s * fade

        spawn_fx(f"Ember_{i + 1:02d}", me_ember, ember_fn)

    # ------------------------------------------------------------------
    # Reset scene cleanly to Rest Frame 0 on Idle (FX collection excluded by default)
    # ------------------------------------------------------------------
    lc = bpy.context.view_layer.layer_collection.children
    if FX_COLL in lc:
        lc[FX_COLL].exclude = True
    scene.frame_start = 0
    scene.frame_end = IDLE_FRAMES
    for ob in keep_col.all_objects:
        if ob.animation_data:
            for track in ob.animation_data.nla_tracks:
                track.mute = track.name != "Idle"
    scene.frame_set(0)
    bpy.context.view_layer.update()

    summary = {
        "keep_animated_objects": len(OB),
        "clips": ["Idle", "Build", "Train", "LaunchBalloon", "Die"],
        "death_fx_objects": len(fx_col.objects),
        "icospheres_used": 0,
    }
    print("PHOTOREALISTIC_KEEP_ANIMATED:", summary)
    return summary


def preview_clip(clip_name: str, frame: int = 0) -> None:
    """Helper to activate any clip (`Idle`, `Build`, `Train`, `LaunchBalloon`, `Die`) in live Blender."""
    scene = bpy.context.scene
    lc = bpy.context.view_layer.layer_collection.children
    show_fx = (clip_name == "Die")
    if FX_COLL in lc:
        lc[FX_COLL].exclude = not show_fx

    keep_col = bpy.data.collections.get("keep")
    if keep_col:
        for ob in keep_col.all_objects:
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

    ends = {"Idle": 96, "Build": 240, "Train": 120, "LaunchBalloon": 96, "Die": 132}
    scene.frame_start = 0
    scene.frame_end = ends.get(clip_name, 132)
    scene.frame_set(frame)
    bpy.context.view_layer.update()
