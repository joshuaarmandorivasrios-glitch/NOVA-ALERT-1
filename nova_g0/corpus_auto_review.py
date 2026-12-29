"""Revisión automática conservadora: triaje, nunca aprobación ni entrenamiento."""
from __future__ import annotations
import hashlib, json, re, unicodedata
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any
from nova_g0.privacy import scan_sensitive_text

REPORT_SCHEMA = "nova-original-corpus-auto-review-v1"
DEFAULT_THRESHOLD = 0.92
MAX_PAIRS = 500
REPEATED = re.compile(r"\b([\wáéíóúüñ]{2,})\s+\1\b", re.I)
DIVISION = re.compile(r"\b(\d{1,6})\s+dividido\s+entre\s+(\d{1,6})\s+(?:es|da|son)\s+(\d{1,6})\b", re.I)
PLACEHOLDER = re.compile(r"\[(?:nombre|apellido|correo|email|teléfono|telefono|dirección|direccion|contraseña|password|dato|pendiente|insertar|completar)[^\]]*\]", re.I)
EUPHONY = re.compile(r"\bahorrar\s+y\s+invertir\b", re.I)

def _normalise(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).casefold()
    return " ".join(re.sub(r"[^\wáéíóúüñ]+", " ", text).split())

def _analyse_text(text: str, role: str, index: int) -> list[dict[str, str]]:
    found = []
    def add(code, severity="low", **extra):
        found.append({"code": code, "severity": severity, "role": role,
                      "message_index": str(index), **extra})
    if len(text.strip()) < 12: add("very_short_message")
    if len(text) > 1800: add("long_message_review")
    if REPEATED.search(text): add("repeated_word_candidate")
    if PLACEHOLDER.search(text): add("unresolved_placeholder", "medium")
    if text.count("(") != text.count(")") or text.count("[") != text.count("]"):
        add("unbalanced_delimiters")
    if role == "assistant" and EUPHONY.search(text):
        add("spanish_euphony", suggested_replacement="ahorrar e invertir",
            explanation="Antes del sonido /i/, normalmente se usa «e» en lugar de «y».")
    for category in scan_sensitive_text(text): add(category, "high")
    if role == "assistant":
        for match in DIVISION.finditer(text):
            a, b, stated = map(int, match.groups())
            if b == 0 or a % b != 0 or a // b != stated:
                add("arithmetic_claim_needs_correction", "high")
    return found

def analyse_records(records: list[dict[str, Any]], threshold: float = DEFAULT_THRESHOLD) -> dict[str, Any]:
    if not isinstance(records, list): raise TypeError("records debe ser una lista.")
    if isinstance(threshold, bool) or not isinstance(threshold, (int, float)) or not 0.5 <= threshold <= 1:
        raise ValueError("threshold debe estar entre 0.5 y 1.0.")
    results, answers = [], []
    family_counts, finding_counts = Counter(), Counter()
    for record in records:
        rid = str(record.get("record_id") or "unknown")[:120]
        family = str(record.get("task_family") or "unspecified")
        family_counts[family] += 1
        findings = []
        messages = record.get("messages")
        if not isinstance(messages, list) or not messages:
            findings.append({"code":"invalid_message_list","severity":"high"})
            messages = []
        for index, message in enumerate(messages):
            if not isinstance(message, dict) or message.get("role") not in {"user","assistant"}:
                findings.append({"code":"invalid_message_shape","severity":"high","message_index":str(index)})
                continue
            content = message.get("content")
            if not isinstance(content, str) or not content.strip():
                findings.append({"code":"empty_message","severity":"high","message_index":str(index)})
                continue
            role = message["role"]
            findings.extend(_analyse_text(content, role, index))
            if role == "assistant": answers.append((rid, _normalise(content)))
        origin, method = str(record.get("content_origin") or ""), str(record.get("creation_method") or "")
        if not origin or not method:
            findings.append({"code":"incomplete_provenance","severity":"medium"})
        elif "ai_assisted" in origin:
            findings.append({"code":"ai_assistance_requires_transparent_provenance","severity":"medium"})
        if not record.get("source_references"):
            findings.append({"code":"no_source_references_recorded","severity":"medium"})
        findings += [
            {"code":"semantic_review_requires_human_or_verified_engine","severity":"review"},
            {"code":"rights_review_requires_evidence_and_human_decision","severity":"review"},
        ]
        for item in findings: finding_counts[item["code"]] += 1
        high = any(item["severity"] == "high" for item in findings)
        results.append({
            "record_id":rid,"phase":str(record.get("phase") or "unknown"),
            "task_family":family,"domain":str(record.get("domain") or "unspecified"),
            "status":"needs_attention" if high else "human_review_required",
            "risk_level":"high" if high else ("medium" if findings else "low"),
            "findings":findings,
            "human_gates":{gate:"pending_human_decision" for gate in
                           ("editorial","semantic","similarity","privacy","rights")},
            "training_eligible":False,
        })
    exact, near, seen = [], [], {}
    for rid, answer in answers:
        if not answer: continue
        if answer in seen and seen[answer] != rid:
            exact.append({"record_a":seen[answer],"record_b":rid})
        else: seen[answer] = rid
    for i,(left_id,left) in enumerate(answers):
        if not left: continue
        for right_id,right in answers[i+1:]:
            if left_id == right_id or left == right: continue
            if abs(len(left)-len(right))/max(len(left),len(right),1) > 0.20: continue
            score = SequenceMatcher(None,left,right,autojunk=False).ratio()
            if score >= threshold and len(near) < MAX_PAIRS:
                near.append({"record_a":left_id,"record_b":right_id,"similarity":round(score,4)})
    for code,pairs in (("exact_duplicate_answer_candidate",exact),("near_duplicate_answer_candidate",near)):
        for pair in pairs:
            finding_counts[code] += 1
            for item in results:
                if item["record_id"] in {pair["record_a"],pair["record_b"]}:
                    item["findings"].append({"code":code,"severity":"medium"})
                    if item["risk_level"] != "high": item["risk_level"]="medium"
                    item["status"]="needs_attention"
    counts=Counter(item["status"] for item in results)
    return {
        "schema":REPORT_SCHEMA,"records_analysed":len(results),
        "assistant_responses_analysed":len(answers),
        "status_counts":{k:counts.get(k,0) for k in ("needs_attention","human_review_required")},
        "finding_counts":dict(sorted(finding_counts.items())),
        "family_counts":dict(sorted(family_counts.items())),
        "records":results,"exact_duplicate_candidates":exact,
        "near_duplicate_candidates":near,"near_duplicate_threshold":threshold,
        "near_duplicate_pair_limit":MAX_PAIRS,"human_approval_created":False,
        "training_enabled":False,"training_started":False,
        "limitations":[
            "Es triaje heurístico local; no comprende ni verifica toda la semántica.",
            "La ausencia de alertas no demuestra exactitud, originalidad, privacidad total ni titularidad.",
            "La similitud señala candidatos; no determina plagio o infracción.",
            "Derechos y privacidad requieren evidencia y decisión humana.",
            "El informe no modifica fuentes, decisiones, historial, exportaciones ni checkpoints.",
        ],
    }

def audit_corpus(threshold: float = DEFAULT_THRESHOLD, overrides_path: Path | None = None) -> dict[str, Any]:
    from scripts.review_nova_original_corpus import load_effective_records, DEFAULT_OVERRIDES
    records, hashes, versions = load_effective_records(overrides_path or DEFAULT_OVERRIDES)
    report = analyse_records(records, threshold)
    report["source_pack_sha256"] = hashes
    report["records_with_overrides"] = sum(bool(v) for v in versions.values())
    report["override_versions_total"] = sum(versions.values())
    return report

def write_report(report: dict[str, Any], output: Path) -> Path:
    target = Path(output).expanduser().resolve()
    root = Path(__file__).resolve().parents[1]
    if target == root or root in target.parents: raise ValueError("El informe debe guardarse fuera del repositorio.")
    if target.exists(): raise FileExistsError(f"No se sobrescribirá un informe existente: {target}")
    target.parent.mkdir(parents=True,exist_ok=True)
    temp=target.with_name(target.name+".tmp")
    temp.write_text(json.dumps(report,ensure_ascii=False,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    temp.replace(target)
    return target
