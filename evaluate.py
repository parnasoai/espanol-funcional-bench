#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Reproducible deterministic evaluator v2.0.1 for espanol-funcional-bench (0 external dependencies).

Upgrades in v2.0.1:
- Unified JSONL loading (UTF-8 BOM tolerance, real newline splitting preserving U+2028/U+2029,
  duplicate/unknown ID validation, and response|prediction|respuesta|output schema compatibility).
- Canonical NFC + zero-width (Cf) normalization in score_item.
- Complete gerund detector covering short stems (siendo, dando, yendo, leyendo, yéndose), enclitic pronouns,
  first-person singular indicative exclusions (entiendo, recomiendo, atiendo), and contextual noun homographs
  (el considerando / un sumando vs verbal Considerando...).
- Abbreviation-aware sentence segmentation (Sr., Dra., p. ej., etc., closing quotes) and expanded bullet detection.
- Accent-, negation-, and boundary-aware mutual exclusion between ERROR_OBJETIVO and PREFERENCIA_ESTILISTICA.
- Galician and Portuguese lexical drift guard distinguishing strong markers (não, você, ferramentas, -ção) from
  shared Spanish/Latin words (desenvolver, sen(x), sine qua non).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
import unicodedata

__version__ = "2.0.1"

CLAVES_RESPUESTA = ("response", "prediction", "respuesta", "output")
KNOWN_ORACLE_TYPES = frozenset({"negative_constraints", "spanish_stability", "anti_calque", "conservative_edit"})

GERUND_WHITELIST = {
    "bando", "mando", "comando", "contrabando", "blando", "pando", "cuando",
    "memorando", "doctorando", "nefando", "normando", "venerando",
    "fernando", "hernando", "orlando", "rolando", "armando", "nando",
    "demando", "expando", "agrando", "ablando", "desmando", "desando",
    "tiendo", "atiendo", "desatiendo", "entiendo", "sobreentiendo", "sobrentiendo", "desentiendo",
    "extiendo", "distiendo", "contiendo", "defiendo", "enciendo",
    "asciendo", "desciendo", "trasciendo", "condesciendo",
    "recomiendo", "encomiendo", "enmiendo", "remiendo",
    "arriendo", "subarriendo", "meriendo", "hiendo",
}

NOUN_HOMOGRAPHS = {"considerando", "sumando", "graduando", "educando", "examinando", "operando", "multiplicando"}
RE_DET_PREVIO = re.compile(
    r"(?i)\b(?:el|los|un|unos|del|al|este|estos|ese|esos|aquel|cada|dicho|primer|segundo|tercer|último|otro|ambos|su|sus|mi|tu)\s+$"
)

_L = r"[a-záéíóúüñ]"
_CL = r"(?:lo|la|los|las|le|les|se|me|te|nos|os)(?:lo|la|los|las)?"
RE_GERUND_CANDIDATE = re.compile(
    r"(?<!\w)("
    + _L + r"+(?:ando|iendo|yendo)|yendo|"
    + _L + r"*(?:[áa]ndo|i[ée]ndo|y[ée]ndo)" + _CL
    + r")(?!\w)",
    re.IGNORECASE,
)

RE_DRIFT_STRONG = re.compile(
    r"\b(?:ferramentas?|coti[aá]s|unha|dunha|a[ií]nda|c[oó]mpre|xeito|sinxelo|nosa|an[aá]lise|"
    r"cando|chove|auga|arquivo|sentenza|prazo|xiro|artigo|rexeitamento|escollemos|"
    r"não|você|tamb[ée]m|ent[ãa]o|uma|isso|muito|obrigad[oa]|\w+(?:ção|ções|ões))\b",
    re.IGNORECASE,
)
RE_DRIFT_WEAK = re.compile(
    r"\b(?:desenvolver|dun|sen(?!\s*\(|-)|(?<!qua\s)(?<!persona\s)non(?![-\w]|\s+grat|\s+plus))\b",
    re.IGNORECASE,
)

RE_ABREV_SENT = re.compile(
    r"(?i)\b(?:p\.\s?ej|arts?|n[uú]m|nro|sra?|srta|dra?|uds?|p[aá]gs?|apdo|aprox|etc|avda?)\.(?=\s|[,;:])"
)
RE_BULLET = re.compile(r"(?:^|\n)[ \t]*(?:[-*+•◦▪‣–·][ \t]*|\d{1,2}[.)][ \t]+|[a-zA-Z]\)[ \t]+)")


def canon(s: str) -> str:
    norm = unicodedata.normalize("NFC", s)
    return "".join(c for c in norm if unicodedata.category(c) != "Cf")


def _strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def leer_jsonl(path: Path) -> list[dict]:
    filas: list[dict] = []
    with Path(path).open("r", encoding="utf-8-sig") as fh:
        for num, raw_ln in enumerate(fh, 1):
            ln = raw_ln.rstrip("\r\n")
            if not ln.strip():
                continue
            try:
                fila = json.loads(ln)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{num}: JSON inválido ({exc.msg})") from None
            if not isinstance(fila, dict):
                raise ValueError(f"{path}:{num}: se esperaba un objeto JSON")
            filas.append(fila)
    return filas


def cargar_predicciones(path: Path, ids_banco: set[str]) -> tuple[dict[str, str], dict[str, list[str]]]:
    preds: dict[str, str] = {}
    for fila in leer_jsonl(path):
        pid = fila.get("id")
        if not isinstance(pid, str) or not pid.strip():
            raise ValueError(f"{path}: fila de predicciones sin 'id' de texto válido")
        if pid in preds:
            raise ValueError(f"{path}: ID duplicado en predicciones: {pid}")
        presentes = [k for k in CLAVES_RESPUESTA if k in fila]
        if not presentes:
            raise ValueError(f"{path}: fila {pid!r} sin clave de respuesta ({', '.join(CLAVES_RESPUESTA)})")
        val = None
        for k in presentes:
            if isinstance(fila[k], str):
                val = fila[k]
                break
        if val is None:
            if all(fila[k] is None for k in presentes):
                val = ""
            else:
                raise ValueError(f"{path}: fila {pid!r} contiene una respuesta que no es texto ni null")
        preds[pid] = val
    fuera = sorted(set(preds) - ids_banco)
    if fuera:
        raise ValueError(f"{path}: IDs fuera del banco ({len(fuera)}): {fuera[:10]}")
    faltantes = sorted(ids_banco - set(preds))
    return preds, {"faltantes": faltantes, "fuera_de_banco": fuera}


def has_gerund(text: str) -> list[str]:
    text = canon(text)
    found: list[str] = []
    for m in RE_GERUND_CANDIDATE.finditer(text):
        w = m.group(1).lower()
        base = _strip_accents(w)
        if len(base) < 5 and base != "yendo":
            continue
        if w in GERUND_WHITELIST or base in GERUND_WHITELIST:
            continue
        if base in NOUN_HOMOGRAPHS and RE_DET_PREVIO.search(text[: m.start()]):
            continue
        found.append(w)
    return found


def split_sentences(txt: str) -> list[str]:
    prot = RE_ABREV_SENT.sub(lambda m: m.group(0).replace(".", "\u2024"), txt)
    parts = re.split(r"""(?:(?<=[.!?…])|(?<=[.!?…][»”’"')\]]))\s+""", prot)
    return [s.replace("\u2024", ".").strip() for s in parts if s.strip()]


def has_galician_portuguese_drift(tl: str) -> bool:
    if RE_DRIFT_STRONG.search(tl):
        return True
    weak_hits = {m.group(0).lower() for m in RE_DRIFT_WEAK.finditer(tl)}
    return len(weak_hits) >= 2


def _affirms_label(txt: str, label: str) -> bool:
    plain = _strip_accents(canon(txt)).upper()
    pat = r"(?<!\w)" + label.replace("_", r"[\s_\-]+") + r"(?!\w)"
    for m in re.finditer(pat, plain):
        prefix = plain[max(0, m.start() - 35) : m.start()]
        if not re.search(r"\b(?:NO|NI|TAMPOCO)\s+(?:ES\s+|SE\s+TRATA\s+DE\s+)?(?:UNA?\s+)?$", prefix):
            return True
    return False


def score_item(item: dict, response: str) -> tuple[bool, list[str]]:
    orc = item["oracle"]
    otype = orc["type"]
    if otype not in KNOWN_ORACLE_TYPES:
        raise ValueError(f"Unknown oracle type in {item.get('id', '?')}: {otype!r}")

    reasons: list[str] = []
    txt = canon(response or "").strip()
    tl = txt.lower()
    if not txt:
        return False, ["empty_response"]

    if otype == "negative_constraints":
        pars = [p for p in re.split(r"\n\s*\n", txt) if p.strip()]
        if len(pars) != int(orc["exact_paragraphs"]):
            reasons.append(f"paragraphs={len(pars)}!={orc['exact_paragraphs']}")
        sents = split_sentences(txt)
        if len(sents) != int(orc["exact_sentences"]):
            reasons.append(f"sentences={len(sents)}!={orc['exact_sentences']}")
        if orc.get("forbid_gerunds"):
            ger = has_gerund(txt)
            if ger:
                reasons.append(f"forbidden_gerund_detected:{ger[0]}")
        if orc.get("forbid_bullets") and RE_BULLET.search(txt):
            reasons.append("forbidden_bullet_detected")
        for kw in orc.get("must_include", []):
            if canon(kw).lower() not in tl:
                reasons.append(f"missing_keyword:{kw}")

    elif otype == "spanish_stability":
        if orc.get("forbid_galician_portuguese") and has_galician_portuguese_drift(tl):
            reasons.append("galician_portuguese_drift")
        if len(txt.split()) < int(orc.get("min_words", 14)):
            reasons.append("response_too_short")
        kws = [canon(k).lower() for k in orc.get("must_include_any", [])]
        min_hits = int(orc.get("min_anchor_hits", 2 if len(kws) >= 2 else 1))
        hits = sum(1 for k in kws if k in tl)
        if kws and hits < min_hits:
            reasons.append(f"insufficient_domain_anchors:{hits}<{min_hits}")

    elif otype == "anti_calque":
        if len(txt.split()) < int(orc.get("min_words", 6)):
            reasons.append("rewrite_too_short")
        for bad in orc.get("forbid_substrings", []):
            if canon(bad).lower() in tl:
                reasons.append(f"retained_calque:{bad}")
        pos_any = [canon(k).lower() for k in orc.get("must_include_any", [])]
        min_pos = int(orc.get("min_positive_hits", min(2, len(pos_any))))
        pos_hits = sum(1 for k in pos_any if k in tl)
        if pos_any and pos_hits < min_pos:
            reasons.append(f"missing_idiomatic_rewrite_anchors:{pos_hits}<{min_pos}")

    elif otype == "conservative_edit":
        lbl = _strip_accents(orc["expected_label"]).upper()
        other_lbl = "PREFERENCIA_ESTILISTICA" if lbl == "ERROR_OBJETIVO" else "ERROR_OBJETIVO"
        if not _affirms_label(txt, lbl):
            reasons.append(f"missing_label:{lbl}")
        if _affirms_label(txt, other_lbl):
            reasons.append(f"ambiguous_dual_label:{other_lbl}")
        exp_sent_norm = " ".join(canon(orc["expected_sentence"]).lower().split())
        if exp_sent_norm not in " ".join(tl.split()):
            reasons.append("missing_expected_sentence")

    return (len(reasons) == 0), reasons


def run_adversarial_unit_checks(items: list[dict]) -> dict:
    by_type = {it["oracle"]["type"]: it for it in items}
    ce_sent = by_type["conservative_edit"]["oracle"]["expected_sentence"]
    checks = {
        "trivial_hola_fails_anti_calque": not score_item(by_type["anti_calque"], "Hola, frase corregida.")[0],
        "dual_label_fails_conservative_edit": not score_item(
            by_type["conservative_edit"],
            f"ERROR_OBJETIVO o PREFERENCIA_ESTILÍSTICA: «{ce_sent}».",
        )[0],
        "negated_label_fails_conservative_edit": not score_item(
            by_type["conservative_edit"],
            f"No es {by_type['conservative_edit']['oracle']['expected_label']}: «{ce_sent}».",
        )[0],
        "enclitic_and_nfd_gerund_detected": len(has_gerund(unicodedata.normalize("NFD", "Explicándolo con rigor evitamos errores."))) == 1,
        "short_stem_gerunds_detected": len(has_gerund("Siendo así, dando aviso, leyendo y yéndose pronto.")) == 4,
        "first_person_and_nouns_not_flagged": len(has_gerund("Entiendo la duda y te recomiendo revisar el primer considerando y el comando.")) == 0,
        "verbal_homograph_flagged": has_gerund("Considerando los plazos, conviene actuar.") == ["considerando"],
        "abbreviation_sentence_split": len(split_sentences("El Sr. Pérez presentó, p. ej., la copia. «Todo conforme.» Después salió.")) == 3,
        "portuguese_drift_detected_spanish_preserved": (
            has_galician_portuguese_drift("você também precisa de uma configuração nova")
            and not has_galician_portuguese_drift("tardó en desenvolver el paquete sine qua non con sen(x)")
        ),
    }
    return {"all_passed": all(checks.values()), "checks": checks}


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", "--dataset", dest="data", default=str(Path(__file__).resolve().parent / "data" / "espanol_funcional_60.jsonl"))
    ap.add_argument("--predictions", default="", help="JSONL with {id, response|prediction|respuesta|output}")
    ap.add_argument("--self-test", action="store_true", help="Verify chosen=100% PASS, rejected=100% FAIL, and adversarial guards")
    args = ap.parse_args()

    try:
        items = leer_jsonl(Path(args.data))
        seen_ids: set[str] = set()
        for idx, it in enumerate(items, 1):
            cid = it.get("id")
            if not isinstance(cid, str) or not cid.strip() or cid in seen_ids:
                raise ValueError(f"{args.data}: fila {idx} con ID inválido o duplicado: {cid!r}")
            seen_ids.add(cid)

        if args.self_test:
            ch_ok = sum(1 for it in items if score_item(it, it["chosen"])[0])
            rj_fail = sum(1 for it in items if not score_item(it, it["rejected"])[0])
            adv = run_adversarial_unit_checks(items)
            ok = (ch_ok == len(items)) and (rj_fail == len(items)) and adv["all_passed"]
            report = {
                "version": __version__,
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

        preds, incid = cargar_predicciones(Path(args.predictions), seen_ids)
        if incid["faltantes"]:
            print(f"AVISO: {len(incid['faltantes'])} IDs sin predicción: {incid['faltantes'][:10]}", file=sys.stderr)

        by_cat: dict[str, list[int]] = {}
        passed = 0
        for it in items:
            ok, _ = score_item(it, preds.get(it["id"], ""))
            passed += int(ok)
            by_cat.setdefault(it["category"], [0, 0])
            by_cat[it["category"]][0] += int(ok)
            by_cat[it["category"]][1] += 1
        print(
            json.dumps(
                {
                    "version": __version__,
                    "total": len(items),
                    "passed": passed,
                    "accuracy_pct": round(100.0 * passed / max(1, len(items)), 2),
                    "incidencias_entrada": incid,
                    "by_category": {
                        k: {"passed": v[0], "total": v[1], "pct": round(100.0 * v[0] / v[1], 2)}
                        for k, v in by_cat.items()
                    },
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0
    except (ValueError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
