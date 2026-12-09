"""Benchmark privacy, immutable snapshots, budgets and acquisition telemetry."""

import importlib.util
import io
import json
import sys
import tarfile
from pathlib import Path
from types import SimpleNamespace

import pytest

import evidence_audit
import research_agent
from lib import subproc
from lib.research_controller import _public_url
from tests.test_adaptive_research import packet


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("live_benchmark_harness", ROOT / "examples/benchmark_adaptive_research.py")
benchmark = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(benchmark)


def cases_file(tmp_path, payload=None):
    target = tmp_path / "public-topics.json"
    target.write_text(json.dumps(payload if payload is not None else {"cases": [{"case_id": "T1", "topic": "Public topic"}]}))
    return target


def arguments(tmp_path, *extra):
    return benchmark.build_parser().parse_args([
        "--topics-json", str(cases_file(tmp_path)), "--output-dir", str(tmp_path / "results"),
        "--as-of", "2026-12-06", *extra])


def test_public_case_input_has_no_gold_or_answer_fields(tmp_path):
    assert benchmark.load_cases(cases_file(tmp_path)) == [{"case_id": "T1", "topic": "Public topic"}]
    for extra in ("answer", "gold", "expected_claims", "sources", "split", "label"):
        target = cases_file(tmp_path, {"cases": [{"case_id": "T1", "topic": "Public topic", extra: "DUMMY_HELD_OUT_ANSWER"}]})
        with pytest.raises(ValueError):
            benchmark.load_cases(target)


def test_gold_path_is_rejected_without_opening_it(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "read_text", lambda *_a, **_kw: pytest.fail("Gold file was opened"))
    with pytest.raises(ValueError, match="Gold"):
        benchmark.load_cases(tmp_path / "gold" / "answer-key.json")


@pytest.mark.parametrize("payload", [
    {"cases": [], "answer": "secret"},
    [{"case_id": "../escape", "topic": "topic"}],
    [{"case_id": "T1", "topic": "one"}, {"case_id": "T1", "topic": "two"}],
])
def test_invalid_public_case_schemas_fail_closed(tmp_path, payload):
    with pytest.raises(ValueError):
        benchmark.load_cases(cases_file(tmp_path, payload))


def test_default_preview_reads_no_credentials_and_runs_no_engine(tmp_path, monkeypatch, capsys):
    args = arguments(tmp_path, "--retrieval-only")
    monkeypatch.setattr(benchmark, "execute_retrieval", lambda *_a, **_kw: pytest.fail("Preview executed retrieval"))
    monkeypatch.setattr(benchmark, "_load_runtime", lambda *_a, **_kw: pytest.fail("Preview loaded a provider runtime"))
    assert benchmark.main(["--topics-json", str(args.topics_json), "--output-dir", str(args.output_dir),
                           "--as-of", args.as_of, "--retrieval-only"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["executed"] is False
    assert report["reservation"]["model_calls_reserved"] == 0
    assert not args.output_dir.exists()


def test_unknown_model_prices_and_missing_output_cap_block_before_retrieval(tmp_path, monkeypatch, capsys):
    args = arguments(tmp_path)
    monkeypatch.setattr(benchmark, "execute_retrieval", lambda *_a, **_kw: pytest.fail("Blocked model run executed"))
    assert benchmark.main(["--topics-json", str(args.topics_json), "--output-dir", str(args.output_dir),
                           "--as-of", args.as_of, "--execute-live"]) == 2
    assert "blocked" in capsys.readouterr().err
    complete = arguments(tmp_path, "--provider", "openai", "--model", "test-model",
                         "--spending-cap-usd", "1", "--input-usd-per-million", "1",
                         "--output-usd-per-million", "2", "--max-input-tokens", "1000",
                         "--max-output-tokens", "100")
    assert benchmark.model_reservation(complete, 1)["status"] == "blocked"
    assert "output-cap" in benchmark.model_reservation(complete, 1)["reason"]


def test_model_budget_reservation_cannot_exceed_cap(tmp_path):
    args = arguments(tmp_path, "--provider", "openai", "--model", "test-model",
                     "--spending-cap-usd", "0.001", "--input-usd-per-million", "10",
                     "--output-usd-per-million", "20", "--max-input-tokens", "10000",
                     "--max-output-tokens", "1000")
    reservation = benchmark.model_reservation(args, 2)
    assert reservation["status"] == "blocked"
    assert reservation["model_cost_reserved_usd"] > args.spending_cap_usd


def test_original_commit_is_frozen_and_source_lanes_cannot_be_billed(tmp_path):
    args = arguments(tmp_path, "--retrieval-only")
    args.original_commit = "a" * 40
    with pytest.raises(ValueError, match="frozen"):
        benchmark.build_manifest(args, [{"case_id": "T1", "topic": "topic"}])
    for value in ("corpus", "x", "reddit,perplexity", "telegram"):
        with pytest.raises(ValueError):
            benchmark.normalize_sources(value)
    assert benchmark.normalize_sources("reddit,hn,reddit,github") == ["reddit", "hackernews", "github"]
    assert benchmark.normalize_sources("web") == ["grounding"]


@pytest.mark.parametrize("topic,expected", [
    ("Investigate CPython 3.14 free-threaded Python for a developer planning deployment. Explain defaults.", "CPython 3.14 free-threaded Python"),
    ("Investigate SQLite WAL mode for a concurrent application. Explain concurrency.", "SQLite WAL mode"),
    ("Investigate PostgreSQL 18 asynchronous I/O for a developer planning an upgrade. Explain operations.", "PostgreSQL 18 asynchronous I/O"),
])
def test_query_normalization_is_deterministic_and_keeps_version_numbers(topic, expected):
    assert benchmark.query_for_topic(topic) == expected


@pytest.mark.parametrize("query", [
    "Investigate Nimbus transport for a concurrent deployment. Explain default settings and build requirements.",
    "Explain platform requirements for multi-process use. Investigate Nimbus transport and its configuration.",
    "Investigate Nimbus for Teams. Explain configuration.",
    "Investigate Nimbus. " + "bounded context " * 80,
])
def test_preserve_query_policy_retains_sentences_for_clauses_and_existing_bound(query):
    assert benchmark.query_for_topic(query, policy="preserve") == query[:1000]
    assert len(benchmark.query_for_topic(query, policy="preserve")) <= 1000
    assert benchmark.query_for_topic(query) == benchmark.query_for_topic(query, policy="legacy")


def test_unknown_query_policy_is_rejected():
    with pytest.raises(ValueError, match="Query policy"):
        benchmark.query_for_topic("Public query", policy="unknown")


def test_snapshot_extraction_uses_git_archive_without_checkout(tmp_path, monkeypatch):
    archive = io.BytesIO()
    with tarfile.open(fileobj=archive, mode="w:") as writer:
        content = b"# immutable engine bytes\n"
        item = tarfile.TarInfo("skills/last30days/scripts/last30days.py")
        item.size = len(content)
        writer.addfile(item, io.BytesIO(content))
    calls = []
    def run(command, **kwargs):
        calls.append((command, kwargs))
        return SimpleNamespace(returncode=0, stdout=archive.getvalue())
    monkeypatch.setattr(benchmark.subprocess, "run", run)
    scripts = benchmark.extract_snapshot(tmp_path, benchmark.ORIGINAL_COMMIT, tmp_path / "snapshot")
    assert calls[0][0] == ["git", "archive", "--format=tar", benchmark.ORIGINAL_COMMIT, "skills/last30days"]
    assert (scripts / "last30days.py").read_bytes() == content


def test_snapshot_extraction_refuses_traversal(tmp_path, monkeypatch):
    archive = io.BytesIO()
    with tarfile.open(fileobj=archive, mode="w:") as writer:
        content = b"forbidden"
        item = tarfile.TarInfo("../escaped")
        item.size = len(content)
        writer.addfile(item, io.BytesIO(content))
    monkeypatch.setattr(benchmark.subprocess, "run", lambda *_a, **_kw: SimpleNamespace(returncode=0, stdout=archive.getvalue()))
    with pytest.raises(ValueError, match="unsafe"):
        benchmark.extract_snapshot(tmp_path, benchmark.ORIGINAL_COMMIT, tmp_path / "snapshot")
    assert not (tmp_path / "escaped").exists()


def test_context_policy_excludes_private_sources_and_preserves_quote_hashes():
    evidence = packet()
    private = dict(evidence["evidence"][0], evidence_id="E_PRIVATE", url="http://10.1.2.3/secret")
    evidence["evidence"].append(private)
    evidence["packet_id"] = evidence_audit.packet_id(evidence)
    context, metrics = benchmark.bounded_context(evidence, evidence_audit, _public_url)
    assert len(context["evidence"]) == 1
    assert metrics["omitted_entries"] == 1
    assert metrics["context_chars"] <= benchmark.CONTEXT_POLICY["max_context_chars"]
    assert "10.1.2.3" not in json.dumps(context)


def test_saved_public_report_excludes_config_and_private_rows():
    raw = {"items": [{"url": "https://example.org/public", "body": "Primary source text"},
                     {"url": "file:///private/secret", "body": "DUMMY_PRIVATE"}],
           "config": {"api_key": "DUMMY_SECRET"}, "usage": {"calls": 2}}
    cleaned = benchmark.public_report(raw, _public_url)
    assert cleaned["items"] == [{"url": "https://example.org/public", "body": "Primary source text"}]
    assert cleaned["usage"] == {"calls": 2}
    assert "DUMMY" not in json.dumps(cleaned)


@pytest.mark.parametrize("sources", ["reddit,hackernews,github", "reddit,web"])
def test_retrieval_arm_records_one_attempt_and_never_inherits_credentials(tmp_path, monkeypatch, sources):
    captured = []
    expected = packet()
    monkeypatch.setenv("OPENAI_API_KEY", "DUMMY_PARENT_KEY")
    def run(command, **kwargs):
        captured.append((command, kwargs))
        return subproc.SubprocResult(0, "{}", "safe diagnostic")
    runtime = SimpleNamespace(_ENGINE_WRAPPER="engine wrapper", _child_environment=research_agent._child_environment,
                              subproc=SimpleNamespace(run_with_timeout=run))
    schema = SimpleNamespace(report_from_dict=lambda raw: raw, without_sources=lambda raw, _: raw, to_dict=lambda raw: raw)
    audit = SimpleNamespace(build_packet=lambda _: expected, _evidence_index=evidence_audit._evidence_index)
    manifest = benchmark.build_manifest(arguments(tmp_path, "--retrieval-only", "--search", sources), [{"case_id": "T1", "topic": "--publish $(no shell)"}])
    result = benchmark.run_retrieval_arm(runtime, audit, schema, _public_url, scripts=tmp_path,
        case=manifest["public_cases"][0], arm="original", manifest=manifest, destination=tmp_path / "arm")
    command, options = captured[0]
    assert command[-2:] == ["--", "--publish $(no shell)"]
    assert "--as-of" in command and "2026-12-06" in command
    assert "--no-research-persistence" in command and "--no-browser-cookies" in command
    assert "DUMMY_PARENT_KEY" not in json.dumps(options["env"])
    assert json.loads(options["input_text"])["subqueries"][0]["sources"] == manifest["sources"]
    assert ("--web-backend=keyless" in command) == ("grounding" in manifest["sources"])
    assert result["status"] == "ok" and result["model_calls_attempted"] == 0
    assert result["external_transmitted_bytes"] is None
    assert (tmp_path / "arm" / "fetched-context.json").is_file()


def test_engine_failure_counts_attempt_and_scrubs_error_values(tmp_path):
    def fail(*_a, **_kw):
        raise RuntimeError("DUMMY_PROVIDER_SECRET")
    runtime = SimpleNamespace(_ENGINE_WRAPPER="engine", _child_environment=lambda *_a, **_kw: {},
                              subproc=SimpleNamespace(run_with_timeout=fail))
    manifest = benchmark.build_manifest(arguments(tmp_path, "--retrieval-only"), [{"case_id": "T1", "topic": "topic"}])
    result = benchmark.run_retrieval_arm(runtime, None, None, None, scripts=tmp_path,
        case=manifest["public_cases"][0], arm="original", manifest=manifest, destination=tmp_path / "arm")
    assert result["attempted"] is True and result["status"] == "error"
    assert result["error_type"] == "RuntimeError"
    assert "DUMMY_PROVIDER_SECRET" not in json.dumps(result)


def test_execute_retrieval_alternates_order_and_reports_unmeasured_semantics(tmp_path, monkeypatch):
    manifest = benchmark.build_manifest(arguments(tmp_path, "--retrieval-only"), [
        {"case_id": "T1", "topic": "one"}, {"case_id": "T2", "topic": "two"}])
    monkeypatch.setattr(benchmark, "extract_snapshot", lambda *_a: tmp_path / "scripts")
    monkeypatch.setattr(benchmark, "_load_runtime", lambda *_a: (None, None, None, None))
    calls = []
    def arm(*_a, **kwargs):
        calls.append((kwargs["case"]["case_id"], kwargs["arm"]))
        return {"status": "ok"}
    monkeypatch.setattr(benchmark, "run_retrieval_arm", arm)
    result = benchmark.execute_retrieval(manifest, tmp_path / "results")
    assert calls == [("T1", "original"), ("T1", "adaptive"), ("T2", "adaptive"), ("T2", "original")]
    assert result["summary"]["semantic_accuracy"] == "not_measured"
    assert result["summary"]["model_calls"] == 0
    with pytest.raises(ValueError, match="fresh"):
        benchmark.execute_retrieval(manifest, tmp_path / "results")
