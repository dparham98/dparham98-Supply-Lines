"""Photorealistic Keep — Stage, Lighting, Camera, and Procedural PBR Shaders (Iteration 2 — Photorealistic Calibration)."""

from __future__ import annotations

import math
import bpy
from mathutils import Vector


def clear_scene() -> None:
    """Reset the live Blender scene cleanly while keeping UI workspaces intact."""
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
    """Configure Cycles GPU (OptiX), physically calibrated exposure, and golden-hour Nishita Sky."""
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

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

    # Color management: AgX calibrated properly for Nishita physical daylight (NO blown-out highlights!)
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
    scene.view_settings.exposure = -1.60
    scene.view_settings.gamma = 1.0

    # Compositor: subtle physical lens bloom on bright amber architectural lights
    scene.use_nodes = True
    nt = scene.node_tree
    nt.nodes.clear()
    rl = nt.nodes.new("CompositorNodeRLayers")
    glare = nt.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "HIGH"
    glare.threshold = 2.2
    glare.size = 7
    glare.mix = -0.30
    comp = nt.nodes.new("CompositorNodeComposite")
    nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
    nt.links.new(glare.outputs["Image"], comp.inputs["Image"])

    # Physical Nishita Sky — Warm golden-hour low sun from front-left (-X, -Y)
    # Gives rich golden key highlights on front & left faces and cool crisp atmospheric blue shadows on +X!
    world = scene.world
    if world is None:
        world = bpy.data.worlds.new("KeepWorld")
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
    sky.sun_intensity = 0.78
    sky.sun_elevation = math.radians(16.5)
    # Front-LEFT (-X, -Y) golden-hour sun! Illuminates front facade & winged sword warmly,
    # casts right (+X) receiving bay & crates into cool atmospheric shadow — matching concept art!
    sky.sun_rotation = math.radians(228.0)
    sky.altitude = 650.0
    sky.air_density = 1.25
    sky.dust_density = 1.75
    sky.ozone_density = 1.65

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
    """Create rich multi-scale physically calibrated procedural PBR shaders."""
    mats: dict[str, bpy.types.Material] = {}

    # ------------------------------------------------------------------
    # 1. Weathered_Travertine — Warm aged limestone ashlar masonry
    # ------------------------------------------------------------------
    mat, nt, bsdf = _new_mat("Weathered_Travertine")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    # Macro block-to-block color variation (Voronoi F1 cells simulate cut ashlar stone blocks!)
    mp_blk = nt.nodes.new("ShaderNodeMapping")
    mp_blk.inputs["Scale"].default_value = (1.1, 1.1, 2.4)
    nt.links.new(geom.outputs["Position"], mp_blk.inputs["Vector"])
    vor_blk = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_blk.feature = "F1"
    vor_blk.inputs["Scale"].default_value = 1.25
    vor_blk.inputs["Randomness"].default_value = 0.15
    nt.links.new(mp_blk.outputs["Vector"], vor_blk.inputs["Vector"])

    # Macro weathering blotches
    noise_macro = nt.nodes.new("ShaderNodeTexNoise")
    noise_macro.inputs["Scale"].default_value = 0.85
    noise_macro.inputs["Detail"].default_value = 7.0
    noise_macro.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], noise_macro.inputs["Vector"])

    # Horizontal travertine sedimentary veining
    mp_vein = nt.nodes.new("ShaderNodeMapping")
    mp_vein.inputs["Scale"].default_value = (1.5, 1.5, 9.0)
    nt.links.new(geom.outputs["Position"], mp_vein.inputs["Vector"])
    noise_vein = nt.nodes.new("ShaderNodeTexNoise")
    noise_vein.inputs["Scale"].default_value = 2.6
    noise_vein.inputs["Detail"].default_value = 11.0
    noise_vein.inputs["Roughness"].default_value = 0.70
    noise_vein.inputs["Distortion"].default_value = 0.55
    nt.links.new(mp_vein.outputs["Vector"], noise_vein.inputs["Vector"])

    # Fine porous stone pits
    noise_fine = nt.nodes.new("ShaderNodeTexNoise")
    noise_fine.inputs["Scale"].default_value = 38.0
    noise_fine.inputs["Detail"].default_value = 8.0
    noise_fine.inputs["Roughness"].default_value = 0.75
    nt.links.new(geom.outputs["Position"], noise_fine.inputs["Vector"])

    # Blend macro + vein + subtle block tonal variation
    mix_f1 = nt.nodes.new("ShaderNodeMix")
    mix_f1.data_type = "FLOAT"
    mix_f1.inputs["Factor"].default_value = 0.45
    nt.links.new(noise_macro.outputs["Fac"], mix_f1.inputs["A"])
    nt.links.new(noise_vein.outputs["Fac"], mix_f1.inputs["B"])

    mix_f2 = nt.nodes.new("ShaderNodeMix")
    mix_f2.data_type = "FLOAT"
    mix_f2.inputs["Factor"].default_value = 0.22
    nt.links.new(mix_f1.outputs["Result"], mix_f2.inputs["A"])
    nt.links.new(vor_blk.outputs["Distance"], mix_f2.inputs["B"])

    # Calibrated realistic weathered limestone albedo with strong block-to-block realism
    ramp_stone = nt.nodes.new("ShaderNodeValToRGB")
    ramp_stone.color_ramp.elements[0].position = 0.20
    ramp_stone.color_ramp.elements[0].color = (0.31, 0.25, 0.19, 1.0)
    e_mid = ramp_stone.color_ramp.elements.new(0.54)
    e_mid.color = (0.53, 0.46, 0.37, 1.0)
    ramp_stone.color_ramp.elements[1].position = 0.84
    ramp_stone.color_ramp.elements[1].color = (0.69, 0.61, 0.50, 1.0)
    nt.links.new(mix_f2.outputs["Result"], ramp_stone.inputs["Fac"])

    # Ground-splash moisture & grime gradient near Z = 0..1.05m
    map_z = nt.nodes.new("ShaderNodeMapRange")
    map_z.clamp = True
    map_z.inputs["From Min"].default_value = 0.0
    map_z.inputs["From Max"].default_value = 1.05
    map_z.inputs["To Min"].default_value = 0.44
    map_z.inputs["To Max"].default_value = 0.0
    nt.links.new(sep.outputs["Z"], map_z.inputs["Value"])

    math_dirt = nt.nodes.new("ShaderNodeMath")
    math_dirt.operation = "MULTIPLY"
    nt.links.new(map_z.outputs["Result"], math_dirt.inputs[0])
    nt.links.new(noise_macro.outputs["Fac"], math_dirt.inputs[1])

    mix_dirt = nt.nodes.new("ShaderNodeMix")
    mix_dirt.data_type = "RGBA"
    mix_dirt.inputs["B"].default_value = (0.14, 0.12, 0.095, 1.0)
    nt.links.new(math_dirt.outputs["Value"], mix_dirt.inputs["Factor"])
    nt.links.new(ramp_stone.outputs["Color"], mix_dirt.inputs["A"])

    # Deep Ambient Occlusion mortar & corner grime
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.34
    ramp_ao = nt.nodes.new("ShaderNodeValToRGB")
    ramp_ao.color_ramp.elements[0].position = 0.15
    ramp_ao.color_ramp.elements[0].color = (0.20, 0.17, 0.14, 1.0)
    ramp_ao.color_ramp.elements[1].position = 0.85
    ramp_ao.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ramp_ao.inputs["Fac"])

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.80
    nt.links.new(mix_dirt.outputs["Result"], mix_ao.inputs["A"])
    nt.links.new(ramp_ao.outputs["Color"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["From Min"].default_value = 0.2
    map_r.inputs["From Max"].default_value = 0.8
    map_r.inputs["To Min"].default_value = 0.56
    map_r.inputs["To Max"].default_value = 0.88
    nt.links.new(noise_vein.outputs["Fac"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = 0.0

    # Micro-bevel + dual-scale limestone relief bump
    bevel = nt.nodes.new("ShaderNodeBevel")
    bevel.samples = 4
    bevel.inputs["Radius"].default_value = 0.008

    bump1 = nt.nodes.new("ShaderNodeBump")
    bump1.inputs["Strength"].default_value = 0.26
    bump1.inputs["Distance"].default_value = 0.010
    nt.links.new(noise_vein.outputs["Fac"], bump1.inputs["Height"])
    nt.links.new(bevel.outputs["Normal"], bump1.inputs["Normal"])

    bump2 = nt.nodes.new("ShaderNodeBump")
    bump2.inputs["Strength"].default_value = 0.18
    bump2.inputs["Distance"].default_value = 0.004
    nt.links.new(noise_fine.outputs["Fac"], bump2.inputs["Height"])
    nt.links.new(bump1.outputs["Normal"], bump2.inputs["Normal"])
    nt.links.new(bump2.outputs["Normal"], bsdf.inputs["Normal"])

    mat.diffuse_color = (0.62, 0.56, 0.46, 1.0)
    mats["Weathered_Travertine"] = mat

    # ------------------------------------------------------------------
    # 2. Travertine_Plinth — Slightly darker weathered base stone & mortar core
    # ------------------------------------------------------------------
    mat_d = mat.copy()
    mat_d.name = "Travertine_Plinth"
    nt_d = mat_d.node_tree
    for n in nt_d.nodes:
        if n.type == "VALTORGB" and len(n.color_ramp.elements) == 3:
            n.color_ramp.elements[0].color = (0.28, 0.23, 0.18, 1.0)
            n.color_ramp.elements[1].color = (0.44, 0.38, 0.31, 1.0)
            n.color_ramp.elements[2].color = (0.56, 0.50, 0.42, 1.0)
    mat_d.diffuse_color = (0.48, 0.42, 0.34, 1.0)
    mats["Travertine_Plinth"] = mat_d

    # ------------------------------------------------------------------
    # 3. Brushed_Sovereign_Gold — Rich aged burnished architectural gold/brass
    # ------------------------------------------------------------------
    mat, nt, bsdf = _new_mat("Brushed_Sovereign_Gold")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    mp_b = nt.nodes.new("ShaderNodeMapping")
    mp_b.inputs["Scale"].default_value = (18.0, 18.0, 2.5)
    nt.links.new(geom.outputs["Position"], mp_b.inputs["Vector"])
    noise_brush = nt.nodes.new("ShaderNodeTexNoise")
    noise_brush.inputs["Scale"].default_value = 6.5
    noise_brush.inputs["Detail"].default_value = 10.0
    noise_brush.inputs["Roughness"].default_value = 0.65
    nt.links.new(mp_b.outputs["Vector"], noise_brush.inputs["Vector"])

    noise_tarnish = nt.nodes.new("ShaderNodeTexNoise")
    noise_tarnish.inputs["Scale"].default_value = 1.8
    noise_tarnish.inputs["Detail"].default_value = 6.0
    nt.links.new(geom.outputs["Position"], noise_tarnish.inputs["Vector"])

    ramp_gold = nt.nodes.new("ShaderNodeValToRGB")
    ramp_gold.color_ramp.elements[0].position = 0.26
    ramp_gold.color_ramp.elements[0].color = (0.56, 0.34, 0.085, 1.0)
    ramp_gold.color_ramp.elements[1].position = 0.78
    ramp_gold.color_ramp.elements[1].color = (0.86, 0.59, 0.17, 1.0)
    nt.links.new(noise_tarnish.outputs["Fac"], ramp_gold.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.16
    ramp_ao = nt.nodes.new("ShaderNodeValToRGB")
    ramp_ao.color_ramp.elements[0].position = 0.18
    ramp_ao.color_ramp.elements[0].color = (0.16, 0.09, 0.025, 1.0)
    ramp_ao.color_ramp.elements[1].position = 0.82
    ramp_ao.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ramp_ao.inputs["Fac"])

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.82
    nt.links.new(ramp_gold.outputs["Color"], mix_ao.inputs["A"])
    nt.links.new(ramp_ao.outputs["Color"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.94
    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["From Min"].default_value = 0.2
    map_r.inputs["From Max"].default_value = 0.8
    map_r.inputs["To Min"].default_value = 0.18
    map_r.inputs["To Max"].default_value = 0.36
    nt.links.new(noise_brush.outputs["Fac"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])

    bevel = nt.nodes.new("ShaderNodeBevel")
    bevel.samples = 4
    bevel.inputs["Radius"].default_value = 0.004
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.055
    bump.inputs["Distance"].default_value = 0.002
    nt.links.new(noise_brush.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bevel.outputs["Normal"], bump.inputs["Normal"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    mat.diffuse_color = (0.78, 0.52, 0.14, 1.0)
    mats["Brushed_Sovereign_Gold"] = mat

    # ------------------------------------------------------------------
    # 4. Royal_Cobalt_Enamel — Deep regal lapis-cobalt architectural enamel
    # ------------------------------------------------------------------
    mat, nt, bsdf = _new_mat("Royal_Cobalt_Enamel")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    noise_enamel = nt.nodes.new("ShaderNodeTexNoise")
    noise_enamel.inputs["Scale"].default_value = 2.6
    noise_enamel.inputs["Detail"].default_value = 8.0
    noise_enamel.inputs["Roughness"].default_value = 0.62
    noise_enamel.inputs["Distortion"].default_value = 0.42
    nt.links.new(geom.outputs["Position"], noise_enamel.inputs["Vector"])

    # Deep rich navy-cobalt matching the concept art!
    ramp_blue = nt.nodes.new("ShaderNodeValToRGB")
    ramp_blue.color_ramp.elements[0].position = 0.22
    ramp_blue.color_ramp.elements[0].color = (0.008, 0.022, 0.095, 1.0)
    e_m = ramp_blue.color_ramp.elements.new(0.55)
    e_m.color = (0.018, 0.052, 0.21, 1.0)
    ramp_blue.color_ramp.elements[1].position = 0.85
    ramp_blue.color_ramp.elements[1].color = (0.042, 0.098, 0.34, 1.0)
    nt.links.new(noise_enamel.outputs["Fac"], ramp_blue.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.25
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.72
    nt.links.new(ramp_blue.outputs["Color"], mix_ao.inputs["A"])
    nt.links.new(ao.outputs["AO"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.38
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.50
        bsdf.inputs["Coat Roughness"].default_value = 0.20

    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["From Min"].default_value = 0.2
    map_r.inputs["From Max"].default_value = 0.8
    map_r.inputs["To Min"].default_value = 0.26
    map_r.inputs["To Max"].default_value = 0.48
    nt.links.new(noise_enamel.outputs["Fac"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])

    bevel = nt.nodes.new("ShaderNodeBevel")
    bevel.samples = 4
    bevel.inputs["Radius"].default_value = 0.005
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.003
    nt.links.new(noise_enamel.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bevel.outputs["Normal"], bump.inputs["Normal"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    mat.diffuse_color = (0.02, 0.06, 0.24, 1.0)
    mats["Royal_Cobalt_Enamel"] = mat

    # ------------------------------------------------------------------
    # 5. Anodized_Obsidian_Steel — Deep slate-charcoal armor, deck, caps, clamps
    # ------------------------------------------------------------------
    mat, nt, bsdf = _new_mat("Anodized_Obsidian_Steel")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    noise_steel = nt.nodes.new("ShaderNodeTexNoise")
    noise_steel.inputs["Scale"].default_value = 4.2
    noise_steel.inputs["Detail"].default_value = 8.0
    noise_steel.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], noise_steel.inputs["Vector"])

    ramp_s = nt.nodes.new("ShaderNodeValToRGB")
    ramp_s.color_ramp.elements[0].position = 0.25
    ramp_s.color_ramp.elements[0].color = (0.026, 0.029, 0.036, 1.0)
    ramp_s.color_ramp.elements[1].position = 0.80
    ramp_s.color_ramp.elements[1].color = (0.072, 0.076, 0.088, 1.0)
    nt.links.new(noise_steel.outputs["Fac"], ramp_s.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.20
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.68
    nt.links.new(ramp_s.outputs["Color"], mix_ao.inputs["A"])
    nt.links.new(ao.outputs["AO"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.78
    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["From Min"].default_value = 0.2
    map_r.inputs["From Max"].default_value = 0.8
    map_r.inputs["To Min"].default_value = 0.26
    map_r.inputs["To Max"].default_value = 0.48
    nt.links.new(noise_steel.outputs["Fac"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])

    bevel = nt.nodes.new("ShaderNodeBevel")
    bevel.samples = 4
    bevel.inputs["Radius"].default_value = 0.005
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.07
    bump.inputs["Distance"].default_value = 0.002
    nt.links.new(noise_steel.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bevel.outputs["Normal"], bump.inputs["Normal"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    mat.diffuse_color = (0.05, 0.055, 0.065, 1.0)
    mats["Anodized_Obsidian_Steel"] = mat

    # ------------------------------------------------------------------
    # 6. Dark_Bronze_Recess — Deep weathered dark bronze for mullions & grilles
    # ------------------------------------------------------------------
    mat, nt, bsdf = _new_mat("Dark_Bronze_Recess")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    noise_bz = nt.nodes.new("ShaderNodeTexNoise")
    noise_bz.inputs["Scale"].default_value = 7.0
    noise_bz.inputs["Detail"].default_value = 6.0
    nt.links.new(geom.outputs["Position"], noise_bz.inputs["Vector"])

    ramp_bz = nt.nodes.new("ShaderNodeValToRGB")
    ramp_bz.color_ramp.elements[0].color = (0.032, 0.025, 0.018, 1.0)
    ramp_bz.color_ramp.elements[1].color = (0.088, 0.068, 0.048, 1.0)
    nt.links.new(noise_bz.outputs["Fac"], ramp_bz.inputs["Fac"])
    nt.links.new(ramp_bz.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.84
    bsdf.inputs["Roughness"].default_value = 0.36

    bevel = nt.nodes.new("ShaderNodeBevel")
    bevel.samples = 4
    bevel.inputs["Radius"].default_value = 0.004
    nt.links.new(bevel.outputs["Normal"], bsdf.inputs["Normal"])

    mat.diffuse_color = (0.06, 0.048, 0.035, 1.0)
    mats["Dark_Bronze_Recess"] = mat

    # ------------------------------------------------------------------
    # 7. Blast_Door_Armor — Weathered dark charcoal-iron shutter slats
    # ------------------------------------------------------------------
    mat, nt, bsdf = _new_mat("Blast_Door_Armor")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    mp_h = nt.nodes.new("ShaderNodeMapping")
    mp_h.inputs["Scale"].default_value = (1.5, 1.5, 16.0)
    nt.links.new(geom.outputs["Position"], mp_h.inputs["Vector"])

    noise_slat = nt.nodes.new("ShaderNodeTexNoise")
    noise_slat.inputs["Scale"].default_value = 3.2
    noise_slat.inputs["Detail"].default_value = 9.0
    noise_slat.inputs["Roughness"].default_value = 0.72
    nt.links.new(mp_h.outputs["Vector"], noise_slat.inputs["Vector"])

    ramp_d = nt.nodes.new("ShaderNodeValToRGB")
    ramp_d.color_ramp.elements[0].position = 0.25
    ramp_d.color_ramp.elements[0].color = (0.048, 0.049, 0.053, 1.0)
    ramp_d.color_ramp.elements[1].position = 0.80
    ramp_d.color_ramp.elements[1].color = (0.105, 0.102, 0.098, 1.0)
    nt.links.new(noise_slat.outputs["Fac"], ramp_d.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.16
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.76
    nt.links.new(ramp_d.outputs["Color"], mix_ao.inputs["A"])
    nt.links.new(ao.outputs["AO"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.65
    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["To Min"].default_value = 0.36
    map_r.inputs["To Max"].default_value = 0.62
    nt.links.new(noise_slat.outputs["Fac"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])

    bevel = nt.nodes.new("ShaderNodeBevel")
    bevel.samples = 4
    bevel.inputs["Radius"].default_value = 0.005
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.10
    bump.inputs["Distance"].default_value = 0.003
    nt.links.new(noise_slat.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bevel.outputs["Normal"], bump.inputs["Normal"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    mat.diffuse_color = (0.08, 0.08, 0.085, 1.0)
    mats["Blast_Door_Armor"] = mat

    # ------------------------------------------------------------------
    # 8. Amber_Light_Flute — Rich fiery golden-amber glowing architectural flutes!
    # ------------------------------------------------------------------
    mat, nt, bsdf = _new_mat("Amber_Light_Flute")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.52

    ramp_em = nt.nodes.new("ShaderNodeValToRGB")
    ramp_em.color_ramp.elements[0].position = 0.0
    ramp_em.color_ramp.elements[0].color = (1.0, 0.62, 0.12, 1.0)
    e_mid = ramp_em.color_ramp.elements.new(0.42)
    e_mid.color = (1.0, 0.36, 0.025, 1.0)
    ramp_em.color_ramp.elements[1].position = 1.0
    ramp_em.color_ramp.elements[1].color = (0.78, 0.16, 0.005, 1.0)
    nt.links.new(lw.outputs["Facing"], ramp_em.inputs["Fac"])

    nt.links.new(ramp_em.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(ramp_em.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 24.0
    bsdf.inputs["Roughness"].default_value = 0.14

    mat.diffuse_color = (1.0, 0.55, 0.10, 1.0)
    mats["Amber_Light_Flute"] = mat

    mat_soft = mat.copy()
    mat_soft.name = "Amber_Interior_Glow"
    _get_bsdf(mat_soft).inputs["Emission Strength"].default_value = 18.0
    mats["Amber_Interior_Glow"] = mat_soft

    # ------------------------------------------------------------------
    # 9. Cupola_Tinted_Glass — Realistic dark smoked architectural glazing
    # ------------------------------------------------------------------
    mat = bpy.data.materials.new("Cupola_Tinted_Glass")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.inputs["Color"].default_value = (0.36, 0.34, 0.30, 1.0)
    gloss = nt.nodes.new("ShaderNodeBsdfGlossy")
    gloss.inputs["Color"].default_value = (0.76, 0.84, 0.96, 1.0)
    gloss.inputs["Roughness"].default_value = 0.04

    fresnel = nt.nodes.new("ShaderNodeLayerWeight")
    fresnel.inputs["Blend"].default_value = 0.30
    map_f = nt.nodes.new("ShaderNodeMapRange")
    map_f.clamp = True
    map_f.inputs["From Min"].default_value = 0.0
    map_f.inputs["From Max"].default_value = 1.0
    map_f.inputs["To Min"].default_value = 0.14
    map_f.inputs["To Max"].default_value = 0.72
    nt.links.new(fresnel.outputs["Facing"], map_f.inputs["Value"])

    nt.links.new(map_f.outputs["Result"], mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(gloss.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    mat.diffuse_color = (0.14, 0.18, 0.24, 0.45)
    mats["Cupola_Tinted_Glass"] = mat

    # ------------------------------------------------------------------
    # 10. Interior_Dark — Deep matte shadow backing
    # ------------------------------------------------------------------
    mat, nt, bsdf = _new_mat("Interior_Dark")
    bsdf.inputs["Base Color"].default_value = (0.016, 0.018, 0.022, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.88
    bsdf.inputs["Metallic"].default_value = 0.20
    mat.diffuse_color = (0.02, 0.02, 0.025, 1.0)
    mats["Interior_Dark"] = mat

    # ------------------------------------------------------------------
    # 11. Crate_Ivory & Crate_Gunmetal
    # ------------------------------------------------------------------
    mat, nt, bsdf = _new_mat("Crate_Ivory")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    n_cr = nt.nodes.new("ShaderNodeTexNoise")
    n_cr.inputs["Scale"].default_value = 8.0
    n_cr.inputs["Detail"].default_value = 7.0
    nt.links.new(geom.outputs["Position"], n_cr.inputs["Vector"])
    r_cr = nt.nodes.new("ShaderNodeValToRGB")
    r_cr.color_ramp.elements[0].color = (0.34, 0.31, 0.26, 1.0)
    r_cr.color_ramp.elements[1].color = (0.55, 0.50, 0.43, 1.0)
    nt.links.new(n_cr.outputs["Fac"], r_cr.inputs["Fac"])
    nt.links.new(r_cr.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.22
    bsdf.inputs["Roughness"].default_value = 0.48
    bev = nt.nodes.new("ShaderNodeBevel")
    bev.inputs["Radius"].default_value = 0.005
    nt.links.new(bev.outputs["Normal"], bsdf.inputs["Normal"])
    mat.diffuse_color = (0.48, 0.44, 0.37, 1.0)
    mats["Crate_Ivory"] = mat

    mat, nt, bsdf = _new_mat("Crate_Gunmetal")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    n_cg = nt.nodes.new("ShaderNodeTexNoise")
    n_cg.inputs["Scale"].default_value = 9.0
    n_cg.inputs["Detail"].default_value = 7.0
    nt.links.new(geom.outputs["Position"], n_cg.inputs["Vector"])
    r_cg = nt.nodes.new("ShaderNodeValToRGB")
    r_cg.color_ramp.elements[0].color = (0.065, 0.072, 0.084, 1.0)
    r_cg.color_ramp.elements[1].color = (0.14, 0.15, 0.17, 1.0)
    nt.links.new(n_cg.outputs["Fac"], r_cg.inputs["Fac"])
    nt.links.new(r_cg.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.65
    bsdf.inputs["Roughness"].default_value = 0.42
    bev = nt.nodes.new("ShaderNodeBevel")
    bev.inputs["Radius"].default_value = 0.005
    nt.links.new(bev.outputs["Normal"], bsdf.inputs["Normal"])
    mat.diffuse_color = (0.10, 0.11, 0.13, 1.0)
    mats["Crate_Gunmetal"] = mat

    # ------------------------------------------------------------------
    # 12. Courtyard_Stone_Tiles — Rich weathered dark plaza pavers catching warm amber reflections!
    # ------------------------------------------------------------------
    mat, nt, bsdf = _new_mat("Courtyard_Stone_Tiles")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = 1.15
    brick.inputs["Mortar Size"].default_value = 0.020
    brick.inputs["Mortar Smooth"].default_value = 0.15
    brick.inputs["Bias"].default_value = 0.0
    brick.inputs["Brick Width"].default_value = 0.85
    brick.inputs["Row Height"].default_value = 0.85
    brick.inputs["Color1"].default_value = (0.095, 0.088, 0.078, 1.0)
    brick.inputs["Color2"].default_value = (0.155, 0.142, 0.124, 1.0)
    brick.inputs["Mortar"].default_value = (0.025, 0.022, 0.020, 1.0)
    nt.links.new(geom.outputs["Position"], brick.inputs["Vector"])

    noise_g = nt.nodes.new("ShaderNodeTexNoise")
    noise_g.inputs["Scale"].default_value = 1.2
    noise_g.inputs["Detail"].default_value = 9.0
    noise_g.inputs["Roughness"].default_value = 0.68
    nt.links.new(geom.outputs["Position"], noise_g.inputs["Vector"])

    mix_gc = nt.nodes.new("ShaderNodeMix")
    mix_gc.data_type = "RGBA"
    mix_gc.blend_type = "OVERLAY"
    mix_gc.inputs["Factor"].default_value = 0.42
    nt.links.new(brick.outputs["Color"], mix_gc.inputs["A"])
    nt.links.new(noise_g.outputs["Color"], mix_gc.inputs["B"])
    nt.links.new(mix_gc.outputs["Result"], bsdf.inputs["Base Color"])

    # Polished stone / morning-dew sheen so vertical amber light flutes shimmer across the courtyard!
    map_gr = nt.nodes.new("ShaderNodeMapRange")
    map_gr.clamp = True
    map_gr.inputs["From Min"].default_value = 0.25
    map_gr.inputs["From Max"].default_value = 0.78
    map_gr.inputs["To Min"].default_value = 0.12
    map_gr.inputs["To Max"].default_value = 0.44
    nt.links.new(noise_g.outputs["Fac"], map_gr.inputs["Value"])
    nt.links.new(map_gr.outputs["Result"], bsdf.inputs["Roughness"])
    bsdf.inputs["Specular IOR Level"].default_value = 0.68

    bump_tile = nt.nodes.new("ShaderNodeBump")
    bump_tile.inputs["Strength"].default_value = 0.35
    bump_tile.inputs["Distance"].default_value = 0.015
    nt.links.new(brick.outputs["Fac"], bump_tile.inputs["Height"])

    bump_grain = nt.nodes.new("ShaderNodeBump")
    bump_grain.inputs["Strength"].default_value = 0.14
    bump_grain.inputs["Distance"].default_value = 0.005
    nt.links.new(noise_g.outputs["Fac"], bump_grain.inputs["Height"])
    nt.links.new(bump_tile.outputs["Normal"], bump_grain.inputs["Normal"])
    nt.links.new(bump_grain.outputs["Normal"], bsdf.inputs["Normal"])

    mat.diffuse_color = (0.14, 0.13, 0.12, 1.0)
    mats["Courtyard_Stone_Tiles"] = mat

    return mats


def build_stage_and_cameras(mats: dict[str, bpy.types.Material]) -> None:
    """Create weathered stone courtyard apron and hero camera framing the ENTIRE Keep cleanly."""
    stage_col = ensure_collection("Environment_Stage")

    # Wide stone courtyard apron (80m x 80m) so horizon feels monumental
    bpy.ops.mesh.primitive_plane_add(size=80.0, location=(0.0, 0.0, 0.0))
    ground = bpy.context.active_object
    ground.name = "Courtyard_Plaza"
    for col in list(ground.users_collection):
        col.objects.unlink(ground)
    stage_col.objects.link(ground)
    ground.data.materials.append(mats["Courtyard_Stone_Tiles"])

    # Hero Camera matching concept art 3/4 front-right architectural angle — monumental, full courtyard reflections!
    cam_data = bpy.data.cameras.new("Hero_Camera")
    cam_data.lens = 48.0
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.1
    cam_data.clip_end = 500.0
    cam_obj = bpy.data.objects.new("Hero_Camera", cam_data)
    stage_col.objects.link(cam_obj)

    cam_pos = Vector((10.8, -21.8, 7.9))
    target = Vector((0.20, 0.0, 3.25))
    direction = target - cam_pos
    cam_obj.location = cam_pos
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam_obj

    # Subtle distant citadel platform perimeter railing (matches concept art background edge!)
    from geom_utils import PartBuilder
    pb_rail = PartBuilder("Courtyard_Perimeter_Rail")
    edge = 17.5
    for side in range(4):
        import math as _m
        from mathutils import Matrix as _M
        rot = _M.Rotation(side * _m.pi * 0.5, 4, "Z")
        # Low concrete curb + twin dark steel horizontal guardrails + vertical stanchions
        pb_rail.add_box(rot @ Vector((0.0, edge, 0.12)), (edge * 2.0, 0.28, 0.24), "Travertine_Plinth", rot=rot, bevel=0.01)
        pb_rail.add_box(rot @ Vector((0.0, edge, 1.05)), (edge * 2.0, 0.06, 0.06), "Anodized_Obsidian_Steel", rot=rot, bevel=0.005)
        pb_rail.add_box(rot @ Vector((0.0, edge, 0.62)), (edge * 2.0, 0.04, 0.04), "Anodized_Obsidian_Steel", rot=rot, bevel=0.004)
        for k in range(-8, 9):
            pb_rail.add_box(rot @ Vector((k * 2.1, edge, 0.64)), (0.055, 0.055, 0.86), "Anodized_Obsidian_Steel", rot=rot, bevel=0.004)
    pb_rail.build_object(mats, stage_col)

    # Set active 3D viewport to look nicely from hero angle
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            space = area.spaces.active
            space.clip_end = 500.0
            rv3d = space.region_3d
            if rv3d:
                rv3d.view_location = target
                rv3d.view_distance = 22.5
                rv3d.view_rotation = direction.to_track_quat("-Z", "Y")
