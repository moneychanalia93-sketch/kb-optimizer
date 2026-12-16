# Knowledge Base Optimizer

Which support topics deserve an editor’s attention first? This Python command-line tool groups Stack Overflow questions by tag, flags possible gaps and ranks article ideas. Each recommendation includes question IDs so a reviewer can check the evidence. Optional OpenAI drafts run after ranking.

## Try the offline demo

Use Python 3.11 or later in a virtual environment.

```sh
python -m pip install -r requirements.txt
python demo.py
```

The 11 synthetic questions produce four possible gaps and two playbook suggestions. The same three posts (q8, q9 and q10) mention “connection timeout” under two tags. Before assigning two articles, compare their evidence IDs. The [demo regression test](tests/test_pipeline.py) checks that the timeout suggestion points back to all three posts. The demo has too few qualifying accepted answers to trigger a stale-content review.

## Run on Stack Overflow

```sh
python src/main.py --tag python --limit 110 --days 30 --answer-limit 3
```

Start with [the usage guide](docs/USAGE.md) for API limits and optional drafts. Open `output/recommendations_report.txt` for the top ten. Match the IDs in `recommendations.json` to the links in `questions.json` before acting.

One run on December 15, 2026 fetched 110 questions across two pages and checked answers for the first three questions. It produced six article suggestions and eight playbook suggestions. One repeated phrase was “does milvus”. That phrase alone tells an editor little about the underlying issue. The tool needs human review, especially for short phrases and overlapping tags. Live data changes over time.

## How ranking works

The default score gives 50% weight to signal severity, 30% to recency and 20% to volume. The [ranking function](src/recommender/recommendation_engine.py) caps the volume contribution at 20 questions. With default weights, five questions add 0.05 to the score, while 20 and 200 both add 0.20. This limits how much a busy tag can dominate the list. The [design notes](docs/DESIGN.md) define each feature and its limitations.

In a [synthetic sensitivity analysis](experiments/ranking_sensitivity.ipynb), raising volume’s weight to 60% retained only four of the original top ten recommendations. Shortening the decay time from 30 days to seven retained five. These results measure how the ordering changes. Evaluating usefulness would require independent editorial judgments.

![Number of baseline top-ten recommendations retained under different settings](results/ranking_sensitivity.png)

## Reproduce the checks

```sh
python -m pip install -r requirements-dev.txt
python -m pytest --cov=src --cov-report=term-missing
python -m experiments.benchmark
```

The [benchmark](results/benchmark_results.csv) measures detection and ranking on prebuilt synthetic inputs. On Linux x86-64 with Python 3.12.16 and NumPy 2.3.5, the median of three runs for 100,000 posts was 0.457 seconds. A separate memory run recorded 13.1 MiB of peak traced allocations. Input creation, HTTP, file writes and model calls are excluded. This workload uses short titles, one tag per post and no answer retrieval.

To rerun the notebook, install `experiments/requirements.txt` and open it with JupyterLab. See the [score comparisons](results/sensitivity.csv) and [sample top ten](results/sample_recommendations.json).
