"""Photorealistic Depot & Depot Truck — Overcast Sunset Industrial Stage & Cyborg Dieselpunk PBR Shaders."""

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
    for act in list(bpy.data.actions):
        bpy.data.actions.remove(act)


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
    """Configure Cycles GPU (OptiX), AgX color management, and moody overcast-sunset sky matching Temple of Science."""
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.render.fps = 24
    scene.frame_start = 1
    scene.frame_end = 240
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100

    try:
        scene.render.engine = "CYCLES"
    except TypeError:
        pass

    if scene.render.engine == "CYCLES":
        scene.cycles.device = "GPU"
        scene.cycles.samples = 96
        scene.cycles.preview_samples = 24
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
    scene.view_settings.exposure = -1.05
    scene.view_settings.gamma = 1.0

    # Subtle optical fog glow bloom for headlamps, tactical beacons & interior work lamps
    scene.use_nodes = True
    nt = scene.node_tree
    nt.nodes.clear()
    rl = nt.nodes.new("CompositorNodeRLayers")
    glare = nt.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "HIGH"
    glare.threshold = 1.8
    glare.size = 7
    glare.mix = -0.28
    comp = nt.nodes.new("CompositorNodeComposite")
    nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
    nt.links.new(glare.outputs["Image"], comp.inputs["Image"])

    # Overcast industrial storm-sky with warm low golden horizon break (cohesive with Temple of Science)
    world = scene.world
    if world is None:
        world = bpy.data.worlds.new("DepotWorld")
        scene.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()

    out = wnt.nodes.new("ShaderNodeOutputWorld")
    bg = wnt.nodes.new("ShaderNodeBackground")

    sky = wnt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "NISHITA"
    sky.sun_disc = True
    sky.sun_size = math.radians(3.2)
    sky.sun_intensity = 0.42
    sky.sun_elevation = math.radians(15.0)
    sky.sun_rotation = math.radians(48.0)
    sky.altitude = 450.0
    sky.air_density = 1.4
    sky.dust_density = 2.2
    sky.ozone_density = 1.6

    tc = wnt.nodes.new("ShaderNodeTexCoord")
    mp_c = wnt.nodes.new("ShaderNodeMapping")
    mp_c.inputs["Scale"].default_value = (1.6, 1.6, 4.2)
    wnt.links.new(tc.outputs["Generated"], mp_c.inputs["Vector"])

    n_cloud = wnt.nodes.new("ShaderNodeTexNoise")
    n_cloud.inputs["Scale"].default_value = 3.0
    n_cloud.inputs["Detail"].default_value = 9.0
    n_cloud.inputs["Roughness"].default_value = 0.65
    n_cloud.inputs["Distortion"].default_value = 0.42
    wnt.links.new(mp_c.outputs["Vector"], n_cloud.inputs["Vector"])

    r_cloud = wnt.nodes.new("ShaderNodeValToRGB")
    r_cloud.color_ramp.elements[0].position = 0.25
    r_cloud.color_ramp.elements[0].color = (0.10, 0.12, 0.15, 1.0)
    e_m = r_cloud.color_ramp.elements.new(0.58)
    e_m.color = (0.26, 0.29, 0.34, 1.0)
    r_cloud.color_ramp.elements[1].position = 0.86
    r_cloud.color_ramp.elements[1].color = (0.62, 0.59, 0.55, 1.0)
    wnt.links.new(n_cloud.outputs["Fac"], r_cloud.inputs["Fac"])

    mix_sky = wnt.nodes.new("ShaderNodeMix")
    mix_sky.data_type = "RGBA"
    mix_sky.inputs["Factor"].default_value = 0.64
    wnt.links.new(sky.outputs["Color"], mix_sky.inputs["A"])
    wnt.links.new(r_cloud.outputs["Color"], mix_sky.inputs["B"])

    bg.inputs["Strength"].default_value = 1.40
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
    """Create rich multi-scale procedural Cycles PBR materials for the Cyborg Depot & Depot Truck."""
    mats: dict[str, bpy.types.Material] = {}

    # ------------------------------------------------------------------
    # 1. Olive_Armor — Weathered military olive-slate steel armor plates
    # ------------------------------------------------------------------
    mat, nt, bsdf = _new_mat("Olive_Armor")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 0.85
    n1.inputs["Detail"].default_value = 9.0
    n1.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])

    n_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_fine.inputs["Scale"].default_value = 12.0
    n_fine.inputs["Detail"].default_value = 8.0
    n_fine.inputs["Roughness"].default_value = 0.72
    nt.links.new(tc.outputs["Object"], n_fine.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.22
    ramp.color_ramp.elements[0].color = (0.036, 0.044, 0.036, 1.0)
    em = ramp.color_ramp.elements.new(0.54)
    em.color = (0.088, 0.102, 0.078, 1.0)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.165, 0.172, 0.136, 1.0)
    nt.links.new(n1.outputs["Fac"], ramp.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.65
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.82
    nt.links.new(ramp.outputs["Color"], mix_ao.inputs["A"])
    nt.links.new(ao.outputs["AO"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.78
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.24
    mr.inputs["To Max"].default_value = 0.56
    nt.links.new(n1.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    bev = nt.nodes.new("ShaderNodeBevel")
    bev.samples = 4
    bev.inputs["Radius"].default_value = 0.015
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.16
    bmp.inputs["Distance"].default_value = 0.010
    nt.links.new(n_fine.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bev.outputs["Normal"], bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    mat.diffuse_color = (0.12, 0.14, 0.11, 1.0)
    mats["Olive_Armor"] = mat

    # ------------------------------------------------------------------
    # 2. Riveted_Gunmetal — Heavy forged oil-stained dark industrial steel
    # ------------------------------------------------------------------
    mat, nt, bsdf = _new_mat("Riveted_Gunmetal")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n_gm = nt.nodes.new("ShaderNodeTexNoise")
    n_gm.inputs["Scale"].default_value = 1.4
    n_gm.inputs["Detail"].default_value = 9.0
    n_gm.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], n_gm.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.24
    ramp.color_ramp.elements[0].color = (0.040, 0.042, 0.046, 1.0)
    ramp.color_ramp.elements[1].position = 0.80
    ramp.color_ramp.elements[1].color = (0.125, 0.126, 0.124, 1.0)
    nt.links.new(n_gm.outputs["Fac"], ramp.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.50
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.72
    nt.links.new(ramp.outputs["Color"], mix_ao.inputs["A"])
    nt.links.new(ao.outputs["AO"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.84
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.26
    mr.inputs["To Max"].default_value = 0.54
    nt.links.new(n_gm.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    bev = nt.nodes.new("ShaderNodeBevel")
    bev.samples = 4
    bev.inputs["Radius"].default_value = 0.012
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.09
    bmp.inputs["Distance"].default_value = 0.006
    nt.links.new(n_gm.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bev.outputs["Normal"], bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    mat.diffuse_color = (0.09, 0.092, 0.095, 1.0)
    mats["Riveted_Gunmetal"] = mat

    # ------------------------------------------------------------------
    # 3. team_color — Distressed weathered oxblood/crimson Cyborg paint
    #    (Exact material name `team_color` preserved for Godot!)
    # ------------------------------------------------------------------
    mat, nt, bsdf = _new_mat("team_color")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n_red = nt.nodes.new("ShaderNodeTexNoise")
    n_red.inputs["Scale"].default_value = 1.2
    n_red.inputs["Detail"].default_value = 10.0
    n_red.inputs["Roughness"].default_value = 0.72
    nt.links.new(tc.outputs["Object"], n_red.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.22
    ramp.color_ramp.elements[0].color = (0.045, 0.008, 0.006, 1.0)
    em = ramp.color_ramp.elements.new(0.54)
    em.color = (0.165, 0.018, 0.012, 1.0)
    ramp.color_ramp.elements[1].position = 0.86
    ramp.color_ramp.elements[1].color = (0.285, 0.032, 0.020, 1.0)
    nt.links.new(n_red.outputs["Fac"], ramp.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.55
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.84
    nt.links.new(ramp.outputs["Color"], mix_ao.inputs["A"])
    nt.links.new(ao.outputs["AO"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.45
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.30
    mr.inputs["To Max"].default_value = 0.66
    nt.links.new(n_red.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    bev = nt.nodes.new("ShaderNodeBevel")
    bev.samples = 4
    bev.inputs["Radius"].default_value = 0.010
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.16
    bmp.inputs["Distance"].default_value = 0.008
    nt.links.new(n_red.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bev.outputs["Normal"], bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    mat.diffuse_color = (0.34, 0.045, 0.032, 1.0)
    mats["team_color"] = mat

    # ------------------------------------------------------------------
    # 4. Black_Faction_Emblem — Forged obsidian iron for Cyborg Fang crest
    # ------------------------------------------------------------------
    mat, nt, bsdf = _new_mat("Black_Faction_Emblem")
    bsdf.inputs["Base Color"].default_value = (0.018, 0.018, 0.020, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.62
    bsdf.inputs["Roughness"].default_value = 0.36
    bev = nt.nodes.new("ShaderNodeBevel")
    bev.samples = 4
    bev.inputs["Radius"].default_value = 0.008
    nt.links.new(bev.outputs["Normal"], bsdf.inputs["Normal"])
    mat.diffuse_color = (0.02, 0.02, 0.02, 1.0)
    mats["Black_Faction_Emblem"] = mat

    # ------------------------------------------------------------------
    # 5. Aged_Bronze_Conduit — Tarnished copper/bronze hydraulic pipes & shields
    # ------------------------------------------------------------------
    mat, nt, bsdf = _new_mat("Aged_Bronze_Conduit")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n_br = nt.nodes.new("ShaderNodeTexNoise")
    n_br.inputs["Scale"].default_value = 2.0
    n_br.inputs["Detail"].default_value = 9.0
    n_br.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], n_br.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.24
    ramp.color_ramp.elements[0].color = (0.16, 0.095, 0.048, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.48, 0.30, 0.15, 1.0)
    nt.links.new(n_br.outputs["Fac"], ramp.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.35
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.74
    nt.links.new(ramp.outputs["Color"], mix_ao.inputs["A"])
    nt.links.new(ao.outputs["AO"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.90
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.22
    mr.inputs["To Max"].default_value = 0.46
    nt.links.new(n_br.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    bev = nt.nodes.new("ShaderNodeBevel")
    bev.samples = 4
    bev.inputs["Radius"].default_value = 0.010
    nt.links.new(bev.outputs["Normal"], bsdf.inputs["Normal"])

    mat.diffuse_color = (0.38, 0.24, 0.12, 1.0)
    mats["Aged_Bronze_Conduit"] = mat

    # ------------------------------------------------------------------
    # 6. Rust_Oxide_Iron — Oxidized cast iron bumpers, hubs, hinges & latches
    # ------------------------------------------------------------------
    mat, nt, bsdf = _new_mat("Rust_Oxide_Iron")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n_rs = nt.nodes.new("ShaderNodeTexNoise")
    n_rs.inputs["Scale"].default_value = 2.4
    n_rs.inputs["Detail"].default_value = 10.0
    n_rs.inputs["Roughness"].default_value = 0.74
    nt.links.new(tc.outputs["Object"], n_rs.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.085, 0.042, 0.025, 1.0)
    em = ramp.color_ramp.elements.new(0.58)
    em.color = (0.185, 0.082, 0.042, 1.0)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.30, 0.135, 0.062, 1.0)
    nt.links.new(n_rs.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.58
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.48
    mr.inputs["To Max"].default_value = 0.82
    nt.links.new(n_rs.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    bev = nt.nodes.new("ShaderNodeBevel")
    bev.samples = 4
    bev.inputs["Radius"].default_value = 0.012
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.16
    bmp.inputs["Distance"].default_value = 0.008
    nt.links.new(n_rs.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bev.outputs["Normal"], bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    mat.diffuse_color = (0.18, 0.08, 0.04, 1.0)
    mats["Rust_Oxide_Iron"] = mat

    # ------------------------------------------------------------------
    # 7. Hydraulic_Chrome — Machined bright steel hydraulic piston rods
    # ------------------------------------------------------------------
    mat, nt, bsdf = _new_mat("Hydraulic_Chrome")
    bsdf.inputs["Base Color"].default_value = (0.76, 0.78, 0.80, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.98
    bsdf.inputs["Roughness"].default_value = 0.12
    mat.diffuse_color = (0.75, 0.78, 0.80, 1.0)
    mats["Hydraulic_Chrome"] = mat

    # ------------------------------------------------------------------
    # 8. Hazard_Stripes — Weathered 45-deg diagonal yellow-black stripes
    # ------------------------------------------------------------------
    mat, nt, bsdf = _new_mat("Hazard_Stripes")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(45.0))
    mp.inputs["Scale"].default_value = (1.6, 1.6, 1.6)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "X"
    wave.wave_profile = "SAW"
    wave.inputs["Scale"].default_value = 1.25
    nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])

    r_hz = nt.nodes.new("ShaderNodeValToRGB")
    r_hz.color_ramp.interpolation = "CONSTANT"
    r_hz.color_ramp.elements[0].position = 0.0
    r_hz.color_ramp.elements[0].color = (0.032, 0.032, 0.030, 1.0)
    r_hz.color_ramp.elements[1].position = 0.50
    r_hz.color_ramp.elements[1].color = (0.60, 0.42, 0.048, 1.0)
    nt.links.new(wave.outputs["Fac"], r_hz.inputs["Fac"])

    n_w = nt.nodes.new("ShaderNodeTexNoise")
    n_w.inputs["Scale"].default_value = 3.5
    n_w.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], n_w.inputs["Vector"])

    mix_g = nt.nodes.new("ShaderNodeMix")
    mix_g.data_type = "RGBA"
    mix_g.inputs["B"].default_value = (0.08, 0.075, 0.065, 1.0)
    mr_g = nt.nodes.new("ShaderNodeMapRange")
    mr_g.clamp = True
    mr_g.inputs["From Min"].default_value = 0.52
    mr_g.inputs["From Max"].default_value = 0.85
    mr_g.inputs["To Min"].default_value = 0.0
    mr_g.inputs["To Max"].default_value = 0.48
    nt.links.new(n_w.outputs["Fac"], mr_g.inputs["Value"])
    nt.links.new(mr_g.outputs["Result"], mix_g.inputs["Factor"])
    nt.links.new(r_hz.outputs["Color"], mix_g.inputs["A"])
    nt.links.new(mix_g.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.25
    bsdf.inputs["Roughness"].default_value = 0.48
    mat.diffuse_color = (0.55, 0.38, 0.05, 1.0)
    mats["Hazard_Stripes"] = mat

    # ------------------------------------------------------------------
    # 9. Ballistic_Canvas_Tarp — Heavy waterproof olive-drab woven canvas
    # ------------------------------------------------------------------
    mat, nt, bsdf = _new_mat("Ballistic_Canvas_Tarp")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Macro weathering & rain blotches on canvas
    n_mac = nt.nodes.new("ShaderNodeTexNoise")
    n_mac.inputs["Scale"].default_value = 0.45
    n_mac.inputs["Detail"].default_value = 8.0
    n_mac.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], n_mac.inputs["Vector"])

    # Fine cross-woven canvas bump (wave X + wave Y combined!)
    w_x = nt.nodes.new("ShaderNodeTexWave")
    w_x.wave_type = "BANDS"
    w_x.bands_direction = "X"
    w_x.inputs["Scale"].default_value = 38.0
    nt.links.new(tc.outputs["Object"], w_x.inputs["Vector"])

    w_y = nt.nodes.new("ShaderNodeTexWave")
    w_y.wave_type = "BANDS"
    w_y.bands_direction = "Y"
    w_y.inputs["Scale"].default_value = 38.0
    nt.links.new(tc.outputs["Object"], w_y.inputs["Vector"])

    weave = nt.nodes.new("ShaderNodeMath")
    weave.operation = "AVERAGE" if False else "ADD"
    nt.links.new(w_x.outputs["Fac"], weave.inputs[0])
    nt.links.new(w_y.outputs["Fac"], weave.inputs[1])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.20
    ramp.color_ramp.elements[0].color = (0.048, 0.052, 0.038, 1.0)
    em = ramp.color_ramp.elements.new(0.55)
    em.color = (0.098, 0.100, 0.074, 1.0)
    ramp.color_ramp.elements[1].position = 0.86
    ramp.color_ramp.elements[1].color = (0.158, 0.155, 0.114, 1.0)
    nt.links.new(n_mac.outputs["Fac"], ramp.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.95
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.80
    nt.links.new(ramp.outputs["Color"], mix_ao.inputs["A"])
    nt.links.new(ao.outputs["AO"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.76
    mr.inputs["To Max"].default_value = 0.95
    nt.links.new(n_mac.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.22
        bsdf.inputs["Sheen Roughness"].default_value = 0.78

    bmp1 = nt.nodes.new("ShaderNodeBump")
    bmp1.inputs["Strength"].default_value = 0.24
    bmp1.inputs["Distance"].default_value = 0.022
    nt.links.new(n_mac.outputs["Fac"], bmp1.inputs["Height"])
    bmp2 = nt.nodes.new("ShaderNodeBump")
    bmp2.inputs["Strength"].default_value = 0.16
    bmp2.inputs["Distance"].default_value = 0.006
    nt.links.new(weave.outputs["Value"], bmp2.inputs["Height"])
    nt.links.new(bmp1.outputs["Normal"], bmp2.inputs["Normal"])
    nt.links.new(bmp2.outputs["Normal"], bsdf.inputs["Normal"])

    mat.diffuse_color = (0.21, 0.20, 0.15, 1.0)
    mats["Ballistic_Canvas_Tarp"] = mat

    # ------------------------------------------------------------------
    # 10. Vulcanized_Tire_Rubber — Dusty matte heavy off-road tire rubber
    # ------------------------------------------------------------------
    mat, nt, bsdf = _new_mat("Vulcanized_Tire_Rubber")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n_tr = nt.nodes.new("ShaderNodeTexNoise")
    n_tr.inputs["Scale"].default_value = 3.5
    n_tr.inputs["Detail"].default_value = 8.0
    n_tr.inputs["Roughness"].default_value = 0.75
    nt.links.new(tc.outputs["Object"], n_tr.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.022, 0.022, 0.023, 1.0)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.075, 0.068, 0.058, 1.0)  # Subtle dust on treads
    nt.links.new(n_tr.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.78
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.12
    bmp.inputs["Distance"].default_value = 0.005
    nt.links.new(n_tr.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    mat.diffuse_color = (0.04, 0.04, 0.04, 1.0)
    mats["Vulcanized_Tire_Rubber"] = mat

    # ------------------------------------------------------------------
    # 11. Armored_Cab_Glass — True smoked dielectric ballistic glass (dark glossy reflection, zero silver mirror!)
    # ------------------------------------------------------------------
    mat, nt, bsdf = _new_mat("Armored_Cab_Glass")
    bsdf.inputs["Base Color"].default_value = (0.008, 0.010, 0.014, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.05
    bsdf.inputs["Roughness"].default_value = 0.06
    if "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = 1.52
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.85
        bsdf.inputs["Coat Roughness"].default_value = 0.04
    bsdf.inputs["Emission Color"].default_value = (0.90, 0.14, 0.05, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.14
    mat.diffuse_color = (0.02, 0.025, 0.03, 1.0)
    mats["Armored_Cab_Glass"] = mat

    # ------------------------------------------------------------------
    # 12. Deck_Treadplate — Ribbed worn dark industrial diamond-plate flooring
    # ------------------------------------------------------------------
    mat, nt, bsdf = _new_mat("Deck_Treadplate")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n_dk = nt.nodes.new("ShaderNodeTexNoise")
    n_dk.inputs["Scale"].default_value = 1.8
    n_dk.inputs["Detail"].default_value = 9.0
    n_dk.inputs["Roughness"].default_value = 0.72
    nt.links.new(tc.outputs["Object"], n_dk.inputs["Vector"])

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 26.0
    vor.inputs["Randomness"].default_value = 0.05
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.20
    ramp.color_ramp.elements[0].color = (0.048, 0.050, 0.050, 1.0)
    ramp.color_ramp.elements[1].position = 0.82
    ramp.color_ramp.elements[1].color = (0.145, 0.142, 0.132, 1.0)
    nt.links.new(n_dk.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.78
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.34
    mr.inputs["To Max"].default_value = 0.64
    nt.links.new(n_dk.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.18
    bmp.inputs["Distance"].default_value = 0.008
    nt.links.new(vor.outputs["Distance"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    mat.diffuse_color = (0.10, 0.10, 0.10, 1.0)
    mats["Deck_Treadplate"] = mat

    # ------------------------------------------------------------------
    # 13. Crate_Timber_Pallet — Heavy weathered military pallet wood
    # ------------------------------------------------------------------
    mat, nt, bsdf = _new_mat("Crate_Timber_Pallet")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.5, 8.0, 1.5)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    n_wd = nt.nodes.new("ShaderNodeTexNoise")
    n_wd.inputs["Scale"].default_value = 2.6
    n_wd.inputs["Detail"].default_value = 9.0
    nt.links.new(mp.outputs["Vector"], n_wd.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.22
    ramp.color_ramp.elements[0].color = (0.13, 0.095, 0.058, 1.0)
    ramp.color_ramp.elements[1].position = 0.80
    ramp.color_ramp.elements[1].color = (0.28, 0.21, 0.13, 1.0)
    nt.links.new(n_wd.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.78
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.16
    bmp.inputs["Distance"].default_value = 0.008
    nt.links.new(n_wd.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    mat.diffuse_color = (0.22, 0.16, 0.10, 1.0)
    mats["Crate_Timber_Pallet"] = mat

    # ------------------------------------------------------------------
    # 14. Emissive Tactical Optics & Work Lights (preserving legacy names!)
    # ------------------------------------------------------------------
    emissive_specs = [
        ("Halogen_Headlamp", (1.0, 0.90, 0.72), 14.0),
        ("warning_amber",    (1.0, 0.62, 0.08),  9.0),
        ("cargo_signal",     (0.18, 0.92, 0.34), 8.5),
        ("sensor_red",       (1.0, 0.12, 0.06),  9.5),
        ("indicator_aux",    (0.68, 0.88, 1.0),  8.5),
    ]
    for ename, ecol, estr in emissive_specs:
        mat, nt, bsdf = _new_mat(ename)
        bsdf.inputs["Base Color"].default_value = (*ecol, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.14
        bsdf.inputs["Emission Color"].default_value = (*ecol, 1.0)
        bsdf.inputs["Emission Strength"].default_value = estr
        mat.diffuse_color = (*ecol, 1.0)
        mats[ename] = mat

    # ------------------------------------------------------------------
    # 15. Stage_Wet_Apron — Rain-slicked industrial logistics concrete pad
    # ------------------------------------------------------------------
    mat, nt, bsdf = _new_mat("Stage_Wet_Apron")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    n_p = nt.nodes.new("ShaderNodeTexNoise")
    n_p.inputs["Scale"].default_value = 0.18
    n_p.inputs["Detail"].default_value = 9.0
    n_p.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], n_p.inputs["Vector"])

    n_g = nt.nodes.new("ShaderNodeTexNoise")
    n_g.inputs["Scale"].default_value = 3.2
    n_g.inputs["Detail"].default_value = 8.0
    nt.links.new(geom.outputs["Position"], n_g.inputs["Vector"])

    r_col = nt.nodes.new("ShaderNodeValToRGB")
    r_col.color_ramp.elements[0].position = 0.25
    r_col.color_ramp.elements[0].color = (0.048, 0.050, 0.052, 1.0)
    r_col.color_ramp.elements[1].position = 0.78
    r_col.color_ramp.elements[1].color = (0.155, 0.152, 0.144, 1.0)
    nt.links.new(n_p.outputs["Fac"], r_col.inputs["Fac"])
    nt.links.new(r_col.outputs["Color"], bsdf.inputs["Base Color"])

    # Puddle wetness roughness (shiny 0.08 puddles + damp 0.65 concrete)
    r_rgh = nt.nodes.new("ShaderNodeValToRGB")
    r_rgh.color_ramp.elements[0].position = 0.36
    r_rgh.color_ramp.elements[0].color = (0.06, 0.06, 0.06, 1.0)
    r_rgh.color_ramp.elements[1].position = 0.52
    r_rgh.color_ramp.elements[1].color = (0.68, 0.68, 0.68, 1.0)
    nt.links.new(n_p.outputs["Fac"], r_rgh.inputs["Fac"])
    nt.links.new(r_rgh.outputs["Color"], bsdf.inputs["Roughness"])

    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.14
    bmp.inputs["Distance"].default_value = 0.010
    nt.links.new(n_g.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    mat.diffuse_color = (0.12, 0.12, 0.12, 1.0)
    mats["Stage_Wet_Apron"] = mat

    return mats


def _point_at(obj: bpy.types.Object, target: Vector) -> None:
    direction = target - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def build_lookdev_stage(mats: dict[str, bpy.types.Material]) -> bpy.types.Collection:
    """Create wet industrial concrete apron, dramatic lighting rig, and hero cameras (outside `depot_warehouse`)."""
    stage = ensure_collection("Environment_Stage")

    # Rain-slicked concrete pad at Z = -0.004 (so tires & jacks kiss Z = 0 cleanly!)
    bpy.ops.mesh.primitive_plane_add(size=140.0, location=(0.0, -2.5, -0.004))
    pad = bpy.context.active_object
    pad.name = "Wet_Industrial_Apron"
    pad.data.materials.append(mats["Stage_Wet_Apron"])
    for c in list(pad.users_collection):
        c.objects.unlink(pad)
    stage.objects.link(pad)

    # Lighting Rig: crisp low golden-hour key sun + cool overcast fill + warm under-canopy work light
    sun_d = bpy.data.lights.new("Industrial_Sun_Key", type="SUN")
    sun_d.energy = 3.2
    sun_d.color = (1.0, 0.84, 0.68)
    sun_d.angle = math.radians(2.8)
    sun = bpy.data.objects.new("Industrial_Sun_Key", sun_d)
    sun.location = (22.0, -24.0, 18.0)
    _point_at(sun, Vector((0.0, -3.0, 3.5)))
    stage.objects.link(sun)

    rim_d = bpy.data.lights.new("Storm_Rim_Area", type="AREA")
    rim_d.energy = 6500.0
    rim_d.color = (0.68, 0.80, 1.0)
    rim_d.size = 18.0
    rim = bpy.data.objects.new("Storm_Rim_Area", rim_d)
    rim.location = (-24.0, 18.0, 16.0)
    _point_at(rim, Vector((0.0, -2.0, 4.0)))
    stage.objects.link(rim)

    fill_d = bpy.data.lights.new("Front_Fill_Area", type="AREA")
    fill_d.energy = 2800.0
    fill_d.color = (0.85, 0.90, 1.0)
    fill_d.size = 14.0
    fill = bpy.data.objects.new("Front_Fill_Area", fill_d)
    fill.location = (-18.0, -26.0, 10.0)
    _point_at(fill, Vector((0.0, -5.0, 3.5)))
    stage.objects.link(fill)

    # Cameras — generous heroic framing showing ENTIRE Depot + Tractor & ENTIRE Depot Truck!
    cam_specs = [
        ("Hero_Depot_Camera", (25.0, -29.0, 15.2), (0.0, -3.2, 4.4), 38.0),
        ("Hero_Truck_Camera", (18.5, -26.5, 6.8), (0.0, -3.8, 2.8), 40.0),
        ("Tractor_Closeup_Camera", (8.2, -19.2, 3.8), (0.0, -11.6, 2.6), 46.0),
    ]
    for cname, cloc, ctgt, lens in cam_specs:
        cd = bpy.data.cameras.new(cname)
        cd.lens = lens
        cd.clip_start = 0.1
        cd.clip_end = 500.0
        cam = bpy.data.objects.new(cname, cd)
        cam.location = Vector(cloc)
        _point_at(cam, Vector(ctgt))
        stage.objects.link(cam)
        if cname == "Hero_Depot_Camera":
            bpy.context.scene.camera = cam

    return stage
