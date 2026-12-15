"""
Unit tests for recommendation engine.
"""

import pytest

from src.recommender.recommendation_engine import Recommendation, RecommendationEngine


@pytest.fixture
def sample_signals():
    """Create sample signals for testing."""
    return [
        {
            "signal_type": "gap",
            "topic": "api-auth",
            "severity": 0.85,
            "question_count": 12,
            "avg_score": 6.5,
            "avg_answer_quality": 0.2,
            "recency_score": 0.9,
            "evidence": ["q1", "q2", "q3"],
            "metadata": {"unanswered_count": 8, "unanswered_ratio": 0.67},
        },
        {
            "signal_type": "stale",
            "topic": "python-async",
            "severity": 0.65,
            "question_count": 7,
            "avg_score": 15.3,
            "avg_answer_quality": 0.0,
            "recency_score": 0.5,
            "evidence": ["q10", "q11"],
            "metadata": {"total_affected": 7},
        },
        {
            "signal_type": "missing_playbook",
            "topic": "error-handling",
            "severity": 0.75,
            "question_count": 10,
            "avg_score": 8.0,
            "avg_answer_quality": 0.0,
            "recency_score": 0.7,
            "evidence": ["q20", "q21", "q22"],
            "metadata": {"pattern": "connection timeout", "recurring_count": 10},
        },
    ]


def test_engine_initialization():
    """Test recommendation engine can be initialized."""
    engine = RecommendationEngine()
    assert engine.recommendations == []
    assert engine.next_id == 1


def test_generate_recommendations(sample_signals):
    """Test recommendations are generated from signals."""
    engine = RecommendationEngine()
    recommendations = engine.generate_recommendations(sample_signals)

    assert len(recommendations) == 3
    assert all(isinstance(r, Recommendation) for r in recommendations)


def test_recommendations_sorted_by_priority(sample_signals):
    """Test recommendations are sorted by priority (descending)."""
    engine = RecommendationEngine()
    recommendations = engine.generate_recommendations(sample_signals)

    # Priorities should be in descending order
    priorities = [r.priority for r in recommendations]
    assert priorities == sorted(priorities, reverse=True)


def test_gap_signal_mapping(sample_signals):
    """Test gap signal maps to create_new action."""
    engine = RecommendationEngine()
    gap_signal = [s for s in sample_signals if s["signal_type"] == "gap"][0]

    rec = engine._signal_to_recommendation(gap_signal)

    assert rec.action == "create_new"
    assert rec.signal_type == "gap"
    assert "gap detected" in rec.rationale.lower()
    assert rec.priority > 0.0


def test_stale_signal_mapping(sample_signals):
    """Test stale signal maps to refresh_stale action."""
    engine = RecommendationEngine()
    stale_signal = [s for s in sample_signals if s["signal_type"] == "stale"][0]

    rec = engine._signal_to_recommendation(stale_signal)

    assert rec.action == "refresh_stale"
    assert rec.signal_type == "stale"
    assert "stale" in rec.rationale.lower()


def test_playbook_signal_mapping(sample_signals):
    """Test missing_playbook signal maps to create_playbook action."""
    engine = RecommendationEngine()
    playbook_signal = [
        s for s in sample_signals if s["signal_type"] == "missing_playbook"
    ][0]

    rec = engine._signal_to_recommendation(playbook_signal)

    assert rec.action == "create_playbook"
    assert rec.signal_type == "missing_playbook"
    assert "recurring" in rec.rationale.lower()


def test_recommendation_id_generation(sample_signals):
    """Test recommendation IDs are unique and sequential."""
    engine = RecommendationEngine()
    recommendations = engine.generate_recommendations(sample_signals)

    ids = [r.recommendation_id for r in recommendations]

    # All IDs should be unique
    assert len(ids) == len(set(ids))

    # IDs should follow REC-NNNN format
    for rec_id in ids:
        assert rec_id.startswith("REC-")
        assert len(rec_id) == 8  # REC-0001 format


def test_get_recommendation(sample_signals):
    """Test retrieving a specific recommendation by ID."""
    engine = RecommendationEngine()
    recommendations = engine.generate_recommendations(sample_signals)

    first_rec = recommendations[0]
    retrieved = engine.get_recommendation(first_rec.recommendation_id)

    assert retrieved is not None
    assert retrieved.recommendation_id == first_rec.recommendation_id


def test_get_nonexistent_recommendation():
    """Test retrieving a non-existent recommendation returns None."""
    engine = RecommendationEngine()
    result = engine.get_recommendation("REC-9999")
    assert result is None


def test_update_status(sample_signals):
    """Test updating recommendation status."""
    engine = RecommendationEngine()
    recommendations = engine.generate_recommendations(sample_signals)

    first_rec = recommendations[0]
    success = engine.update_status(first_rec.recommendation_id, "in_progress")

    assert success is True
    assert first_rec.status == "in_progress"


def test_filter_by_action(sample_signals):
    """Test filtering recommendations by action type."""
    engine = RecommendationEngine()
    engine.generate_recommendations(sample_signals)

    create_new = engine.filter_by_action("create_new")

    assert len(create_new) > 0
    assert all(r.action == "create_new" for r in create_new)


def test_filter_by_priority(sample_signals):
    """Test filtering recommendations by minimum priority."""
    engine = RecommendationEngine()
    engine.generate_recommendations(sample_signals)

    high_priority = engine.filter_by_priority(0.7)

    assert all(r.priority >= 0.7 for r in high_priority)


def test_effort_estimation():
    """Test effort estimation based on question count."""
    engine = RecommendationEngine()

    assert engine._estimate_effort(3) == "low"
    assert engine._estimate_effort(10) == "medium"
    assert engine._estimate_effort(20) == "high"


def test_generate_report(sample_signals):
    """Test report generation."""
    engine = RecommendationEngine()
    engine.generate_recommendations(sample_signals)

    report = engine.generate_report()

    assert isinstance(report, str)
    assert "RECOMMENDATIONS" in report
    assert "Priority" in report or "priority" in report


def test_priority_calculation_ranges(sample_signals):
    """Test all priorities are in valid range [0.0, 1.0]."""
    engine = RecommendationEngine()
    recommendations = engine.generate_recommendations(sample_signals)

    for rec in recommendations:
        assert 0.0 <= rec.priority <= 1.0


def test_empty_signals():
    """Test engine handles empty signal list gracefully."""
    engine = RecommendationEngine()
    recommendations = engine.generate_recommendations([])

    assert recommendations == []


if __name__ == "__main__":
    pytest.main([__file__, "-v"])


def test_custom_weights(sample_signals):
    signal = sample_signals[0]
    assert (
        RecommendationEngine((0, 1, 0)).generate_recommendations([signal])[0].priority
        == signal["recency_score"]
    )
    with pytest.raises(ValueError):
        RecommendationEngine((1, 1, 1))
