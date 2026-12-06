"""Bounded hosted callbacks, public source packets, and original-arm semantics."""
import importlib.util
import json
import time
from copy import deepcopy
from pathlib import Path

import pytest

import evidence_audit
from lib.research_controller import ResearchController, ResearchLimits, _public_url
from tests.test_adaptive_research import packet


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("hosted_benchmark_bridge", ROOT / "examples/benchmark_chatgpt_bridge.py")
bridge = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bridge)


def test_file_callback_preserves_payload_and_records_unknown_hosted_cost(tmp_path):
    now = [0.0]
    def deliver(_seconds):
        request = next(tmp_path.glob("*.request.json"))
        payload = json.loads(request.read_text())
        assert payload["payload"] == {"claim": "untrusted input"}
        assert "untrusted" in payload["trusted_instruction"]
        bridge.ACQUISITION._write_json(Path(payload["response_file"]),
                                      {"verdict": "insufficient_evidence", "reason": "No evidence supplied"})
        now[0] += 0.01
    model = bridge.FileModelBridge(tmp_path, {"judge": "Return a typed verdict"}, deadline=10,
                                  clock=lambda: now[0], sleeper=deliver)
    assert model("judge", {"claim": "untrusted input"}, timeout_s=2)["verdict"] == "insufficient_evidence"
    assert model.events[0]["status"] == "ok"
    assert model.events[0]["payload_utf8_bytes"] > 0
    assert model.measurements()["hosted_model_callbacks_succeeded"] == 1
    assert model.measurements()["hosted_inference_cost_usd"] is None
    assert model.measurements()["hosted_inference_tokens"] is None
    assert model.measurements()["direct_model_api_charge_usd"] == 0


def test_callback_timeout_is_bounded_and_attempt_count_retained(tmp_path):
    now = [0.0]
    def sleep(seconds):
        now[0] += seconds
    model = bridge.FileModelBridge(tmp_path, {"plan": "Plan"}, deadline=0.2,
                                  clock=lambda: now[0], sleeper=sleep)
    with pytest.raises(TimeoutError):
        model("plan", {"topic": "Public topic"}, timeout_s=100)
    assert now[0] <= 0.201
    assert model.events[0]["status"] == "error"
    assert model.measurements()["hosted_model_callbacks_attempted"] == 1


def test_malformed_hosted_response_fails_closed_without_echoing_contents(tmp_path):
    def deliver(_seconds):
        response = tmp_path / "0001.judge.response.json"
        response.write_text(json.dumps({"verdict": "verified", "reason": "DUMMY_PRIVATE_VALUE"}))
    model = bridge.FileModelBridge(tmp_path, {"judge": "Judge"}, deadline=time.monotonic()+5, sleeper=deliver)
    with pytest.raises(ValueError) as caught:
        model("judge", {}, timeout_s=1)
    assert "DUMMY_PRIVATE_VALUE" not in str(caught.value)


def test_semantic_and_hosted_search_attempts_have_separate_counters(tmp_path):
    def deliver(_seconds):
        request = next(path for path in tmp_path.glob("*.request.json")
                       if not Path(json.loads(path.read_text())["response_file"]).exists())
        row = json.loads(request.read_text())
        bridge.ACQUISITION._write_json(Path(row["response_file"]), {"evidence": []})
    model = bridge.FileModelBridge(tmp_path, {}, deadline=time.monotonic()+5, sleeper=deliver)
    model("web_search", {"query": "Public query"}, timeout_s=1)
    measurements = model.measurements()
    assert measurements["hosted_web_callbacks_attempted"] == 1
    assert measurements["hosted_model_callbacks_attempted"] == 0


def _callback_fixture(tmp_path, **kwargs):
    now = [0.0]
    def deliver(_seconds):
        request = next(path for path in tmp_path.glob("*.request.json")
                       if not Path(json.loads(path.read_text())["response_file"]).exists())
        row = json.loads(request.read_text())
        assert row["max_model_calls"] == kwargs.get("max_model_calls", 24)
        bridge.ACQUISITION._write_json(Path(row["response_file"]),
                                      {"verdict": "insufficient_evidence", "reason": "No evidence supplied"})
        now[0] += 0.01
    return bridge.FileModelBridge(tmp_path, {"judge": "Judge"}, deadline=20,
                                  clock=lambda: now[0], sleeper=deliver, **kwargs)


def test_default_budget_allows_fifteen_semantic_callbacks(tmp_path):
    model = _callback_fixture(tmp_path)
    for _ in range(1 + 2 + 2 * 6):
        model("judge", {}, timeout_s=1)
    assert model.measurements()["hosted_model_callback_limit"] == 24
    assert model.measurements()["hosted_model_callbacks_succeeded"] == 15


def test_explicit_twelve_budget_stops_before_extra_request(tmp_path):
    model = _callback_fixture(tmp_path, max_model_calls=12)
    for _ in range(12):
        model("judge", {}, timeout_s=1)
    with pytest.raises(RuntimeError, match="budget exhausted"):
        model("judge", {}, timeout_s=1)
    assert model.measurements()["hosted_model_callbacks_attempted"] == 12
    assert len(list(tmp_path.glob("*.request.json"))) == 12


def _cli_args():
    return ["--topics-json", "public.json", "--case-id", "T1", "--arm", "adaptive",
            "--commit", bridge.CONTROLLER_COMMIT, "--output-dir", "fresh"]


def test_cli_model_call_budget_default_and_override():
    assert bridge.build_parser().parse_args(_cli_args()).max_model_calls == 24
    assert bridge.build_parser().parse_args(_cli_args() + ["--max-model-calls", "12"]).max_model_calls == 12


@pytest.mark.parametrize("limit", ["0", "-1", "25", "1.5"])
def test_cli_rejects_out_of_range_model_call_budget(limit):
    with pytest.raises(SystemExit):
        bridge.build_parser().parse_args(_cli_args() + ["--max-model-calls", limit])


@pytest.mark.parametrize("stage,response", [
    ("plan", {"questions": [{"question": "A", "query": "Q"}]*3}),
    ("extract", {"claims": [], "follow_up_queries": [], "verified": True}),
    ("judge", {"verdict": "supported", "reason": ""}),
    ("web_search", {"evidence": [{"url": "https://example.org", "title": "T", "excerpt": "x"*4001, "published_at": None}]}),
])
def test_response_contracts_enforce_limits(stage, response):
    with pytest.raises(ValueError):
        bridge.validate_response(stage, response)


def test_hosted_web_packet_rejects_private_urls_and_does_not_infer_dates():
    response = {"evidence": [
        {"url": "https://example.org/public", "title": "Observed", "excerpt": "Exact source words", "published_at": None},
        {"url": "http://127.0.0.1/secret", "title": "Private", "excerpt": "DUMMY_PRIVATE", "published_at": None},
    ]}
    result = bridge.web_packet(response, "Public query", evidence_audit, _public_url, {"from": "2026-11-06", "to": "2026-12-06"})
    assert len(result["evidence"]) == 1
    assert result["evidence"][0]["published_at"] is None
    assert result["evidence"][0]["text_basis"] == "hosted_web_observation"
    evidence_audit._evidence_index(result)


def test_packet_merge_keeps_content_versions_and_exact_quote_integrity():
    first = packet()
    second = bridge.web_packet({"evidence": [{"url": first["evidence"][0]["url"], "title": "Other version",
        "excerpt": "A different observed version", "published_at": None}]}, "query", evidence_audit, _public_url, first["window"])
    merged = bridge.merge_packets([first, first, second], "query", evidence_audit, _public_url)
    assert len(merged["evidence"]) == 2
    assert len({row["evidence_id"] for row in merged["evidence"]}) == 2
    assert all(row["origin"]["packet_id"] in {first["packet_id"], second["packet_id"]} for row in merged["evidence"])
    evidence_audit._evidence_index(merged)


def test_baseline_has_one_extract_and_no_semantic_judge():
    evidence = packet()
    class Search:
        events = []
        def __call__(self, query, *, timeout_s):
            self.events.append({"query": query})
            return deepcopy(evidence)
    class Reader:
        events = []
        def __call__(self, row, *, timeout_s):
            self.events.append({"url": row["url"], "status": "error"})
            raise RuntimeError("Fixture page is unavailable")
    class Model:
        events = []
        def __call__(self, stage, payload, *, timeout_s):
            assert stage == "extract"
            self.events.append({"stage": stage})
            row = payload["evidence"][0]
            return {"claims": [{"question_id": "Q1", "text": "Fixture claim", "citations": [
                {"evidence_id": row["evidence_id"], "quote": row["excerpt"]}]}], "follow_up_queries": []}
    result = bridge.run_baseline("Public topic", Search(), Model(), Reader(), evidence_audit,
                                ResearchController, ResearchLimits(), time.monotonic()+10)
    assert result["claims"][0]["verdict"] == "unassessed"
    assert result["citation_audit"]["structural_status"] == "valid"
    assert result["metrics"]["model_calls"] == 1
    assert "Semantic support is unassessed" in bridge.findings_markdown(result, True)


def test_adaptive_findings_export_does_not_promote_unresolved_claims():
    evidence = packet()
    row = evidence["evidence"][0]
    result = {"topic": "Public", "evidence_packet": evidence, "claims": [
        {"text": "Supported finding", "structural_status": "valid", "verdict": "supported",
         "citations": [{"evidence_id": row["evidence_id"], "quote": row["excerpt"]}]},
        {"text": "Unresolved finding", "structural_status": "valid", "verdict": "insufficient_evidence", "citations": []},
    ]}
    text = bridge.findings_markdown(result, False)
    assert "Supported finding" in text and "Unresolved finding" not in text


def test_page_recorder_preserves_structured_reader_text_and_cache(tmp_path):
    recorder = bridge.PageRecorder(lambda *_a, **_kw: {"text": "Exact public source text", "cached_snapshot": True},
                                   tmp_path, time.monotonic()+10)
    result = recorder({"url": "https://example.org/public"}, timeout_s=5)
    assert result == {"text": "Exact public source text", "cached_snapshot": True}
    assert recorder.events[0]["status"] == "ok"
    assert recorder.events[0]["cached_snapshot"] is True
    assert json.loads((tmp_path / "page-01.json").read_text())["text"] == result["text"]


def test_baseline_rejects_quote_absent_from_actual_bounded_extraction_payload():
    evidence = packet()
    full = evidence["evidence"][0]
    class Search:
        events = []
        def __call__(self, *_a, **_kw):
            self.events.append({})
            return deepcopy(evidence)
    class Reader:
        events = []
        def __call__(self, *_a, **_kw):
            self.events.append({})
            raise RuntimeError("Unavailable fixture")
    class Model:
        events = []
        def __call__(self, stage, payload, **_kw):
            self.events.append({"stage": stage})
            return {"claims": [{"question_id": "Q1", "text": "Remembered text", "citations": [
                {"evidence_id": full["evidence_id"], "quote": full["excerpt"]}]}], "follow_up_queries": []}
    class Fitter:
        def __init__(self, *_a, **_kw):
            pass
        def _fit_payload(self, _stage, payload):
            payload["evidence"] = []
            return payload
    result = bridge.run_baseline("Public", Search(), Model(), Reader(), evidence_audit,
                                Fitter, ResearchLimits(), time.monotonic()+10)
    assert result["claims"][0]["structural_status"] == "invalid"
    assert "citation_not_in_extraction_context" in result["claims"][0]["issues"]


def test_bridge_refuses_gold_inbox_before_access(tmp_path):
    with pytest.raises(ValueError):
        bridge.FileModelBridge(tmp_path / "gold", {}, deadline=time.monotonic()+10)
