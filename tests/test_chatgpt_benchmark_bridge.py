"""Bounded hosted callbacks, public source packets, and original-arm semantics."""
import importlib.util
import json
import time
from types import SimpleNamespace
from threading import Event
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


def test_cli_judgment_mode_and_page_read_limits():
    defaults = bridge.build_parser().parse_args(_cli_args())
    assert (defaults.judgment_mode, defaults.max_page_reads) == ("batch", 6)
    custom = bridge.build_parser().parse_args(_cli_args() + ["--judgment-mode", "individual", "--max-page-reads", "0"])
    assert (custom.judgment_mode, custom.max_page_reads) == ("individual", 0)
    assert defaults.planning_mode == "model"
    assert (defaults.coverage_mode, defaults.retrieval_mode) == ("off", "serial")
    assert defaults.query_policy == "legacy"
    assert bridge.build_parser().parse_args(_cli_args() + ["--query-policy", "preserve"]).query_policy == "preserve"
    assert bridge.build_parser().parse_args(_cli_args() + ["--planning-mode", "direct"]).planning_mode == "direct"


@pytest.mark.parametrize("flags", [
    ["--arm", "original", "--coverage-mode", "facets"],
    ["--arm", "original", "--retrieval-mode", "concurrent"],
    ["--arm", "original", "--query-policy", "preserve"],
    ["--coverage-mode", "facets", "--judgment-mode", "individual"],
])
def test_experimental_modes_reject_incompatible_runs_before_reading_inputs(flags, monkeypatch):
    monkeypatch.setattr(bridge.ACQUISITION, "load_cases", lambda _p: pytest.fail("Read inputs before rejecting modes"))
    with pytest.raises(ValueError):
        bridge.run(bridge.build_parser().parse_args(_cli_args() + flags))


def _coverage_payload_response():
    payload = {"coverage_mode": "facets", "claims": [{"claim_id": "C0001"}],
               "questions": [{"question_id": "Q1"}, {"question_id": "Q2"}]}
    response = {"judgments": [{"claim_id": "C0001", "verdict": "supported", "reason": "Source supports claim"}],
                "coverage": [{"question_id": "Q1", "status": "complete", "missing_aspects": [], "reason": "All requested facets addressed"},
                             {"question_id": "Q2", "status": "incomplete", "missing_aspects": ["Requested configuration default"], "reason": "Default not stated"}]}
    return payload, response


def test_facets_coverage_is_required_and_legacy_schema_remains_exact():
    payload, response = _coverage_payload_response()
    assert bridge.validate_response("judge_batch", response, payload) is response
    with pytest.raises(ValueError):
        bridge.validate_response("judge_batch", {"judgments": response["judgments"]}, payload)
    with pytest.raises(ValueError):
        bridge.validate_response("judge_batch", response, {"claims": payload["claims"]})


@pytest.mark.parametrize("change", ["missing", "duplicate", "unknown", "complete_gap", "empty_gap", "untyped", "extra", "oversize"])
def test_facets_coverage_rejects_missing_ids_and_inconsistent_status(change):
    payload, response = _coverage_payload_response()
    rows = response["coverage"]
    if change == "missing":
        rows.pop()
    elif change == "duplicate":
        rows[1]["question_id"] = "Q1"
    elif change == "unknown":
        rows[1]["question_id"] = "Q3"
    elif change == "complete_gap":
        rows[0]["missing_aspects"] = ["Unexpected gap"]
    elif change == "empty_gap":
        rows[1]["missing_aspects"] = []
    elif change == "untyped":
        rows[1]["status"] = ["incomplete"]
    elif change == "extra":
        rows[1]["confidence"] = 1
    else:
        rows[1]["missing_aspects"] = ["x" * 501]
    with pytest.raises(ValueError):
        bridge.validate_response("judge_batch", response, payload)


@pytest.mark.parametrize("coverage", ["missing", None, {}, [],
    [{"question_id": "Q1", "status": "complete", "missing_aspects": ["Contradictory gap"], "reason": "Invalid complete result"}],
    [{"question_id": "Q999", "status": "complete", "missing_aspects": [], "reason": "Unknown question"}],
])
def test_file_bridge_preserves_independent_verdicts_but_controller_rejects_bad_coverage(tmp_path, coverage):
    source = packet()
    def deliver(_seconds):
        request = next(path for path in tmp_path.glob("*.request.json")
                       if not Path(json.loads(path.read_text())["response_file"]).exists())
        value = json.loads(request.read_text())
        payload = value["payload"]
        if value["stage"] == "extract":
            row = payload["evidence"][0]
            response = {"claims": [{"question_id": "Q1", "text": "The synthetic experiment reduced latency.",
                "citations": [{"evidence_id": row["evidence_id"], "quote": row["excerpt"]}]}], "follow_up_queries": []}
        else:
            assert value["stage"] == "judge_batch"
            response = {"judgments": [{"claim_id": row["claim_id"], "verdict": "supported", "reason": "The quote supports this independent fact"}
                                     for row in payload["claims"]]}
            if coverage != "missing":
                response["coverage"] = coverage
        bridge.ACQUISITION._write_json(Path(value["response_file"]), response)
    model = bridge.FileModelBridge(tmp_path, {"extract": "Extract cited facts", "judge_batch": "Judge facts and coverage"},
        deadline=time.monotonic()+10, max_model_calls=2, sleeper=deliver)
    report = ResearchController(lambda *_a, **_kw: deepcopy(source), model,
        judgment_mode="batch", planning_mode="direct", coverage_mode="facets",
        limits=ResearchLimits(max_rounds=1, max_model_calls=2, max_documents=0)).run("Investigate the synthetic experiment and identify whether accuracy was measured.")
    assert report["claims"][0]["verdict"] == "supported"
    assert report["stop_reason"] != "coverage_complete"
    assert report["questions"][0]["coverage_validation"] == "invalid"
    assert report["questions"][0]["status"] == "unresolved"
    assert any(event["status"] == "invalid_coverage" for event in report["history"][0]["model_events"])
    assert len(model.events) == report["metrics"]["model_calls"] == 2
    assert model.events[-1]["status"] == "ok"
    assert model.events[-1]["coverage_validation"] == "invalid"
    assert model.events[-1]["response_validation"] == "partial"
    assert model.measurements()["hosted_coverage_validation_failures"] == 1


@pytest.mark.parametrize("claim_error", ["unknown_id", "missing_claim", "bad_verdict", "extra_field"])
def test_bad_coverage_does_not_bypass_strict_claim_or_response_fields(tmp_path, claim_error):
    payload, response = _coverage_payload_response()
    response.pop("coverage")
    if claim_error == "unknown_id":
        response["judgments"][0]["claim_id"] = "C9999"
    elif claim_error == "missing_claim":
        response["judgments"] = []
    elif claim_error == "bad_verdict":
        response["judgments"][0]["verdict"] = "verified"
    else:
        response["approved"] = True
    def deliver(_seconds):
        bridge.ACQUISITION._write_json(tmp_path / "0001.judge_batch.response.json", response)
    model = bridge.FileModelBridge(tmp_path, {"judge_batch": "Judge facts and coverage"},
        deadline=time.monotonic()+5, sleeper=deliver)
    with pytest.raises(ValueError):
        model("judge_batch", payload, timeout_s=1)
    assert model.events[0]["status"] == "error"
    assert "response_validation" not in model.events[0]
    assert model.measurements()["hosted_coverage_validation_failures"] == 0
    assert model.measurements()["hosted_model_callbacks_attempted"] == 1


@pytest.mark.parametrize("limit", ["-1", "7", "1.5"])
def test_cli_rejects_invalid_page_read_limits(limit):
    with pytest.raises(SystemExit):
        bridge.build_parser().parse_args(_cli_args() + ["--max-page-reads", limit])


def test_zero_page_budget_never_calls_reader(tmp_path):
    def forbidden(*_args, **_kwargs):
        pytest.fail("Zero page budget called the reader")
    recorder = bridge.PageRecorder(forbidden, tmp_path, time.monotonic()+10, max_reads=0)
    with pytest.raises(TimeoutError):
        recorder({"url": "https://example.org"}, timeout_s=1)
    assert recorder.events == []


def test_batch_judgments_validate_complete_ids_and_typed_verdicts():
    payload = {"claims": [{"claim_id": "C0001"}, {"claim_id": "C0002"}]}
    response = {"judgments": [
        {"claim_id": "C0002", "verdict": "contradicted", "reason": "Conflicting source text"},
        {"claim_id": "C0001", "verdict": "supported", "reason": "Source supports claim"},
    ]}
    assert bridge.validate_response("judge_batch", response, payload) is response


def _grouped_extraction(facts=2):
    return {"claims": [{"question_id": "Q1", "facts": [
        {"text": f"Synthetic unit {i}.", "citations": [{"evidence_id": "E0001", "quote": "Exact synthetic source words"}]}
        for i in range(facts)]}], "follow_up_queries": []}


def test_grouped_extraction_preserves_six_by_six_envelope_and_legacy_shape():
    response = _grouped_extraction(6)
    response["claims"] *= 6
    assert bridge.validate_response("extract", response, {"judgment_mode": "batch"}) is response
    legacy = {"claims": [{"question_id": "Q1", "text": "Synthetic legacy claim", "citations": []}], "follow_up_queries": []}
    assert bridge.validate_response("extract", legacy) is legacy


@pytest.mark.parametrize("payload", [None, {}, {"judgment_mode": "individual"}])
def test_grouped_extraction_requires_explicit_batch_mode(payload):
    with pytest.raises(ValueError, match="fact group"):
        bridge.validate_response("extract", _grouped_extraction(), payload)


@pytest.mark.parametrize("mutation", [
    lambda r: r["claims"][0].update(text="No hybrid shape"),
    lambda r: r["claims"][0].update(facts=[]),
    lambda r: r["claims"][0].update(facts=r["claims"][0]["facts"]*4),
    lambda r: r["claims"][0]["facts"][0].update(verdict="supported"),
    lambda r: r["claims"][0]["facts"][0].update(citations=[]),
    lambda r: r["claims"][0]["facts"][0].update(citations=r["claims"][0]["facts"][0]["citations"]*5),
    lambda r: [f.update(text="x"*1001) for f in r["claims"][0]["facts"]],
    lambda r: r["claims"][0]["facts"][0]["citations"][0].update(quote="x"*4001),
])
def test_grouped_extraction_rejects_malformed_or_oversized_group(mutation):
    response = _grouped_extraction()
    mutation(response)
    with pytest.raises(ValueError):
        bridge.validate_response("extract", response, {"judgment_mode": "batch"})


def test_grouped_extraction_caps_distinct_pairs_across_all_facts():
    response = _grouped_extraction(5)
    for i, fact in enumerate(response["claims"][0]["facts"]):
        fact["citations"][0]["quote"] = f"Distinct exact quote {i}"
    with pytest.raises(ValueError, match="distinct citation envelope"):
        bridge.validate_response("extract", response, {"judgment_mode": "batch"})


def test_batch_judgment_accepts_all_thirty_six_preassigned_ids_but_not_more():
    claims = [{"claim_id": f"C{i:04d}"} for i in range(1, 37)]
    response = {"judgments": [{**row, "verdict": "insufficient_evidence", "reason": "Synthetic unit lacks context"} for row in claims]}
    assert bridge.validate_response("judge_batch", response, {"claims": claims}) is response
    claims.append({"claim_id": "C0037"})
    with pytest.raises(ValueError):
        bridge.validate_response("judge_batch", response, {"claims": claims})


def test_hosted_atomic_prompt_resolver_and_batch_bounds_do_not_use_legacy_six_claim_cap(tmp_path):
    import research_agent
    def deliver(_seconds):
        request = next(p for p in tmp_path.glob("*.request.json")
                       if not Path(json.loads(p.read_text())["response_file"]).exists())
        row = json.loads(request.read_text())
        if row["stage"] == "extract":
            assert '"facts"' in row["trusted_instruction"]
            response = _grouped_extraction()
        else:
            assert "at most 36" in row["trusted_instruction"]
            assert "six claims" not in row["trusted_instruction"]
            response = {"judgments": [{"claim_id": "C0001", "verdict": "insufficient_evidence", "reason": "Synthetic fixture"}]}
        bridge.ACQUISITION._write_json(Path(row["response_file"]), response)
    model = bridge.FileModelBridge(tmp_path, research_agent._STAGE_INSTRUCTIONS,
        instruction_resolver=research_agent.stage_instruction, deadline=time.monotonic()+5, sleeper=deliver)
    model("extract", {"judgment_mode": "batch"}, timeout_s=1)
    model("judge_batch", {"claims": [{"claim_id": "C0001"}]}, timeout_s=1)
    assert model.measurements()["hosted_model_callbacks_succeeded"] == 2


def test_original_companion_without_resolver_keeps_legacy_instruction(tmp_path):
    def deliver(_seconds):
        request = json.loads((tmp_path / "0001.extract.request.json").read_text())
        assert "LEGACY_EXTRACTION" in request["trusted_instruction"]
        assert '"facts"' not in request["trusted_instruction"]
        bridge.ACQUISITION._write_json(Path(request["response_file"]), {"claims": [], "follow_up_queries": []})
    model = bridge.FileModelBridge(tmp_path, {"extract": "LEGACY_EXTRACTION"},
                                   deadline=time.monotonic()+5, sleeper=deliver)
    model("extract", {"topic": "Synthetic original topic"}, timeout_s=1)


def test_hosted_compact_payload_is_measured_as_sent_and_output_stays_inline(tmp_path):
    import research_agent
    pair = {"evidence_id": "E0001", "quote": "Exact synthetic source words."}
    payload = {"judgment_mode": "batch", "previous_claims": [
        {"claim_id": "C0001", "question_id": "Q1", "text": "Synthetic prior fact", "citation_refs": ["R0001"]}],
        "citation_table": [{"citation_id": "R0001", **pair}]}
    response = {"claims": [{"question_id": "Q1", "facts": [
        {"text": "Synthetic current fact", "citations": [pair]}]}], "follow_up_queries": []}
    def deliver(_seconds):
        request = json.loads((tmp_path / "0001.extract.request.json").read_text())
        assert request["payload"] == payload
        assert research_agent._CITATION_TABLE_INSTRUCTION in request["trusted_instruction"]
        bridge.ACQUISITION._write_json(Path(request["response_file"]), response)
    model = bridge.FileModelBridge(tmp_path, research_agent._STAGE_INSTRUCTIONS,
        instruction_resolver=research_agent.stage_instruction, deadline=time.monotonic()+5, sleeper=deliver)
    assert model("extract", payload, timeout_s=1) == response
    assert len(model.events) == 1
    assert model.events[0]["payload_utf8_bytes"] == len(bridge.ACQUISITION._json(payload).encode("utf-8"))


@pytest.mark.parametrize("response", [
    {"claims": [{"question_id": "Q1", "facts": [{"text": "Fact", "citation_refs": ["R0001"]}]}], "follow_up_queries": []},
    {"claims": [], "follow_up_queries": [], "citation_table": []},
])
def test_extractor_cannot_create_aliases_or_return_reference_only_citations(response):
    with pytest.raises(ValueError):
        bridge.validate_response("extract", response, {"judgment_mode": "batch", "citation_table": []})


def test_original_direct_planning_is_rejected_before_inputs_or_retrieval(monkeypatch):
    monkeypatch.setattr(bridge.ACQUISITION, "load_cases", lambda *_: pytest.fail("Original direct arm read inputs"))
    args = bridge.build_parser().parse_args(_cli_args() + ["--arm", "original", "--planning-mode", "direct"])
    with pytest.raises(ValueError, match="Original one-pass"):
        bridge.run(args)


@pytest.mark.parametrize("judgments", [
    [],
    [{"claim_id": "C0001", "verdict": "supported", "reason": "Missing second claim"}],
    [{"claim_id": "C0001", "verdict": "supported", "reason": "Duplicate"}]*2,
    [{"claim_id": "unknown", "verdict": "supported", "reason": "Unknown"}],
    [{"claim_id": "C0001", "verdict": "verified", "reason": "Invalid verdict"}],
    [{"claim_id": "C0001", "verdict": "supported", "reason": "", "confidence": 1}],
])
def test_batch_judgments_fail_closed_on_missing_duplicate_unknown_or_malformed_rows(judgments):
    with pytest.raises(ValueError):
        bridge.validate_response("judge_batch", {"judgments": judgments},
                                 {"claims": [{"claim_id": "C0001"}, {"claim_id": "C0002"}]})


def test_file_callback_batch_schema_uses_request_claim_ids(tmp_path):
    def deliver(_seconds):
        bridge.ACQUISITION._write_json(tmp_path / "0001.judge_batch.response.json",
            {"judgments": [{"claim_id": "C0002", "verdict": "supported", "reason": "Wrong claim"}]})
    model = bridge.FileModelBridge(tmp_path, {"judge_batch": "Return one verdict per claim"},
                                   deadline=time.monotonic()+5, sleeper=deliver)
    with pytest.raises(ValueError, match="every requested claim"):
        model("judge_batch", {"claims": [{"claim_id": "C0001"}]}, timeout_s=1)
    assert model.events[0]["status"] == "error"


@pytest.mark.parametrize("mode", ["batch", "individual"])
@pytest.mark.parametrize("planning_mode", ["model", "direct"])
@pytest.mark.parametrize("experimental", [False, True])
def test_run_passes_mode_and_shared_budgets_without_live_adapters(tmp_path, monkeypatch, mode, planning_mode, experimental):
    from types import SimpleNamespace
    import lib.research_controller as core
    observed = {}
    class Controller:
        def __init__(self, *_args, **kwargs):
            observed.update(kwargs)
        def run(self, topic):
            return {"topic": topic, "stop_reason": "fixture_complete", "metrics": {},
                    "evidence_packet": packet(), "claims": []}
    class Model:
        events = []
        def __init__(self, *_args, **kwargs):
            observed["bridge_model_limit"] = kwargs["max_model_calls"]
        def measurements(self):
            return {}
    class Search:
        events = []
        def __init__(self, *_args, **kwargs):
            observed["search_query_policy"] = kwargs["query_policy"]
        def search_many(self, *_args, **_kwargs):
            pytest.fail("Fixture controller must not run retrieval")
    def forbidden_reader(*_args, **_kwargs):
        pytest.fail("Zero page budget initialized live reader")
    runtime = SimpleNamespace(_STAGE_INSTRUCTIONS={"judge_batch": "Batch judgments"}, KeylessPageReader=forbidden_reader,
        stage_instruction=lambda *_a: "Fixture", _CITATION_TABLE_INSTRUCTION="Fixture")
    monkeypatch.setattr(bridge.ACQUISITION, "load_cases", lambda _p: [{"case_id": "T1", "topic": "Public topic"}])
    monkeypatch.setattr(bridge.ACQUISITION, "extract_snapshot", lambda *_a: tmp_path / "snapshot")
    monkeypatch.setattr(bridge.ACQUISITION, "_load_runtime", lambda _p: (runtime, evidence_audit, None, _public_url))
    monkeypatch.setattr(bridge, "FileModelBridge", Model)
    monkeypatch.setattr(bridge, "SearchRecorder", Search)
    monkeypatch.setattr(core, "ResearchController", Controller)
    monkeypatch.setattr(core, "render_markdown", lambda _r: "Fixture")
    extra = (["--retrieval-mode", "concurrent", "--query-policy", "preserve"] if experimental else [])
    if experimental and mode == "batch":
        extra += ["--coverage-mode", "facets"]
    args = bridge.build_parser().parse_args(_cli_args() + ["--output-dir", str(tmp_path / "result"),
        "--judgment-mode", mode, "--planning-mode", planning_mode, "--max-page-reads", "0", "--max-model-calls", "12"] + extra)
    report = bridge.run(args)
    assert observed["judgment_mode"] == mode
    if planning_mode == "direct":
        assert observed["planning_mode"] == "direct"
    else:
        assert "planning_mode" not in observed  # Old pinned model-planning constructors remain compatible.
    assert observed["limits"].max_documents == 0
    assert ("search_many" in observed) is experimental
    assert ("coverage_mode" in observed) is (experimental and mode == "batch")
    assert report["benchmark_protocol"]["retrieval_mode"] == report["metrics"]["retrieval_mode"] == args.retrieval_mode
    assert report["benchmark_protocol"]["coverage_mode"] == report["metrics"]["coverage_mode"] == args.coverage_mode
    assert report["benchmark_protocol"]["query_policy"] == report["metrics"]["query_policy"] == observed["search_query_policy"] == args.query_policy
    assert report["benchmark_protocol"]["acquisition_query_limit_chars"] == (1000 if experimental else 256)
    assert observed["limits"].max_model_calls == observed["bridge_model_limit"] == 12
    assert report["benchmark_protocol"]["judgment_mode"] == report["metrics"]["judgment_mode"] == mode
    assert report["benchmark_protocol"]["page_reads"] == report["metrics"]["page_read_limit"] == 0
    assert report["benchmark_protocol"]["planning_mode"] == report["metrics"]["planning_mode"] == planning_mode
    encoding = "inline_or_lossless_interned_pairs_v1" if mode == "batch" else "inline_pairs"
    assert report["benchmark_protocol"]["citation_encoding"] == report["metrics"]["citation_encoding"] == encoding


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


def _web_batch_payload(count=2):
    return {"queries": [{"query_id": f"QRY{i+1:04d}", "query": f"Public query {i+1}"} for i in range(count)]}


@pytest.mark.parametrize("change", ["missing", "duplicate", "unknown", "oversize", "extra"])
def test_web_batch_validates_exact_membership_and_each_query_evidence_cap(change):
    payload = _web_batch_payload()
    response = {"results": [{"query_id": "QRY0002", "evidence": []}, {"query_id": "QRY0001", "evidence": []}]}
    assert bridge.validate_response("web_search_batch", response, payload) is response
    if change == "missing":
        response["results"].pop()
    elif change == "duplicate":
        response["results"][1]["query_id"] = "QRY0002"
    elif change == "unknown":
        response["results"][1]["query_id"] = "QRY0003"
    elif change == "oversize":
        response["results"][0]["evidence"] = [{"url": "https://example.org", "title": "Fixture", "excerpt": "Observed", "published_at": None}] * 7
    else:
        response["results"][0]["query"] = "Unrequested field"
    with pytest.raises(ValueError):
        bridge.validate_response("web_search_batch", response, payload)


def test_web_batch_counts_logical_queries_and_failed_waits_against_same_four_query_budget(tmp_path):
    now = [0.0]
    def deliver(seconds):
        now[0] += seconds
        request = next(path for path in tmp_path.glob("*.request.json")
                       if not Path(json.loads(path.read_text())["response_file"]).exists())
        value = json.loads(request.read_text())
        assert "two searches, three opened pages, six evidence rows" in value["trusted_instruction"]
        bridge.ACQUISITION._write_json(Path(value["response_file"]),
            {"results": [{"query_id": row["query_id"], "evidence": []} for row in value["payload"]["queries"]]})
    model = bridge.FileModelBridge(tmp_path, {}, deadline=10, clock=lambda: now[0], sleeper=deliver)
    model("web_search_batch", _web_batch_payload(2), timeout_s=1)
    model("web_search_batch", _web_batch_payload(1), timeout_s=1)
    model.sleeper = lambda seconds: now.__setitem__(0, now[0] + seconds)
    with pytest.raises(TimeoutError):
        model("web_search", {"query": "Final query"}, timeout_s=.2)
    with pytest.raises(RuntimeError, match="budget exhausted"):
        model("web_search_batch", _web_batch_payload(1), timeout_s=1)
    measured = model.measurements()
    assert measured["hosted_web_callbacks_attempted"] == 3
    assert measured["hosted_web_queries_attempted"] == 4
    assert measured["hosted_web_queries_succeeded"] == 3
    assert measured["hosted_model_callbacks_attempted"] == 0
    assert model.events[2]["status"] == "error" and model.events[2]["elapsed_ms"] >= 200
    assert len(list(tmp_path.glob("*.request.json"))) == 3


def _search_recorder(tmp_path, model, mode="concurrent", host_web=True):
    return bridge.SearchRecorder(None, evidence_audit, None, _public_url, scripts=tmp_path,
        manifest={"as_of": "2026-12-06", "days": 30, "sources": ["web"]}, case_id="FIXTURE",
        destination=tmp_path / "retrieval", deadline=time.monotonic()+10,
        model_bridge=model, host_web=host_web, retrieval_mode=mode)


@pytest.mark.parametrize("mode", ["serial", "concurrent"])
@pytest.mark.parametrize("policy", ["legacy", "preserve"])
def test_query_policy_reaches_native_engine_and_hosted_search_without_second_shortening(tmp_path, mode, policy):
    import research_agent
    from lib import subproc
    native_queries, hosted_queries = [], []
    initial = "Investigate Nimbus for Teams for a developer. Explain default settings and build requirements. "
    initial += "x" * (1000 - len(initial))
    followup = "Explain platform requirements for multi-process use. Investigate Nimbus transport and its configuration."
    queries = [initial, followup]
    expected = [bridge.ACQUISITION.query_for_topic(query, policy=policy) for query in queries]

    def engine(command, **options):
        plan = json.loads(options["input_text"])["subqueries"][0]
        native_queries.append((command[-1], plan["search_query"], plan["ranking_query"]))
        assert command[-2] == "--"
        assert plan["sources"] == ["grounding"]
        return subproc.SubprocResult(0, "{}", "")

    def hosted(stage, payload, **_options):
        assert (payload["max_queries"], payload["max_opened_pages"]) == (2, 3)
        if stage == "web_search_batch":
            assert (payload["max_queries_total"], payload["max_opened_pages_total"],
                    payload["max_evidence_rows_total"]) == (4, 6, 12)
            hosted_queries.extend(row["query"] for row in payload["queries"])
            return {"results": [{"query_id": row["query_id"], "evidence": []}
                                for row in payload["queries"]]}
        assert stage == "web_search"
        hosted_queries.append(payload["query"])
        return {"evidence": []}

    runtime = SimpleNamespace(_ENGINE_WRAPPER="fixture", _child_environment=research_agent._child_environment,
                              subproc=SimpleNamespace(run_with_timeout=engine))
    audit = SimpleNamespace(_evidence_index=evidence_audit._evidence_index,
                            build_packet=lambda _raw: packet("Authored synthetic public evidence"),
                            packet_id=evidence_audit.packet_id)
    schema = SimpleNamespace(report_from_dict=lambda raw: raw, without_sources=lambda raw, _excluded: raw,
                             to_dict=lambda raw: raw)
    recorder = bridge.SearchRecorder(runtime, audit, schema, _public_url, scripts=tmp_path,
        manifest={"as_of": "2026-12-06", "days": 30, "sources": ["grounding"]}, case_id="SYNTHETIC",
        destination=tmp_path / "retrieval", deadline=time.monotonic()+10, model_bridge=hosted,
        host_web=True, retrieval_mode=mode, query_policy=policy)
    results = recorder.search_many(queries, timeout_s=5)
    assert len(results) == len(recorder.events) == 2
    assert sorted(native_queries) == sorted((actual, actual, original) for actual, original in zip(expected, queries))
    assert hosted_queries == expected
    assert [event["search_query"] for event in recorder.events] == expected
    assert all(event["query_policy"] == recorder.manifest["query_policy"] == policy for event in recorder.events)
    assert all(event["retrieval_calls_attempted"] == event["retrieval_calls_succeeded"] == 1 for event in recorder.events)
    for index, query in enumerate(expected, start=1):
        event = json.loads((tmp_path / "retrieval" / f"search-{index:02d}" / "measurement.json").read_text())
        assert (event["search_query"], event["query_policy"]) == (query, policy)


def test_concurrent_retrieval_overlaps_all_native_queries_and_hosted_work_with_stable_packet_order(tmp_path, monkeypatch):
    started = {query: Event() for query in ("Public alpha", "Public beta")}
    hosted_started = Event()
    calls = []
    def native(*_a, case, manifest, destination, **_kw):
        query = case["topic"]
        started[query].set()
        assert hosted_started.wait(2), "Hosted work did not overlap native acquisition"
        assert all(event.wait(2) for event in started.values()), "Native queries did not overlap"
        assert 0 < manifest["max_seconds_per_arm"] <= 60
        value = packet(f"Native {query}", urls=[f"https://example.org/native-{query.split()[-1]}"])
        bridge.ACQUISITION._write_json(destination / "evidence-packet.json", value)
        return {"status": "ok", "search_query": query, "elapsed_ms": 2, "retrieval_calls_attempted": 1, "retrieval_calls_succeeded": 1}
    def hosted(stage, payload, **_kw):
        calls.append((stage, payload))
        hosted_started.set()
        assert all(event.wait(2) for event in started.values())
        assert (payload["max_queries_total"], payload["max_opened_pages_total"], payload["max_evidence_rows_total"]) == (4, 6, 12)
        return {"results": [{"query_id": row["query_id"], "evidence": [{
            "url": f"https://example.org/hosted-{row['query_id']}", "title": "Observed",
            "excerpt": f"Hosted {row['query']}", "published_at": None}]} for row in reversed(payload["queries"])]}
    monkeypatch.setattr(bridge.ACQUISITION, "run_retrieval_arm", native)
    recorder = _search_recorder(tmp_path, hosted)
    results = recorder.search_many(list(started), timeout_s=5)
    assert len(calls) == 1 and calls[0][0] == "web_search_batch"
    for result, query in zip(results, started):
        assert [row["excerpt"] for row in result["evidence"]] == [f"Native {query}", f"Hosted {query}"]
        assert [row["evidence_id"] for row in result["evidence"]] == ["E0001", "E0002"]
        evidence_audit._evidence_index(result)
    assert [event["search_query"] for event in recorder.events] == list(started)
    assert all(event["hosted_web_elapsed_scope"] == "shared_batch" for event in recorder.events)
    assert sum(event["retrieval_calls_attempted"] for event in recorder.events) == 2
    assert all(event["combined_search_elapsed_ms"] >= event["hosted_web_elapsed_ms"] for event in recorder.events)


@pytest.mark.parametrize("native_fails,hosted_fails", [(True, False), (False, True), (True, True)])
def test_concurrent_retrieval_preserves_failure_attempts_and_available_evidence(tmp_path, monkeypatch, native_fails, hosted_fails):
    native_finished = Event()
    def native(*_a, case, destination, **_kw):
        try:
            if native_fails:
                raise RuntimeError("DUMMY_PRIVATE_DIAGNOSTIC")
            bridge.ACQUISITION._write_json(destination / "evidence-packet.json", packet("Native evidence"))
            return {"status": "ok", "search_query": case["topic"], "elapsed_ms": 0}
        finally:
            native_finished.set()
    def hosted(*_a, **_kw):
        if hosted_fails:
            raise TimeoutError("DUMMY_PRIVATE_DIAGNOSTIC")
        return {"evidence": [{"url": "https://example.org/hosted", "title": "Observed", "excerpt": "Hosted evidence", "published_at": None}]}
    monkeypatch.setattr(bridge.ACQUISITION, "run_retrieval_arm", native)
    recorder = _search_recorder(tmp_path, hosted)
    result = recorder("Public query", timeout_s=5)
    assert native_finished.is_set()
    assert len(result["evidence"]) == int(not native_fails) + int(not hosted_fails)
    event = recorder.events[0]
    assert (event["status"] == "error") is native_fails
    assert ("hosted_web_error_type" in event) is hosted_fails
    assert event["elapsed_ms"] >= 0 and event["hosted_web_elapsed_ms"] >= 0
    assert event["combined_search_elapsed_ms"] >= max(event["elapsed_ms"], event["hosted_web_elapsed_ms"])
    assert "DUMMY_PRIVATE_DIAGNOSTIC" not in json.dumps(event)


def test_concurrent_search_reserves_every_query_and_rejects_over_budget_before_work(tmp_path, monkeypatch):
    monkeypatch.setattr(bridge.ACQUISITION, "run_retrieval_arm", lambda *_a, **_kw: {"status": "error", "search_query": "Public", "elapsed_ms": 0})
    recorder = _search_recorder(tmp_path, None, host_web=False)
    recorder.search_many(["Public one", "Public two"], timeout_s=5)
    recorder.search_many(["Public three"], timeout_s=5)
    with pytest.raises(TimeoutError, match="budget exhausted"):
        recorder.search_many(["Public four", "Public five"], timeout_s=5)
    assert len(recorder.events) == 3


def test_batch_query_count_cannot_exceed_documented_two_query_callback_limit(tmp_path):
    recorder = _search_recorder(tmp_path, lambda *_a, **_kw: pytest.fail("Oversized batch dispatched"))
    with pytest.raises(ValueError):
        recorder.search_many(["Public one", "Public two", "Public three"], timeout_s=5)
    assert recorder.events == []
    model = bridge.FileModelBridge(tmp_path / "inbox", {}, deadline=time.monotonic()+10)
    with pytest.raises(ValueError):
        model("web_search_batch", _web_batch_payload(3), timeout_s=5)
    assert model.events == []
    assert not list((tmp_path / "inbox").glob("*.request.json"))


def test_concurrent_search_respects_supplied_timeout_without_lowering_hosted_cap(tmp_path, monkeypatch):
    limits = []
    def native(*_a, manifest, case, **_kw):
        limits.append(("native", manifest["max_seconds_per_arm"]))
        return {"status": "error", "search_query": case["topic"], "elapsed_ms": 0}
    def hosted(_stage, _payload, *, timeout_s):
        limits.append(("hosted", timeout_s))
        return {"evidence": []}
    monkeypatch.setattr(bridge.ACQUISITION, "run_retrieval_arm", native)
    recorder = _search_recorder(tmp_path, hosted)
    recorder("Public query", timeout_s=.25)
    assert {kind for kind, _ in limits} == {"native", "hosted"}
    assert all(0 < value <= .25 for _, value in limits)
    limits.clear()
    recorder.deadline = time.monotonic()+300
    recorder("Public second query", timeout_s=200)
    assert next(value for kind, value in limits if kind == "native") <= 60
    # FileModelBridge still applies its unchanged <=120-second response cap.
    assert next(value for kind, value in limits if kind == "hosted") > 120


def test_concurrent_search_does_not_dispatch_hosted_work_after_local_timeout(tmp_path, monkeypatch):
    now = [0.0]
    class ImmediatePool:
        def __init__(self, **_kw):
            pass
        def __enter__(self):
            return self
        def __exit__(self, *_a):
            pass
        def submit(self, callback, slot):
            from concurrent.futures import Future
            result = Future()
            result.set_result(callback(slot))
            now[0] = 2.0
            return result
    monkeypatch.setattr(bridge, "ThreadPoolExecutor", ImmediatePool)
    monkeypatch.setattr(bridge.time, "monotonic", lambda: now[0])
    monkeypatch.setattr(bridge.ACQUISITION, "run_retrieval_arm", lambda *_a, **_kw: {"status": "error", "elapsed_ms": 0})
    recorder = _search_recorder(tmp_path, lambda *_a, **_kw: pytest.fail("Expired hosted work dispatched"))
    recorder("Public query", timeout_s=1)
    assert recorder.events[0]["hosted_web_error_type"] == "TimeoutError"
    assert recorder.events[0]["combined_search_elapsed_ms"] == 2000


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
