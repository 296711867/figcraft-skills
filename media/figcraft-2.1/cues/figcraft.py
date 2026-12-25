#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""FigCraft 2.1 Launch Film — Strict D-Major Procedural Sound Cue Sheet (-14 LUFS).

Synthesizes 48 kHz stereo WAV strictly from timeline.json integer frame beats using
claude-motion/sfx, enforces exact 19,200-sample silence on F867..F878 (28.900-29.300s),
masters to -14.0 LUFS / <= -2.0 dBTP, and plots the beat-aligned waveform chart.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import pathlib
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

_sfx_env = os.environ.get("CLAUDE_MOTION_DIR")
if _sfx_env and _sfx_env not in sys.path:
    sys.path.insert(0, _sfx_env)

from sfx.loudness import integrated_lufs, true_peak  # noqa: E402
from sfx.mix import Mix  # noqa: E402
from sfx.synth import (  # noqa: E402
    SR,
    blip,
    chime,
    click,
    envelope,
    impact,
    pad,
    pop,
    riser,
    scratch,
    whoosh,
)

TARGET_LUFS = -14.0

# 100% Diatonic D Major (D, E, F#, G, A, B, C#) — ZERO modal mixing
CHORDS_D_MAJOR = [
    (0.0,  [146.832, 220.000, 293.665, 329.628, 369.994]),  # Dadd9
    (6.0,  [97.999,  146.832, 195.998, 246.942, 369.994]),  # Gmaj7
    (12.0, [123.471, 184.997, 220.000, 293.665]),           # Bm7
    (18.0, [92.499,  146.832, 220.000, 293.665]),           # D/F#
    (22.0, [97.999,  146.832, 220.000, 246.942, 369.994]),  # Gmaj9
    (26.0, [110.000, 164.814, 220.000, 293.665]),           # Asus4
    (29.5, [73.416,  146.832, 220.000, 293.665, 369.994]),  # Dadd9 (deep payoff)
]


def score(mix: Mix, tl: dict) -> None:
    fps = float(tl["fps"])
    dur = float(tl["duration"])
    b = tl["beats"]
    sec = lambda f: float(f) / fps
    put = mix.put

    # 1. Harmonic D-Major Pad with 65% duck (1.0 -> 0.35) and exact silence drop (28.9-29.3s)
    pad_env = envelope([
        (0.000, 0.45),
        (0.400, 1.00),
        (sec(b["focusSkill"]), 1.00),
        (sec(b["silenceStart"]) - 0.100, 0.35),
        (sec(b["silenceStart"]), 0.00),
        (sec(b["silenceEnd"]), 0.00),
        (sec(b["impact"]), 0.35),
        (sec(b["impact"]) + 0.400, 0.35),
        (sec(b["impact"]) + 1.100, 1.05),
        (sec(b["found"]), 0.85),
        (dur - 0.300, 0.65),
        (dur, 0.00),
    ])
    pad_l, pad_r = pad(dur, CHORDS_D_MAJOR, volume=pad_env, detune=0.45, tremolo=0.18, xfade=0.35)
    mix.put_stereo(0.0, pad_l, pad_r, gain=0.042)

    # 2. Act 01 (Hero): D4 gentle entry + trace scratch + A4 chat 0.62 lock + LEFT seam whoosh
    put(0.000, blip(293.665, dur=0.55, tau=0.20), 0.11, 0.0)
    put(sec(b["heroTrace"]), scratch(0.90), 0.08, 0.20)
    put(sec(b["heroChat"]), blip(440.000, dur=0.42, tau=0.14), 0.11, 0.35)
    put(sec(b["seam01"] - 5), whoosh(0.36, 520, 2300, peak=0.50), 0.12, -0.20)

    # 3. Act 02 (Softmax): focus touch + 4 ascending D-major pops + D5 verified chime
    put(sec(b["softmaxFocus"]), click(1950, dur=0.045), 0.11, 0.18)
    for i, f_hz in enumerate([587.330, 659.255, 739.989, 880.000]):
        put(sec(152 + i * 5), pop(f_hz * 0.9, f_hz * 0.52, dur=0.12), 0.10, -0.25 + i * 0.18)
    put(sec(b["softmaxCheck"]), chime([587.330, 880.000, 1174.659], dur=1.2, tau=0.42), 0.13, 0.0)
    put(sec(b["seam02"] - 5), whoosh(0.36, 520, 2300, peak=0.50), 0.11, -0.25)

    # 4. Act 03 (3DGS-SLAM): subtle glyph click + mechanical seam
    put(sec(b["slamGauss"]), click(2100, dur=0.04), 0.10, 0.0)
    put(sec(b["seam03"] - 4), whoosh(0.32, 480, 1900, peak=0.50), 0.10, -0.15)

    # 5. Act 04 (SCI Risk 36 Glyphs): attention blip + paper shift
    put(sec(b["riskAttn"]), blip(659.255, dur=0.35, tau=0.11), 0.10, 0.20)
    put(sec(b["seam04"] - 4), whoosh(0.36, 540, 2200, peak=0.50), 0.12, -0.15)

    # 6. Act 05 (4.0s Print-Safe Diagonal Wipe): 1.4s sweep + hatch lock click
    put(sec(b["printStart"]), whoosh(1.40, 4200, 680, peak=0.54, q=0.85), 0.16, 0.0)
    put(sec(b["printEnd"]), click(2300, dur=0.05), 0.14, -0.25)
    put(sec(b["printEnd"]) + 0.02, blip(739.989, dur=0.45, tau=0.15), 0.11, -0.20)
    put(sec(b["seam05"] - 4), whoosh(0.34, 520, 2200, peak=0.50), 0.10, -0.15)

    # 7. Act 06 (Data Provenance N=400): confusion matrix lock
    put(sec(b["matrix"]), click(2050, dur=0.045), 0.11, 0.25)
    put(sec(b["matrix"]) + 0.015, blip(587.330, dur=0.40, tau=0.13), 0.11, 0.25)
    put(sec(b["seam06"] - 4), whoosh(0.34, 520, 2200, peak=0.50), 0.11, -0.15)

    # 8. Act 07 (16:9 Slide Deck Dock): dock pop + soft D-major harmonic triad
    put(sec(b["deckReveal"]), pop(880, 440, dur=0.16), 0.14, 0.20)
    put(sec(b["deckProof"]), chime([587.330, 739.989, 880.000], dur=1.1, tau=0.38), 0.10, 0.0)
    put(sec(b["seam07"] - 4), whoosh(0.38, 420, 2600, peak=0.55), 0.14, -0.15)

    # 9. Act 08 (One Source, Five Skins): 3 beat-locked ascending D-major triad notes (D4 -> F#4 -> A4)
    put(sec(b["seam07"]), click(1750, dur=0.045), 0.14, -0.20)
    put(sec(b["seam07"]) + 0.01, blip(293.665, dur=0.45, tau=0.16), 0.13, -0.20)
    put(sec(b["academic"]), click(1950, dur=0.045), 0.15, 0.0)
    put(sec(b["academic"]) + 0.01, blip(369.994, dur=0.45, tau=0.16), 0.14, 0.0)
    put(sec(b["tech"]), click(2200, dur=0.045), 0.16, 0.20)
    put(sec(b["tech"]) + 0.01, blip(440.000, dur=0.50, tau=0.18), 0.15, 0.20)
    put(sec(b["seam08"] - 4), whoosh(0.34, 520, 2300, peak=0.50), 0.11, -0.15)

    # 10. Act 09 (Bitmap -> Vector Probe & Wipe): 3 probe clicks + geometric wipe whoosh
    for i in range(3):
        put(sec(b["probeStart"] + i * 5), click(2400 + i * 240, dur=0.035), 0.09, -0.3 + i * 0.3)
    put(sec(b["replicaStart"]), whoosh(1.10, 3600, 620, peak=0.50), 0.14, 0.0)
    put(sec(b["replicaEnd"]), click(2250, dur=0.045), 0.12, -0.20)
    put(sec(b["seam09"] - 4), whoosh(0.36, 480, 1900, peak=0.50), 0.11, 0.0)

    # 11. Act 10 (Overview Convergence -> Absolute Silence F867..F878)
    put(sec(b["focusSkill"]), click(1850, dur=0.045), 0.11, 0.0)
    put(sec(b["focusSkill"]) + 0.01, blip(220.000, dur=0.35, tau=0.12), 0.10, 0.0)

    # 12. ONLY Riser (F879..F884) + ONLY Impact (F885) + Hero D-Major Chime (F886)
    put(sec(b["riser"]), riser(sec(b["impact"] - b["riser"]), f0=320, f1=6200), 0.22, 0.0)
    put(sec(b["impact"]), impact(dur=1.20), 0.34, 0.0)
    put(sec(b["chime"]), chime([587.330, 739.989, 880.000, 1174.659, 1479.978], dur=2.2, tau=0.78), 0.18, 0.0)

    # Subtle proof ticks after Inverse Zoom settles (F903, F911, F917)
    for i, k_name in enumerate(["payoffStat1", "payoffStat2", "payoffStat3"]):
        put(sec(b[k_name]), pop(1174.659 + i * 150, 587.330, dur=0.11), 0.08, -0.25 + i * 0.25)

    # 13. Act 12 (Terminal Typing CTA): 40 humanized keystrokes (-2.5dB softer tactile clicks) + Enter + D5 Success Chime
    put(sec(b["seam11"] - 4), whoosh(0.34, 520, 2200, peak=0.50), 0.11, -0.15)
    cmd_len = len(tl["terminal"]["command"])
    mix.typing(sec(b["typingStart"]), sec(b["typingEnd"]), cmd_len, gain=(0.075, 0.12), jitter=0.004, spread=0.14)
    put(sec(b["enter"]), click(1500, dur=0.055), 0.18, 0.0)
    put(sec(b["found"]), chime([587.330, 880.000, 1174.659], dur=1.6, tau=0.55), 0.15, 0.0)

    # EXACT SILENCE ENFORCEMENT on F867..F878 (19,200 stereo samples @ 48 kHz / 30 fps)
    # Apply 8ms smooth pre-silence fade-out right before F867 to prevent any DC click
    s_start = int(b["silenceStart"]) * int(SR // fps)  # 867 * 1600 = 1,387,200
    s_end = int(b["silenceEnd"]) * int(SR // fps)      # 879 * 1600 = 1,406,400
    fade_len = int(0.008 * SR)                         # 384 samples (8ms)
    for ch in (mix.left, mix.right):
        for k in range(fade_len):
            idx = s_start - fade_len + k
            if 0 <= idx < len(ch):
                ch[idx] *= 1.0 - (k / fade_len)
        ch[s_start:s_end] = [0.0] * (s_end - s_start)


def plot_waveform(wav_path: pathlib.Path, tl: dict, out_png: pathlib.Path, stats: dict) -> None:
    with wave.open(str(wav_path), "rb") as wf:
        sr = wf.getframerate()
        ch = wf.getnchannels()
        raw = wf.readframes(wf.getnframes())
    pcm = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    mono = 0.5 * (pcm[0::2] + pcm[1::2]) if ch == 2 else pcm
    dur = len(mono) / sr
    fps = float(tl["fps"])

    w, h = 1600, 400
    img = Image.new("RGB", (w, h), (16, 19, 24))
    draw = ImageDraw.Draw(img)
    try:
        f_hd = ImageFont.truetype(r"C:\Windows\Fonts\consolab.ttf", 18)
        f_sm = ImageFont.truetype(r"C:\Windows\Fonts\consola.ttf", 12)
    except Exception:
        f_hd = f_sm = ImageFont.load_default()

    pad_l, pad_r, pad_t, pad_b = 54, 24, 56, 48
    pw, ph = w - pad_l - pad_r, h - pad_t - pad_b
    mid_y = pad_t + ph // 2

    hdr = (
        f"FigCraft 2.1 Audio Master ({dur:.2f}s @ 48kHz D-Major) | "
        f"Integrated: {stats['lufs']:.2f} LUFS | True Peak: {stats['peak_db']:.2f} dBFS | "
        f"Silence zeros: {stats['silence_zeros']}/19200 | Events: {stats['events']}"
    )
    draw.text((pad_l, 16), hdr, fill=(247, 245, 239), font=f_hd)
    draw.rectangle([pad_l, pad_t, w - pad_r, h - pad_b], outline=(52, 59, 70), width=1)
    draw.line([(pad_l, mid_y), (w - pad_r, mid_y)], fill=(42, 48, 58), width=1)

    # Highlight 0.4s silence band
    sx1 = pad_l + int((tl["beats"]["silenceStart"] / fps / dur) * pw)
    sx2 = pad_l + int((tl["beats"]["silenceEnd"] / fps / dur) * pw)
    draw.rectangle([sx1, pad_t + 1, sx2, h - pad_b - 1], fill=(40, 26, 24))

    chunk = max(1, len(mono) // pw)
    for x in range(pw):
        seg = mono[x * chunk : (x + 1) * chunk]
        if seg.size == 0:
            continue
        y1 = int(mid_y - float(np.max(seg)) * (ph * 0.46))
        y2 = int(mid_y - float(np.min(seg)) * (ph * 0.46))
        draw.line([(pad_l + x, y1), (pad_l + x, y2)], fill=(96, 165, 250), width=1)

    # Coral beat lines for all 12 scene cuts + hero impact
    markers = [(sc["start"] / fps, sc["id"]) for sc in tl["scenes"]]
    markers.append((tl["beats"]["printStart"] / fps, "wipe"))
    markers.append((tl["beats"]["found"] / fps, "found"))
    for t_s, lbl in markers:
        bx = pad_l + int((t_s / dur) * pw)
        draw.line([(bx, pad_t), (bx, h - pad_b)], fill=(239, 84, 45), width=1)
        draw.text((bx + 3, pad_t + 4), lbl[:9], fill=(253, 186, 116), font=f_sm)

    for sec_tick in range(0, int(dur) + 1, 2):
        bx = pad_l + int((sec_tick / dur) * pw)
        draw.line([(bx, h - pad_b), (bx, h - pad_b + 6)], fill=(170, 180, 194), width=1)
        draw.text((bx - 8, h - pad_b + 10), f"{sec_tick}s", fill=(170, 180, 194), font=f_sm)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_png, format="PNG", optimize=True)


def main() -> int:
    here = pathlib.Path(__file__).resolve().parent
    media_dir = here.parent
    repo_root = media_dir.parents[1]

    ap = argparse.ArgumentParser()
    ap.add_argument("--timeline", default=str(media_dir / "timeline.json"))
    ap.add_argument("--out", default=str(repo_root / ".artifacts/figcraft-2.1/audio/figcraft-master.wav"))
    ap.add_argument("--wave-png", default=str(repo_root / ".artifacts/figcraft-2.1/review/wave.png"))
    args = ap.parse_args()

    tl = json.loads(pathlib.Path(args.timeline).read_text(encoding="utf-8"))
    mix = Mix(float(tl["duration"]), seed=int(tl.get("seed", 21)))
    score(mix, tl)
    res = mix.master(target_lufs=TARGET_LUFS, ceiling_db=-2.0, fade_out=0.20)

    # Re-zero exact silence window after soft-clip mastering (guaranteed 0.000000 in 16-bit PCM)
    s_start = int(tl["beats"]["silenceStart"]) * int(SR // tl["fps"])
    s_end = int(tl["beats"]["silenceEnd"]) * int(SR // tl["fps"])
    out_l, out_r = mix._out
    out_l[s_start:s_end] = [0.0] * (s_end - s_start)
    out_r[s_start:s_end] = [0.0] * (s_end - s_start)
    mix._out = (out_l, out_r)

    final_lufs = integrated_lufs(out_l, out_r)
    final_tp = 20 * math.log10(max(true_peak(out_l), true_peak(out_r), 1e-12))
    out_wav = pathlib.Path(args.out)
    mix.write(str(out_wav))

    # Verify PCM exactness from written WAV
    with wave.open(str(out_wav), "rb") as wf:
        n_frames = wf.getnframes()
        raw = wf.readframes(n_frames)
    pcm = np.frombuffer(raw, dtype=np.int16).reshape(-1, 2)
    sil_slice = pcm[s_start:s_end]
    zero_frames = int(np.sum((sil_slice[:, 0] == 0) & (sil_slice[:, 1] == 0)))

    stats = {
        "lufs": final_lufs,
        "peak_db": final_tp,
        "drive": res["drive"],
        "events": mix.count,
        "total_frames": n_frames,
        "silence_zeros": zero_frames,
    }
    plot_waveform(out_wav, tl, pathlib.Path(args.wave_png), stats)
    print(
        f"[sfx] Wrote {out_wav} | frames={n_frames} (expect 1728000) | "
        f"LUFS={final_lufs:.2f} | peak={final_tp:.2f} dBFS | "
        f"silence_zeros={zero_frames}/19200 | events={mix.count}"
    )
    ok = (
        n_frames == 1728000
        and zero_frames == 19200
        and abs(final_lufs - TARGET_LUFS) <= 0.6
        and final_tp <= -1.95
    )
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
