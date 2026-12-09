"""Bounded research orchestration with separate attribution and model judgments.

Callbacks supply retrieval and inference. This module owns budgets, question
coverage, public-source filtering and the evidence snapshot; it grants no model
output authority to execute actions or certify truth.
"""
from __future__ import annotations

from collections import Counter
from array import array
from bisect import bisect_left
from io import StringIO
from dataclasses import dataclass
import hashlib
import ipaddress
import json
import math
import re
import time
import unicodedata
from typing import Any, Callable, Literal
from urllib.parse import urlsplit, urlunsplit

import evidence_audit

_TOKENS = re.compile(r"[^\W_]+", re.UNICODE)
_HIDDEN_TAGS = frozenset(("head", "script", "style", "nav", "header", "footer"))
_STOP = frozenset("""a an and are as at be been being by can could did do does
    for from had has have how i if in into is it its may might of on or our should
    so than that the their them then there these they this those to us use using
    was we were what when where which while who why will with would you your
    investigate explain describe provide authoritative sources source evidence
    developer planning please""".split())


def _mask_html(text: str) -> str:
    """Mask a scoring copy in one forward pass, including malformed HTML."""
    output, cursor, depth = StringIO(), 0, 0
    hidden = {name: 0 for name in _HIDDEN_TAGS}
    while cursor < len(text):
        start = text.find("<", cursor)
        if start < 0:
            output.write(" " * (len(text)-cursor) if depth else text[cursor:])
            break
        output.write(" " * (start-cursor) if depth else text[cursor:start])
        if text.startswith("<!--", start):
            finish = text.find("-->", start+4)
            end = len(text) if finish < 0 else finish+3
        else:
            finish = text.find(">", start+1)
            if finish < 0:
                output.write(" " * (len(text)-start) if depth else text[start:])
                break
            end = finish+1
            name_start = start+1
            closing = name_start < finish and text[name_start] == "/"
            name_start += int(closing)
            name_end = name_start
            while name_end < finish and text[name_end].isascii() and text[name_end].isalpha():
                name_end += 1
            name = text[name_start:name_end].lower() if name_end-name_start <= 16 else ""
            if name in hidden:
                if closing and hidden[name]:
                    hidden[name] -= 1
                    depth -= 1
                elif not closing and text[finish-1:finish] != "/":
                    hidden[name] += 1
                    depth += 1
        output.write(" " * (end-start))
        cursor = end
    return output.getvalue()


def _window(text: str, anchor: int, size: int) -> tuple[int, int]:
    start = max(0, min(anchor - size // 3, len(text) - size))
    # Retain nearby paragraph/heading context without expanding the allowance.
    boundary = text.rfind("\n\n", max(0, start - min(200, size // 4)), start)
    if boundary >= 0:
        start = boundary + 2
    return start, min(len(text), start + size)


def select_context_windows(text: str, query: str, max_chars: int = 4000,
                           max_windows: int = 2) -> list[tuple[int, int]]:
    """Return sorted disjoint source intervals, with a shared character cap.

    Lexical overlap proposes contiguous windows. Greedy novelty favors different
    requested terms, with repeated terms discounted. This is context selection,
    not a semantic support or completeness judgment. No text is joined or edited.
    """
    if not isinstance(text, str) or not isinstance(query, str):
        raise TypeError("Source text and query must be strings")
    if type(max_chars) is not int or not 0 <= max_chars <= 4000:
        raise ValueError("Context character limit must be between zero and 4000")
    if type(max_windows) is not int or not 0 <= max_windows <= 2:
        raise ValueError("Context window limit must be between zero and two")
    if not text or not max_chars or not max_windows:
        return []
    if len(text) <= max_chars:
        return [(0, len(text))]
    terms = {match.group().casefold() for match in _TOKENS.finditer(query)
             if len(match.group()) > 1} - _STOP
    if not terms:
        return [(0, max_chars)]
    masked = _mask_html(text)
    term_ids = {term: index for index, term in enumerate(sorted(terms))}
    frequencies = [0] * len(term_ids)
    # Compact offsets avoid one Python tuple/string allocation per dense match.
    positions, finishes, labels = array("I"), array("I"), array("I")
    size = max(1, max_chars // max_windows)
    step = max(1, size // 4)
    anchors = {}
    for match in _TOKENS.finditer(masked):
        label = term_ids.get(match.group().casefold())
        if label is not None:
            positions.append(match.start())
            finishes.append(match.end())
            labels.append(label)
            frequencies[label] += 1
            anchors.setdefault(match.start() // step, match.start())
    if not positions:
        return [(0, max_chars)]
    weights = [1 / (1 + math.log1p(count)) for count in frequencies]
    candidates = {}
    for position in anchors.values():
        interval = _window(text, position, size)
        if interval not in candidates:
            start, end = interval
            margins = {}
            for index in range(bisect_left(positions, start), bisect_left(positions, end)):
                if finishes[index] <= end:
                    term = labels[index]
                    margin = min(positions[index]-start, end-finishes[index]) / max(1, size//2)
                    margins[term] = max(margins.get(term, 0), margin)
            if margins:
                # Prefer matches with surrounding context over a term clipped
                # against an interval edge; a heading alone is rarely enough.
                context = sum(weights[term] * margin for term, margin in margins.items())
                candidates[interval] = (set(margins), position, context)
    if not candidates:
        return [(0, max_chars)]
    selected, covered_terms = [], set()
    for _number in range(max_windows):
        available = [(interval, terms_and_anchor) for interval, terms_and_anchor in candidates.items()
                     if all(interval[1] <= previous[0] or interval[0] >= previous[1]
                            for previous, _anchor in selected)]
        if not available:
            break

        def priority(item):
            interval, (covered, _anchor, context) = item
            novelty = sum(weights[term] for term in sorted(covered - covered_terms))
            relevance = sum(weights[term] for term in sorted(covered))
            return novelty + .15 * relevance, context, relevance, -interval[0]

        interval, (covered, anchor, _context) = max(available, key=priority)
        selected.append((interval, anchor))
        covered_terms.update(covered)
    if len(selected) == 1 and max_windows > 1:
        return [_window(text, selected[0][1], max_chars)]
    return sorted(interval for interval, _anchor in selected)


Verdict = Literal["supported", "contradicted", "insufficient_evidence"]
_VERDICTS = frozenset(("supported", "contradicted", "insufficient_evidence"))
_FACTS_PER_GROUP = 6
_COVERAGE_STATUSES = frozenset(("complete", "incomplete", "insufficient_evidence"))


@dataclass(frozen=True)
class ResearchLimits:
    max_rounds: int = 3
    max_searches: int = 6
    max_model_calls: int = 24
    max_documents: int = 8
    max_evidence: int = 40
    max_claims: int = 12
    max_questions: int = 4
    max_seconds: float = 180.0
    max_context_chars: int = 24000

    def __post_init__(self):
        for name in ("max_rounds", "max_searches", "max_model_calls", "max_documents",
                     "max_evidence", "max_claims", "max_questions", "max_context_chars"):
            value = getattr(self, name)
            minimum = 0 if name in ("max_searches", "max_model_calls", "max_documents") else 1
            if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
                raise ValueError(f"{name} must be an integer >= {minimum}")
        if (isinstance(self.max_seconds, bool) or not isinstance(self.max_seconds, (int, float))
                or not math.isfinite(self.max_seconds) or self.max_seconds < 0):
            raise ValueError("max_seconds must be a finite nonnegative number")


def _text(value: Any, maximum: int = 1000) -> str:
    return value.strip()[:maximum] if isinstance(value, str) else ""


def _query_key(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def _public_url(value: Any) -> str | None:
    if not isinstance(value, str) or len(value) > 4096 or any(ord(c) < 32 for c in value):
        return None
    try:
        parts = urlsplit(value)
        host = (parts.hostname or "").lower().rstrip(".")
        if parts.scheme not in ("http", "https") or not host or parts.username or parts.password:
            return None
        if parts.port is not None and not 1 <= parts.port <= 65535:
            return None
        if host == "localhost" or host.endswith((".localhost", ".local", ".internal", ".home", ".lan")):
            return None
        try:
            if not ipaddress.ip_address(host).is_global:
                return None
        except ValueError:
            # Reject abbreviated/numeric IP forms and single-label local names.
            if "." not in host or re.fullmatch(r"[0-9.]+", host) or host.startswith("0x"):
                return None
        return urlunsplit((parts.scheme, parts.netloc, parts.path, parts.query, ""))
    except (ValueError, UnicodeError):
        return None


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _expand_citation_payload(payload: dict, field: str) -> dict:
    """Restore the exact inline state; reject ambiguous or dangling references."""
    expanded = json.loads(_json(payload))
    claims = expanded.get(field, [])
    if not isinstance(claims, list) or any(not isinstance(claim, dict) for claim in claims):
        raise ValueError("Citation payload claims must be objects")
    if "citation_table" not in expanded:
        if any("citation_refs" in claim for claim in claims):
            raise ValueError("Citation references require a table")
        return expanded
    table = expanded.pop("citation_table")
    if not isinstance(table, list) or not table:
        raise ValueError("Citation table must be nonempty")
    citations, pairs = {}, set()
    for number, row in enumerate(table, 1):
        if (not isinstance(row, dict) or set(row) != {"citation_id", "evidence_id", "quote"}
                or row["citation_id"] != f"R{number:04d}"
                or not isinstance(row["evidence_id"], str) or not row["evidence_id"]
                or not isinstance(row["quote"], str) or not row["quote"]):
            raise ValueError("Invalid citation table entry")
        pair = (row["evidence_id"], row["quote"])
        if pair in pairs:
            raise ValueError("Citation table aliases are not allowed")
        pairs.add(pair)
        citations[row["citation_id"]] = {"evidence_id": row["evidence_id"], "quote": row["quote"]}
    used = set()
    for claim in claims:
        if "citations" in claim or not isinstance(claim.get("citation_refs"), list):
            raise ValueError("Compacted claims require only citation references")
        refs = claim.pop("citation_refs")
        if any(not isinstance(ref, str) or ref not in citations for ref in refs):
            raise ValueError("Unknown citation reference")
        used.update(refs)
        claim["citations"] = [dict(citations[ref]) for ref in refs]
    if used != set(citations):
        raise ValueError("Unused citation table entries are not allowed")
    return expanded


def _intern_citation_payload(payload: dict, field: str) -> dict:
    """Intern literal source/quote pairs only when both encodings become smaller."""
    inline = _expand_citation_payload(payload, field)
    compact = json.loads(_json(inline))
    claims = compact.get(field, [])
    table, pair_ids = [], {}
    for claim in claims:
        supplied = claim.pop("citations", None)
        if not isinstance(supplied, list):
            raise ValueError("Inline citations must be a list")
        refs = []
        for citation in supplied:
            if (not isinstance(citation, dict) or set(citation) != {"evidence_id", "quote"}
                    or not isinstance(citation["evidence_id"], str) or not citation["evidence_id"]
                    or not isinstance(citation["quote"], str) or not citation["quote"]):
                raise ValueError("Invalid inline citation")
            pair = (citation["evidence_id"], citation["quote"])
            if pair not in pair_ids:
                ref = f"R{len(table) + 1:04d}"
                pair_ids[pair] = ref
                table.append({"citation_id": ref, **citation})
            refs.append(pair_ids[pair])
        claim["citation_refs"] = refs
    if not table:
        return inline
    compact["citation_table"] = table
    original, encoded = _json(inline), _json(compact)
    return compact if (len(encoded) < len(original)
                       and len(encoded.encode("utf-8")) < len(original.encode("utf-8"))) else inline


class ResearchController:
    def __init__(self, search: Callable, model: Callable, reader: Callable | None = None,
                 *, limits: ResearchLimits | None = None, clock: Callable = time.monotonic,
                 judgment_mode: str = "individual", planning_mode: str = "model",
                 coverage_mode: str = "off", search_many: Callable | None = None):
        if not callable(search) or not callable(model) or (reader is not None and not callable(reader)):
            raise TypeError("search, model and optional reader must be callable")
        if judgment_mode not in ("batch", "individual"):
            raise ValueError("judgment_mode must be batch or individual")
        if planning_mode not in ("model", "direct"):
            raise ValueError("planning_mode must be model or direct")
        if coverage_mode not in ("off", "facets"):
            raise ValueError("coverage_mode must be off or facets")
        if coverage_mode == "facets" and judgment_mode != "batch":
            raise ValueError("coverage_mode facets requires judgment_mode batch")
        if search_many is not None and not callable(search_many):
            raise TypeError("optional search_many must be callable")
        self.search, self.model, self.reader = search, model, reader
        self.search_many = search_many
        self.limits, self.clock = limits or ResearchLimits(), clock
        self.judgment_mode = judgment_mode
        self.planning_mode = planning_mode
        self.coverage_mode = coverage_mode

    def _remaining(self) -> float:
        return max(0.0, self._deadline - self.clock())

    def _budget(self, kind: str, count: int, maximum: int) -> bool:
        if self._remaining() <= 0:
            self._blocked = "max_seconds"
            return False
        if count >= maximum:
            self._blocked = kind
            return False
        return True

    def _fit_payload(self, stage: str, payload: dict) -> dict | None:
        """Bound requests without dropping current or prior supported citations."""
        payload = json.loads(_json(payload))
        field = "claims" if stage == "judge_batch" else "previous_claims" if stage == "extract" else None
        try:
            if field is not None and self.judgment_mode == "batch":
                payload = _intern_citation_payload(payload, field)
            inline = _expand_citation_payload(payload, field) if field is not None else payload
        except ValueError:
            return None
        limit = self.limits.max_context_chars
        if len(_json(payload)) <= limit:
            return payload
        evidence = payload.get("evidence", [])
        quotes: dict[str, list[str]] = {}
        judging = stage in ("judge", "judge_batch")
        if stage == "judge":
            claims = [payload["claim"]]
        elif stage == "judge_batch":
            claims = inline["claims"]
        else:
            claims = inline.get("previous_claims", [])
        for claim in claims:
            for citation in claim["citations"]:
                quotes.setdefault(citation["evidence_id"], []).append(citation["quote"])
        while len(_json(payload)) > limit:
            candidates = sorted(evidence, key=lambda row: len(row["excerpt"]), reverse=True)
            shortened = False
            for row in candidates:
                text = row["excerpt"]
                target = max(80, len(text) // 2)
                if target >= len(text):
                    continue
                spans = [q for q in quotes.get(row["evidence_id"], []) if q in text]
                if spans:
                    start = min(text.index(q) for q in spans)
                    end = max(text.index(q) + len(q) for q in spans)
                    if end - start > target:
                        continue
                    left = max(0, min(start - (target - (end - start)) // 2, len(text) - target))
                    row["excerpt"] = text[left:left + target]
                else:
                    if self.coverage_mode == "facets":
                        # One literal interval: never manufacture adjacency across
                        # omitted text while fitting uncited competing context.
                        windows = select_context_windows(text, self._topic, max_chars=target, max_windows=1)
                        left, right = windows[0]
                        row["excerpt"] = text[left:right]
                    else:
                        row["excerpt"] = text[:target]
                row["excerpt_truncated"] = True
                shortened = True
                break
            if shortened:
                continue
            if judging or quotes:
                # Competing evidence may be omitted only after shortening it;
                # current and prior supported citation spans stay mandatory.
                removable = next((i for i in range(len(evidence))
                                  if evidence[i]["evidence_id"] not in quotes), None)
                if removable is not None:
                    evidence.pop(removable)
                    continue
            if evidence and not judging and not quotes:
                evidence.pop(0)
                continue
            # Essential question/claim fields never silently disappear to fit.
            return None
        return payload

    def _model(self, stage: str, payload: dict, events: list) -> dict | None:
        if not self._budget("max_model_calls", self._metrics["model_calls"], self.limits.max_model_calls):
            return None
        bounded = self._fit_payload(stage, payload)
        if bounded is None:
            self._blocked = "max_context_chars"
            events.append({"stage": stage, "status": "context_limit"})
            return None
        if self._remaining() <= 0:
            self._blocked = "max_seconds"
            return None
        if stage == "extract":
            self._extraction_context = {row["evidence_id"]: row["excerpt"] for row in bounded.get("evidence", [])}
        serialized = _json(bounded)
        reference_field = "claims" if stage == "judge_batch" else "previous_claims" if stage == "extract" else None
        inline_bytes = len(_json(_expand_citation_payload(bounded, reference_field)
                          if reference_field is not None else bounded).encode("utf-8"))
        saved_bytes = inline_bytes - len(serialized.encode("utf-8"))
        event = {"stage": stage, "input_sha256": hashlib.sha256(serialized.encode("utf-8")).hexdigest(),
                 "input_chars": len(serialized),
                 "input_inline_equivalent_utf8_bytes": inline_bytes,
                 "citation_interning_saved_bytes": saved_bytes,
                 "citation_table_rows": len(bounded.get("citation_table", [])),
                 "claim_ids": [claim["claim_id"] for claim in bounded.get("claims", [])]
                              if stage == "judge_batch" else [bounded["claim"]["claim_id"]] if stage == "judge" else [],
                 "evidence_context_omitted": max(0, len(payload.get("evidence", [])) - len(bounded.get("evidence", []))),
                 "evidence_context": [{"evidence_id": row["evidence_id"],
                    "excerpt_sha256": hashlib.sha256(row["excerpt"].encode("utf-8")).hexdigest(),
                    "excerpt_chars": len(row["excerpt"]), "excerpt_truncated": row["excerpt_truncated"]}
                    for row in bounded.get("evidence", [])]}
        self._metrics["model_calls"] += 1
        self._metrics["model_input_payload_bytes"] += len(serialized.encode("utf-8"))
        self._metrics["model_citation_interning_saved_bytes"] += saved_bytes
        started = self.clock()
        try:
            response = self.model(stage, bounded, timeout_s=self._remaining())
            event["elapsed_ms"] = round(max(0, self.clock() - started) * 1000, 3)
            if self._remaining() <= 0:
                self._blocked = "max_seconds"
                events.append({**event, "status": "deadline_exceeded"})
                return None
            if not isinstance(response, dict):
                raise ValueError("Model response must be an object")
            events.append({**event, "status": "ok"})
            return response
        except Exception as exc:
            self._metrics["model_failures"] += 1
            event["elapsed_ms"] = round(max(0, self.clock() - started) * 1000, 3)
            events.append({**event, "status": "error", "error_type": type(exc).__name__})
            return None

    def _packet(self) -> dict:
        rows = self._evidence
        packet = {
            "schema_version": "1.0", "kind": "research-evidence", "query": self._topic,
            "generated_at": None, "window": {"from": None, "to": None},
            "source_status": {}, "results": [], "freshness_verdicts": [],
            "evidence": rows,
            "coverage": {"evidence_count": len(rows),
                         "distinct_hosts": len({urlsplit(row["url"]).hostname for row in rows}),
                         "by_source": dict(Counter(row["source"] for row in rows)),
                         "by_date_state": dict(Counter(row["date_state"] for row in rows))},
            "usage": {"retrieval_calls": self._retrieval_usage,
                      "scope": "Sanitized engine-reported reasoning usage per retrieval; not total API charges."},
            "semantic_verification": "separate_model_assessments",
        }
        packet["packet_id"] = evidence_audit.packet_id(packet)
        return packet

    def _add_evidence(self, source: dict, origin: dict, *, text: str | None = None,
                      text_span: tuple[int, int] | None = None) -> dict | None:
        url = _public_url(source.get("url"))
        platform = _text(source.get("source"), 64)
        if not url or platform.lower() in ("corpus", "file", "local", "private"):
            return None
        raw = source.get("excerpt") if text is None else text
        if not isinstance(raw, str) or not raw.strip():
            return None
        maximum = min(4000, self.limits.max_context_chars)
        if text_span is None:
            excerpt = raw[:maximum]
        else:
            start, end = text_span
            if (text is None or type(start) is not int or type(end) is not int
                    or not 0 <= start < end <= len(raw) or end - start > maximum):
                raise ValueError("Page context must be a bounded literal source interval")
            excerpt = raw[start:end]
        digest = hashlib.sha256(excerpt.encode("utf-8")).hexdigest()
        # Hash the complete supplied version, so equal prefixes do not collapse
        # differing versions when the retained excerpt is truncated.
        content_hash = hashlib.sha256(raw.encode("utf-8")).hexdigest()
        key = (url, content_hash) if text_span is None else (url, content_hash, *text_span)
        if key in self._seen_evidence:
            row = self._seen_evidence[key]
            if origin not in row["provenance"]:
                row["provenance"].append(origin)
            return row
        if len(self._evidence) >= self.limits.max_evidence:
            self._metrics["evidence_omitted"] += 1
            return None
        row = {
            "evidence_id": f"E{len(self._evidence) + 1:04d}", "source": platform or "web",
            "url": url, "title": _text(source.get("title"), 500),
            "published_at": _text(source.get("published_at"), 40) or None,
            "date_confidence": _text(source.get("date_confidence"), 30) or "unknown",
            "date_state": source.get("date_state") if source.get("date_state") in ("in_window", "outside_window", "unknown") else "unknown",
            "excerpt": excerpt, "excerpt_sha256": digest, "content_sha256": content_hash,
            "excerpt_truncated": len(raw) > len(excerpt) or source.get("excerpt_truncated") is True,
            "text_basis": "page" if text is not None else _text(source.get("text_basis"), 30) or "retrieved",
            "provenance": [origin],
        }
        self._seen_evidence[key] = row
        self._evidence.append(row)
        return row

    def _collect(self, packet: Any, event: dict, reads: list) -> None:
        index = evidence_audit._evidence_index(packet)
        event["packet_id"] = packet["packet_id"]
        event["generated_at"] = _text(packet.get("generated_at"), 40) or None
        supplied_usage = packet.get("usage")
        usage = None
        if isinstance(supplied_usage, dict):
            usage = {key: value for key, value in supplied_usage.items()
                     if key in {"calls", "promptTokens", "completionTokens", "totalTokens",
                                "prompt_tokens", "completion_tokens", "token_cost", "cost_unknown"}
                     and type(value) in (int, float) and 0 <= value <= 10**15 and math.isfinite(value)}
        event["usage"] = usage
        self._retrieval_usage.append({"packet_id": packet["packet_id"], "usage": usage})
        window = packet.get("window")
        event["window"] = {key: _text(window.get(key), 40) or None for key in ("from", "to")} if isinstance(window, dict) else {"from": None, "to": None}
        statuses = packet.get("source_status", {})
        if isinstance(statuses, dict):
            failures = []
            for source, status in list(statuses.items())[:100]:
                state = status.get("state") if isinstance(status, dict) else status
                if isinstance(source, str) and re.fullmatch(r"[a-z][a-z0-9_]{0,40}", source) and state not in ("ok", "available", "disabled", "skipped", None):
                    failures.append({"source": source, "status": state if state in ("partial", "error", "failed", "unavailable", "rate-limited", "timeout", "empty") else "source_failure"})
            event["source_failures"] = failures
            self._metrics["source_failures"] += len(failures)
        for original_id, source in index.items():
            origin = {"packet_id": packet["packet_id"], "evidence_id": original_id,
                      "excerpt_sha256": source["excerpt_sha256"], "window": event["window"],
                      "generated_at": event["generated_at"]}
            row = self._add_evidence(source, origin)
            if row is None or self.reader is None or row["url"] in self._read_urls:
                continue
            if not self._budget("max_documents", self._metrics["document_reads"], self.limits.max_documents):
                # Page reading is optional: its exhaustion does not block synthesis.
                if self._blocked == "max_documents":
                    self._blocked = None
                continue
            self._read_urls.add(row["url"])
            self._metrics["document_reads"] += 1
            read_event = {"evidence_id": row["evidence_id"], "url": row["url"]}
            reads.append(read_event)
            try:
                document = self.reader(self._evidence_view([row])[0], timeout_s=self._remaining())
                page_origin = dict(origin)
                if isinstance(document, dict):
                    cached = document.get("cached_snapshot")
                    cached = cached if type(cached) is bool else None
                    page_origin["cached_snapshot"] = cached
                    read_event["cached_snapshot"] = cached
                    document = document.get("text")
                else:
                    page_origin["cached_snapshot"] = None
                    read_event["cached_snapshot"] = None
                if not isinstance(document, str) or not document.strip():
                    raise ValueError("Reader did not return source text")
                if self.coverage_mode == "facets":
                    maximum = min(4000, self.limits.max_context_chars)
                    windows = select_context_windows(document, self._topic, max_chars=maximum, max_windows=2)
                    if (not windows or len(windows) > 2
                            or sum(end - start for start, end in windows) > maximum
                            or any(windows[i - 1][1] > windows[i][0] for i in range(1, len(windows)))):
                        raise ValueError("Page context windows exceed the existing excerpt budget")
                    page_hash = hashlib.sha256(document.encode("utf-8")).hexdigest()
                    added = []
                    for start, end in windows:
                        window_origin = {**page_origin, "context_selection": "query_windows_v1",
                                         "page_text_sha256": page_hash, "page_text_chars": len(document),
                                         "page_text_start": start, "page_text_end": end}
                        page = self._add_evidence(source, window_origin, text=document, text_span=(start, end))
                        if page is not None:
                            added.append(page["evidence_id"])
                    read_event["status"] = "ok" if added else "evidence_limit"
                    read_event["page_evidence_ids"] = added
                    if added:
                        read_event["page_evidence_id"] = added[0]
                else:
                    page = self._add_evidence(source, page_origin, text=document)
                    read_event["status"] = "ok" if page is not None else "evidence_limit"
                    if page is not None:
                        read_event["page_evidence_id"] = page["evidence_id"]
            except Exception as exc:
                self._metrics["document_failures"] += 1
                read_event.update(status="error", error_type=type(exc).__name__)

    def _evidence_view(self, rows: list[dict] | None = None) -> list[dict]:
        fields = ("evidence_id", "url", "title", "published_at", "date_confidence", "date_state", "excerpt", "excerpt_truncated", "text_basis")
        return [{**{key: row[key] for key in fields},
                 "cached_snapshot": next((origin["cached_snapshot"] for origin in reversed(row["provenance"])
                                          if "cached_snapshot" in origin), None)}
                for row in (self._evidence if rows is None else rows)]

    def _claims(self, response: dict | None, events: list) -> list[dict]:
        self._invalid_claim_questions = set()
        raw = response.get("claims") if isinstance(response, dict) else None
        if not isinstance(raw, list):
            self._invalid_claim_questions.update(q["question_id"] for q in self._questions)
            events.append({"stage": "extract", "status": "invalid_claims"})
            return []
        claims = []
        known = {q["question_id"] for q in self._questions}
        if len(raw) > self.limits.max_claims:
            self._invalid_claim_questions.update(known)
        expanded = []
        for item in raw[:self.limits.max_claims]:
            if self.judgment_mode != "batch" or not isinstance(item, dict) or "facts" not in item:
                expanded.append({key: value for key, value in item.items() if key != "extraction_group_id"}
                                if isinstance(item, dict) else item)
                continue
            facts = self._fact_group(item)
            if facts is None:
                self._metrics["rejected_claims"] += 1
                qid = item.get("question_id")
                self._invalid_claim_questions.update({qid} if isinstance(qid, str) and qid in known else known)
                events.append({"stage": "extract", "status": "invalid_fact_group"})
                continue
            self._group_sequence += 1
            group_id = f"G{self._group_sequence:04d}"
            expanded.extend({"question_id": item["question_id"], **fact, "extraction_group_id": group_id}
                            for fact in facts)
        for item in expanded:
            if not isinstance(item, dict) or not isinstance(item.get("question_id"), str) or item["question_id"] not in known:
                self._metrics["rejected_claims"] += 1
                self._invalid_claim_questions.update(known)
                continue
            text = _text(item.get("text"), 2000)
            if not text or len(item["text"].strip()) > 2000:
                self._metrics["rejected_claims"] += 1
                self._invalid_claim_questions.add(item["question_id"])
                continue
            citations = []
            supplied = item.get("citations")
            malformed = not isinstance(supplied, list) or len(supplied) > 8
            if isinstance(supplied, list):
                for citation in supplied[:8]:
                    if (not isinstance(citation, dict)
                            or not isinstance(citation.get("evidence_id"), str)
                            or not isinstance(citation.get("quote"), str)
                            or len(citation["evidence_id"]) > 100
                            or len(citation["quote"]) > min(4000, self.limits.max_context_chars)):
                        malformed = True
                        continue
                    citations.append({"evidence_id": _text(citation.get("evidence_id"), 100),
                                      "quote": _text(citation.get("quote"), min(4000, self.limits.max_context_chars))})
            if malformed:
                self._invalid_claim_questions.add(item["question_id"])
            self._claim_sequence += 1
            claims.append({"claim_id": f"C{self._claim_sequence:04d}", "question_id": item["question_id"],
                           "text": text, "citations": citations, "_malformed": malformed,
                           **({"extraction_group_id": item["extraction_group_id"]}
                              if "extraction_group_id" in item else {})})
        if not claims:
            return []
        packet = self._packet()
        audit = evidence_audit.audit_claims(packet, {"packet_id": packet["packet_id"], "claims": claims})
        index = evidence_audit._evidence_index(packet)
        for claim, checked in zip(claims, audit["claims"]):
            claim.update(structural_status=checked["structural_status"], issues=checked["issues"],
                         verdict="insufficient_evidence", reason="Citation attribution failed.")
            if claim.pop("_malformed"):
                claim["structural_status"] = "invalid"
                claim["issues"].append("malformed_citations")
            if any(citation["quote"] not in self._extraction_context.get(citation["evidence_id"], "") for citation in claim["citations"]):
                claim["structural_status"] = "invalid"
                claim["issues"].append("quote_not_in_model_context")
            if claim["structural_status"] != "valid":
                continue
            claim["reason"] = "Contextual judgment unavailable or invalid."
        valid_claims = [claim for claim in claims if claim["structural_status"] == "valid"]
        if self.judgment_mode == "batch":
            self._judge_batch(valid_claims, index, events)
            return claims
        for claim in valid_claims:
            cited_ids = {citation["evidence_id"] for citation in claim["citations"]}
            # The extractor must not control which conflicting sources the
            # judge sees. Cited rows go first; all other retrieved evidence is
            # offered within the same explicit context limit.
            judgment_rows = sorted(index.values(), key=lambda row: row["evidence_id"] not in cited_ids)
            judgment = self._model("judge", {"topic": self._topic,
                "question": next({key: question[key] for key in ("question_id", "question", "query")}
                                 for question in self._questions if question["question_id"] == claim["question_id"]),
                "claim": {key: claim[key] for key in ("claim_id", "question_id", "text", "citations")},
                "evidence": self._evidence_view(judgment_rows)}, events)
            if (judgment is not None and isinstance(judgment.get("verdict"), str)
                    and judgment["verdict"] in _VERDICTS and _text(judgment.get("reason"))):
                claim["verdict"] = judgment["verdict"]
                claim["reason"] = _text(judgment["reason"])
            else:
                claim["reason"] = "Contextual judgment unavailable or invalid."
        return claims

    def _fact_group(self, item: dict) -> list[dict] | None:
        """Validate a bounded extraction group before flattening any member.

        The group is a packing unit, never a shared semantic verdict. Its text
        and distinct citations retain the legacy per-claim content envelope;
        each member subsequently receives its own attribution and judgment.
        """
        if set(item) != {"question_id", "facts"} or not isinstance(item["question_id"], str):
            return None
        facts = item["facts"]
        if not isinstance(facts, list) or not 1 <= len(facts) <= _FACTS_PER_GROUP:
            return None
        text_chars = 0
        citation_pairs = set()
        for fact in facts:
            if (not isinstance(fact, dict) or set(fact) != {"text", "citations"}
                    or not isinstance(fact["text"], str) or not fact["text"].strip()
                    or not isinstance(fact["citations"], list) or not 1 <= len(fact["citations"]) <= 8):
                return None
            text_chars += len(fact["text"])
            if text_chars > 2000:
                return None
            for citation in fact["citations"]:
                if (not isinstance(citation, dict) or set(citation) != {"evidence_id", "quote"}
                        or not isinstance(citation["evidence_id"], str) or not citation["evidence_id"].strip()
                        or len(citation["evidence_id"]) > 100
                        or not isinstance(citation["quote"], str) or not citation["quote"].strip()
                        or len(citation["quote"]) > min(4000, self.limits.max_context_chars)):
                    return None
                citation_pairs.add((citation["evidence_id"], citation["quote"]))
            if len(citation_pairs) > 8:
                return None
        return facts

    def _judge_batch(self, claims: list[dict], index: dict, events: list) -> None:
        """Assess a complete round in one call; never fall back to N calls."""
        if not claims:
            return
        cited_ids = {citation["evidence_id"] for claim in claims for citation in claim["citations"]}
        question_ids = {claim["question_id"] for claim in claims}
        rows = sorted(index.values(), key=lambda row: row["evidence_id"] not in cited_ids)
        payload = {"topic": self._topic,
            "questions": [{key: question[key] for key in ("question_id", "question", "query")}
                          for question in self._questions
                          if self.coverage_mode == "facets" or question["question_id"] in question_ids],
            "claims": [{key: claim[key] for key in ("claim_id", "question_id", "text", "citations")}
                       for claim in claims],
            "evidence": self._evidence_view(rows)}
        if self.coverage_mode == "facets":
            payload["coverage_mode"] = "facets"
        response = self._model("judge_batch", payload, events)
        if response is None:
            return
        judgments = response.get("judgments")
        expected_ids = {claim["claim_id"] for claim in claims}
        if not isinstance(judgments, list) or len(judgments) > len(claims):
            events.append({"stage": "judge_batch", "status": "invalid_judgments"})
            return
        validated = {}
        for judgment in judgments:
            if (not isinstance(judgment, dict)
                    or not isinstance(judgment.get("claim_id"), str)
                    or judgment["claim_id"] not in expected_ids
                    or judgment["claim_id"] in validated
                    or not isinstance(judgment.get("verdict"), str)
                    or judgment["verdict"] not in _VERDICTS
                    or not _text(judgment.get("reason"))):
                events.append({"stage": "judge_batch", "status": "invalid_judgments"})
                return
            validated[judgment["claim_id"]] = judgment
        for claim in claims:
            judgment = validated.get(claim["claim_id"])
            if judgment is not None:
                claim["verdict"] = judgment["verdict"]
                claim["reason"] = _text(judgment["reason"])
            else:
                claim["reason"] = "No contextual batch judgment was returned for this claim."
        if len(validated) != len(claims):
            events.append({"stage": "judge_batch", "status": "missing_judgments",
                           "missing_count": len(claims) - len(validated)})
        if self.coverage_mode == "facets":
            # Independent claim verdicts survive a malformed completeness result.
            # The latter is never allowed to approve a claim or repair attribution.
            self._accept_coverage(response.get("coverage"), events)

    def _accept_coverage(self, raw: Any, events: list) -> None:
        """Require a complete, bounded typed result; never silently truncate gaps."""
        known = {question["question_id"] for question in self._questions}
        validated = {}
        if isinstance(raw, list) and len(raw) == len(known):
            for item in raw:
                if (not isinstance(item, dict)
                        or set(item) != {"question_id", "status", "missing_aspects", "reason"}
                        or not isinstance(item["question_id"], str)
                        or item["question_id"] not in known or item["question_id"] in validated
                        or not isinstance(item["status"], str) or item["status"] not in _COVERAGE_STATUSES
                        or not isinstance(item["reason"], str) or not item["reason"].strip()
                        or len(item["reason"]) > 1000
                        or not isinstance(item["missing_aspects"], list)
                        or len(item["missing_aspects"]) > 8
                        or any(not isinstance(aspect, str) or not aspect.strip() or len(aspect) > 500
                               for aspect in item["missing_aspects"])
                        or (item["status"] == "complete") != (not item["missing_aspects"])):
                    break
                validated[item["question_id"]] = {
                    "question_id": item["question_id"], "status": item["status"],
                    "missing_aspects": [aspect.strip() for aspect in item["missing_aspects"]],
                    "reason": item["reason"].strip()}
            else:
                if set(validated) == known:
                    self._coverage_assessments = validated
                    self._coverage_validation = "valid"
                    return
        self._coverage_validation = "invalid"
        self._coverage_error = (
            "Completeness gap overflow: more than eight missing requested aspects; the question remains unresolved."
            if isinstance(raw, list) and any(isinstance(item, dict)
                and isinstance(item.get("missing_aspects"), list) and len(item["missing_aspects"]) > 8 for item in raw)
            else "Completeness results must cover every question exactly once within the typed limits; malformed coverage remains unresolved.")
        events.append({"stage": "judge_batch", "status": "invalid_coverage",
                       "reason": self._coverage_error})

    def _coverage_gaps(self) -> list[dict]:
        """Missing requested aspects are task requirements, never factual claims."""
        return [{key: assessment[key] for key in ("question_id", "missing_aspects", "reason")}
                for assessment in self._coverage_assessments.values()
                if assessment["status"] != "complete"]

    def _coverage(self) -> list[str]:
        unresolved = []
        for question in self._questions:
            gaps = [gap["reason"] for gap in self._extract_gaps if gap["question_id"] == question["question_id"]]
            claims = [claim for claim in self._current_claims if claim["question_id"] == question["question_id"]]
            supported = [claim["claim_id"] for claim in claims if claim["verdict"] == "supported" and claim["structural_status"] == "valid"]
            pending = [claim["claim_id"] for claim in claims if claim["claim_id"] not in supported]
            assessment = self._coverage_assessments.get(question["question_id"])
            complete = self.coverage_mode == "off" or (assessment is not None and assessment["status"] == "complete")
            question.update(status="resolved" if supported and not pending and not gaps and complete and question["question_id"] not in self._invalid_claim_questions else "unresolved",
                            supported_claim_ids=supported, unresolved_claim_ids=pending,
                            extraction_validation_failed=question["question_id"] in self._invalid_claim_questions,
                            extraction_gap_reasons=gaps)
            if self.coverage_mode == "facets":
                question.update(coverage_status=assessment["status"] if assessment else "unassessed",
                                coverage_validation=self._coverage_validation,
                                missing_aspects=list(assessment["missing_aspects"]) if assessment else [],
                                coverage_reason=assessment["reason"] if assessment else self._coverage_error)
            if question["status"] == "unresolved":
                unresolved.append(question["question_id"])
        return unresolved

    def _validated_followups(self, response: dict | None) -> list[dict]:
        """Treat bounded, well-formed suggestions as gaps, never as authority."""
        known = {question["question_id"] for question in self._questions}
        proposed = response.get("follow_up_queries", []) if isinstance(response, dict) else []
        gaps = []
        if isinstance(proposed, list):
            for item in proposed[:self.limits.max_questions * 4]:
                if (not isinstance(item, dict) or not isinstance(item.get("question_id"), str)
                        or item["question_id"] not in known
                        or not isinstance(item.get("query"), str) or not item["query"].strip()
                        or len(item["query"].strip()) > 1000
                        or not isinstance(item.get("reason"), str) or not item["reason"].strip()
                        or len(item["reason"].strip()) > 1000):
                    continue
                gaps.append({"question_id": item["question_id"], "query": item["query"].strip(),
                             "reason": item["reason"].strip()})
        return gaps

    def _followups(self, unresolved: list[str], round_number: int) -> list[dict]:
        by_id = {q["question_id"]: q for q in self._questions}
        tasks, keys = [], set()
        for item in self._extract_gaps:
            if item["question_id"] not in unresolved:
                continue
            key = _query_key(item["query"])
            if key not in self._searched and key not in keys:
                tasks.append(dict(item))
                keys.add(key)
        for qid in unresolved:
            if any(task["question_id"] == qid for task in tasks):
                continue
            question = by_id[qid]
            qualifier = ('primary source evidence', 'independent evidence verification', 'contradictory evidence')[min(round_number - 1, 2)]
            query = (f"{qualifier} {question['query']}" if self.coverage_mode == "facets"
                     else f"{question['query']} {qualifier}")[:1000]
            key = _query_key(query)
            if key not in self._searched and key not in keys:
                tasks.append({"question_id": qid, "query": query,
                              "reason": "Deterministic follow-up for an unresolved original question."})
                keys.add(key)
        return tasks[:self.limits.max_questions]

    def _facet_followups(self) -> list[dict]:
        by_id = {question["question_id"]: question for question in self._questions}
        # Put the missing aspect first: a long retrieval seed must not truncate
        # away the very requirement that made the original answer incomplete.
        return [{"question_id": gap["question_id"],
                 "query": f"{aspect} {by_id[gap['question_id']]['query']}"[:1000],
                 "reason": gap["reason"]}
                for gap in self._coverage_gaps() for aspect in gap["missing_aspects"]]

    def _search_round(self, tasks: list[dict], unresolved: list[str], entry: dict) -> None:
        """Optional batching changes callback count, never logical search budgets."""
        admitted = []
        for task in tasks:
            if task["question_id"] not in unresolved:
                continue
            key = _query_key(task["query"])
            if key in self._searched:
                continue
            if not self._budget("max_searches", self._metrics["search_calls"], self.limits.max_searches):
                break
            self._searched.add(key)
            self._metrics["search_calls"] += 1
            event = {**task, "status": "ok"}
            entry["searches"].append(event)
            if self.search_many is not None:
                admitted.append(event)
                continue
            try:
                packet = self.search(task["query"], timeout_s=self._remaining())
                self._collect(packet, event, entry["document_reads"])
            except Exception as exc:
                self._metrics["search_failures"] += 1
                event.update(status="error", error_type=type(exc).__name__)
        if not admitted:
            return
        try:
            if self._remaining() <= 0:
                raise TimeoutError("Search deadline exhausted")
            packets = self.search_many([event["query"] for event in admitted], timeout_s=self._remaining())
            if not isinstance(packets, list) or len(packets) != len(admitted):
                for event in admitted:
                    event["batch_error"] = "invalid_batch_result"
                raise ValueError("search_many must return exactly one ordered packet or None per query")
        except Exception as exc:
            self._metrics["search_failures"] += len(admitted)
            for event in admitted:
                event.update(status="error", error_type=type(exc).__name__)
            return
        for event, packet in zip(admitted, packets):
            try:
                if self._remaining() <= 0:
                    raise TimeoutError("Search deadline exhausted")
                self._collect(packet, event, entry["document_reads"])
            except Exception as exc:
                self._metrics["search_failures"] += 1
                event.update(status="error", error_type=type(exc).__name__)

    def run(self, topic: str) -> dict:
        if not isinstance(topic, str) or not topic.strip():
            raise ValueError("topic must be a nonempty string")
        self._topic = topic if self.planning_mode == "direct" or self.coverage_mode == "facets" else topic.strip()[:2000]
        self._started = self.clock()
        self._deadline = self._started + self.limits.max_seconds
        self._blocked = None
        self._metrics = dict(search_calls=0, model_calls=0, document_reads=0,
                             model_input_payload_bytes=0, model_citation_interning_saved_bytes=0,
                             search_failures=0, source_failures=0,
                             model_failures=0, document_failures=0, rejected_claims=0, evidence_omitted=0)
        self._evidence, self._current_claims, history = [], [], []
        self._retrieval_usage = []
        self._invalid_claim_questions, self._extraction_context = set(), {}
        self._extract_gaps = []
        self._coverage_assessments, self._coverage_validation = {}, "unavailable"
        self._coverage_error = "Requested completeness unavailable; the question remains unresolved."
        self._seen_evidence, self._searched, self._read_urls = {}, set(), set()
        self._claim_sequence = 0
        self._group_sequence = 0
        plan_events: list[dict] = []
        questions = []
        if self.planning_mode == "direct":
            questions = [{"question_id": "Q1", "question": self._topic, "query": _text(self._topic)}]
            plan_events.append({"stage": "plan", "status": "direct_seed",
                "initial_query_truncated": len(self._topic.strip()) > 1000,
                "question_chars": len(self._topic), "query_chars": len(questions[0]["query"])})
        else:
            plan = self._model("plan", {"topic": self._topic}, plan_events)
            raw_questions = plan.get("questions") if isinstance(plan, dict) else None
            if isinstance(raw_questions, list):
                for item in raw_questions[:self.limits.max_questions]:
                    if not isinstance(item, dict):
                        continue
                    question, query = _text(item.get("question"), 500), _text(item.get("query"))
                    if question and query and question.casefold() not in {q["question"].casefold() for q in questions}:
                        questions.append({"question_id": f"Q{len(questions) + 1}", "question": question, "query": query})
        self._questions = questions or [{"question_id": "Q1",
            "question": self._topic if self.coverage_mode == "facets" else self._topic[:500], "query": self._topic[:1000]}]
        tasks = [{"question_id": q["question_id"], "query": q["query"], "reason": "Initial research question."} for q in self._questions]
        stop_reason = "max_rounds"
        unresolved = self._coverage()
        for number in range(1, self.limits.max_rounds + 1):
            round_entry: dict = {"round": number, "searches": [], "document_reads": [], "model_events": [], "claims": []}
            history.append(round_entry)
            self._search_round(tasks, unresolved, round_entry)
            response = None
            previous_gaps = self._coverage_gaps()
            self._coverage_assessments, self._coverage_validation = {}, "unavailable"
            self._coverage_error = "Requested completeness unavailable; the question remains unresolved."
            if self._evidence and self._remaining() > 0:
                previous_claims = [{key: claim[key] for key in ("claim_id", "question_id", "text", "citations")}
                                   for claim in self._current_claims
                                   if claim["structural_status"] == "valid" and claim["verdict"] == "supported"]
                payload = {"topic": self._topic,
                    "judgment_mode": self.judgment_mode,
                    "questions": [{key: q[key] for key in ("question_id", "question", "query")} for q in self._questions],
                    "evidence": self._evidence_view(), "previous_claims": previous_claims}
                if self.coverage_mode == "facets":
                    payload.update(coverage_mode="facets", coverage_gaps=previous_gaps)
                response = self._model("extract", payload, round_entry["model_events"])
                self._current_claims = self._claims(response, round_entry["model_events"])
            else:
                # A new round that cannot extract cannot inherit old support
                # after retrieval has changed the available source context.
                self._current_claims = []
            self._extract_gaps = (self._facet_followups() if self.coverage_mode == "facets"
                                  else self._validated_followups(response))
            unresolved = self._coverage()
            round_entry["claims"] = json.loads(_json(self._current_claims))
            round_entry["unresolved_question_ids"] = list(unresolved)
            if self.coverage_mode == "facets":
                round_entry["coverage"] = list(self._coverage_assessments.values())
                round_entry["coverage_validation"] = self._coverage_validation
            if not unresolved:
                stop_reason = "coverage_complete"
                break
            tasks = self._followups(unresolved, number)
            round_entry["follow_up_queries"] = tasks
            if self._remaining() <= 0:
                stop_reason = "max_seconds"
                break
            if self._blocked:
                stop_reason = self._blocked
                break
            if self._metrics["search_calls"] >= self.limits.max_searches:
                stop_reason = "max_searches"
                break
            if self._metrics["model_calls"] >= self.limits.max_model_calls:
                stop_reason = "max_model_calls"
                break
            if not tasks:
                stop_reason = "no_progress"
                break
        if not self._evidence and self._metrics["search_failures"] and stop_reason == "max_rounds":
            stop_reason = "provider_failure"
        packet = self._packet()
        ledger = {"packet_id": packet["packet_id"], "claims": [
            {**{key: claim[key] for key in ("claim_id", "question_id", "text", "citations")},
             **({"extraction_group_id": claim["extraction_group_id"]} if "extraction_group_id" in claim else {})}
            for claim in self._current_claims]}
        audit = evidence_audit.audit_claims(packet, ledger) if ledger["claims"] else {
            "kind": "research-citation-audit", "schema_version": "1.0", "packet_id": packet["packet_id"],
            "structural_status": "not_run", "semantic_support": "not_run", "scope": "supplied_claims_only", "claims": []}
        metrics = {**self._metrics, "elapsed_ms": round(max(0, self.clock() - self._started) * 1000, 3),
                   "cost_usd": None, "externally_transmitted_bytes": None}
        return {"kind": "adaptive-research-report", "schema_version": "1.0", "topic": self._topic,
                "judgment_mode": self.judgment_mode,
                "planning_mode": self.planning_mode,
                **({"coverage_mode": self.coverage_mode} if self.coverage_mode != "off" else {}),
                "questions": self._questions, "claims": self._current_claims, "evidence_packet": packet,
                "claim_ledger": ledger, "citation_audit": audit, "history": history,
                "planning_events": plan_events, "stop_reason": stop_reason, "metrics": metrics,
                "limitations": ["Semantic verdicts are model assessments, not proof of truth.",
                    ("Requested-facet coverage is a model assessment of the original task, not proof of exhaustive research."
                     if self.coverage_mode == "facets" else "Coverage refers only to the defined questions, not exhaustive research."),
                    "Distinct hosts do not establish source independence.",
                    "Public evidence only; source dates are retained and never inferred from retrieval time.",
                    "Model input bytes measure serialized callback payloads, not provider envelopes or total network traffic.",
                    "Live charges and total external transmission are unknown unless measured by the runtime."]}


def render_markdown(report: dict) -> str:
    """Render assessed claims with explicit question gaps and original-source links."""
    def safe(value: Any) -> str:
        return str(value or "").replace("\r", " ").replace("\n", " ").replace("<", "&lt;").replace(">", "&gt;")
    lines = [f"# Research: {safe(report.get('topic'))}", "", f"Stop reason: `{safe(report.get('stop_reason'))}`", "",
             "Semantic verdicts are model assessments; citations establish attribution, not truth.", "", "## Questions", ""]
    for question in report.get("questions", []):
        lines.append(f"- **{safe(question['question_id'])} — {safe(question['status'])}:** {safe(question['question'])}")
        if "coverage_status" in question:
            lines.append(f"  Requested coverage: {safe(question['coverage_status'])}. {safe(question['coverage_reason'])}")
            lines.extend(f"  Missing requested aspect: {safe(aspect)}" for aspect in question.get("missing_aspects", []))
    lines.extend(["", "## Findings", ""])
    index = {row["evidence_id"]: row for row in report.get("evidence_packet", {}).get("evidence", [])}
    for claim in report.get("claims", []):
        links = []
        for citation in claim["citations"]:
            row = index.get(citation["evidence_id"])
            if row:
                url = row["url"].replace("(", "%28").replace(")", "%29").replace(" ", "%20")
                links.append(f"[{safe(row['evidence_id'])}]({url})")
        lines.append(f"- **{safe(claim['verdict'])}** — {safe(claim['text'])} {' '.join(links)}")
        lines.append(f"  Attribution: {safe(claim['structural_status'])}. {safe(claim['reason'])}")
    if not report.get("claims"):
        lines.append("No assessable claims were produced.")
    lines.extend(["", "## Limits", ""])
    lines.extend(f"- {safe(item)}" for item in report.get("limitations", []))
    metrics = report.get("metrics", {})
    lines.extend(["", "## Run measurements", "", f"Searches: {metrics.get('search_calls', 0)}; model calls: {metrics.get('model_calls', 0)}; page reads: {metrics.get('document_reads', 0)}; elapsed: {metrics.get('elapsed_ms', 0)} ms.",
                  f"Cost USD: {metrics.get('cost_usd') if metrics.get('cost_usd') is not None else 'unknown'}. External transmitted bytes: {metrics.get('externally_transmitted_bytes') if metrics.get('externally_transmitted_bytes') is not None else 'unknown'}."])
    return "\n".join(lines) + "\n"
