"""Photorealistic Temple of Science — Overcast Sunset Stage, Wet Concrete Apron, and Industrial PBR Shaders."""

from __future__ import annotations

import math
import bpy
from mathutils import Vector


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
    """Configure Cycles GPU (OptiX), AgX color management, and moody overcast-sunset sky."""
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
        scene.cycles.transmission_bounces = 8
        scene.cycles.transparent_max_bounces = 10
        scene.cycles.caustics_reflective = False
        scene.cycles.caustics_refractive = False
        scene.cycles.sample_clamp_indirect = 10.0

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
    scene.view_settings.exposure = -1.15
    scene.view_settings.gamma = 1.0

    # Subtle optical fog glow bloom so cyan plasma orb & red status LEDs glow atmospherically
    scene.use_nodes = True
    nt = scene.node_tree
    nt.nodes.clear()
    rl = nt.nodes.new("CompositorNodeRLayers")
    glare = nt.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "HIGH"
    glare.threshold = 1.65
    glare.size = 7
    glare.mix = -0.22
    comp = nt.nodes.new("CompositorNodeComposite")
    nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
    nt.links.new(glare.outputs["Image"], comp.inputs["Image"])

    # Dramatic Overcast Storm-Cloud Sky with Warm Golden Sunset Break on Back-Right Horizon!
    world = scene.world
    if world is None:
        world = bpy.data.worlds.new("TempleWorld")
        scene.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()

    out = wnt.nodes.new("ShaderNodeOutputWorld")
    bg = wnt.nodes.new("ShaderNodeBackground")

    # Blend Nishita sunset base with dramatic overcast procedural storm clouds
    sky = wnt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "NISHITA"
    sky.sun_disc = True
    sky.sun_size = math.radians(3.5)  # Softened through haze/clouds
    sky.sun_intensity = 0.35
    sky.sun_elevation = math.radians(11.0)
    # Warm golden break from back-right (+X, +Y) raking warm rim highlights across dome & wet puddles!
    sky.sun_rotation = math.radians(52.0)
    sky.altitude = 500.0
    sky.air_density = 1.5
    sky.dust_density = 2.4
    sky.ozone_density = 1.8

    tc = wnt.nodes.new("ShaderNodeTexCoord")
    sep = wnt.nodes.new("ShaderNodeSeparateXYZ")
    wnt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # Procedural layered storm clouds overhead
    mp_c = wnt.nodes.new("ShaderNodeMapping")
    mp_c.inputs["Scale"].default_value = (1.6, 1.6, 4.5)
    wnt.links.new(tc.outputs["Generated"], mp_c.inputs["Vector"])
    n_cloud = wnt.nodes.new("ShaderNodeTexNoise")
    n_cloud.inputs["Scale"].default_value = 3.2
    n_cloud.inputs["Detail"].default_value = 9.0
    n_cloud.inputs["Roughness"].default_value = 0.65
    n_cloud.inputs["Distortion"].default_value = 0.45
    wnt.links.new(mp_c.outputs["Vector"], n_cloud.inputs["Vector"])

    r_cloud = wnt.nodes.new("ShaderNodeValToRGB")
    r_cloud.color_ramp.elements[0].position = 0.25
    r_cloud.color_ramp.elements[0].color = (0.09, 0.11, 0.145, 1.0)
    e_m = r_cloud.color_ramp.elements.new(0.58)
    e_m.color = (0.24, 0.27, 0.32, 1.0)
    r_cloud.color_ramp.elements[1].position = 0.85
    r_cloud.color_ramp.elements[1].color = (0.58, 0.56, 0.54, 1.0)
    wnt.links.new(n_cloud.outputs["Fac"], r_cloud.inputs["Fac"])

    mix_sky = wnt.nodes.new("ShaderNodeMix")
    mix_sky.data_type = "RGBA"
    mix_sky.inputs["Factor"].default_value = 0.68
    wnt.links.new(sky.outputs["Color"], mix_sky.inputs["A"])
    wnt.links.new(r_cloud.outputs["Color"], mix_sky.inputs["B"])

    bg.inputs["Strength"].default_value = 1.35
    wnt.links.new(mix_sky.outputs["Result"], bg.inputs["Color"])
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
    """Create rich multi-scale industrial weathered PBR shaders for the Temple of Science."""
    mats: dict[str, bpy.types.Material] = {}

    # ------------------------------------------------------------------
    # 1. Weathered_Concrete — Poured brutalist rain-streaked armored concrete
    # ------------------------------------------------------------------
    mat, nt, bsdf = _new_mat("Weathered_Concrete")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    # Vertical rain streak stains (stretched vertically along Z!)
    mp_str = nt.nodes.new("ShaderNodeMapping")
    mp_str.inputs["Scale"].default_value = (4.5, 4.5, 0.65)
    nt.links.new(geom.outputs["Position"], mp_str.inputs["Vector"])
    n_streak = nt.nodes.new("ShaderNodeTexNoise")
    n_streak.inputs["Scale"].default_value = 2.4
    n_streak.inputs["Detail"].default_value = 9.0
    n_streak.inputs["Roughness"].default_value = 0.68
    nt.links.new(mp_str.outputs["Vector"], n_streak.inputs["Vector"])

    # Macro concrete blotching & aggregate grain
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 1.4
    n_macro.inputs["Detail"].default_value = 8.0
    n_macro.inputs["Roughness"].default_value = 0.72
    nt.links.new(geom.outputs["Position"], n_macro.inputs["Vector"])

    n_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_fine.inputs["Scale"].default_value = 46.0
    n_fine.inputs["Detail"].default_value = 8.0
    n_fine.inputs["Roughness"].default_value = 0.80
    nt.links.new(geom.outputs["Position"], n_fine.inputs["Vector"])

    mix_c = nt.nodes.new("ShaderNodeMix")
    mix_c.data_type = "FLOAT"
    mix_c.inputs["Factor"].default_value = 0.48
    nt.links.new(n_macro.outputs["Fac"], mix_c.inputs["A"])
    nt.links.new(n_streak.outputs["Fac"], mix_c.inputs["B"])

    ramp_con = nt.nodes.new("ShaderNodeValToRGB")
    ramp_con.color_ramp.elements[0].position = 0.22
    ramp_con.color_ramp.elements[0].color = (0.14, 0.135, 0.125, 1.0)
    e_mid = ramp_con.color_ramp.elements.new(0.55)
    e_mid.color = (0.28, 0.27, 0.25, 1.0)
    ramp_con.color_ramp.elements[1].position = 0.84
    ramp_con.color_ramp.elements[1].color = (0.43, 0.41, 0.37, 1.0)
    nt.links.new(mix_c.outputs["Result"], ramp_con.inputs["Fac"])

    # Ground moisture & rust runoff darkening near Z = 0..0.85m
    map_z = nt.nodes.new("ShaderNodeMapRange")
    map_z.clamp = True
    map_z.inputs["From Min"].default_value = 0.0
    map_z.inputs["From Max"].default_value = 0.85
    map_z.inputs["To Min"].default_value = 0.52
    map_z.inputs["To Max"].default_value = 0.0
    nt.links.new(sep.outputs["Z"], map_z.inputs["Value"])

    mul_d = nt.nodes.new("ShaderNodeMath")
    mul_d.operation = "MULTIPLY"
    nt.links.new(map_z.outputs["Result"], mul_d.inputs[0])
    nt.links.new(n_streak.outputs["Fac"], mul_d.inputs[1])

    mix_dirt = nt.nodes.new("ShaderNodeMix")
    mix_dirt.data_type = "RGBA"
    mix_dirt.inputs["B"].default_value = (0.075, 0.062, 0.048, 1.0)
    nt.links.new(mul_d.outputs["Value"], mix_dirt.inputs["Factor"])
    nt.links.new(ramp_con.outputs["Color"], mix_dirt.inputs["A"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.32
    ramp_ao = nt.nodes.new("ShaderNodeValToRGB")
    ramp_ao.color_ramp.elements[0].position = 0.15
    ramp_ao.color_ramp.elements[0].color = (0.16, 0.15, 0.13, 1.0)
    ramp_ao.color_ramp.elements[1].position = 0.85
    ramp_ao.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ramp_ao.inputs["Fac"])

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.82
    nt.links.new(mix_dirt.outputs["Result"], mix_ao.inputs["A"])
    nt.links.new(ramp_ao.outputs["Color"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    # Damp concrete roughness variation (0.48 .. 0.88)
    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["From Min"].default_value = 0.2
    map_r.inputs["From Max"].default_value = 0.8
    map_r.inputs["To Min"].default_value = 0.46
    map_r.inputs["To Max"].default_value = 0.88
    nt.links.new(n_streak.outputs["Fac"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = 0.0

    bevel = nt.nodes.new("ShaderNodeBevel")
    bevel.samples = 4
    bevel.inputs["Radius"].default_value = 0.008
    bump1 = nt.nodes.new("ShaderNodeBump")
    bump1.inputs["Strength"].default_value = 0.28
    bump1.inputs["Distance"].default_value = 0.008
    nt.links.new(n_macro.outputs["Fac"], bump1.inputs["Height"])
    nt.links.new(bevel.outputs["Normal"], bump1.inputs["Normal"])
    bump2 = nt.nodes.new("ShaderNodeBump")
    bump2.inputs["Strength"].default_value = 0.22
    bump2.inputs["Distance"].default_value = 0.003
    nt.links.new(n_fine.outputs["Fac"], bump2.inputs["Height"])
    nt.links.new(bump1.outputs["Normal"], bump2.inputs["Normal"])
    nt.links.new(bump2.outputs["Normal"], bsdf.inputs["Normal"])

    mat.diffuse_color = (0.34, 0.33, 0.30, 1.0)
    mats["Weathered_Concrete"] = mat

    # ------------------------------------------------------------------
    # 2. Riveted_Gunmetal — Heavy oil-stained dark industrial iron/steel
    # ------------------------------------------------------------------
    mat, nt, bsdf = _new_mat("Riveted_Gunmetal")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    n_gm = nt.nodes.new("ShaderNodeTexNoise")
    n_gm.inputs["Scale"].default_value = 4.5
    n_gm.inputs["Detail"].default_value = 9.0
    n_gm.inputs["Roughness"].default_value = 0.68
    nt.links.new(geom.outputs["Position"], n_gm.inputs["Vector"])

    ramp_gm = nt.nodes.new("ShaderNodeValToRGB")
    ramp_gm.color_ramp.elements[0].position = 0.24
    ramp_gm.color_ramp.elements[0].color = (0.042, 0.044, 0.046, 1.0)
    ramp_gm.color_ramp.elements[1].position = 0.80
    ramp_gm.color_ramp.elements[1].color = (0.125, 0.122, 0.115, 1.0)
    nt.links.new(n_gm.outputs["Fac"], ramp_gm.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.22
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.72
    nt.links.new(ramp_gm.outputs["Color"], mix_ao.inputs["A"])
    nt.links.new(ao.outputs["AO"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.82
    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["To Min"].default_value = 0.28
    map_r.inputs["To Max"].default_value = 0.56
    nt.links.new(n_gm.outputs["Fac"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])

    bev = nt.nodes.new("ShaderNodeBevel")
    bev.samples = 4
    bev.inputs["Radius"].default_value = 0.005
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.10
    bump.inputs["Distance"].default_value = 0.003
    nt.links.new(n_gm.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bev.outputs["Normal"], bump.inputs["Normal"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    mat.diffuse_color = (0.09, 0.09, 0.092, 1.0)
    mats["Riveted_Gunmetal"] = mat

    # ------------------------------------------------------------------
    # 3. Olive_Dome_Armor — Weathered military olive-slate steel dome plates!
    # ------------------------------------------------------------------
    mat, nt, bsdf = _new_mat("Olive_Dome_Armor")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    n_ol = nt.nodes.new("ShaderNodeTexNoise")
    n_ol.inputs["Scale"].default_value = 3.6
    n_ol.inputs["Detail"].default_value = 9.0
    n_ol.inputs["Roughness"].default_value = 0.68
    nt.links.new(geom.outputs["Position"], n_ol.inputs["Vector"])

    # Olive-slate military industrial steel matching the concept art dome gores!
    ramp_ol = nt.nodes.new("ShaderNodeValToRGB")
    ramp_ol.color_ramp.elements[0].position = 0.22
    ramp_ol.color_ramp.elements[0].color = (0.055, 0.068, 0.058, 1.0)
    e_m = ramp_ol.color_ramp.elements.new(0.55)
    e_m.color = (0.115, 0.132, 0.105, 1.0)
    ramp_ol.color_ramp.elements[1].position = 0.85
    ramp_ol.color_ramp.elements[1].color = (0.195, 0.205, 0.165, 1.0)
    nt.links.new(n_ol.outputs["Fac"], ramp_ol.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.20
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.72
    nt.links.new(ramp_ol.outputs["Color"], mix_ao.inputs["A"])
    nt.links.new(ao.outputs["AO"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.76
    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["To Min"].default_value = 0.24
    map_r.inputs["To Max"].default_value = 0.50
    nt.links.new(n_ol.outputs["Fac"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])

    bev = nt.nodes.new("ShaderNodeBevel")
    bev.samples = 4
    bev.inputs["Radius"].default_value = 0.004
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.09
    bump.inputs["Distance"].default_value = 0.003
    nt.links.new(n_ol.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bev.outputs["Normal"], bump.inputs["Normal"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    mat.diffuse_color = (0.12, 0.14, 0.11, 1.0)
    mats["Olive_Dome_Armor"] = mat

    # ------------------------------------------------------------------
    # 4. team_color — Distressed weathered oxblood/crimson Cyborg steel paint!
    #    (Exact material name `team_color` honored for Godot team_paint.gd!)
    # ------------------------------------------------------------------
    mat, nt, bsdf = _new_mat("team_color")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    n_red = nt.nodes.new("ShaderNodeTexNoise")
    n_red.inputs["Scale"].default_value = 3.8
    n_red.inputs["Detail"].default_value = 10.0
    n_red.inputs["Roughness"].default_value = 0.72
    nt.links.new(geom.outputs["Position"], n_red.inputs["Vector"])

    # Distressed scratched crimson armor paint — rich visible oxblood red even under overcast skylight!
    ramp_red = nt.nodes.new("ShaderNodeValToRGB")
    ramp_red.color_ramp.elements[0].position = 0.20
    ramp_red.color_ramp.elements[0].color = (0.14, 0.020, 0.015, 1.0)
    e_m = ramp_red.color_ramp.elements.new(0.54)
    e_m.color = (0.36, 0.048, 0.032, 1.0)
    ramp_red.color_ramp.elements[1].position = 0.85
    ramp_red.color_ramp.elements[1].color = (0.54, 0.088, 0.056, 1.0)
    nt.links.new(n_red.outputs["Fac"], ramp_red.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.18
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.74
    nt.links.new(ramp_red.outputs["Color"], mix_ao.inputs["A"])
    nt.links.new(ao.outputs["AO"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.42
    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["To Min"].default_value = 0.30
    map_r.inputs["To Max"].default_value = 0.62
    nt.links.new(n_red.outputs["Fac"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])

    bev = nt.nodes.new("ShaderNodeBevel")
    bev.samples = 4
    bev.inputs["Radius"].default_value = 0.004
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.11
    bump.inputs["Distance"].default_value = 0.003
    nt.links.new(n_red.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bev.outputs["Normal"], bump.inputs["Normal"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    mat.diffuse_color = (0.30, 0.04, 0.03, 1.0)
    mats["team_color"] = mat

    # ------------------------------------------------------------------
    # 5. Aged_Bronze_Conduit — Burnished tarnished copper/bronze pipes & armillary trim
    # ------------------------------------------------------------------
    mat, nt, bsdf = _new_mat("Aged_Bronze_Conduit")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    n_br = nt.nodes.new("ShaderNodeTexNoise")
    n_br.inputs["Scale"].default_value = 5.2
    n_br.inputs["Detail"].default_value = 9.0
    n_br.inputs["Roughness"].default_value = 0.68
    nt.links.new(geom.outputs["Position"], n_br.inputs["Vector"])

    ramp_br = nt.nodes.new("ShaderNodeValToRGB")
    ramp_br.color_ramp.elements[0].position = 0.25
    ramp_br.color_ramp.elements[0].color = (0.16, 0.095, 0.048, 1.0)
    ramp_br.color_ramp.elements[1].position = 0.78
    ramp_br.color_ramp.elements[1].color = (0.48, 0.30, 0.15, 1.0)
    nt.links.new(n_br.outputs["Fac"], ramp_br.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.16
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.78
    nt.links.new(ramp_br.outputs["Color"], mix_ao.inputs["A"])
    nt.links.new(ao.outputs["AO"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.90
    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["To Min"].default_value = 0.22
    map_r.inputs["To Max"].default_value = 0.46
    nt.links.new(n_br.outputs["Fac"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])

    bev = nt.nodes.new("ShaderNodeBevel")
    bev.samples = 4
    bev.inputs["Radius"].default_value = 0.004
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.07
    bump.inputs["Distance"].default_value = 0.002
    nt.links.new(n_br.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bev.outputs["Normal"], bump.inputs["Normal"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    mat.diffuse_color = (0.38, 0.24, 0.12, 1.0)
    mats["Aged_Bronze_Conduit"] = mat

    # ------------------------------------------------------------------
    # 6. Hazard_Stripes — Weathered diagonal industrial yellow-black warning stripes!
    # ------------------------------------------------------------------
    mat, nt, bsdf = _new_mat("Hazard_Stripes")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(45.0))
    mp.inputs["Scale"].default_value = (3.4, 3.4, 3.4)
    nt.links.new(geom.outputs["Position"], mp.inputs["Vector"])

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "X"
    wave.wave_profile = "SAW"
    wave.inputs["Scale"].default_value = 1.15
    nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])

    r_hz = nt.nodes.new("ShaderNodeValToRGB")
    r_hz.color_ramp.interpolation = "CONSTANT"
    r_hz.color_ramp.elements[0].position = 0.0
    r_hz.color_ramp.elements[0].color = (0.035, 0.035, 0.032, 1.0)
    r_hz.color_ramp.elements[1].position = 0.50
    r_hz.color_ramp.elements[1].color = (0.58, 0.40, 0.055, 1.0)
    nt.links.new(wave.outputs["Fac"], r_hz.inputs["Fac"])

    n_w = nt.nodes.new("ShaderNodeTexNoise")
    n_w.inputs["Scale"].default_value = 10.0
    n_w.inputs["Detail"].default_value = 8.0
    nt.links.new(geom.outputs["Position"], n_w.inputs["Vector"])

    mix_w = nt.nodes.new("ShaderNodeMix")
    mix_w.data_type = "RGBA"
    mix_w.blend_type = "MULTIPLY"
    mix_w.inputs["Factor"].default_value = 0.45
    nt.links.new(r_hz.outputs["Color"], mix_w.inputs["A"])
    nt.links.new(n_w.outputs["Color"], mix_w.inputs["B"])
    nt.links.new(mix_w.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.62
    mat.diffuse_color = (0.45, 0.34, 0.06, 1.0)
    mats["Hazard_Stripes"] = mat

    # ------------------------------------------------------------------
    # 7. Obsidian_Fang — Matte charcoal-black Cyborg faction emblem iron
    # ------------------------------------------------------------------
    mat, nt, bsdf = _new_mat("Obsidian_Fang")
    bsdf.inputs["Base Color"].default_value = (0.020, 0.020, 0.022, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.58
    bsdf.inputs["Roughness"].default_value = 0.44
    bev = nt.nodes.new("ShaderNodeBevel")
    bev.samples = 4
    bev.inputs["Radius"].default_value = 0.004
    nt.links.new(bev.outputs["Normal"], bsdf.inputs["Normal"])
    mat.diffuse_color = (0.025, 0.025, 0.028, 1.0)
    mats["Obsidian_Fang"] = mat

    # ------------------------------------------------------------------
    # 8. Emissive Lights: Lab_Cyan_Glow, Red_Status_Glow, Warm_Lintel_Light, Optical_Cyan_Lens
    # ------------------------------------------------------------------
    mat, nt, bsdf = _new_mat("Lab_Cyan_Glow")
    bsdf.inputs["Base Color"].default_value = (0.35, 0.88, 1.0, 1.0)
    bsdf.inputs["Emission Color"].default_value = (0.28, 0.86, 1.0, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 18.0
    bsdf.inputs["Roughness"].default_value = 0.15
    mat.diffuse_color = (0.30, 0.85, 1.0, 1.0)
    mats["Lab_Cyan_Glow"] = mat

    mat, nt, bsdf = _new_mat("Red_Status_Glow")
    bsdf.inputs["Base Color"].default_value = (1.0, 0.06, 0.03, 1.0)
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.07, 0.02, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 26.0
    bsdf.inputs["Roughness"].default_value = 0.15
    mat.diffuse_color = (1.0, 0.08, 0.04, 1.0)
    mats["Red_Status_Glow"] = mat

    mat, nt, bsdf = _new_mat("Cool_Lintel_Light")
    bsdf.inputs["Base Color"].default_value = (0.78, 0.96, 1.0, 1.0)
    bsdf.inputs["Emission Color"].default_value = (0.72, 0.94, 1.0, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 22.0
    bsdf.inputs["Roughness"].default_value = 0.12
    mat.diffuse_color = (0.80, 0.95, 1.0, 1.0)
    mats["Cool_Lintel_Light"] = mat

    # Glowing curved optical telescope lens (deep jewel sapphire-cyan coated glass with crisp specular depth!)
    mat, nt, bsdf = _new_mat("Optical_Cyan_Lens")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.42
    r_ln = nt.nodes.new("ShaderNodeValToRGB")
    r_ln.color_ramp.elements[0].position = 0.0
    r_ln.color_ramp.elements[0].color = (0.04, 0.56, 0.92, 1.0)
    r_ln.color_ramp.elements[1].position = 0.72
    r_ln.color_ramp.elements[1].color = (0.005, 0.06, 0.16, 1.0)
    nt.links.new(lw.outputs["Facing"], r_ln.inputs["Fac"])
    nt.links.new(r_ln.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(r_ln.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 2.6
    bsdf.inputs["Roughness"].default_value = 0.02
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 1.0
        bsdf.inputs["Coat Roughness"].default_value = 0.015
    mat.diffuse_color = (0.06, 0.45, 0.80, 1.0)
    mats["Optical_Cyan_Lens"] = mat

    # ------------------------------------------------------------------
    # 9. Lab_Window_Glass — Smoked glossy laboratory glazing showing interior equipment!
    # ------------------------------------------------------------------
    mat = bpy.data.materials.new("Lab_Window_Glass")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.inputs["Color"].default_value = (0.68, 0.84, 0.92, 1.0)
    gloss = nt.nodes.new("ShaderNodeBsdfGlossy")
    gloss.inputs["Color"].default_value = (0.85, 0.95, 1.0, 1.0)
    gloss.inputs["Roughness"].default_value = 0.05
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.25
    mp_f = nt.nodes.new("ShaderNodeMapRange")
    mp_f.clamp = True
    mp_f.inputs["To Min"].default_value = 0.12
    mp_f.inputs["To Max"].default_value = 0.65
    nt.links.new(lw.outputs["Facing"], mp_f.inputs["Value"])
    nt.links.new(mp_f.outputs["Result"], mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(gloss.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    mat.diffuse_color = (0.35, 0.75, 0.92, 0.45)
    mats["Lab_Window_Glass"] = mat

    # ------------------------------------------------------------------
    # 10. Armillary Electric Plasma Orb Shaders (Outer Glass, Swirling Plasma Field, Blazing Arcs!)
    # ------------------------------------------------------------------
    # Outer glass containment sphere (crystal-clear Fresnel glass catching crisp highlights so internal lightning pops!)
    mat = bpy.data.materials.new("Plasma_Glass_Shell")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.inputs["Color"].default_value = (0.76, 0.92, 1.0, 1.0)
    add_sh = nt.nodes.new("ShaderNodeAddShader")
    gloss = nt.nodes.new("ShaderNodeBsdfGlossy")
    gloss.inputs["Color"].default_value = (0.88, 0.96, 1.0, 1.0)
    gloss.inputs["Roughness"].default_value = 0.02
    em_rim = nt.nodes.new("ShaderNodeEmission")
    em_rim.inputs["Color"].default_value = (0.08, 0.56, 0.95, 1.0)
    em_rim.inputs["Strength"].default_value = 2.4
    nt.links.new(gloss.outputs["BSDF"], add_sh.inputs[0])
    nt.links.new(em_rim.outputs["Emission"], add_sh.inputs[1])

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.48
    pow_g = nt.nodes.new("ShaderNodeMath")
    pow_g.operation = "POWER"
    pow_g.inputs[1].default_value = 2.2
    nt.links.new(lw.outputs["Facing"], pow_g.inputs[0])

    nt.links.new(pow_g.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(add_sh.outputs["Shader"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    mat.diffuse_color = (0.25, 0.78, 1.0, 0.35)
    mats["Plasma_Glass_Shell"] = mat

    # Inner swirling translucent sapphire-cyan plasma field (`tos_orb`) — crisp electric veins, NOT blown-out white!
    mat = bpy.data.materials.new("tos_orb")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    n_dist = nt.nodes.new("ShaderNodeTexNoise")
    n_dist.inputs["Scale"].default_value = 3.8
    n_dist.inputs["Detail"].default_value = 9.0
    n_dist.inputs["Distortion"].default_value = 1.65
    nt.links.new(tc.outputs["Object"], n_dist.inputs["Vector"])

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 6.2
    mix_v = nt.nodes.new("ShaderNodeMix")
    mix_v.data_type = "VECTOR"
    mix_v.inputs["Factor"].default_value = 0.28
    nt.links.new(tc.outputs["Object"], mix_v.inputs["A"])
    nt.links.new(n_dist.outputs["Color"], mix_v.inputs["B"])
    nt.links.new(mix_v.outputs["Result"], vor.inputs["Vector"])

    r_arc = nt.nodes.new("ShaderNodeValToRGB")
    r_arc.color_ramp.elements[0].position = 0.0
    r_arc.color_ramp.elements[0].color = (0.55, 0.92, 1.0, 1.0)
    e1 = r_arc.color_ramp.elements.new(0.08)
    e1.color = (0.04, 0.48, 0.96, 1.0)
    r_arc.color_ramp.elements[2].position = 0.30
    r_arc.color_ramp.elements[2].color = (0.008, 0.11, 0.38, 1.0)
    nt.links.new(vor.outputs["Distance"], r_arc.inputs["Fac"])
    nt.links.new(r_arc.outputs["Color"], em.inputs["Color"])
    em.inputs["Strength"].default_value = 6.2

    r_opa = nt.nodes.new("ShaderNodeValToRGB")
    r_opa.color_ramp.elements[0].position = 0.0
    r_opa.color_ramp.elements[0].color = (0.88, 0.88, 0.88, 1.0)
    r_opa.color_ramp.elements[1].position = 0.22
    r_opa.color_ramp.elements[1].color = (0.26, 0.26, 0.26, 1.0)
    nt.links.new(vor.outputs["Distance"], r_opa.inputs["Fac"])

    nt.links.new(r_opa.outputs["Color"], mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    mat.diffuse_color = (0.18, 0.72, 1.0, 0.75)
    mats["tos_orb"] = mat

    # Blazing crisp cyan-white 3D lightning filaments & tight pinpoint fusion core inside Orb!
    mat, nt, bsdf = _new_mat("Plasma_Arc_Core")
    bsdf.inputs["Base Color"].default_value = (0.65, 0.95, 1.0, 1.0)
    bsdf.inputs["Emission Color"].default_value = (0.45, 0.90, 1.0, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 26.0
    mat.diffuse_color = (0.55, 0.92, 1.0, 1.0)
    mats["Plasma_Arc_Core"] = mat

    # Deep matte dark interior shadow backing
    mat, nt, bsdf = _new_mat("Interior_Dark")
    bsdf.inputs["Base Color"].default_value = (0.014, 0.016, 0.020, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.88
    mat.diffuse_color = (0.02, 0.02, 0.025, 1.0)
    mats["Interior_Dark"] = mat

    # ------------------------------------------------------------------
    # 11. Wet_Concrete_Plaza — Rain-slicked concrete courtyard with mirror puddles!
    # ------------------------------------------------------------------
    mat, nt, bsdf = _new_mat("Wet_Concrete_Plaza")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    # Large industrial concrete expansion slabs (2.4m x 2.4m grid)
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = 0.45
    brick.inputs["Mortar Size"].default_value = 0.012
    brick.inputs["Mortar Smooth"].default_value = 0.15
    brick.inputs["Brick Width"].default_value = 1.0
    brick.inputs["Row Height"].default_value = 1.0
    brick.inputs["Color1"].default_value = (0.068, 0.068, 0.066, 1.0)
    brick.inputs["Color2"].default_value = (0.115, 0.112, 0.105, 1.0)
    brick.inputs["Mortar"].default_value = (0.018, 0.018, 0.018, 1.0)
    nt.links.new(geom.outputs["Position"], brick.inputs["Vector"])

    # Organic rain puddle mask!
    n_pud = nt.nodes.new("ShaderNodeTexNoise")
    n_pud.inputs["Scale"].default_value = 0.42
    n_pud.inputs["Detail"].default_value = 9.0
    n_pud.inputs["Roughness"].default_value = 0.62
    nt.links.new(geom.outputs["Position"], n_pud.inputs["Vector"])

    # Puddles darken wet concrete slightly and drop roughness to mirror-slick 0.03!
    r_pud = nt.nodes.new("ShaderNodeValToRGB")
    r_pud.color_ramp.elements[0].position = 0.36
    r_pud.color_ramp.elements[0].color = (0.025, 0.025, 0.025, 1.0)  # Mirror-wet puddle!
    r_pud.color_ramp.elements[1].position = 0.62
    r_pud.color_ramp.elements[1].color = (0.58, 0.58, 0.58, 1.0)     # Damp concrete
    nt.links.new(n_pud.outputs["Fac"], r_pud.inputs["Fac"])
    nt.links.new(r_pud.outputs["Color"], bsdf.inputs["Roughness"])

    mix_g = nt.nodes.new("ShaderNodeMix")
    mix_g.data_type = "RGBA"
    mix_g.blend_type = "OVERLAY"
    mix_g.inputs["Factor"].default_value = 0.35
    nt.links.new(brick.outputs["Color"], mix_g.inputs["A"])
    nt.links.new(n_pud.outputs["Color"], mix_g.inputs["B"])
    nt.links.new(mix_g.outputs["Result"], bsdf.inputs["Base Color"])
    bsdf.inputs["Specular IOR Level"].default_value = 0.72

    # Subtle bump suppressed inside mirror puddles!
    bump_p = nt.nodes.new("ShaderNodeBump")
    bump_p.inputs["Strength"].default_value = 0.25
    bump_p.inputs["Distance"].default_value = 0.012
    nt.links.new(brick.outputs["Fac"], bump_p.inputs["Height"])
    nt.links.new(bump_p.outputs["Normal"], bsdf.inputs["Normal"])

    mat.diffuse_color = (0.10, 0.10, 0.10, 1.0)
    mats["Wet_Concrete_Plaza"] = mat

    return mats


def build_stage_and_cameras(mats: dict[str, bpy.types.Material]) -> None:
    """Create rain-slicked concrete courtyard apron & Hero Camera matching the concept art angle."""
    stage_col = ensure_collection("Environment_Stage")

    bpy.ops.mesh.primitive_plane_add(size=70.0, location=(0.0, 0.0, 0.0))
    ground = bpy.context.active_object
    ground.name = "Wet_Courtyard_Plaza"
    for col in list(ground.users_collection):
        col.objects.unlink(ground)
    stage_col.objects.link(ground)
    ground.data.materials.append(mats["Wet_Concrete_Plaza"])

    # Hero Camera matching concept art elevated front-slight-left 3/4 view!
    cam_data = bpy.data.cameras.new("Hero_Camera")
    cam_data.lens = 44.0
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.1
    cam_data.clip_end = 500.0
    cam_obj = bpy.data.objects.new("Hero_Camera", cam_data)
    stage_col.objects.link(cam_obj)

    cam_pos = Vector((-3.2, -17.2, 6.10))
    target = Vector((0.0, 0.0, 2.95))
    direction = target - cam_pos
    cam_obj.location = cam_pos
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam_obj

    # Subtle warm sunset rim key light from back-right (+X, +Y) + gentle cool front-left sky fill
    sun_data = bpy.data.lights.new("Sunset_Rim_Sun", type="SUN")
    sun_data.energy = 2.8
    sun_data.color = (1.0, 0.72, 0.42)
    sun_data.angle = math.radians(4.5)
    sun_obj = bpy.data.objects.new("Sunset_Rim_Sun", sun_data)
    sun_obj.rotation_euler = (math.radians(74.0), 0.0, math.radians(132.0))
    stage_col.objects.link(sun_obj)

    fill_data = bpy.data.lights.new("Overcast_Front_Fill", type="AREA")
    fill_data.energy = 110.0
    fill_data.color = (0.76, 0.86, 1.0)
    fill_data.size = 10.0
    fill_obj = bpy.data.objects.new("Overcast_Front_Fill", fill_data)
    fill_obj.location = (-5.5, -9.5, 5.5)
    fill_obj.rotation_euler = (Vector((0, 0, 2.5)) - fill_obj.location).to_track_quat("-Z", "Y").to_euler()
    stage_col.objects.link(fill_obj)

    # Set live 3D viewport to frame the Hero Camera
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            space = area.spaces.active
            space.clip_end = 500.0
            rv3d = space.region_3d
            if rv3d:
                rv3d.view_location = target
                rv3d.view_distance = 14.5
                rv3d.view_rotation = direction.to_track_quat("-Z", "Y")
