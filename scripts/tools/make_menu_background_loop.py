#!/usr/bin/env python3
"""Makes the placeholder clip behind the main menu (docs/MAIN_MENU.md, "The background") from stills of Two Lakes
rendered by scripts/tools/render_menu_background.gd: a slow push in and drift on each still, a cross-fade to the next,
and from the last back to the first, so the clip loops without a cut.

    python3 scripts/tools/make_menu_background_loop.py STILLS_DIR

writes assets/ui/menu/menu_background.ogv (Ogg Theora, the video format Godot plays) and its first frame as
assets/ui/menu/menu_background_poster.jpg. Needs Pillow and ffmpeg built with libtheora.
Options: --seconds=N per still (default 10), --fade=N seconds (default 2.5), --fps=N (default 24),
--size=WxH (default 1280x720), --bitrate=N (kbit/s, default 1600: about 6 MB for the 30 seconds), --soften=N (a
blur's radius in pixels before encoding, default 0.8: the menu dims the clip anyway, and fine grass detail costs most
of the bits).
"""
import glob
import os
import subprocess
import sys

from PIL import Image, ImageFilter

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT_DIR = os.path.join(ROOT, "assets", "ui", "menu")

# For each still in turn: zoom at the start and end (1 = the whole still) and the centre's drift, as a fraction of
# the still's size.
MOVES = [
    ((1.02, 1.16), (0.0, 0.02), (0.03, -0.01)),
    ((1.14, 1.03), (-0.03, 0.0), (0.02, 0.01)),
    ((1.03, 1.15), (0.02, -0.02), (-0.03, 0.01)),
    ((1.15, 1.04), (0.0, 0.0), (-0.02, -0.01)),
]


def ease(u):
    return u * u * (3 - 2 * u) * 0.35 + u * 0.65  # mostly steady, a touch of ease at the ends


def frame_of(still, move, u, size):
    (z0, z1), (x0, y0), (x1, y1) = move
    e = ease(u)
    zoom = z0 + (z1 - z0) * e
    cx = 0.5 + x0 + (x1 - x0) * e
    cy = 0.5 + y0 + (y1 - y0) * e
    w, h = still.size
    cw, ch = w / zoom, w / zoom * size[1] / size[0]
    if ch > h:
        ch = h
        cw = h * size[0] / size[1]
    left = min(max(cx * w - cw / 2, 0), w - cw)
    top = min(max(cy * h - ch / 2, 0), h - ch)
    sx, sy = cw / size[0], ch / size[1]
    return still.transform(size, Image.AFFINE, (sx, 0, left, 0, sy, top), resample=Image.BICUBIC)


def main():
    args = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
    paths = [a for a in sys.argv[1:] if not a.startswith("--")]
    stills_dir = paths[0] if paths else "."
    seconds = float(args.get("seconds", 10))
    fade = float(args.get("fade", 2.5))
    fps = int(args.get("fps", 24))
    size = tuple(int(v) for v in args.get("size", "1280x720").split("x"))
    stills = [Image.open(p).convert("RGB") for p in sorted(glob.glob(os.path.join(stills_dir, "view_*.png")))]
    if not stills:
        sys.exit("no view_*.png in " + stills_dir)
    n = len(stills)
    total = n * seconds
    frames = int(round(total * fps))
    span = seconds + fade  # each still is on screen this long: its fade in, then its own time

    def at(t, out_size):
        """The picture at t seconds: still i is on from i*seconds - fade, fading in over the first `fade`."""
        layers = []
        for i in range(n):
            start = i * seconds - fade
            local = (t - start) % total
            if local < span:
                layers.append((i, local))
        layers.sort(key=lambda item: -item[1])  # the older one underneath
        picture = None
        for i, local in layers:
            img = frame_of(stills[i], MOVES[i % len(MOVES)], local / span, out_size)
            if picture is None:
                picture = img
            else:
                picture = Image.blend(picture, img, min(local / fade, 1.0))
        return picture

    os.makedirs(OUT_DIR, exist_ok=True)
    poster = at(0.0, (1920, 1080))
    poster.save(os.path.join(OUT_DIR, "menu_background_poster.jpg"), quality=88)
    out = os.path.join(OUT_DIR, "menu_background.ogv")
    soften = float(args.get("soften", 0.8))
    ffmpeg = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s",
                               "%dx%d" % size, "-r", str(fps), "-i", "-", "-c:v", "libtheora", "-b:v",
                               args.get("bitrate", "1600") + "k", "-g", str(fps * 2), "-an", out],
                              stdin=subprocess.PIPE)
    for f in range(frames):
        picture = at(f / fps, size)
        if soften > 0:
            picture = picture.filter(ImageFilter.GaussianBlur(soften))
        ffmpeg.stdin.write(picture.tobytes())
        if f % fps == 0:
            print("second %d of %d" % (f // fps, int(total)), flush=True)
    ffmpeg.stdin.close()
    if ffmpeg.wait() != 0:
        sys.exit("ffmpeg failed")
    print("wrote", os.path.relpath(out, ROOT), os.path.getsize(out) // 1024, "KiB;", frames, "frames")


if __name__ == "__main__":
    main()
