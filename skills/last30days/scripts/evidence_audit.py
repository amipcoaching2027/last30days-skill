"""Offline evidence packets and citation checks; no inference or network calls.

An exact quote is evidence of attribution, not proof that a claim is true.
Semantic support remains a separate, explicitly unperformed judgment.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path
from collections import Counter
from datetime import date
from typing import Any
from urllib.parse import urlsplit

from lib import schema

PACKET_VERSION = "1.0"
AUDIT_VERSION = "1.0"


def _digest(value: Any) -> str:
    encoded = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return "sha256:" + hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def packet_id(packet: dict[str, Any]) -> str:
    """Bind citations to this exact snapshot, including its coverage and window."""
    return _digest({key: value for key, value in packet.items() if key != "packet_id"})


def _date_state(value: str | None, start: str, end: str) -> str:
    try:
        published = date.fromisoformat((value or "")[:10])
        return "in_window" if date.fromisoformat(start) <= published <= date.fromisoformat(end) else "outside_window"
    except (TypeError, ValueError):
        return "unknown"


def _host(url: str) -> str | None:
    try:
        return urlsplit(url).hostname
    except ValueError:
        return None


def build_packet(report: schema.Report, *, max_excerpt_chars: int = 4000) -> dict[str, Any]:
    """Export primary retrieved text without promoting generated summaries to evidence.

    Honor the same local-corpus publication boundary as the stable agent export.
    Explicit field selection keeps config, browser state and internal artifacts out.
    """
    if isinstance(max_excerpt_chars, bool) or not isinstance(max_excerpt_chars, int) or max_excerpt_chars < 1:
        raise ValueError("max_excerpt_chars must be a positive integer")
    if not report.artifacts.get("corpus_in_export"):
        report = schema.without_sources(report, {"corpus"})
    exported = schema.to_agent_export(report)
    evidence = []
    missing = []
    for candidate in report.ranked_candidates:
        item = schema.candidate_primary_item(candidate)
        if item is None:
            missing.append(candidate.candidate_id)
            continue
        text = item.body or item.snippet or ""
        excerpt = text[:max_excerpt_chars]
        evidence.append({
            "evidence_id": f"E{len(evidence) + 1:04d}",
            "candidate_id": candidate.candidate_id,
            "source": item.source,
            "url": item.url,
            "title": item.title,
            "published_at": item.published_at,
            "date_confidence": item.date_confidence,
            "date_state": _date_state(item.published_at, report.range_from, report.range_to),
            "excerpt": excerpt,
            "excerpt_sha256": hashlib.sha256(excerpt.encode("utf-8")).hexdigest(),
            "excerpt_truncated": len(text) > len(excerpt),
            "text_basis": "body" if item.body else "snippet" if item.snippet else "missing",
        })
    packet = {
        "schema_version": PACKET_VERSION,
        "kind": "research-evidence",
        "query": exported["query"],
        "generated_at": exported["generated_at"],
        "window": {"from": report.range_from, "to": report.range_to},
        "source_status": exported["source_status"],
        "results": exported["results"],
        "freshness_verdicts": exported["freshness_verdicts"],
        "evidence": evidence,
        "coverage": {
            "candidate_count": len(exported["results"]),
            "evidence_count": len(evidence),
            "missing_primary_evidence": missing,
            "empty_excerpts": sum(not row["excerpt"].strip() for row in evidence),
            "distinct_hosts": len({host for row in evidence if (host := _host(row["url"]))}),
            "by_source": dict(sorted(Counter(row["source"] for row in evidence).items())),
            "by_date_state": dict(sorted(Counter(row["date_state"] for row in evidence).items())),
        },
        "usage": exported["usage"],
        "semantic_verification": "not_run",
    }
    packet["packet_id"] = packet_id(packet)
    return packet


def _evidence_index(packet: dict[str, Any]) -> dict[str, dict[str, Any]]:
    if not isinstance(packet, dict) or packet.get("kind") != "research-evidence" or packet.get("schema_version") != PACKET_VERSION:
        raise ValueError("Expected a research-evidence packet with schema_version 1.0")
    if packet.get("packet_id") != packet_id(packet):
        raise ValueError("Evidence packet fingerprint does not match its contents")
    rows = packet.get("evidence")
    if not isinstance(rows, list):
        raise ValueError("Evidence must be a list")
    index = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Each evidence entry must be an object")
        key, excerpt = row.get("evidence_id"), row.get("excerpt")
        if not isinstance(key, str) or not key.strip() or key in index or not isinstance(excerpt, str):
            raise ValueError("Evidence IDs must be unique nonempty strings with text excerpts")
        if row.get("excerpt_sha256") != hashlib.sha256(excerpt.encode("utf-8")).hexdigest():
            raise ValueError("Evidence excerpt fingerprint does not match")
        index[key] = row
    return index


def audit_claims(packet: dict[str, Any], draft: dict[str, Any]) -> dict[str, Any]:
    """Check snapshot binding, citation IDs and exact quotes using code only.

    Do not accept a model-supplied 'verified' flag as proof of semantic support.
    A valid result means all supplied claims have structurally valid citations;
    it says nothing about omitted claims in a separately written brief.
    """
    index = _evidence_index(packet)
    if not isinstance(draft, dict) or draft.get("packet_id") != packet["packet_id"]:
        raise ValueError("Draft packet_id must match the evidence snapshot")
    claims = draft.get("claims")
    if not isinstance(claims, list) or not claims:
        raise ValueError("Draft must contain a nonempty claims list")
    seen = set()
    checked = []
    total_citations = valid_citations = 0
    for claim in claims:
        if not isinstance(claim, dict):
            raise ValueError("Each claim must be an object")
        key, text = claim.get("claim_id"), claim.get("text")
        if not isinstance(key, str) or not key.strip() or key in seen:
            raise ValueError("Claim IDs must be unique nonempty strings")
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Each claim needs nonempty text")
        seen.add(key)
        citations = claim.get("citations")
        if not isinstance(citations, list):
            raise ValueError("Claim citations must be a list")
        issues = [] if citations else ["missing_citation"]
        rows = []
        for citation in citations:
            total_citations += 1
            if not isinstance(citation, dict):
                raise ValueError("Each citation must be an object")
            evidence_id = citation.get("evidence_id")
            if not isinstance(evidence_id, str):
                raise ValueError("Citation evidence_id must be a string")
            evidence = index.get(evidence_id)
            quote = citation.get("quote")
            if evidence is None:
                status = "unknown_evidence"
            elif not isinstance(quote, str) or not quote.strip():
                status = "missing_quote"
            elif quote not in evidence["excerpt"]:
                status = "quote_not_found"
            else:
                status = "exact_match"
                valid_citations += 1
            if status != "exact_match":
                issues.append(status)
            rows.append({"evidence_id": evidence_id, "status": status})
        checked.append({
            "claim_id": key,
            "text": text,
            "structural_status": "valid" if not issues else "invalid",
            "issues": issues,
            "citations": rows,
            "semantic_support": "not_run",
        })
    valid_claims = sum(row["structural_status"] == "valid" for row in checked)
    return {
        "schema_version": AUDIT_VERSION,
        "kind": "research-citation-audit",
        "packet_id": packet["packet_id"],
        "structural_status": "valid" if valid_claims == len(claims) else "invalid",
        "semantic_support": "not_run",
        "scope": "supplied_claims_only",
        "claims": checked,
        "scorecard": {
            "claim_count": len(claims),
            "claims_with_citations": sum(bool(claim["citations"]) for claim in claims),
            "structurally_valid_claims": valid_claims,
            "citation_count": total_citations,
            "exact_quote_matches": valid_citations,
            "exact_quote_match_rate": valid_citations / total_citations if total_citations else None,
            "api_calls": 0,
            "api_cost_usd": 0,
            "externally_transmitted_bytes": 0,
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--claims", required=True, type=Path)
    args = parser.parse_args(argv)
    started = time.perf_counter()
    try:
        packet = json.loads(args.evidence.read_text(encoding="utf-8"))
        claims = json.loads(args.claims.read_text(encoding="utf-8"))
        result = audit_claims(packet, claims)
    except (OSError, UnicodeError, ValueError, TypeError) as exc:
        # Do not echo documents, arbitrary source text or secret-bearing paths.
        detail = str(exc) if isinstance(exc, ValueError) and not isinstance(exc, json.JSONDecodeError) else "Could not read valid evidence and claims JSON"
        sys.stderr.write(f"Citation audit input error: {detail}\n")
        return 2
    result["scorecard"]["elapsed_ms"] = round((time.perf_counter() - started) * 1000, 3)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["structural_status"] == "valid" else 1


if __name__ == "__main__":
    raise SystemExit(main())
