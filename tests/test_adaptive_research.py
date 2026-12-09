"""Behavioral contracts for bounded research; semantic answers here are scripted."""

import copy
import hashlib
import json

import pytest

import evidence_audit
from lib.research_controller import (ResearchController, ResearchLimits, render_markdown,
    _expand_citation_payload, _intern_citation_payload)


TOPIC = "Synthetic accuracy investigation"
FIRST = "The synthetic experiment reduced latency. Accuracy was not measured."
SECOND = "The independent synthetic experiment measured accuracy at 91 percent."


def packet(*texts, urls=None, sources=None):
    rows = []
    for index, text in enumerate(texts or (FIRST,)):
        rows.append({
            "evidence_id": f"E{index + 1:04d}", "candidate_id": f"candidate-{index}",
            "source": sources[index] if sources else "web",
            "url": urls[index] if urls else f"https://example.org/source-{index}",
            "title": f"Synthetic source {index}", "published_at": None,
            "date_confidence": "unknown", "date_state": "unknown",
            "excerpt": text, "excerpt_sha256": hashlib.sha256(text.encode()).hexdigest(),
            "excerpt_truncated": False, "text_basis": "body",
        })
    result = {
        "schema_version": "1.0", "kind": "research-evidence", "query": TOPIC,
        "generated_at": "2026-12-06T12:00:00Z",
        "window": {"from": "2026-11-06", "to": "2026-12-06"},
        "source_status": {"web": "ok"}, "results": [], "freshness_verdicts": [],
        "evidence": rows, "coverage": {}, "usage": {}, "semantic_verification": "not_run",
    }
    result["packet_id"] = evidence_audit.packet_id(result)
    return result


def evidence_rows(value):
    """Find rows in callback payloads without coupling tests to nesting choices."""
    if isinstance(value, dict):
        if "evidence_id" in value and "excerpt" in value:
            yield value
        else:
            for child in value.values():
                yield from evidence_rows(child)
    elif isinstance(value, list):
        for child in value:
            yield from evidence_rows(child)


def claim(row, *, text="The synthetic source contains this statement.", quote=None, question_id="Q1"):
    return {"question_id": question_id, "text": text,
            "citations": [{"evidence_id": row["evidence_id"], "quote": quote or row["excerpt"]}]}


class Search:
    def __init__(self, *responses):
        self.responses = responses or (packet(),)
        self.calls = []

    def __call__(self, query, *, timeout_s):
        self.calls.append((query, timeout_s))
        result = self.responses[min(len(self.calls) - 1, len(self.responses) - 1)]
        if isinstance(result, Exception):
            raise result
        return copy.deepcopy(result)


class Model:
    def __init__(self, *, plan=None, extract=None, judge=None):
        self.plan = {"questions": [{"question": "Was accuracy measured?", "query": "synthetic accuracy evidence"}]} if plan is None else plan
        self.extract = extract
        self.judge = {"verdict": "supported", "reason": "Scripted synthetic support."} if judge is None else judge
        self.calls = []
        self.extract_rounds = 0

    def __call__(self, stage, payload, *, timeout_s):
        self.calls.append((stage, copy.deepcopy(payload), timeout_s))
        if stage == "plan":
            answer = self.plan
        elif stage == "extract":
            self.extract_rounds += 1
            rows = list(evidence_rows(payload))
            answer = self.extract(payload, rows, self.extract_rounds) if self.extract else {"claims": [claim(rows[-1])] if rows else [], "follow_up_queries": []}
        elif stage == "judge":
            answer = self.judge(payload) if callable(self.judge) else self.judge
        else:
            pytest.fail(f"Unknown model stage {stage}")
        if isinstance(answer, Exception):
            raise answer
        return copy.deepcopy(answer)


def limits(**overrides):
    values = dict(max_rounds=2, max_searches=4, max_model_calls=15,
                  max_documents=2, max_evidence=8, max_claims=4,
                  max_questions=2, max_seconds=60, max_context_chars=4000)
    values.update(overrides)
    return ResearchLimits(**values)



def individual_controller(*args, **kwargs):
    """Keep the original per-claim workflow contracts explicitly exercised."""
    return ResearchController(*args, judgment_mode="individual", **kwargs)


def batch_controller(*args, **kwargs):
    """The experimental optimization is always explicitly selected."""
    return ResearchController(*args, judgment_mode="batch", **kwargs)


def test_gap_drives_targeted_second_search_and_current_claims_replace_first_round():
    first, second = packet(FIRST), packet(SECOND)
    search = Search(first, second)

    def extract(_payload, rows, round_number):
        row = next(row for row in rows if (SECOND if round_number == 2 else FIRST) in row["excerpt"])
        return {"claims": [claim(row, text="Accuracy was measured at 91 percent.")],
                "follow_up_queries": [] if round_number == 2 else [{"question_id": "Q1", "query": "independent synthetic accuracy measurement", "reason": "The first source did not measure accuracy."}]}

    def judge(payload):
        return {"verdict": "supported" if SECOND in json.dumps(payload) else "insufficient_evidence",
                "reason": "Synthetic contextual assessment."}

    report = individual_controller(search, Model(extract=extract, judge=judge), limits=limits()).run(TOPIC)
    assert [query for query, _ in search.calls] == ["synthetic accuracy evidence", "independent synthetic accuracy measurement"]
    assert report["kind"] == "adaptive-research-report"
    assert report["schema_version"] == "1.0"
    assert report["stop_reason"] == "coverage_complete"
    assert report["questions"][0]["status"] == "resolved"
    assert len(report["claims"]) == 1 and report["claims"][0]["verdict"] == "supported"
    assert report["history"][0]["claims"][0]["verdict"] == "insufficient_evidence"
    assert report["citation_audit"]["structural_status"] == "valid"
    assert evidence_audit.audit_claims(report["evidence_packet"], report["claim_ledger"])["structural_status"] == "valid"
    assert first["packet_id"] in json.dumps(report["evidence_packet"])
    assert second["packet_id"] in json.dumps(report["evidence_packet"])
    assert "independent synthetic accuracy measurement" in json.dumps(report["history"])
    markdown = render_markdown(report)
    assert TOPIC in markdown and "https://example.org/" in markdown
    assert report["metrics"]["cost_usd"] is None


@pytest.mark.parametrize("citation_mutation", ["invented_quote", "unknown_id", "empty_quote", "no_citation"])
def test_broken_attribution_never_reaches_semantic_judge(citation_mutation):
    def extract(_payload, rows, _round):
        entry = claim(rows[0])
        if citation_mutation == "invented_quote":
            entry["citations"][0]["quote"] = "A fabricated sentence absent from the source."
        elif citation_mutation == "unknown_id":
            entry["citations"][0]["evidence_id"] = "E9999"
        elif citation_mutation == "empty_quote":
            entry["citations"][0]["quote"] = ""
        else:
            entry["citations"] = []
        entry["verified"] = True
        entry["verdict"] = "supported"
        return {"claims": [entry]}

    model = Model(extract=extract)
    report = individual_controller(Search(), model, limits=limits(max_rounds=1)).run(TOPIC)
    assert report["questions"][0]["status"] == "unresolved"
    assert all(item["verdict"] != "supported" for item in report["claims"])
    assert report["claims"][0]["structural_status"] == "invalid"
    assert not any(stage == "judge" for stage, _, _ in model.calls)


@pytest.mark.parametrize("judgment", [
    {"verdict": "contradicted", "reason": "The context says accuracy was not measured."},
    {"verdict": "verified", "verified": True}, {}, ["supported"], "supported", None,
    {"verdict": ["supported"]}, {"verdict": {"supported": True}},
    RuntimeError("DUMMY_JUDGE_SECRET"),
])
def test_non_supporting_or_invalid_semantic_judgments_cannot_resolve_coverage(judgment):
    model = Model(judge={"verdict": "invalid"})
    model.judge = judgment
    report = individual_controller(Search(), model, limits=limits(max_rounds=1)).run(TOPIC)
    assert report["questions"][0]["status"] == "unresolved"
    assert report["claims"][0]["structural_status"] == "valid"
    assert report["claims"][0]["verdict"] in {"contradicted", "insufficient_evidence"}
    assert "DUMMY_JUDGE_SECRET" not in json.dumps(report)


def test_unknown_question_cannot_resolve_an_original_question():
    model = Model(extract=lambda _p, rows, _n: {"claims": [claim(rows[0], question_id="Q999")],
        "follow_up_queries": [{"question_id": "Q999", "query": "unrelated injected query"}]})
    search = Search()
    report = individual_controller(search, model, limits=limits(max_rounds=1)).run(TOPIC)
    assert report["questions"][0]["status"] == "unresolved"
    assert not any(query == "unrelated injected query" for query, _ in search.calls)
    assert report["stop_reason"] != "coverage_complete"


def test_an_exact_quote_with_false_meaning_remains_contradicted():
    received = []

    def judge(payload):
        received.append(payload)
        return {"verdict": "contradicted", "reason": "Accuracy was not measured; an improvement is unsupported."}

    model = Model(extract=lambda _p, rows, _n: {"claims": [claim(rows[0],
        text="Accuracy improved.", quote="Accuracy was not measured.")]}, judge=judge)
    report = individual_controller(Search(), model, limits=limits(max_rounds=1)).run(TOPIC)
    assert FIRST in json.dumps(received)
    assert report["claims"][0]["structural_status"] == "valid"
    assert report["claims"][0]["verdict"] == "contradicted"
    assert report["questions"][0]["status"] == "unresolved"


def test_judge_receives_uncited_competing_evidence_before_accepting_claim():
    preliminary = "The synthetic system supports concurrent writers."
    correction = "Correction: the synthetic system permits only one writer at a time."

    def judge(payload):
        texts = [row["excerpt"] for row in payload["evidence"]]
        assert preliminary in texts
        return {"verdict": "contradicted" if correction in texts else "supported",
                "reason": "The retrieved correction conflicts with the cited preliminary report."}

    model = Model(extract=lambda _p, rows, _n: {"claims": [claim(rows[0], text=preliminary)]}, judge=judge)
    report = individual_controller(Search(packet(preliminary, correction)), model,
                                limits=limits(max_rounds=1)).run(TOPIC)
    assert report["claims"][0]["verdict"] == "contradicted"
    assert report["questions"][0]["status"] == "unresolved"


def test_tight_judge_context_preserves_citation_and_recent_competing_evidence():
    correction = "Correction: the synthetic system permits only one writer at a time."
    preliminary = "The synthetic system supports concurrent writers."
    texts = [f"Unrelated synthetic context item {i}." for i in range(24)] + [correction, preliminary]

    def judge(payload):
        rows = payload["evidence"]
        assert any(preliminary in row["excerpt"] for row in rows)
        return {"verdict": "contradicted" if any(correction in row["excerpt"] for row in rows) else "supported",
                "reason": "A recently retrieved correction remains visible within the bounded context."}

    model = Model(extract=lambda _p, rows, _n: {"claims": [claim(rows[-1], text=preliminary)]}, judge=judge)
    report = individual_controller(Search(packet(*texts)), model,
        limits=limits(max_rounds=1, max_evidence=30, max_context_chars=4000)).run(TOPIC)
    assert report["claims"][0]["verdict"] == "contradicted"
    event = next(item for item in report["history"][0]["model_events"] if item["stage"] == "judge")
    assert event["evidence_context_omitted"] > 0
    assert event["input_chars"] <= 4000


def test_retrieval_usage_is_retained_without_importing_arbitrary_metadata():
    source = packet()
    source["usage"] = {"calls": 2, "promptTokens": 123, "completionTokens": 45,
                       "totalTokens": 168, "secret": "DUMMY_MUST_NOT_EXPORT"}
    source["packet_id"] = evidence_audit.packet_id(source)
    report = individual_controller(Search(source), Model(), limits=limits(max_rounds=1)).run(TOPIC)
    usage = report["evidence_packet"]["usage"]
    assert usage["retrieval_calls"][0]["usage"]["promptTokens"] == 123
    assert report["history"][0]["searches"][0]["usage"]["completionTokens"] == 45
    assert "DUMMY_MUST_NOT_EXPORT" not in json.dumps(report)
    assert report["metrics"]["cost_usd"] is None


def test_invalid_retrieval_counters_do_not_discard_valid_evidence():
    source = packet()
    source["usage"] = {"calls": True, "promptTokens": -5, "completionTokens": 10**1000}
    source["packet_id"] = evidence_audit.packet_id(source)
    report = individual_controller(Search(source), Model(), limits=limits(max_rounds=1)).run(TOPIC)
    assert report["metrics"]["search_failures"] == 0
    assert report["evidence_packet"]["usage"]["retrieval_calls"][0]["usage"] == {}
    assert report["evidence_packet"]["evidence"]


@pytest.mark.parametrize("cached", [True, False, None])
def test_structured_reader_preserves_snapshot_metadata_without_asserting_freshness(cached):
    model = Model()
    report = individual_controller(Search(), model,
        lambda *_args, **_kwargs: {"text": SECOND, "cached_snapshot": cached},
        limits=limits(max_rounds=1)).run(TOPIC)
    read = report["history"][0]["document_reads"][0]
    assert read["status"] == "ok"
    assert read["cached_snapshot"] is cached
    page = next(row for row in report["evidence_packet"]["evidence"] if row["text_basis"] == "page")
    assert page["provenance"][0]["cached_snapshot"] is cached
    assert page["date_state"] == "unknown"
    for stage, payload, _timeout in model.calls:
        if stage in {"extract", "judge"}:
            page_context = next(row for row in payload["evidence"] if row["text_basis"] == "page")
            assert page_context["cached_snapshot"] is cached


@pytest.mark.parametrize("bad_citations", [None, "invalid", [None], [{"evidence_id": []}],
    [{"evidence_id": "E0001", "quote": {"text": FIRST}}]])
def test_malformed_citations_fail_closed_without_crashing(bad_citations):
    def extract(_p, rows, _n):
        entry = claim(rows[0])
        entry["citations"] = bad_citations
        return {"claims": [entry]}

    report = individual_controller(Search(), Model(extract=extract), limits=limits(max_rounds=1)).run(TOPIC)
    assert report["questions"][0]["status"] == "unresolved"
    assert report["stop_reason"] != "coverage_complete"


@pytest.mark.parametrize("bad_plan", [{}, {"questions": "bad"}, {"questions": [None]}, RuntimeError("DUMMY_PLAN_SECRET")])
def test_bad_plan_falls_back_to_topic_without_exposing_provider_error(bad_plan):
    search = Search()
    report = individual_controller(search, Model(plan=bad_plan), limits=limits(max_rounds=1)).run(TOPIC)
    assert search.calls[0][0] == TOPIC
    assert report["questions"]
    assert "DUMMY_PLAN_SECRET" not in json.dumps(report)


@pytest.mark.parametrize("bad_extract", [{}, {"claims": "bad"}, {"claims": [None]}, RuntimeError("DUMMY_EXTRACT_SECRET")])
def test_malformed_or_failed_extraction_returns_a_partial_report(bad_extract):
    report = individual_controller(Search(), Model(extract=lambda *_: bad_extract), limits=limits(max_rounds=1)).run(TOPIC)
    assert report["questions"][0]["status"] == "unresolved"
    assert report["stop_reason"] != "coverage_complete"
    assert "DUMMY_EXTRACT_SECRET" not in json.dumps(report)


def test_failed_search_consumes_attempt_budget_and_redacts_error_details():
    search = Search(OSError("DUMMY_SEARCH_SECRET"))
    report = individual_controller(search, Model(), limits=limits(max_searches=1)).run(TOPIC)
    assert len(search.calls) == report["metrics"]["search_calls"] == 1
    assert report["questions"][0]["status"] == "unresolved"
    assert report["stop_reason"] != "coverage_complete"
    assert "DUMMY_SEARCH_SECRET" not in json.dumps(report)


@pytest.mark.parametrize("tamper", ["packet", "excerpt", "duplicate_id"])
def test_tampered_evidence_packets_are_not_consumed(tamper):
    bad = packet("DUMMY_TAMPERED_SOURCE")
    if tamper == "packet":
        bad["packet_id"] = "sha256:wrong"
    elif tamper == "excerpt":
        bad["evidence"][0]["excerpt_sha256"] = "wrong"
        bad["packet_id"] = evidence_audit.packet_id(bad)
    else:
        bad["evidence"].append(copy.deepcopy(bad["evidence"][0]))
        bad["packet_id"] = evidence_audit.packet_id(bad)
    model = Model()
    report = individual_controller(Search(bad), model, limits=limits(max_searches=1)).run(TOPIC)
    assert not report["evidence_packet"]["evidence"]
    assert "DUMMY_TAMPERED_SOURCE" not in json.dumps(model.calls)
    assert report["stop_reason"] != "coverage_complete"


def test_normalized_queries_are_deduplicated_across_planned_questions():
    model = Model(plan={"questions": [
        {"question": "First question?", "query": "  Synthetic   Evidence "},
        {"question": "Second question?", "query": "synthetic evidence"},
    ]}, extract=lambda *_: {"claims": []})
    search = Search()
    individual_controller(search, model, limits=limits(max_rounds=1)).run(TOPIC)
    assert len(search.calls) == 1


def test_repeated_followup_does_not_repeat_a_search_and_missing_followup_has_bounded_fallback():
    def extract(_p, _rows, _n):
        return {"claims": [], "follow_up_queries": [
            {"question_id": "Q1", "query": " SYNTHETIC  accuracy EVIDENCE ", "reason": "repeat"}]}
    search = Search()
    report = individual_controller(search, Model(extract=extract), limits=limits(max_rounds=2)).run(TOPIC)
    normalized = [" ".join(query.casefold().split()) for query, _ in search.calls]
    assert len(normalized) == len(set(normalized))
    assert 1 <= len(search.calls) <= 2
    assert report["questions"][0]["status"] == "unresolved"


def test_search_budget_stops_before_the_next_side_effect():
    model = Model(plan={"questions": [
        {"question": "First?", "query": "first"}, {"question": "Second?", "query": "second"},
    ]}, extract=lambda *_: {"claims": []})
    search = Search()
    report = individual_controller(search, model, limits=limits(max_searches=1)).run(TOPIC)
    assert len(search.calls) == 1
    assert report["metrics"]["search_calls"] == 1
    assert report["stop_reason"] == "max_searches"
    assert all(question["status"] == "unresolved" for question in report["questions"])


@pytest.mark.parametrize("failed_plan", [False, True])
def test_model_attempt_budget_includes_failures(failed_plan):
    model = Model(plan=RuntimeError("DUMMY_SECRET") if failed_plan else None)
    report = individual_controller(Search(), model, limits=limits(max_model_calls=1)).run(TOPIC)
    assert len(model.calls) == report["metrics"]["model_calls"] == 1
    assert report["stop_reason"] == "max_model_calls"
    assert all(question["status"] == "unresolved" for question in report["questions"])


def test_deadline_prevents_model_and_reader_calls_after_search_uses_remaining_time():
    now = [0.0]
    calls = []

    def search(_query, *, timeout_s):
        calls.append(("search", timeout_s))
        now[0] += 61
        return packet()

    def reader(*_args, **_kwargs):
        pytest.fail("Reader called after deadline")

    model = Model()
    report = individual_controller(search, model, reader, limits=limits(), clock=lambda: now[0]).run(TOPIC)
    assert report["stop_reason"] == "max_seconds"
    assert [stage for stage, _, _ in model.calls] == ["plan"]
    assert calls[0][1] <= 60


def test_supported_judgment_returned_after_deadline_cannot_complete_coverage():
    now = [0.0]

    def late_judge(_payload):
        now[0] += 61
        return {"verdict": "supported", "reason": "This result arrived after the deadline."}

    report = individual_controller(Search(), Model(judge=late_judge), limits=limits(),
        clock=lambda: now[0]).run(TOPIC)
    assert report["stop_reason"] == "max_seconds"
    assert report["questions"][0]["status"] == "unresolved"
    assert not any(entry["verdict"] == "supported" for entry in report["claims"])


def test_reader_failure_consumes_document_budget_without_replacing_original_text():
    reads = []

    def reader(row, *, timeout_s):
        reads.append((row, timeout_s))
        raise OSError("DUMMY_READER_SECRET")

    report = individual_controller(Search(packet(FIRST, SECOND)), Model(), reader,
        limits=limits(max_documents=1, max_rounds=1)).run(TOPIC)
    assert len(reads) == report["metrics"]["document_reads"] == 1
    assert all(row["excerpt"] in {FIRST, SECOND} for row in report["evidence_packet"]["evidence"])
    assert "DUMMY_READER_SECRET" not in json.dumps(report)


def test_public_page_read_is_preserved_as_original_text_with_valid_fingerprint():
    report = individual_controller(Search(), Model(), lambda _row, **_kw: SECOND,
        limits=limits(max_rounds=1)).run(TOPIC)
    rows = report["evidence_packet"]["evidence"]
    assert any(SECOND in row["excerpt"] for row in rows)
    assert all(row["excerpt_sha256"] == hashlib.sha256(row["excerpt"].encode()).hexdigest() for row in rows)
    assert all(row["published_at"] is None for row in rows)
    assert report["citation_audit"]["structural_status"] == "valid"


def test_private_sources_and_unexpected_metadata_never_reach_model_reader_or_report():
    private_urls = ["file:///private/secret.txt", "http://127.0.0.1/private", "http://10.0.0.2/private",
                    "https://localhost/private", "https://user:password@example.org/private"]
    source = packet(FIRST, *[f"PRIVATE_SOURCE_{i}" for i in range(len(private_urls))],
        urls=["https://example.org/public", *private_urls],
        sources=["web", "corpus", "web", "web", "web", "web"])
    source["results"] = [{"secret": "PRIVATE_RESULT_SECRET"}]
    source["usage"] = {"credential": "PRIVATE_USAGE_SECRET"}
    source["unexpected"] = "PRIVATE_EXTRA_SECRET"
    source["packet_id"] = evidence_audit.packet_id(source)
    model, reads = Model(), []

    def reader(row, **_kwargs):
        reads.append(row)
        return None

    report = individual_controller(Search(source), model, reader, limits=limits(max_rounds=1)).run(TOPIC)
    exposed = json.dumps([report, model.calls, reads])
    assert "PRIVATE_" not in exposed
    assert len(report["evidence_packet"]["evidence"]) == 1
    assert len(reads) == 1


def test_same_source_and_content_deduplicate_but_changed_versions_are_retained():
    def extract(_p, _r, _n):
        return {"claims": [], "follow_up_queries": [{"question_id": "Q1", "query": "next version", "reason": "missing facts"}]}
    report = individual_controller(Search(packet(FIRST), packet(FIRST, SECOND,
        urls=["https://example.org/source-0", "https://example.org/source-0"])),
        Model(extract=extract), limits=limits()).run(TOPIC)
    rows = report["evidence_packet"]["evidence"]
    assert len(rows) == 2
    assert {row["excerpt"] for row in rows} == {FIRST, SECOND}
    assert len({row["evidence_id"] for row in rows}) == 2


def test_evidence_and_claim_collection_limits_are_enforced():
    def extract(_p, rows, _n):
        return {"claims": [claim(rows[0], text=f"Synthetic claim {i}") for i in range(20)]}
    report = individual_controller(Search(packet(*[f"Source text {i}" for i in range(20)])),
        Model(extract=extract), limits=limits(max_rounds=1, max_evidence=2, max_claims=2)).run(TOPIC)
    assert len(report["evidence_packet"]["evidence"]) <= 2
    assert len(report["claims"]) <= 2


def test_question_count_is_bounded_before_searching():
    model = Model(plan={"questions": [{"question": f"Question {i}?", "query": f"query {i}"} for i in range(20)]},
                  extract=lambda *_: {"claims": []})
    search = Search()
    report = individual_controller(search, model, limits=limits(max_rounds=1, max_questions=2)).run(TOPIC)
    assert len(report["questions"]) == 2
    assert len(search.calls) == 2


def test_context_is_bounded_and_truncation_is_visible():
    model = Model(extract=lambda *_: {"claims": []})
    report = individual_controller(Search(packet("x" * 30000, "y" * 30000)), model,
        limits=limits(max_rounds=1, max_context_chars=1800)).run(TOPIC)
    for _stage, payload, _timeout in model.calls:
        assert len(json.dumps(payload, ensure_ascii=False)) <= 1800
    assert any(row["excerpt_truncated"] for row in report["evidence_packet"]["evidence"])
    assert report["metrics"]["model_input_payload_bytes"] > 0


def test_extraction_cannot_cite_a_quote_omitted_from_its_bounded_context():
    text = "Visible lead. " + "x" * 1500 + " HIDDEN_TAIL_QUOTE."
    observed = []

    def extract(payload, _rows, _n):
        observed.append(payload)
        return {"claims": [{"question_id": "Q1", "text": "The hidden tail proves this claim.",
                            "citations": [{"evidence_id": "E0001", "quote": "HIDDEN_TAIL_QUOTE."}]}]}

    model = Model(extract=extract)
    report = individual_controller(Search(packet(text)), model,
        limits=limits(max_rounds=1, max_context_chars=1800)).run(TOPIC)
    assert observed and "HIDDEN_TAIL_QUOTE." not in json.dumps(observed)
    assert report["questions"][0]["status"] == "unresolved"
    assert not any(entry["verdict"] == "supported" for entry in report["claims"])
    assert not any(stage == "judge" for stage, _, _ in model.calls)


@pytest.mark.parametrize("kwargs", [{"max_seconds": float("nan")}, {"max_seconds": float("inf")},
    {"max_seconds": float("-inf")}, {"max_rounds": float("nan")}, {"max_rounds": float("inf")}])
def test_nonfinite_limits_are_rejected_before_side_effects(kwargs):
    with pytest.raises((ValueError, TypeError)):
        limits(**kwargs)


def test_resolved_question_is_not_researched_again_while_other_question_has_a_gap():
    model = Model(plan={"questions": [{"question": "Resolved?", "query": "resolved query"},
                                    {"question": "Unresolved?", "query": "unresolved query"}]},
        extract=lambda _p, rows, _n: {"claims": [claim(rows[0], question_id="Q1")],
            "follow_up_queries": [{"question_id": "Q2", "query": "target missing evidence", "reason": "no support"}]})
    search = Search()
    report = individual_controller(search, model, limits=limits()).run(TOPIC)
    assert [query for query, _ in search.calls] == ["resolved query", "unresolved query", "target missing evidence"]
    assert [question["status"] for question in report["questions"]] == ["resolved", "unresolved"]


def test_supported_claim_does_not_hide_an_unresolved_claim_for_the_same_question():
    model = Model(extract=lambda _p, rows, _n: {"claims": [claim(rows[0], text="supported claim"),
                                                                       claim(rows[0], text="unresolved claim")]},
        judge=lambda payload: {"verdict": "insufficient_evidence" if "unresolved claim" in json.dumps(payload) else "supported", "reason": "Scripted assessment."})
    report = individual_controller(Search(), model, limits=limits(max_rounds=1)).run(TOPIC)
    assert report["questions"][0]["status"] == "unresolved"
    assert {entry["verdict"] for entry in report["claims"]} == {"supported", "insufficient_evidence"}


class BatchModel(Model):
    """Script one batched response; no individual model fallback is available."""

    def __init__(self, *, batch=None, **kwargs):
        super().__init__(**kwargs)
        self.batch = batch

    def __call__(self, stage, payload, *, timeout_s):
        if stage != "judge_batch":
            assert stage != "judge", "Batch mode silently fell back to individual calls"
            return super().__call__(stage, payload, timeout_s=timeout_s)
        self.calls.append((stage, copy.deepcopy(payload), timeout_s))
        answer = self.batch(payload) if callable(self.batch) else self.batch
        if answer is None:
            answer = {"judgments": [{"claim_id": entry["claim_id"], "verdict": "supported",
                                      "reason": "Scripted synthetic contextual support."}
                                     for entry in payload["claims"]]}
        if isinstance(answer, Exception):
            raise answer
        return copy.deepcopy(answer)


def facet_batch(payload, *, status="complete", missing_aspects=None):
    """Synthetic typed output; no statement here measures model accuracy."""
    return {"judgments": [{"claim_id": entry["claim_id"], "verdict": "supported",
                           "reason": "Scripted support for this independent fact."}
                          for entry in payload["claims"]],
            "coverage": [{"question_id": question["question_id"], "status": status,
                          "missing_aspects": missing_aspects or [],
                          "reason": "Scripted requested-aspect completeness assessment."}
                         for question in payload["questions"]]}


@pytest.mark.parametrize("context_cap", [5000, 16000])
def test_facet_page_selection_retains_late_qualified_primary_rule_and_competing_source(context_cap):
    topic = "Explain the synthetic lantern default beam and reserve battery conditions."
    rule = "The synthetic lantern default beam is amber only while its reserve battery is enabled."
    conflicting = "The synthetic lantern default beam is always white."
    snippet = "A directory entry for the synthetic device documentation."
    document = "Navigation filler.\n" * 600 + rule + "\n" + "Archived navigation.\n" * 300
    observed = []

    def extract(payload, rows, _round):
        assert any(conflicting in row["excerpt"] for row in rows)
        primary = next(row for row in rows if rule in row["excerpt"])
        secondary = next(row for row in rows if conflicting in row["excerpt"])
        assert primary["text_basis"] == "page"
        assert payload["topic"] == topic
        return {"claims": [claim(primary, text=rule, quote=rule),
                           claim(secondary, text=conflicting, quote=conflicting)]}

    def judge(payload):
        observed.append(payload)
        assert any(conflicting in row["excerpt"] for row in payload["evidence"])
        result = facet_batch(payload)
        for judgment, entry in zip(result["judgments"], payload["claims"]):
            judgment["verdict"] = "contradicted" if entry["text"] == conflicting else "supported"
        return result

    report = batch_controller(Search(packet(snippet, conflicting)), BatchModel(extract=extract, batch=judge),
        lambda *_args, **_kwargs: {"text": document, "cached_snapshot": False},
        coverage_mode="facets", planning_mode="direct",
        limits=limits(max_rounds=1, max_documents=1, max_context_chars=context_cap)).run(topic)
    assert observed and report["metrics"]["model_failures"] == 0
    assert [entry["verdict"] for entry in report["claims"]] == ["supported", "contradicted"]
    assert report["metrics"]["document_reads"] == 1 and report["metrics"]["model_calls"] == 2
    rows = report["evidence_packet"]["evidence"]
    assert rows[0]["excerpt"] == snippet
    pages = [row for row in rows if row["text_basis"] == "page"]
    assert 1 <= len(pages) <= 2 and sum(len(row["excerpt"]) for row in pages) <= 4000
    assert all(event["input_chars"] <= context_cap for event in report["history"][0]["model_events"])
    for row in pages:
        origin = row["provenance"][0]
        assert row["excerpt"] == document[origin["page_text_start"]:origin["page_text_end"]]
        assert row["excerpt_sha256"] == hashlib.sha256(row["excerpt"].encode()).hexdigest()
        assert origin["page_text_sha256"] == hashlib.sha256(document.encode()).hexdigest()
        assert origin["page_text_chars"] == len(document)
        assert origin["cached_snapshot"] is False


def test_facet_separate_page_windows_cannot_authorize_a_quote_across_the_gap(monkeypatch):
    left, right = "  First synthetic condition.\n", "\nLast synthetic exception.  "
    document = left + "Omitted source material. " * 300 + right
    intervals = [(0, len(left)), (len(document) - len(right), len(document))]
    monkeypatch.setattr("lib.research_controller.select_context_windows", lambda *_args, **_kwargs: intervals)

    def extract(_payload, rows, _round):
        pages = [row for row in rows if row["text_basis"] == "page"]
        assert [row["excerpt"] for row in pages] == [left, right]
        return {"claims": [claim(pages[0], quote=left + right)]}

    model = BatchModel(extract=extract, batch=facet_batch)
    report = batch_controller(Search(), model, lambda *_args, **_kwargs: document,
        coverage_mode="facets", planning_mode="direct",
        limits=limits(max_rounds=1, max_documents=1, max_context_chars=12000)).run(TOPIC)
    assert report["claims"][0]["structural_status"] == "invalid"
    assert report["claims"][0]["verdict"] == "insufficient_evidence"
    assert all(stage != "judge_batch" for stage, _payload, _timeout in model.calls)
    pages = [row for row in report["evidence_packet"]["evidence"] if row["text_basis"] == "page"]
    assert [row["evidence_id"] for row in pages] == ["E0002", "E0003"]
    for row, (start, end) in zip(pages, intervals):
        origin = row["provenance"][0]
        assert (origin["page_text_start"], origin["page_text_end"]) == (start, end)
        assert row["excerpt"] == document[start:end]
        assert row["excerpt_sha256"] == hashlib.sha256(document[start:end].encode()).hexdigest()


@pytest.mark.parametrize("evidence_cap,source_count,expected_pages,omitted", [(2, 1, 1, 1), (3, 1, 2, 0), (40, 39, 2, 1)])
def test_facet_page_windows_share_existing_evidence_and_document_budgets(
        monkeypatch, evidence_cap, source_count, expected_pages, omitted):
    left, right = "First exact passage.", "Second exact passage."
    document = left + " Filler " * 600 + right
    monkeypatch.setattr("lib.research_controller.select_context_windows", lambda *_args, **kwargs:
        [(0, len(left)), (len(document) - len(right), len(document))] if kwargs["max_windows"] == 2
        else [(0, min(kwargs["max_chars"], len(_args[0])))])
    source = packet(*[f"Original source snippet {i}." for i in range(source_count)])
    reader_calls = []

    def reader(*_args, **_kwargs):
        reader_calls.append(True)
        return document

    def extract(_payload, rows, _round):
        row = next(row for row in rows if row["text_basis"] == "page")
        return {"claims": [claim(row, quote=left)]}

    report = batch_controller(Search(source), BatchModel(extract=extract, batch=facet_batch), reader,
        coverage_mode="facets", planning_mode="direct", limits=limits(max_rounds=1, max_documents=1,
            max_evidence=evidence_cap, max_context_chars=24000, max_model_calls=2)).run(TOPIC)
    rows = report["evidence_packet"]["evidence"]
    assert len(rows) == evidence_cap
    assert rows[0]["excerpt"] == source["evidence"][0]["excerpt"]
    assert len(reader_calls) == report["metrics"]["document_reads"] == 1
    assert report["metrics"]["model_calls"] == 2
    assert report["metrics"]["evidence_omitted"] == omitted
    read = report["history"][0]["document_reads"][0]
    assert read["page_evidence_ids"] == [f"E{i:04d}" for i in range(2, 2 + expected_pages)]
    assert report["claims"][0]["structural_status"] == "valid"


def test_legacy_page_prefix_behavior_does_not_call_query_selector(monkeypatch):
    monkeypatch.setattr("lib.research_controller.select_context_windows",
                        lambda *_args, **_kwargs: pytest.fail("Legacy context selection changed"))
    document = "Legacy prefix. " * 400 + "Late qualified synthetic rule."
    model = BatchModel()
    report = batch_controller(Search(), model, lambda *_args, **_kwargs: document,
        planning_mode="direct", limits=limits(max_rounds=1, max_documents=1, max_context_chars=12000)).run(TOPIC)
    page = next(row for row in report["evidence_packet"]["evidence"] if row["text_basis"] == "page")
    assert page["excerpt"] == document[:4000]
    assert "context_selection" not in page["provenance"][0]
    assert "page_evidence_ids" not in report["history"][0]["document_reads"][0]


def test_facets_complete_uses_same_batch_call_and_ignores_optional_extractor_expansion():
    model = BatchModel(batch=facet_batch, extract=lambda _p, rows, _n: {
        "claims": [claim(rows[0])], "follow_up_queries": [{"question_id": "Q1",
            "query": "Unrequested history of unrelated tools", "reason": "Optional background."}]})
    report = batch_controller(Search(), model, coverage_mode="facets", planning_mode="direct", limits=limits()).run(TOPIC)
    assert [stage for stage, _, _ in model.calls] == ["extract", "judge_batch"]
    assert report["metrics"]["model_calls"] == 2
    assert report["stop_reason"] == "coverage_complete"
    assert report["questions"][0]["coverage_status"] == "complete"
    assert report["questions"][0]["coverage_validation"] == "valid"
    assert report["history"][0]["coverage"][0]["missing_aspects"] == []


def test_independent_incomplete_answer_drives_requested_gap_without_inventing_a_claim():
    text = "The configurable modes are blue and green. The default mode is blue."
    topic = "List the modes and identify the default mode for the synthetic service."
    missing = "Which configured mode is the default?"
    search = Search(packet(text))

    def extract(payload, rows, round_number):
        if round_number == 1:
            assert payload["coverage_gaps"] == []
            return {"claims": [claim(rows[0], text="The available modes are blue and green.")],
                    "follow_up_queries": []}
        assert payload["coverage_gaps"] == [{"question_id": "Q1", "missing_aspects": [missing],
            "reason": "Scripted requested-aspect completeness assessment."}]
        assert len(payload["previous_claims"]) == 1
        return {"claims": [claim(rows[0], text="The available modes are blue and green."),
                            claim(rows[0], text="The default mode is blue.")], "follow_up_queries": []}

    def batch(payload):
        assert payload["topic"] == topic and payload["coverage_mode"] == "facets"
        return facet_batch(payload, status="incomplete", missing_aspects=[missing]) if len(payload["claims"]) == 1 else facet_batch(payload)

    model = BatchModel(extract=extract, batch=batch)
    report = batch_controller(search, model, coverage_mode="facets", planning_mode="direct", limits=limits()).run(topic)
    assert report["stop_reason"] == "coverage_complete"
    assert len(report["history"]) == 2
    assert search.calls[1][0].startswith(missing)
    assert all(entry["text"] != missing for entry in report["claims"])
    assert all(entry["verdict"] == "supported" for entry in report["claims"])
    assert [stage for stage, _, _ in model.calls] == ["extract", "judge_batch", "extract", "judge_batch"]


@pytest.mark.parametrize("bad_coverage", [
    None, True, {}, [],
    [{"question_id": "Q1", "status": "unknown", "missing_aspects": [], "reason": "Invalid status."}],
    [{"question_id": True, "status": "complete", "missing_aspects": [], "reason": "Wrong ID type."}],
    [{"question_id": "Q999", "status": "complete", "missing_aspects": [], "reason": "Unknown question."}],
    [{"question_id": "Q1", "status": True, "missing_aspects": [], "reason": "Wrong status type."}],
    [{"question_id": "Q1", "status": "complete", "missing_aspects": True, "reason": "Wrong list type."}],
    [{"question_id": "Q1", "status": "complete", "missing_aspects": [], "reason": True}],
    [{"question_id": "Q1", "status": "complete", "missing_aspects": [], "reason": " "}],
    [{"question_id": "Q1", "status": "complete", "missing_aspects": [], "reason": "r" * 1001}],
    [{"question_id": "Q1", "status": "complete", "missing_aspects": ["An unanswered aspect"], "reason": "Conflicting result."}],
    [{"question_id": "Q1", "status": "incomplete", "missing_aspects": [], "reason": "No aspect identified."}],
    [{"question_id": "Q1", "status": "insufficient_evidence", "missing_aspects": [], "reason": "No aspect identified."}],
    [{"question_id": "Q1", "status": "incomplete", "missing_aspects": [True], "reason": "Wrong aspect type."}],
    [{"question_id": "Q1", "status": "incomplete", "missing_aspects": [" "], "reason": "Empty aspect."}],
    [{"question_id": "Q1", "status": "incomplete", "missing_aspects": ["a" * 501], "reason": "Oversized aspect."}],
    [{"question_id": "Q1", "status": "incomplete", "missing_aspects": [f"Aspect {i}" for i in range(9)], "reason": "Overflow must not disappear."}],
    [{"question_id": "Q1", "status": "complete", "missing_aspects": [], "reason": "Extra key.", "approved": True}],
])
def test_malformed_or_overflow_coverage_cannot_resolve_but_keeps_independent_verdicts(bad_coverage):
    def batch(payload):
        return {**facet_batch(payload), "coverage": bad_coverage}
    model = BatchModel(batch=batch)
    report = batch_controller(Search(), model, coverage_mode="facets", limits=limits(max_rounds=1)).run(TOPIC)
    assert report["stop_reason"] != "coverage_complete"
    assert report["claims"][0]["verdict"] == "supported"
    assert report["questions"][0]["coverage_status"] == "unassessed"
    assert report["questions"][0]["coverage_validation"] == "invalid"
    assert report["history"][0]["coverage"] == []
    assert any(event["status"] == "invalid_coverage" for event in report["history"][0]["model_events"])
    if (isinstance(bad_coverage, list) and bad_coverage
            and isinstance(bad_coverage[0].get("missing_aspects"), list)
            and len(bad_coverage[0]["missing_aspects"]) > 8):
        assert "overflow" in report["questions"][0]["coverage_reason"]
        assert "overflow" in render_markdown(report)


@pytest.mark.parametrize("malformation", ["duplicate", "missing", "unknown"])
def test_facets_require_every_known_question_exactly_once(malformation):
    def batch(payload):
        assert [question["question_id"] for question in payload["questions"]] == ["Q1", "Q2"]
        result = facet_batch(payload)
        if malformation == "duplicate":
            result["coverage"][1] = dict(result["coverage"][0])
        elif malformation == "missing":
            result["coverage"].pop()
        else:
            result["coverage"][1]["question_id"] = "Q999"
        return result
    model = BatchModel(plan={"questions": [{"question": "First requested aspect?", "query": "first"},
        {"question": "Second requested aspect?", "query": "second"}]}, batch=batch)
    report = batch_controller(Search(), model, coverage_mode="facets", limits=limits(max_rounds=1, max_context_chars=8000)).run(TOPIC)
    assert all(question["status"] == "unresolved" for question in report["questions"])
    assert report["claims"][0]["verdict"] == "supported"


@pytest.mark.parametrize("verdict", ["contradicted", "insufficient_evidence"])
def test_complete_coverage_never_approves_unsupported_claims(verdict):
    def batch(payload):
        result = facet_batch(payload)
        result["judgments"][0]["verdict"] = verdict
        return result
    report = batch_controller(Search(), BatchModel(batch=batch), coverage_mode="facets", limits=limits(max_rounds=1)).run(TOPIC)
    assert report["questions"][0]["coverage_status"] == "complete"
    assert report["questions"][0]["status"] == "unresolved"
    assert report["claims"][0]["verdict"] == verdict


def test_complete_coverage_does_not_resolve_a_question_without_claims():
    model = BatchModel(plan={"questions": [{"question": "First requested aspect?", "query": "first"},
        {"question": "Second requested aspect?", "query": "second"}]}, batch=facet_batch)
    report = batch_controller(Search(), model, coverage_mode="facets",
                              limits=limits(max_rounds=1, max_context_chars=8000)).run(TOPIC)
    assert [question["question_id"] for question in model.calls[-1][1]["questions"]] == ["Q1", "Q2"]
    assert [question["status"] for question in report["questions"]] == ["resolved", "unresolved"]
    assert report["stop_reason"] != "coverage_complete"


def test_complete_coverage_cannot_hide_an_invalid_attribution_neighbor():
    def extract(_payload, rows, _round):
        return {"claims": [claim(rows[0]), claim(rows[0], quote="This invented quote is not in the evidence.")]}
    report = batch_controller(Search(), BatchModel(extract=extract, batch=facet_batch), coverage_mode="facets",
                              limits=limits(max_rounds=1)).run(TOPIC)
    assert report["questions"][0]["coverage_status"] == "complete"
    assert report["questions"][0]["status"] == "unresolved"
    assert [entry["structural_status"] for entry in report["claims"]] == ["valid", "invalid"]


def test_complete_coverage_is_not_inherited_after_new_retrieval():
    calls = 0
    def batch(payload):
        nonlocal calls
        calls += 1
        result = facet_batch(payload)
        if calls == 1:
            # A current unsupported assertion keeps research active despite the
            # independent (scripted and possibly mistaken) completeness answer.
            result["judgments"][0]["verdict"] = "insufficient_evidence"
        else:
            result.pop("coverage")
        return result
    report = batch_controller(Search(packet(FIRST), packet(SECOND)), BatchModel(batch=batch),
                              coverage_mode="facets", limits=limits()).run(TOPIC)
    assert len(report["history"]) == 2
    assert report["history"][0]["coverage"][0]["status"] == "complete"
    assert report["history"][1]["coverage"] == []
    assert report["questions"][0]["status"] == "unresolved"
    assert report["claims"][0]["verdict"] == "supported"


@pytest.mark.parametrize("planning_mode", ["model", "direct"])
def test_facets_protect_entire_unmodified_topic_including_late_qualifiers(planning_mode):
    topic = "  " + "Requested bounded behavior. " * 90 + "Include its default and exceptions.  "
    model = BatchModel(batch=facet_batch)
    report = batch_controller(Search(), model, coverage_mode="facets", planning_mode=planning_mode,
                              limits=limits(max_rounds=1, max_context_chars=16000)).run(topic)
    assert report["topic"] == topic
    assert report["stop_reason"] == "coverage_complete"
    assert all(payload["topic"] == topic for _, payload, _ in model.calls)
    if planning_mode == "direct":
        assert model.calls[-1][1]["questions"][0]["question"] == topic


def test_facets_cannot_drop_original_request_to_fit_context_limit():
    model = BatchModel(batch=facet_batch)
    topic = "Requested aspect " * 1000 + " with a final required qualifier."
    report = batch_controller(Search(), model, coverage_mode="facets", limits=limits(max_rounds=1)).run(topic)
    assert report["topic"] == topic and report["stop_reason"] == "max_context_chars"
    assert model.calls == []
    assert report["questions"][0]["status"] == "unresolved"


def test_missing_aspect_survives_long_seed_in_targeted_followup():
    topic = "A long user retrieval seed " * 60
    missing = "The requested condition for the default behavior"
    model = BatchModel(batch=lambda payload: facet_batch(payload, status="incomplete", missing_aspects=[missing]))
    search = Search()
    report = batch_controller(search, model, coverage_mode="facets", planning_mode="direct",
                              limits=limits(max_context_chars=12000)).run(topic)
    assert len(search.calls) == 2
    assert search.calls[1][0].startswith(missing) and len(search.calls[1][0]) <= 1000
    assert search.calls[1][0] != search.calls[0][0]
    assert report["questions"][0]["status"] == "unresolved"


def test_unavailable_coverage_uses_distinct_bounded_followup_even_with_maximum_query_seed():
    search = Search()
    # The judge deliberately omits coverage but returns valid claim judgments.
    # No discarded extractor suggestion may authorize completeness or bypass
    # the fallback for the original requested question.
    model = BatchModel(extract=lambda _p, rows, _n: {"claims": [claim(rows[0])],
        "follow_up_queries": [{"question_id": "Q1", "query": "unrelated background", "reason": "Optional expansion."}]})
    topic = "A long requested bounded task " * 60
    report = batch_controller(search, model, coverage_mode="facets", planning_mode="direct",
                              limits=limits(max_context_chars=12000)).run(topic)
    assert len(search.calls) == 2
    assert len(search.calls[0][0]) == 1000
    assert search.calls[1][0].startswith("primary source evidence ")
    assert len(search.calls[1][0]) <= 1000 and search.calls[1][0] != search.calls[0][0]
    assert all(entry["verdict"] == "supported" for entry in report["claims"])
    assert report["questions"][0]["coverage_validation"] == "invalid"
    assert report["questions"][0]["status"] == "unresolved"
    assert report["stop_reason"] != "no_progress"


@pytest.mark.parametrize("mode", [None, True, "automatic", []])
def test_unknown_coverage_modes_rejected_without_callbacks(mode):
    with pytest.raises(ValueError, match="coverage_mode"):
        ResearchController(Search(), Model(), coverage_mode=mode)


def test_facets_require_batch_and_legacy_payload_remains_unchanged():
    with pytest.raises(ValueError, match="requires judgment_mode batch"):
        individual_controller(Search(), Model(), coverage_mode="facets")
    model = BatchModel()
    report = batch_controller(Search(), model, limits=limits(max_rounds=1)).run(TOPIC)
    assert report["stop_reason"] == "coverage_complete" and "coverage_mode" not in report
    assert all("coverage_mode" not in payload and "coverage_gaps" not in payload for _, payload, _ in model.calls)


@pytest.mark.parametrize("max_searches", [1, 2])
def test_search_many_reserves_logical_queries_and_collects_packets_in_order(max_searches):
    calls = []
    def search_many(queries, *, timeout_s):
        calls.append((queries, timeout_s))
        return [packet(f"Synthetic result for {query}", urls=[f"https://example.org/{i}"])
                for i, query in enumerate(queries)]
    model = BatchModel(plan={"questions": [{"question": "First?", "query": "first"},
        {"question": "Second?", "query": "second"}]})
    report = batch_controller(lambda *_a, **_kw: pytest.fail("Single search used despite batch hook"), model,
        search_many=search_many, limits=limits(max_rounds=1, max_searches=max_searches, max_context_chars=8000)).run(TOPIC)
    assert len(calls) == 1 and calls[0][0] == ["first", "second"][:max_searches]
    assert 0 < calls[0][1] <= 60
    assert report["metrics"]["search_calls"] == max_searches
    assert [row["excerpt"] for row in report["evidence_packet"]["evidence"]] == [
        f"Synthetic result for {query}" for query in ["first", "second"][:max_searches]]


@pytest.mark.parametrize("response", [None, {}, [], [packet()], [packet(), packet(), packet()]])
def test_mismatched_search_many_output_fails_every_admitted_query_visibly(response):
    model = BatchModel(plan={"questions": [{"question": "First?", "query": "first"},
        {"question": "Second?", "query": "second"}]})
    report = batch_controller(Search(), model, search_many=lambda *_a, **_kw: response,
                              limits=limits(max_rounds=1)).run(TOPIC)
    assert report["metrics"]["search_calls"] == report["metrics"]["search_failures"] == 2
    assert report["evidence_packet"]["evidence"] == []
    assert all(event["batch_error"] == "invalid_batch_result" and event["status"] == "error"
               for event in report["history"][0]["searches"])


def test_search_many_partial_failure_does_not_discard_other_query_evidence_or_retry():
    calls = []
    def search_many(queries, **_kwargs):
        calls.append(queries)
        return [None, packet(SECOND)]
    model = BatchModel(plan={"questions": [{"question": "First?", "query": "first"},
        {"question": "Second?", "query": "second"}]})
    report = batch_controller(Search(), model, search_many=search_many, limits=limits(max_rounds=1)).run(TOPIC)
    assert calls == [["first", "second"]]
    assert report["metrics"]["search_calls"] == 2 and report["metrics"]["search_failures"] == 1
    assert report["evidence_packet"]["evidence"][0]["excerpt"] == SECOND
    assert [event["status"] for event in report["history"][0]["searches"]] == ["error", "ok"]


@pytest.mark.parametrize("max_searches", [0, 2])
def test_search_many_never_collects_or_synthesizes_after_deadline(max_searches):
    now, calls = [0.0], []
    def search_many(queries, **_kwargs):
        calls.append(queries)
        now[0] += 61
        return [packet() for _query in queries]
    model = BatchModel(plan={"questions": [{"question": "First?", "query": "first"},
        {"question": "Second?", "query": "second"}]})
    report = batch_controller(Search(), model, search_many=search_many, clock=lambda: now[0],
                              limits=limits(max_searches=max_searches)).run(TOPIC)
    assert len(calls) == bool(max_searches)
    assert report["evidence_packet"]["evidence"] == []
    assert [stage for stage, _, _ in model.calls] == ["plan"]
    assert report["stop_reason"] == ("max_seconds" if max_searches else "max_searches")
    assert report["metrics"]["search_calls"] == max_searches


def test_search_many_error_is_bounded_sanitized_and_never_retried():
    calls = []
    def search_many(queries, **_kwargs):
        calls.append(queries)
        raise RuntimeError("DUMMY_BATCH_SECRET")
    report = batch_controller(Search(), BatchModel(), search_many=search_many,
                              limits=limits(max_rounds=1)).run(TOPIC)
    assert len(calls) == report["metrics"]["search_failures"] == 1
    assert "DUMMY_BATCH_SECRET" not in json.dumps(report)
    with pytest.raises(TypeError, match="search_many"):
        ResearchController(Search(), Model(), search_many=True)


def test_explicit_batch_assesses_eight_claims_with_three_callbacks_and_matches_individual():
    def extract(_payload, rows, _round):
        return {"claims": [claim(rows[0], text=f"Synthetic claim {i}") for i in range(8)]}

    def verdict(entry):
        return "contradicted" if entry["text"].endswith("3") else "supported"

    def batch(payload):
        # Reverse order proves matching uses exact claim IDs, not position.
        return {"judgments": [{"claim_id": entry["claim_id"], "verdict": verdict(entry),
                               "reason": "Scripted outcome for comparison."}
                              for entry in reversed(payload["claims"])]}

    batched = BatchModel(extract=extract, batch=batch)
    individual = Model(extract=extract, judge=lambda payload: {
        "verdict": verdict(payload["claim"]), "reason": "Scripted outcome for comparison."})
    bounds = limits(max_rounds=1, max_claims=8, max_model_calls=10, max_context_chars=10000)
    batch_report = batch_controller(Search(), batched, limits=bounds).run(TOPIC)
    individual_report = individual_controller(Search(), individual, limits=bounds).run(TOPIC)
    assert [stage for stage, _, _ in batched.calls] == ["plan", "extract", "judge_batch"]
    assert batch_report["metrics"]["model_calls"] == 3
    assert individual_report["metrics"]["model_calls"] == 10
    assert [(entry["text"], entry["verdict"]) for entry in batch_report["claims"]] == [
        (entry["text"], entry["verdict"]) for entry in individual_report["claims"]]
    assert batch_report["questions"][0]["status"] == individual_report["questions"][0]["status"] == "unresolved"
    assert batch_report["judgment_mode"] == "batch"
    event = next(entry for entry in batch_report["history"][0]["model_events"] if entry["stage"] == "judge_batch")
    assert event["claim_ids"] == [entry["claim_id"] for entry in batch_report["claims"]]


def test_valid_batch_resolves_all_questions_and_has_matching_attribution_audit():
    model = BatchModel()
    report = batch_controller(Search(), model, limits=limits(max_rounds=1)).run(TOPIC)
    assert report["stop_reason"] == "coverage_complete"
    assert report["claims"][0]["verdict"] == "supported"
    assert evidence_audit.audit_claims(report["evidence_packet"], report["claim_ledger"])["structural_status"] == "valid"


def test_batch_followup_uses_one_assessment_per_round_and_retains_prior_decisions():
    def extract(_payload, rows, round_number):
        row = next(row for row in rows if (SECOND if round_number == 2 else FIRST) == row["excerpt"])
        return {"claims": [claim(row, text="Accuracy was measured.")],
                "follow_up_queries": [] if round_number == 2 else [{"question_id": "Q1", "query": "independent synthetic accuracy result",
                                        "reason": "The first source lacks a measurement."}]}

    def batch(payload):
        measured = any(row["excerpt"] == SECOND for row in payload["evidence"])
        return {"judgments": [{"claim_id": entry["claim_id"],
                               "verdict": "supported" if measured else "insufficient_evidence",
                               "reason": "Scripted contextual outcome."} for entry in payload["claims"]]}

    model, search = BatchModel(extract=extract, batch=batch), Search(packet(FIRST), packet(SECOND))
    report = batch_controller(search, model, limits=limits()).run(TOPIC)
    assert [stage for stage, _, _ in model.calls] == ["plan", "extract", "judge_batch", "extract", "judge_batch"]
    assert [query for query, _ in search.calls] == ["synthetic accuracy evidence", "independent synthetic accuracy result"]
    assert report["history"][0]["claims"][0]["verdict"] == "insufficient_evidence"
    assert report["history"][1]["claims"][0]["verdict"] == "supported"
    assert report["stop_reason"] == "coverage_complete"


def test_batch_question_ids_remain_distinct_when_judgments_arrive_out_of_order():
    def batch(payload):
        assert {entry["question_id"] for entry in payload["questions"]} == {"Q1", "Q2"}
        return {"judgments": [{"claim_id": entry["claim_id"],
                               "verdict": "supported" if entry["question_id"] == "Q2" else "insufficient_evidence",
                               "reason": "Scripted question-specific outcome."} for entry in reversed(payload["claims"])]}

    model = BatchModel(plan={"questions": [{"question": "Accuracy?", "query": "accuracy evidence"},
                                          {"question": "Latency?", "query": "latency evidence"}]},
        extract=lambda _p, rows, _n: {"claims": [claim(rows[0], question_id="Q1", text="Accuracy claim."),
                                                claim(rows[0], question_id="Q2", text="Latency claim.")]}, batch=batch)
    report = batch_controller(Search(), model, limits=limits(max_rounds=1)).run(TOPIC)
    assert [entry["status"] for entry in report["questions"]] == ["unresolved", "resolved"]
    assert [entry["verdict"] for entry in report["claims"]] == ["insufficient_evidence", "supported"]


@pytest.mark.parametrize("bad_batch", [
    {}, {"judgments": "supported"}, {"judgments": [None]},
    {"judgments": [{"claim_id": "C9999", "verdict": "supported", "reason": "Unknown ID."}]},
    {"judgments": [{"claim_id": [], "verdict": "supported", "reason": "Invalid ID."}]},
    {"judgments": [{"claim_id": "C0001", "verdict": [], "reason": "Invalid type."}]},
    {"judgments": [{"claim_id": "C0001", "verdict": "verified", "reason": "Invalid enum."}]},
    {"judgments": [{"claim_id": "C0001", "verdict": "supported", "reason": " "}]},
    RuntimeError("DUMMY_BATCH_SECRET"),
])
def test_invalid_or_failed_batch_cannot_resolve_coverage_or_trigger_individual_fallback(bad_batch):
    model = BatchModel(batch=bad_batch)
    report = batch_controller(Search(), model, limits=limits(max_rounds=1)).run(TOPIC)
    assert report["questions"][0]["status"] == "unresolved"
    assert all(entry["verdict"] == "insufficient_evidence" for entry in report["claims"])
    assert [stage for stage, _, _ in model.calls] == ["plan", "extract", "judge_batch"]
    assert "DUMMY_BATCH_SECRET" not in json.dumps(report)


@pytest.mark.parametrize("response_kind", ["duplicate", "missing", "mixed_malformed"])
def test_partial_or_ambiguous_batch_never_promotes_unassessed_claims(response_kind):
    def batch(payload):
        first = {"claim_id": payload["claims"][0]["claim_id"], "verdict": "supported", "reason": "Scripted support."}
        judgments = [first]
        if response_kind == "duplicate":
            judgments.append(copy.deepcopy(first))
        elif response_kind == "mixed_malformed":
            judgments.append({"claim_id": payload["claims"][1]["claim_id"], "verdict": "supported"})
        return {"judgments": judgments}

    model = BatchModel(extract=lambda _p, rows, _n: {"claims": [
        claim(rows[0], text="First synthetic claim."), claim(rows[0], text="Second synthetic claim.")]}, batch=batch)
    report = batch_controller(Search(), model, limits=limits(max_rounds=1)).run(TOPIC)
    assert report["questions"][0]["status"] == "unresolved"
    if response_kind == "missing":
        assert [entry["verdict"] for entry in report["claims"]] == ["supported", "insufficient_evidence"]
    else:
        assert all(entry["verdict"] == "insufficient_evidence" for entry in report["claims"])


def test_batch_receives_only_attributable_claims_and_still_sees_uncited_correction():
    correction = "Correction: accuracy was not measured in this synthetic experiment."

    def extract(_p, rows, _n):
        return {"claims": [claim(rows[0], text="Accuracy improved."),
                           claim(rows[0], text="A fabricated claim.", quote="INVENTED_QUOTE")]}

    def batch(payload):
        assert len(payload["claims"]) == 1
        assert correction in [row["excerpt"] for row in payload["evidence"]]
        return {"judgments": [{"claim_id": payload["claims"][0]["claim_id"],
                               "verdict": "contradicted", "reason": "The uncited correction refutes the claim."}]}

    report = batch_controller(Search(packet(FIRST, correction)), BatchModel(extract=extract, batch=batch),
                                limits=limits(max_rounds=1)).run(TOPIC)
    assert [entry["verdict"] for entry in report["claims"]] == ["contradicted", "insufficient_evidence"]
    assert report["claims"][1]["structural_status"] == "invalid"
    assert report["questions"][0]["status"] == "unresolved"


def test_batch_deadline_and_attempt_budget_fail_closed_without_individual_retry():
    now = [0.0]

    def late_batch(payload):
        now[0] += 61
        return {"judgments": [{"claim_id": entry["claim_id"], "verdict": "supported", "reason": "Late support."}
                              for entry in payload["claims"]]}

    late = BatchModel(batch=late_batch)
    report = batch_controller(Search(), late, limits=limits(max_rounds=1), clock=lambda: now[0]).run(TOPIC)
    assert report["stop_reason"] == "max_seconds"
    assert report["claims"][0]["verdict"] == "insufficient_evidence"
    limited = BatchModel()
    report = batch_controller(Search(), limited, limits=limits(max_rounds=1, max_model_calls=2)).run(TOPIC)
    assert report["stop_reason"] == "max_model_calls"
    assert [stage for stage, _, _ in limited.calls] == ["plan", "extract"]
    assert report["claims"][0]["verdict"] == "insufficient_evidence"


def test_batch_context_protects_all_cited_spans_and_records_omitted_competing_rows():
    # All rows are short enough to reach extraction. Repeating a long claim
    # consumes judge context and forces omission of uncited rows only.
    texts = [f"Background source {i}." for i in range(8)]
    texts[-2:] = ["First exact citation.", "Second exact citation."]
    observed = []

    def extract(_payload, rows, _round):
        return {"claims": [claim(rows[-2], text="A" * 350), claim(rows[-1], text="B" * 350)]}

    def batch(payload):
        observed.append(payload)
        index = {row["evidence_id"]: row for row in payload["evidence"]}
        for entry in payload["claims"]:
            for citation in entry["citations"]:
                assert citation["quote"] in index[citation["evidence_id"]]["excerpt"]
        return {"judgments": [{"claim_id": entry["claim_id"], "verdict": "supported", "reason": "Scripted support."}
                              for entry in payload["claims"]]}

    report = batch_controller(Search(packet(*texts)), BatchModel(extract=extract, batch=batch),
        limits=limits(max_rounds=1, max_context_chars=2200)).run(TOPIC)
    assert observed
    assert len(json.dumps(observed[0], ensure_ascii=False, separators=(",", ":"))) <= 2200
    event = next(entry for entry in report["history"][0]["model_events"] if entry["stage"] == "judge_batch")
    assert event["evidence_context_omitted"] > 0
    assert {entry["evidence_id"] for entry in event["evidence_context"]}.issuperset(
        citation["evidence_id"] for entry in report["claims"] for citation in entry["citations"])


def test_batch_overlarge_essential_claims_fail_closed_instead_of_using_individual_calls():
    def extract(_payload, rows, _round):
        return {"claims": [claim(rows[0], text="A" * 1200), claim(rows[0], text="B" * 1200)]}

    model = BatchModel(extract=extract)
    report = batch_controller(Search(), model, limits=limits(max_rounds=1, max_context_chars=1800)).run(TOPIC)
    assert report["stop_reason"] == "max_context_chars"
    assert [stage for stage, _, _ in model.calls] == ["plan", "extract"]
    assert all(entry["verdict"] == "insufficient_evidence" for entry in report["claims"])


@pytest.mark.parametrize("mode", ["automatic", None, []])
def test_invalid_judgment_modes_are_rejected_before_work(mode):
    with pytest.raises(ValueError, match="judgment_mode"):
        ResearchController(Search(), BatchModel(), judgment_mode=mode)


def test_default_controller_keeps_individual_judgment_until_batch_is_selected():
    model = Model()
    report = ResearchController(Search(), model, limits=limits(max_rounds=1)).run(TOPIC)
    assert report["judgment_mode"] == "individual"
    assert [stage for stage, _, _ in model.calls] == ["plan", "extract", "judge"]


def test_atomic_group_preserves_supported_fact_when_sibling_clause_is_unverified():
    def extract(payload, rows, _round):
        assert payload["judgment_mode"] == "batch"
        citation = {"evidence_id": rows[0]["evidence_id"], "quote": rows[0]["excerpt"]}
        return {"claims": [{"question_id": "Q1", "facts": [
            {"text": "The synthetic experiment reduced latency.", "citations": [citation]},
            {"text": "The synthetic experiment always improves accuracy.", "citations": [citation]},
        ]}], "follow_up_queries": []}

    def batch(payload):
        assert len(payload["claims"]) == 2
        return {"judgments": [{"claim_id": entry["claim_id"],
            "verdict": "supported" if "reduced latency" in entry["text"] else "insufficient_evidence",
            "reason": "Assess each original qualified fact independently against the evidence."}
            for entry in reversed(payload["claims"])]}

    model = BatchModel(extract=extract, batch=batch)
    report = batch_controller(Search(), model, limits=limits(max_rounds=1, max_model_calls=3)).run(TOPIC)
    assert [entry["verdict"] for entry in report["claims"]] == ["supported", "insufficient_evidence"]
    assert report["questions"][0]["status"] == "unresolved"
    assert report["citation_audit"]["structural_status"] == "valid"
    assert {entry["extraction_group_id"] for entry in report["claims"]} == {"G0001"}
    assert {entry["extraction_group_id"] for entry in report["claim_ledger"]["claims"]} == {"G0001"}
    assert [stage for stage, _, _ in model.calls] == ["plan", "extract", "judge_batch"]


def test_six_groups_of_six_facts_share_one_batch_call_and_keep_unique_ids():
    def extract(_payload, rows, _round):
        citation = {"evidence_id": rows[0]["evidence_id"], "quote": rows[0]["excerpt"]}
        return {"claims": [{"question_id": "Q1", "facts": [
            {"text": f"Independent fact {group}/{fact}.", "citations": [citation]}
            for fact in range(6)]} for group in range(6)]}

    model = BatchModel(extract=extract)
    report = batch_controller(Search(), model, limits=limits(max_rounds=1, max_claims=6,
        max_context_chars=24000, max_model_calls=3)).run(TOPIC)
    assert len(report["claims"]) == 36
    assert len({entry["claim_id"] for entry in report["claims"]}) == 36
    assert len({entry["extraction_group_id"] for entry in report["claims"]}) == 6
    assert all(entry["verdict"] == "supported" for entry in report["claims"])
    assert report["stop_reason"] == "coverage_complete"
    assert [stage for stage, _, _ in model.calls] == ["plan", "extract", "judge_batch"]
    assert len(model.calls[-1][1]["claims"]) == 36


@pytest.mark.parametrize("mutation", ["empty", "too_many", "text_budget", "whitespace_budget", "missing_citation",
    "unknown_fact_key", "unknown_group_key", "citation_pair_budget", "wrong_facts_type"])
def test_malformed_atomic_group_is_rejected_whole_instead_of_truncated_or_partly_promoted(mutation):
    def extract(_payload, rows, _round):
        citation = {"evidence_id": rows[0]["evidence_id"], "quote": rows[0]["excerpt"]}
        fact = {"text": "A bounded independent fact.", "citations": [citation]}
        group = {"question_id": "Q1", "facts": [copy.deepcopy(fact), copy.deepcopy(fact)]}
        if mutation == "empty":
            group["facts"] = []
        elif mutation == "too_many":
            group["facts"] = [copy.deepcopy(fact) for _ in range(7)]
        elif mutation == "text_budget":
            group["facts"][1]["text"] = "x" * 2000
        elif mutation == "whitespace_budget":
            group["facts"][1]["text"] += " " * 2000
        elif mutation == "missing_citation":
            group["facts"][1]["citations"] = []
        elif mutation == "unknown_fact_key":
            group["facts"][1]["verdict"] = "supported"
        elif mutation == "unknown_group_key":
            group["verdict"] = "supported"
        elif mutation == "citation_pair_budget":
            group["facts"][0]["citations"] = [{"evidence_id": f"E{n:04d}", "quote": "Observed text."} for n in range(8)]
            group["facts"][1]["citations"] = [{"evidence_id": "E9999", "quote": "Different observed text."}]
        elif mutation == "wrong_facts_type":
            group["facts"] = "not a list"
        return {"claims": [group]}

    model = BatchModel(extract=extract)
    report = batch_controller(Search(), model, limits=limits(max_rounds=1)).run(TOPIC)
    assert report["claims"] == []
    assert report["questions"][0]["extraction_validation_failed"] is True
    assert report["questions"][0]["status"] == "unresolved"
    assert any(event["status"] == "invalid_fact_group" for event in report["history"][0]["model_events"])
    assert [stage for stage, _, _ in model.calls] == ["plan", "extract"]


def test_atomic_fact_quote_attribution_is_checked_before_its_semantic_assessment():
    def extract(_payload, rows, _round):
        citation = {"evidence_id": rows[0]["evidence_id"], "quote": rows[0]["excerpt"]}
        return {"claims": [{"question_id": "Q1", "facts": [
            {"text": "The synthetic experiment reduced latency.", "citations": [citation]},
            {"text": "A fabricated fact.", "citations": [{**citation, "quote": "Invented quotation."}]},
        ]}]}

    def batch(payload):
        assert len(payload["claims"]) == 1
        assert payload["claims"][0]["text"] == "The synthetic experiment reduced latency."
        return {"judgments": [{"claim_id": payload["claims"][0]["claim_id"],
            "verdict": "supported", "reason": "Only the attributable fact is assessed."}]}

    report = batch_controller(Search(), BatchModel(extract=extract, batch=batch), limits=limits(max_rounds=1)).run(TOPIC)
    assert report["claims"][0]["verdict"] == "supported"
    assert report["claims"][1]["structural_status"] == "invalid"
    assert report["claims"][1]["verdict"] == "insufficient_evidence"
    assert report["questions"][0]["status"] == "unresolved"


def test_individual_mode_does_not_silently_switch_to_nested_atomic_extraction():
    def extract(payload, rows, _round):
        assert payload["judgment_mode"] == "individual"
        citation = {"evidence_id": rows[0]["evidence_id"], "quote": rows[0]["excerpt"]}
        return {"claims": [{"question_id": "Q1", "facts": [{"text": "A fact.", "citations": [citation]}]}]}

    model = Model(extract=extract)
    report = individual_controller(Search(), model, limits=limits(max_rounds=1)).run(TOPIC)
    assert not report["claims"]
    assert report["questions"][0]["status"] == "unresolved"
    assert [stage for stage, _, _ in model.calls] == ["plan", "extract"]


def test_atomic_facts_are_freshly_rejudged_after_new_competing_evidence():
    correction = "Correction: the synthetic experiment increased latency."

    def extract(payload, rows, round_number):
        original = next(row for row in rows if FIRST in row["excerpt"])
        citation = {"evidence_id": original["evidence_id"], "quote": FIRST}
        if round_number == 2:
            assert {entry["text"] for entry in payload["previous_claims"]} == {
                "The synthetic experiment reduced latency.", "Accuracy was not measured."}
        return {"claims": [{"question_id": "Q1", "facts": [
            {"text": "The synthetic experiment reduced latency.", "citations": [citation]},
            {"text": "Accuracy was not measured.", "citations": [citation]},
        ]}], "follow_up_queries": [{"question_id": "Q1", "query": "synthetic latency correction",
            "reason": "Check the requested result against an independent correction."}] if round_number == 1 else []}

    def batch(payload):
        corrected = any(row["excerpt"] == correction for row in payload["evidence"])
        return {"judgments": [{"claim_id": entry["claim_id"],
            "verdict": "contradicted" if corrected and "reduced latency" in entry["text"] else "supported",
            "reason": "Assess the current fact against all supplied competing evidence."}
            for entry in payload["claims"]]}

    model = BatchModel(extract=extract, batch=batch)
    report = batch_controller(Search(packet(FIRST), packet(correction)), model,
        limits=limits(max_model_calls=5, max_context_chars=6000)).run(TOPIC)
    assert all(entry["verdict"] == "supported" for entry in report["history"][0]["claims"])
    assert [entry["verdict"] for entry in report["claims"]] == ["contradicted", "supported"]
    assert {entry["extraction_group_id"] for entry in report["claims"]} == {"G0002"}
    assert report["questions"][0]["status"] == "unresolved"
    assert [stage for stage, _, _ in model.calls] == ["plan", "extract", "judge_batch", "extract", "judge_batch"]


@pytest.mark.parametrize("field", ["claims", "previous_claims"])
def test_citation_interning_round_trip_preserves_exact_complete_state_and_source_identity(field):
    quote = "Exact qualified evidence with Unicode \u03b1. " * 15
    first = {"evidence_id": "E0001", "quote": quote}
    other_source = {"evidence_id": "E0002", "quote": quote}
    other_quote = {"evidence_id": "E0001", "quote": quote + "Different qualifier."}
    payload = {"topic": "Original untouched question", "questions": [{"question_id": "Q1", "question": TOPIC}],
        "evidence": [{"evidence_id": "E0001", "excerpt": quote + "Different qualifier."},
                     {"evidence_id": "E0002", "excerpt": quote}],
        field: [{"claim_id": f"C{n:04d}", "question_id": "Q1", "text": f"Qualified fact {n}.",
                 "citations": [first, other_source, first, other_quote]} for n in range(6)]}
    original = copy.deepcopy(payload)
    compact = _intern_citation_payload(payload, field)
    assert payload == original
    assert len(compact["citation_table"]) == 3
    assert compact[field][0]["citation_refs"] == ["R0001", "R0002", "R0001", "R0003"]
    assert compact["citation_table"][0]["evidence_id"] == "E0001"
    assert compact["citation_table"][1]["evidence_id"] == "E0002"
    assert _expand_citation_payload(compact, field) == original
    assert _intern_citation_payload(compact, field) == compact
    assert len(json.dumps(compact, ensure_ascii=False).encode()) < len(json.dumps(original, ensure_ascii=False).encode())


def test_unique_short_citation_keeps_the_smaller_inline_encoding():
    payload = {"claims": [{"claim_id": "C1", "text": "Fact.",
        "citations": [{"evidence_id": "E1", "quote": "Exact."}]}]}
    assert _intern_citation_payload(payload, "claims") == payload
    assert "citation_table" not in _intern_citation_payload(payload, "claims")


@pytest.mark.parametrize("mutation", ["missing_table", "unknown_ref", "duplicate_id", "pair_alias",
    "inline_and_refs", "unused_row", "nonlist_refs", "empty_table", "missing_refs"])
def test_ambiguous_or_dangling_citation_references_fail_closed_even_below_context_cap(mutation):
    row = {"citation_id": "R0001", "evidence_id": "E1", "quote": "Exact source quotation."}
    payload = {"claims": [{"claim_id": "C1", "text": "Fact.", "citation_refs": ["R0001"]}],
               "citation_table": [row], "evidence": []}
    if mutation == "missing_table":
        payload.pop("citation_table")
    elif mutation == "unknown_ref":
        payload["claims"][0]["citation_refs"] = ["R9999"]
    elif mutation == "duplicate_id":
        payload["citation_table"].append(copy.deepcopy(row))
    elif mutation == "pair_alias":
        payload["citation_table"].append({**row, "citation_id": "R0002"})
        payload["claims"][0]["citation_refs"].append("R0002")
    elif mutation == "inline_and_refs":
        payload["claims"][0]["citations"] = [{"evidence_id": "E1", "quote": row["quote"]}]
    elif mutation == "unused_row":
        payload["citation_table"].append({**row, "citation_id": "R0002", "evidence_id": "E2"})
    elif mutation == "nonlist_refs":
        payload["claims"][0]["citation_refs"] = "R0001"
    elif mutation == "empty_table":
        payload["citation_table"] = []
    elif mutation == "missing_refs":
        payload["claims"][0].pop("citation_refs")
    with pytest.raises(ValueError):
        _expand_citation_payload(payload, "claims")
    controller = batch_controller(Search(), BatchModel(), limits=limits(max_context_chars=24000))
    assert controller._fit_payload("judge_batch", payload) is None


@pytest.mark.parametrize("two_rounds", [False, True])
def test_compact_citations_fit_36_facts_and_complete_quote_union_without_losing_competing_context(two_rounds):
    quotes = [f"Qualified synthetic statement {n}: " + chr(65 + n) * 580 for n in range(4)]
    texts = [quotes[0] + " Intervening context. " + quotes[1],
             quotes[2] + " Additional context. " + quotes[3],
             "Uncited competing source context is retained in full."]
    observed = []

    def extract(payload, rows, round_number):
        if round_number == 2:
            assert len(payload["previous_claims"]) == 36
            assert len(payload["citation_table"]) == 4
            inline = _expand_citation_payload(payload, "previous_claims")
            assert all(len(entry["citations"]) == 4 for entry in inline["previous_claims"])
            assert all(text in [row["excerpt"] for row in rows] for text in texts)
        citations = [{"evidence_id": next(row["evidence_id"] for row in rows if quote in row["excerpt"]),
                      "quote": quote} for quote in quotes]
        return {"claims": [{"question_id": "Q1", "facts": [
            {"text": f"Independent bounded fact {group}/{n}.", "citations": citations}
            for n in range(6)]} for group in range(6)],
            "follow_up_queries": [{"question_id": "Q1", "query": "independent qualified verification",
                "reason": "A required independent verification remains."}] if two_rounds and round_number == 1 else []}

    def batch(payload):
        assert len(payload["claims"]) == 36
        assert len(payload["citation_table"]) == 4
        inline = _expand_citation_payload(payload, "claims")
        assert len(json.dumps(inline, ensure_ascii=False, separators=(",", ":"))) > 24000
        assert len(json.dumps(payload, ensure_ascii=False, separators=(",", ":"))) <= 24000
        assert {row["excerpt"] for row in payload["evidence"]} == set(texts)
        for entry in inline["claims"]:
            assert [citation["quote"] for citation in entry["citations"]] == quotes
            for citation in entry["citations"]:
                source = next(row for row in inline["evidence"] if row["evidence_id"] == citation["evidence_id"])
                assert citation["quote"] in source["excerpt"]
        observed.append(payload)
        return {"judgments": [{"claim_id": entry["claim_id"], "verdict": "supported",
            "reason": "Scripted assessment of each exact qualified fact."} for entry in payload["claims"]]}

    model = BatchModel(extract=extract, batch=batch)
    report = batch_controller(Search(packet(*texts)), model,
        limits=limits(max_claims=6, max_context_chars=24000)).run(TOPIC)
    assert len(observed) == (2 if two_rounds else 1)
    assert report["stop_reason"] == "coverage_complete"
    assert len(report["claims"]) == 36
    assert all("citations" in entry and "citation_refs" not in entry for entry in report["claim_ledger"]["claims"])
    assert report["citation_audit"]["structural_status"] == "valid"
    assert report["metrics"]["model_calls"] == (5 if two_rounds else 3)
    assert report["metrics"]["model_citation_interning_saved_bytes"] > 40000
    events = [entry for turn in report["history"] for entry in turn["model_events"] if "citation_table_rows" in entry]
    assert sum(entry["citation_interning_saved_bytes"] for entry in events) == report["metrics"]["model_citation_interning_saved_bytes"]


def test_genuinely_unique_essential_context_still_overflows_after_citation_compaction():
    texts = [f"Unique qualified synthetic statement {n}: " + chr(65 + n % 26) * 560 for n in range(24)]

    def extract(_payload, rows, _round):
        assert len(rows) == 24
        return {"claims": [{"question_id": "Q1", "facts": [
            {"text": f"Independent qualified fact {group}/{n}.",
             "citations": [{"evidence_id": rows[group * 4 + n % 4]["evidence_id"],
                            "quote": rows[group * 4 + n % 4]["excerpt"]}]}
            for n in range(6)]} for group in range(6)]}

    model = BatchModel(extract=extract)
    report = batch_controller(Search(packet(*texts)), model,
        limits=limits(max_rounds=1, max_claims=6, max_evidence=40, max_context_chars=24000)).run(TOPIC)
    assert len(report["claims"]) == 36
    assert report["stop_reason"] == "max_context_chars"
    assert all(entry["verdict"] == "insufficient_evidence" for entry in report["claims"])
    assert [stage for stage, _, _ in model.calls] == ["plan", "extract"]


def test_direct_planning_preserves_entire_untouched_topic_and_skips_only_the_plan_callback():
    topic = "  Investigate all requested facets: " + "qualified subject; " * 140 + " final requested facet.  "

    def extract(payload, rows, _round):
        assert payload["topic"] == topic
        assert payload["questions"][0]["question"] == topic
        return {"claims": [claim(rows[0])], "follow_up_queries": []}

    search, model = Search(), Model(extract=extract)
    report = ResearchController(search, model, planning_mode="direct", limits=limits(max_context_chars=12000)).run(topic)
    assert report["topic"] == topic
    assert report["questions"][0]["question"] == topic
    assert search.calls[0][0] == topic.strip()[:1000]
    assert report["planning_events"] == [{"stage": "plan", "status": "direct_seed",
        "initial_query_truncated": True, "question_chars": len(topic), "query_chars": 1000}]
    assert report["planning_mode"] == "direct"
    assert [stage for stage, _, _ in model.calls] == ["extract", "judge"]
    assert report["metrics"]["model_calls"] == 2


@pytest.mark.parametrize("mode", [None, [], True, "auto"])
def test_invalid_planning_modes_are_rejected_before_any_callback(mode):
    with pytest.raises(ValueError, match="planning_mode"):
        ResearchController(Search(), Model(), planning_mode=mode)


def test_direct_planning_does_not_bypass_model_or_time_budgets():
    model = BatchModel()
    report = ResearchController(Search(), model, judgment_mode="batch", planning_mode="direct",
        limits=limits(max_model_calls=1)).run(TOPIC)
    assert report["stop_reason"] == "max_model_calls"
    assert report["metrics"]["model_calls"] == 1
    assert all(entry["verdict"] == "insufficient_evidence" for entry in report["claims"])
    assert [stage for stage, _, _ in model.calls] == ["extract"]
    search, model = Search(), BatchModel()
    report = ResearchController(search, model, planning_mode="direct", limits=limits(max_seconds=0)).run(TOPIC)
    assert report["stop_reason"] == "max_seconds"
    assert search.calls == [] and model.calls == []


def test_direct_oversized_topic_fails_context_limit_without_dropping_requested_facets():
    topic = "First required facet. " + "x" * 5000 + " Final required facet."
    model = BatchModel()
    report = ResearchController(Search(), model, judgment_mode="batch", planning_mode="direct",
        limits=limits(max_context_chars=4000)).run(topic)
    assert report["topic"] == topic and report["questions"][0]["question"] == topic
    assert report["stop_reason"] == "max_context_chars"
    assert model.calls == []


@pytest.mark.parametrize("mode", ["individual", "batch"])
def test_supported_subset_with_declared_gap_continues_until_a_new_extract_clears_it(mode):
    def extract(_payload, rows, round_number):
        return {"claims": [claim(rows[0])], "follow_up_queries": [] if round_number == 2 else [
            {"question_id": "Q1", "query": "missing synthetic operational detail",
             "reason": "A requested operational detail is absent from these excerpts."}]}

    model = BatchModel(extract=extract) if mode == "batch" else Model(extract=extract)
    search = Search()
    report = ResearchController(search, model, judgment_mode=mode, limits=limits()).run(TOPIC)
    assert [query for query, _ in search.calls] == ["synthetic accuracy evidence", "missing synthetic operational detail"]
    assert report["history"][0]["claims"][0]["verdict"] == "supported"
    assert report["history"][0]["unresolved_question_ids"] == ["Q1"]
    assert report["history"][1]["unresolved_question_ids"] == []
    assert report["questions"][0]["extraction_gap_reasons"] == []
    assert report["stop_reason"] == "coverage_complete"
    judge = "judge_batch" if mode == "batch" else "judge"
    assert [stage for stage, _, _ in model.calls] == ["plan", "extract", judge, "extract", judge]


@pytest.mark.parametrize("gaps", [
    None, "malformed", [None],
    [{"question_id": "Q999", "query": "unknown gap", "reason": "Unknown question."}],
    [{"question_id": [], "query": "invalid identifier", "reason": "Malformed question ID."}],
    [{"question_id": "Q1", "query": [], "reason": "Malformed query."}],
    [{"question_id": "Q1", "query": " ", "reason": "Empty query."}],
    [{"question_id": "Q1", "query": "x" * 1001, "reason": "Oversized query."}],
    [{"question_id": "Q1", "query": "missing reason"}],
    [{"question_id": "Q1", "query": "empty reason", "reason": " "}],
    [{"question_id": "Q1", "query": "invalid reason", "reason": []}],
    [{"question_id": "Q1", "query": "long reason", "reason": "x" * 1001}],
])
def test_malformed_or_unknown_gap_suggestions_do_not_invent_unresolved_questions(gaps):
    model = BatchModel(extract=lambda _p, rows, _n: {"claims": [claim(rows[0])], "follow_up_queries": gaps})
    search = Search()
    report = batch_controller(search, model, limits=limits()).run(TOPIC)
    assert len(search.calls) == 1
    assert report["stop_reason"] == "coverage_complete"
    assert report["questions"][0]["extraction_gap_reasons"] == []
    assert report["metrics"]["model_calls"] == 3


@pytest.mark.parametrize("reason_length", [501, 1000])
def test_bridge_valid_long_gap_reason_still_blocks_completion(reason_length):
    reason = "x" * reason_length
    model = BatchModel(extract=lambda _p, rows, _n: {"claims": [claim(rows[0])], "follow_up_queries": [
        {"question_id": "Q1", "query": "missing synthetic detail", "reason": reason}]})
    report = batch_controller(Search(), model, limits=limits(max_rounds=1)).run(TOPIC)
    assert report["questions"][0]["status"] == "unresolved"
    assert report["questions"][0]["extraction_gap_reasons"] == [reason]
    assert report["stop_reason"] == "max_rounds"


@pytest.mark.parametrize("overrides, expected", [
    ({"max_rounds": 1}, "max_rounds"),
    ({"max_searches": 1}, "max_searches"),
    ({"max_model_calls": 3}, "max_model_calls"),
])
def test_declared_gap_cannot_bypass_round_search_or_model_limits(overrides, expected):
    model = BatchModel(extract=lambda _p, rows, _n: {"claims": [claim(rows[0])], "follow_up_queries": [
        {"question_id": "Q1", "query": "more synthetic detail", "reason": "The requested detail remains absent."}]})
    search = Search()
    report = batch_controller(search, model, limits=limits(**overrides)).run(TOPIC)
    assert report["stop_reason"] == expected
    assert report["questions"][0]["status"] == "unresolved"
    assert report["questions"][0]["extraction_gap_reasons"] == ["The requested detail remains absent."]
    assert len(search.calls) == 1
    assert report["metrics"]["model_calls"] == 3


def test_repeated_gap_remains_unresolved_without_repeating_a_search():
    model = BatchModel(extract=lambda _p, rows, _n: {"claims": [claim(rows[0])], "follow_up_queries": [
        {"question_id": "Q1", "query": " SYNTHETIC accuracy EVIDENCE ", "reason": "A requested detail is still absent."}]})
    search = Search()
    report = batch_controller(search, model, limits=limits(max_rounds=3, max_searches=2)).run(TOPIC)
    keys = [" ".join(query.casefold().split()) for query, _ in search.calls]
    assert len(keys) == len(set(keys)) == 2
    assert report["stop_reason"] == "max_searches"
    assert report["questions"][0]["status"] == "unresolved"
    assert report["metrics"]["model_calls"] == 5


def test_later_extraction_preserves_supported_cited_tail_and_rejudges_new_correction():
    tail = "The synthetic result was initially reported as reliable."
    correction = "Correction: the earlier synthetic result was withdrawn."
    original = "Unrelated background material. " * 85 + tail
    updated = correction + " Newly retrieved background material." * 65
    views = []

    def extract(payload, rows, round_number):
        views.append(copy.deepcopy(payload))
        prior_source = next(row for row in rows if tail in row["excerpt"])
        if round_number == 2:
            previous = payload["previous_claims"]
            assert len(previous) == 1
            assert set(previous[0]) == {"claim_id", "question_id", "text", "citations"}
            assert previous[0]["citations"][0]["quote"] == tail
            assert prior_source["excerpt_truncated"] is True
            assert any(correction in row["excerpt"] for row in rows)
        return {"claims": [claim(prior_source, text="The synthetic result is reliable.", quote=tail)],
                "follow_up_queries": [] if round_number == 2 else [
                    {"question_id": "Q1", "query": "synthetic independent correction",
                     "reason": "Independent context is required for the requested detail."}]}

    def batch(payload):
        corrected = any(correction in row["excerpt"] for row in payload["evidence"])
        return {"judgments": [{"claim_id": entry["claim_id"], "verdict": "contradicted" if corrected else "supported",
                               "reason": "The new correction must be considered."} for entry in payload["claims"]]}

    model = BatchModel(extract=extract, batch=batch)
    report = batch_controller(Search(packet(original), packet(updated)), model,
                              limits=limits(max_context_chars=4000)).run(TOPIC)
    assert len(views) == 2
    assert len(json.dumps(views[1], ensure_ascii=False, separators=(",", ":"))) <= 4000
    assert report["history"][0]["claims"][0]["verdict"] == "supported"
    assert report["claims"][0]["verdict"] == "contradicted"
    assert report["claims"][0]["claim_id"] != report["history"][0]["claims"][0]["claim_id"]
    assert report["questions"][0]["status"] == "unresolved"
    assert report["metrics"]["model_calls"] == 5


def test_prior_context_contains_only_structurally_valid_supported_claims():
    def extract(payload, rows, round_number):
        if round_number == 2:
            assert [entry["text"] for entry in payload["previous_claims"]] == ["Supported earlier statement."]
            return {"claims": []}
        return {"claims": [claim(rows[0], text="Supported earlier statement."),
                           claim(rows[0], text="Unresolved earlier statement."),
                           claim(rows[0], text="Invalid earlier statement.", quote="Absent quote.")]}

    def batch(payload):
        return {"judgments": [{"claim_id": entry["claim_id"],
                               "verdict": "supported" if entry["text"].startswith("Supported") else "insufficient_evidence",
                               "reason": "Scripted prior context qualification."} for entry in payload["claims"]]}

    model = BatchModel(extract=extract, batch=batch)
    report = batch_controller(Search(), model, limits=limits()).run(TOPIC)
    assert report["claims"] == []
    assert report["questions"][0]["status"] == "unresolved"
    assert [stage for stage, _, _ in model.calls] == ["plan", "extract", "judge_batch", "extract"]


def test_essential_prior_context_overflow_fails_closed_without_carrying_old_support():
    first_quote, second_quote = "X" * 500, "Y" * 500
    source = first_quote + " unrelated context " * 10 + second_quote

    def extract(_payload, rows, _round):
        return {"claims": [claim(rows[0], text="A" * 900, quote=first_quote),
                           claim(rows[0], text="B" * 900, quote=second_quote)],
                "follow_up_queries": [{"question_id": "Q1", "query": "missing synthetic detail",
                                       "reason": "A requested detail remains absent."}]}

    model = Model(extract=extract)
    report = individual_controller(Search(packet(source), packet("New contextual observation.")), model,
                                   limits=limits(max_context_chars=3600)).run(TOPIC)
    assert len(report["history"][0]["claims"]) == 2
    assert all(entry["verdict"] == "supported" for entry in report["history"][0]["claims"])
    assert [stage for stage, _, _ in model.calls] == ["plan", "extract", "judge", "judge"]
    assert report["stop_reason"] == "max_context_chars"
    assert report["claims"] == []
    assert report["questions"][0]["status"] == "unresolved"


def test_followup_search_consuming_deadline_cannot_reuse_previous_supported_claims():
    now, searches = [0.0], []

    def search(query, *, timeout_s):
        searches.append(query)
        if len(searches) == 2:
            now[0] += 61
        return packet()

    model = BatchModel(extract=lambda _p, rows, _n: {"claims": [claim(rows[0])], "follow_up_queries": [
        {"question_id": "Q1", "query": "missing synthetic operational detail", "reason": "The detail remains unresolved."}]})
    report = batch_controller(search, model, limits=limits(), clock=lambda: now[0]).run(TOPIC)
    assert len(searches) == 2
    assert report["stop_reason"] == "max_seconds"
    assert report["claims"] == []
    assert report["history"][0]["claims"][0]["verdict"] == "supported"
    assert report["questions"][0]["status"] == "unresolved"
    assert [stage for stage, _, _ in model.calls] == ["plan", "extract", "judge_batch"]
