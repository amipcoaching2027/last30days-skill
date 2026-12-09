"""Exact source boundaries and generic relevance for research context selection."""

import pytest

from lib import research_controller as research_context
from lib.research_controller import select_context_windows


def _slices(text, windows):
    assert windows == sorted(windows)
    assert all(0 <= start < end <= len(text) for start, end in windows)
    assert all(left[1] <= right[0] for left, right in zip(windows, windows[1:]))
    return [text[start:end] for start, end in windows]


def test_late_requested_sections_keep_nearby_heading_and_exception_without_joining():
    prefix = "Unrelated introduction and background.\n\n" * 90
    rule = "## Nimbus deployment\n\nNimbus deployment permits shared clients.\nExcept during maintenance, when clients must wait.\n\n"
    middle = "Other historical background.\n\n" * 80
    later = "## Archival retention\n\nArchive retention is configurable per workspace.\nDo not apply it to ephemeral entries.\n\n"
    text = prefix + rule + middle + later + "Unrelated appendix.\n\n" * 40
    windows = select_context_windows(text, "Nimbus deployment and archive retention", max_chars=800)
    slices = _slices(text, windows)
    assert len(windows) == 2
    assert sum(end-start for start, end in windows) <= 800
    assert any(rule.strip() in chunk for chunk in slices)
    assert any(later.strip() in chunk for chunk in slices)
    assert not any(rule.strip() in chunk and later.strip() in chunk for chunk in slices)


def test_html_navigation_attributes_and_scripts_do_not_displace_body_context():
    navigation = '<nav><a href="/nimbus/deployment/retention">Nimbus deployment retention</a></nav>\n' * 70
    script = '<script>const deployment = "Nimbus retention";</script>\n' * 25
    body = "<h2>Nimbus deployment</h2>\n<p>Deployment has a configurable retention interval.</p>\n<p>Except during migration, when the previous interval applies.</p>\n"
    text = navigation + script + body + "Appendix.\n" * 100
    windows = select_context_windows(text, "Nimbus deployment retention", max_chars=600, max_windows=1)
    chunks = _slices(text, windows)
    assert len(windows) == 1 and windows[0][0] > 4000
    assert body.strip() in chunks[0]
    assert text[windows[0][0]:windows[0][1]] == chunks[0]


def test_non_ascii_offsets_are_source_character_offsets_and_deterministic():
    text = "Préambule sans rapport.\n\n" * 150 + "## Café\n\nÉtoile rétention réglable. Exception: préserver les anciennes données.\n\n" + "Fin.\n" * 100
    expected = select_context_windows(text, "Étoile rétention", max_chars=350, max_windows=1)
    assert select_context_windows(text, "Étoile rétention", max_chars=350, max_windows=1) == expected
    assert "Exception: préserver les anciennes données." in _slices(text, expected)[0]
    assert sum(end-start for start, end in expected) <= 350


def test_repeated_subject_words_do_not_displace_independent_requested_section():
    text = "Nimbus Nimbus Nimbus background.\n\n" * 120
    requested = "## Retention\n\nRetention expires temporary entries. Except pinned entries, which remain.\n\n"
    text += requested + "Unrelated appendix.\n\n" * 80
    windows = select_context_windows(text, "Nimbus retention", max_chars=500)
    assert any(requested.strip() in chunk for chunk in _slices(text, windows))


@pytest.mark.parametrize("prefix", ["<nav> " * 4000, "<" * 40000, "<!--" + "<nav> " * 4000])
def test_malformed_or_unclosed_html_keeps_scoring_offsets_and_bounded_exact_output(prefix):
    text = prefix + "Nimbus retention remains conditional."
    assert len(research_context._mask_html(text)) == len(text)
    windows = select_context_windows(text, "Nimbus retention")
    assert sum(end-start for start, end in windows) <= 4000
    assert _slices(text, windows)


@pytest.mark.parametrize("repetitions", [2000, 8000, 32000])
def test_dense_pages_construct_at_most_one_candidate_per_anchor_bin(monkeypatch, repetitions):
    text = "aa " * repetitions
    original, proposed = research_context._window, {}
    calls = []
    step = 2000 // 4

    def observe(source, anchor, size):
        result = original(source, anchor, size)
        calls.append(anchor)
        proposed[anchor // step] = result
        return result

    monkeypatch.setattr(research_context, "_window", observe)
    windows = select_context_windows(text, "aa")
    assert len(calls) <= (len(text)+step-1)//step + 1
    for position in range(0, len(text), 3):
        start, end = proposed[position // step]
        assert start <= position < position+2 <= end
    assert sum(end-start for start, end in windows) <= 4000
    _slices(text, windows)


@pytest.mark.parametrize("query", ["", "the and for", "unmatched vocabulary"])
def test_no_useful_match_falls_back_to_exact_prefix(query):
    text = "Background only. " * 400
    assert select_context_windows(text, query) == [(0, 4000)]


def test_short_text_is_unchanged_and_empty_or_zero_limits_return_no_intervals():
    assert select_context_windows("Short raw <b>source</b>.", "source") == [(0, 24)]
    assert select_context_windows("", "query") == []
    assert select_context_windows("Source", "query", max_chars=0) == []
    assert select_context_windows("Source", "query", max_windows=0) == []


@pytest.mark.parametrize("max_chars,max_windows", [(1, 2), (17, 2), (499, 1), (4000, 2)])
def test_limits_hold_for_dense_matches_and_overlapping_candidates(max_chars, max_windows):
    text = "Nimbus retention policy.\n\n" * 300
    windows = select_context_windows(text, "Nimbus retention", max_chars=max_chars, max_windows=max_windows)
    _slices(text, windows)
    assert len(windows) <= max_windows
    assert sum(end-start for start, end in windows) <= max_chars
    assert windows


@pytest.mark.parametrize("limits", [{"max_chars": -1}, {"max_chars": 4001}, {"max_chars": True},
                                    {"max_windows": -1}, {"max_windows": 3}, {"max_windows": 1.5}])
def test_invalid_limits_fail_before_selection(limits):
    with pytest.raises(ValueError):
        select_context_windows("Source", "query", **limits)


@pytest.mark.parametrize("text,query", [(None, "query"), ("Source", None)])
def test_non_text_inputs_are_rejected(text, query):
    with pytest.raises(TypeError):
        select_context_windows(text, query)
