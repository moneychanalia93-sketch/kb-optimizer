"""
Draft generator that uses LLM to auto-generate KB article drafts
from recommendations and evidence questions.
"""

from typing import List, Dict, Optional
import os
from dataclasses import dataclass
from openai import OpenAI


@dataclass
class KBDraft:
    """Represents a generated KB article draft."""
    recommendation_id: str
    title: str
    content: str
    metadata: Dict
    
    def to_markdown(self) -> str:
        """Convert draft to markdown format."""
        lines = [
            f"# {self.title}",
            "",
            f"**Generated for**: {self.recommendation_id}",
            f"**Topic**: {self.metadata.get('topic', 'N/A')}",
            "",
            "---",
            "",
            self.content
        ]
        return "\n".join(lines)


class DraftGenerator:
    """Generates KB article drafts using LLM."""
    
    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-4"):
        """
        Initialize draft generator.
        
        Args:
            api_key: OpenAI API key (or use OPENAI_API_KEY env var)
            model: Model to use for generation
        """
        self.client = OpenAI(api_key=api_key or os.getenv('OPENAI_API_KEY'))
        self.model = model
    
    def generate_draft(self,
                      recommendation: Dict,
                      evidence_questions: List[Dict],
                      evidence_answers: Optional[List[Dict]] = None) -> KBDraft:
        """
        Generate a KB article draft for a recommendation.
        
        Args:
            recommendation: Recommendation dict
            evidence_questions: List of question dicts supporting the recommendation
            evidence_answers: Optional list of answer dicts
            
        Returns:
            KBDraft object
        """
        action = recommendation['action']
        
        if action == 'create_new':
            return self._generate_new_article(recommendation, evidence_questions, evidence_answers)
        elif action == 'refresh_stale':
            return self._generate_refresh_draft(recommendation, evidence_questions, evidence_answers)
        elif action == 'create_playbook':
            return self._generate_playbook(recommendation, evidence_questions, evidence_answers)
        else:
            return self._generate_generic_draft(recommendation, evidence_questions)
    
    def _generate_new_article(self,
                             recommendation: Dict,
                             questions: List[Dict],
                             answers: Optional[List[Dict]]) -> KBDraft:
        """Generate a new KB article from scratch."""
        # Build context from questions
        context = self._build_context(questions, answers)
        
        prompt = f"""You are a technical writer creating a knowledge base article.

Topic: {recommendation['topic']}
Rationale: {recommendation['rationale']}

Based on the following customer questions and any available answers, write a comprehensive KB article that addresses the common issues and questions.

Customer Questions:
{context}

Requirements:
1. Clear, actionable title
2. Brief overview/summary
3. Step-by-step solution or explanation
4. Common pitfalls to avoid
5. Related topics or additional resources
6. Use markdown formatting

Write the KB article now:"""
        
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "You are a technical writer creating clear, actionable knowledge base articles."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=2000
        )
        
        content = response.choices[0].message.content
        
        return KBDraft(
            recommendation_id=recommendation['recommendation_id'],
            title=recommendation['title'],
            content=content,
            metadata={
                'topic': recommendation['topic'],
                'action': 'create_new',
                'evidence_count': len(questions)
            }
        )
    
    def _generate_refresh_draft(self,
                               recommendation: Dict,
                               questions: List[Dict],
                               answers: Optional[List[Dict]]) -> KBDraft:
        """Generate updated content for stale articles."""
        context = self._build_context(questions, answers)
        
        prompt = f"""You are updating an outdated knowledge base article.

Topic: {recommendation['topic']}
Issue: Content is stale based on recent customer feedback

Recent Questions & Feedback:
{context}

Requirements:
1. Identify what information is outdated
2. Provide updated, accurate guidance
3. Address recent user concerns
4. Maintain clear, step-by-step format
5. Note what changed from previous guidance

Write the updated KB article:"""
        
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "You are a technical writer updating outdated documentation."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=2000
        )
        
        content = response.choices[0].message.content
        
        return KBDraft(
            recommendation_id=recommendation['recommendation_id'],
            title=recommendation['title'],
            content=content,
            metadata={
                'topic': recommendation['topic'],
                'action': 'refresh_stale',
                'evidence_count': len(questions)
            }
        )
    
    def _generate_playbook(self,
                          recommendation: Dict,
                          questions: List[Dict],
                          answers: Optional[List[Dict]]) -> KBDraft:
        """Generate a troubleshooting playbook for recurring issues."""
        context = self._build_context(questions, answers)
        
        prompt = f"""You are creating a troubleshooting playbook for a recurring customer issue.

Pattern: {recommendation['metadata'].get('pattern', recommendation['topic'])}
Frequency: {recommendation['evidence_count']} similar questions

Customer Reports:
{context}

Requirements:
1. Clear problem statement
2. Common symptoms and error messages
3. Step-by-step troubleshooting procedure
4. Root cause analysis
5. Prevention tips
6. When to escalate
7. Use markdown with clear sections

Write the troubleshooting playbook:"""
        
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "You are a technical support lead writing troubleshooting playbooks."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=2500
        )
        
        content = response.choices[0].message.content
        
        return KBDraft(
            recommendation_id=recommendation['recommendation_id'],
            title=recommendation['title'],
            content=content,
            metadata={
                'topic': recommendation['topic'],
                'action': 'create_playbook',
                'pattern': recommendation['metadata'].get('pattern'),
                'evidence_count': len(questions)
            }
        )
    
    def _generate_generic_draft(self,
                               recommendation: Dict,
                               questions: List[Dict]) -> KBDraft:
        """Generate a generic draft when action type is unclear."""
        context = self._build_context(questions, None)
        
        content = f"""## {recommendation['title']}

**Rationale**: {recommendation['rationale']}

**Impact**: {recommendation['impact_estimate']}

### Evidence
{recommendation['evidence_count']} related questions identified.

### Suggested Content

{context}

---
*This is a placeholder draft. Manual review required.*
"""
        
        return KBDraft(
            recommendation_id=recommendation['recommendation_id'],
            title=recommendation['title'],
            content=content,
            metadata={
                'topic': recommendation['topic'],
                'action': recommendation['action'],
                'evidence_count': len(questions)
            }
        )
    
    def _build_context(self,
                      questions: List[Dict],
                      answers: Optional[List[Dict]]) -> str:
        """Build context string from questions and answers."""
        lines = []
        
        for i, q in enumerate(questions[:10], 1):  # Limit to 10 questions
            lines.append(f"\n**Question {i}**: {q.get('title', 'Untitled')}")
            if 'body' in q and q['body']:
                # Truncate long bodies
                body = q['body'][:300] + "..." if len(q['body']) > 300 else q['body']
                lines.append(f"{body}")
            
            # Add answers if available
            if answers:
                q_answers = [a for a in answers if a.get('question_id') == q.get('post_id')]
                if q_answers:
                    best_answer = max(q_answers, key=lambda a: a.get('score', 0))
                    answer_body = best_answer.get('body', '')
                    if answer_body:
                        answer_text = answer_body[:200] + "..." if len(answer_body) > 200 else answer_body
                        lines.append(f"*Answer*: {answer_text}")
        
        return "\n".join(lines)
    
    def save_draft(self, draft: KBDraft, output_file: str):
        """Save draft to markdown file."""
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(draft.to_markdown())


if __name__ == "__main__":
    # Mock usage (requires OpenAI API key)
    mock_recommendation = {
        'recommendation_id': 'REC-0001',
        'title': 'How to fix API authentication errors',
        'topic': 'api-authentication',
        'rationale': 'Many users struggling with API auth',
        'impact_estimate': 'Could resolve 12 questions',
        'action': 'create_new',
        'evidence_count': 3,
        'metadata': {}
    }
    
    mock_questions = [
        {
            'post_id': 'q1',
            'title': 'API returns 401 unauthorized',
            'body': 'I keep getting 401 errors when calling the API. My API key looks correct.'
        },
        {
            'post_id': 'q2',
            'title': 'Authentication fails with valid credentials',
            'body': 'My credentials work in Postman but fail in production code.'
        }
    ]
    
    # Note: This requires OPENAI_API_KEY environment variable
    if os.getenv('OPENAI_API_KEY'):
        generator = DraftGenerator()
        draft = generator.generate_draft(mock_recommendation, mock_questions)
        print(draft.to_markdown())
        generator.save_draft(draft, 'draft_example.md')
    else:
        print("Set OPENAI_API_KEY environment variable to test draft generation")
