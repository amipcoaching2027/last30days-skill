#!/usr/bin/env python3
"""Compare immutable engine snapshots without reading evaluation answer keys.

Default invocation only previews the protocol. --execute-live --retrieval-only
performs real, credential-free public retrieval and makes no model calls.
Provider-dependent comparisons fail closed until a verified output-token cap and
pricing contract are supplied by the benchmark owner.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import os
import re
import subprocess
import sys
import tarfile
import tempfile
import time
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
ORIGINAL_COMMIT = "f9dadcaf1797cf5ed38f2c1eb50841f37c2d46c7"
ADAPTIVE_COMMIT = "011d1b6b6c0f975c780bf752200f0b56b185179c"
KEYLESS_SOURCES = frozenset({"reddit", "hackernews", "github", "grounding"})
CONTEXT_POLICY = {"max_evidence": 40, "max_excerpt_chars": 4000, "max_context_chars": 24000,
                  "public_sources_only": True, "page_reading": False}
_MAX_PUBLIC_CASES_BYTES = 64 * 1024
_MAX_RAW_CAPTURE_BYTES = 16 * 1024 * 1024


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _digest(value: Any) -> str:
    return hashlib.sha256(_json(value).encode("utf-8")).hexdigest()


def _outside_gold(path: Path) -> Path:
    absolute = path.expanduser().resolve()
    if any(part.casefold() == "gold" for part in absolute.parts):
        raise ValueError("Gold evaluation files are excluded from the benchmark runner")
    return absolute


def load_cases(path: Path) -> list[dict[str, str]]:
    """Read public questions only; there is deliberately no gold-file argument."""
    path = _outside_gold(path)
    if path.stat().st_size > _MAX_PUBLIC_CASES_BYTES:
        raise ValueError("Public case file is too large")
    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, dict):
        if set(payload) != {"cases"}:
            raise ValueError("Public case container may contain only cases")
        payload = payload["cases"]
    if not isinstance(payload, list) or not 1 <= len(payload) <= 20:
        raise ValueError("Expected between one and twenty public cases")
    cases, seen = [], set()
    for row in payload:
        if not isinstance(row, dict) or set(row) != {"case_id", "topic"}:
            raise ValueError("Public cases may contain only case_id and topic; labels and answers are forbidden")
        case_id, topic = row["case_id"], row["topic"]
        if not isinstance(case_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", case_id):
            raise ValueError("Invalid public case identifier")
        if case_id in seen or not isinstance(topic, str) or not topic.strip() or len(topic) > 4000:
            raise ValueError("Public case identifiers must be unique and topics nonempty")
        seen.add(case_id)
        cases.append({"case_id": case_id, "topic": topic.strip()})
    return cases


def normalize_sources(value: str) -> list[str]:
    aliases = {"hn": "hackernews", "web": "grounding"}
    sources = list(dict.fromkeys(aliases.get(item.strip().lower(), item.strip().lower())
                                for item in value.split(",") if item.strip()))
    if not sources or any(source not in KEYLESS_SOURCES for source in sources):
        raise ValueError("This credential-free benchmark supports reddit,hackernews,github,web only")
    return sources


def query_for_topic(topic: str, *, policy: str = "legacy") -> str:
    """Select an explicit bounded acquisition policy without model/key input."""
    if policy == "preserve":
        return topic.strip()[:1000]
    if policy != "legacy":
        raise ValueError("Query policy must be legacy or preserve")
    first = re.split(r"(?<=[.!?])\s+", topic.strip(), maxsplit=1)[0]
    first = re.sub(r"^Investigate\s+", "", first, flags=re.IGNORECASE)
    first = re.split(r"\s+for\s+", first, maxsplit=1, flags=re.IGNORECASE)[0]
    return " ".join(first.rstrip(".!? ").split())[:256] or topic.strip()[:256]


def _positive_seconds(value: str) -> float:
    parsed = float(value)
    if not math.isfinite(parsed) or parsed <= 0 or parsed > 600:
        raise argparse.ArgumentTypeError("must be finite, positive, and at most 600 seconds")
    return parsed


def _positive_integer(value: str) -> int:
    parsed = int(value)
    if not 1 <= parsed <= 1000000:
        raise argparse.ArgumentTypeError("must be a positive integer no greater than one million")
    return parsed


def _price(value: str) -> float:
    parsed = float(value)
    if not math.isfinite(parsed) or parsed < 0:
        raise argparse.ArgumentTypeError("must be a finite nonnegative amount")
    return parsed


def _as_of(value: str) -> str:
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError:
        raise argparse.ArgumentTypeError("must be an ISO date") from None


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--topics-json", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--as-of", type=_as_of, required=True)
    parser.add_argument("--days", type=_positive_integer, default=30)
    parser.add_argument("--search", default="reddit,hackernews,github")
    parser.add_argument("--original-commit", default=ORIGINAL_COMMIT)
    parser.add_argument("--adaptive-commit", default=ADAPTIVE_COMMIT)
    parser.add_argument("--max-seconds-per-arm", type=_positive_seconds, default=60.0)
    parser.add_argument("--max-model-calls", type=_positive_integer, default=12)
    parser.add_argument("--max-input-tokens", type=_positive_integer)
    parser.add_argument("--max-output-tokens", type=_positive_integer)
    parser.add_argument("--provider", choices=("openai", "gemini", "xai", "openrouter"))
    parser.add_argument("--model")
    parser.add_argument("--spending-cap-usd", type=_price)
    parser.add_argument("--input-usd-per-million", type=_price)
    parser.add_argument("--output-usd-per-million", type=_price)
    parser.add_argument("--retrieval-only", action="store_true")
    parser.add_argument("--execute-live", action="store_true", help="Explicitly execute the selected public-network protocol")
    return parser


def model_reservation(args: argparse.Namespace, case_count: int) -> dict[str, Any]:
    """Calculate a reservation; unknown rates/caps cannot silently become zero."""
    if args.retrieval_only:
        return {"model_calls_reserved": 0, "model_cost_reserved_usd": 0.0,
                "source_cost_policy": "Credential-free public source lanes only"}
    required = (args.provider, args.model, args.spending_cap_usd, args.input_usd_per_million,
                args.output_usd_per_million, args.max_input_tokens, args.max_output_tokens)
    if any(value is None for value in required):
        return {"status": "blocked", "reason": "Provider, model, verified prices, spending cap and token bounds are required"}
    calls = case_count * (1 + args.max_model_calls)
    maximum = calls * (args.max_input_tokens * args.input_usd_per_million
                       + args.max_output_tokens * args.output_usd_per_million) / 1_000_000
    if maximum > args.spending_cap_usd:
        return {"status": "blocked", "reason": "Conservative model reservation exceeds spending cap",
                "model_calls_reserved": calls, "model_cost_reserved_usd": maximum}
    # Token-cap API changes belong to the runtime owner and must be reviewed
    # against the selected provider. No claimed money cap without enforcement.
    return {"status": "blocked", "reason": "Selected-provider output-cap enforcement is not yet verified",
            "model_calls_reserved": calls, "model_cost_reserved_usd": maximum}


def build_manifest(args: argparse.Namespace, cases: list[dict[str, str]]) -> dict[str, Any]:
    sources = normalize_sources(args.search)
    for commit in (args.original_commit, args.adaptive_commit):
        if not re.fullmatch(r"[0-9a-f]{40}", commit):
            raise ValueError("Snapshot identifiers must be complete immutable Git commits")
    if args.original_commit != ORIGINAL_COMMIT:
        raise ValueError("The original baseline commit is frozen")
    if args.days > 365:
        raise ValueError("Benchmark date window cannot exceed 365 days")
    return {"kind": "adaptive-research-benchmark", "schema_version": "1.0",
            "mode": "retrieval_only" if args.retrieval_only else "controlled_model_comparison",
            "executed": False, "original_commit": args.original_commit,
            "adaptive_commit": args.adaptive_commit, "public_cases": cases,
            "public_cases_sha256": _digest(cases), "sources": sources,
            "search_queries": [{"case_id": case["case_id"], "search_query": query_for_topic(case["topic"]),
                                "ranking_query": case["topic"]} for case in cases],
            "query_policy": "First sentence; remove leading Investigate and contextual ' for ...' suffix; retain version numbers; maximum 256 characters",
            "as_of": args.as_of, "days": args.days, "context_policy": CONTEXT_POLICY,
            "provider": args.provider, "model": args.model,
            "max_seconds_per_arm": args.max_seconds_per_arm,
            "reservation": model_reservation(args, len(cases)),
            "arm_order": "Alternate original/current ordering by case index",
            "baseline_scope": "Unmodified original engine retrieval; future model baseline is one same-model synthesis over primary evidence, not the full host experience",
            "limits": ["Retrieval-only runs measure acquisition, source coverage and latency; they do not measure semantic accuracy or adaptive reasoning",
                       "Live public sources can change between paired arms; snapshots and execution order are retained",
                       "No gold labels or answers are read by this runner or placed in model prompts",
                       "Fetched public topic/source text is saved locally; total network bytes and independent-source corroboration remain unmeasured"]}


def extract_snapshot(repo: Path, commit: str, destination: Path) -> Path:
    """Extract immutable tracked skill bytes without checkout/index mutations."""
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("Expected a complete immutable commit")
    result = subprocess.run(["git", "archive", "--format=tar", commit, "skills/last30days"],
                            cwd=repo, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                            timeout=30, check=False)
    if result.returncode:
        raise RuntimeError("Requested Git snapshot is unavailable")
    destination = _outside_gold(destination)
    destination.mkdir(parents=True, exist_ok=False)
    with tarfile.open(fileobj=io.BytesIO(result.stdout), mode="r:") as archive:
        members = archive.getmembers()
        for member in members:
            relative = Path(member.name)
            if relative.is_absolute() or ".." in relative.parts or not (member.isfile() or member.isdir()):
                raise ValueError("Snapshot contains an unsafe archive member")
        archive.extractall(destination, members=members, filter="data")
    scripts = destination / "skills" / "last30days" / "scripts"
    if not (scripts / "last30days.py").is_file():
        raise ValueError("Snapshot is missing the research engine")
    return scripts


def _write_json(path: Path, payload: Any) -> None:
    path = _outside_gold(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
        handle.write(json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def _load_runtime(scripts: Path):
    sys.path.insert(0, str(scripts))
    import research_agent
    import evidence_audit
    from lib import schema
    from lib.research_controller import _public_url
    return research_agent, evidence_audit, schema, _public_url


def bounded_context(packet: dict, audit: Any, public_url: Any) -> tuple[dict, dict]:
    """Use identical primary-text limits on each arm and preserve hashes."""
    audit._evidence_index(packet)
    rows, omitted = [], 0
    for row in packet["evidence"]:
        if row.get("source") in {"corpus", "telegram"} or public_url(row.get("url")) is None:
            omitted += 1
            continue
        if len(rows) >= CONTEXT_POLICY["max_evidence"]:
            omitted += 1
            continue
        copy = dict(row)
        original = row["excerpt"]
        copy["excerpt"] = original[:CONTEXT_POLICY["max_excerpt_chars"]]
        copy["excerpt_truncated"] = row.get("excerpt_truncated") is True or len(original) > len(copy["excerpt"])
        copy["excerpt_sha256"] = hashlib.sha256(copy["excerpt"].encode("utf-8")).hexdigest()
        candidate = {"topic": packet["query"], "evidence": rows + [copy]}
        if len(_json(candidate)) > CONTEXT_POLICY["max_context_chars"]:
            omitted += 1
            continue
        rows.append(copy)
    context = {"topic": packet["query"], "evidence": rows}
    return context, {"omitted_entries": omitted, "context_chars": len(_json(context)),
                     "context_utf8_bytes": len(_json(context).encode("utf-8")),
                     "context_sha256": _digest(context), "evidence_count": len(rows)}


def public_report(value: Any, public_url: Any) -> Any:
    """Retain primary public report data while excluding private rows/config."""
    if isinstance(value, list):
        return [clean for row in value if (clean := public_report(row, public_url)) is not None]
    if not isinstance(value, dict):
        return value
    if value.get("source") in {"corpus", "telegram"}:
        return None
    for key in ("url", "canonical_url", "primary_url", "source_url"):
        if isinstance(value.get(key), str) and value[key] and public_url(value[key]) is None:
            return None
    forbidden = {"config", "credentials", "browser_state", "cookies", "api_key", "auth_token", "ct0"}
    return {key: public_report(row, public_url) for key, row in value.items()
            if key.casefold() not in forbidden}


def run_retrieval_arm(runtime: Any, audit: Any, schema: Any, public_url: Any, *,
                      scripts: Path, case: dict, arm: str, manifest: dict, destination: Path,
                      query_policy: str = "legacy") -> dict:
    """Run one unmodified engine, with no credential/config inheritance."""
    sources = manifest["sources"]
    timeout = manifest["max_seconds_per_arm"]
    started = time.monotonic()
    query = query_for_topic(case["topic"], policy=query_policy)
    event = {"arm": arm, "case_id": case["case_id"], "topic": case["topic"],
             "search_query": query, "ranking_query": case["topic"], "query_policy": query_policy,
             "attempted": True, "status": "error", "model_calls_attempted": 0,
             "retrieval_calls_attempted": 1, "retrieval_calls_succeeded": 0,
             "model_calls_succeeded": 0, "model_tokens": {"input": 0, "output": 0},
             "model_cost_usd": 0.0, "model_semantic_accuracy": "not_measured",
             "external_transmitted_bytes": None, "source_usage": None}
    try:
        with tempfile.TemporaryDirectory(prefix="last30days-live-benchmark-") as directory:
            temporary = Path(directory)
            command = [sys.executable, "-I", "-c", runtime._ENGINE_WRAPPER,
                       str(scripts / "last30days.py"), "live", "--quick", "--auto-resolve",
                       "--research-only", "--require-local-report", "--no-browser-cookies",
                       "--no-research-persistence", "--no-verify-freshness", "--emit=json",
                       "--json-profile=raw", "--as-of", manifest["as_of"], "--days", str(manifest["days"]),
                       "--search=" + ",".join(sources), "--plan", "-", "--", query]
            if "grounding" in sources:
                command.insert(command.index("--plan"), "--web-backend=keyless")
            plan = {"intent": "factual", "freshness_mode": "balanced_recent", "cluster_mode": "none",
                    "subqueries": [{"search_query": query, "ranking_query": case["topic"],
                                    "sources": sources}]}
            result = runtime.subproc.run_with_timeout(
                command, timeout=timeout, deadline_monotonic=started + timeout,
                cleanup_grace=0.5, cwd=temporary,
                env=runtime._child_environment({}, temporary, mock=False),
                input_text=json.dumps(plan), capture_limit_bytes=_MAX_RAW_CAPTURE_BYTES)
        event["engine_exit_code"] = result.returncode
        event["engine_stderr_sha256"] = hashlib.sha256(result.stderr.encode("utf-8")).hexdigest()
        if result.returncode:
            raise RuntimeError("Engine retrieval failed")
        raw = public_report(json.loads(result.stdout), public_url)
        report = schema.report_from_dict(raw)
        report = schema.without_sources(report, {"corpus", "telegram"})
        packet = audit.build_packet(report)
        context, context_metrics = bounded_context(packet, audit, public_url)
        raw = schema.to_dict(report)
        _write_json(destination / "engine-report.json", raw)
        _write_json(destination / "evidence-packet.json", packet)
        _write_json(destination / "fetched-context.json", context)
        event.update(status="ok", retrieval_calls_succeeded=1,
                     source_usage=packet.get("usage"), source_status=packet.get("source_status"),
                     requested_window={"as_of": manifest["as_of"], "days": manifest["days"]},
                     returned_window=packet.get("window"), context=context_metrics,
                     raw_report_sha256=_digest(raw), evidence_packet_id=packet["packet_id"],
                     artifact_policy="Primary public report data; private URL rows, corpus and credential/config fields excluded",
                     artifacts={"raw_report": "engine-report.json", "evidence": "evidence-packet.json",
                                "context": "fetched-context.json"})
    except Exception as exc:
        # Provider/subprocess messages and raw stderr can contain credentials.
        # Keep the diagnostic class and stderr fingerprint, never error values.
        event["error_type"] = type(exc).__name__
    event["elapsed_ms"] = round((time.monotonic() - started) * 1000, 3)
    _write_json(destination / "measurement.json", event)
    return event


def execute_retrieval(manifest: dict, destination: Path, *, repo: Path = ROOT) -> dict:
    if manifest["mode"] != "retrieval_only":
        raise ValueError("Verified model caps must be integrated before a model run")
    destination = _outside_gold(destination)
    if destination.exists() and any(destination.iterdir()):
        raise ValueError("Use a fresh output directory to preserve benchmark evidence")
    destination.mkdir(parents=True, exist_ok=True)
    _write_json(destination / "manifest.json", manifest)
    snapshots = destination / "source-snapshots"
    original = extract_snapshot(repo, manifest["original_commit"], snapshots / "original")
    adaptive = extract_snapshot(repo, manifest["adaptive_commit"], snapshots / "adaptive")
    runtime, audit, schema, public_url = _load_runtime(adaptive)
    outcomes = []
    for index, case in enumerate(manifest["public_cases"]):
        order = [("original", original), ("adaptive", adaptive)]
        if index % 2:
            order.reverse()
        for arm, scripts in order:
            result = run_retrieval_arm(runtime, audit, schema, public_url, scripts=scripts,
                case=case, arm=arm, manifest=manifest, destination=destination / case["case_id"] / arm)
            outcomes.append(result)
    final = {**manifest, "executed": True, "completed_at": datetime.now(timezone.utc).isoformat(),
             "outcomes": outcomes, "summary": {"attempted_arms": len(outcomes),
                "successful_arms": sum(row["status"] == "ok" for row in outcomes),
                "failed_arms": sum(row["status"] != "ok" for row in outcomes),
                "model_calls": 0, "model_cost_usd": 0.0,
                "semantic_accuracy": "not_measured", "external_transmitted_bytes": None}}
    _write_json(destination / "manifest.json", final)
    return final


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        _outside_gold(args.output_dir)
        cases = load_cases(args.topics_json)
        manifest = build_manifest(args, cases)
        if not args.execute_live:
            print(json.dumps(manifest, indent=2, ensure_ascii=False))
            return 0
        if not args.retrieval_only:
            reason = manifest["reservation"].get("reason", "Verified provider caps are required")
            sys.stderr.write("Live model benchmark blocked: " + reason + ".\n")
            return 2
        final = execute_retrieval(manifest, args.output_dir.resolve())
        print(json.dumps(final["summary"], indent=2))
        return 0 if not final["summary"]["failed_arms"] else 1
    except KeyboardInterrupt:
        sys.stderr.write("Benchmark interrupted.\n")
        return 130
    except Exception as exc:
        sys.stderr.write(f"Benchmark could not complete ({type(exc).__name__}).\n")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
