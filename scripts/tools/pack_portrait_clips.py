#!/usr/bin/env python3
"""Pack portrait video/GIF clips into WebP sprite sheets and a Godot PortraitClips .tres resource."""

from __future__ import annotations

import argparse
import json
import math
import subprocess
from pathlib import Path


def probe_media(path: Path) -> tuple[int, int, float]:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-show_entries",
        "stream=width,height,duration,r_frame_rate,nb_frames",
        "-show_entries",
        "format=duration",
        "-of",
        "json",
        str(path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    data = json.loads(proc.stdout)
    stream = data["streams"][0]
    width = int(stream["width"])
    height = int(stream["height"])
    duration_raw = stream.get("duration") or data.get("format", {}).get("duration")
    if duration_raw and duration_raw != "N/A":
        duration = float(duration_raw)
    elif stream.get("nb_frames") and stream.get("r_frame_rate") and "/" in stream["r_frame_rate"]:
        num, den = (int(x) for x in stream["r_frame_rate"].split("/"))
        nb_frames = int(stream["nb_frames"])
        duration = nb_frames * den / num if num else 0.0
    else:
        duration = 0.0
    return width, height, duration


def compute_crop_box(
    src_w: int, src_h: int, target_w: int, target_h: int, crop_y_frac: float
) -> tuple[int, int, int, int]:
    target_aspect = target_w / target_h
    src_aspect = src_w / src_h
    if src_aspect >= target_aspect:
        crop_h = src_h
        crop_w = min(src_w, int(round(crop_h * target_aspect)))
    else:
        crop_w = src_w
        crop_h = min(src_h, int(round(crop_w / target_aspect)))
    # Ensure even dimensions for clean video scaling
    crop_w -= crop_w % 2
    crop_h -= crop_h % 2
    crop_x = max(0, (src_w - crop_w) // 2)
    max_y = max(0, src_h - crop_h)
    crop_y = int(round(max(0.0, min(1.0, crop_y_frac)) * src_h))
    crop_y = max(0, min(max_y, crop_y))
    return crop_w, crop_h, crop_x, crop_y


def pack_clip(
    src_path: Path,
    dst_path: Path,
    columns: int,
    frames: int,
    fps: float,
    frame_w: int,
    frame_h: int,
    crop_y_frac: float,
    quality: int,
) -> tuple[int, int]:
    src_w, src_h, duration = probe_media(src_path)
    crop_w, crop_h, crop_x, crop_y = compute_crop_box(src_w, src_h, frame_w, frame_h, crop_y_frac)
    rows = math.ceil(frames / columns)
    dst_path.parent.mkdir(parents=True, exist_ok=True)

    # Sample `frames` evenly across [0, duration * (frames - 1) / frames] so we don't
    # duplicate the loop-seam frame (t == duration) and guarantee every tile is filled.
    target_duration = frames / fps
    effective_src = max(duration * (frames - 1) / frames, 0.05)
    pts_scale = (target_duration * (frames - 1) / frames) / effective_src

    vf = (
        f"crop={crop_w}:{crop_h}:{crop_x}:{crop_y},"
        f"setpts=PTS*{pts_scale:.8f},"
        f"fps={fps:.6f},"
        f"trim=end_frame={frames},"
        f"scale={frame_w}:{frame_h}:flags=lanczos,"
        f"tile={columns}x{rows}"
    )

    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(src_path),
        "-vf",
        vf,
        "-frames:v",
        "1",
        "-c:v",
        "libwebp",
        "-quality",
        str(quality),
        str(dst_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg failed for {src_path}:\n{proc.stderr}")

    out_w, out_h, _ = probe_media(dst_path)
    expected_w, expected_h = frame_w * columns, frame_h * rows
    if (out_w, out_h) != (expected_w, expected_h):
        raise RuntimeError(
            f"Unexpected sheet dimensions for {dst_path}: got {out_w}x{out_h}, expected {expected_w}x{expected_h}"
        )
    return out_w, out_h


def write_tres(
    tres_path: Path,
    idle_res_path: str,
    special_res_paths: list[str],
    columns: int,
    frames: int,
    fps: float,
    idle_loops_min: int,
    idle_loops_max: int,
    blend_seconds: float,
) -> None:
    lines = [
        '[gd_resource type="Resource" script_class="PortraitClips" format=3]',
        "",
        '[ext_resource type="Script" path="res://scripts/ui/portrait_clips.gd" id="1"]',
        f'[ext_resource type="Texture2D" path="{idle_res_path}" id="2"]',
    ]
    special_ids: list[str] = []
    for idx, sp_path in enumerate(special_res_paths, start=3):
        lines.append(f'[ext_resource type="Texture2D" path="{sp_path}" id="{idx}"]')
        special_ids.append(f'ExtResource("{idx}")')

    lines.extend(
        [
            "",
            "[resource]",
            'script = ExtResource("1")',
            'idle = ExtResource("2")',
            f"specials = Array[Texture2D]([{', '.join(special_ids)}])",
            f"columns = {columns}",
            f"frames = {frames}",
            f"fps = {fps:.1f}",
            f"idle_loops_min = {idle_loops_min}",
            f"idle_loops_max = {idle_loops_max}",
            f"blend_seconds = {blend_seconds}",
        ]
    )
    tres_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def parse_special(spec: str) -> tuple[str, Path]:
    if "=" not in spec:
        raise argparse.ArgumentTypeError(f"--special must be name=path, got '{spec}'")
    name, path_str = spec.split("=", 1)
    name = name.strip()
    if not name:
        raise argparse.ArgumentTypeError(f"Empty clip name in '{spec}'")
    return name, Path(path_str)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--id", required=True, help="Unit portrait id (e.g. round_table_marine)")
    parser.add_argument("--idle", required=True, type=Path, help="Path to idle video/GIF")
    parser.add_argument(
        "--special",
        action="append",
        default=[],
        type=parse_special,
        help="Special clip as name=path (repeatable)",
    )
    parser.add_argument("--columns", type=int, default=6)
    parser.add_argument("--frames", type=int, default=30)
    parser.add_argument("--fps", type=float, default=10.0)
    parser.add_argument("--width", type=int, default=360)
    parser.add_argument("--height", type=int, default=427)
    parser.add_argument(
        "--crop-y-frac",
        type=float,
        default=0.08,
        help="Vertical crop offset as a fraction of source height (0.0 = top)",
    )
    parser.add_argument("--idle-loops-min", type=int, default=3)
    parser.add_argument("--idle-loops-max", type=int, default=5)
    parser.add_argument("--blend", type=float, default=0.1)
    parser.add_argument("--quality", type=int, default=90)
    parser.add_argument("--out-dir", type=Path, default=Path("assets/ui/portraits"))
    args = parser.parse_args()

    clips_dir = args.out_dir / "clips"
    clips_dir.mkdir(parents=True, exist_ok=True)

    idle_webp = clips_dir / f"{args.id}_idle.webp"
    w, h = pack_clip(
        args.idle,
        idle_webp,
        args.columns,
        args.frames,
        args.fps,
        args.width,
        args.height,
        args.crop_y_frac,
        args.quality,
    )
    print(f"Packed {idle_webp} ({w}x{h})")

    special_res_paths: list[str] = []
    for name, src in args.special:
        sp_webp = clips_dir / f"{args.id}_{name}.webp"
        w, h = pack_clip(
            src,
            sp_webp,
            args.columns,
            args.frames,
            args.fps,
            args.width,
            args.height,
            args.crop_y_frac,
            args.quality,
        )
        print(f"Packed {sp_webp} ({w}x{h})")
        special_res_paths.append(f"res://{sp_webp.as_posix()}")

    tres_path = args.out_dir / f"{args.id}_clips.tres"
    write_tres(
        tres_path,
        f"res://{idle_webp.as_posix()}",
        special_res_paths,
        args.columns,
        args.frames,
        args.fps,
        args.idle_loops_min,
        args.idle_loops_max,
        args.blend,
    )
    print(f"Wrote {tres_path}")


if __name__ == "__main__":
    main()
