"""
Demo script showing the KB Optimizer in action with synthetic data.
Runs without requiring API keys or external services.
"""

import sys
from datetime import datetime, timedelta
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from recommender.recommendation_engine import RecommendationEngine
from signals.signal_processor import SignalProcessor


def generate_synthetic_data():
    """Generate synthetic forum data for demonstration."""
    base_date = datetime.now()

    questions = [
        # Knowledge gap: API authentication issues
        {
            "post_id": "q1",
            "title": "API returns 401 unauthorized error",
            "body": "I keep getting 401 errors when calling the API with my key.",
            "tags": ["api", "auth"],
            "created_at": (base_date - timedelta(days=2)).isoformat(),
            "is_answered": False,
            "answer_count": 0,
            "accepted_answer_id": None,
            "score": 12,
        },
        {
            "post_id": "q2",
            "title": "How to authenticate API requests?",
            "body": "What is the correct way to pass authentication headers?",
            "tags": ["api", "auth"],
            "created_at": (base_date - timedelta(days=5)).isoformat(),
            "is_answered": False,
            "answer_count": 1,
            "accepted_answer_id": None,
            "score": 8,
        },
        {
            "post_id": "q3",
            "title": "API key not working in production",
            "body": "My API key works in dev but fails in production.",
            "tags": ["api", "auth"],
            "created_at": (base_date - timedelta(days=1)).isoformat(),
            "is_answered": False,
            "answer_count": 0,
            "accepted_answer_id": None,
            "score": 15,
        },
        {
            "post_id": "q4",
            "title": "Authentication fails with valid credentials",
            "body": "Credentials work in Postman but not in my code.",
            "tags": ["api", "auth"],
            "created_at": (base_date - timedelta(days=3)).isoformat(),
            "is_answered": False,
            "answer_count": 2,
            "accepted_answer_id": None,
            "score": 10,
        },
        # Stale content: Rate limiting guidance outdated
        {
            "post_id": "q5",
            "title": "Rate limit documentation incorrect",
            "body": "The docs say 100 req/min but I am hitting limits at 50.",
            "tags": ["api", "rate-limit"],
            "created_at": (base_date - timedelta(days=10)).isoformat(),
            "is_answered": True,
            "answer_count": 2,
            "accepted_answer_id": "a1",
            "score": 25,
        },
        {
            "post_id": "q6",
            "title": "Rate limits changed?",
            "body": "Getting rate limited faster than documented.",
            "tags": ["api", "rate-limit"],
            "created_at": (base_date - timedelta(days=7)).isoformat(),
            "is_answered": True,
            "answer_count": 1,
            "accepted_answer_id": "a2",
            "score": 18,
        },
        {
            "post_id": "q7",
            "title": "Old rate limit info does not work",
            "body": "Following the accepted answer but still getting 429 errors.",
            "tags": ["api", "rate-limit"],
            "created_at": (base_date - timedelta(days=4)).isoformat(),
            "is_answered": False,
            "answer_count": 0,
            "accepted_answer_id": None,
            "score": 20,
        },
        # Missing playbook: Connection timeout pattern
        {
            "post_id": "q8",
            "title": "Connection timeout after 30 seconds",
            "body": "Requests time out after exactly 30 seconds.",
            "tags": ["timeout", "connection"],
            "created_at": (base_date - timedelta(days=6)).isoformat(),
            "is_answered": False,
            "answer_count": 1,
            "accepted_answer_id": None,
            "score": 7,
        },
        {
            "post_id": "q9",
            "title": "How to handle connection timeout errors?",
            "body": "Getting timeout errors intermittently.",
            "tags": ["timeout", "connection"],
            "created_at": (base_date - timedelta(days=8)).isoformat(),
            "is_answered": False,
            "answer_count": 0,
            "accepted_answer_id": None,
            "score": 5,
        },
        {
            "post_id": "q10",
            "title": "Connection timeout in production only",
            "body": "Works in dev, times out in production.",
            "tags": ["timeout", "connection"],
            "created_at": (base_date - timedelta(days=2)).isoformat(),
            "is_answered": False,
            "answer_count": 0,
            "accepted_answer_id": None,
            "score": 9,
        },
        {
            "post_id": "q11",
            "title": "Frequent timeout errors",
            "body": "Getting timeout after 30s consistently.",
            "tags": ["timeout", "connection"],
            "created_at": (base_date - timedelta(days=1)).isoformat(),
            "is_answered": False,
            "answer_count": 1,
            "accepted_answer_id": None,
            "score": 11,
        },
    ]

    answers = {
        "q5": [
            {
                "answer_id": "a1",
                "question_id": "q5",
                "body": "The old limit was 100/min, documented 2 years ago.",
                "score": 5,  # Low relative score merits review
                "is_accepted": True,
            }
        ],
        "q6": [
            {
                "answer_id": "a2",
                "question_id": "q6",
                "body": "Follow the documentation at docs.example.com",
                "score": 3,
                "is_accepted": True,
            }
        ],
    }

    return questions, answers


def main():
    """Run the demo."""
    print("=" * 80)
    print("KB OPTIMIZER DEMO")
    print("Running with synthetic forum data")
    print("=" * 80)
    print()

    # Generate synthetic data
    print("[1/3] Loading synthetic forum data...")
    questions, answers = generate_synthetic_data()
    print(
        f"  ✓ Loaded {len(questions)} questions and {sum(len(a) for a in answers.values())} answers"
    )
    print()

    # Process signals
    print("[2/3] Processing signals...")
    processor = SignalProcessor(gap_threshold=0.3, stale_threshold=0.4, min_questions=3)
    signals = processor.process(questions, answers)
    print(f"  ✓ Identified {len(signals)} signals:")
    print()

    for sig in signals:
        print(f"  [{sig.signal_type.upper()}] {sig.topic}")
        print(
            f"    Severity: {sig.severity:.2f} | Questions: {sig.question_count} | Recency: {sig.recency_score:.2f}"
        )
        print(f"    Evidence: {', '.join(sig.evidence[:3])}")
        print()

    # Generate recommendations
    print("[3/3] Generating recommendations...")
    engine = RecommendationEngine()
    signals_dict = [vars(s) for s in signals]
    recommendations = engine.generate_recommendations(signals_dict)
    print(f"  ✓ Generated {len(recommendations)} recommendations")
    print()

    # Display top recommendations
    print("=" * 80)
    print("TOP RECOMMENDATIONS")
    print("=" * 80)
    print()

    for i, rec in enumerate(recommendations[:5], 1):
        print(f"{i}. {rec.title}")
        print(f"   ID: {rec.recommendation_id}")
        print(
            f"   Priority: {rec.priority:.2f} | Action: {rec.action} | Effort: {rec.effort_estimate}"
        )
        print(f"   Rationale: {rec.rationale}")
        print(f"   Impact: {rec.impact_estimate}")
        print(f"   Evidence: {rec.evidence_count} questions")
        print()

    # Show summary
    print("=" * 80)
    print("SUMMARY")
    print("=" * 80)
    print()
    print(f"Total Signals: {len(signals)}")
    print(f"  - Gaps: {len([s for s in signals if s.signal_type == 'gap'])}")
    print(f"  - Stale: {len([s for s in signals if s.signal_type == 'stale'])}")
    print(
        f"  - Missing Playbooks: {len([s for s in signals if s.signal_type == 'missing_playbook'])}"
    )
    print()
    print(f"Total Recommendations: {len(recommendations)}")
    print(
        f"  - Create New: {len([r for r in recommendations if r.action == 'create_new'])}"
    )
    print(
        f"  - Refresh Stale: {len([r for r in recommendations if r.action == 'refresh_stale'])}"
    )
    print(
        f"  - Create Playbook: {len([r for r in recommendations if r.action == 'create_playbook'])}"
    )
    print()

    print("Demo complete! This shows how the system:")
    print("  1. Analyzes forum signals (gaps, stale content, recurring issues)")
    print("  2. Generates prioritized recommendations")
    print("  3. Estimates impact and effort for each action")
    print()
    print("Next steps:")
    print("  - Run with real data: python src/main.py --tag python --limit 100")
    print("  - Generate AI drafts: python src/main.py --tag python --generate-drafts")
    print("  - Run tests: python -m pytest tests/ -v")


if __name__ == "__main__":
    main()
