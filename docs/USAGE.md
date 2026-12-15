# Running the pipeline

From the repository root, install the dependencies shown in the [README](../README.md). The optional setup scripts create a venv and install test dependencies.

```sh
python src/main.py --tag python --limit 110 --days 30 --answer-limit 3 --output output
```

| Option | Default | Meaning |
| --- | --- | --- |
| --tag | All tags | Stack Overflow tag |
| --limit | 100 | Maximum distinct questions, subject to available results and API limits |
| --days | 30 | Creation date window in days |
| --answer-limit | 50 | Inspect the first N questions for answers. Zero skips answer collection |
| --output | output | Destination directory |
| --generate-drafts | Off | Request drafts for up to five recommendations |

The scraper requests up to 100 questions per page, follows has_more and honors backoff. Answer pages are fetched separately for posts reporting answers. A question budget does not cap the total number of requests. A timeout, invalid response or exhausted quota during pagination can interrupt a run. Use separate output folders for comparisons to avoid mixing files from different runs.

## Files

- questions.json contains question bodies, author names and source links. Keep raw data local.
- signals.json contains the evidence and feature values.
- recommendations.json contains the ranked queue. Look up evidence_urls as post IDs.
- recommendations_report.txt summarizes up to ten suggestions.

## Optional drafting

Install the OpenAI Python package with `python -m pip install "openai>=1.0"`. Set OPENAI_API_KEY in the environment without committing it. The following command sends selected question and answer excerpts to OpenAI and may incur charges.

```sh
python src/main.py --tag python --limit 30 --answer-limit 5 --generate-drafts
```

The default model is gpt-4 and requires account access. With no key, the pipeline skips drafting. Check console errors and review each Markdown file under drafts for accuracy, attribution and source licensing before reuse. Model output is unverified. The automated integration test substitutes a local model response.
