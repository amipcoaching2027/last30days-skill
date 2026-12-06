"""Citation integrity, publication privacy and the semantic-verification boundary."""

import copy
import hashlib
import json
import pytest

import evidence_audit as audit
import last30days as cli
from lib import schema


@pytest.fixture
def report():
    return schema.report_from_dict({
        "topic": "Synthetic benchmark; not real research",
        "range_from": "2026-11-05", "range_to": "2026-12-05",
        "generated_at": "2026-12-05T12:00:00Z",
        "provider_runtime": {"reasoning_provider": "local", "planner_model": "deterministic", "rerank_model": "local-score"},
        "query_plan": {"intent": "research", "freshness_mode": "strict_recent", "cluster_mode": "story", "raw_topic": "Synthetic benchmark", "subqueries": []},
        "clusters": [], "errors_by_source": {},
        "source_status": {"reddit": {"state": "ok", "count": 1}, "x": {"state": "rate-limited", "count": 0}},
        "ranked_candidates": [{
            "candidate_id": "candidate-public", "item_id": "public-1", "source": "reddit",
            "title": "Benchmark results", "url": "https://example.org/benchmark",
            "snippet": "Generated summary is not original evidence.",
            "source_items": [{
                "item_id": "public-1", "source": "reddit", "title": "Benchmark results",
                "url": "https://example.org/benchmark", "published_at": "2026-12-01", "date_confidence": "high",
                "body": "In this synthetic test, search was faster. Accuracy did not improve.",
                "snippet": "A retrieved search snippet.",
            }],
        }],
        "items_by_source": {},
        "artifacts": {"private_internal_value": "DUMMY_SECRET_NEVER_EXPORT"},
    })


def draft(packet, *, quote="search was faster", evidence_id="E0001", text="Search was faster in the synthetic test."):
    return {"packet_id": packet["packet_id"], "claims": [{
        "claim_id": "C1", "text": text,
        "citations": [{"evidence_id": evidence_id, "quote": quote}],
    }]}


def test_export_uses_original_text_and_preserves_coverage(report):
    packet = audit.build_packet(report)
    row = packet["evidence"][0]
    assert row["excerpt"] == report.ranked_candidates[0].source_items[0].body
    assert "Generated summary" not in row["excerpt"]
    assert row["excerpt_sha256"] == hashlib.sha256(row["excerpt"].encode()).hexdigest()
    assert row["text_basis"] == "body"
    assert packet["source_status"]["x"] == "rate-limited"
    assert packet["coverage"]["by_date_state"] == {"in_window": 1}
    assert packet["coverage"]["distinct_hosts"] == 1
    assert "DUMMY_SECRET_NEVER_EXPORT" not in json.dumps(packet)
    assert audit.build_packet(report) == packet


def test_non_web_and_malformed_urls_do_not_inflate_host_counts(report):
    report.ranked_candidates[0].source_items[0].url = "file:///local/source"
    assert audit.build_packet(report)["coverage"]["distinct_hosts"] == 0
    report.ranked_candidates[0].source_items[0].url = "https://[bad"
    assert audit.build_packet(report)["coverage"]["distinct_hosts"] == 0


def test_excerpt_limits_are_explicit_and_affect_snapshot(report):
    full = audit.build_packet(report)
    short = audit.build_packet(report, max_excerpt_chars=10)
    assert short["evidence"][0]["excerpt_truncated"] is True
    assert len(short["evidence"][0]["excerpt"]) == 10
    assert short["packet_id"] != full["packet_id"]


@pytest.mark.parametrize("limit", [0, -1, True, "4"])
def test_invalid_excerpt_limit(report, limit):
    with pytest.raises(ValueError):
        audit.build_packet(report, max_excerpt_chars=limit)


@pytest.mark.parametrize("published,expected", [(None, "unknown"), ("bad", "unknown"), ("2025-01-01", "outside_window")])
def test_unknown_and_old_dates_remain_visible(report, published, expected):
    report.ranked_candidates[0].source_items[0].published_at = published
    packet = audit.build_packet(report)
    assert packet["coverage"]["by_date_state"] == {expected: 1}


def test_absent_original_text_never_uses_generated_candidate_summary(report):
    item = report.ranked_candidates[0].source_items[0]
    item.body = ""
    assert audit.build_packet(report)["evidence"][0]["text_basis"] == "snippet"
    item.snippet = ""
    packet = audit.build_packet(report)
    assert packet["evidence"][0]["excerpt"] == ""
    assert packet["coverage"]["empty_excerpts"] == 1
    report.ranked_candidates[0].source_items = []
    assert audit.build_packet(report)["coverage"]["missing_primary_evidence"] == ["candidate-public"]


def test_corpus_exclusion_and_explicit_opt_in(report):
    private = copy.deepcopy(report.ranked_candidates[0])
    private.candidate_id = "candidate-private"
    private.source = "corpus"
    private.sources = ["corpus"]
    private.title = "PRIVATE_LOCAL_TITLE"
    private.snippet = "PRIVATE_LOCAL_SUMMARY"
    private.url = "file:///private/local-document"
    private.source_items[0].source = "corpus"
    private.source_items[0].title = private.title
    private.source_items[0].body = "PRIVATE_LOCAL_CONTENT"
    private.source_items[0].url = private.url
    report.ranked_candidates.append(private)
    packet = audit.build_packet(report)
    assert len(packet["evidence"]) == 1
    assert "PRIVATE_LOCAL" not in json.dumps(packet)
    report.artifacts["corpus_in_export"] = True
    packet = audit.build_packet(report)
    assert len(packet["evidence"]) == 2
    assert "PRIVATE_LOCAL_CONTENT" in json.dumps(packet)


def test_valid_quote_is_not_semantic_verification(report):
    packet = audit.build_packet(report)
    claims = draft(packet, text="Accuracy improved.")  # Contradicted by its surrounding source.
    claims["claims"][0]["verified"] = True  # An untrusted flag cannot certify support.
    result = audit.audit_claims(packet, claims)
    assert result["structural_status"] == "valid"
    assert result["semantic_support"] == "not_run"
    assert result["claims"][0]["semantic_support"] == "not_run"
    assert result["scope"] == "supplied_claims_only"
    assert result["scorecard"]["api_calls"] == result["scorecard"]["externally_transmitted_bytes"] == 0


@pytest.mark.parametrize("changes,issue", [
    ({"quote": "invented quote"}, "quote_not_found"),
    ({"quote": "   "}, "missing_quote"),
    ({"evidence_id": "invented-id"}, "unknown_evidence"),
])
def test_broken_attribution_is_reported(report, changes, issue):
    packet = audit.build_packet(report)
    result = audit.audit_claims(packet, draft(packet, **changes))
    assert result["structural_status"] == "invalid"
    assert issue in result["claims"][0]["issues"]


def test_uncited_claim_fails_and_empty_ledger_cannot_pass(report):
    packet = audit.build_packet(report)
    claims = draft(packet)
    claims["claims"][0]["citations"] = []
    result = audit.audit_claims(packet, claims)
    assert result["structural_status"] == "invalid"
    assert result["scorecard"]["exact_quote_match_rate"] is None
    claims["claims"] = []
    with pytest.raises(ValueError, match="nonempty"):
        audit.audit_claims(packet, claims)


def test_snapshot_binding_and_tampering(report):
    packet = audit.build_packet(report)
    claims = draft(packet)
    changed = audit.build_packet(report, max_excerpt_chars=12)
    with pytest.raises(ValueError, match="snapshot"):
        audit.audit_claims(changed, claims)
    packet["evidence"][0]["excerpt"] = "tampered"
    with pytest.raises(ValueError, match="fingerprint"):
        audit.audit_claims(packet, claims)
    packet["packet_id"] = audit.packet_id(packet)
    with pytest.raises(ValueError, match="excerpt fingerprint"):
        audit.audit_claims(packet, draft(packet))


@pytest.mark.parametrize("mutation", ["duplicate_claim", "bad_claim", "bad_citation", "non_string_id", "duplicate_evidence"])
def test_malformed_contracts_fail_closed(report, mutation):
    packet = audit.build_packet(report)
    claims = draft(packet)
    if mutation == "duplicate_claim":
        claims["claims"].append(copy.deepcopy(claims["claims"][0]))
    elif mutation == "bad_claim":
        claims["claims"] = [None]
    elif mutation == "bad_citation":
        claims["claims"][0]["citations"] = [None]
    elif mutation == "non_string_id":
        claims["claims"][0]["citations"][0]["evidence_id"] = []
    else:
        packet["evidence"].append(copy.deepcopy(packet["evidence"][0]))
        packet["packet_id"] = audit.packet_id(packet)
        claims["packet_id"] = packet["packet_id"]
    with pytest.raises(ValueError):
        audit.audit_claims(packet, claims)


def test_engine_profile_single_and_comparison(report):
    assert cli.build_parser().parse_args(["topic", "--emit=json", "--json-profile=evidence"]).json_profile == "evidence"
    packet = json.loads(cli.emit_output(report, "json", json_profile="evidence"))
    assert packet["kind"] == "research-evidence"
    comparison = json.loads(cli.emit_comparison_output([("A", report)], "json", json_profile="evidence"))
    assert comparison["kind"] == "research-evidence-comparison"
    assert comparison["reports"][0]["report"] == packet


def test_discovery_rejects_profile_before_research(monkeypatch):
    parser = cli.build_parser()
    args = parser.parse_args(["--discover", "--emit=json", "--json-profile=evidence"])
    monkeypatch.setattr(cli.env, "get_config", lambda *a, **kw: pytest.fail("should not load config"))
    with pytest.raises(SystemExit) as exc:
        cli._main(parser, args, [])
    assert exc.value.code == 2


def test_audit_cli_exit_codes(report, tmp_path, capsys):
    packet = audit.build_packet(report)
    packet_path, claims_path = tmp_path / "packet.json", tmp_path / "claims.json"
    packet_path.write_text(json.dumps(packet))
    claims_path.write_text(json.dumps(draft(packet)))
    argv = ["--evidence", str(packet_path), "--claims", str(claims_path)]
    assert audit.main(argv) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["scorecard"]["elapsed_ms"] >= 0
    claims_path.write_text(json.dumps(draft(packet, quote="made up")))
    assert audit.main(argv) == 1
    capsys.readouterr()
    claims_path.write_text("not JSON DUMMY_SECRET")
    assert audit.main(argv) == 2
    assert "DUMMY_SECRET" not in capsys.readouterr().err
