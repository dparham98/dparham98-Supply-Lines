"""Photorealistic Cyborg Foundry — Overcast Sunset Industrial Stage & Multi-Scale PBR Shaders."""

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


def _new_mat(name: str) -> tuple[bpy.types.Material, bpy.types.NodeTree, bpy.types.ShaderNode]:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    return mat, nt, bsdf


def _weathered_pbr(
    name: str,
    c0: tuple[float, float, float],
    c1: tuple[float, float, float],
    c2: tuple[float, float, float],
    metallic: float,
    r_min: float,
    r_max: float,
    scale: float = 2.6,
    bump_str: float = 0.14,
    bevel_r: float = 0.006,
    ao_dist: float = 0.28,
    ao_fac: float = 0.78,
) -> bpy.types.Material:
    mat, nt, bsdf = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = scale
    n1.inputs["Detail"].default_value = 9.0
    n1.inputs["Roughness"].default_value = 0.70
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])

    n2 = nt.nodes.new("ShaderNodeTexNoise")
    n2.inputs["Scale"].default_value = scale * 10.0
    n2.inputs["Detail"].default_value = 8.0
    n2.inputs["Roughness"].default_value = 0.74
    nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.22
    ramp.color_ramp.elements[0].color = (*c0, 1.0)
    em = ramp.color_ramp.elements.new(0.54)
    em.color = (*c1, 1.0)
    ramp.color_ramp.elements[1].position = 0.86
    ramp.color_ramp.elements[1].color = (*c2, 1.0)
    nt.links.new(n1.outputs["Fac"], ramp.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = ao_dist
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = ao_fac
    nt.links.new(ramp.outputs["Color"], mix_ao.inputs["A"])
    nt.links.new(ao.outputs["AO"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = metallic
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = r_min
    mr.inputs["To Max"].default_value = r_max
    nt.links.new(n1.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    bev = nt.nodes.new("ShaderNodeBevel")
    bev.samples = 4
    bev.inputs["Radius"].default_value = bevel_r
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = bump_str
    bmp.inputs["Distance"].default_value = 0.004
    nt.links.new(n2.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bev.outputs["Normal"], bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    mat.diffuse_color = (*c1, 1.0)
    return mat


def _emissive_mat(name: str, col: tuple[float, float, float], strength: float) -> bpy.types.Material:
    mat, nt, bsdf = _new_mat(name)
    bsdf.inputs["Base Color"].default_value = (*col, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.14
    bsdf.inputs["Emission Color"].default_value = (*col, 1.0)
    bsdf.inputs["Emission Strength"].default_value = strength
    mat.diffuse_color = (*col, 1.0)
    return mat


def configure_render_and_world() -> None:
    """Configure Cycles GPU (OptiX), AgX Medium High Contrast, optical glare & overcast dusk sky."""
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.render.fps = 24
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
        scene.cycles.sample_clamp_indirect = 10.0

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    scene.view_settings.exposure = -1.10
    scene.view_settings.gamma = 1.0

    # Optical fog glow so the molten iron cauldron, glowing slabs & electric arcs radiate real foundry heat!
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

    # Overcast industrial storm sky with warm golden horizon rim (cohesive with Temple of Science & Depot)
    world = scene.world or bpy.data.worlds.new("FoundryWorld")
    scene.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    out = wnt.nodes.new("ShaderNodeOutputWorld")
    bg = wnt.nodes.new("ShaderNodeBackground")

    sky = wnt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "NISHITA"
    sky.sun_disc = True
    sky.sun_size = math.radians(3.4)
    sky.sun_intensity = 0.36
    sky.sun_elevation = math.radians(12.0)
    sky.sun_rotation = math.radians(52.0)
    sky.air_density = 1.5
    sky.dust_density = 2.4

    tc = wnt.nodes.new("ShaderNodeTexCoord")
    mp = wnt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.6, 1.6, 4.4)
    wnt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nc = wnt.nodes.new("ShaderNodeTexNoise")
    nc.inputs["Scale"].default_value = 3.1
    nc.inputs["Detail"].default_value = 9.0
    nc.inputs["Roughness"].default_value = 0.65
    nc.inputs["Distortion"].default_value = 0.45
    wnt.links.new(mp.outputs["Vector"], nc.inputs["Vector"])

    rc = wnt.nodes.new("ShaderNodeValToRGB")
    rc.color_ramp.elements[0].position = 0.25
    rc.color_ramp.elements[0].color = (0.08, 0.095, 0.125, 1.0)
    em = rc.color_ramp.elements.new(0.58)
    em.color = (0.22, 0.24, 0.28, 1.0)
    rc.color_ramp.elements[1].position = 0.86
    rc.color_ramp.elements[1].color = (0.54, 0.51, 0.48, 1.0)
    wnt.links.new(nc.outputs["Fac"], rc.inputs["Fac"])

    mix = wnt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["Factor"].default_value = 0.68
    wnt.links.new(sky.outputs["Color"], mix.inputs["A"])
    wnt.links.new(rc.outputs["Color"], mix.inputs["B"])

    bg.inputs["Strength"].default_value = 1.25
    wnt.links.new(mix.outputs["Result"], bg.inputs["Color"])
    wnt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def build_material_library() -> dict[str, bpy.types.Material]:
    """Create rich multi-scale industrial smelter PBR shaders matching Temple of Science & Depot."""
    mats: dict[str, bpy.types.Material] = {
        "Weathered_Concrete": _weathered_pbr(
            "Weathered_Concrete",
            (0.10, 0.098, 0.092), (0.205, 0.198, 0.185), (0.32, 0.308, 0.286),
            metallic=0.0, r_min=0.52, r_max=0.90, scale=1.8, bump_str=0.22, bevel_r=0.008,
        ),
        "Concrete_Soot": _weathered_pbr(
            "Concrete_Soot",
            (0.055, 0.054, 0.052), (0.115, 0.112, 0.105), (0.185, 0.178, 0.168),
            metallic=0.04, r_min=0.46, r_max=0.86, scale=2.2, bump_str=0.20, bevel_r=0.006,
        ),
        "Olive_Armor": _weathered_pbr(
            "Olive_Armor",
            (0.036, 0.044, 0.036), (0.090, 0.104, 0.080), (0.165, 0.172, 0.135),
            metallic=0.76, r_min=0.26, r_max=0.56, scale=2.6, bump_str=0.14, bevel_r=0.005,
        ),
        "Riveted_Gunmetal": _weathered_pbr(
            "Riveted_Gunmetal",
            (0.035, 0.038, 0.042), (0.085, 0.088, 0.092), (0.150, 0.152, 0.155),
            metallic=0.86, r_min=0.24, r_max=0.52, scale=3.2, bump_str=0.10, bevel_r=0.005,
        ),
        "Burnished_Steel": _weathered_pbr(
            "Burnished_Steel",
            (0.24, 0.25, 0.26), (0.44, 0.46, 0.48), (0.64, 0.66, 0.68),
            metallic=0.94, r_min=0.18, r_max=0.38, scale=4.0, bump_str=0.06, bevel_r=0.004, ao_fac=0.58,
        ),
        "Aged_Bronze_Conduit": _weathered_pbr(
            "Aged_Bronze_Conduit",
            (0.16, 0.092, 0.044), (0.36, 0.22, 0.105), (0.54, 0.34, 0.165),
            metallic=0.92, r_min=0.20, r_max=0.44, scale=3.8, bump_str=0.08, bevel_r=0.004,
        ),
        "Rust_Oxide_Iron": _weathered_pbr(
            "Rust_Oxide_Iron",
            (0.085, 0.040, 0.022), (0.185, 0.082, 0.040), (0.31, 0.138, 0.062),
            metallic=0.56, r_min=0.46, r_max=0.82, scale=4.2, bump_str=0.18, bevel_r=0.005,
        ),
        "Hydraulic_Chrome": _weathered_pbr(
            "Hydraulic_Chrome",
            (0.70, 0.72, 0.75), (0.80, 0.82, 0.85), (0.88, 0.90, 0.92),
            metallic=0.98, r_min=0.08, r_max=0.16, scale=6.0, bump_str=0.02, bevel_r=0.003, ao_fac=0.35,
        ),
        "Glazed_Ceramic": _weathered_pbr(
            "Glazed_Ceramic",
            (0.46, 0.44, 0.40), (0.68, 0.66, 0.60), (0.84, 0.82, 0.76),
            metallic=0.0, r_min=0.10, r_max=0.24, scale=4.5, bump_str=0.04, bevel_r=0.004, ao_fac=0.62,
        ),
        "team_color": _weathered_pbr(
            "team_color",
            (0.045, 0.008, 0.006), (0.175, 0.020, 0.014), (0.30, 0.036, 0.022),
            metallic=0.44, r_min=0.30, r_max=0.64, scale=3.2, bump_str=0.14, bevel_r=0.004, ao_fac=0.82,
        ),
        "Black_Faction_Emblem": _weathered_pbr(
            "Black_Faction_Emblem",
            (0.012, 0.012, 0.014), (0.022, 0.022, 0.025), (0.042, 0.042, 0.045),
            metallic=0.62, r_min=0.28, r_max=0.46, scale=4.0, bump_str=0.06, bevel_r=0.004, ao_fac=0.50,
        ),
        "Slag_Crust": _weathered_pbr(
            "Slag_Crust",
            (0.018, 0.015, 0.014), (0.042, 0.036, 0.034), (0.085, 0.070, 0.058),
            metallic=0.35, r_min=0.68, r_max=0.94, scale=7.5, bump_str=0.28, bevel_r=0.004,
        ),
    }

    # Hazard_Stripes — crisp 45-deg weathered yellow-black industrial curbing!
    mat, nt, bsdf = _new_mat("Hazard_Stripes")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(45.0))
    mp.inputs["Scale"].default_value = (3.6, 3.6, 3.6)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type = "BANDS"
    wv.bands_direction = "X"
    wv.wave_profile = "SAW"
    wv.inputs["Scale"].default_value = 1.25
    nt.links.new(mp.outputs["Vector"], wv.inputs["Vector"])
    rh = nt.nodes.new("ShaderNodeValToRGB")
    rh.color_ramp.interpolation = "CONSTANT"
    rh.color_ramp.elements[0].position = 0.0
    rh.color_ramp.elements[0].color = (0.030, 0.030, 0.028, 1.0)
    rh.color_ramp.elements[1].position = 0.50
    rh.color_ramp.elements[1].color = (0.60, 0.42, 0.042, 1.0)
    nt.links.new(wv.outputs["Fac"], rh.inputs["Fac"])
    nt.links.new(rh.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.22
    bsdf.inputs["Roughness"].default_value = 0.48
    mat.diffuse_color = (0.55, 0.38, 0.05, 1.0)
    mats["Hazard_Stripes"] = mat

    # Molten_Iron_Bath — churning procedural blackbody liquid iron with bright yellow-white eddies & cooling crust veins!
    mat, nt, bsdf = _new_mat("Molten_Iron_Bath")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n_m = nt.nodes.new("ShaderNodeTexNoise")
    n_m.inputs["Scale"].default_value = 4.2
    n_m.inputs["Detail"].default_value = 9.0
    n_m.inputs["Roughness"].default_value = 0.65
    n_m.inputs["Distortion"].default_value = 1.25
    nt.links.new(tc.outputs["Object"], n_m.inputs["Vector"])

    r_m = nt.nodes.new("ShaderNodeValToRGB")
    r_m.color_ramp.elements[0].position = 0.18
    r_m.color_ramp.elements[0].color = (0.09, 0.006, 0.001, 1.0)
    e1 = r_m.color_ramp.elements.new(0.48)
    e1.color = (0.78, 0.065, 0.003, 1.0)
    e2 = r_m.color_ramp.elements.new(0.76)
    e2.color = (1.0, 0.30, 0.012, 1.0)
    r_m.color_ramp.elements[3].position = 0.94
    r_m.color_ramp.elements[3].color = (1.0, 0.70, 0.14, 1.0)
    nt.links.new(n_m.outputs["Fac"], r_m.inputs["Fac"])
    nt.links.new(r_m.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(r_m.outputs["Color"], bsdf.inputs["Emission Color"])

    mr_em = nt.nodes.new("ShaderNodeMapRange")
    mr_em.inputs["From Min"].default_value = 0.18
    mr_em.inputs["From Max"].default_value = 0.94
    mr_em.inputs["To Min"].default_value = 1.0
    mr_em.inputs["To Max"].default_value = 12.0
    nt.links.new(n_m.outputs["Fac"], mr_em.inputs["Value"])
    nt.links.new(mr_em.outputs["Result"], bsdf.inputs["Emission Strength"])
    bsdf.inputs["Roughness"].default_value = 0.25
    mat.diffuse_color = (1.0, 0.35, 0.03, 1.0)
    mats["Molten_Iron_Bath"] = mat

    # Glowing Freshly Cast Slab Steel (hot glowing core cooling at edges!)
    mat, nt, bsdf = _new_mat("Hot_Cast_Slab")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n_s = nt.nodes.new("ShaderNodeTexNoise")
    n_s.inputs["Scale"].default_value = 6.0
    n_s.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], n_s.inputs["Vector"])
    r_s = nt.nodes.new("ShaderNodeValToRGB")
    r_s.color_ramp.elements[0].position = 0.25
    r_s.color_ramp.elements[0].color = (0.35, 0.03, 0.004, 1.0)
    r_s.color_ramp.elements[1].position = 0.78
    r_s.color_ramp.elements[1].color = (1.0, 0.42, 0.03, 1.0)
    nt.links.new(n_s.outputs["Fac"], r_s.inputs["Fac"])
    nt.links.new(r_s.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(r_s.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 8.5
    bsdf.inputs["Metallic"].default_value = 0.55
    bsdf.inputs["Roughness"].default_value = 0.38
    mat.diffuse_color = (0.95, 0.28, 0.02, 1.0)
    mats["Hot_Cast_Slab"] = mat

    # Emissive Optics, Furnace Louvers & Electric Arcs
    mats["Furnace_Amber"] = _emissive_mat("Furnace_Amber", (1.0, 0.42, 0.04), 11.0)
    mats["Crimson_Optic"] = _emissive_mat("Crimson_Optic", (0.95, 0.025, 0.012), 6.2)
    mats["Arc_Electric_Spark"] = _emissive_mat("Arc_Electric_Spark", (1.0, 0.72, 0.22), 24.0)

    # Subtle translucent dark heat-exhaust wisp for `smoke_1..9` contract nodes (never big white balls!)
    mat, nt, bsdf = _new_mat("Exhaust_Wisp")
    bsdf.inputs["Base Color"].default_value = (0.08, 0.08, 0.085, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.96
    bsdf.inputs["Alpha"].default_value = 0.16
    mat.blend_method = "BLEND"
    mat.diffuse_color = (0.08, 0.08, 0.085, 0.16)
    mats["Exhaust_Wisp"] = mat

    # Wet concrete lookdev apron
    mat, nt, bsdf = _new_mat("Stage_Wet_Apron")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    n_p = nt.nodes.new("ShaderNodeTexNoise")
    n_p.inputs["Scale"].default_value = 0.38
    n_p.inputs["Detail"].default_value = 9.0
    nt.links.new(geom.outputs["Position"], n_p.inputs["Vector"])
    n_g = nt.nodes.new("ShaderNodeTexNoise")
    n_g.inputs["Scale"].default_value = 7.0
    n_g.inputs["Detail"].default_value = 8.0
    nt.links.new(geom.outputs["Position"], n_g.inputs["Vector"])
    rc = nt.nodes.new("ShaderNodeValToRGB")
    rc.color_ramp.elements[0].position = 0.25
    rc.color_ramp.elements[0].color = (0.045, 0.047, 0.050, 1.0)
    rc.color_ramp.elements[1].position = 0.78
    rc.color_ramp.elements[1].color = (0.145, 0.142, 0.136, 1.0)
    nt.links.new(n_p.outputs["Fac"], rc.inputs["Fac"])
    nt.links.new(rc.outputs["Color"], bsdf.inputs["Base Color"])
    rr = nt.nodes.new("ShaderNodeValToRGB")
    rr.color_ramp.elements[0].position = 0.36
    rr.color_ramp.elements[0].color = (0.06, 0.06, 0.06, 1.0)
    rr.color_ramp.elements[1].position = 0.54
    rr.color_ramp.elements[1].color = (0.68, 0.68, 0.68, 1.0)
    nt.links.new(n_p.outputs["Fac"], rr.inputs["Fac"])
    nt.links.new(rr.outputs["Color"], bsdf.inputs["Roughness"])
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.12
    bmp.inputs["Distance"].default_value = 0.008
    nt.links.new(n_g.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    mat.diffuse_color = (0.11, 0.11, 0.11, 1.0)
    mats["Stage_Wet_Apron"] = mat

    return mats


def _point_at(obj: bpy.types.Object, tgt: Vector) -> None:
    obj.rotation_euler = (tgt - obj.location).to_track_quat("-Z", "Y").to_euler()


def build_lookdev_stage(mats: dict[str, bpy.types.Material]) -> bpy.types.Collection:
    """Create rain-slicked industrial pad, dramatic lighting & hero cameras (outside `foundry` collection)."""
    stage = ensure_collection("Environment_Stage")

    bpy.ops.mesh.primitive_plane_add(size=70.0, location=(0.0, 0.0, -0.004))
    pad = bpy.context.active_object
    pad.name = "Foundry_Wet_Apron"
    pad.data.materials.append(mats["Stage_Wet_Apron"])
    for c in list(pad.users_collection):
        c.objects.unlink(pad)
    stage.objects.link(pad)

    # Golden sunset key sun + cool overcast rim + warm crucible glow uplight!
    sun_d = bpy.data.lights.new("Foundry_Sun_Key", type="SUN")
    sun_d.energy = 2.8
    sun_d.color = (1.0, 0.84, 0.68)
    sun_d.angle = math.radians(2.8)
    sun = bpy.data.objects.new("Foundry_Sun_Key", sun_d)
    sun.location = (10.0, -11.0, 9.0)
    _point_at(sun, Vector((0.0, 0.0, 1.6)))
    stage.objects.link(sun)

    rim_d = bpy.data.lights.new("Foundry_Storm_Rim", type="AREA")
    rim_d.energy = 850.0
    rim_d.color = (0.64, 0.78, 1.0)
    rim_d.size = 8.0
    rim = bpy.data.objects.new("Foundry_Storm_Rim", rim_d)
    rim.location = (-9.0, 8.0, 7.5)
    _point_at(rim, Vector((0.0, 0.0, 1.8)))
    stage.objects.link(rim)

    # Warm orange molten cauldron bounce light illuminating the underside of the 3 cybernetic arms!
    caul_d = bpy.data.lights.new("Crucible_Molten_Glow", type="POINT")
    caul_d.energy = 260.0
    caul_d.color = (1.0, 0.36, 0.05)
    caul_d.shadow_soft_size = 0.65
    caul = bpy.data.objects.new("Crucible_Molten_Glow", caul_d)
    caul.location = Vector((0.34, -0.18, 1.85))
    stage.objects.link(caul)

    # Hero 3/4 Camera + Top-Down RTS Camera + Close-up Crucible/Arm Camera
    cam_specs = [
        ("Hero_Camera", (9.2, -10.8, 7.2), (-0.1, 0.1, 2.05), 40.0),
        ("RTS_Top_Camera", (0.0, -7.8, 11.2), (0.0, 0.0, 1.1), 40.0),
        ("Arm_Closeup_Camera", (4.2, -4.8, 3.4), (0.24, -0.14, 1.65), 46.0),
    ]
    for cname, cloc, ctgt, lens in cam_specs:
        cd = bpy.data.cameras.new(cname)
        cd.lens = lens
        cd.clip_start = 0.05
        cd.clip_end = 250.0
        cam = bpy.data.objects.new(cname, cd)
        cam.location = Vector(cloc)
        _point_at(cam, Vector(ctgt))
        stage.objects.link(cam)
        if cname == "Hero_Camera":
            bpy.context.scene.camera = cam

    return stage
