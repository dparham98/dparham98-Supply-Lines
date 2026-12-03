"""Shared painterly texture baking pipeline for Supply Lines units and buildings.

Non-destructive: call bake_model(...) inside export_*.py right before glTF export so
the source .blend remains an editable multi-material model while the game GLB receives:
- One packed sRGB JPEG albedo atlas (painted_albedo)
- One packed half-res Non-Color PNG ORM map (painted_orm: R=AO, G=Roughness, B=Metallic)
- One packed Non-Color JPEG tangent normal map (painted_normal, up to 512 px)
- One unified glTF PBR material (<prefix>_painted_pbr), preserving team_color,
  team_color_shadow, alpha/transparent, and emissive materials as separate slots.
"""

import math
import os
from pathlib import Path
import struct
import tempfile
import zlib

import colorsys
import bpy
import bmesh
from mathutils import Vector
import numpy as np


# ---------------------------------------------------------------------------
# Pure-NumPy PNG Writer & Seamless Painterly Brush Generators
# ---------------------------------------------------------------------------
def _write_png_rgb_or_l(path: Path, arr_u8: np.ndarray) -> None:
    """Write an 8-bit grayscale (H,W) or RGB(A) PNG cleanly with PNG Sub row filtering."""
    arr_u8 = np.ascontiguousarray(arr_u8, dtype=np.uint8)
    if arr_u8.ndim == 2:
        h, w = arr_u8.shape
        color_type = 0
        bpp = 1
        rows_u8 = arr_u8
    elif arr_u8.ndim == 3 and arr_u8.shape[2] == 3:
        h, w, _ = arr_u8.shape
        color_type = 2
        bpp = 3
        rows_u8 = arr_u8
    elif arr_u8.ndim == 3 and arr_u8.shape[2] == 4:
        h, w, _ = arr_u8.shape
        color_type = 6
        bpp = 4
        rows_u8 = arr_u8
    else:
        raise ValueError(f"Unsupported PNG array shape: {arr_u8.shape}")

    flat = rows_u8.reshape(h, w * bpp)
    sub = flat.copy()
    sub[:, bpp:] = ((flat[:, bpp:].astype(np.int16) - flat[:, :-bpp].astype(np.int16)) & 0xFF).astype(np.uint8)
    filtered = np.empty((h, 1 + w * bpp), dtype=np.uint8)
    filtered[:, 0] = 1  # PNG filter type 1 = Sub
    filtered[:, 1:] = sub
    raw = filtered.tobytes()

    def _chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">2I5B", w, h, 8, color_type, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", zlib.compress(raw, 9)) + _chunk(b"IEND", b"")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)


def _periodic_smooth_wave(size: int, seed: int, max_freq: int = 4) -> np.ndarray:
    """Smooth tileable multi-octave sinusoidal field normalized to [-1, 1]."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) * (2.0 * math.pi / size)
    acc = np.zeros((size, size), dtype=np.float32)
    weight_sum = 0.0
    for fx in range(1, max_freq + 1):
        for fy in range(1, max_freq + 1):
            amp = 1.0 / math.hypot(fx, fy)
            phase = rng.uniform(0.0, 2.0 * math.pi)
            sgn = -1.0 if rng.random() < 0.5 else 1.0
            acc += amp * np.sin(fx * xx + sgn * fy * yy + phase)
            weight_sum += amp
    acc /= max(weight_sum, 1e-5)
    acc = acc / max(float(np.std(acc)) * 2.1, 1e-4)
    return np.clip(acc, -1.0, 1.0)


def _periodic_dab_field(
    size: int,
    seed: int,
    count: int,
    rx_range: tuple[float, float],
    ry_range: tuple[float, float],
    angle_base: float,
    angle_jitter: float,
    edge_sharpness: float = 1.6,
    wave_weight: float = 0.22,
    taper_power: float = 1.3,
) -> np.ndarray:
    """Generate a seamless tileable tapered painterly brush field in [0.03, 0.97]."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    half = size * 0.5

    weight_acc = np.full((size, size), 0.28, dtype=np.float32)
    val_acc = np.full((size, size), 0.5 * 0.28, dtype=np.float32)

    batch = 32
    for start in range(0, count, batch):
        n = min(batch, count - start)
        cx = rng.uniform(0.0, size, n).astype(np.float32)[:, None, None]
        cy = rng.uniform(0.0, size, n).astype(np.float32)[:, None, None]
        rx = rng.uniform(rx_range[0], rx_range[1], n).astype(np.float32)[:, None, None]
        ry = rng.uniform(ry_range[0], ry_range[1], n).astype(np.float32)[:, None, None]
        ang = rng.uniform(angle_base - angle_jitter, angle_base + angle_jitter, n).astype(np.float32)[:, None, None]
        tones = rng.uniform(0.10, 0.90, n).astype(np.float32)[:, None, None]

        dx = (xx[None, :, :] - cx + half) % size - half
        dy = (yy[None, :, :] - cy + half) % size - half
        ca = np.cos(ang)
        sa = np.sin(ang)
        u = dx * ca + dy * sa
        v = -dx * sa + dy * ca
        # Flat tapered hog-bristle silhouette (narrower near stroke ends)
        taper = 1.0 - 0.35 * np.clip(np.abs(u) / np.maximum(rx, 1.0), 0.0, 1.0)
        r2 = (u / rx) ** 2 + (v / (ry * taper)) ** 2
        w = np.exp(-edge_sharpness * (r2 ** taper_power)) * np.where(r2 < 2.8, 1.0, 0.0)

        bristle = 0.78 + 0.22 * np.sin((v / np.maximum(ry, 1.0)) * 5.5 * math.pi)
        w = w * bristle
        val_acc += np.sum(w * tones, axis=0)
        weight_acc += np.sum(w, axis=0)

    field = val_acc / np.maximum(weight_acc, 1e-5)
    wave = _periodic_smooth_wave(size, seed + 77, max_freq=3)
    combined = (1.0 - wave_weight) * field + wave_weight * (0.5 + 0.38 * wave)
    mean_v = float(np.mean(combined))
    std_v = max(float(np.std(combined)), 1e-4)
    normalized = 0.5 + (combined - mean_v) * (0.24 / std_v)
    return np.clip(normalized, 0.03, 0.97).astype(np.float32)


def _periodic_wood_field(size: int = 256, seed: int = 404) -> np.ndarray:
    """Seamless directional oak wood grain and growth-ring bands matching Keep timber."""
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) * (2.0 * math.pi / size)
    warp_a = _periodic_smooth_wave(size, seed + 11, max_freq=3)
    warp_b = _periodic_smooth_wave(size, seed + 29, max_freq=4)
    coord = 3.0 * yy + 0.45 * np.sin(xx) + 0.95 * warp_a + 0.35 * warp_b
    rings = 0.5 + 0.5 * np.sin(coord * 2.2)
    fine_fibers = _periodic_dab_field(
        size, seed=seed + 53, count=210,
        rx_range=(28.0, 56.0), ry_range=(1.8, 4.0),
        angle_base=0.0, angle_jitter=0.06, edge_sharpness=1.5, wave_weight=0.18,
    )
    combined = 0.52 * rings + 0.48 * fine_fibers
    mean_v = float(np.mean(combined))
    std_v = max(float(np.std(combined)), 1e-4)
    return np.clip(0.5 + (combined - mean_v) * (0.25 / std_v), 0.03, 0.97).astype(np.float32)


def _periodic_stone_field(size: int = 256, seed: int = 303) -> np.ndarray:
    """Chiseled stone/slate painter strokes + macro mineral patch variation."""
    dabs = _periodic_dab_field(
        size, seed=seed, count=220,
        rx_range=(10.0, 22.0), ry_range=(7.0, 15.0),
        angle_base=0.0, angle_jitter=math.pi, edge_sharpness=1.85, wave_weight=0.20,
    )
    speck = _periodic_dab_field(
        size, seed=seed + 41, count=180,
        rx_range=(3.0, 7.0), ry_range=(2.0, 5.0),
        angle_base=0.5, angle_jitter=math.pi, edge_sharpness=1.7, wave_weight=0.10,
    )
    patch = 0.5 + 0.45 * _periodic_smooth_wave(size, seed + 83, max_freq=3)
    combined = 0.55 * dabs + 0.25 * speck + 0.20 * patch
    mean_v = float(np.mean(combined))
    std_v = max(float(np.std(combined)), 1e-4)
    return np.clip(0.5 + (combined - mean_v) * (0.25 / std_v), 0.03, 0.97).astype(np.float32)


def _generate_brush_arrays(size: int = 256) -> dict[str, np.ndarray]:
    """Build five seamless grayscale painterly maps shared across both factions."""
    broad = _periodic_dab_field(
        size, seed=101, count=175,
        rx_range=(14.0, 30.0), ry_range=(6.0, 13.0),
        angle_base=0.45, angle_jitter=0.95, edge_sharpness=1.55, wave_weight=0.26,
    )
    metal = _periodic_dab_field(
        size, seed=202, count=230,
        rx_range=(20.0, 44.0), ry_range=(2.4, 5.8),
        angle_base=0.05, angle_jitter=0.28, edge_sharpness=1.65, wave_weight=0.22,
    )
    stone = _periodic_stone_field(size, seed=303)
    wood = _periodic_wood_field(size, seed=404)
    grime = _periodic_dab_field(
        size, seed=505, count=140,
        rx_range=(3.0, 7.0), ry_range=(22.0, 48.0),
        angle_base=0.0, angle_jitter=0.07, edge_sharpness=1.45, wave_weight=0.30,
    )
    return {
        "broad": broad,
        "metal": metal,
        "stone": stone,
        "wood": wood,
        "grime": grime,
    }


def _smooth_quantize_orm(
    ao_c: np.ndarray,
    rgh_c: np.ndarray,
    met_c: np.ndarray,
    target_res: int,
) -> np.ndarray:
    """Downsample ORM, lightly smooth AO & Roughness to curb MC noise, and quantize for small PNGs."""
    h, w = ao_c.shape
    if target_res < h:
        step = h // target_res
        ao_c = ao_c.reshape(target_res, step, target_res, step).mean(axis=(1, 3))
        rgh_c = rgh_c.reshape(target_res, step, target_res, step).mean(axis=(1, 3))
        met_c = met_c.reshape(target_res, step, target_res, step).mean(axis=(1, 3))

    def _box121_2pass(arr: np.ndarray) -> np.ndarray:
        out = arr.astype(np.float32, copy=True)
        for _ in range(2):
            px = np.pad(out, ((0, 0), (1, 1)), mode="edge")
            out = 0.25 * px[:, :-2] + 0.5 * px[:, 1:-1] + 0.25 * px[:, 2:]
            py = np.pad(out, ((1, 1), (0, 0)), mode="edge")
            out = 0.25 * py[:-2, :] + 0.5 * py[1:-1, :] + 0.25 * py[2:, :]
        return out

    ao_s = _box121_2pass(ao_c)
    rgh_s = _box121_2pass(rgh_c)

    ao_u8 = np.clip(((np.round(np.clip(ao_s, 0.0, 1.0) * 255.0).astype(np.int32) + 4) // 8) * 8, 0, 255).astype(np.uint8)
    rgh_u8 = np.clip(((np.round(np.clip(rgh_s, 0.0, 1.0) * 255.0).astype(np.int32) + 4) // 8) * 8, 0, 255).astype(np.uint8)
    met_u8 = np.clip(((np.round(np.clip(met_c, 0.0, 1.0) * 255.0).astype(np.int32) + 8) // 16) * 16, 0, 255).astype(np.uint8)
    # Flip vertically because Blender Image.pixels is bottom-to-top while PNG rows are top-to-bottom
    return np.stack([ao_u8, rgh_u8, met_u8], axis=-1)[::-1, :, :]


# ---------------------------------------------------------------------------
# Blender Image Helpers
# ---------------------------------------------------------------------------
def _make_blender_gray_image(name: str, arr_f32: np.ndarray, colorspace: str = "Non-Color") -> bpy.types.Image:
    h, w = arr_f32.shape
    img = bpy.data.images.new(name, width=w, height=h, alpha=False, float_buffer=False)
    img.colorspace_settings.name = colorspace
    rgba = np.empty((h, w, 4), dtype=np.float32)
    rgba[:, :, 0] = arr_f32
    rgba[:, :, 1] = arr_f32
    rgba[:, :, 2] = arr_f32
    rgba[:, :, 3] = 1.0
    img.pixels.foreach_set(rgba.ravel())
    img.update()
    return img


def _luminance(rgb: tuple[float, float, float]) -> float:
    return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]


# ---------------------------------------------------------------------------
# Material Classification
# ---------------------------------------------------------------------------
PRESERVED_BUILTIN = {"team_color", "team_color_shadow"}


def _is_material_preserved(mat: bpy.types.Material, preserve_extra: set[str]) -> bool:
    if mat is None:
        return True
    if mat.name in PRESERVED_BUILTIN or mat.name in preserve_extra:
        return True
    if getattr(mat, "surface_render_method", "DITHERED") == "BLENDED":
        return True
    if getattr(mat, "blend_method", "HASHED") == "BLEND":
        return True
    if not mat.use_nodes or mat.node_tree is None:
        return False
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return True
    if "Alpha" in bsdf.inputs:
        alpha_in = bsdf.inputs["Alpha"]
        if alpha_in.is_linked or float(alpha_in.default_value) < 0.99:
            return True
    if "Emission Strength" in bsdf.inputs and "Emission Color" in bsdf.inputs:
        es_in = bsdf.inputs["Emission Strength"]
        ec_in = bsdf.inputs["Emission Color"]
        if es_in.is_linked or ec_in.is_linked:
            return True
        if float(es_in.default_value) > 0.05 and max(float(c) for c in ec_in.default_value[:3]) > 0.02:
            return True
    return False


def _classify_material(mat: bpy.types.Material, faction: str) -> str:
    nm = mat.name.lower()
    if any(k in nm for k in (
        "alden_", "frg_skin", "eye", "sclera", "pupil", "limbal", "hazel",
        "lid_", "brow", "lash", "waterline", "lip", "beard", "complexion",
        "healed_skin", "head_bare", "skin",
    )):
        return "skin"

    base_rgb = (0.5, 0.5, 0.5)
    metallic = 0.0
    roughness = 0.5
    linked = False
    if mat.use_nodes and mat.node_tree:
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            base_rgb = tuple(float(c) for c in bsdf.inputs["Base Color"].default_value[:3])
            metallic = float(bsdf.inputs["Metallic"].default_value)
            roughness = float(bsdf.inputs["Roughness"].default_value)
            linked = bsdf.inputs["Base Color"].is_linked
    lum = _luminance(base_rgb)

    # Signal paint (hazard stripes, emblem panels): strongly saturated, non-metal colour that must read as one
    # clean colour from the game camera, so it takes no grime and almost no wear.
    hue, sat, val = colorsys.rgb_to_hsv(*base_rgb)
    if any(k in nm for k in ("hazard", "oxblood", "signal", "emblem")):
        return "signal"
    if not linked and metallic < 0.3 and sat >= 0.85 and val >= 0.2:
        return "signal"

    if any(k in nm for k in ("stone", "flag", "slate", "firebrick", "brick", "masonry", "plinth", "cobble", "marble", "court")):
        return "stone"
    if any(k in nm for k in ("timber", "oak", "cedar", "fir", "wood", "plank", "beam", "stump", "handle", "haft", "stock")):
        return "wood"
    if any(k in nm for k in ("brass", "copper", "gold", "silver", "exposed steel", "burnished", "honed", "muzzle_rim")):
        return "metal_trim"
    if any(k in nm for k in ("ivory", "enamel", "ceramic")):
        return "enamel_ivory"
    if any(k in nm for k in (
        "leather", "wool", "cloth", "greatcoat", "breeches", "serge", "gambeson",
        "boot", "coal", "grip", "gasket", "welt", "rust", "straw", "thatch",
        "interior", "water",
    )):
        return "organic"
    if any(k in nm for k in ("gunmetal", "blued", "graphite", "armour", "armor", "plate2", "parkerized", "steel", "tank", "recess")):
        if metallic >= 0.45 and lum >= 0.35:
            return "metal_trim"
        return "metal_dark"

    if metallic >= 0.45:
        return "metal_trim" if lum >= 0.24 else "metal_dark"
    if faction == "knights" and lum >= 0.48 and metallic < 0.45:
        return "enamel_ivory"
    if metallic >= 0.25:
        return "metal_dark"
    return "stone" if roughness > 0.78 else "organic"


# Value keeping. A model must come out of the bake about as light or dark as its materials were authored, or dark
# steel turns pale grey beside models that were not baked. So wear is mostly a multiple of the surface's own colour
# (EDGE_SCALE) with only a small fixed lift (EDGE_ADD x the profile's edge_lift), the edge mask is narrow
# (EDGE_GAIN, EDGE_POWER), and upward faces, which are most of what the game camera sees, are barely lifted.
TOP_LIFT_SCALE = 0.3
EDGE_GAIN = 7.0
EDGE_POWER = 1.0
EDGE_SCALE = (1.42, 1.38, 1.28)
EDGE_ADD = 0.22
# A floor under a roof or dome is already shaded in the game by the Sun's shadow and ambient occlusion, so the bake
# must not darken it much again: facing up counts for more than height, and baked shade is held back.
HEIGHT_WEIGHT = 0.35
# The gap kept round every part's patch of the atlas, as a fraction of its width, and filled with the patch's own
# colour. The game draws a building from far enough away that it reads the atlas several mip levels down, where a
# gap of a pixel or two lets neighbouring patches bleed: hazard stripes went grey and rocks gained yellow edges.
ISLAND_GAP = 0.0025
AO_DARKEN_SCALE = 0.75


# Bold play-zoom painterly category profiles (cool deep crevices, warm worn edges, surface relief)
CATEGORY_PROFILES = {
    "skin": {
        "brush": "broad",
        "tile_mul": 0.85,
        "color_amp": 0.08,
        "rough_amp": 0.05,
        "ao_darken": 0.36,
        "ao_min": 0.62,
        "shadow_tint": (0.58, 0.40, 0.40),
        "bevel_gain": 0.0,
        "edge_mix": 0.0,
        "edge_lift": 0.0,
        "edge_warm": (1.0, 0.94, 0.86),
        "top_lift": 0.05,
        "base_darken": 0.06,
        "bump_strength": 0.0,
        "bump_dist": 0.0,
        "grime_amt": 0.0,
        "macro_swatch": 0.04,
    },
    "metal_dark": {
        "brush": "metal",
        "tile_mul": 0.95,
        "color_amp": 0.46,
        "rough_amp": 0.20,
        "ao_darken": 0.88,
        "ao_min": 0.22,
        "shadow_tint": (0.18, 0.26, 0.46),
        "bevel_gain": 1.0,
        "edge_mix": 0.62,
        "edge_lift": 0.20,
        "edge_warm": (0.92, 0.88, 0.78),
        "top_lift": 0.18,
        "base_darken": 0.32,
        "bump_strength": 0.72,
        "bump_dist": 0.022,
        "grime_amt": 0.28,
        "macro_swatch": 0.14,
    },
    "metal_trim": {
        "brush": "metal",
        "tile_mul": 0.90,
        "color_amp": 0.46,
        "rough_amp": 0.16,
        "ao_darken": 0.85,
        "ao_min": 0.24,
        "shadow_tint": (0.20, 0.28, 0.46),
        "bevel_gain": 1.0,
        "edge_mix": 0.64,
        "edge_lift": 0.26,
        "edge_warm": (1.00, 0.94, 0.78),
        "top_lift": 0.18,
        "base_darken": 0.30,
        "bump_strength": 0.65,
        "bump_dist": 0.018,
        "grime_amt": 0.14,
        "macro_swatch": 0.15,
    },
    "enamel_ivory": {
        "brush": "broad",
        "tile_mul": 0.92,
        "color_amp": 0.26,
        "rough_amp": 0.15,
        "ao_darken": 0.86,
        "ao_min": 0.26,
        "shadow_tint": (0.24, 0.34, 0.56),
        "bevel_gain": 1.0,
        "edge_mix": 0.54,
        "edge_lift": 0.22,
        "edge_warm": (1.00, 0.97, 0.86),
        "top_lift": 0.16,
        "base_darken": 0.30,
        "bump_strength": 0.55,
        "bump_dist": 0.012,
        "grime_amt": 0.06,
        "macro_swatch": 0.14,
    },
    "stone": {
        "brush": "stone",
        "tile_mul": 0.92,
        "color_amp": 0.58,
        "rough_amp": 0.18,
        "ao_darken": 0.90,
        "ao_min": 0.22,
        "shadow_tint": (0.18, 0.26, 0.44),
        "bevel_gain": 1.0,
        "edge_mix": 0.60,
        "edge_lift": 0.22,
        "edge_warm": (0.98, 0.91, 0.78),
        "top_lift": 0.18,
        "base_darken": 0.36,
        "bump_strength": 0.85,
        "bump_dist": 0.032,
        "grime_amt": 0.10,
        "macro_swatch": 0.26,
    },
    "wood": {
        "brush": "wood",
        "tile_mul": 0.90,
        "color_amp": 0.64,
        "rough_amp": 0.17,
        "ao_darken": 0.88,
        "ao_min": 0.22,
        "shadow_tint": (0.20, 0.26, 0.42),
        "bevel_gain": 1.0,
        "edge_mix": 0.56,
        "edge_lift": 0.20,
        "edge_warm": (0.96, 0.87, 0.68),
        "top_lift": 0.20,
        "base_darken": 0.34,
        "bump_strength": 0.78,
        "bump_dist": 0.028,
        "grime_amt": 0.08,
        "macro_swatch": 0.26,
    },
    "signal": {
        "brush": "broad",
        "tile_mul": 0.90,
        "color_amp": 0.16,
        "rough_amp": 0.08,
        "ao_darken": 0.55,
        "ao_min": 0.45,
        "shadow_tint": (0.42, 0.40, 0.52),
        "bevel_gain": 1.0,
        "edge_mix": 0.18,
        "edge_lift": 0.06,
        "edge_warm": (1.00, 0.96, 0.88),
        "top_lift": 0.0,
        "base_darken": 0.12,
        "bump_strength": 0.30,
        "bump_dist": 0.010,
        "grime_amt": 0.0,
        "macro_swatch": 0.05,
    },
    "organic": {
        "brush": "broad",
        "tile_mul": 0.88,
        "color_amp": 0.44,
        "rough_amp": 0.16,
        "ao_darken": 0.86,
        "ao_min": 0.24,
        "shadow_tint": (0.20, 0.28, 0.46),
        "bevel_gain": 1.0,
        "edge_mix": 0.54,
        "edge_lift": 0.18,
        "edge_warm": (0.92, 0.85, 0.70),
        "top_lift": 0.18,
        "base_darken": 0.30,
        "bump_strength": 0.65,
        "bump_dist": 0.020,
        "grime_amt": 0.16,
        "macro_swatch": 0.15,
    },
}


# ---------------------------------------------------------------------------
# Cycles Bake Graph Builders
# ---------------------------------------------------------------------------
def _attach_existing_uv_maps(mat: bpy.types.Material, orig_uv_name: str | None) -> None:
    """Ensure any pre-existing TexImage without a Vector link uses its original UV map."""
    if not orig_uv_name or not mat.use_nodes or not mat.node_tree:
        return
    nt = mat.node_tree
    for n in list(nt.nodes):
        if n.type == "TEX_IMAGE" and not n.inputs["Vector"].is_linked:
            uv_n = nt.nodes.new("ShaderNodeUVMap")
            uv_n.uv_map = orig_uv_name
            nt.links.new(uv_n.outputs["UV"], n.inputs["Vector"])


def _build_bake_channels(
    mat: bpy.types.Material,
    faction: str,
    brush_imgs: dict[str, bpy.types.Image],
    tex_origin: bpy.types.Object,
    z_min: float,
    z_max: float,
    ao_distance: float,
    bevel_radius: float,
    tile_meters: float,
    ao_samples: int,
    orig_uv_name: str | None,
):
    """Build painterly Cycles bake channels + Bump normal map on top of a material's inputs."""
    before_nodes = set(mat.node_tree.nodes)
    _attach_existing_uv_maps(mat, orig_uv_name)
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links

    bsdf = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)
    out_node = next((n for n in nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None)
    if out_node is None:
        out_node = next((n for n in nodes if n.type == "OUTPUT_MATERIAL"), None)
    if bsdf is None or out_node is None:
        raise RuntimeError(f"Material {mat.name} lacks Principled BSDF or Output")

    orig_surface = out_node.inputs["Surface"].links[0].from_socket if out_node.inputs["Surface"].is_linked else bsdf.outputs["BSDF"]
    orig_normal = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None

    def _get_scalar_or_link(sock_name: str):
        inp = bsdf.inputs[sock_name]
        if inp.is_linked:
            return inp.links[0].from_socket
        val_n = nodes.new("ShaderNodeValue")
        val_n.outputs[0].default_value = float(inp.default_value)
        return val_n.outputs[0]

    def _get_color_or_link(sock_name: str):
        inp = bsdf.inputs[sock_name]
        if inp.is_linked:
            return inp.links[0].from_socket
        rgb_n = nodes.new("ShaderNodeRGB")
        rgb_n.outputs[0].default_value = tuple(inp.default_value)
        return rgb_n.outputs[0]

    base_col_sock = _get_color_or_link("Base Color")
    base_rough_sock = _get_scalar_or_link("Roughness")
    base_metal_sock = _get_scalar_or_link("Metallic")

    base_lum = _luminance(tuple(float(c) for c in bsdf.inputs["Base Color"].default_value[:3]))
    is_dark = (not bsdf.inputs["Base Color"].is_linked) and base_lum < 0.14

    cat = _classify_material(mat, faction)
    prof = CATEGORY_PROFILES[cat]
    brush_img = brush_imgs[prof["brush"]]
    broad_img = brush_imgs["broad"]
    grime_img = brush_imgs["grime"]

    # World-space two-scale box-projected painterly coordinates
    tc = nodes.new("ShaderNodeTexCoord")
    tc.object = tex_origin

    mp = nodes.new("ShaderNodeMapping")
    inv_t = 1.0 / max(tile_meters * prof["tile_mul"], 0.05)
    if cat == "wood":
        mp.inputs["Scale"].default_value = (inv_t * 1.15, inv_t * 1.15, inv_t * 0.42)
    else:
        mp.inputs["Scale"].default_value = (inv_t, inv_t, inv_t)
    links.new(tc.outputs["Object"], mp.inputs["Vector"])

    mp_macro = nodes.new("ShaderNodeMapping")
    inv_m = inv_t * 0.42
    mp_macro.inputs["Scale"].default_value = (inv_m, inv_m, inv_m)
    links.new(tc.outputs["Object"], mp_macro.inputs["Vector"])

    tex_p = nodes.new("ShaderNodeTexImage")
    tex_p.image = brush_img
    tex_p.projection = "BOX"
    tex_p.projection_blend = 0.25
    tex_p.interpolation = "Linear"
    links.new(mp.outputs["Vector"], tex_p.inputs["Vector"])

    tex_macro = nodes.new("ShaderNodeTexImage")
    tex_macro.image = broad_img
    tex_macro.projection = "BOX"
    tex_macro.projection_blend = 0.30
    tex_macro.interpolation = "Linear"
    links.new(mp_macro.outputs["Vector"], tex_macro.inputs["Vector"])

    tex_broad = nodes.new("ShaderNodeTexImage")
    tex_broad.image = broad_img
    tex_broad.projection = "BOX"
    tex_broad.projection_blend = 0.25
    tex_broad.interpolation = "Linear"
    links.new(mp.outputs["Vector"], tex_broad.inputs["Vector"])

    # Combine 55% meso material stroke + 45% macro broad painterly wash
    brush_mix = nodes.new("ShaderNodeMix")
    brush_mix.data_type = "FLOAT"
    brush_mix.inputs["Factor"].default_value = 0.45
    links.new(tex_p.outputs["Color"], brush_mix.inputs["A"])
    links.new(tex_macro.outputs["Color"], brush_mix.inputs["B"])
    brush_field_sock = brush_mix.outputs["Result"]

    # Centered stroke delta (-0.5..+0.5)
    brush_sub = nodes.new("ShaderNodeMath")
    brush_sub.operation = "SUBTRACT"
    brush_sub.inputs[1].default_value = 0.5
    links.new(brush_field_sock, brush_sub.inputs[0])

    # 1) Bold value modulation + cool-shadow / warm-highlight stroke shift
    amp_mul = nodes.new("ShaderNodeMath")
    amp_mul.operation = "MULTIPLY"
    amp_mul.inputs[1].default_value = prof["color_amp"]
    links.new(brush_sub.outputs["Value"], amp_mul.inputs[0])

    val_add = nodes.new("ShaderNodeMath")
    val_add.operation = "ADD"
    val_add.use_clamp = True
    val_add.inputs[1].default_value = 1.0
    links.new(amp_mul.outputs["Value"], val_add.inputs[0])

    stroke_tint = nodes.new("ShaderNodeMix")
    stroke_tint.data_type = "RGBA"
    if cat == "skin":
        stroke_tint.inputs["A"].default_value = (0.95, 0.96, 1.02, 1.0)
        stroke_tint.inputs["B"].default_value = (1.03, 1.00, 0.95, 1.0)
    else:
        stroke_tint.inputs["A"].default_value = (0.84, 0.90, 1.09, 1.0)
        stroke_tint.inputs["B"].default_value = (1.15, 1.07, 0.89, 1.0)
    links.new(brush_field_sock, stroke_tint.inputs["Factor"])

    # Extra macro swatch modulation across stone blocks / timber planks / metal panels
    swatch_tint = nodes.new("ShaderNodeMix")
    swatch_tint.data_type = "RGBA"
    swatch_tint.inputs["A"].default_value = (0.78, 0.86, 1.04, 1.0)
    swatch_tint.inputs["B"].default_value = (1.18, 1.09, 0.92, 1.0)
    links.new(tex_macro.outputs["Color"], swatch_tint.inputs["Factor"])

    macro_mix = nodes.new("ShaderNodeMix")
    macro_mix.data_type = "RGBA"
    macro_mix.blend_type = "MULTIPLY"
    macro_mix.inputs["Factor"].default_value = prof["macro_swatch"]
    links.new(base_col_sock, macro_mix.inputs["A"])
    links.new(swatch_tint.outputs["Result"], macro_mix.inputs["B"])

    stroke_mul_tint = nodes.new("ShaderNodeMix")
    stroke_mul_tint.data_type = "RGBA"
    stroke_mul_tint.blend_type = "MULTIPLY"
    stroke_mul_tint.inputs["Factor"].default_value = 1.0 if cat != "skin" else 0.35
    links.new(macro_mix.outputs["Result"], stroke_mul_tint.inputs["A"])
    links.new(stroke_tint.outputs["Result"], stroke_mul_tint.inputs["B"])

    comb_val = nodes.new("ShaderNodeCombineColor")
    links.new(val_add.outputs["Value"], comb_val.inputs["Red"])
    links.new(val_add.outputs["Value"], comb_val.inputs["Green"])
    links.new(val_add.outputs["Value"], comb_val.inputs["Blue"])

    painted_col = nodes.new("ShaderNodeMix")
    painted_col.data_type = "RGBA"
    painted_col.blend_type = "MULTIPLY"
    painted_col.inputs["Factor"].default_value = 1.0
    links.new(stroke_mul_tint.outputs["Result"], painted_col.inputs["A"])
    links.new(comb_val.outputs["Color"], painted_col.inputs["B"])

    # 2) Strong top-down height + normal gradient (grounding shadow -> sunlit crown)
    geom = nodes.new("ShaderNodeNewGeometry")
    sep_pos = nodes.new("ShaderNodeSeparateXYZ")
    links.new(geom.outputs["Position"], sep_pos.inputs["Vector"])
    sep_nrm = nodes.new("ShaderNodeSeparateXYZ")
    links.new(geom.outputs["Normal"], sep_nrm.inputs["Vector"])

    h_map = nodes.new("ShaderNodeMapRange")
    h_map.clamp = True
    h_map.inputs["From Min"].default_value = z_min
    h_map.inputs["From Max"].default_value = max(z_max, z_min + 0.2)
    h_map.inputs["To Min"].default_value = 0.0
    h_map.inputs["To Max"].default_value = 1.0
    links.new(sep_pos.outputs["Z"], h_map.inputs["Value"])

    n_map = nodes.new("ShaderNodeMapRange")
    n_map.clamp = True
    n_map.inputs["From Min"].default_value = -0.25
    n_map.inputs["From Max"].default_value = 0.85
    n_map.inputs["To Min"].default_value = 0.0
    n_map.inputs["To Max"].default_value = 1.0
    links.new(sep_nrm.outputs["Z"], n_map.inputs["Value"])

    h_w = nodes.new("ShaderNodeMath")
    h_w.operation = "MULTIPLY"
    h_w.inputs[1].default_value = HEIGHT_WEIGHT
    links.new(h_map.outputs["Result"], h_w.inputs[0])

    n_w = nodes.new("ShaderNodeMath")
    n_w.operation = "MULTIPLY"
    n_w.inputs[1].default_value = 1.0 - HEIGHT_WEIGHT
    links.new(n_map.outputs["Result"], n_w.inputs[0])

    up_fac = nodes.new("ShaderNodeMath")
    up_fac.operation = "ADD"
    up_fac.use_clamp = True
    links.new(h_w.outputs["Value"], up_fac.inputs[0])
    links.new(n_w.outputs["Value"], up_fac.inputs[1])

    bd = prof["base_darken"]
    tl = prof["top_lift"] * TOP_LIFT_SCALE
    grad_tint = nodes.new("ShaderNodeMix")
    grad_tint.data_type = "RGBA"
    grad_tint.inputs["A"].default_value = (1.0 - bd * 1.15, 1.0 - bd * 0.90, 1.0 - bd * 0.45, 1.0)
    grad_tint.inputs["B"].default_value = (1.0 + tl * 1.15, 1.0 + tl * 0.80, 1.0 - tl * 0.15, 1.0)
    links.new(up_fac.outputs["Value"], grad_tint.inputs["Factor"])

    grad_mul = nodes.new("ShaderNodeMix")
    grad_mul.data_type = "RGBA"
    grad_mul.blend_type = "MULTIPLY"
    grad_mul.inputs["Factor"].default_value = 1.0
    links.new(painted_col.outputs["Result"], grad_mul.inputs["A"])
    links.new(grad_tint.outputs["Result"], grad_mul.inputs["B"])

    # Optional vertical Cyborg oil/soot grime drip streaks on lower walls/armor
    pre_ao_sock = grad_mul.outputs["Result"]
    if faction == "cyborg" and prof["grime_amt"] > 0.01:
        mp_grime = nodes.new("ShaderNodeMapping")
        mp_grime.inputs["Scale"].default_value = (inv_t * 1.35, inv_t * 1.35, inv_t * 0.25)
        links.new(tc.outputs["Object"], mp_grime.inputs["Vector"])

        tex_grime = nodes.new("ShaderNodeTexImage")
        tex_grime.image = grime_img
        tex_grime.projection = "BOX"
        tex_grime.projection_blend = 0.20
        tex_grime.interpolation = "Linear"
        links.new(mp_grime.outputs["Vector"], tex_grime.inputs["Vector"])

        gr_inv = nodes.new("ShaderNodeMath")
        gr_inv.operation = "SUBTRACT"
        gr_inv.use_clamp = True
        gr_inv.inputs[0].default_value = 1.0
        links.new(up_fac.outputs["Value"], gr_inv.inputs[1])

        gr_fac = nodes.new("ShaderNodeMath")
        gr_fac.operation = "MULTIPLY"
        gr_fac.inputs[1].default_value = prof["grime_amt"]
        links.new(gr_inv.outputs["Value"], gr_fac.inputs[0])

        gr_col = nodes.new("ShaderNodeMix")
        gr_col.data_type = "RGBA"
        gr_col.inputs["A"].default_value = (0.38, 0.36, 0.35, 1.0)
        gr_col.inputs["B"].default_value = (1.0, 1.0, 1.0, 1.0)
        links.new(tex_grime.outputs["Color"], gr_col.inputs["Factor"])

        gr_mul = nodes.new("ShaderNodeMix")
        gr_mul.data_type = "RGBA"
        gr_mul.blend_type = "MULTIPLY"
        links.new(gr_fac.outputs["Value"], gr_mul.inputs["Factor"])
        links.new(pre_ao_sock, gr_mul.inputs["A"])
        links.new(gr_col.outputs["Result"], gr_mul.inputs["B"])
        pre_ao_sock = gr_mul.outputs["Result"]

    # Gentle sunlit brush dry-brush lift on very dark materials (coat folds, dark steel plates)
    if is_dark and cat != "skin":
        dry_b = nodes.new("ShaderNodeMapRange")
        dry_b.clamp = True
        dry_b.inputs["From Min"].default_value = 0.42
        dry_b.inputs["From Max"].default_value = 0.88
        dry_b.inputs["To Min"].default_value = 0.0
        dry_b.inputs["To Max"].default_value = 0.015
        links.new(brush_field_sock, dry_b.inputs["Value"])

        dry_up = nodes.new("ShaderNodeMath")
        dry_up.operation = "MULTIPLY"
        links.new(dry_b.outputs["Result"], dry_up.inputs[0])
        links.new(up_fac.outputs["Value"], dry_up.inputs[1])

        dry_rgb = nodes.new("ShaderNodeCombineColor")
        dry_rgb.inputs["Red"].default_value = 0.85
        dry_rgb.inputs["Green"].default_value = 0.88
        dry_rgb.inputs["Blue"].default_value = 0.94

        dry_add = nodes.new("ShaderNodeMix")
        dry_add.data_type = "RGBA"
        dry_add.blend_type = "ADD"
        dry_add.clamp_result = True
        links.new(dry_up.outputs["Value"], dry_add.inputs["Factor"])
        links.new(pre_ao_sock, dry_add.inputs["A"])
        links.new(dry_rgb.outputs["Color"], dry_add.inputs["B"])
        pre_ao_sock = dry_add.outputs["Result"]

    # 3) Deep cool Ambient Occlusion (cool indigo crevices in albedo + ORM.R)
    ao_node = nodes.new("ShaderNodeAmbientOcclusion")
    ao_node.samples = ao_samples
    ao_node.only_local = False
    ao_node.inputs["Distance"].default_value = ao_distance

    ao_clamp = nodes.new("ShaderNodeMapRange")
    ao_clamp.clamp = True
    ao_clamp.inputs["From Min"].default_value = 0.0
    ao_clamp.inputs["From Max"].default_value = 1.0
    ao_clamp.inputs["To Min"].default_value = prof["ao_min"]
    ao_clamp.inputs["To Max"].default_value = 1.0
    links.new(ao_node.outputs["AO"], ao_clamp.inputs["Value"])

    ao_inv = nodes.new("ShaderNodeMath")
    ao_inv.operation = "SUBTRACT"
    ao_inv.use_clamp = True
    ao_inv.inputs[0].default_value = 1.0
    links.new(ao_clamp.outputs["Result"], ao_inv.inputs[1])

    sh_col = prof["shadow_tint"]
    ao_tint = nodes.new("ShaderNodeMix")
    ao_tint.data_type = "RGBA"
    ao_tint.inputs["A"].default_value = (*sh_col, 1.0)
    ao_tint.inputs["B"].default_value = (1.0, 1.0, 1.0, 1.0)
    links.new(ao_clamp.outputs["Result"], ao_tint.inputs["Factor"])

    ao_mix_fac = nodes.new("ShaderNodeMath")
    ao_mix_fac.operation = "MULTIPLY"
    ao_mix_fac.use_clamp = True
    ao_mix_fac.inputs[1].default_value = prof["ao_darken"] * AO_DARKEN_SCALE
    links.new(ao_inv.outputs["Value"], ao_mix_fac.inputs[0])

    ao_col_mul = nodes.new("ShaderNodeMix")
    ao_col_mul.data_type = "RGBA"
    ao_col_mul.blend_type = "MULTIPLY"
    links.new(ao_mix_fac.outputs["Value"], ao_col_mul.inputs["Factor"])
    links.new(pre_ao_sock, ao_col_mul.inputs["A"])
    links.new(ao_tint.outputs["Result"], ao_col_mul.inputs["B"])

    # 4) Bold Convex Edge Highlights via Bevel + Pointiness * ConvexityAO * Brushwork
    if prof["edge_mix"] > 0.001 and prof["bevel_gain"] > 0.001 and bevel_radius > 0.0:
        bevel = nodes.new("ShaderNodeBevel")
        bevel.samples = 8
        bevel.inputs["Radius"].default_value = bevel_radius

        ndot = nodes.new("ShaderNodeVectorMath")
        ndot.operation = "DOT_PRODUCT"
        links.new(geom.outputs["Normal"], ndot.inputs[0])
        links.new(bevel.outputs["Normal"], ndot.inputs[1])

        ediv = nodes.new("ShaderNodeMath")
        ediv.operation = "SUBTRACT"
        ediv.use_clamp = True
        ediv.inputs[0].default_value = 1.0
        links.new(ndot.outputs["Value"], ediv.inputs[1])

        emul = nodes.new("ShaderNodeMath")
        emul.operation = "MULTIPLY"
        emul.use_clamp = True
        emul.inputs[1].default_value = EDGE_GAIN * prof["bevel_gain"]
        links.new(ediv.outputs["Value"], emul.inputs[0])

        epow = nodes.new("ShaderNodeMath")
        epow.operation = "POWER"
        epow.use_clamp = True
        epow.inputs[1].default_value = EDGE_POWER
        links.new(emul.outputs["Value"], epow.inputs[0])

        pt_map = nodes.new("ShaderNodeMapRange")
        pt_map.clamp = True
        pt_map.inputs["From Min"].default_value = 0.506
        pt_map.inputs["From Max"].default_value = 0.555
        pt_map.inputs["To Min"].default_value = 0.0
        pt_map.inputs["To Max"].default_value = 1.0
        links.new(geom.outputs["Pointiness"], pt_map.inputs["Value"])

        emax = nodes.new("ShaderNodeMath")
        emax.operation = "MAXIMUM"
        emax.use_clamp = True
        links.new(epow.outputs["Value"], emax.inputs[0])
        links.new(pt_map.outputs["Result"], emax.inputs[1])

        # Suppress edge wear inside deep crevices (ao <= 0.45)
        convex_ao = nodes.new("ShaderNodeMapRange")
        convex_ao.clamp = True
        convex_ao.inputs["From Min"].default_value = 0.45
        convex_ao.inputs["From Max"].default_value = 0.78
        convex_ao.inputs["To Min"].default_value = 0.0
        convex_ao.inputs["To Max"].default_value = 1.0
        links.new(ao_node.outputs["AO"], convex_ao.inputs["Value"])

        edge_convex = nodes.new("ShaderNodeMath")
        edge_convex.operation = "MULTIPLY"
        edge_convex.use_clamp = True
        links.new(emax.outputs["Value"], edge_convex.inputs[0])
        links.new(convex_ao.outputs["Result"], edge_convex.inputs[1])

        # Break edge highlights up organically with painterly brushwork
        brush_edge_map = nodes.new("ShaderNodeMapRange")
        brush_edge_map.clamp = True
        brush_edge_map.inputs["From Min"].default_value = 0.18
        brush_edge_map.inputs["From Max"].default_value = 0.85
        brush_edge_map.inputs["To Min"].default_value = 0.35
        brush_edge_map.inputs["To Max"].default_value = 1.20
        links.new(tex_broad.outputs["Color"], brush_edge_map.inputs["Value"])

        edge_mask = nodes.new("ShaderNodeMath")
        edge_mask.operation = "MULTIPLY"
        edge_mask.use_clamp = True
        links.new(edge_convex.outputs["Value"], edge_mask.inputs[0])
        links.new(brush_edge_map.outputs["Result"], edge_mask.inputs[1])

        ew = prof["edge_warm"]
        el = prof["edge_lift"]
        edge_scaled = nodes.new("ShaderNodeMix")
        edge_scaled.data_type = "RGBA"
        edge_scaled.blend_type = "MULTIPLY"
        edge_scaled.inputs["Factor"].default_value = 1.0
        links.new(ao_col_mul.outputs["Result"], edge_scaled.inputs["A"])
        edge_scaled.inputs["B"].default_value = (*EDGE_SCALE, 1.0)

        edge_target = nodes.new("ShaderNodeMix")
        edge_target.data_type = "RGBA"
        edge_target.blend_type = "ADD"
        edge_target.clamp_result = True
        edge_target.inputs["Factor"].default_value = 1.0
        links.new(edge_scaled.outputs["Result"], edge_target.inputs["A"])
        edge_target.inputs["B"].default_value = (ew[0] * el * EDGE_ADD, ew[1] * el * EDGE_ADD, ew[2] * el * EDGE_ADD, 1.0)

        edge_mix_amt = nodes.new("ShaderNodeMath")
        edge_mix_amt.operation = "MULTIPLY"
        edge_mix_amt.use_clamp = True
        edge_mix_amt.inputs[1].default_value = prof["edge_mix"]
        links.new(edge_mask.outputs["Value"], edge_mix_amt.inputs[0])

        final_col_mix = nodes.new("ShaderNodeMix")
        final_col_mix.data_type = "RGBA"
        final_col_mix.blend_type = "MIX"
        links.new(edge_mix_amt.outputs["Value"], final_col_mix.inputs["Factor"])
        links.new(ao_col_mul.outputs["Result"], final_col_mix.inputs["A"])
        links.new(edge_target.outputs["Result"], final_col_mix.inputs["B"])
        final_albedo_sock = final_col_mix.outputs["Result"]
        edge_mask_sock = edge_mask.outputs["Value"]
    else:
        final_albedo_sock = ao_col_mul.outputs["Result"]
        edge_mask_sock = None

    # 5) Roughness modulation: base + brush_offset * rough_amp + crevice_matte - edge_sheen
    rmp = nodes.new("ShaderNodeMath")
    rmp.operation = "MULTIPLY"
    rmp.inputs[1].default_value = prof["rough_amp"]
    links.new(brush_sub.outputs["Value"], rmp.inputs[0])

    r1 = nodes.new("ShaderNodeMath")
    r1.operation = "ADD"
    links.new(base_rough_sock, r1.inputs[0])
    links.new(rmp.outputs["Value"], r1.inputs[1])

    r_crev = nodes.new("ShaderNodeMath")
    r_crev.operation = "MULTIPLY"
    r_crev.inputs[1].default_value = 0.14
    links.new(ao_inv.outputs["Value"], r_crev.inputs[0])

    r2 = nodes.new("ShaderNodeMath")
    r2.operation = "ADD"
    links.new(r1.outputs["Value"], r2.inputs[0])
    links.new(r_crev.outputs["Value"], r2.inputs[1])

    if edge_mask_sock is not None:
        r_ed = nodes.new("ShaderNodeMath")
        r_ed.operation = "MULTIPLY"
        r_ed.inputs[1].default_value = 0.12
        links.new(edge_mask_sock, r_ed.inputs[0])
        r3 = nodes.new("ShaderNodeMath")
        r3.operation = "SUBTRACT"
        r3.use_clamp = True
        links.new(r2.outputs["Value"], r3.inputs[0])
        links.new(r_ed.outputs["Value"], r3.inputs[1])
        final_rough_sock = _clamp_range_socket(nt, r3.outputs["Value"], 0.08, 0.98)
    else:
        final_rough_sock = _clamp_range_socket(nt, r2.outputs["Value"], 0.08, 0.98)

    final_ao_sock = ao_clamp.outputs["Result"]
    final_metal_sock = _clamp_range_socket(nt, base_metal_sock, 0.0, 1.0)

    # 6) Painterly Bump relief for Tangent Normal bake
    # Using continuous world-space Bump over orig_normal keeps split sharp-edge seams artifact-free.
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = prof["bump_strength"]
    bump.inputs["Distance"].default_value = min(prof["bump_dist"], tile_meters * 0.016)
    links.new(brush_field_sock, bump.inputs["Height"])
    if orig_normal is not None:
        links.new(orig_normal, bump.inputs["Normal"])
    bump_normal_sock = bump.outputs["Normal"] if prof["bump_strength"] > 0.0 else orig_normal

    def _scalar_to_color(scalar_sock):
        comb = nodes.new("ShaderNodeCombineColor")
        links.new(scalar_sock, comb.inputs["Red"])
        links.new(scalar_sock, comb.inputs["Green"])
        links.new(scalar_sock, comb.inputs["Blue"])
        return comb.outputs["Color"]

    emis = nodes.new("ShaderNodeEmission")
    emis.inputs["Strength"].default_value = 1.0
    bake_tex = nodes.new("ShaderNodeTexImage")

    channels = {
        "albedo": final_albedo_sock,
        "ao": _scalar_to_color(final_ao_sock),
        "roughness": _scalar_to_color(final_rough_sock),
        "metallic": _scalar_to_color(final_metal_sock),
    }
    added_nodes = [n for n in nodes if n not in before_nodes]
    return channels, emis, out_node, orig_surface, orig_normal, bsdf, bump_normal_sock, bake_tex, added_nodes


def _clamp_range_socket(nt: bpy.types.NodeTree, sock, lo: float, hi: float):
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = lo
    mr.inputs["From Max"].default_value = hi
    mr.inputs["To Min"].default_value = lo
    mr.inputs["To Max"].default_value = hi
    nt.links.new(sock, mr.inputs["Value"])
    return mr.outputs["Result"]


# ---------------------------------------------------------------------------
# Joint World-Space Smart UV Proxy Unwrapper
# ---------------------------------------------------------------------------
def _unwrap_bake_atlas(bake_objs: list[bpy.types.Object], bake_mats: set[bpy.types.Material]) -> float:
    """Create non-overlapping BakeAtlas UV layer jointly across bake_objs using
    welded proxy smart_project(66 deg) + concave island packing (no average_islands_scale).
    Returns UV fill percentage in [0, 100].
    """
    bm_proxy = bmesh.new()
    fid_layer = bm_proxy.faces.layers.int.new("fid")
    face_map: list[tuple[bpy.types.Object, int]] = []

    for ob in bake_objs:
        me = ob.data
        uv = me.uv_layers.get("BakeAtlas") or me.uv_layers.new(name="BakeAtlas")
        mats = list(me.materials)

        neg_uv = (-2.5, -2.5)
        for loop_data in uv.data:
            loop_data.uv = neg_uv

        tmp = bmesh.new()
        tmp.from_mesh(me)
        tmp.transform(ob.matrix_world)
        vmap = {}
        for f_idx, f in enumerate(tmp.faces):
            m = mats[f.material_index] if 0 <= f.material_index < len(mats) else None
            if m not in bake_mats or len(f.verts) < 3:
                continue
            new_verts = []
            for v in f.verts:
                nv = vmap.get(v.index)
                if nv is None:
                    nv = bm_proxy.verts.new(v.co)
                    vmap[v.index] = nv
                new_verts.append(nv)
            try:
                nf = bm_proxy.faces.new(new_verts)
                nf[fid_layer] = len(face_map)
                face_map.append((ob, f_idx))
            except ValueError:
                pass
        tmp.free()

    if not face_map:
        bm_proxy.free()
        return 0.0

    # Weld split vertices purely on the proxy so faceted geometry forms coherent islands
    bmesh.ops.remove_doubles(bm_proxy, verts=list(bm_proxy.verts), dist=2e-4)
    bm_proxy.faces.ensure_lookup_table()
    bm_proxy.loops.layers.uv.new("BakeAtlas")
    pmesh = bpy.data.meshes.new("_painterly_unwrap_proxy")
    bm_proxy.to_mesh(pmesh)
    bm_proxy.free()

    pobj = bpy.data.objects.new("_painterly_unwrap_proxy", pmesh)
    bpy.context.scene.collection.objects.link(pobj)
    prev_uv_sync = bpy.context.scene.tool_settings.use_uv_select_sync
    uv_fill_pct = 0.0
    try:
        bpy.ops.object.select_all(action="DESELECT")
        pobj.select_set(True)
        bpy.context.view_layer.objects.active = pobj
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(
            angle_limit=math.radians(66.0),
            island_margin=ISLAND_GAP * 0.5,
            area_weight=0.0,
            correct_aspect=True,
            scale_to_bounds=True,
        )
        bpy.context.scene.tool_settings.use_uv_select_sync = True
        bpy.ops.uv.pack_islands(
            udim_source="CLOSEST_UDIM",
            rotate=True,
            rotate_method="ANY",
            scale=True,
            merge_overlap=False,
            margin_method="FRACTION",
            margin=ISLAND_GAP,
            shape_method="CONCAVE",
        )
        bpy.ops.object.mode_set(mode="OBJECT")

        p_uv_data = pmesh.uv_layers["BakeAtlas"].data
        fid_attr = pmesh.attributes.get("fid")
        p_verts = pmesh.vertices
        assigned = set()
        area_acc = 0.0
        first_valid_uv = (0.005, 0.005)
        for pp in pmesh.polygons:
            pts_uv = [p_uv_data[li].uv for li in pp.loop_indices]
            for i in range(1, len(pts_uv) - 1):
                a, b, c = pts_uv[0], pts_uv[i], pts_uv[i + 1]
                area_acc += 0.5 * abs((b.x - a.x) * (c.y - a.y) - (c.x - a.x) * (b.y - a.y))
            if fid_attr is None:
                continue
            fid = fid_attr.data[pp.index].value
            if not (0 <= fid < len(face_map)):
                continue
            ob, orig_f_idx = face_map[fid]
            op = ob.data.polygons[orig_f_idx]
            dst_uv = ob.data.uv_layers["BakeAtlas"].data
            mw = ob.matrix_world
            p_loop_pts = [(p_verts[pmesh.loops[li].vertex_index].co, p_uv_data[li].uv) for li in pp.loop_indices]
            if pts_uv:
                first_valid_uv = (float(pts_uv[0].x), float(pts_uv[0].y))
            for li_dst in op.loop_indices:
                wco = mw @ ob.data.vertices[ob.data.loops[li_dst].vertex_index].co
                best_uv = min(p_loop_pts, key=lambda pair: (pair[0] - wco).length_squared)[1]
                dst_uv[li_dst].uv = best_uv
            assigned.add(fid)

        for fid, (ob, orig_f_idx) in enumerate(face_map):
            if fid in assigned:
                continue
            op = ob.data.polygons[orig_f_idx]
            dst_uv = ob.data.uv_layers["BakeAtlas"].data
            for li_dst in op.loop_indices:
                dst_uv[li_dst].uv = first_valid_uv
        uv_fill_pct = area_acc * 100.0
    finally:
        bpy.context.scene.tool_settings.use_uv_select_sync = prev_uv_sync
        bpy.data.objects.remove(pobj, do_unlink=True)
        bpy.data.meshes.remove(pmesh)
    return uv_fill_pct


# ---------------------------------------------------------------------------
# Main Non-Destructive Bake Entry Point
# ---------------------------------------------------------------------------
def bake_model(
    objects,
    name_prefix: str,
    faction: str,
    resolution: int = 1024,
    ao_distance: float = 0.85,
    bevel_radius: float = 0.05,
    tile_meters: float | None = None,
    preserve_materials=None,
    exclude_ao_objects=None,
    samples: int = 32,
    margin: int | None = None,
    albedo_gain: float = 1.0,
):
    """Non-destructively bake opaque materials across `objects` into packed albedo JPEG,
    half-res ORM PNG, and tangent-space normal JPEG on `BakeAtlas` UVs.
    Must be called right before export_scene.gltf without saving back to the .blend.
    """
    mesh_objs = [o for o in objects if o is not None and o.type == "MESH" and len(o.data.polygons) > 0]
    if not mesh_objs:
        return None
    if margin is None:
        margin = max(4, int(round(resolution * ISLAND_GAP)))

    preserve_extra = set(preserve_materials or ())
    exclude_names = set()
    for ex in (exclude_ao_objects or ()):
        exclude_names.add(ex.name if isinstance(ex, bpy.types.Object) else str(ex))

    bake_target_objs = [o for o in mesh_objs if o.name not in exclude_names]
    if not bake_target_objs:
        return None

    used_mats: set[bpy.types.Material] = set()
    orig_uv_per_mat: dict[bpy.types.Material, str | None] = {}
    for ob in bake_target_objs:
        me = ob.data
        orig_active_uv = None
        for uv in me.uv_layers:
            if uv.active_render and uv.name != "BakeAtlas":
                orig_active_uv = uv.name
                break
        if orig_active_uv is None:
            for uv in me.uv_layers:
                if uv.name != "BakeAtlas":
                    orig_active_uv = uv.name
                    break
        mats = list(me.materials)
        for p in me.polygons:
            if 0 <= p.material_index < len(mats):
                m = mats[p.material_index]
                if m is not None:
                    used_mats.add(m)
                    if m not in orig_uv_per_mat and orig_active_uv:
                        orig_uv_per_mat[m] = orig_active_uv

    bake_mats = {m for m in used_mats if not _is_material_preserved(m, preserve_extra)}
    preserved_mats = {m for m in used_mats if m not in bake_mats}
    if not bake_mats:
        print(f"PAINTERLY_BAKE {name_prefix}: nothing to bake (preserved={len(preserved_mats)})")
        return None

    # Deduplicate shared mesh data blocks across bake_target_objs so UV/material edits are isolated
    seen_meshes = set()
    for ob in bake_target_objs:
        if ob.data in seen_meshes:
            ob.data = ob.data.copy()
        seen_meshes.add(ob.data)

    bakeable_objs = [
        ob for ob in bake_target_objs
        if any(
            0 <= p.material_index < len(ob.data.materials) and ob.data.materials[p.material_index] in bake_mats
            for p in ob.data.polygons
        )
    ]
    if not bakeable_objs:
        return None

    scene = bpy.context.scene
    prev_engine = scene.render.engine
    prev_device = scene.cycles.device
    prev_samples = scene.cycles.samples
    prev_denoise = scene.cycles.use_denoising
    prev_img_fmt = scene.render.image_settings.file_format
    prev_img_qual = scene.render.image_settings.quality
    prev_sel = [o for o in bpy.data.objects if o.select_get()]
    prev_act = bpy.context.view_layer.objects.active
    prev_mode = prev_act.mode if prev_act else "OBJECT"
    prev_hide_render = {o: o.hide_render for o in bpy.data.objects}

    brush_imgs = {}
    pass_imgs = {}
    tex_origin = None
    temp_pres_nodes = []
    mat_graphs = {}

    try:
        if prev_act and prev_mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")

        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = samples
        scene.cycles.use_denoising = False

        # Hide everything outside bake_target_objs so excluded FX/emblem geometry never casts bogus AO
        bake_obj_set = set(bake_target_objs)
        for o in bpy.data.objects:
            o.hide_render = (o not in bake_obj_set)

        z_min = float("inf")
        z_max = float("-inf")
        xy_min = Vector((float("inf"), float("inf")))
        xy_max = Vector((float("-inf"), float("-inf")))
        for ob in bakeable_objs:
            mw = ob.matrix_world
            for v in ob.data.vertices:
                wp = mw @ v.co
                z_min = min(z_min, wp.z)
                z_max = max(z_max, wp.z)
                xy_min.x = min(xy_min.x, wp.x)
                xy_max.x = max(xy_max.x, wp.x)
                xy_min.y = min(xy_min.y, wp.y)
                xy_max.y = max(xy_max.y, wp.y)

        span = max(z_max - z_min, xy_max.x - xy_min.x, xy_max.y - xy_min.y, 1.0)
        if tile_meters is None:
            tile_meters = max(0.45, min(2.0, span * 0.25))

        tex_origin = bpy.data.objects.new(f"_{name_prefix}_tex_origin", None)
        tex_origin.location = (0.0, 0.0, 0.0)
        scene.collection.objects.link(tex_origin)

        uv_fill_pct = _unwrap_bake_atlas(bakeable_objs, bake_mats)

        for ob in bakeable_objs:
            me = ob.data
            for uv in me.uv_layers:
                if uv.name != "BakeAtlas":
                    uv.active_render = True
                    break

        arrays = _generate_brush_arrays(256)
        brush_imgs = {k: _make_blender_gray_image(f"_{name_prefix}_brush_{k}", arr, "Non-Color") for k, arr in arrays.items()}

        for m in bake_mats:
            mat_graphs[m] = _build_bake_channels(
                m, faction, brush_imgs, tex_origin,
                z_min, z_max, ao_distance, bevel_radius, tile_meters, samples,
                orig_uv_per_mat.get(m),
            )

        non_baked_slots = {
            m for ob in bakeable_objs for m in ob.data.materials
            if m is not None and m not in bake_mats
        }
        for m in non_baked_slots:
            if m.use_nodes and m.node_tree:
                tn = m.node_tree.nodes.new("ShaderNodeTexImage")
                temp_pres_nodes.append((m.node_tree, tn))

        bpy.ops.object.select_all(action="DESELECT")
        for ob in bakeable_objs:
            ob.hide_set(False)
            ob.select_set(True)
        bpy.context.view_layer.objects.active = bakeable_objs[0]

        pass_imgs["albedo"] = bpy.data.images.new(f"_{name_prefix}_bake_albedo", resolution, resolution, alpha=False, float_buffer=True)
        pass_imgs["albedo"].colorspace_settings.name = "sRGB"
        for pkey in ("ao", "roughness", "metallic", "normal"):
            img = bpy.data.images.new(f"_{name_prefix}_bake_{pkey}", resolution, resolution, alpha=False, float_buffer=True)
            img.colorspace_settings.name = "Non-Color"
            pass_imgs[pkey] = img

        for pass_name in ("albedo", "ao", "roughness", "metallic"):
            target_img = pass_imgs[pass_name]
            for m, (channels, emis, out_node, _os, _on, _bsdf, _bn, bake_tex, _added) in mat_graphs.items():
                nt = m.node_tree
                for l in list(emis.inputs["Color"].links):
                    nt.links.remove(l)
                nt.links.new(channels[pass_name], emis.inputs["Color"])
                for l in list(out_node.inputs["Surface"].links):
                    nt.links.remove(l)
                nt.links.new(emis.outputs["Emission"], out_node.inputs["Surface"])
                bake_tex.image = target_img
                nt.nodes.active = bake_tex
            for nt, tn in temp_pres_nodes:
                tn.image = target_img
                nt.nodes.active = tn

            bpy.ops.object.bake(
                type="EMIT",
                margin=margin,
                margin_type="EXTEND",
                use_clear=True,
                uv_layer="BakeAtlas",
            )

        # 5th pass: Tangent-space Normal bake from continuous world-space Bump relief
        target_img = pass_imgs["normal"]
        for m, (_ch, _em, out_node, _os, _on, bsdf, bump_norm_sock, bake_tex, _added) in mat_graphs.items():
            nt = m.node_tree
            for l in list(bsdf.inputs["Normal"].links):
                nt.links.remove(l)
            if bump_norm_sock is not None:
                nt.links.new(bump_norm_sock, bsdf.inputs["Normal"])
            for l in list(out_node.inputs["Surface"].links):
                nt.links.remove(l)
            nt.links.new(bsdf.outputs["BSDF"], out_node.inputs["Surface"])
            bake_tex.image = target_img
            nt.nodes.active = bake_tex
        for nt, tn in temp_pres_nodes:
            tn.image = target_img
            nt.nodes.active = tn

        bpy.ops.object.bake(
            type="NORMAL",
            normal_space="TANGENT",
            margin=max(margin, 4),
            margin_type="EXTEND",
            use_clear=True,
            uv_layer="BakeAtlas",
        )

        for nt, tn in temp_pres_nodes:
            nt.nodes.remove(tn)
        temp_pres_nodes.clear()

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            alb_jpg = tmp / "painted_albedo.jpg"
            if albedo_gain != 1.0:
                # Holds the whole model's value. Wear lightens every edge, so a model made of many small panels
                # (a truck, the Depot's frame) comes out lighter overall than it was authored; this takes it back.
                gained = np.empty(len(pass_imgs["albedo"].pixels), dtype=np.float32)
                pass_imgs["albedo"].pixels.foreach_get(gained)
                gained = gained.reshape(-1, 4)
                gained[:, :3] *= albedo_gain
                pass_imgs["albedo"].pixels.foreach_set(gained.ravel())
            pass_imgs["albedo"].filepath_raw = str(alb_jpg)
            pass_imgs["albedo"].file_format = "JPEG"
            scene.render.image_settings.file_format = "JPEG"
            scene.render.image_settings.quality = 85
            pass_imgs["albedo"].save()
            alb_kb = alb_jpg.stat().st_size / 1024.0

            packed_albedo = bpy.data.images.load(str(alb_jpg))
            packed_albedo.name = "painted_albedo"
            packed_albedo.colorspace_settings.name = "sRGB"
            packed_albedo.pack()

            def _read_chan(img: bpy.types.Image, ch: int = 0) -> np.ndarray:
                buf = np.empty(resolution * resolution * 4, dtype=np.float32)
                img.pixels.foreach_get(buf)
                return buf.reshape(resolution, resolution, 4)[:, :, ch]

            ao_c = _read_chan(pass_imgs["ao"], 0)
            rgh_c = _read_chan(pass_imgs["roughness"], 0)
            met_c = _read_chan(pass_imgs["metallic"], 0)
            orm_res = max(resolution // 2, 128)
            orm_rgb = _smooth_quantize_orm(ao_c, rgh_c, met_c, orm_res)

            orm_png = tmp / "painted_orm.png"
            _write_png_rgb_or_l(orm_png, orm_rgb)
            orm_kb = orm_png.stat().st_size / 1024.0

            packed_orm = bpy.data.images.load(str(orm_png))
            packed_orm.name = "painted_orm"
            packed_orm.colorspace_settings.name = "Non-Color"
            packed_orm.pack()

            # Normal JPEG (downsampled to <= 512 px, padded neutral (0.5, 0.5, 1.0) in empty areas)
            nbuf = np.empty(resolution * resolution * 4, dtype=np.float32)
            pass_imgs["normal"].pixels.foreach_get(nbuf)
            n_rgb = nbuf.reshape(resolution, resolution, 4)[:, :, :3].copy()
            zero_mask = (n_rgb[:, :, 0] < 0.05) & (n_rgb[:, :, 1] < 0.05) & (n_rgb[:, :, 2] < 0.05)
            n_rgb[zero_mask] = np.array([0.5, 0.5, 1.0], dtype=np.float32)

            norm_res = min(max(resolution // 2, 128), 512)
            if resolution > norm_res:
                step = resolution // norm_res
                n_rgb = n_rgb.reshape(norm_res, step, norm_res, step, 3).mean(axis=(1, 3))
            n_vec = n_rgb * 2.0 - 1.0
            n_len = np.linalg.norm(n_vec, axis=-1, keepdims=True)
            bad_len = n_len[:, :, 0] < 1e-4
            n_vec = n_vec / np.maximum(n_len, 1e-4)
            n_vec[bad_len] = np.array([0.0, 0.0, 1.0], dtype=np.float32)
            n_rgb_out = np.clip(n_vec * 0.5 + 0.5, 0.0, 1.0)

            n_rgba = np.empty((norm_res, norm_res, 4), dtype=np.float32)
            n_rgba[:, :, :3] = n_rgb_out
            n_rgba[:, :, 3] = 1.0
            tmp_nrm = bpy.data.images.new(f"_{name_prefix}_nrm_tmp", norm_res, norm_res, alpha=False, float_buffer=False)
            tmp_nrm.colorspace_settings.name = "Non-Color"
            tmp_nrm.pixels.foreach_set(n_rgba.ravel())
            tmp_nrm.update()

            nrm_jpg = tmp / "painted_normal.jpg"
            tmp_nrm.filepath_raw = str(nrm_jpg)
            tmp_nrm.file_format = "JPEG"
            scene.render.image_settings.file_format = "JPEG"
            scene.render.image_settings.quality = 88
            tmp_nrm.save()
            nrm_kb = nrm_jpg.stat().st_size / 1024.0
            bpy.data.images.remove(tmp_nrm)

            packed_normal = bpy.data.images.load(str(nrm_jpg))
            packed_normal.name = "painted_normal"
            packed_normal.colorspace_settings.name = "Non-Color"
            packed_normal.pack()

        # Build final unified glTF PBR material
        mat_name = f"{name_prefix}_painted_pbr"
        final_mat = bpy.data.materials.get(mat_name)
        if final_mat:
            bpy.data.materials.remove(final_mat)
        final_mat = bpy.data.materials.new(mat_name)
        final_mat.use_nodes = True
        fnt = final_mat.node_tree
        fn = fnt.nodes
        fl = fnt.links
        bsdf = fn.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (1.0, 1.0, 1.0, 1.0)
        bsdf.inputs["Roughness"].default_value = 1.0
        bsdf.inputs["Metallic"].default_value = 1.0

        uv_node = fn.new("ShaderNodeUVMap")
        uv_node.uv_map = "BakeAtlas"

        t_alb = fn.new("ShaderNodeTexImage")
        t_alb.image = packed_albedo
        t_alb.interpolation = "Linear"
        fl.new(uv_node.outputs["UV"], t_alb.inputs["Vector"])
        fl.new(t_alb.outputs["Color"], bsdf.inputs["Base Color"])

        t_orm = fn.new("ShaderNodeTexImage")
        t_orm.image = packed_orm
        t_orm.interpolation = "Linear"
        fl.new(uv_node.outputs["UV"], t_orm.inputs["Vector"])

        sep = fn.new("ShaderNodeSeparateColor")
        fl.new(t_orm.outputs["Color"], sep.inputs["Color"])
        fl.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
        fl.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

        t_nrm = fn.new("ShaderNodeTexImage")
        t_nrm.image = packed_normal
        t_nrm.interpolation = "Linear"
        fl.new(uv_node.outputs["UV"], t_nrm.inputs["Vector"])

        nmap = fn.new("ShaderNodeNormalMap")
        nmap.space = "TANGENT"
        nmap.uv_map = "BakeAtlas"
        nmap.inputs["Strength"].default_value = 0.85
        fl.new(t_nrm.outputs["Color"], nmap.inputs["Color"])
        fl.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

        ng_name = "glTF Material Output"
        ng = bpy.data.node_groups.get(ng_name)
        if ng is None:
            ng = bpy.data.node_groups.new(ng_name, "ShaderNodeTree")
            ng.interface.new_socket(name="Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
        elif "Occlusion" not in [s.name for s in ng.interface.items_tree]:
            ng.interface.new_socket(name="Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
        grp = fn.new("ShaderNodeGroup")
        grp.node_tree = ng
        fl.new(sep.outputs["Red"], grp.inputs["Occlusion"])

        for ob in bakeable_objs:
            me = ob.data
            old_mats = list(me.materials)
            new_mats = []
            slot_remap = {}
            baked_slot_idx = None

            for idx, m in enumerate(old_mats):
                if m in bake_mats or m is None or m not in preserved_mats:
                    if baked_slot_idx is None:
                        baked_slot_idx = len(new_mats)
                        new_mats.append(final_mat)
                    slot_remap[idx] = baked_slot_idx
                else:
                    existing_idx = next((ni for ni, nm in enumerate(new_mats) if nm == m), None)
                    if existing_idx is None:
                        existing_idx = len(new_mats)
                        new_mats.append(m)
                    slot_remap[idx] = existing_idx

            if new_mats:
                remapped = [slot_remap.get(p.material_index, 0) for p in me.polygons]
                me.materials.clear()
                for m in new_mats:
                    me.materials.append(m)
                for p, ni in zip(me.polygons, remapped):
                    p.material_index = ni

            preserved_needs_uv = any(
                m in preserved_mats and m.use_nodes and m.node_tree and
                any(n.type == "TEX_IMAGE" for n in m.node_tree.nodes)
                for m in me.materials if m is not None
            )
            uv_ba = me.uv_layers.get("BakeAtlas")
            if uv_ba is not None:
                me.uv_layers.active = uv_ba
                uv_ba.active_render = True
                if not preserved_needs_uv:
                    for uv in list(me.uv_layers):
                        if uv.name != "BakeAtlas":
                            me.uv_layers.remove(uv)

        print(
            f"PAINTERLY_BAKE {name_prefix}: res={resolution} uv_fill={uv_fill_pct:.1f}% baked_mats={len(bake_mats)} "
            f"preserved_mats={len(preserved_mats)} albedo={alb_kb:.1f}KB orm={orm_kb:.1f}KB normal={nrm_kb:.1f}KB"
        )
        return final_mat

    finally:
        for m, (_ch, _em, out_node, orig_surface, orig_normal, bsdf, _bn, _bt, added_nodes) in mat_graphs.items():
            if m is None or m.name not in bpy.data.materials or not m.node_tree:
                continue
            nt = m.node_tree
            for l in list(out_node.inputs["Surface"].links):
                nt.links.remove(l)
            if orig_surface is not None:
                nt.links.new(orig_surface, out_node.inputs["Surface"])
            if bsdf is not None:
                for l in list(bsdf.inputs["Normal"].links):
                    nt.links.remove(l)
                if orig_normal is not None:
                    nt.links.new(orig_normal, bsdf.inputs["Normal"])
            for n in added_nodes:
                if n.name in nt.nodes:
                    nt.nodes.remove(n)
        for nt, tn in temp_pres_nodes:
            if tn.name in nt.nodes:
                nt.nodes.remove(tn)
        for im in list(brush_imgs.values()) + list(pass_imgs.values()):
            if im is not None and im.name in bpy.data.images:
                bpy.data.images.remove(im)
        if tex_origin is not None and tex_origin.name in bpy.data.objects:
            bpy.data.objects.remove(tex_origin, do_unlink=True)

        for o, hr in prev_hide_render.items():
            if o.name in bpy.data.objects:
                o.hide_render = hr

        bpy.ops.object.select_all(action="DESELECT")
        for o in prev_sel:
            if o.name in bpy.data.objects:
                o.select_set(True)
        bpy.context.view_layer.objects.active = prev_act if (prev_act and prev_act.name in bpy.data.objects) else None

        scene.render.engine = prev_engine
        if hasattr(scene, "cycles"):
            scene.cycles.device = prev_device
            scene.cycles.samples = prev_samples
            scene.cycles.use_denoising = prev_denoise
        scene.render.image_settings.file_format = prev_img_fmt
        scene.render.image_settings.quality = prev_img_qual


# ---------------------------------------------------------------------------
# Whole-collection bake for buildings and vehicles
# ---------------------------------------------------------------------------
def offset_coplanar_faces(obj_names, mat_name: str = "sensor_red", offset: float = 0.002) -> None:
    """Nudges the faces of one material (an emblem's glowing eyes) slightly proud of the faces they lie on, so the
    two never fight for the same depth. Only vertices that belong to that material alone are moved."""
    for name in obj_names:
        ob = bpy.data.objects.get(name)
        if ob is None or ob.type != "MESH":
            continue
        idx = next((i for i, m in enumerate(ob.data.materials) if m and m.name == mat_name), None)
        if idx is None:
            continue
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        moved = {}
        for f in bm.faces:
            if f.material_index != idx:
                continue
            for v in f.verts:
                if v not in moved and all(lf.material_index == idx for lf in v.link_faces):
                    moved[v] = f.normal.copy()
        for v, nrm in moved.items():
            if nrm.length > 1e-4:
                v.co += nrm.normalized() * offset
        bm.to_mesh(ob.data)
        bm.free()
        ob.data.update()


def lift_coplanar_inlays(objects, offset: float = 0.002) -> int:
    """Finds faces of one material lying exactly on faces of another in the same object (a marble floor laid on a
    brass slab, a stripe on a plate) and lifts the smaller patch `offset` metres off the larger. As separate
    materials the two were drawn in a fixed order, so the inlay showed; baked into one material they would fight
    for the same depth. Returns how many patches were lifted."""
    lifted = 0
    for ob in objects:
        if ob is None or ob.type != "MESH" or len(ob.data.materials) < 2:
            continue
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        planes = {}
        for f in bm.faces:
            n = f.normal
            if n.length < 0.5:
                continue
            key = (round(n.x, 2), round(n.y, 2), round(n.z, 2), round(n.dot(f.calc_center_median()), 3))
            planes.setdefault(key, {}).setdefault(f.material_index, []).append(f)
        moves = {}
        for key, by_mat in planes.items():
            if len(by_mat) < 2:
                continue
            boxes = {}
            for mi, faces in by_mat.items():
                pts = [v.co for f in faces for v in f.verts]
                boxes[mi] = (Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))),
                             Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts))),
                             sum(f.calc_area() for f in faces))
            base = max(boxes, key=lambda mi: boxes[mi][2])
            lo, hi, _area = boxes[base]
            normal = Vector(key[:3]).normalized()
            for mi, (ilo, ihi, _a) in boxes.items():
                if mi == base:
                    continue
                inside = all(ilo[i] >= lo[i] - 1e-4 and ihi[i] <= hi[i] + 1e-4 for i in range(3))
                if not inside:
                    continue
                lifted += 1
                for f in by_mat[mi]:
                    for v in f.verts:
                        moves.setdefault(v, normal)
        for v, normal in moves.items():
            v.co += normal * offset
        if moves:
            bm.to_mesh(ob.data)
            ob.data.update()
        bm.free()
    return lifted


def bake_collection(
    collection: str,
    name_prefix: str,
    faction: str,
    skip=(),
    preserve_materials=(),
    emblem_suffixes=("_fang",),
    **bake_args,
):
    """Bakes every mesh of a collection into one painted material, as `bake_model` does, choosing what to leave out:

    - objects named in `skip`;
    - emblems (names ending in `emblem_suffixes`), which stay crisp flat decals, with their glowing eyes nudged proud;
    - parts scaled to nothing on frame 0 (smoke puffs, sparks, parts that only appear in a clip);
    - parts made only of glowing or see-through materials.

    Those keep their own materials and cast no baked shade. Glass, lens and hazard-paint materials are kept as they are on
    every part: hazard stripes are faces too small to survive in the atlas at the distance the game is played from. Call it on frame 0, right before the glTF export, and never save the .blend afterwards.
    """
    meshes = [o for o in bpy.data.collections[collection].all_objects if o.type == "MESH"]
    preserve = set(preserve_materials)
    for ob in meshes:
        for m in ob.data.materials:
            if m is not None and any(k in m.name.lower() for k in ("glass", "lens", "hazard")):
                preserve.add(m.name)
    emblems = [o.name for o in meshes if o.name.endswith(tuple(emblem_suffixes))]
    offset_coplanar_faces(emblems)
    left_out = set(skip) | set(emblems)
    for ob in meshes:
        mats = [m for m in ob.data.materials if m is not None]
        if min(abs(s) for s in ob.matrix_world.to_scale()) < 0.02:
            left_out.add(ob.name)
        elif mats and all(_is_material_preserved(m, preserve) for m in mats):
            left_out.add(ob.name)
    inlays = lift_coplanar_inlays([o for o in meshes if o.name not in left_out])
    print(f"PAINTERLY_BAKE {name_prefix}: lifted {inlays} coplanar inlays")
    args = dict(resolution=1024, ao_distance=1.35, bevel_radius=0.09, tile_meters=1.5, samples=32)
    args.update(bake_args)
    print(f"PAINTERLY_BAKE {name_prefix}: left out {sorted(left_out)}")
    return bake_model(meshes, name_prefix, faction=faction, preserve_materials=preserve,
                      exclude_ao_objects=left_out, **args)
