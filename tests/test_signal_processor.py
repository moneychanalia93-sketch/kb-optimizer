"""
Unit tests for signal processor.
"""

from datetime import datetime, timedelta

import pytest

from src.signals.signal_processor import SignalProcessor


@pytest.fixture
def sample_questions():
    """Create sample questions for testing."""
    base_date = datetime.now()

    return [
        {
            "post_id": "1",
            "title": "How to fix authentication error",
            "tags": ["auth", "api"],
            "created_at": (base_date - timedelta(days=5)).isoformat(),
            "is_answered": False,
            "answer_count": 0,
            "accepted_answer_id": None,
            "score": 5,
        },
        {
            "post_id": "2",
            "title": "API authentication fails",
            "tags": ["auth", "api"],
            "created_at": (base_date - timedelta(days=10)).isoformat(),
            "is_answered": False,
            "answer_count": 1,
            "accepted_answer_id": None,
            "score": 8,
        },
        {
            "post_id": "3",
            "title": "Cannot authenticate requests",
            "tags": ["auth", "api"],
            "created_at": (base_date - timedelta(days=3)).isoformat(),
            "is_answered": False,
            "answer_count": 0,
            "accepted_answer_id": None,
            "score": 3,
        },
        {
            "post_id": "4",
            "title": "Old auth method deprecated",
            "tags": ["auth"],
            "created_at": (base_date - timedelta(days=7)).isoformat(),
            "is_answered": True,
            "answer_count": 2,
            "accepted_answer_id": "a1",
            "score": 20,
        },
    ]


@pytest.fixture
def sample_answers():
    """Create sample answers for testing."""
    return {
        "4": [
            {
                "answer_id": "a1",
                "question_id": "4",
                "body": "Use the old method...",
                "score": 5,  # Low score compared to question
                "is_accepted": True,
            }
        ]
    }


def test_signal_processor_initialization():
    """Test signal processor can be initialized."""
    processor = SignalProcessor()
    assert processor.gap_threshold == 0.3
    assert processor.stale_threshold == 0.4
    assert processor.min_questions == 3


def test_cluster_by_topic(sample_questions):
    """Test questions are clustered by topic."""
    processor = SignalProcessor()
    clusters = processor._cluster_by_topic(sample_questions)

    # Should have 'auth' and 'api' clusters
    assert "auth" in clusters or "api" in clusters
    assert len(clusters) > 0


def test_detect_gaps(sample_questions, sample_answers):
    """Test gap detection identifies unanswered question clusters."""
    processor = SignalProcessor(min_questions=3)
    signals = processor.process(sample_questions, sample_answers)

    # Should detect at least one gap signal (3 unanswered auth questions)
    gap_signals = [s for s in signals if s.signal_type == "gap"]
    assert len(gap_signals) > 0

    # Gap should have high severity due to unanswered ratio
    top_gap = gap_signals[0]
    assert top_gap.severity > 0.3


def test_detect_stale_content(sample_questions, sample_answers):
    """Test stale content detection."""
    processor = SignalProcessor(min_questions=1)  # Lower threshold for test
    signals = processor.process(sample_questions, sample_answers)

    stale = [s for s in signals if s.signal_type == "stale"]
    assert [(s.topic, s.evidence) for s in stale] == [("auth", ["4"])]
    strict = SignalProcessor(min_questions=1, stale_threshold=0.25)
    assert not any(
        s.signal_type == "stale"
        for s in strict.process(sample_questions, sample_answers)
    )


def test_recurring_posts(sample_questions):
    for i, q in enumerate(sample_questions):
        q.update(post_id=f"p-{i}", title="connection timeout connection timeout")
    signals = SignalProcessor().process(sample_questions, {})
    playbooks = {
        s.topic: s.evidence for s in signals if s.signal_type == "missing_playbook"
    }
    assert playbooks["api:connection timeout"] == ["p-0", "p-1", "p-2"]


def test_timestamp_formats():
    p = SignalProcessor(now=datetime(2026, 1, 2))
    for created in [
        datetime(2026, 1, 1),
        "2026-01-01T00:00:00Z",
        "2026-01-01T01:00:00+01:00",
    ]:
        assert p._calculate_recency_score([{"created_at": created}]) == pytest.approx(
            0.9672161
        )


def test_recency_score_calculation(sample_questions):
    """Test recency scoring favors recent questions."""
    processor = SignalProcessor()

    recent_questions = [sample_questions[2]]  # 3 days old
    old_questions = [sample_questions[1]]  # 10 days old

    recent_score = processor._calculate_recency_score(recent_questions)
    old_score = processor._calculate_recency_score(old_questions)

    assert recent_score > old_score
    assert 0.0 <= recent_score <= 1.0
    assert 0.0 <= old_score <= 1.0


def test_signal_severity_range():
    """Test all signal severities are in valid range."""
    processor = SignalProcessor()

    questions = [
        {
            "post_id": str(i),
            "title": f"Question {i}",
            "tags": ["test"],
            "created_at": datetime.now().isoformat(),
            "is_answered": False,
            "answer_count": 0,
            "accepted_answer_id": None,
            "score": 5,
        }
        for i in range(5)
    ]

    signals = processor.process(questions, {})

    for signal in signals:
        assert 0.0 <= signal.severity <= 1.0


def test_min_questions_threshold():
    """Test signals are not generated below min_questions threshold."""
    processor = SignalProcessor(min_questions=5)

    # Only 2 questions - below threshold
    questions = [
        {
            "post_id": "1",
            "title": "Question 1",
            "tags": ["test"],
            "created_at": datetime.now().isoformat(),
            "is_answered": False,
            "answer_count": 0,
            "accepted_answer_id": None,
            "score": 5,
        },
        {
            "post_id": "2",
            "title": "Question 2",
            "tags": ["test"],
            "created_at": datetime.now().isoformat(),
            "is_answered": False,
            "answer_count": 0,
            "accepted_answer_id": None,
            "score": 5,
        },
    ]

    signals = processor.process(questions, {})

    # Should not generate signals (below threshold)
    assert len(signals) == 0


def test_empty_input():
    """Test processor handles empty input gracefully."""
    processor = SignalProcessor()
    signals = processor.process([], {})
    assert signals == []


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
