# KB Optimizer Usage Guide

## Quick Start

### 1. Setup

**Windows:**
```bash
setup.bat
```

**Mac/Linux:**
```bash
chmod +x setup.sh
./setup.sh
```

### 2. Run the Demo

The demo runs with synthetic data and requires no API keys:

```bash
# Windows
venv\Scripts\activate
python demo.py

# Mac/Linux
source venv/bin/activate
python demo.py
```

Expected output:
- 11 synthetic forum questions loaded
- 3-5 signals detected (gaps, stale content, recurring patterns)
- Prioritized recommendations with impact estimates

### 3. Run with Real Data

Scrape Stack Overflow (no API key required for read-only):

```bash
python src/main.py --tag python --limit 100 --days 30 --output output
```

Options:
- `--tag`: Filter by tag (e.g., `python`, `javascript`, `aws`)
- `--limit`: Max questions to scrape (default: 100)
- `--days`: Look back N days (default: 30)
- `--output`: Output directory (default: `output`)

Output files:
- `output/questions.json`: Raw scraped questions
- `output/signals.json`: Identified signals
- `output/recommendations.json`: Generated recommendations
- `output/recommendations_report.txt`: Human-readable report

### 4. Generate AI Drafts

To generate KB article drafts, provide an OpenAI API key:

```bash
export OPENAI_API_KEY=sk-...  # Mac/Linux
set OPENAI_API_KEY=sk-...     # Windows

python src/main.py --tag python --limit 50 --generate-drafts
```

Drafts are saved to `output/drafts/*.md` in markdown format.

### 5. Run Tests

```bash
pytest tests/ -v
```

Expected: All tests pass (10+ tests covering signal processing and recommendations).

## Configuration

### Signal Thresholds

Edit thresholds in `src/main.py` or create a config file:

```python
processor = SignalProcessor(
    gap_threshold=0.3,      # Min answer quality to flag as gap
    stale_threshold=0.4,    # Min negative signal to flag as stale
    min_questions=3         # Min questions to form a signal
)
```

### Rate Limiting

Control scraping speed to respect API limits:

```python
scraper = StackOverflowScraper()
scraper.rate_limit_delay = 1.0  # Seconds between requests
```

## Understanding the Output

### Signal Types

**Gap**: Topics with many questions but low answer quality
- Action: Create new KB article
- Example: "api-authentication" with 12 unanswered questions

**Stale**: Accepted answers with declining relevance
- Action: Refresh existing content
- Example: "rate-limit" docs contradicted by recent questions

**Missing Playbook**: Recurring issue patterns with no guide
- Action: Create troubleshooting playbook
- Example: "connection timeout" appearing in 10+ similar questions

### Priority Score

Recommendations are ranked by priority (0.0 to 1.0):

```
Priority = 0.5 × Severity + 0.3 × Recency + 0.2 × Volume
```

Higher priority = more urgent and higher impact.

### Effort Estimates

- **Low**: < 5 questions, straightforward topic
- **Medium**: 5-15 questions, moderate complexity
- **High**: 15+ questions, requires comprehensive guide

## Common Workflows

### Finding High-Impact Topics

```bash
# Scrape large dataset
python src/main.py --tag python --limit 500 --days 90

# Review top 10 recommendations
cat output/recommendations_report.txt
```

Look for high priority (>0.7) with medium/low effort.

### Tracking Outcomes

After publishing a KB article, record it:

```python
from src.recommender.recommendation_engine import RecommendationEngine

engine = RecommendationEngine()
# ... load recommendations ...
engine.update_status('REC-0001', 'completed')
```

### Monitoring Specific Topics

```bash
# Focus on authentication issues
python src/main.py --tag authentication --limit 200

# Focus on API errors
python src/main.py --tag api --limit 200
```

## Advanced Usage

### Custom Forum Adapter

Extend `ForumScraper` to support other forums:

```python
from src.scraper.forum_scraper import ForumScraper

class RedditScraper(ForumScraper):
    def scrape_questions(self, tag, limit, days_back):
        # Implement Reddit API calls
        pass
```

### Custom Signal Detection

Add new signal types in `SignalProcessor`:

```python
def _detect_trending_issues(self, topic_groups, questions, answers):
    # Identify rapidly growing question volume
    pass
```

### Batch Processing

Process multiple tags in parallel:

```bash
for tag in python javascript java aws; do
    python src/main.py --tag $tag --limit 100 --output output/$tag &
done
wait
```

## Troubleshooting

### "Rate limit exceeded"

Increase delay between requests:
```python
scraper.rate_limit_delay = 2.0  # Slow down to 1 request per 2 seconds
```

### "No signals found"

Lower thresholds or increase lookback period:
```bash
python src/main.py --days 90 --limit 500
```

### "Module not found"

Activate virtual environment:
```bash
# Windows
venv\Scripts\activate

# Mac/Linux
source venv/bin/activate
```

## Performance

### Benchmarks (on a typical laptop)

- **Scraping**: 100 questions in ~2 minutes (with 1s delay)
- **Signal Processing**: 1000 questions in <5 seconds
- **Recommendations**: 50 signals in <1 second
- **Draft Generation**: 1 article in ~10 seconds (depends on LLM)

### Optimization Tips

1. Use `--limit` to cap API calls
2. Cache scraped data and reprocess locally
3. Run draft generation separately after reviewing recommendations
4. Use faster models (gpt-3.5-turbo) for drafts during development

## Examples

### Example 1: Python API Questions

```bash
python src/main.py --tag python --tag api --limit 100 --generate-drafts
```

Output:
- Identifies gaps in Python API authentication docs
- Flags stale requests library examples
- Creates playbook for common `ConnectionError` patterns

### Example 2: AWS Questions

```bash
python src/main.py --tag amazon-web-services --limit 200 --days 60
```

Output:
- Detects knowledge gaps in new AWS service integrations
- Finds outdated SDK examples
- Spots recurring IAM permission issues

### Example 3: JavaScript Frameworks

```bash
python src/main.py --tag react --limit 150 --days 30
```

Output:
- Identifies gaps in React Hooks documentation
- Flags stale class component examples
- Creates troubleshooting guide for useEffect dependencies

## Integration

### CI/CD Pipeline

Run daily to monitor forum activity:

```yaml
# .github/workflows/kb-monitor.yml
name: KB Monitor
on:
  schedule:
    - cron: '0 0 * * *'  # Daily at midnight

jobs:
  monitor:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Run KB Optimizer
        run: |
          pip install -r requirements.txt
          python src/main.py --tag ${{ matrix.tag }} --limit 100
      - name: Upload results
        uses: actions/upload-artifact@v2
        with:
          name: kb-recommendations
          path: output/
```

### Dashboard Integration

Serve recommendations via API:

```python
from flask import Flask, jsonify
app = Flask(__name__)

@app.route('/recommendations')
def get_recommendations():
    # Load latest recommendations
    with open('output/recommendations.json') as f:
        return jsonify(json.load(f))
```

## Best Practices

1. **Start Small**: Run demo first, then small real datasets
2. **Review Signals**: Inspect signals.json before generating drafts
3. **Human Review**: Always review AI-generated drafts before publishing
4. **Track Outcomes**: Record which recommendations were acted on
5. **Iterate**: Adjust thresholds based on signal quality
6. **Cache Data**: Avoid re-scraping during development
7. **Test Changes**: Run pytest after modifying signal detection logic
