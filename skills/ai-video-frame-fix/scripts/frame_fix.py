#!/usr/bin/env python3
"""Helper for localized AI video frame repair (extract -> grid -> apply -> encode -> compare).

Requires Python 3.11+, Pillow (`pip install pillow`), and `ffmpeg` / `ffprobe` on PATH.
"""

import argparse
from fractions import Fraction
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys


def require_pil():
    try:
        from PIL import Image, ImageDraw, ImageFilter
        return Image, ImageDraw, ImageFilter
    except ImportError:
        sys.exit("frame_fix.py requires Pillow: pip install pillow")


def require_bin(name):
    if not shutil.which(name):
        sys.exit(f"frame_fix.py requires `{name}` on PATH")


def parse_frame_list(spec):
    frames = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            start_s, end_s = part.split("-", 1)
            start, end = int(start_s), int(end_s)
            if start > end or start < 1:
                raise ValueError(f"invalid frame range: {part}")
            frames.extend(range(start, end + 1))
        else:
            num = int(part)
            if num < 1:
                raise ValueError(f"frame numbers start at 1: {part}")
            frames.append(num)
    if not frames:
        raise ValueError("no frame numbers provided")
    return frames


def parse_reuse_map(spec):
    mapping = {}
    if not spec:
        return mapping
    for entry in spec.split(","):
        entry = entry.strip()
        if not entry:
            continue
        src_s, targets_s = entry.split(":", 1)
        src = int(src_s.strip())
        mapping[src] = parse_frame_list(targets_s)
    return mapping


def frame_path(directory, index, pad=4):
    return directory / f"f{index:0{pad}d}.png"


def probe_video(video):
    require_bin("ffprobe")
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v", "error",
            "-show_streams",
            "-show_format",
            "-of", "json",
            str(video),
        ],
        text=True,
    )
    info = json.loads(out)
    vstream = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), None)
    if not vstream:
        sys.exit(f"no video stream found in {video}")
    has_audio = any(s.get("codec_type") == "audio" for s in info.get("streams", []))
    rate = vstream.get("avg_frame_rate") or vstream.get("r_frame_rate") or "30/1"
    if rate in {"0/0", "0"}:
        rate = vstream.get("r_frame_rate") or "30/1"
    return {
        "source": str(Path(video).resolve()),
        "width": int(vstream["width"]),
        "height": int(vstream["height"]),
        "fps": rate,
        "duration": float(info.get("format", {}).get("duration", 0.0) or 0.0),
        "has_audio": has_audio,
    }


def make_overview(frames_dir, out_path, max_tiles=36, cols=6):
    Image, ImageDraw, _ = require_pil()
    files = sorted(frames_dir.glob("f*.png"))
    if not files:
        return
    step = max(1, math.ceil(len(files) / max_tiles))
    picked = files[::step][:max_tiles]
    sample = Image.open(picked[0])
    tw = 240
    th = max(1, round(sample.height * (tw / sample.width)))
    rows = math.ceil(len(picked) / cols)
    sheet = Image.new("RGB", (cols * tw, rows * th), (20, 24, 32))
    draw = ImageDraw.Draw(sheet)
    for idx, fp in enumerate(picked):
        r, c = divmod(idx, cols)
        im = Image.open(fp).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        x, y = c * tw, r * th
        sheet.paste(im, (x, y))
        label = fp.stem
        draw.rectangle([x + 4, y + 4, x + 64, y + 22], fill=(0, 0, 0))
        draw.text((x + 8, y + 7), label, fill=(255, 255, 255))
    sheet.save(out_path, quality=90)


def cmd_extract(args):
    require_bin("ffmpeg")
    work = Path(args.workdir)
    frames_dir = work / "frames"
    patched_dir = work / "patched"
    if frames_dir.exists():
        shutil.rmtree(frames_dir)
    if patched_dir.exists():
        shutil.rmtree(patched_dir)
    frames_dir.mkdir(parents=True, exist_ok=True)
    meta = probe_video(args.video)
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(args.video), "-vsync", "0", str(frames_dir / "f%04d.png")],
        check=True,
    )
    count = len(list(frames_dir.glob("f*.png")))
    meta["frame_count"] = count
    meta["pad"] = max(4, len(str(count)))
    (work / "meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    if not args.no_overview:
        make_overview(frames_dir, work / "overview.jpg", max_tiles=args.overview_tiles)
    print(json.dumps({"frames": count, "fps": meta["fps"], "size": [meta["width"], meta["height"]], "has_audio": meta["has_audio"], "overview": str(work / "overview.jpg") if not args.no_overview else None}, indent=2))


def cmd_grid(args):
    Image, _, _ = require_pil()
    work = Path(args.workdir)
    frames_dir = work / "frames"
    meta = json.loads((work / "meta.json").read_text()) if (work / "meta.json").is_file() else {}
    pad = int(meta.get("pad", 4))
    frames = parse_frame_list(args.frames)
    crop = None
    if args.crop:
        parts = [int(v.strip()) for v in args.crop.split(",")]
        if len(parts) != 4 or parts[2] <= 0 or parts[3] <= 0:
            sys.exit("--crop must be x,y,w,h with positive w and h")
        crop = parts

    tiles = []
    for num in frames:
        fp = frame_path(frames_dir, num, pad)
        if not fp.is_file():
            sys.exit(f"missing frame: {fp}")
        im = Image.open(fp).convert("RGB")
        x, y, w, h = crop if crop else (0, 0, im.width, im.height)
        x = max(0, min(x, im.width - 1))
        y = max(0, min(y, im.height - 1))
        w = min(w, im.width - x)
        h = min(h, im.height - y)
        tiles.append((num, im.crop((x, y, x + w, y + h)), [x, y, w, h]))

    tw = max(t[1].width for t in tiles)
    th = max(t[1].height for t in tiles)
    cols = args.cols or (2 if len(tiles) <= 4 else 3)
    rows = math.ceil(len(tiles) / cols)
    sheet = Image.new("RGB", (cols * tw, rows * th), (0, 0, 0))
    entries = []
    for idx, (num, tile_im, box) in enumerate(tiles):
        r, c = divmod(idx, cols)
        tx, ty = c * tw, r * th
        if tile_im.size != (tw, th):
            tile_im = tile_im.resize((tw, th), Image.Resampling.LANCZOS)
        sheet.paste(tile_im, (tx, ty))
        entries.append({"frame": num, "crop": box, "tile": [tx, ty, tw, th]})

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path)
    manifest = {
        "pad": pad,
        "grid_size": [sheet.width, sheet.height],
        "cols": cols,
        "rows": rows,
        "tiles": entries,
    }
    manifest_path = Path(args.manifest)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps({"sheet": str(out_path), "manifest": str(manifest_path), "tiles": len(entries), "grid_size": manifest["grid_size"]}, indent=2))


def feather_mask(w, h, radius, touch_left, touch_top, touch_right, touch_bottom):
    Image, ImageDraw, ImageFilter = require_pil()
    if radius <= 0 or (touch_left and touch_top and touch_right and touch_bottom):
        return Image.new("L", (w, h), 255)
    pad = min(radius, max(1, min(w, h) // 4))
    mask = Image.new("L", (w, h), 0)
    draw = ImageDraw.Draw(mask)
    x0 = 0 if touch_left else pad
    y0 = 0 if touch_top else pad
    x1 = w if touch_right else w - pad
    y1 = h if touch_bottom else h - pad
    draw.rectangle([x0, y0, max(x0, x1 - 1), max(y0, y1 - 1)], fill=255)
    return mask.filter(ImageFilter.GaussianBlur(radius=pad / 2))


def cmd_apply(args):
    Image, _, _ = require_pil()
    work = Path(args.workdir)
    frames_dir = work / "frames"
    patched_dir = work / "patched"
    patched_dir.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(Path(args.manifest).read_text())
    pad = int(manifest.get("pad", 4))
    orig_gw, orig_gh = manifest["grid_size"]
    sheet = Image.open(args.sheet).convert("RGB")
    sx = sheet.width / orig_gw
    sy = sheet.height / orig_gh
    reuse = parse_reuse_map(args.reuse)

    patched_frames = []
    for entry in manifest["tiles"]:
        src_num = int(entry["frame"])
        tx, ty, tw, th = entry["tile"]
        cx, cy, cw, ch = entry["crop"]
        rx0 = round(tx * sx)
        ry0 = round(ty * sy)
        rx1 = round((tx + tw) * sx)
        ry1 = round((ty + th) * sy)
        patch = sheet.crop((rx0, ry0, rx1, ry1)).resize((cw, ch), Image.Resampling.LANCZOS)

        targets = [src_num] + [t for t in reuse.get(src_num, []) if t != src_num]
        for target_num in targets:
            base_fp = frame_path(patched_dir, target_num, pad)
            if not base_fp.is_file():
                base_fp = frame_path(frames_dir, target_num, pad)
            if not base_fp.is_file():
                sys.exit(f"missing base frame for target {target_num}: {base_fp}")
            base = Image.open(base_fp).convert("RGB")
            mask = feather_mask(
                cw,
                ch,
                args.feather,
                touch_left=(cx == 0),
                touch_top=(cy == 0),
                touch_right=(cx + cw >= base.width),
                touch_bottom=(cy + ch >= base.height),
            )
            base.paste(patch, (cx, cy), mask)
            base.save(frame_path(patched_dir, target_num, pad))
            patched_frames.append(target_num)

    print(json.dumps({"patched_frames": sorted(set(patched_frames)), "count": len(set(patched_frames))}, indent=2))


def cmd_encode(args):
    require_bin("ffmpeg")
    work = Path(args.workdir)
    frames_dir = work / "frames"
    patched_dir = work / "patched"
    merged_dir = work / "merged"
    if merged_dir.exists():
        shutil.rmtree(merged_dir)
    merged_dir.mkdir(parents=True, exist_ok=True)
    meta = json.loads((work / "meta.json").read_text())
    pad = int(meta.get("pad", 4))
    fps = str(meta["fps"])
    frame_files = sorted(frames_dir.glob("f*.png"))
    if not frame_files:
        sys.exit(f"no extracted frames found in {frames_dir}")
    for fp in frame_files:
        override = patched_dir / fp.name
        src = override if override.is_file() else fp
        (merged_dir / fp.name).symlink_to(src.resolve())

    # Base duration on the video stream (never cut video frames when audio is shorter);
    # cap only the audio input so a longer audio track does not extend the video container.
    video_duration = float(len(frame_files) / Fraction(fps))
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-framerate", fps,
        "-i", str(merged_dir / f"f%0{pad}d.png"),
        "-t", f"{video_duration:.6f}",
        "-i", str(args.source_video),
        "-map", "0:v:0",
        "-map", "1:a?",
        "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "copy", "-movflags", "+faststart",
        str(args.out),
    ]
    subprocess.run(cmd, check=True)
    print(json.dumps({
        "encoded": str(args.out),
        "fps": fps,
        "frames": len(frame_files),
        "video_duration": round(video_duration, 6),
        "patched_count": len(list(patched_dir.glob("f*.png"))) if patched_dir.is_dir() else 0,
    }, indent=2))


def cmd_compare(args):
    require_bin("ffmpeg")
    if args.slow_start is not None and args.slow_end is not None:
        factor = args.slow_factor
        flt = (
            f"[0:v][1:v]hstack=inputs=2[norm];"
            f"[0:v]trim=start={args.slow_start}:end={args.slow_end},setpts={factor}*(PTS-STARTPTS)[s0];"
            f"[1:v]trim=start={args.slow_start}:end={args.slow_end},setpts={factor}*(PTS-STARTPTS)[s1];"
            f"[s0][s1]hstack=inputs=2[slow];"
            f"[norm][slow]concat=n=2:v=1:a=0[v]"
        )
    else:
        flt = "[0:v][1:v]hstack=inputs=2[v]"
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-i", str(args.before),
            "-i", str(args.after),
            "-filter_complex", flt,
            "-map", "[v]",
            "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            str(args.out),
        ],
        check=True,
    )
    print(json.dumps({"comparison": str(args.out)}, indent=2))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ext = sub.add_parser("extract", help="Extract frames, metadata, and an overview sheet")
    p_ext.add_argument("video", help="Input video file")
    p_ext.add_argument("workdir", help="Working directory (frames/ is cleared before extract)")
    p_ext.add_argument("--no-overview", action="store_true", help="Skip generating overview.jpg")
    p_ext.add_argument("--overview-tiles", type=int, default=36, help="Max tiles in overview.jpg")
    p_ext.set_defaults(func=cmd_extract)

    p_grid = sub.add_parser("grid", help="Pack selected frames or crops into a contact sheet + manifest")
    p_grid.add_argument("workdir", help="Working directory created by extract")
    p_grid.add_argument("--frames", required=True, help="Frame list/ranges, e.g. 12,13,15-17")
    p_grid.add_argument("--cols", type=int, help="Grid column count (default 2 for <=4 tiles, else 3)")
    p_grid.add_argument("--crop", help="Optional crop box x,y,w,h applied to every selected frame")
    p_grid.add_argument("--out", required=True, help="Output contact sheet PNG path")
    p_grid.add_argument("--manifest", required=True, help="Output manifest JSON path")
    p_grid.set_defaults(func=cmd_grid)

    p_apply = sub.add_parser("apply", help="Split a regenerated sheet and feather-blend it back into frames")
    p_apply.add_argument("workdir", help="Working directory created by extract")
    p_apply.add_argument("--sheet", required=True, help="Regenerated grid image path")
    p_apply.add_argument("--manifest", required=True, help="Manifest JSON written by grid")
    p_apply.add_argument("--feather", type=int, default=12, help="Interior crop edge feather radius in px (0 to disable)")
    p_apply.add_argument("--reuse", help="Reuse patched tiles on adjacent frames, e.g. 12:13-14,18:19")
    p_apply.set_defaults(func=cmd_apply)

    p_enc = sub.add_parser("encode", help="Re-encode patched frames preserving source fps and audio")
    p_enc.add_argument("workdir", help="Working directory created by extract")
    p_enc.add_argument("source_video", help="Original video file (for audio copy)")
    p_enc.add_argument("out", help="Output MP4 path")
    p_enc.set_defaults(func=cmd_encode)

    p_cmp = sub.add_parser("compare", help="Create a side-by-side before/after comparison video")
    p_cmp.add_argument("before", help="Original video")
    p_cmp.add_argument("after", help="Patched video")
    p_cmp.add_argument("out", help="Comparison MP4 path")
    p_cmp.add_argument("--slow-start", type=float, help="Optional slow-motion section start (seconds)")
    p_cmp.add_argument("--slow-end", type=float, help="Optional slow-motion section end (seconds)")
    p_cmp.add_argument("--slow-factor", type=float, default=4.0, help="Slow-motion multiplier (default 4.0)")
    p_cmp.set_defaults(func=cmd_compare)

    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
