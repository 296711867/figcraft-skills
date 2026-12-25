#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""FigCraft 2.0 · RenderAudit v2 Ledger (Strict Full-Graph Coverage & SHA-256 Binding).

Exit codes for `validate`:
  0 : Audit record is valid, hashes match current files, full node/edge graph is covered
      with genuine observer evidence, zero blocking defects, and ALL checks passed.
  1 : Audit record is structurally valid & bound, but contains fail/unverified items.
  2 : Audit record is invalid, tampered/stale, missing expected nodes/edges, or contradicts PASS.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

AUDIT_SCHEMA = "figcraft/RenderAudit@2"
DEFAULT_PENDING = "pending visual inspection"
TOPOLOGY_QUESTIONS = (
    "q1_port_to_port_arrows",
    "q2_complete_information_flow",
    "q3_legibility_and_zero_collision",
    "q4_three_second_readability",
)
VALID_STATES = ("pass", "fail", "unverified")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def strip_png_metadata(image_path: Path) -> bool:
    """Strip ancillary text chunks/EXIF from a PNG in place for clean deliverables."""
    try:
        from PIL import Image
    except ImportError:
        return False
    if image_path.suffix.lower() != ".png":
        return False
    with Image.open(image_path) as im:
        clean = Image.new(im.mode, im.size)
        clean.putdata(list(im.getdata()))
        dpi = im.info.get("dpi")
        save_kw = {"dpi": dpi} if dpi else {}
        clean.save(image_path, format="PNG", **save_kw)
    return True


def _extract_expected_topology(spec: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]], str]:
    """Extract the complete resolved node & edge set (including auto-generated intra-stage wires)."""
    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []

    if spec.get("type") == "explainer":
        import explainer_kit

        resolved = explainer_kit.ExplainerFigure.from_spec(spec).resolve_topology()
        for nid in resolved["nodes"]:
            nodes.append({"id": nid, "status": "unverified", "evidence": DEFAULT_PENDING})
        for ed in resolved["edges"]:
            edges.append(
                {
                    "id": ed["id"],
                    "from": ed["from"],
                    "from_port": ed.get("from_port", "out"),
                    "to": ed["to"],
                    "to_port": ed.get("to_port", "in"),
                    "kind": ed.get("kind", "flow"),
                    "status": "unverified",
                    "evidence": DEFAULT_PENDING,
                }
            )
        return nodes, edges, "explainer"

    if spec.get("stages"):
        import sci_arch_kit

        resolved = sci_arch_kit.SCIFigure.from_spec(spec).resolve_topology()
        for nid in resolved["nodes"]:
            nodes.append({"id": nid, "status": "unverified", "evidence": DEFAULT_PENDING})
        for ed in resolved["edges"]:
            edges.append(
                {
                    "id": ed["id"],
                    "from": ed["from"],
                    "to": ed["to"],
                    "kind": ed["kind"],
                    "status": "unverified",
                    "evidence": DEFAULT_PENDING,
                }
            )
        return nodes, edges, "sci-architecture"

    if spec.get("bands"):
        for band in spec.get("bands", []):
            for nd in band.get("nodes", []):
                nodes.append({"id": nd["id"], "status": "unverified", "evidence": DEFAULT_PENDING})
        for idx, ed in enumerate(spec.get("edges", []), 1):
            edges.append(
                {
                    "id": ed.get("id", f"edge_{idx:02d}"),
                    "from": ed.get("from", ""),
                    "to": ed.get("to", ""),
                    "kind": ed.get("kind", "flow"),
                    "status": "unverified",
                    "evidence": DEFAULT_PENDING,
                }
            )
        return nodes, edges, "system-architecture"

    if spec.get("topology"):
        for comp in spec["topology"].get("components", []):
            if isinstance(comp, dict) and comp.get("id"):
                nodes.append({"id": comp["id"], "status": "unverified", "evidence": DEFAULT_PENDING})
        for idx, ed in enumerate(spec["topology"].get("connections", []), 1):
            edges.append(
                {
                    "id": ed.get("id", f"edge_{idx:02d}"),
                    "from": ed.get("from", ""),
                    "to": ed.get("to", ""),
                    "kind": ed.get("kind", "flow"),
                    "status": "unverified",
                    "evidence": DEFAULT_PENDING,
                }
            )
        return nodes, edges, "architecture"

    # Data / multi-panel spec: track panels as audited components
    if spec.get("type") == "multi-panel":
        for idx, panel in enumerate(spec.get("data", {}).get("panels", []), 1):
            nodes.append(
                {
                    "id": f"panel_{chr(96 + idx)}_{panel.get('type', 'plot')}",
                    "status": "unverified",
                    "evidence": DEFAULT_PENDING,
                }
            )
        return nodes, edges, "multi-panel"

    return [{"id": f"plot_{spec.get('type', 'data')}", "status": "unverified", "evidence": DEFAULT_PENDING}], edges, str(spec.get("type", "data"))


def _is_placeholder_evidence(ev: Any) -> bool:
    if not isinstance(ev, str):
        return True
    s = ev.strip().lower()
    return (not s) or (s == DEFAULT_PENDING) or s.startswith("pending") or s in ("todo", "tbd", "n/a")


def init_audit(
    spec_path: Path | None,
    image_path: Path,
    *,
    revision: str = "r0",
    clean_metadata: bool = False,
) -> dict[str, Any]:
    if not image_path.is_file():
        raise FileNotFoundError(f"Image not found: {image_path}")
    if clean_metadata:
        strip_png_metadata(image_path)

    spec_hash = ""
    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    figure_kind = "data"
    if spec_path:
        if not spec_path.is_file():
            raise FileNotFoundError(f"Spec not found: {spec_path}")
        spec_hash = sha256_file(spec_path)
        spec = json.loads(spec_path.read_text(encoding="utf-8-sig"))
        nodes, edges, figure_kind = _extract_expected_topology(spec)

    return {
        "schema": AUDIT_SCHEMA,
        "figure_kind": figure_kind,
        "revision": revision,
        "image_file": image_path.name,
        "image_sha256": sha256_file(image_path),
        "spec_file": spec_path.name if spec_path else "",
        "spec_sha256": spec_hash,
        "visual_inspector": "unassigned",
        "topology_four_questions": {
            q: {"status": "unverified", "evidence": DEFAULT_PENDING} for q in TOPOLOGY_QUESTIONS
        },
        "nodes": nodes,
        "edges": edges,
        "verdict": "UNVERIFIED",
        "defects": [],
    }


def validate_audit(audit_path: Path, image_path: Path, spec_path: Path | None = None) -> tuple[int, list[str]]:
    errors: list[str] = []
    try:
        record = json.loads(audit_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return 2, [f"Invalid audit JSON: {exc}"]

    if record.get("schema") != AUDIT_SCHEMA:
        errors.append(f"Unexpected schema {record.get('schema')!r}, expected {AUDIT_SCHEMA!r}")
    if not image_path.is_file():
        return 2, [f"Image file missing: {image_path}"]
    if record.get("image_sha256") != sha256_file(image_path):
        errors.append("Image SHA-256 mismatch: image changed after audit was recorded (stale audit).")

    resolved_spec_path: Path | None = None
    recorded_spec_sha = record.get("spec_sha256", "")
    if spec_path:
        if not spec_path.is_file():
            return 2, [f"Spec file missing: {spec_path}"]
        resolved_spec_path = spec_path
        if recorded_spec_sha != sha256_file(spec_path):
            errors.append("Spec SHA-256 mismatch: spec changed after audit was recorded.")
    elif recorded_spec_sha:
        inferred = audit_path.parent / record.get("spec_file", "") if record.get("spec_file") else None
        if inferred and inferred.is_file():
            resolved_spec_path = inferred
            if recorded_spec_sha != sha256_file(inferred):
                errors.append(f"Spec SHA-256 mismatch against {inferred.name}: spec changed after audit was recorded.")
        else:
            errors.append("Audit binds a spec_sha256 but --spec was not provided.")

    q_map = record.get("topology_four_questions")
    if not isinstance(q_map, dict) or any(q not in q_map for q in TOPOLOGY_QUESTIONS):
        errors.append("Missing required topology_four_questions keys.")

    # Full graph coverage validation (prevents empty, partial, extra-node, or duplicate-ID ledgers!)
    rec_nodes = record.get("nodes")
    rec_edges = record.get("edges")
    if not isinstance(rec_nodes, list) or not isinstance(rec_edges, list):
        errors.append("Audit nodes/edges must be lists.")
    else:
        act_node_ids = [n.get("id") for n in rec_nodes if isinstance(n, dict)]
        if len(act_node_ids) != len(rec_nodes) or any(not nid for nid in act_node_ids):
            errors.append("Every node entry in audit must be a dict with a non-empty id.")
        if len(act_node_ids) != len(set(act_node_ids)):
            errors.append("Duplicate node IDs in audit record.")

        act_edge_ids = [e.get("id") for e in rec_edges if isinstance(e, dict)]
        if len(act_edge_ids) != len(rec_edges) or any(not eid for eid in act_edge_ids):
            errors.append("Every edge entry in audit must be a dict with a non-empty id.")
        if len(act_edge_ids) != len(set(act_edge_ids)):
            errors.append("Duplicate edge IDs in audit record.")

        if resolved_spec_path:
            try:
                spec_obj = json.loads(resolved_spec_path.read_text(encoding="utf-8-sig"))
                exp_nodes, exp_edges, exp_kind = _extract_expected_topology(spec_obj)
            except Exception as exc:
                return 2, [f"Failed to parse bound spec {resolved_spec_path.name}: {exc}"]

            rec_kind = str(record.get("figure_kind", "")).strip()
            if rec_kind != exp_kind:
                errors.append(f"Audit figure_kind mismatch: recorded {rec_kind!r}, spec resolved {exp_kind!r}.")

            exp_node_ids = [n["id"] for n in exp_nodes]
            missing_nodes = sorted(set(exp_node_ids) - set(act_node_ids))
            extra_nodes = sorted(set(act_node_ids) - set(exp_node_ids))
            if missing_nodes:
                errors.append(f"Audit missing expected node(s): {missing_nodes}")
            if extra_nodes:
                errors.append(f"Audit contains unexpected/fabricated node(s): {extra_nodes}")

            has_ports = any("from_port" in e or "to_port" in e for e in exp_edges)
            if has_ports:
                exp_sigs = sorted(
                    (
                        e["id"],
                        e["from"],
                        e.get("from_port", "out"),
                        e["to"],
                        e.get("to_port", "in"),
                        e.get("kind", "flow"),
                    )
                    for e in exp_edges
                )
                act_sigs = sorted(
                    (
                        e.get("id", ""),
                        e.get("from", ""),
                        e.get("from_port", "out"),
                        e.get("to", ""),
                        e.get("to_port", "in"),
                        e.get("kind", "flow"),
                    )
                    for e in rec_edges
                    if isinstance(e, dict)
                )
                if act_sigs != exp_sigs:
                    missing_e = sorted(set(exp_sigs) - set(act_sigs))
                    extra_e = sorted(set(act_sigs) - set(exp_sigs))
                    errors.append(
                        f"Audit port-aware edge mismatch (expected {len(exp_sigs)}, got {len(act_sigs)}; "
                        f"missing={missing_e[:3]}, extra={extra_e[:3]})."
                    )
            else:
                exp_edge_pairs = sorted((e["from"], e["to"]) for e in exp_edges)
                act_edge_pairs = sorted((e.get("from", ""), e.get("to", "")) for e in rec_edges if isinstance(e, dict))
                if act_edge_pairs != exp_edge_pairs:
                    errors.append(f"Audit edge coverage mismatch: expected {len(exp_edge_pairs)} edges, got {len(act_edge_pairs)}.")

    if errors:
        return 2, errors

    pending_or_fail: list[str] = []
    evidence_errors: list[str] = []

    for q in TOPOLOGY_QUESTIONS:
        st = q_map[q].get("status")
        if st not in VALID_STATES:
            return 2, [f"Invalid status {st!r} for {q}"]
        if st != "pass":
            pending_or_fail.append(f"{q}={st}")
        elif _is_placeholder_evidence(q_map[q].get("evidence")):
            evidence_errors.append(f"{q} marked pass with placeholder/empty evidence")

    for group_name, items in (("nodes", rec_nodes), ("edges", rec_edges)):
        for item in items:
            st = item.get("status")
            if st not in VALID_STATES:
                return 2, [f"Invalid status {st!r} in {group_name}:{item.get('id')}"]
            if st != "pass":
                pending_or_fail.append(f"{group_name}:{item.get('id')}={st}")
            elif _is_placeholder_evidence(item.get("evidence")):
                evidence_errors.append(f"{group_name}:{item.get('id')} marked pass with placeholder evidence")

    # Check unresolved blocking defects
    blocking_defects = [
        d for d in record.get("defects", [])
        if isinstance(d, dict) and str(d.get("severity", "")).lower() in ("p0", "p1", "major", "blocking") and str(d.get("status", "open")).lower() != "fixed"
    ]

    verdict = str(record.get("verdict", "")).upper()
    inspector = str(record.get("visual_inspector", "")).strip()
    if verdict == "PASS":
        if not recorded_spec_sha or resolved_spec_path is None:
            return 2, ["Contradictory audit: PASS requires a bound spec file and spec_sha256."]
        if not rec_nodes:
            return 2, ["Contradictory audit: cannot certify PASS with zero audited nodes/panels."]
        if not inspector or inspector.lower() in ("unassigned", "none", "unknown"):
            return 2, ["Contradictory audit: verdict is PASS but visual_inspector is unassigned."]
        if pending_or_fail:
            return 2, [f"Contradictory audit: verdict is PASS but items are not pass: {pending_or_fail[:5]}"]
        if evidence_errors:
            return 2, [f"Invalid PASS evidence: {evidence_errors[:5]}"]
        if blocking_defects:
            return 2, [f"Contradictory audit: verdict is PASS with {len(blocking_defects)} open blocking defect(s)."]
        return 0, [f"ALL CHECKS PASSED ({len(rec_nodes)} nodes, {len(rec_edges)} edges, inspector={inspector})."]

    if evidence_errors:
        return 2, evidence_errors
    return 1, pending_or_fail or [f"Verdict is {verdict!r} (not PASS)"]


def main() -> int:
    ap = argparse.ArgumentParser(description="FigCraft 2.0 RenderAudit v2 CLI")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="Initialize an unverified RenderAudit v2 skeleton bound to file hashes")
    p_init.add_argument("--image", required=True, type=Path)
    p_init.add_argument("--spec", type=Path, default=None)
    p_init.add_argument("--out", required=True, type=Path)
    p_init.add_argument("--revision", default="r0")
    p_init.add_argument("--clean-metadata", action="store_true")

    p_val = sub.add_parser("validate", help="Validate RenderAudit v2 bindings, full coverage, and verdict")
    p_val.add_argument("--audit", required=True, type=Path)
    p_val.add_argument("--image", required=True, type=Path)
    p_val.add_argument("--spec", type=Path, default=None)

    args = ap.parse_args()
    if args.cmd == "init":
        rec = init_audit(args.spec, args.image, revision=args.revision, clean_metadata=args.clean_metadata)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(rec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        print(f"[INIT] Saved {args.out} (verdict=UNVERIFIED, nodes={len(rec['nodes'])}, edges={len(rec['edges'])})")
        return 0

    code, msgs = validate_audit(args.audit, args.image, args.spec)
    tag = {0: "PASS", 1: "INCOMPLETE/FAIL", 2: "INVALID"}[code]
    print(f"[{tag}] " + "; ".join(msgs))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
