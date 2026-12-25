#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verify FigCraft 2.0 single-skill distribution invariants.

Checks:
  1. Exactly ONE SKILL.md exists anywhere in the repository (`skills/figcraft/SKILL.md`).
  2. `skills/figcraft/` is 100% self-contained: copying it alone to a clean temp dir runs
     `doctor.py`, `render.py --list`, and `check.py` with zero external repo dependencies.
  3. Zero markdown relative links inside `skills/figcraft/` escape the skill folder.
  4. Total `skills/figcraft/` footprint stays lean (< 5 MiB).
"""
from __future__ import annotations

from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

REPO = Path(__file__).resolve().parent.parent
SKILL_DIR = REPO / "skills" / "figcraft"


def check_single_skill_md() -> None:
    found = [
        p.relative_to(REPO).as_posix()
        for p in REPO.rglob("SKILL.md")
        if ".git" not in p.parts
    ]
    expected = ["skills/figcraft/SKILL.md"]
    assert found == expected, f"Expected exactly {expected}, found {found}"
    print(f"[OK] Single SKILL.md invariant: {found[0]}")


def check_no_escaping_links() -> None:
    link_re = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
    bad: list[str] = []
    for md in SKILL_DIR.rglob("*.md"):
        text = md.read_text(encoding="utf-8", errors="replace")
        for m in link_re.finditer(text):
            href = m.group(1).strip().split("#", 1)[0]
            if not href or href.startswith(("http://", "https://", "mailto:")):
                continue
            target = (md.parent / href).resolve()
            try:
                target.relative_to(SKILL_DIR.resolve())
            except ValueError:
                bad.append(f"{md.relative_to(REPO)} -> {href} (escapes skills/figcraft)")
                continue
            if not target.exists():
                bad.append(f"{md.relative_to(REPO)} -> {href} (missing target)")
    assert not bad, "Broken or escaping links inside skills/figcraft:\n  " + "\n  ".join(bad)
    print("[OK] Zero escaping or broken Markdown links inside skills/figcraft/")


def check_size() -> None:
    files = [p for p in SKILL_DIR.rglob("*") if p.is_file() and "__pycache__" not in p.parts]
    total_mb = sum(p.stat().st_size for p in files) / (1024 * 1024)
    print(f"[OK] skills/figcraft footprint: {len(files)} files, {total_mb:.2f} MiB (target <= 1.50 MiB, hard cap < 5.00 MiB)")
    assert total_mb < 5.0, f"Skill folder too large ({total_mb:.2f} MiB >= 5.0 MiB)"


def check_isolated_copy() -> None:
    with tempfile.TemporaryDirectory(prefix="figcraft-isolated-") as td:
        dst = Path(td) / "figcraft"
        out_dir = Path(td) / "out"
        shutil.copytree(SKILL_DIR, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        for args in (
            [sys.executable, str(dst / "scripts" / "doctor.py")],
            [sys.executable, str(dst / "scripts" / "render.py"), "--list"],
            [sys.executable, str(dst / "scripts" / "explainer_kit.py"), "--self-test", "--layout", "encoder-decoder", "--out", str(out_dir / "transformer")],
            [sys.executable, str(dst / "scripts" / "check.py")],
        ):
            proc = subprocess.run(args, cwd=td, capture_output=True, text=True)
            assert proc.returncode == 0, f"Isolated check failed ({args}):\n{proc.stdout}\n{proc.stderr}"
        assert (out_dir / "transformer.svg").is_file(), "Isolated explainer_kit did not generate standalone SVG"
    print("[OK] Isolated single-folder copy passed doctor.py, explainer_kit --self-test & check.py")


def check_clean_artifacts() -> None:
    """Verify zero personal workspace paths leaked, NOTICE parity, and showcase manifests/audits."""
    import json

    forbidden = ("C:\\Awork", "C:/Awork", "C:\\Users\\", "/Users/", "C:\\Asoftware")
    leaks: list[str] = []
    for folder in (SKILL_DIR, REPO / "showcase", REPO / "docs", REPO / "prompts"):
        for p in folder.rglob("*"):
            if not p.is_file() or p.suffix.lower() not in (".py", ".md", ".json", ".txt", ".yaml", ".yml", ".svg"):
                continue
            txt_body = p.read_text(encoding="utf-8", errors="replace")
            for pat in forbidden:
                if pat in txt_body:
                    leaks.append(f"{p.relative_to(REPO).as_posix()} contains {pat!r}")
    assert not leaks, "Personal path leak detected:\n  " + "\n  ".join(leaks)
    print("[OK] Zero personal workspace path leaks across skills/, showcase/, docs/, prompts/ (incl. SVGs)")

    for notice_p in (REPO / "NOTICE.md", SKILL_DIR / "NOTICE.md"):
        body = notice_p.read_text(encoding="utf-8")
        assert "paper-craft-skills" in body, f"Missing paper-craft-skills attribution in {notice_p.relative_to(REPO)}"
    print("[OK] Both root and skill NOTICE.md include upstream attributions")

    # Cross-platform LF check on audited showcase specs (prevents CRLF/LF SHA-256 drift on Linux/GitHub checkouts)
    crlf_files: list[str] = []
    for sp in list((REPO / "showcase").rglob("spec.json")) + list((SKILL_DIR / "examples" / "specs").glob("*.json")):
        if b"\r\n" in sp.read_bytes():
            crlf_files.append(sp.relative_to(REPO).as_posix())
    assert not crlf_files, f"CRLF line endings found in audited/example spec JSON(s): {crlf_files}"
    print("[OK] All showcase and bundled spec JSONs use LF line endings (cross-platform SHA-256 stable)")

    # Validate every showcase audit.json (Hero 01–04)
    for aud in sorted((REPO / "showcase").rglob("audit.json")):
        sdir = aud.parent
        img = sdir / "preview.png"
        spec_cand = sdir / "spec.json"
        cmd = [sys.executable, str(SKILL_DIR / "scripts" / "audit_figure.py"), "validate", "--audit", str(aud), "--image", str(img)]
        if spec_cand.is_file():
            cmd.extend(["--spec", str(spec_cand)])
        proc_aud = subprocess.run(cmd, capture_output=True, text=True)
        assert proc_aud.returncode == 0, f"RenderAudit failed for {aud.relative_to(REPO)}:\n{proc_aud.stdout}\n{proc_aud.stderr}"
    print("[OK] All showcase RenderAudit v2 ledgers validated cleanly (exit code 0)")

    # Hero 04 canonical 8 files & spec parity with bundled example
    h4 = REPO / "showcase" / "transformer-explainer"
    req_h4 = ("README.md", "generate.py", "spec.json", "figure.svg", "figure.pdf", "preview.png", "figure.manifest.json", "audit.json")
    for fname in req_h4:
        assert (h4 / fname).is_file(), f"Hero 04 missing canonical file: {fname}"
    bundled_tf = json.loads((SKILL_DIR / "examples" / "specs" / "transformer-explainer.json").read_text(encoding="utf-8"))
    showcase_tf = json.loads((h4 / "spec.json").read_text(encoding="utf-8"))
    assert bundled_tf == showcase_tf, "Showcase Hero 04 spec.json diverged from bundled transformer-explainer.json"
    print("[OK] Hero 04 canonical files present and spec matches bundled example")

    for mf in (REPO / "showcase").rglob("*.manifest.json"):
        data = json.loads(mf.read_text(encoding="utf-8"))
        for fname in data.get("files", []):
            assert (mf.parent / fname).is_file(), f"Stale manifest reference: {mf.relative_to(REPO)} -> {fname}"
        exp_png = data.get("export", {}).get("png")
        if isinstance(exp_png, dict) and exp_png.get("file") and exp_png.get("bytes"):
            actual_sz = (mf.parent / exp_png["file"]).stat().st_size
            assert actual_sz == exp_png["bytes"], f"Byte mismatch in {mf.relative_to(REPO)}: {exp_png['bytes']} != {actual_sz}"
    print("[OK] All showcase manifest file references & byte counts match disk")


def main() -> int:
    check_single_skill_md()
    check_no_escaping_links()
    check_size()
    check_clean_artifacts()
    check_isolated_copy()
    print("PASS: All FigCraft 2.0 distribution invariants verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
