"""EWP-SW-1 — deterministic advisory style pass (style_rules + evaluator wiring)."""
from __future__ import annotations

import pytest

pytest.importorskip("pydantic")

from app.study_os.writing_practice import style_rules as sr  # noqa: E402
from app.study_os.writing_practice.language_evaluator import (  # noqa: E402
    evaluate_language,
    utf16_span,
    utf16_spans,
)

_STYLE_TYPES = {"word_choice", "redundancy", "informal_usage", "cohesion"}


def _types(text, **kw):
    return [(f.issue_type, f.quoted_text) for f in sr.style_findings(text, **kw)]


def _style(result):
    return [i for i in result.issues if i.severity == "advisory"]


def _utf16_slice(text: str, start: int, end: int) -> str:
    return text.encode("utf-16-le")[start * 2:end * 2].decode("utf-16-le")


# --- positives: one match per lexicon family --------------------------------


def test_word_choice_phrase_matches():
    assert _types("The plan was very good overall.") == [("word_choice", "very good")]


def test_redundancy_phrase_matches():
    assert _types("We met in order to talk.") == [("redundancy", "in order to")]


def test_informal_contraction_matches_straight_and_curly_apostrophe():
    assert _types("We don't agree.") == [("informal_usage", "don't")]
    assert _types("We don’t agree.") == [("informal_usage", "don’t")]


def test_word_choice_phrase_is_case_insensitive_and_quotes_exact_text():
    assert _types("A LOT OF people came.") == [("word_choice", "A LOT OF")]


def test_word_choice_apostrophe_phrase_matches_curly_form():
    assert _types("In today’s world, trade matters.") == [("word_choice", "In today’s world")]


def test_etc_matches_with_its_period():
    assert _types("Rice, wheat, etc. grow here.") == [("word_choice", "etc.")]


# --- negatives -------------------------------------------------------------


def test_everything_does_not_match_etc():
    assert _types("Everything grew here.") == []


def test_no_match_inside_a_word():
    assert _types("The invery good result.") == []
    assert _types("She said alotof things.") == []


def test_very_alone_is_not_flagged():
    assert _types("It was very cold.") == []
    assert _types("Very.") == []


def test_single_common_word_good_is_not_flagged():
    assert _types("The result was good.") == []


def test_source_dependent_exercise_gets_no_style_issues():
    # The learner quotes the supplied source; style advice would judge the source.
    text = "In order to win, a lot of people don't rest."
    for exercise_type in ("sentence_correction", "sentence_rewrite",
                          "sentence_reconstruction", "vocabulary_in_context"):
        result = evaluate_language(text, exercise_type=exercise_type,
                                   source_text="In order to win, a lot of people dont rest.")
        assert _style(result) == []
        assert not {i.issue_type for i in result.issues} & {"word_choice", "redundancy", "cohesion"}


# --- every style issue is advisory and well-formed ---------------------------


def test_style_issues_are_advisory_without_suggestion_and_short_explanation():
    text = "In order to win, a lot of people don't rest."
    result = evaluate_language(text, exercise_type="sentence_construction")
    style = _style(result)
    assert {i.issue_type for i in style} == {"redundancy", "word_choice", "informal_usage"}
    for issue in style:
        assert issue.issue_type in _STYLE_TYPES
        assert issue.suggested_text is None
        assert len(issue.explanation.split()) <= 15
        assert _utf16_slice(text, issue.span_start_utf16, issue.span_end_utf16) == issue.quoted_text


def test_explanations_never_name_a_lexicon_phrase():
    explanations = [sr.EXPLAIN_WORD_CHOICE, sr.EXPLAIN_REDUNDANCY, sr.EXPLAIN_INFORMAL,
                    sr.EXPLAIN_REPEATED_OPENER, sr.EXPLAIN_MONOTONE_LENGTH]
    for e in explanations:
        assert len(e.split()) <= 15
        low = e.lower()
        for phrase in sr.WORD_CHOICE_PHRASES + sr.REDUNDANCY_PHRASES + sr.INFORMAL_FORMS:
            assert phrase not in low


def test_paragraph_writing_gets_style_issues():
    result = evaluate_language("Nowadays, we combine together future plans.",
                               exercise_type="paragraph_writing")
    assert [(i.issue_type, i.quoted_text) for i in _style(result)] == [
        ("word_choice", "Nowadays"), ("redundancy", "combine together"),
        ("redundancy", "future plans"),
    ]


def test_spans_are_utf16_with_non_ascii_prefix():
    text = "“₹ शिक्षा” 😀 matters a lot of the time."
    result = evaluate_language(text, exercise_type="sentence_construction")
    (issue,) = [i for i in _style(result) if i.issue_type == "word_choice"]
    assert issue.quoted_text == "a lot of"
    assert (issue.span_start_utf16, issue.span_end_utf16) == utf16_span(text, "a lot of")
    assert _utf16_slice(text, issue.span_start_utf16, issue.span_end_utf16) == "a lot of"


# --- caps and dedup ---------------------------------------------------------


def test_cap_two_per_rule_keeps_text_order():
    text = "Lots of men, a lot of women, many things and various things."
    assert _types(text) == [("word_choice", "Lots of"), ("word_choice", "a lot of")]


def test_cap_six_total_keeps_text_order():
    text = ("In order to act, a lot of us don't wait; each and every day "
            "lots of us can't rest, and so on, due to the fact that it's late.")
    found = sr.style_findings(text)
    assert len(found) == sr.MAX_STYLE_ISSUES == 6
    assert [f.start for f in found] == sorted(f.start for f in found)
    assert [(f.issue_type, f.quoted_text) for f in found] == [
        ("redundancy", "In order to"), ("word_choice", "a lot of"),
        ("informal_usage", "don't"), ("redundancy", "each and every"),
        ("word_choice", "lots of"), ("informal_usage", "can't"),
    ]


def test_informal_dedup_against_mock_span():
    # A style informal finding overlapping a span the mock already flagged is dropped.
    text = "We don't know."
    start = text.index("don't")
    assert _types(text, existing_informal_spans=[(start, start + 3)]) == []
    assert _types(text, existing_informal_spans=[(0, 2)]) == [("informal_usage", "don't")]


def test_evaluator_never_emits_the_same_informal_span_twice():
    text = "We gonna win but don't stop, kinda."
    result = evaluate_language(text, exercise_type="sentence_construction")
    informal = [(i.span_start_utf16, i.span_end_utf16) for i in result.issues
                if i.issue_type == "informal_usage"]
    assert len(informal) == len(set(informal))
    by_quote = {i.quoted_text: i.severity for i in result.issues if i.issue_type == "informal_usage"}
    # mock keeps its own lexicon (should_fix); the style pass adds only new forms.
    assert by_quote == {"gonna": "should_fix", "kinda": "should_fix", "don't": "advisory"}


# --- cohesion ---------------------------------------------------------------


def test_repeated_opener_needs_three_in_a_row():
    two = "The sky is grey. The rain fell."
    assert [t for t, _ in _types(two)] == []
    three = "The sky is grey. The rain fell. The road flooded."
    found = sr.style_findings(three)
    assert [(f.issue_type, f.quoted_text, f.explanation) for f in found] == [
        ("cohesion", "The", sr.EXPLAIN_REPEATED_OPENER)]
    assert found[0].start == three.index("The road")


def test_repeated_opener_flags_third_and_later_repeats_capped_at_two():
    text = "We ran. We hid. We waited. We slept. We woke."
    found = sr.style_findings(text)
    assert [(f.quoted_text, f.start) for f in found] == [
        ("We", text.index("We waited")), ("We", text.index("We slept"))]


def test_repeated_opener_run_resets_on_a_different_opener():
    text = "We ran. We hid. They came. We waited. We slept."
    assert sr.style_findings(text) == []


def test_repeated_opener_below_three_sentences_never_fires():
    # Two sentences only: the paragraph-level rules are skipped entirely.
    assert sr.style_findings("We ran far. We hid well.") == []


_EIGHT = "Farmers in the valley plant rice every June."        # 8 words
_NINE = "Traders at the market sell fresh fish each morning."   # 9 words
_TEN = "Children at the school read old books after their lunch."  # 10 words


def test_monotone_length_needs_four_sentences():
    three = " ".join([_EIGHT, _NINE, _TEN])
    assert sr.style_findings(three) == []
    four = " ".join([_EIGHT, _NINE, _TEN, _NINE])
    found = sr.style_findings(four)
    assert [(f.issue_type, f.quoted_text, f.explanation) for f in found] == [
        ("cohesion", _EIGHT, sr.EXPLAIN_MONOTONE_LENGTH)]
    assert found[0].start == 0


def test_monotone_length_not_flagged_when_one_sentence_varies():
    short = "Rain fell."
    assert sr.style_findings(" ".join([_EIGHT, _NINE, _TEN, short])) == []
    long_ = ("Traders at the busy market sell fresh fish and dried prawns "
             "to visitors each morning.")  # 16 words, outside 8-14
    assert sr.style_findings(" ".join([_EIGHT, _NINE, _TEN, long_])) == []


def test_monotone_length_respects_spread_around_mean():
    eight_b = "Traders at the market sell fish every day."     # 8 words
    eight_c = "Children at school read old books after lunch."  # 8 words
    fourteen = ("Workers in the green valley plant rice and maize every June "
                "after the rains.")  # 14 words; mean 9.5 → 14 is 4.5 away
    assert sr.style_findings(" ".join([_EIGHT, eight_b, eight_c, fourteen])) == []
    # same lengths without the outlier are monotone → flagged
    nine = "Workers in the valley plant rice every June too."  # 9 words
    assert [f.explanation for f in sr.style_findings(
        " ".join([_EIGHT, eight_b, eight_c, nine]))] == [sr.EXPLAIN_MONOTONE_LENGTH]


def test_empty_text_has_no_findings():
    assert sr.style_findings("") == []
    assert sr.style_findings("   ") == []


# --- utf16_spans ------------------------------------------------------------


@pytest.mark.parametrize("text, sub", [
    ("ab ab ab", "ab"),
    ("“₹ quote” and “₹ quote”", "“₹ quote”"),
    ("शिक्षा और शिक्षा", "शिक्षा"),
    ("😀x😀x", "x"),
    ("aaaa", "aa"),
])
def test_utf16_spans_matches_slices_and_first_agrees_with_utf16_span(text, sub):
    spans = utf16_spans(text, sub)
    assert spans, "expected at least one match"
    assert spans[0] == utf16_span(text, sub)
    for start, end in spans:
        assert _utf16_slice(text, start, end) == sub
    # non-overlapping and strictly increasing
    for (s1, e1), (s2, _e2) in zip(spans, spans[1:]):
        assert e1 <= s2


def test_utf16_spans_counts_non_overlapping_only():
    assert utf16_spans("aaaa", "aa") == [(0, 2), (2, 4)]
    assert utf16_spans("😀x😀x", "x") == [(2, 3), (5, 6)]
    assert utf16_spans("abc", "z") == []
    assert utf16_spans("abc", "") == []


def test_lineage_links_each_prior_to_one_issue_only():
    text = "We ran. We hid. We waited. We slept."
    prior = [{"issue_event_id": "p-1", "issue_type": "cohesion", "quoted_text": "We"}]
    result = evaluate_language(text, exercise_type="sentence_construction",
                               active_prior_issues=prior)
    cohesion = [i for i in result.issues if i.issue_type == "cohesion"]
    assert len(cohesion) == 2
    # the earliest repeat continues the lineage; the later one starts its own.
    assert [i.predecessor_issue_event_id for i in cohesion] == ["p-1", None]
