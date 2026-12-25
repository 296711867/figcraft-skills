#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""3-way parallel Headless Chrome CDP capturer, seam auditor, and determinism verifier."""
from __future__ import annotations

import argparse
import asyncio
import base64
import functools
import hashlib
import http.server
import io
import json
import os
import pathlib
import shutil
import socket
import subprocess
import tempfile
import threading
import time
import urllib.request

from PIL import Image, ImageDraw, ImageFont
import websockets

CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
]


def find_chrome() -> str:
    env_p = os.environ.get("CHROME_PATH")
    if env_p and pathlib.Path(env_p).exists():
        return env_p
    for c in CHROME_CANDIDATES:
        if pathlib.Path(c).exists():
            return c
    raise FileNotFoundError("Chrome/Edge binary not found")


def find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass


class HighBacklogHTTPServer(http.server.ThreadingHTTPServer):
    request_queue_size = 128
    allow_reuse_address = True
    daemon_threads = True


def start_http_server(root_dir: pathlib.Path) -> tuple[http.server.ThreadingHTTPServer, int]:
    port = find_free_port()
    handler = functools.partial(QuietHandler, directory=str(root_dir))
    server = HighBacklogHTTPServer(("127.0.0.1", port), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, port


def launch_chrome(chrome_bin: str, debug_port: int, width: int, height: int) -> tuple[subprocess.Popen, pathlib.Path]:
    user_dir = pathlib.Path(tempfile.mkdtemp(prefix=f"fc_cdp_{debug_port}_"))
    cmd = [
        chrome_bin,
        "--headless=new",
        f"--remote-debugging-port={debug_port}",
        f"--user-data-dir={user_dir}",
        f"--window-size={width},{height}",
        "--force-device-scale-factor=1",
        "--force-color-profile=srgb",
        "--hide-scrollbars",
        "--mute-audio",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-background-timer-throttling",
        "--disable-renderer-backgrounding",
        "--disable-backgrounding-occluded-windows",
        "--disable-ipc-flooding-protection",
        "about:blank",
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return proc, user_dir


def wait_for_ws_url(debug_port: int, timeout: float = 25.0) -> str:
    deadline = time.time() + timeout
    url = f"http://127.0.0.1:{debug_port}/json/list"
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=1.5) as resp:
                targets = json.loads(resp.read().decode("utf-8"))
            for t in targets:
                if t.get("type") == "page" and t.get("webSocketDebuggerUrl"):
                    return t["webSocketDebuggerUrl"]
        except Exception:
            pass
        time.sleep(0.2)
    raise TimeoutError(f"Chrome CDP port {debug_port} timeout")


class CDPClient:
    def __init__(self, ws):
        self.ws = ws
        self._id = 0

    async def call(self, method: str, params: dict | None = None) -> dict:
        self._id += 1
        cid = self._id
        await self.ws.send(json.dumps({"id": cid, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(await self.ws.recv())
            if msg.get("id") == cid:
                if "error" in msg:
                    raise RuntimeError(f"CDP {method}: {msg['error']}")
                return msg.get("result", {})


async def open_ready_session(cdp: CDPClient, page_url: str, width: int, height: int) -> None:
    await cdp.call("Page.enable")
    await cdp.call("Runtime.enable")
    await cdp.call(
        "Emulation.setDeviceMetricsOverride",
        {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": False},
    )
    await cdp.call("Page.navigate", {"url": page_url})
    for _ in range(180):
        res = await cdp.call("Runtime.evaluate", {"expression": "Boolean(window.__ready)", "returnByValue": True})
        if res.get("result", {}).get("value") is True:
            return
        await asyncio.sleep(0.1)
    err = await cdp.call("Runtime.evaluate", {"expression": "String(window.__readyError || 'timeout')", "returnByValue": True})
    raise RuntimeError(f"Page not ready: {err}")


async def snap_frame(cdp: CDPClient, frame_idx: int) -> tuple[bytes, str]:
    ev = await cdp.call(
        "Runtime.evaluate",
        {
            "expression": f"(async () => {{ window.__seekFrame({frame_idx}); await window.__rafFlush(); return window.__lastError || ''; }})()",
            "awaitPromise": True,
            "returnByValue": True,
        },
    )
    js_err = ev.get("result", {}).get("value") or ""
    shot = await cdp.call(
        "Page.captureScreenshot",
        {"format": "png", "fromSurface": True, "captureBeyondViewport": False, "optimizeForSpeed": False},
    )
    return base64.b64decode(shot["data"]), js_err


async def worker_run(
    worker_idx: int,
    chrome_bin: str,
    page_url: str,
    width: int,
    height: int,
    tasks: list[tuple[int, pathlib.Path]],
    run_determinism_check: bool = False,
) -> dict:
    if not tasks and not run_determinism_check:
        return {"captured": 0, "errors": [], "det_ok": True}
    debug_port = find_free_port()
    proc, user_dir = launch_chrome(chrome_bin, debug_port, width, height)
    errors: list[str] = []
    det_ok = True
    captured = 0
    try:
        ws_url = await asyncio.to_thread(wait_for_ws_url, debug_port)
        async with websockets.connect(ws_url, max_size=48 * 1024 * 1024) as ws:
            cdp = CDPClient(ws)
            await open_ready_session(cdp, page_url, width, height)

            if run_determinism_check:
                # Verify 1) reverse seek 885 -> 0 -> 885 pixel-identical, 2) silence F867 == F878 pixel-identical
                def rgb_sha(png_bytes: bytes) -> str:
                    with Image.open(io.BytesIO(png_bytes)) as im:
                        return hashlib.sha256(im.convert("RGB").tobytes()).hexdigest()

                b885_a, e1 = await snap_frame(cdp, 885)
                _, _ = await snap_frame(cdp, 0)
                b885_b, e2 = await snap_frame(cdp, 885)
                b867, e3 = await snap_frame(cdp, 867)
                b878, e4 = await snap_frame(cdp, 878)
                for e in (e1, e2, e3, e4):
                    if e:
                        errors.append(e)
                h885_a, h885_b = rgb_sha(b885_a), rgb_sha(b885_b)
                h867, h878 = rgb_sha(b867), rgb_sha(b878)
                if h885_a != h885_b:
                    det_ok = False
                    errors.append(f"Determinism FAIL on F885 reverse seek: {h885_a[:12]} != {h885_b[:12]}")
                if h867 != h878:
                    det_ok = False
                    errors.append(f"Silence Stillness FAIL F867 != F878: {h867[:12]} != {h878[:12]}")
                if det_ok:
                    print(f"  [verify] Determinism PASS (F885={h885_a[:10]}) & Silence Stillness PASS (F867==F878={h867[:10]})", flush=True)

            for idx, (frame_idx, out_path) in enumerate(tasks):
                png_bytes, js_err = await snap_frame(cdp, frame_idx)
                if js_err:
                    errors.append(f"F{frame_idx:04d}: {js_err}")
                out_path.parent.mkdir(parents=True, exist_ok=True)
                tmp_path = out_path.with_suffix(".tmp")
                tmp_path.write_bytes(png_bytes)
                tmp_path.replace(out_path)
                captured += 1
                if (idx + 1) % 60 == 0 or (idx + 1) == len(tasks):
                    print(f"  [worker-{worker_idx}] {idx + 1}/{len(tasks)} captured", flush=True)
    finally:
        try:
            proc.terminate()
            proc.wait(timeout=5)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
        shutil.rmtree(user_dir, ignore_errors=True)
    return {"captured": captured, "errors": errors, "det_ok": det_ok}


def build_grid(items: list[tuple[str, pathlib.Path]], out_path: pathlib.Path, cols: int, tile_w: int, tile_h: int, title: str) -> None:
    if not items:
        return
    hdr_h = 30
    pad = 14
    rows = (len(items) + cols - 1) // cols
    cw = pad + cols * (tile_w + pad)
    ch = 50 + rows * (tile_h + hdr_h + pad) + pad
    sheet = Image.new("RGB", (cw, ch), (16, 19, 24))
    draw = ImageDraw.Draw(sheet)
    try:
        f_title = ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc", 20)
        f_lbl = ImageFont.truetype(r"C:\Windows\Fonts\consolab.ttf", 13)
    except Exception:
        f_title = f_lbl = ImageFont.load_default()
    draw.text((pad, 13), title, fill=(247, 245, 239), font=f_title)
    for idx, (lbl, p) in enumerate(items):
        r, c = divmod(idx, cols)
        x = pad + c * (tile_w + pad)
        y = 50 + r * (tile_h + hdr_h + pad)
        draw.rectangle([x - 1, y - 1, x + tile_w + 1, y + hdr_h + tile_h + 1], outline=(52, 59, 70), width=1)
        draw.rectangle([x, y, x + tile_w, y + hdr_h], fill=(25, 29, 36))
        draw.text((x + 8, y + 7), lbl, fill=(239, 134, 98), font=f_lbl)
        with Image.open(p) as im:
            sheet.paste(im.convert("RGB").resize((tile_w, tile_h), Image.Resampling.LANCZOS), (x, y + hdr_h))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, format="PNG", optimize=True)


async def run_async(args) -> int:
    media_dir = pathlib.Path(__file__).resolve().parents[1]
    repo_root = media_dir.parents[1]
    artifacts = repo_root / ".artifacts/figcraft-2.1"
    preview_dir = repo_root / "media/preview"
    tl = json.loads((media_dir / "timeline.json").read_text(encoding="utf-8"))
    width, height = int(tl["width"]), int(tl["height"])

    chrome_bin = find_chrome()
    server, http_port = start_http_server(repo_root)
    page_url = f"http://127.0.0.1:{http_port}/media/figcraft-2.1/index.html"
    t0 = time.time()

    try:
        if args.mode == "stills":
            stills_dir = artifacts / "review/stills"
            seam_dir = artifacts / "review/seams"
            stills_dir.mkdir(parents=True, exist_ok=True)
            seam_dir.mkdir(parents=True, exist_ok=True)

            tasks: list[tuple[int, pathlib.Path]] = []
            hero_meta: list[tuple[str, pathlib.Path]] = []
            for item in tl["review_stills"]:
                f_idx = int(item["frame"])
                lbl = f"{item['label']} ({f_idx/tl['fps']:.2f}s)"
                p = stills_dir / f"{item['label']}.png"
                hero_meta.append((lbl, p))
                tasks.append((f_idx, p))

            seam_meta: list[tuple[str, pathlib.Path]] = []
            for cut in tl.get("seam_audit_cuts", [105, 615, 885]):
                for off in (-3, -1, 0, 1, 3):
                    f_idx = cut + off
                    tag = f"C{cut}{off:+d}" if off != 0 else f"C{cut} (CUT)"
                    p = seam_dir / f"seam_{cut}_{f_idx:04d}.png"
                    seam_meta.append((f"{tag} F{f_idx}", p))
                    tasks.append((f_idx, p))

            n_w = min(args.workers, max(1, len(tasks)))
            buckets = [tasks[i::n_w] for i in range(n_w)]
            res_list = await asyncio.gather(
                *[
                    worker_run(i + 1, chrome_bin, page_url, width, height, b, run_determinism_check=(i == 0))
                    for i, b in enumerate(buckets)
                ]
            )
            errs = [e for r in res_list for e in r["errors"]]
            det_ok = all(r["det_ok"] for r in res_list)

            build_grid(hero_meta, artifacts / "review/contact-sheet.png", cols=4, tile_w=480, tile_h=270, title=f"FigCraft 2.1 Keyframe Contact Sheet ({len(hero_meta)} Stills @ 1920x1080)")
            build_grid(seam_meta, artifacts / "review/seam-sheet.png", cols=5, tile_w=360, tile_h=203, title="FigCraft 2.1 Seam Audit Strips (C-3, C-1, CUT, C+1, C+3)")
            # True 360x203 phone thumbnail legibility sheet
            phone_picks = [hero_meta[i] for i in (0, 2, 5, 8, 11, 13, 14, 15) if i < len(hero_meta)]
            build_grid(phone_picks, artifacts / "review/mobile-360px.png", cols=4, tile_w=360, tile_h=203, title="True 360x203 Phone Thumbnail Legibility Check")

            # Save Frame 0 poster
            preview_dir.mkdir(parents=True, exist_ok=True)
            if hero_meta:
                shutil.copy2(hero_meta[0][1], preview_dir / "figcraft-2.1-poster.png")

            print(f"[stills] Captured {len(tasks)} frames in {time.time()-t0:.1f}s | det_ok={det_ok} | errors={len(errs)}")
            if errs:
                print("ERRORS:", errs[:8])
                return 1
            return 0 if det_ok else 1

        else:
            frames_dir = artifacts / "frames"
            if args.clean and frames_dir.exists():
                shutil.rmtree(frames_dir)
            frames_dir.mkdir(parents=True, exist_ok=True)

            total = int(tl["frames"])
            tasks = []
            for f_idx in range(total):
                p = frames_dir / f"frame_{f_idx:06d}.png"
                if not args.resume or not p.exists():
                    tasks.append((f_idx, p))

            print(f"[frames] Capturing {len(tasks)}/{total} frames (1920x1080 @ {tl['fps']}fps) with {args.workers} Chrome workers...", flush=True)
            n_w = min(args.workers, max(1, len(tasks)))
            chunk = (len(tasks) + n_w - 1) // n_w
            buckets = [tasks[i * chunk : (i + 1) * chunk] for i in range(n_w)]
            res_list = await asyncio.gather(
                *[worker_run(i + 1, chrome_bin, page_url, width, height, b, run_determinism_check=(i == 0)) for i, b in enumerate(buckets)]
            )
            errs = [e for r in res_list for e in r["errors"]]
            det_ok = all(r["det_ok"] for r in res_list)
            dt = time.time() - t0
            print(f"[frames] DONE {len(tasks)} frames in {dt:.1f}s ({len(tasks)/max(dt,0.1):.1f} fps) | det_ok={det_ok} | errors={len(errs)}")
            if errs:
                print("ERRORS:", errs[:8])
                return 1
            return 0 if det_ok else 1
    finally:
        server.shutdown()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["stills", "frames"], default="stills")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--clean", action="store_true")
    ap.add_argument("--resume", action="store_true")
    args = ap.parse_args()
    return asyncio.run(run_async(args))


if __name__ == "__main__":
    raise SystemExit(main())
