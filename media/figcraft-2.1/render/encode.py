#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Encode FigCraft 2.1 Launch Film (1080p H.264 Master + Web MP4 + 9s GitHub GIF + EBUR128 Audit)."""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import subprocess
import sys

import imageio_ffmpeg
from PIL import Image, ImageDraw


def run_cmd(cmd: list[str], capture: bool = False) -> subprocess.CompletedProcess:
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        print("CMD FAILED:", " ".join(cmd))
        print(res.stderr[-2000:])
        raise SystemExit(res.returncode)
    return res


def measure_ebur128(ffmpeg: str, media_path: pathlib.Path) -> tuple[float | None, float | None]:
    res = run_cmd([ffmpeg, "-hide_banner", "-i", str(media_path), "-af", "ebur128=peak=true", "-f", "null", "NUL"])
    m_i = re.search(r"Integrated loudness:\s*\n\s*I:\s*([-\d.]+)\s*LUFS", res.stderr)
    m_tp = re.search(r"True peak:\s*\n\s*Peak:\s*([-\d.]+)\s*dBFS", res.stderr)
    lufs = float(m_i.group(1)) if m_i else None
    tp = float(m_tp.group(1)) if m_tp else None
    return lufs, tp


def main() -> int:
    media_dir = pathlib.Path(__file__).resolve().parents[1]
    repo_root = media_dir.parents[1]
    artifacts = repo_root / ".artifacts/figcraft-2.1"
    preview_dir = repo_root / "media/preview"
    tl = json.loads((media_dir / "timeline.json").read_text(encoding="utf-8"))

    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-gif", action="store_true")
    args = ap.parse_args()

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    frames_dir = artifacts / "frames"
    wav_path = artifacts / "audio/figcraft-master.wav"
    release_dir = artifacts / "release"
    release_dir.mkdir(parents=True, exist_ok=True)
    preview_dir.mkdir(parents=True, exist_ok=True)

    # Verify exact 1080 frames exist
    n_frames = len(list(frames_dir.glob("frame_*.png")))
    if n_frames != int(tl["frames"]):
        print(f"ERROR: Found {n_frames} frames, expected {tl['frames']}")
        return 1
    if not wav_path.exists():
        print(f"ERROR: Missing WAV master {wav_path}")
        return 1

    frames_pat = str(frames_dir / "frame_%06d.png")
    master_mp4 = release_dir / "FigCraft-2.1-Launch-1080p.mp4"
    web_mp4 = release_dir / "FigCraft-2.1-Web-1080p.mp4"

    # 1. Master H.264 (CRF 16, slow, bt709, AAC 256k)
    print("[encode] Encoding Master 1080p MP4 (CRF 16, bt709, AAC 256k)...", flush=True)
    run_cmd([
        ffmpeg, "-y",
        "-framerate", str(tl["fps"]),
        "-start_number", "0",
        "-i", frames_pat,
        "-i", str(wav_path),
        "-map", "0:v:0", "-map", "1:a:0",
        "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
        "-c:v", "libx264", "-preset", "slow", "-crf", "16",
        "-profile:v", "high", "-level:v", "4.1", "-g", "60",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2",
        "-t", str(int(tl["duration"])),
        "-movflags", "+faststart",
        str(master_mp4),
    ])

    # 2. Lightweight Web/X MP4 (CRF 19, AAC 192k)
    print("[encode] Encoding Web 1080p MP4 (CRF 19, AAC 192k)...", flush=True)
    run_cmd([
        ffmpeg, "-y",
        "-framerate", str(tl["fps"]),
        "-start_number", "0",
        "-i", frames_pat,
        "-i", str(wav_path),
        "-map", "0:v:0", "-map", "1:a:0",
        "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
        "-c:v", "libx264", "-preset", "slow", "-crf", "19",
        "-profile:v", "high", "-level:v", "4.1", "-g", "60",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-t", str(int(tl["duration"])),
        "-movflags", "+faststart",
        str(web_mp4),
    ])

    # 3. 9-second 90-frame GitHub Highlight GIF (F0-74, F372-443, F624-695, F900-950)
    gif_path = preview_dir / "figcraft-2.1.gif"
    if not args.skip_gif:
        for (gw, colors, cap_mb) in [(960, 192, 6.5), (800, 160, 5.0), (720, 128, 99.0)]:
            print(f"[encode] Generating 9.0s highlight GIF ({gw}px, {colors} colors)...", flush=True)
            filt = (
                f"[0:v]select='not(mod(n,3))*(between(n,0,74)+between(n,372,443)+between(n,624,695)+between(n,900,950))',"
                f"settb=1/10,setpts=N,scale={gw}:-2:flags=lanczos,split[a][b];"
                f"[a]palettegen=max_colors={colors}:reserve_transparent=1[p];"
                f"[b][p]paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle"
            )
            run_cmd([
                ffmpeg, "-y",
                "-framerate", "30", "-start_number", "0",
                "-i", frames_pat,
                "-filter_complex", filt,
                "-r", "10", "-loop", "0",
                str(gif_path),
            ])
            gif_mb = gif_path.stat().st_size / (1024 * 1024)
            print(f"  -> {gif_path.name}: {gif_mb:.2f} MiB")
            if gif_mb <= cap_mb:
                break

    # 4. EBUR128 Loudness Verification on WAV & Master MP4
    wav_i, wav_tp = measure_ebur128(ffmpeg, wav_path)
    mp4_i, mp4_tp = measure_ebur128(ffmpeg, master_mp4)
    print(f"[audio-qa] WAV:        I={wav_i} LUFS, TruePeak={wav_tp} dBFS")
    print(f"[audio-qa] Master MP4: I={mp4_i} LUFS, TruePeak={mp4_tp} dBFS")
    print(f"[sizes] Master MP4: {master_mp4.stat().st_size/(1024*1024):.2f} MiB | Web MP4: {web_mp4.stat().st_size/(1024*1024):.2f} MiB")

    # 5. Extract 6 verification frames directly from encoded Master MP4
    chk_dir = artifacts / "review/mp4_verify"
    chk_dir.mkdir(parents=True, exist_ok=True)
    sample_ts = [0.03, 5.85, 13.10, 22.70, 29.90, 35.20]
    tiles = []
    for idx, ts in enumerate(sample_ts):
        p = chk_dir / f"chk_{idx}.png"
        run_cmd([ffmpeg, "-y", "-ss", f"{ts:.2f}", "-i", str(master_mp4), "-frames:v", "1", str(p)])
        tiles.append((f"MP4 decoded t={ts:.2f}s", p))

    tw, th = 480, 270
    strip = Image.new("RGB", (3 * tw + 40, 2 * (th + 28) + 30), (16, 19, 24))
    dr = ImageDraw.Draw(strip)
    for idx, (lbl, p) in enumerate(tiles):
        r, c = divmod(idx, 3)
        x, y = 10 + c * (tw + 10), 10 + r * (th + 28)
        dr.text((x + 6, y + 4), lbl, fill=(147, 197, 253))
        with Image.open(p) as im:
            strip.paste(im.convert("RGB").resize((tw, th), Image.Resampling.LANCZOS), (x, y + 22))
    out_verify = artifacts / "review/mp4-playback-verify.png"
    strip.save(out_verify, format="PNG", optimize=True)
    print(f"[verify] Saved MP4 playback verification strip: {out_verify}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
