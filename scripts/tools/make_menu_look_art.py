#!/usr/bin/env python3
"""Draws the frames of the main menu's look, Command Glass (docs/MENU_LOOK.md), in each of its colours, into
assets/ui/menu_look/<colour>/: the frame round a front-screen tile and the frame round a faction card, one for each
faction and a neutral one for anything else.

Each picture is a nine-patch: its corners keep their size and its edges and middle stretch, so one small picture frames
a panel of any size. The margins they are cut at are in scripts/tools/build_menu_look.gd, which makes the Godot styles.

    python3 scripts/tools/make_menu_look_art.py          # every colour
    python3 scripts/tools/make_menu_look_art.py gold     # one

Needs Pillow. The lines are drawn four times larger and scaled down, so they stay smooth.
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "assets", "ui", "menu_look")
SS = 4  # drawn this many times larger, then scaled down

## The colour of each look's lines, by colour id (GameSettings.MENU_COLOURS).
COLOURS = {"teal": (88, 214, 232), "red": (200, 52, 38), "gold": (232, 186, 92)}
## A faction card's frame keeps its faction's colour in every look; anything else takes the look's.
FACTIONS = {"cyborgs": (219, 51, 36), "knights": (71, 133, 242)}


def canvas(w, h):
    return Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))


def down(img, w, h, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.resize((w, h), Image.LANCZOS).save(path, optimize=True)
    print("wrote", os.path.relpath(path, ROOT), (w, h))


def rgba(c, a):
    return (int(c[0]), int(c[1]), int(c[2]), int(a * 255))


def cut_poly(w, h, c, inset=0):
    """A rectangle with its top-left and bottom-right corners cut off at 45 degrees."""
    a, b = inset, inset
    W, H = w - inset, h - inset
    return [(a + c, b), (W, b), (W, H - c), (W - c, H), (a, H), (a, b + c)]


def glass_frame(w, c, path, colour, bracket=22):
    """A thin, faint edge round a cut-cornered square, with bright, glowing brackets at the four corners."""
    S = SS
    img = canvas(w, w)
    dr = ImageDraw.Draw(img)
    poly = [(px * S, py * S) for px, py in cut_poly(w, w, c, 3)]
    dr.line(poly + [poly[0]], fill=rgba(colour, 0.38), width=S)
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


def look(colour_id):
    o = os.path.join(OUT, colour_id)
    colour = COLOURS[colour_id]
    glass_frame(120, 14, os.path.join(o, "tile_frame.png"), colour)
    glass_frame(160, 20, os.path.join(o, "card_frame_neutral.png"), colour, bracket=30)
    for faction, faction_colour in FACTIONS.items():
        glass_frame(160, 20, os.path.join(o, "card_frame_%s.png" % faction), faction_colour, bracket=30)


if __name__ == "__main__":
    for name in sys.argv[1:] or COLOURS:
        look(name)
