"""
Forum scraper module for collecting support questions and answers.
Supports multiple forum types with pluggable adapters.
"""

import time
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict
from datetime import datetime
import requests
from bs4 import BeautifulSoup


@dataclass
class ForumPost:
    """Represents a single forum post (question or answer)."""
    post_id: str
    title: str
    body: str
    author: str
    created_at: datetime
    updated_at: Optional[datetime]
    view_count: int
    score: int
    answer_count: int
    is_answered: bool
    accepted_answer_id: Optional[str]
    tags: List[str]
    url: str


@dataclass
class Answer:
    """Represents an answer to a forum question."""
    answer_id: str
    question_id: str
    body: str
    author: str
    created_at: datetime
    score: int
    is_accepted: bool
    comment_count: int


class ForumScraper:
    """Base class for forum scrapers."""
    
    def __init__(self, base_url: str, rate_limit_delay: float = 1.0):
        self.base_url = base_url
        self.rate_limit_delay = rate_limit_delay
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'KB-Optimizer/1.0 (Educational Project)'
        })
    
    def scrape_questions(self, 
                        tag: Optional[str] = None,
                        limit: int = 100,
                        days_back: int = 30) -> List[ForumPost]:
        """
        Scrape questions from the forum.
        
        Args:
            tag: Filter by tag (optional)
            limit: Maximum number of questions to fetch
            days_back: Only fetch questions from last N days
            
        Returns:
            List of ForumPost objects
        """
        raise NotImplementedError("Subclasses must implement scrape_questions")
    
    def scrape_answers(self, question_id: str) -> List[Answer]:
        """
        Scrape answers for a specific question.
        
        Args:
            question_id: The question ID
            
        Returns:
            List of Answer objects
        """
        raise NotImplementedError("Subclasses must implement scrape_answers")
    
    def _respect_rate_limit(self):
        """Sleep to respect rate limits."""
        time.sleep(self.rate_limit_delay)


class StackOverflowScraper(ForumScraper):
    """Scraper for Stack Overflow using the Stack Exchange API."""
    
    def __init__(self, api_key: Optional[str] = None):
        super().__init__("https://api.stackexchange.com/2.3")
        self.api_key = api_key
    
    def scrape_questions(self,
                        tag: Optional[str] = None,
                        limit: int = 100,
                        days_back: int = 30) -> List[ForumPost]:
        """Fetch questions from Stack Overflow API."""
        from_date = int((datetime.now().timestamp() - (days_back * 86400)))
        
        params = {
            'site': 'stackoverflow',
            'fromdate': from_date,
            'sort': 'votes',
            'order': 'desc',
            'pagesize': min(limit, 100),
            'filter': 'withbody'
        }
        
        if tag:
            params['tagged'] = tag
        
        if self.api_key:
            params['key'] = self.api_key
        
        response = self.session.get(f"{self.base_url}/questions", params=params)
        response.raise_for_status()
        
        self._respect_rate_limit()
        
        data = response.json()
        questions = []
        
        for item in data.get('items', []):
            post = ForumPost(
                post_id=str(item['question_id']),
                title=item['title'],
                body=item.get('body', ''),
                author=item.get('owner', {}).get('display_name', 'Unknown'),
                created_at=datetime.fromtimestamp(item['creation_date']),
                updated_at=datetime.fromtimestamp(item['last_activity_date']) 
                           if 'last_activity_date' in item else None,
                view_count=item.get('view_count', 0),
                score=item.get('score', 0),
                answer_count=item.get('answer_count', 0),
                is_answered=item.get('is_answered', False),
                accepted_answer_id=str(item['accepted_answer_id']) 
                                  if 'accepted_answer_id' in item else None,
                tags=item.get('tags', []),
                url=item['link']
            )
            questions.append(post)
        
        return questions
    
    def scrape_answers(self, question_id: str) -> List[Answer]:
        """Fetch answers for a specific question."""
        params = {
            'site': 'stackoverflow',
            'filter': 'withbody',
            'order': 'desc',
            'sort': 'votes'
        }
        
        if self.api_key:
            params['key'] = self.api_key
        
        url = f"{self.base_url}/questions/{question_id}/answers"
        response = self.session.get(url, params=params)
        response.raise_for_status()
        
        self._respect_rate_limit()
        
        data = response.json()
        answers = []
        
        for item in data.get('items', []):
            answer = Answer(
                answer_id=str(item['answer_id']),
                question_id=question_id,
                body=item.get('body', ''),
                author=item.get('owner', {}).get('display_name', 'Unknown'),
                created_at=datetime.fromtimestamp(item['creation_date']),
                score=item.get('score', 0),
                is_accepted=item.get('is_accepted', False),
                comment_count=item.get('comment_count', 0)
            )
            answers.append(answer)
        
        return answers


def save_to_json(posts: List[ForumPost], output_file: str):
    """Save scraped posts to JSON file."""
    import json
    
    data = [asdict(post) for post in posts]
    
    # Convert datetime objects to ISO format strings
    for item in data:
        item['created_at'] = item['created_at'].isoformat()
        if item['updated_at']:
            item['updated_at'] = item['updated_at'].isoformat()
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    # Example usage
    scraper = StackOverflowScraper()
    questions = scraper.scrape_questions(tag='python', limit=50, days_back=30)
    
    print(f"Scraped {len(questions)} questions")
    for q in questions[:5]:
        print(f"- {q.title} (Score: {q.score}, Answers: {q.answer_count})")
    
    save_to_json(questions, 'questions.json')
