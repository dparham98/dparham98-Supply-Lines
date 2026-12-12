#!/usr/bin/env python3
"""Draws the frame art of the main menu's skin options (docs/MENU_SKINS.md) into assets/ui/menu_skins/<skin>/.

Every picture is a nine-patch: its corners keep their size and its edges and middle stretch (or tile, where the skin
says so), so one small picture frames a panel of any size. The margins each one is cut at are in MARGINS below and in
scripts/tools/build_menu_skins.gd, which makes the Godot styles from these files.

    python3 scripts/tools/make_menu_skin_art.py            # every skin
    python3 scripts/tools/make_menu_skin_art.py rail_yard  # one

Needs numpy, scipy and Pillow. Metal frames are lit as height fields (a light from the top left); line frames are drawn
four times larger and scaled down. Everything is seeded, so a rerun draws the same pixels.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "assets", "ui", "menu_skins")
SS = 4  # drawn this many times larger, then scaled down

FACTION = {"neutral": None, "cyborgs": (0.86, 0.2, 0.14), "knights": (0.28, 0.52, 0.95)}


# --- helpers -----------------------------------------------------------------------------------------------------

def grid(w, h):
    """Pixel-centre coordinates (x, y) at SS scale, origin at the picture's centre, in 1x pixels."""
    ys, xs = np.mgrid[0:h * SS, 0:w * SS].astype(np.float64)
    return (xs + 0.5) / SS - w / 2, (ys + 0.5) / SS - h / 2


def sdf_chamfer(x, y, hx, hy, c):
    box = np.maximum(np.abs(x) - hx, np.abs(y) - hy)
    cut = (np.abs(x) + np.abs(y) - (hx + hy - c)) / np.sqrt(2)
    return np.maximum(box, cut)


def sdf_round(x, y, hx, hy, r):
    qx = np.abs(x) - (hx - r)
    qy = np.abs(y) - (hy - r)
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r


def cover(d):
    """Coverage of a shape from its signed distance (negative inside), anti-aliased over one SS pixel."""
    return np.clip(0.5 - d * SS, 0, 1)


def noise(w, h, sigma, seed, aniso=(1, 1)):
    rng = np.random.default_rng(seed)
    n = rng.standard_normal((h * SS, w * SS))
    n = ndimage.gaussian_filter(n, (sigma * SS * aniso[1], sigma * SS * aniso[0]), mode="wrap")
    return n / (n.std() + 1e-9)


def shade(height, albedo, light=(-0.55, -0.75, 0.95), ambient=0.32, diffuse=0.78, spec=0.35, power=28,
          spec_colour=(1, 1, 1)):
    gy, gx = np.gradient(height * SS)
    n = np.dstack([-gx, -gy, np.full_like(height, 1.0)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    lv = np.array(light, dtype=np.float64)
    lv /= np.linalg.norm(lv)
    half = lv + np.array([0, 0, 1.0])
    half /= np.linalg.norm(half)
    lit = np.clip((n * lv).sum(2), 0, 1)
    hi = np.clip((n * half).sum(2), 0, 1) ** power
    col = albedo * (ambient + diffuse * lit)[..., None] + spec * hi[..., None] * np.array(spec_colour)
    return col


def finish(rgb, alpha, w, h, path):
    img = np.dstack([np.clip(rgb, 0, 1), np.clip(alpha, 0, 1)])
    # premultiply before scaling down so transparent pixels don't bleed dark fringes
    pm = img.copy()
    pm[..., :3] *= pm[..., 3:4]
    big = Image.fromarray((pm * 255 + 0.5).astype(np.uint8), "RGBA")
    small = np.asarray(big.resize((w, h), Image.LANCZOS)).astype(np.float64) / 255
    a = small[..., 3:4]
    small[..., :3] = np.where(a > 1e-4, small[..., :3] / np.maximum(a, 1e-4), 0)
    out = Image.fromarray((np.clip(small, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    out.save(path, optimize=True)
    print("wrote", os.path.relpath(path, ROOT), out.size)


def dome(x, y, cx, cy, r):
    d2 = (x - cx) ** 2 + (y - cy) ** 2
    return np.sqrt(np.clip(r * r - d2, 0, None)), np.sqrt(d2) - r


def mix(a, b, t):
    t = np.asarray(t)[..., None] if np.ndim(t) else t
    return np.asarray(a) * (1 - t) + np.asarray(b) * t


def corners(w, h, inset):
    hx, hy = w / 2 - inset, h / 2 - inset
    return [(-hx, -hy), (hx, -hy), (-hx, hy), (hx, hy)]


# --- Rail Yard: riveted gunmetal, chamfered corners, safety amber ----------------------------------------------

STEEL = np.array([0.34, 0.36, 0.38])
STEEL_DARK = np.array([0.105, 0.112, 0.12])
AMBER = np.array([0.93, 0.63, 0.12])


def steel_frame(w, h, band, chamfer, rivets, fill, seed, stripe=None, gussets=False, path=None, rivet=2.6):
    x, y = grid(w, h)
    d = sdf_chamfer(x, y, w / 2 - 1, h / 2 - 1, chamfer)
    t = -d  # depth into the shape
    n = noise(w, h, 0.6, seed) * 0.5 + noise(w, h, 3.0, seed + 1) * 0.5
    bevel = 2.2
    plate = np.clip(np.minimum(t / bevel, (band - t) / bevel), 0, 1)
    height = np.where(t < band, 1.6 * plate, 0.0)
    # a groove where the band meets the inset plate
    groove = np.exp(-((t - band - 0.8) ** 2) / 0.5)
    height -= 0.6 * groove
    albedo = np.where((t < band)[..., None], STEEL * (1 + 0.07 * n)[..., None], STEEL_DARK * (1 + 0.05 * n)[..., None])
    if gussets:
        for cx, cy in corners(w, h, 0):
            # triangular plate in each corner: |x-cx|+|y-cy| < g
            g = band * 2.4
            inside = (np.abs(x - cx) + np.abs(y - cy) < g) & (t > 0)
            gh = np.clip((g - (np.abs(x - cx) + np.abs(y - cy))) / bevel, 0, 1) * 0.9
            height = np.where(inside, np.maximum(height, 1.6 + gh), height)
    if stripe is not None:
        s = np.exp(-((t - band * 0.55) ** 2) / (0.9 ** 2))
        albedo = mix(albedo, np.array(stripe) * 0.95, np.clip(s * 1.2, 0, 1) * (t > 0))
    for cx, cy in rivets:
        hgt, dd = dome(x, y, cx, cy, rivet)
        height = np.where(dd < 0, np.maximum(height, 1.6 + hgt * 0.8), height)
        albedo = np.where((dd < 0)[..., None], STEEL * 1.12, albedo)
    rgb = shade(height, albedo, spec=0.28, power=22)
    rgb *= (1 - 0.55 * np.exp(-(t ** 2) / 0.6))[..., None]
    # scratches of light wear along the outer edge
    rgb += (np.exp(-(t ** 2) / 0.8) * 0.12)[..., None] * (t > 0)[..., None]
    alpha = cover(d)
    if fill is not None:
        alpha = np.where(t >= band, alpha * fill, alpha)
    else:
        alpha = np.where(t >= band + 1.5, 0, alpha)
    finish(rgb, alpha, w, h, path)


def flank_rivets(w, h, band, chamfer):
    """Two rivets at each corner, on the middle of the band, either side of the chamfer."""
    pts = []
    mid = 1 + band / 2
    along = chamfer + band * 0.9
    for sx in (-1, 1):
        for sy in (-1, 1):
            pts.append((sx * (w / 2 - mid), sy * (h / 2 - along)))
            pts.append((sx * (w / 2 - along), sy * (h / 2 - mid)))
    return pts


def steel_button(w, h, state, path, primary=False):
    x, y = grid(w, h)
    d = sdf_chamfer(x, y, w / 2 - 1, h / 2 - 1, 5)
    t = -d
    n = noise(w, h, 0.5, 11) * 0.6 + noise(w, h, 2.5, 12) * 0.4
    bevel = 2.4
    raised = np.clip(t / bevel, 0, 1)
    if state == "pressed":
        height = -1.2 * raised
    else:
        height = 1.4 * raised
    base = AMBER if primary else STEEL * 0.78
    if state == "disabled":
        base = STEEL * 0.42 if not primary else AMBER * 0.38
    if state == "hover":
        base = base * 1.18
    if state == "pressed":
        base = base * 0.82
    albedo = base * (1 + 0.06 * n)[..., None]
    if primary:
        # hazard stripes at both ends, inside the corner columns
        end = (np.abs(x) > w / 2 - 12) & (t > 1.5)
        band = ((x + y) % 6.0) < 3.0
        albedo = np.where((end & band)[..., None], np.array([0.08, 0.075, 0.07]), albedo)
    rgb = shade(height, albedo, spec=0.22, power=18)
    if state in ("hover", "pressed") and not primary:
        # hover: an amber rim; pressed (a chosen toggle too): the rim and a warm cast on the sunken plate
        rim = np.exp(-((t - 0.8) ** 2) / 0.5)
        rgb = mix(rgb, AMBER * 1.15, np.clip(rim, 0, 1) * 0.9)
        if state == "pressed":
            rgb = rgb * 0.75 + AMBER * 0.16
    finish(rgb, cover(d), w, h, path)


def rail_yard():
    o = os.path.join(OUT, "rail_yard")
    steel_frame(96, 96, 12, 10, flank_rivets(96, 96, 12, 10), 0.95, 1, path=os.path.join(o, "panel.png"))
    steel_frame(96, 96, 6, 6, [], 0.97, 2, path=os.path.join(o, "list.png"))
    steel_frame(120, 120, 13, 13, corners(120, 120, 13), None, 3, gussets=True, rivet=3.0,
                path=os.path.join(o, "tile_frame.png"))
    for f, col in FACTION.items():
        steel_frame(160, 160, 18, 18, corners(160, 160, 17) + flank_rivets(160, 160, 18, 30), None, 4,
                    stripe=col or AMBER, gussets=True, rivet=3.2, path=os.path.join(o, "card_frame_%s.png" % f))
    for s in ["normal", "hover", "pressed", "disabled"]:
        steel_button(48, 40, s, os.path.join(o, "button_%s.png" % s))
        steel_button(64, 44, s, os.path.join(o, "primary_%s.png" % s), primary=True)
    steel_frame(28, 28, 3, 3, [], 0.96, 5, path=os.path.join(o, "key_badge.png"))


# --- Brass & Glass: polished brass bezels, screws, smoked glass ----------------------------------------------------

BRASS = np.array([0.80, 0.60, 0.27])
GLASS = np.array([0.045, 0.05, 0.055])


def brass_light(height, albedo, spec=0.9):
    # polished metal: strong, tight highlight and a dark/bright banding from the normal (a fake reflection)
    gy, gx = np.gradient(height * SS)
    n = np.dstack([-gx, -gy, np.ones_like(height)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    up = -n[..., 1]  # facing up the picture
    left = -n[..., 0]
    env = 0.55 + 0.55 * up + 0.25 * left
    env = np.clip(env, 0.15, 1.35)
    col = albedo * env[..., None]
    lv = np.array([-0.5, -0.7, 0.9])
    lv /= np.linalg.norm(lv)
    half = lv + np.array([0, 0, 1.0])
    half /= np.linalg.norm(half)
    hi = np.clip((n * half).sum(2), 0, 1) ** 60
    return col + spec * hi[..., None] * np.array([1.0, 0.93, 0.78])


def screw(x, y, cx, cy, r, angle):
    hgt, dd = dome(x, y, cx, cy, r)
    ca, sa = np.cos(angle), np.sin(angle)
    u = (x - cx) * ca + (y - cy) * sa
    slot = (np.abs(u) < 0.45) & (dd < -0.6)
    return hgt * 0.7, dd, slot


def brass_frame(w, h, band, radius, screws, fill, seed, enamel=None, inner_bead=False, path=None):
    x, y = grid(w, h)
    d = sdf_round(x, y, w / 2 - 1, h / 2 - 1, radius)
    t = -d
    prof = np.clip(t / band, 0, 1)
    height = np.where(t < band, 2.2 * np.sin(np.pi * prof) ** 0.7, 0.0)
    if inner_bead:
        bead = np.exp(-((t - band - 2.2) ** 2) / 1.1)
        height += 0.9 * bead
    n = noise(w, h, 2.5, seed)
    albedo = BRASS * (1 + 0.025 * n)[..., None]
    slots = np.zeros_like(x, dtype=bool)
    for i, (cx, cy) in enumerate(screws):
        hgt, dd, slot = screw(x, y, cx, cy, 3.4, 0.7 + i * 1.1)
        height = np.where(dd < 0, np.maximum(height, 1.0 + hgt), height)
        slots |= slot
    rgb = brass_light(height, albedo)
    rgb = np.where(slots[..., None], BRASS * 0.18, rgb)
    alpha = cover(d)
    inside = t >= band + (3.6 if inner_bead else 0.6)
    if enamel is not None:
        ring = (t > band + 0.4) & (t < band + 3.2)
        rgb = np.where(ring[..., None], np.array(enamel) * 0.85, rgb)
        inside = t >= band + 3.2
    if fill is not None:
        # smoked glass: dark, a little lighter at the top
        gl = GLASS * (1.0 + 0.6 * np.clip(-y / h + 0.5, 0, 1))[..., None]
        rgb = np.where(inside[..., None], gl, rgb)
        alpha = np.where(inside, alpha * fill, alpha)
    else:
        alpha = np.where(inside, 0, alpha)
    finish(rgb, alpha, w, h, path)


def brass_button(w, h, state, path, primary=False):
    x, y = grid(w, h)
    d = sdf_round(x, y, w / 2 - 1, h / 2 - 1, 8)
    t = -d
    rim = 3.2
    prof = np.clip(t / rim, 0, 1)
    height = np.where(t < rim, 1.5 * np.sin(np.pi * prof) ** 0.8, 0)
    face = primary or state == "pressed"
    albedo = np.broadcast_to(BRASS, x.shape + (3,)).copy()
    if state == "disabled":
        albedo *= 0.45
    rgb = brass_light(height, albedo, spec=0.8 if state != "disabled" else 0.2)
    inner = t >= rim
    if face:
        v = np.clip(y / h + 0.5, 0, 1)
        lift = {"normal": 1.05, "hover": 1.25, "pressed": 0.8, "disabled": 0.5}[state]
        fc = albedo * ((1.25 - 0.5 * v) * lift)[..., None]
        # an engraved line just inside the rim
        eng = np.exp(-((t - rim - 2.4) ** 2) / 0.35)
        fc = fc * (1 - 0.45 * eng)[..., None]
        rgb = np.where(inner[..., None], fc, rgb)
    else:
        gl = GLASS * (1.2 + 0.8 * np.clip(-y / h + 0.5, 0, 1))[..., None]
        if state == "hover":
            glow = 0.18 + 0.4 * np.exp(-np.clip(t - rim, 0, None) / 5.0)
            gl = gl + glow[..., None] * np.array([1.0, 0.62, 0.2])
        rgb = np.where(inner[..., None], gl, rgb)
    alpha = cover(d)
    if state == "disabled" and not face:
        alpha = alpha * 0.85
    finish(rgb, alpha, w, h, path)


def brass_and_glass():
    o = os.path.join(OUT, "brass_and_glass")
    brass_frame(96, 96, 9, 14, corners(96, 96, 7.5), 0.93, 21, path=os.path.join(o, "panel.png"))
    brass_frame(80, 80, 4, 8, [], 0.96, 22, path=os.path.join(o, "list.png"))
    brass_frame(120, 120, 10, 16, corners(120, 120, 8.5), None, 23, inner_bead=True,
                path=os.path.join(o, "tile_frame.png"))
    for f, col in FACTION.items():
        brass_frame(160, 160, 13, 20, corners(160, 160, 10.5), None, 24, enamel=col or (0.12, 0.42, 0.38),
                    inner_bead=False, path=os.path.join(o, "card_frame_%s.png" % f))
    for s in ["normal", "hover", "pressed", "disabled"]:
        brass_button(48, 40, s, os.path.join(o, "button_%s.png" % s))
        brass_button(64, 44, s, os.path.join(o, "primary_%s.png" % s), primary=True)
    brass_frame(28, 28, 3, 6, [], 0.95, 25, path=os.path.join(o, "key_badge.png"))


# --- Field Map: blueprint paper, white rules, survey marks ---------------------------------------------------------

NAVY = (14, 36, 62)
INK = (228, 238, 246)
MARKER = (217, 80, 47)


def canvas(w, h):
    return Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))


def down(img, w, h, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.resize((w, h), Image.LANCZOS).save(path, optimize=True)
    print("wrote", os.path.relpath(path, ROOT), (w, h))


def rgba(c, a):
    return (int(c[0]), int(c[1]), int(c[2]), int(a * 255))


def blueprint_grid(draw, w, h, minor=10, major=40, offset=0, alpha_minor=0.10, alpha_major=0.2):
    for i in range(0, max(w, h) + 1):
        if i % minor:
            continue
        a = alpha_major if (i - offset) % major == 0 else alpha_minor
        if i <= w:
            draw.line([(i * SS, 0), (i * SS, h * SS)], fill=rgba(INK, a), width=SS)
        if i <= h:
            draw.line([(0, i * SS), (w * SS, i * SS)], fill=rgba(INK, a), width=SS)


def field_panel(w, m, path, paper=0.94, grid_on=True):
    img = canvas(w, w)
    dr = ImageDraw.Draw(img)
    dr.rectangle([0, 0, w * SS, w * SS], fill=rgba(NAVY, paper))
    if grid_on:
        blueprint_grid(dr, w, w, offset=m)
    # the margin line and a faint outer line
    i = 6 * SS
    dr.rectangle([i, i, w * SS - i - 1, w * SS - i - 1], outline=rgba(INK, 0.85), width=SS)
    dr.rectangle([SS, SS, w * SS - SS - 1, w * SS - SS - 1], outline=rgba(INK, 0.28), width=SS)
    # crop marks in the corners
    for cx, cy, sx, sy in [(0, 0, 1, 1), (w, 0, -1, 1), (0, w, 1, -1), (w, w, -1, -1)]:
        px, py = cx * SS + sx * 6 * SS, cy * SS + sy * 6 * SS
        dr.line([(px, py), (px + sx * 12 * SS, py)], fill=rgba(INK, 1), width=2 * SS)
        dr.line([(px, py), (px, py + sy * 12 * SS)], fill=rgba(INK, 1), width=2 * SS)
    down(img, w, w, path)


def survey_mark(dr, cx, cy, r, colour, fill=None):
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], outline=colour, width=SS, fill=fill)
    dr.line([(cx - r * 1.6, cy), (cx + r * 1.6, cy)], fill=colour, width=SS)
    dr.line([(cx, cy - r * 1.6), (cx, cy + r * 1.6)], fill=colour, width=SS)


def field_frame(w, path, marker=None, ticks=True):
    img = canvas(w, w)
    dr = ImageDraw.Draw(img)
    o, i = 4 * SS, 9 * SS
    dr.rectangle([o, o, w * SS - o - 1, w * SS - o - 1], outline=rgba(INK, 0.55), width=SS)
    dr.rectangle([i, i, w * SS - i - 1, w * SS - i - 1], outline=rgba(INK, 0.95), width=2 * SS)
    if ticks:
        # a ruler between the two lines: a tick every 10 px, tiling with the edges
        for k in range(0, w + 1, 10):
            for (a, b) in [((k * SS, o), (k * SS, o + 3 * SS)), ((k * SS, w * SS - o), (k * SS, w * SS - o - 3 * SS)),
                           ((o, k * SS), (o + 3 * SS, k * SS)), ((w * SS - o, k * SS), (w * SS - o - 3 * SS, k * SS))]:
                if 14 * SS < a[0] < (w - 14) * SS or 14 * SS < a[1] < (w - 14) * SS:
                    dr.line([a, b], fill=rgba(INK, 0.55), width=SS)
    for cx, cy in [(i, i), (w * SS - i, i), (i, w * SS - i), (w * SS - i, w * SS - i)]:
        fill = rgba(marker, 1) if marker else rgba(NAVY, 1)
        survey_mark(dr, cx, cy, 4.5 * SS, rgba(INK, 1), fill=fill)
    down(img, w, w, path)


def field_button(w, h, state, path, primary=False):
    img = canvas(w, h)
    dr = ImageDraw.Draw(img)
    box = [SS * 2, SS * 2, w * SS - SS * 2 - 1, h * SS - SS * 2 - 1]
    fills = {"normal": rgba(NAVY, 0.85), "hover": rgba((30, 84, 120), 0.95), "pressed": rgba(INK, 1),
             "disabled": rgba(NAVY, 0.6)}
    line = {"normal": rgba(INK, 0.75), "hover": rgba(INK, 1), "pressed": rgba(INK, 1), "disabled": rgba(INK, 0.25)}
    if primary:
        fills = {"normal": rgba(MARKER, 1), "hover": rgba((240, 104, 66), 1), "pressed": rgba((170, 58, 32), 1),
                 "disabled": rgba((110, 62, 52), 0.8)}
        line = {k: rgba(INK, 0.9 if k != "disabled" else 0.3) for k in fills}
    dr.rectangle(box, fill=fills[state], outline=line[state], width=SS)
    # corner ticks just outside the box
    for cx, cy, sx, sy in [(box[0], box[1], -1, -1), (box[2], box[1], 1, -1), (box[0], box[3], -1, 1),
                           (box[2], box[3], 1, 1)]:
        dr.line([(cx, cy), (cx + sx * 2 * SS, cy)], fill=line[state], width=SS)
        dr.line([(cx, cy), (cx, cy + sy * 2 * SS)], fill=line[state], width=SS)
    down(img, w, h, path)


def field_map():
    o = os.path.join(OUT, "field_map")
    field_panel(80, 20, os.path.join(o, "panel.png"))
    field_panel(48, 12, os.path.join(o, "list.png"), paper=0.97, grid_on=False)
    field_frame(120, os.path.join(o, "tile_frame.png"))
    for f, col in FACTION.items():
        c = tuple(int(v * 255) for v in col) if col else MARKER
        field_frame(160, os.path.join(o, "card_frame_%s.png" % f), marker=c)
    for s in ["normal", "hover", "pressed", "disabled"]:
        field_button(48, 40, s, os.path.join(o, "button_%s.png" % s))
        field_button(64, 44, s, os.path.join(o, "primary_%s.png" % s), primary=True)
    field_button(28, 28, "normal", os.path.join(o, "key_badge.png"))


# --- Command Glass: dark glass, cut corners, luminous brackets -----------------------------------------------------

CYAN = (88, 214, 232)


def cut_poly(w, h, c, inset=0):
    a, b = inset, inset
    W, H = w - inset, h - inset
    return [(a + c, b), (W, b), (W, H - c), (W - c, H), (a, H), (a, b + c)]


def glass_frame(w, c, path, colour=CYAN, fill=None, bracket=22):
    S = SS
    img = canvas(w, w)
    dr = ImageDraw.Draw(img)
    poly = [(px * S, py * S) for px, py in cut_poly(w, w, c, 3)]
    if fill is not None:
        dr.polygon(poly, fill=(6, 14, 22, int(fill * 255)))
    dr.line(poly + [poly[0]], fill=rgba(colour, 0.38), width=S)
    # bright brackets on the two cut corners and the two square ones
    br = Image.new("RGBA", img.size, (0, 0, 0, 0))
    bd = ImageDraw.Draw(br)
    i = 3
    segs = [
        [(i, i + c + bracket), (i, i + c), (i + c, i), (i + c + bracket, i)],
        [(w - i - bracket, i), (w - i, i), (w - i, i + bracket)],
        [(w - i, w - i - c - bracket), (w - i, w - i - c), (w - i - c, w - i), (w - i - c - bracket, w - i)],
        [(i + bracket, w - i), (i, w - i), (i, w - i - bracket)],
    ]
    for s in segs:
        bd.line([(px * S, py * S) for px, py in s], fill=rgba(colour, 1), width=2 * S, joint="curve")
    glow = br.filter(ImageFilter.GaussianBlur(3 * S))
    img = Image.alpha_composite(img, glow)
    img = Image.alpha_composite(img, glow)
    img = Image.alpha_composite(img, br)
    down(img, w, w, path)


def command_glass():
    o = os.path.join(OUT, "command_glass")
    glass_frame(120, 14, os.path.join(o, "tile_frame.png"))
    for f, col in FACTION.items():
        c = tuple(int(v * 255) for v in col) if col else CYAN
        glass_frame(160, 20, os.path.join(o, "card_frame_%s.png" % f), colour=c, bracket=30)


SKINS = {"rail_yard": rail_yard, "brass_and_glass": brass_and_glass, "field_map": field_map,
         "command_glass": command_glass}

if __name__ == "__main__":
    for name in sys.argv[1:] or SKINS:
        SKINS[name]()
