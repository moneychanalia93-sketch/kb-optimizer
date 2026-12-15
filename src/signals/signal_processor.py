"""
Signal processor that analyzes forum data to identify knowledge gaps,
stale content, and missing playbooks.
"""

from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime

import numpy as np


@dataclass
class Signal:
    """Represents a feedback signal extracted from forum data."""

    signal_type: str  # 'gap', 'stale', 'missing_playbook'
    topic: str
    severity: float  # 0.0 to 1.0
    question_count: int
    avg_score: float
    avg_answer_quality: float
    recency_score: float
    evidence: list[str]  # Question IDs supporting this signal
    metadata: dict


class SignalProcessor:
    """Analyzes forum posts to extract actionable signals."""

    def __init__(
        self,
        gap_threshold: float = 0.3,
        stale_threshold: float = 0.4,
        min_questions: int = 3,
        decay_days: float = 30,
        now: datetime | None = None,
    ):
        """
        Initialize signal processor.

        Args:
            gap_threshold: Min avg answer quality to flag as gap
            stale_threshold: Accepted answer to question vote ratio cutoff
            min_questions: Min questions to form a signal
        """
        if min_questions < 1 or not 0 < decay_days < float("inf"):
            raise ValueError("min_questions and decay_days must be positive")
        if not (0 <= gap_threshold <= 1 and 0 <= stale_threshold <= 1):
            raise ValueError("thresholds must be between zero and one")
        self.decay_days = decay_days
        self.now = now
        self.gap_threshold = gap_threshold
        self.stale_threshold = stale_threshold
        self.min_questions = min_questions

    def process(
        self, questions: list[dict], answers: dict[str, list[dict]]
    ) -> list[Signal]:
        """
        Process forum data and extract signals.

        Args:
            questions: List of question dictionaries
            answers: Dict mapping question_id to list of answer dicts

        Returns:
            List of Signal objects ordered by severity
        """
        signals = []

        # Group questions by topic
        topic_groups = self._cluster_by_topic(questions)

        # Detect knowledge gaps
        gap_signals = self._detect_gaps(topic_groups, questions, answers)
        signals.extend(gap_signals)

        # Detect stale content
        stale_signals = self._detect_stale_content(topic_groups, questions, answers)
        signals.extend(stale_signals)

        # Detect missing playbooks
        playbook_signals = self._detect_missing_playbooks(
            topic_groups, questions, answers
        )
        signals.extend(playbook_signals)

        # Sort by severity (descending)
        signals.sort(key=lambda s: s.severity, reverse=True)

        return signals

    def _cluster_by_topic(self, questions: list[dict]) -> dict[str, list[str]]:
        """
        Cluster questions by topic using tags and simple keyword matching.

        Returns:
            Dict mapping topic to list of question IDs
        """
        topic_groups = defaultdict(list)

        for q in questions:
            # Use tags as topics
            tags = q.get("tags", [])
            if not tags:
                # Fallback: extract keywords from title
                tags = self._extract_keywords(q["title"])

            for tag in dict.fromkeys(tags[:3]):  # Use top 3 tags
                topic_groups[tag].append(q["post_id"])

        # Filter out topics with too few questions
        return {
            topic: qids
            for topic, qids in topic_groups.items()
            if len(qids) >= self.min_questions
        }

    def _extract_keywords(self, text: str) -> list[str]:
        """Extract simple keywords from text."""
        # Remove common words
        stop_words = {
            "how",
            "what",
            "why",
            "when",
            "where",
            "is",
            "are",
            "the",
            "a",
            "an",
            "to",
            "with",
        }
        words = text.lower().split()
        keywords = [w for w in words if w not in stop_words and len(w) > 3]
        return keywords[:3]

    def _detect_gaps(
        self,
        topic_groups: dict[str, list[str]],
        questions: list[dict],
        answers: dict[str, list[dict]],
    ) -> list[Signal]:
        """
        Detect knowledge gaps: topics with many questions but low answer quality.
        """
        signals = []
        q_dict = {q["post_id"]: q for q in questions}

        for topic, qids in topic_groups.items():
            # Calculate metrics
            topic_questions = [q_dict[qid] for qid in qids]

            unanswered_count = sum(1 for q in topic_questions if not q["is_answered"])
            total_questions = len(topic_questions)

            # Answer quality: ratio of questions with accepted answers
            accepted_count = sum(
                1 for q in topic_questions if q.get("accepted_answer_id")
            )
            avg_answer_quality = (
                accepted_count / total_questions if total_questions > 0 else 0
            )

            # Recency: weight recent questions higher
            avg_recency = self._calculate_recency_score(topic_questions)

            if avg_answer_quality < self.gap_threshold:
                severity = 1 - avg_answer_quality
                signal = Signal(
                    signal_type="gap",
                    topic=topic,
                    severity=severity,
                    question_count=total_questions,
                    avg_score=np.mean([q["score"] for q in topic_questions]),
                    avg_answer_quality=avg_answer_quality,
                    recency_score=avg_recency,
                    evidence=qids[:10],  # Top 10 question IDs
                    metadata={
                        "unanswered_count": unanswered_count,
                        "unanswered_ratio": unanswered_count / total_questions,
                    },
                )
                signals.append(signal)

        return signals

    def _detect_stale_content(
        self,
        topic_groups: dict[str, list[str]],
        questions: list[dict],
        answers: dict[str, list[dict]],
    ) -> list[Signal]:
        """
        Detect stale content: accepted answers with low scores or negative trends.
        """
        signals = []
        q_dict = {q["post_id"]: q for q in questions}

        for topic, qids in topic_groups.items():
            topic_questions = [q_dict[qid] for qid in qids]

            # Find questions with accepted answers that have declining relevance
            stale_questions = []
            shortfalls = []
            for q in topic_questions:
                if q.get("accepted_answer_id") and q["answer_count"] > 1:
                    # Check if accepted answer has low score compared to question
                    q_answers = answers.get(q["post_id"], [])
                    if q_answers:
                        accepted = next(
                            (a for a in q_answers if a.get("is_accepted")), None
                        )
                        if (
                            accepted
                            and q["score"] > 0
                            and accepted["score"] < q["score"] * self.stale_threshold
                        ):
                            shortfalls.append(
                                1 - max(0, accepted["score"]) / q["score"]
                            )
                            stale_questions.append(q["post_id"])

            if len(stale_questions) >= self.min_questions:
                severity = float(np.mean(shortfalls))
                signal = Signal(
                    signal_type="stale",
                    topic=topic,
                    severity=severity,
                    question_count=len(stale_questions),
                    avg_score=np.mean(
                        [q_dict[qid]["score"] for qid in stale_questions]
                    ),
                    avg_answer_quality=0.0,  # Not applicable for stale
                    recency_score=self._calculate_recency_score(
                        [q_dict[qid] for qid in stale_questions]
                    ),
                    evidence=stale_questions[:10],
                    metadata={"total_affected": len(stale_questions)},
                )
                signals.append(signal)

        return signals

    def _detect_missing_playbooks(
        self,
        topic_groups: dict[str, list[str]],
        questions: list[dict],
        answers: dict[str, list[dict]],
    ) -> list[Signal]:
        """
        Detect missing playbooks: recurring issue patterns with no comprehensive guide.
        Look for questions with similar patterns (error messages, workflows).
        """
        signals = []
        q_dict = {q["post_id"]: q for q in questions}

        for topic, qids in topic_groups.items():
            topic_questions = [q_dict[qid] for qid in qids]

            # Look for common patterns in titles (simplified heuristic)
            title_patterns = self._extract_common_patterns(topic_questions)

            for pattern, matching_qids in title_patterns.items():
                if len(matching_qids) >= self.min_questions:
                    # Check if any of these questions have comprehensive answers
                    has_comprehensive = any(
                        q_dict[qid]["answer_count"] > 2 and q_dict[qid]["is_answered"]
                        for qid in matching_qids
                    )

                    if not has_comprehensive:
                        severity = sum(
                            not q_dict[i]["is_answered"] for i in matching_qids
                        ) / len(matching_qids)
                        signal = Signal(
                            signal_type="missing_playbook",
                            topic=f"{topic}:{pattern}",
                            severity=severity,
                            question_count=len(matching_qids),
                            avg_score=np.mean(
                                [q_dict[qid]["score"] for qid in matching_qids]
                            ),
                            avg_answer_quality=0.0,
                            recency_score=self._calculate_recency_score(
                                [q_dict[qid] for qid in matching_qids]
                            ),
                            evidence=matching_qids[:10],
                            metadata={
                                "pattern": pattern,
                                "recurring_count": len(matching_qids),
                            },
                        )
                        signals.append(signal)

        return signals

    def _extract_common_patterns(self, questions):
        """Count each phrase once per post and retain its original ID."""
        patterns = defaultdict(list)
        for post in questions:
            words = post["title"].lower().split()
            for pair in dict.fromkeys(zip(words, words[1:])):
                patterns[" ".join(pair)].append(post["post_id"])
        return {k: ids for k, ids in patterns.items() if len(ids) >= self.min_questions}

    @staticmethod
    def _utc(value):
        if isinstance(value, str):
            value = datetime.fromisoformat(value)
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)

    def _calculate_recency_score(self, questions):
        if not questions:
            return 0.0
        now = self._utc(self.now or datetime.now(UTC))
        ages = [
            max(0, (now - self._utc(q["created_at"])).total_seconds())
            for q in questions
        ]
        return float(np.exp(-sum(ages) / len(ages) / 86400 / self.decay_days))
