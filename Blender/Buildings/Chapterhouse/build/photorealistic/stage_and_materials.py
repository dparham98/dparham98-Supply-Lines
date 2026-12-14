"""Photorealistic Academy (Chapterhouse) — Golden-Hour Stage, Lighting, Camera, and Arthurian PBR Shaders."""

from __future__ import annotations

import math
import bpy
from mathutils import Matrix, Vector


def clear_scene() -> None:
    if bpy.context.active_object and bpy.context.active_object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat)
    for light in list(bpy.data.lights):
        bpy.data.lights.remove(light)
    for cam in list(bpy.data.cameras):
        bpy.data.cameras.remove(cam)


def ensure_collection(name: str, parent: bpy.types.Collection | None = None) -> bpy.types.Collection:
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        if parent is None:
            bpy.context.scene.collection.children.link(col)
        else:
            parent.children.link(col)
    return col


def configure_render_and_world() -> None:
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100

    try:
        scene.render.engine = "CYCLES"
    except TypeError:
        pass

    if scene.render.engine == "CYCLES":
        scene.cycles.device = "GPU"
        scene.cycles.samples = 128
        scene.cycles.preview_samples = 32
        scene.cycles.use_denoising = True
        scene.cycles.use_preview_denoising = True
        try:
            scene.cycles.denoiser = "OPTIX"
            scene.cycles.preview_denoiser = "OPTIX"
        except TypeError:
            pass
        scene.cycles.max_bounces = 8
        scene.cycles.diffuse_bounces = 4
        scene.cycles.glossy_bounces = 4
        scene.cycles.transmission_bounces = 6
        scene.cycles.transparent_max_bounces = 8
        scene.cycles.caustics_reflective = False
        scene.cycles.caustics_refractive = False
        scene.cycles.sample_clamp_indirect = 8.0

    try:
        scene.view_settings.view_transform = "AgX"
    except TypeError:
        pass
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        try:
            scene.view_settings.look = "None"
        except TypeError:
            pass
    scene.view_settings.exposure = -1.55
    scene.view_settings.gamma = 1.0

    # Subtle optical lens bloom for warm amber light flutes & luminous ACADEMY letters
    scene.use_nodes = True
    nt = scene.node_tree
    nt.nodes.clear()
    rl = nt.nodes.new("CompositorNodeRLayers")
    glare = nt.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "HIGH"
    glare.threshold = 2.0
    glare.size = 7
    glare.mix = -0.28
    comp = nt.nodes.new("CompositorNodeComposite")
    nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
    nt.links.new(glare.outputs["Image"], comp.inputs["Image"])

    # Warm Golden-Hour Nishita Sky (sun from front-left -X,-Y casting crisp raking relief across dragon & wings!)
    world = scene.world
    if world is None:
        world = bpy.data.worlds.new("AcademyWorld")
        scene.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()

    out = wnt.nodes.new("ShaderNodeOutputWorld")
    bg = wnt.nodes.new("ShaderNodeBackground")
    sky = wnt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "NISHITA"
    sky.sun_disc = True
    sky.sun_size = math.radians(1.4)
    sky.sun_intensity = 0.80
    sky.sun_elevation = math.radians(17.5)
    sky.sun_rotation = math.radians(230.0)  # Front-left golden hour matching concept art!
    sky.altitude = 650.0
    sky.air_density = 1.25
    sky.dust_density = 1.70
    sky.ozone_density = 1.60

    bg.inputs["Strength"].default_value = 0.28
    wnt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    wnt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def _get_bsdf(mat: bpy.types.Material) -> bpy.types.ShaderNode:
    return next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def _new_mat(name: str) -> tuple[bpy.types.Material, bpy.types.NodeTree, bpy.types.ShaderNode]:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = _get_bsdf(mat)
    return mat, nt, bsdf


def build_material_library() -> dict[str, bpy.types.Material]:
    """Create rich Arthurian Art Deco procedural PBR shaders (team_color = royal cobalt enamel)."""
    mats: dict[str, bpy.types.Material] = {}

    # 1. Weathered_Travertine — Warm aged ivory-cream ashlar limestone
    mat, nt, bsdf = _new_mat("Weathered_Travertine")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    mp_blk = nt.nodes.new("ShaderNodeMapping")
    mp_blk.inputs["Scale"].default_value = (1.6, 1.6, 3.2)
    nt.links.new(geom.outputs["Position"], mp_blk.inputs["Vector"])
    vor_blk = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_blk.feature = "F1"
    vor_blk.inputs["Scale"].default_value = 1.35
    vor_blk.inputs["Randomness"].default_value = 0.16
    nt.links.new(mp_blk.outputs["Vector"], vor_blk.inputs["Vector"])

    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 1.2
    n_macro.inputs["Detail"].default_value = 7.0
    n_macro.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], n_macro.inputs["Vector"])

    mp_v = nt.nodes.new("ShaderNodeMapping")
    mp_v.inputs["Scale"].default_value = (2.0, 2.0, 11.0)
    nt.links.new(geom.outputs["Position"], mp_v.inputs["Vector"])
    n_vein = nt.nodes.new("ShaderNodeTexNoise")
    n_vein.inputs["Scale"].default_value = 3.0
    n_vein.inputs["Detail"].default_value = 10.0
    n_vein.inputs["Roughness"].default_value = 0.70
    n_vein.inputs["Distortion"].default_value = 0.50
    nt.links.new(mp_v.outputs["Vector"], n_vein.inputs["Vector"])

    n_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_fine.inputs["Scale"].default_value = 44.0
    n_fine.inputs["Detail"].default_value = 8.0
    nt.links.new(geom.outputs["Position"], n_fine.inputs["Vector"])

    mix1 = nt.nodes.new("ShaderNodeMix")
    mix1.data_type = "FLOAT"
    mix1.inputs["Factor"].default_value = 0.44
    nt.links.new(n_macro.outputs["Fac"], mix1.inputs["A"])
    nt.links.new(n_vein.outputs["Fac"], mix1.inputs["B"])

    mix2 = nt.nodes.new("ShaderNodeMix")
    mix2.data_type = "FLOAT"
    mix2.inputs["Factor"].default_value = 0.22
    nt.links.new(mix1.outputs["Result"], mix2.inputs["A"])
    nt.links.new(vor_blk.outputs["Distance"], mix2.inputs["B"])

    ramp_s = nt.nodes.new("ShaderNodeValToRGB")
    ramp_s.color_ramp.elements[0].position = 0.20
    ramp_s.color_ramp.elements[0].color = (0.33, 0.27, 0.21, 1.0)
    e_m = ramp_s.color_ramp.elements.new(0.55)
    e_m.color = (0.55, 0.48, 0.39, 1.0)
    ramp_s.color_ramp.elements[1].position = 0.85
    ramp_s.color_ramp.elements[1].color = (0.71, 0.64, 0.53, 1.0)
    nt.links.new(mix2.outputs["Result"], ramp_s.inputs["Fac"])

    map_z = nt.nodes.new("ShaderNodeMapRange")
    map_z.clamp = True
    map_z.inputs["From Min"].default_value = 0.0
    map_z.inputs["From Max"].default_value = 0.65
    map_z.inputs["To Min"].default_value = 0.42
    map_z.inputs["To Max"].default_value = 0.0
    nt.links.new(sep.outputs["Z"], map_z.inputs["Value"])
    mul_d = nt.nodes.new("ShaderNodeMath")
    mul_d.operation = "MULTIPLY"
    nt.links.new(map_z.outputs["Result"], mul_d.inputs[0])
    nt.links.new(n_macro.outputs["Fac"], mul_d.inputs[1])

    mix_d = nt.nodes.new("ShaderNodeMix")
    mix_d.data_type = "RGBA"
    mix_d.inputs["B"].default_value = (0.14, 0.12, 0.095, 1.0)
    nt.links.new(mul_d.outputs["Value"], mix_d.inputs["Factor"])
    nt.links.new(ramp_s.outputs["Color"], mix_d.inputs["A"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.24
    ramp_ao = nt.nodes.new("ShaderNodeValToRGB")
    ramp_ao.color_ramp.elements[0].position = 0.15
    ramp_ao.color_ramp.elements[0].color = (0.20, 0.17, 0.14, 1.0)
    ramp_ao.color_ramp.elements[1].position = 0.85
    ramp_ao.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ramp_ao.inputs["Fac"])

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.78
    nt.links.new(mix_d.outputs["Result"], mix_ao.inputs["A"])
    nt.links.new(ramp_ao.outputs["Color"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["To Min"].default_value = 0.54
    map_r.inputs["To Max"].default_value = 0.86
    nt.links.new(n_vein.outputs["Fac"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])

    bev = nt.nodes.new("ShaderNodeBevel")
    bev.samples = 4
    bev.inputs["Radius"].default_value = 0.006
    b1 = nt.nodes.new("ShaderNodeBump")
    b1.inputs["Strength"].default_value = 0.24
    b1.inputs["Distance"].default_value = 0.007
    nt.links.new(n_vein.outputs["Fac"], b1.inputs["Height"])
    nt.links.new(bev.outputs["Normal"], b1.inputs["Normal"])
    b2 = nt.nodes.new("ShaderNodeBump")
    b2.inputs["Strength"].default_value = 0.16
    b2.inputs["Distance"].default_value = 0.003
    nt.links.new(n_fine.outputs["Fac"], b2.inputs["Height"])
    nt.links.new(b1.outputs["Normal"], b2.inputs["Normal"])
    nt.links.new(b2.outputs["Normal"], bsdf.inputs["Normal"])

    mat.diffuse_color = (0.64, 0.58, 0.48, 1.0)
    mats["Weathered_Travertine"] = mat

    # 2. Travertine_Plinth — Slightly darker mortar/base limestone
    mat_d = mat.copy()
    mat_d.name = "Travertine_Plinth"
    for n in mat_d.node_tree.nodes:
        if n.type == "VALTORGB" and len(n.color_ramp.elements) == 3:
            n.color_ramp.elements[0].color = (0.24, 0.20, 0.16, 1.0)
            n.color_ramp.elements[1].color = (0.40, 0.35, 0.28, 1.0)
            n.color_ramp.elements[2].color = (0.54, 0.48, 0.40, 1.0)
    mat_d.diffuse_color = (0.46, 0.40, 0.33, 1.0)
    mats["Travertine_Plinth"] = mat_d

    # 3. Brushed_Sovereign_Gold — Burnished architectural brass/gold (dragon, trim, markings!)
    mat, nt, bsdf = _new_mat("Brushed_Sovereign_Gold")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    mp_b = nt.nodes.new("ShaderNodeMapping")
    mp_b.inputs["Scale"].default_value = (22.0, 22.0, 4.0)
    nt.links.new(geom.outputs["Position"], mp_b.inputs["Vector"])
    n_br = nt.nodes.new("ShaderNodeTexNoise")
    n_br.inputs["Scale"].default_value = 7.0
    n_br.inputs["Detail"].default_value = 10.0
    nt.links.new(mp_b.outputs["Vector"], n_br.inputs["Vector"])

    n_tn = nt.nodes.new("ShaderNodeTexNoise")
    n_tn.inputs["Scale"].default_value = 2.4
    n_tn.inputs["Detail"].default_value = 6.0
    nt.links.new(geom.outputs["Position"], n_tn.inputs["Vector"])

    ramp_g = nt.nodes.new("ShaderNodeValToRGB")
    ramp_g.color_ramp.elements[0].position = 0.25
    ramp_g.color_ramp.elements[0].color = (0.56, 0.34, 0.085, 1.0)
    ramp_g.color_ramp.elements[1].position = 0.78
    ramp_g.color_ramp.elements[1].color = (0.88, 0.62, 0.18, 1.0)
    nt.links.new(n_tn.outputs["Fac"], ramp_g.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.12
    ramp_ao = nt.nodes.new("ShaderNodeValToRGB")
    ramp_ao.color_ramp.elements[0].position = 0.16
    ramp_ao.color_ramp.elements[0].color = (0.15, 0.08, 0.02, 1.0)
    ramp_ao.color_ramp.elements[1].position = 0.84
    ramp_ao.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ramp_ao.inputs["Fac"])

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.82
    nt.links.new(ramp_g.outputs["Color"], mix_ao.inputs["A"])
    nt.links.new(ramp_ao.outputs["Color"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.94
    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["To Min"].default_value = 0.18
    map_r.inputs["To Max"].default_value = 0.35
    nt.links.new(n_br.outputs["Fac"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])

    bev = nt.nodes.new("ShaderNodeBevel")
    bev.samples = 4
    bev.inputs["Radius"].default_value = 0.0035
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.05
    bump.inputs["Distance"].default_value = 0.002
    nt.links.new(n_br.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bev.outputs["Normal"], bump.inputs["Normal"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    mat.diffuse_color = (0.80, 0.55, 0.15, 1.0)
    mats["Brushed_Sovereign_Gold"] = mat

    # 4. team_color — Deep regal sapphire-cobalt enamel (exact contract name for team_paint.gd!)
    mat, nt, bsdf = _new_mat("team_color")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    n_en = nt.nodes.new("ShaderNodeTexNoise")
    n_en.inputs["Scale"].default_value = 3.2
    n_en.inputs["Detail"].default_value = 8.0
    n_en.inputs["Distortion"].default_value = 0.40
    nt.links.new(geom.outputs["Position"], n_en.inputs["Vector"])

    ramp_b = nt.nodes.new("ShaderNodeValToRGB")
    ramp_b.color_ramp.elements[0].position = 0.22
    ramp_b.color_ramp.elements[0].color = (0.009, 0.024, 0.105, 1.0)
    e_m = ramp_b.color_ramp.elements.new(0.55)
    e_m.color = (0.020, 0.058, 0.23, 1.0)
    ramp_b.color_ramp.elements[1].position = 0.85
    ramp_b.color_ramp.elements[1].color = (0.045, 0.108, 0.36, 1.0)
    nt.links.new(n_en.outputs["Fac"], ramp_b.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.18
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.70
    nt.links.new(ramp_b.outputs["Color"], mix_ao.inputs["A"])
    nt.links.new(ao.outputs["AO"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.38
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.52
        bsdf.inputs["Coat Roughness"].default_value = 0.18
    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["To Min"].default_value = 0.24
    map_r.inputs["To Max"].default_value = 0.46
    nt.links.new(n_en.outputs["Fac"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])

    bev = nt.nodes.new("ShaderNodeBevel")
    bev.samples = 4
    bev.inputs["Radius"].default_value = 0.004
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.07
    bump.inputs["Distance"].default_value = 0.002
    nt.links.new(n_en.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bev.outputs["Normal"], bump.inputs["Normal"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    mat.diffuse_color = (0.024, 0.068, 0.26, 1.0)
    mats["team_color"] = mat

    # 5. Anodized_Obsidian_Steel — Dark slate fascia, marquee, gallery frames
    mat, nt, bsdf = _new_mat("Anodized_Obsidian_Steel")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    n_st = nt.nodes.new("ShaderNodeTexNoise")
    n_st.inputs["Scale"].default_value = 5.0
    n_st.inputs["Detail"].default_value = 8.0
    nt.links.new(geom.outputs["Position"], n_st.inputs["Vector"])
    r_st = nt.nodes.new("ShaderNodeValToRGB")
    r_st.color_ramp.elements[0].color = (0.025, 0.028, 0.035, 1.0)
    r_st.color_ramp.elements[1].color = (0.070, 0.075, 0.086, 1.0)
    nt.links.new(n_st.outputs["Fac"], r_st.inputs["Fac"])
    nt.links.new(r_st.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.76
    bsdf.inputs["Roughness"].default_value = 0.36
    bev = nt.nodes.new("ShaderNodeBevel")
    bev.samples = 4
    bev.inputs["Radius"].default_value = 0.004
    nt.links.new(bev.outputs["Normal"], bsdf.inputs["Normal"])
    mat.diffuse_color = (0.045, 0.05, 0.06, 1.0)
    mats["Anodized_Obsidian_Steel"] = mat

    # 6. Dark_Bronze_Recess — Mullions, interior desks, shadow reveals
    mat, nt, bsdf = _new_mat("Dark_Bronze_Recess")
    bsdf.inputs["Base Color"].default_value = (0.055, 0.042, 0.030, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.84
    bsdf.inputs["Roughness"].default_value = 0.36
    bev = nt.nodes.new("ShaderNodeBevel")
    bev.samples = 4
    bev.inputs["Radius"].default_value = 0.003
    nt.links.new(bev.outputs["Normal"], bsdf.inputs["Normal"])
    mat.diffuse_color = (0.06, 0.045, 0.032, 1.0)
    mats["Dark_Bronze_Recess"] = mat

    # 7. Amber_Light_Flute, Amber_Interior_Glow & Luminous_Gold_Letters
    mat, nt, bsdf = _new_mat("Amber_Light_Flute")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.50
    r_em = nt.nodes.new("ShaderNodeValToRGB")
    r_em.color_ramp.elements[0].position = 0.0
    r_em.color_ramp.elements[0].color = (1.0, 0.65, 0.14, 1.0)
    e_m = r_em.color_ramp.elements.new(0.45)
    e_m.color = (1.0, 0.38, 0.03, 1.0)
    r_em.color_ramp.elements[1].position = 1.0
    r_em.color_ramp.elements[1].color = (0.80, 0.18, 0.008, 1.0)
    nt.links.new(lw.outputs["Facing"], r_em.inputs["Fac"])
    nt.links.new(r_em.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(r_em.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 24.0
    bsdf.inputs["Roughness"].default_value = 0.15
    mat.diffuse_color = (1.0, 0.58, 0.12, 1.0)
    mats["Amber_Light_Flute"] = mat

    mat_i = mat.copy()
    mat_i.name = "Amber_Interior_Glow"
    _get_bsdf(mat_i).inputs["Emission Strength"].default_value = 26.0
    mats["Amber_Interior_Glow"] = mat_i

    mat_let, nt_l, bsdf_l = _new_mat("Luminous_Gold_Letters")
    bsdf_l.inputs["Base Color"].default_value = (1.0, 0.80, 0.34, 1.0)
    bsdf_l.inputs["Metallic"].default_value = 0.50
    bsdf_l.inputs["Roughness"].default_value = 0.22
    bsdf_l.inputs["Emission Color"].default_value = (1.0, 0.74, 0.26, 1.0)
    bsdf_l.inputs["Emission Strength"].default_value = 9.5
    mat_let.diffuse_color = (1.0, 0.78, 0.30, 1.0)
    mats["Luminous_Gold_Letters"] = mat_let

    # 8. Gallery_Tinted_Glass — Clear smoked architectural glass showing warm Command Gallery interior!
    mat = bpy.data.materials.new("Gallery_Tinted_Glass")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.inputs["Color"].default_value = (0.50, 0.45, 0.38, 1.0)
    gloss = nt.nodes.new("ShaderNodeBsdfGlossy")
    gloss.inputs["Color"].default_value = (0.82, 0.88, 0.96, 1.0)
    gloss.inputs["Roughness"].default_value = 0.04
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.28
    mp_f = nt.nodes.new("ShaderNodeMapRange")
    mp_f.clamp = True
    mp_f.inputs["To Min"].default_value = 0.14
    mp_f.inputs["To Max"].default_value = 0.68
    nt.links.new(lw.outputs["Facing"], mp_f.inputs["Value"])
    nt.links.new(mp_f.outputs["Result"], mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(gloss.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    mat.diffuse_color = (0.16, 0.20, 0.25, 0.45)
    mats["Gallery_Tinted_Glass"] = mat

    # 9. Interior_Dark & Courtyard_Stone_Tiles (paved academy parade tiles catching amber reflections!)
    mat, nt, bsdf = _new_mat("Interior_Dark")
    bsdf.inputs["Base Color"].default_value = (0.022, 0.020, 0.018, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.85
    mat.diffuse_color = (0.025, 0.024, 0.022, 1.0)
    mats["Interior_Dark"] = mat

    mat, nt, bsdf = _new_mat("Courtyard_Stone_Tiles")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = 1.9
    brick.inputs["Mortar Size"].default_value = 0.020
    brick.inputs["Mortar Smooth"].default_value = 0.15
    brick.inputs["Brick Width"].default_value = 0.85
    brick.inputs["Row Height"].default_value = 0.85
    brick.inputs["Color1"].default_value = (0.115, 0.106, 0.095, 1.0)
    brick.inputs["Color2"].default_value = (0.185, 0.170, 0.150, 1.0)
    brick.inputs["Mortar"].default_value = (0.032, 0.028, 0.025, 1.0)
    nt.links.new(geom.outputs["Position"], brick.inputs["Vector"])

    n_g = nt.nodes.new("ShaderNodeTexNoise")
    n_g.inputs["Scale"].default_value = 1.5
    n_g.inputs["Detail"].default_value = 9.0
    nt.links.new(geom.outputs["Position"], n_g.inputs["Vector"])

    mix_g = nt.nodes.new("ShaderNodeMix")
    mix_g.data_type = "RGBA"
    mix_g.blend_type = "OVERLAY"
    mix_g.inputs["Factor"].default_value = 0.38
    nt.links.new(brick.outputs["Color"], mix_g.inputs["A"])
    nt.links.new(n_g.outputs["Color"], mix_g.inputs["B"])
    nt.links.new(mix_g.outputs["Result"], bsdf.inputs["Base Color"])

    map_gr = nt.nodes.new("ShaderNodeMapRange")
    map_gr.clamp = True
    map_gr.inputs["From Min"].default_value = 0.25
    map_gr.inputs["From Max"].default_value = 0.78
    map_gr.inputs["To Min"].default_value = 0.14
    map_gr.inputs["To Max"].default_value = 0.46
    nt.links.new(n_g.outputs["Fac"], map_gr.inputs["Value"])
    nt.links.new(map_gr.outputs["Result"], bsdf.inputs["Roughness"])
    bsdf.inputs["Specular IOR Level"].default_value = 0.65

    bt = nt.nodes.new("ShaderNodeBump")
    bt.inputs["Strength"].default_value = 0.30
    bt.inputs["Distance"].default_value = 0.012
    nt.links.new(brick.outputs["Fac"], bt.inputs["Height"])
    nt.links.new(bt.outputs["Normal"], bsdf.inputs["Normal"])

    mat.diffuse_color = (0.16, 0.15, 0.135, 1.0)
    mats["Courtyard_Stone_Tiles"] = mat

    return mats


def build_stage_and_cameras(mats: dict[str, bpy.types.Material]) -> None:
    """Create stone courtyard stage, distant perimeter railing, and Hero Camera matching concept art!"""
    stage_col = ensure_collection("Environment_Stage")

    bpy.ops.mesh.primitive_plane_add(size=60.0, location=(0.0, 0.0, 0.0))
    ground = bpy.context.active_object
    ground.name = "Academy_Plaza_Apron"
    for col in list(ground.users_collection):
        col.objects.unlink(ground)
    stage_col.objects.link(ground)
    ground.data.materials.append(mats["Courtyard_Stone_Tiles"])

    # Hero Camera matching concept art elevated front-slight-left angle showcasing court, wings, gallery & dragon roof!
    cam_data = bpy.data.cameras.new("Hero_Camera")
    cam_data.lens = 40.0
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.1
    cam_data.clip_end = 500.0
    cam_obj = bpy.data.objects.new("Hero_Camera", cam_data)
    stage_col.objects.link(cam_obj)

    cam_pos = Vector((-2.6, -11.8, 5.15))
    target = Vector((0.0, -0.08, 1.55))
    direction = target - cam_pos
    cam_obj.location = cam_pos
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam_obj

    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            space = area.spaces.active
            space.clip_end = 500.0
            rv3d = space.region_3d
            if rv3d:
                rv3d.view_location = target
                rv3d.view_distance = 12.2
                rv3d.view_rotation = direction.to_track_quat("-Z", "Y")
