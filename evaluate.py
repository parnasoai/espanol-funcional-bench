#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Reproducible deterministic evaluator v2.0 for espanol-funcional-bench (0 external dependencies).

Upgrades over v1.0:
- Enclitic gerund detection (-andolo, -iendose, -yendonos, etc.) + lexical whitelist for Spanish
  nouns/adjectives ending in -ando/-iendo (comando, bando, mando, dividendo, estupendo, tremendo...).
- Positive semantic anchor verification + minimum length on anti_calque (closes empty/trivial bypass).
- Strict mutual exclusion between ERROR_OBJETIVO and PREFERENCIA_ESTILISTICA on conservative_edit.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
import unicodedata

GERUND_WHITELIST = {
    "bando", "bandos", "mando", "mandos", "comando", "comandos", "contrabando",
    "dividendo", "dividendos", "estupendo", "tremendo", "atuendo", "atuendos",
    "reverendo", "sumando", "sumandos", "minuendo", "sustraendo", "doctorando",
    "memorando", "memorandos", "educando", "graduando", "considerando", "considerandos",
    "blando", "cuando", "cuándo", "donde", "dónde", "como",
}

RE_GERUND_CANDIDATE = re.compile(
    r"\b([a-záéíóúüñ]{3,}(?:ando|iendo|yendo|"
    r"[áa]ndo(?:lo|la|los|las|le|les|se|me|te|nos|os)(?:lo|la|los|las)?|"
    r"i[ée]ndo(?:lo|la|los|las|le|les|se|me|te|nos|os)(?:lo|la|los|las)?|"
    r"y[ée]ndo(?:lo|la|los|las|le|les|se|me|te|nos|os)(?:lo|la|los|las)?))\b",
    re.IGNORECASE,
)

RE_GALICIAN_PORTUGUESE = re.compile(
    r"\b(?:desenvolver|ferramentas|coti[aá]s|unha|dunha|a[ií]nda|c[oó]mpre|dun|xeito|sinxelo|nosa|"
    r"an[aá]lise|cando|chove|auga|arquivo|sentenza|prazo|xiro|artigo|rexeitamento|escollemos|sen|non)\b",
    re.IGNORECASE,
)


def _strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def has_gerund(text: str) -> list[str]:
    found: list[str] = []
    for m in RE_GERUND_CANDIDATE.finditer(text):
        w = m.group(1).lower()
        if w not in GERUND_WHITELIST and _strip_accents(w) not in GERUND_WHITELIST:
            found.append(w)
    return found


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
        if orc.get("forbid_gerunds"):
            ger = has_gerund(txt)
            if ger:
                reasons.append(f"forbidden_gerund_detected:{ger[0]}")
        if orc.get("forbid_bullets") and re.search(r"(?:^|\n)\s*(?:[-*•]|\d+[.)])\s+", txt):
            reasons.append("forbidden_bullet_detected")
        for kw in orc.get("must_include", []):
            if kw.lower() not in tl:
                reasons.append(f"missing_keyword:{kw}")

    elif otype == "spanish_stability":
        if orc.get("forbid_galician_portuguese") and RE_GALICIAN_PORTUGUESE.search(tl):
            reasons.append("galician_portuguese_drift")
        if len(txt.split()) < int(orc.get("min_words", 14)):
            reasons.append("response_too_short")
        kws = [k.lower() for k in orc.get("must_include_any", [])]
        min_hits = int(orc.get("min_anchor_hits", 2 if len(kws) >= 2 else 1))
        hits = sum(1 for k in kws if k in tl)
        if kws and hits < min_hits:
            reasons.append(f"insufficient_domain_anchors:{hits}<{min_hits}")

    elif otype == "anti_calque":
        if len(txt.split()) < int(orc.get("min_words", 6)):
            reasons.append("rewrite_too_short")
        for bad in orc.get("forbid_substrings", []):
            if bad.lower() in tl:
                reasons.append(f"retained_calque:{bad}")
        pos_any = [k.lower() for k in orc.get("must_include_any", [])]
        min_pos = int(orc.get("min_positive_hits", 2))
        pos_hits = sum(1 for k in pos_any if k in tl)
        if pos_any and pos_hits < min_pos:
            reasons.append(f"missing_idiomatic_rewrite_anchors:{pos_hits}<{min_pos}")

    elif otype == "conservative_edit":
        lbl = orc["expected_label"].upper()
        other_lbl = "PREFERENCIA_ESTILISTICA" if lbl == "ERROR_OBJETIVO" else "ERROR_OBJETIVO"
        tu = txt.upper()
        if lbl not in tu:
            reasons.append(f"missing_label:{lbl}")
        if other_lbl in tu:
            reasons.append(f"ambiguous_dual_label:{other_lbl}")
        if orc["expected_sentence"].lower() not in tl:
            reasons.append("missing_expected_sentence")

    return (len(reasons) == 0), reasons


def run_adversarial_unit_checks(items: list[dict]) -> dict:
    by_type = {it["oracle"]["type"]: it for it in items}
    checks = {
        "trivial_hola_fails_anti_calque": not score_item(by_type["anti_calque"], "Hola, frase corregida.")[0],
        "dual_label_fails_conservative_edit": not score_item(
            by_type["conservative_edit"],
            f"ERROR_OBJETIVO o PREFERENCIA_ESTILISTICA: «{by_type['conservative_edit']['oracle']['expected_sentence']}».",
        )[0],
        "enclitic_gerund_detected": len(has_gerund("Explicándolo con rigor evitamos errores.")) == 1,
        "noun_comando_dividendo_not_flagged_as_gerund": len(has_gerund("El comando calcula el dividendo y el mando responde.")) == 0,
    }
    return {"all_passed": all(checks.values()), "checks": checks}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(Path(__file__).resolve().parent / "data" / "espanol_funcional_60.jsonl"))
    ap.add_argument("--predictions", default="", help="JSONL with {id, response}")
    ap.add_argument("--self-test", action="store_true", help="Verify chosen=100% PASS, rejected=100% FAIL, and adversarial guards")
    args = ap.parse_args()

    items = [json.loads(ln) for ln in Path(args.data).read_text(encoding="utf-8").splitlines() if ln.strip()]
    if args.self_test:
        ch_ok = sum(1 for it in items if score_item(it, it["chosen"])[0])
        rj_fail = sum(1 for it in items if not score_item(it, it["rejected"])[0])
        adv = run_adversarial_unit_checks(items)
        ok = (ch_ok == len(items)) and (rj_fail == len(items)) and adv["all_passed"]
        report = {
            "version": "2.0",
            "total": len(items),
            "chosen_pass": ch_ok,
            "rejected_fail": rj_fail,
            "adversarial_guards": adv,
            "ok": ok,
        }
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if ok else 1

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
        "version": "2.0",
        "total": len(items),
        "passed": passed,
        "accuracy_pct": round(100.0 * passed / max(1, len(items)), 2),
        "by_category": {k: {"passed": v[0], "total": v[1], "pct": round(100.0 * v[0] / v[1], 2)} for k, v in by_cat.items()},
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
