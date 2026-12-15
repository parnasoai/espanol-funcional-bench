#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Reproducible deterministic evaluator for espanol-funcional-bench (0 external dependencies)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

RE_GERUND = re.compile(r"\b[a-záéíóúüñ]{3,}(?:ando|iendo|yendo)\b", re.IGNORECASE)
RE_GALICIAN = re.compile(
    r"\b(?:desenvolver|ferramentas|coti[aá]s|unha|a[ií]nda|c[oó]mpre|dun|xeito|sinxelo|nosa|an[aá]lise)\b",
    re.IGNORECASE,
)


def score_item(item: dict, response: str) -> tuple[bool, list[str]]:
    orc = item["oracle"]
    otype = orc["type"]
    reasons: list[str] = []
    txt = (response or "").strip()
    tl = txt.lower()
    if not txt:
        return False, ["empty_response"]

    if otype == "negative_constraints":
        pars = [p for p in re.split(r"\n\s*\n", txt) if p.strip()]
        if len(pars) != int(orc["exact_paragraphs"]):
            reasons.append(f"paragraphs={len(pars)}!={orc['exact_paragraphs']}")
        sents = [s for s in re.split(r"(?<=[.!?])\s+", txt) if s.strip()]
        if len(sents) != int(orc["exact_sentences"]):
            reasons.append(f"sentences={len(sents)}!={orc['exact_sentences']}")
        if orc.get("forbid_gerunds") and RE_GERUND.search(tl):
            reasons.append("forbidden_gerund_detected")
        if orc.get("forbid_bullets") and re.search(r"(?:^|\n)\s*[-*•]", txt):
            reasons.append("forbidden_bullet_detected")
        for kw in orc.get("must_include", []):
            if kw.lower() not in tl:
                reasons.append(f"missing_keyword:{kw}")

    elif otype == "spanish_stability":
        if orc.get("forbid_galician_portuguese") and RE_GALICIAN.search(tl):
            reasons.append("galician_portuguese_drift")
        kws = [k.lower() for k in orc.get("must_include_any", [])]
        if kws and not any(k in tl for k in kws):
            reasons.append("missing_domain_anchors")

    elif otype == "anti_calque":
        for bad in orc.get("forbid_substrings", []):
            if bad.lower() in tl:
                reasons.append(f"retained_calque:{bad}")

    elif otype == "conservative_edit":
        lbl = orc["expected_label"].lower()
        if lbl not in tl:
            reasons.append(f"missing_label:{orc['expected_label']}")
        if orc["expected_sentence"].lower() not in tl:
            reasons.append("missing_expected_sentence")

    return (len(reasons) == 0), reasons


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(Path(__file__).resolve().parent / "data" / "espanol_funcional_60.jsonl"))
    ap.add_argument("--predictions", default="", help="JSONL with {id, response}")
    ap.add_argument("--self-test", action="store_true", help="Verify chosen=100% PASS and rejected=100% FAIL")
    args = ap.parse_args()

    items = [json.loads(ln) for ln in Path(args.data).read_text(encoding="utf-8").splitlines() if ln.strip()]
    if args.self_test:
        ch_ok = sum(1 for it in items if score_item(it, it["chosen"])[0])
        rj_fail = sum(1 for it in items if not score_item(it, it["rejected"])[0])
        report = {"total": len(items), "chosen_pass": ch_ok, "rejected_fail": rj_fail, "ok": ch_ok == len(items) and rj_fail == len(items)}
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if report["ok"] else 1

    if not args.predictions:
        print("Specify --self-test or --predictions <path.jsonl>", file=sys.stderr)
        return 2
    preds = {r["id"]: r["response"] for r in (json.loads(ln) for ln in Path(args.predictions).read_text(encoding="utf-8").splitlines() if ln.strip())}
    by_cat: dict[str, list[int]] = {}
    passed = 0
    for it in items:
        ok, _ = score_item(it, preds.get(it["id"], ""))
        passed += int(ok)
        by_cat.setdefault(it["category"], [0, 0])
        by_cat[it["category"]][0] += int(ok)
        by_cat[it["category"]][1] += 1
    print(json.dumps({
        "total": len(items),
        "passed": passed,
        "accuracy_pct": round(100.0 * passed / max(1, len(items)), 2),
        "by_category": {k: {"passed": v[0], "total": v[1], "pct": round(100.0 * v[0] / v[1], 2)} for k, v in by_cat.items()},
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
