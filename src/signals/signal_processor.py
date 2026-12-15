"""
Signal processor that analyzes forum data to identify knowledge gaps,
stale content, and missing playbooks.
"""

from typing import List, Dict, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
import numpy as np
from collections import defaultdict, Counter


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
    evidence: List[str]  # Question IDs supporting this signal
    metadata: Dict


class SignalProcessor:
    """Analyzes forum posts to extract actionable signals."""
    
    def __init__(self, 
                 gap_threshold: float = 0.3,
                 stale_threshold: float = 0.4,
                 min_questions: int = 3):
        """
        Initialize signal processor.
        
        Args:
            gap_threshold: Min avg answer quality to flag as gap
            stale_threshold: Min negative sentiment to flag as stale
            min_questions: Min questions to form a signal
        """
        self.gap_threshold = gap_threshold
        self.stale_threshold = stale_threshold
        self.min_questions = min_questions
    
    def process(self, questions: List[Dict], answers: Dict[str, List[Dict]]) -> List[Signal]:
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
        playbook_signals = self._detect_missing_playbooks(topic_groups, questions, answers)
        signals.extend(playbook_signals)
        
        # Sort by severity (descending)
        signals.sort(key=lambda s: s.severity, reverse=True)
        
        return signals
    
    def _cluster_by_topic(self, questions: List[Dict]) -> Dict[str, List[str]]:
        """
        Cluster questions by topic using tags and simple keyword matching.
        
        Returns:
            Dict mapping topic to list of question IDs
        """
        topic_groups = defaultdict(list)
        
        for q in questions:
            # Use tags as topics
            tags = q.get('tags', [])
            if not tags:
                # Fallback: extract keywords from title
                tags = self._extract_keywords(q['title'])
            
            for tag in tags[:3]:  # Use top 3 tags
                topic_groups[tag].append(q['post_id'])
        
        # Filter out topics with too few questions
        return {
            topic: qids 
            for topic, qids in topic_groups.items() 
            if len(qids) >= self.min_questions
        }
    
    def _extract_keywords(self, text: str) -> List[str]:
        """Extract simple keywords from text."""
        # Remove common words
        stop_words = {'how', 'what', 'why', 'when', 'where', 'is', 'are', 'the', 'a', 'an', 'to', 'with'}
        words = text.lower().split()
        keywords = [w for w in words if w not in stop_words and len(w) > 3]
        return keywords[:3]
    
    def _detect_gaps(self, 
                     topic_groups: Dict[str, List[str]],
                     questions: List[Dict],
                     answers: Dict[str, List[Dict]]) -> List[Signal]:
        """
        Detect knowledge gaps: topics with many questions but low answer quality.
        """
        signals = []
        q_dict = {q['post_id']: q for q in questions}
        
        for topic, qids in topic_groups.items():
            # Calculate metrics
            topic_questions = [q_dict[qid] for qid in qids]
            
            unanswered_count = sum(1 for q in topic_questions if not q['is_answered'])
            total_questions = len(topic_questions)
            
            # Answer quality: ratio of questions with accepted answers
            accepted_count = sum(1 for q in topic_questions if q.get('accepted_answer_id'))
            avg_answer_quality = accepted_count / total_questions if total_questions > 0 else 0
            
            # Recency: weight recent questions higher
            avg_recency = self._calculate_recency_score(topic_questions)
            
            # Severity: combination of volume, low answer quality, and recency
            if avg_answer_quality < self.gap_threshold:
                severity = (
                    0.4 * min(total_questions / 20, 1.0) +  # Volume (capped at 20)
                    0.4 * (1.0 - avg_answer_quality) +       # Low answer quality
                    0.2 * avg_recency                         # Recency
                )
                
                signal = Signal(
                    signal_type='gap',
                    topic=topic,
                    severity=severity,
                    question_count=total_questions,
                    avg_score=np.mean([q['score'] for q in topic_questions]),
                    avg_answer_quality=avg_answer_quality,
                    recency_score=avg_recency,
                    evidence=qids[:10],  # Top 10 question IDs
                    metadata={
                        'unanswered_count': unanswered_count,
                        'unanswered_ratio': unanswered_count / total_questions
                    }
                )
                signals.append(signal)
        
        return signals
    
    def _detect_stale_content(self,
                             topic_groups: Dict[str, List[str]],
                             questions: List[Dict],
                             answers: Dict[str, List[Dict]]) -> List[Signal]:
        """
        Detect stale content: accepted answers with low scores or negative trends.
        """
        signals = []
        q_dict = {q['post_id']: q for q in questions}
        
        for topic, qids in topic_groups.items():
            topic_questions = [q_dict[qid] for qid in qids]
            
            # Find questions with accepted answers that have declining relevance
            stale_questions = []
            for q in topic_questions:
                if q.get('accepted_answer_id') and q['answer_count'] > 1:
                    # Check if accepted answer has low score compared to question
                    q_answers = answers.get(q['post_id'], [])
                    if q_answers:
                        accepted = next((a for a in q_answers if a.get('is_accepted')), None)
                        if accepted and accepted['score'] < q['score'] * 0.5:
                            stale_questions.append(q['post_id'])
            
            if len(stale_questions) >= self.min_questions:
                severity = (
                    0.5 * min(len(stale_questions) / 10, 1.0) +
                    0.5 * self._calculate_recency_score([q_dict[qid] for qid in stale_questions])
                )
                
                signal = Signal(
                    signal_type='stale',
                    topic=topic,
                    severity=severity,
                    question_count=len(stale_questions),
                    avg_score=np.mean([q_dict[qid]['score'] for qid in stale_questions]),
                    avg_answer_quality=0.0,  # Not applicable for stale
                    recency_score=self._calculate_recency_score([q_dict[qid] for qid in stale_questions]),
                    evidence=stale_questions[:10],
                    metadata={
                        'total_affected': len(stale_questions)
                    }
                )
                signals.append(signal)
        
        return signals
    
    def _detect_missing_playbooks(self,
                                  topic_groups: Dict[str, List[str]],
                                  questions: List[Dict],
                                  answers: Dict[str, List[Dict]]) -> List[Signal]:
        """
        Detect missing playbooks: recurring issue patterns with no comprehensive guide.
        Look for questions with similar patterns (error messages, workflows).
        """
        signals = []
        q_dict = {q['post_id']: q for q in questions}
        
        for topic, qids in topic_groups.items():
            topic_questions = [q_dict[qid] for qid in qids]
            
            # Look for common patterns in titles (simplified heuristic)
            title_patterns = self._extract_common_patterns([q['title'] for q in topic_questions])
            
            for pattern, matching_qids in title_patterns.items():
                if len(matching_qids) >= self.min_questions:
                    # Check if any of these questions have comprehensive answers
                    has_comprehensive = any(
                        q_dict[qid]['answer_count'] > 2 and q_dict[qid]['is_answered']
                        for qid in matching_qids
                    )
                    
                    if not has_comprehensive:
                        severity = (
                            0.6 * min(len(matching_qids) / 15, 1.0) +
                            0.4 * self._calculate_recency_score([q_dict[qid] for qid in matching_qids])
                        )
                        
                        signal = Signal(
                            signal_type='missing_playbook',
                            topic=f"{topic}:{pattern}",
                            severity=severity,
                            question_count=len(matching_qids),
                            avg_score=np.mean([q_dict[qid]['score'] for qid in matching_qids]),
                            avg_answer_quality=0.0,
                            recency_score=self._calculate_recency_score([q_dict[qid] for qid in matching_qids]),
                            evidence=matching_qids[:10],
                            metadata={
                                'pattern': pattern,
                                'recurring_count': len(matching_qids)
                            }
                        )
                        signals.append(signal)
        
        return signals
    
    def _extract_common_patterns(self, titles: List[str]) -> Dict[str, List[str]]:
        """Extract common patterns from question titles."""
        # Simplified: look for common bigrams
        from itertools import combinations
        
        patterns = defaultdict(list)
        
        # Collect all bigrams
        all_bigrams = []
        for i, title in enumerate(titles):
            words = title.lower().split()
            bigrams = [' '.join(words[j:j+2]) for j in range(len(words)-1)]
            for bg in bigrams:
                patterns[bg].append(str(i))
        
        # Keep only patterns that appear multiple times
        return {p: qids for p, qids in patterns.items() if len(qids) >= 3}
    
    def _calculate_recency_score(self, questions: List[Dict]) -> float:
        """
        Calculate recency score (0.0 to 1.0) based on question ages.
        Recent questions get higher scores.
        """
        if not questions:
            return 0.0
        
        now = datetime.now()
        ages_days = []
        
        for q in questions:
            created = datetime.fromisoformat(q['created_at'].replace('Z', '+00:00'))
            age_days = (now - created.replace(tzinfo=None)).days
            ages_days.append(age_days)
        
        avg_age = np.mean(ages_days)
        
        # Exponential decay: score = e^(-age/30)
        # Questions from last 30 days score ~0.4+, older decay rapidly
        recency = np.exp(-avg_age / 30)
        
        return float(recency)


if __name__ == "__main__":
    # Example usage with mock data
    questions = [
        {
            'post_id': '1',
            'title': 'How to fix authentication error in API',
            'tags': ['api', 'auth'],
            'created_at': '2026-12-01T10:00:00',
            'is_answered': False,
            'answer_count': 0,
            'accepted_answer_id': None,
            'score': 5
        },
        {
            'post_id': '2',
            'title': 'API authentication keeps failing',
            'tags': ['api', 'auth'],
            'created_at': '2026-12-05T14:00:00',
            'is_answered': False,
            'answer_count': 1,
            'accepted_answer_id': None,
            'score': 8
        },
        {
            'post_id': '3',
            'title': 'Cannot authenticate API requests',
            'tags': ['api', 'auth'],
            'created_at': '2026-12-10T09:00:00',
            'is_answered': False,
            'answer_count': 0,
            'accepted_answer_id': None,
            'score': 3
        },
    ]
    
    answers = {}
    
    processor = SignalProcessor()
    signals = processor.process(questions, answers)
    
    print(f"Found {len(signals)} signals:")
    for sig in signals:
        print(f"- [{sig.signal_type}] {sig.topic} (severity: {sig.severity:.2f}, questions: {sig.question_count})")
