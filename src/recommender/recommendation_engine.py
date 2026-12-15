"""
Recommendation engine that prioritizes signals and generates
next-best-action recommendations for content owners.
"""

from typing import List, Dict, Optional
from dataclasses import dataclass, asdict
from datetime import datetime
import json


@dataclass
class Recommendation:
    """Represents a recommended action for content owners."""
    recommendation_id: str
    signal_type: str
    topic: str
    priority: float  # 0.0 to 1.0
    action: str  # 'create_new', 'update_existing', 'refresh_stale', 'create_playbook'
    title: str
    rationale: str
    impact_estimate: str
    effort_estimate: str  # 'low', 'medium', 'high'
    evidence_count: int
    evidence_urls: List[str]
    created_at: datetime
    status: str  # 'pending', 'in_progress', 'completed', 'dismissed'
    metadata: Dict


class RecommendationEngine:
    """Generates and ranks recommendations from signals."""
    
    def __init__(self):
        self.recommendations = []
        self.next_id = 1
    
    def generate_recommendations(self, signals: List[Dict]) -> List[Recommendation]:
        """
        Generate prioritized recommendations from signals.
        
        Args:
            signals: List of Signal objects (as dicts)
            
        Returns:
            List of Recommendation objects ordered by priority
        """
        recommendations = []
        
        for signal in signals:
            rec = self._signal_to_recommendation(signal)
            recommendations.append(rec)
        
        # Sort by priority
        recommendations.sort(key=lambda r: r.priority, reverse=True)
        
        self.recommendations = recommendations
        return recommendations
    
    def _signal_to_recommendation(self, signal: Dict) -> Recommendation:
        """Convert a signal to a recommendation with action and rationale."""
        signal_type = signal['signal_type']
        
        # Determine action based on signal type
        if signal_type == 'gap':
            action = 'create_new'
            title = f"Create KB article: {signal['topic']}"
            rationale = (
                f"Knowledge gap detected: {signal['question_count']} questions "
                f"with {signal['metadata']['unanswered_ratio']:.0%} unanswered. "
                f"Users need guidance on {signal['topic']}."
            )
            impact = f"Could resolve {signal['question_count']} active questions"
            effort = self._estimate_effort(signal['question_count'])
            
        elif signal_type == 'stale':
            action = 'refresh_stale'
            title = f"Update outdated content: {signal['topic']}"
            rationale = (
                f"Stale content detected: {signal['metadata']['total_affected']} questions "
                f"indicate accepted answers are no longer accurate. Content needs refresh."
            )
            impact = f"Would improve {signal['question_count']} affected answers"
            effort = 'medium'
            
        elif signal_type == 'missing_playbook':
            action = 'create_playbook'
            pattern = signal['metadata']['pattern']
            title = f"Create troubleshooting playbook: {pattern}"
            rationale = (
                f"Recurring issue pattern: {signal['question_count']} similar questions "
                f"about '{pattern}' with no comprehensive guide. Playbook would prevent repeat questions."
            )
            impact = f"Would address {signal['metadata']['recurring_count']} recurring questions"
            effort = 'high'
        
        else:
            action = 'review'
            title = f"Review signal: {signal['topic']}"
            rationale = "Unclassified signal requiring manual review"
            impact = "Unknown"
            effort = 'low'
        
        # Priority calculation: blend severity, recency, and impact
        priority = (
            0.5 * signal['severity'] +
            0.3 * signal['recency_score'] +
            0.2 * min(signal['question_count'] / 20, 1.0)
        )
        
        rec_id = f"REC-{self.next_id:04d}"
        self.next_id += 1
        
        return Recommendation(
            recommendation_id=rec_id,
            signal_type=signal_type,
            topic=signal['topic'],
            priority=priority,
            action=action,
            title=title,
            rationale=rationale,
            impact_estimate=impact,
            effort_estimate=effort,
            evidence_count=len(signal['evidence']),
            evidence_urls=signal['evidence'][:5],  # Top 5
            created_at=datetime.now(),
            status='pending',
            metadata={
                'severity': signal['severity'],
                'question_count': signal['question_count'],
                'avg_score': signal['avg_score']
            }
        )
    
    def _estimate_effort(self, question_count: int) -> str:
        """Estimate effort level based on complexity indicators."""
        if question_count < 5:
            return 'low'
        elif question_count < 15:
            return 'medium'
        else:
            return 'high'
    
    def get_recommendation(self, rec_id: str) -> Optional[Recommendation]:
        """Retrieve a specific recommendation by ID."""
        for rec in self.recommendations:
            if rec.recommendation_id == rec_id:
                return rec
        return None
    
    def update_status(self, rec_id: str, new_status: str) -> bool:
        """Update the status of a recommendation."""
        rec = self.get_recommendation(rec_id)
        if rec:
            rec.status = new_status
            return True
        return False
    
    def filter_by_action(self, action: str) -> List[Recommendation]:
        """Filter recommendations by action type."""
        return [r for r in self.recommendations if r.action == action]
    
    def filter_by_priority(self, min_priority: float) -> List[Recommendation]:
        """Filter recommendations by minimum priority."""
        return [r for r in self.recommendations if r.priority >= min_priority]
    
    def to_json(self, output_file: str):
        """Save recommendations to JSON file."""
        data = [asdict(rec) for rec in self.recommendations]
        
        # Convert datetime to ISO format
        for item in data:
            item['created_at'] = item['created_at'].isoformat()
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    
    def generate_report(self) -> str:
        """Generate a human-readable report of recommendations."""
        lines = []
        lines.append("=" * 80)
        lines.append("KNOWLEDGE BASE OPTIMIZATION RECOMMENDATIONS")
        lines.append("=" * 80)
        lines.append("")
        
        total = len(self.recommendations)
        by_action = {}
        for rec in self.recommendations:
            by_action[rec.action] = by_action.get(rec.action, 0) + 1
        
        lines.append(f"Total Recommendations: {total}")
        lines.append(f"By Action:")
        for action, count in sorted(by_action.items(), key=lambda x: -x[1]):
            lines.append(f"  - {action}: {count}")
        lines.append("")
        
        lines.append("=" * 80)
        lines.append("TOP 10 PRIORITY RECOMMENDATIONS")
        lines.append("=" * 80)
        lines.append("")
        
        for i, rec in enumerate(self.recommendations[:10], 1):
            lines.append(f"{i}. [{rec.recommendation_id}] {rec.title}")
            lines.append(f"   Priority: {rec.priority:.2f} | Action: {rec.action} | Effort: {rec.effort_estimate}")
            lines.append(f"   {rec.rationale}")
            lines.append(f"   Impact: {rec.impact_estimate}")
            lines.append(f"   Evidence: {rec.evidence_count} questions")
            lines.append("")
        
        return "\n".join(lines)


if __name__ == "__main__":
    # Example usage
    from src.signals.signal_processor import Signal
    
    mock_signals = [
        {
            'signal_type': 'gap',
            'topic': 'api-authentication',
            'severity': 0.85,
            'question_count': 12,
            'avg_score': 6.5,
            'avg_answer_quality': 0.2,
            'recency_score': 0.9,
            'evidence': ['q1', 'q2', 'q3', 'q4', 'q5'],
            'metadata': {
                'unanswered_count': 8,
                'unanswered_ratio': 0.67
            }
        },
        {
            'signal_type': 'stale',
            'topic': 'python-async',
            'severity': 0.65,
            'question_count': 7,
            'avg_score': 15.3,
            'avg_answer_quality': 0.0,
            'recency_score': 0.5,
            'evidence': ['q10', 'q11', 'q12'],
            'metadata': {
                'total_affected': 7
            }
        }
    ]
    
    engine = RecommendationEngine()
    recommendations = engine.generate_recommendations(mock_signals)
    
    print(engine.generate_report())
    
    # Save to file
    engine.to_json('recommendations.json')
