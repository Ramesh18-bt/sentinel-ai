"""Intent routing tests: deterministic keywords first, tf-idf similarity second.

Pure function tests - they touch neither the database nor the network.
"""

from __future__ import annotations

from agent.chat_copilot import (
    INTENT_EXEMPLARS,
    SIMILARITY_THRESHOLD,
    detect_intents,
    detect_intents_detailed,
    similarity_intents,
)

DEMO_QUESTIONS = {
    "Why did dim_customers drop on Day 15?": "rows",
    "Which dashboards are impacted?": "downstream",
    "Show me the exact git diff causing this": "git",
    "Compare Day 15 null rate vs 14-day baseline": "nulls",
    "What job telemetry did the pipeline emit?": "logs",
    "What is the safe fix and rollback plan?": "fix",
}

OFF_SCRIPT_QUESTIONS = {
    "Which reports are affected by this?": "downstream",
    "Did the run take longer than usual?": "logs",
    "How many customers did we lose?": "rows",
    "Can we put the previous version back and reload": "fix",
    "Where did the numbers go wrong, is it the signup date?": "nulls",
}


def test_scripted_demo_questions_still_route_by_keywords() -> None:
    for question, expected in DEMO_QUESTIONS.items():
        detailed = detect_intents_detailed(question)
        assert expected in detailed["intents"], question
        assert detailed["intent_source"] == "keywords", question
        assert detailed["intent_scores"] == {}


def test_off_script_questions_route_by_similarity() -> None:
    for question, expected in OFF_SCRIPT_QUESTIONS.items():
        detailed = detect_intents_detailed(question)
        assert detailed["intent_source"] == "similarity", question
        assert detailed["intents"][0] == expected, question
        assert 0.0 < detailed["intent_scores"][expected] <= 1.0, question


def test_unrelated_text_still_falls_back_to_overview() -> None:
    for question in ("hello there", "what is the weather", "asdf qwerty", ""):
        detailed = detect_intents_detailed(question)
        assert detailed["intents"] == ["overview"], question
        assert detailed["intent_source"] == "fallback", question


def test_similarity_is_deterministic_and_threshold_respected() -> None:
    first = detect_intents("Which reports are affected by this?")
    assert first == detect_intents("Which reports are affected by this?")
    assert first == ["downstream"]

    ranked = similarity_intents("Which reports are affected by this?", threshold=0.0)
    scores = [score for _, score in ranked]
    assert scores == sorted(scores, reverse=True)
    assert all(score >= 0.0 for score in scores)
    assert similarity_intents("hello there") == []


def test_every_keyword_intent_has_similarity_exemplars() -> None:
    assert set(INTENT_EXEMPLARS) == {
        "git",
        "downstream",
        "nulls",
        "rows",
        "logs",
        "fix",
        "incident",
        "root",
    }
    assert all(len(phrases) >= 3 for phrases in INTENT_EXEMPLARS.values())


def test_keyword_route_is_never_overridden_by_similarity() -> None:
    detailed = detect_intents_detailed("Who committed the filter?")
    assert detailed["intents"] == ["git"]
    assert detailed["intent_source"] == "keywords"
    scores = dict(similarity_intents("Who committed the filter?", threshold=0.0))
    assert scores.get("git", 0.0) > SIMILARITY_THRESHOLD
