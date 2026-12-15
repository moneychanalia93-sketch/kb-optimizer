# From forum posts to a review queue

## What counts as evidence?

The scraper orders posts by votes. The processor groups a post under its first three distinct tags within the first three positions, falling back to title keywords when tags are missing. Groups need at least three posts by default. This keeps each suggestion traceable but favors popular questions and may yield duplicates across tags.

| Signal | Trigger | Severity |
| --- | --- | --- |
| Gap | Fewer than 30% of posts have an accepted answer | One minus the acceptance fraction |
| Possible stale answer | At least three posts with multiple answers, positive question scores and accepted answer scores below 40% of question scores | Mean relative vote shortfall, with negative answer votes floored at zero |
| Playbook | A two-word phrase occurs in at least three distinct posts and none is marked answered with more than two answers | Fraction of matching posts marked unanswered |

The gap test uses accepted answers. The report also shows the separate Stack Exchange answered flag, which can be true even without an accepted answer. Vote ratios cannot establish whether an answer is obsolete. The stale check requires downloaded answers, so a small answer budget limits coverage.

## Ranking

For mean post age in days A and matching count N, the score is

```text
0.50 * severity + 0.30 * exp(-A / 30) + 0.20 * min(N / 20, 1)
```

Volume saturates at 20 so very large groups cannot dominate indefinitely. Recency declines smoothly. Each feature enters once. The weights, cap and decay time are heuristics. SignalProcessor accepts decay_days and an optional fixed clock. RecommendationEngine accepts three nonnegative weights summing to one.

Signals retain at most ten evidence IDs. Recommendations carry the first five in the legacy evidence_urls field. These are post IDs, even though the field name suggests URLs. Status updates are in memory. A new run starts fresh and does not measure publication or issue resolution.

## Regression cases

- The original demo used positions within each topic to look up global IDs. The phrase index now stores actual post IDs and counts a repeated phrase once per post.
- Live posts contain datetime objects, while saved fixtures contain ISO strings. The processor accepts both, treats naive dates as UTC and clips future ages to zero.
- The pipeline stores answers by post. Before drafting, it flattens answers for the selected evidence only.

## Evaluation limits

The benchmark uses a fixed random seed and groups of 4–32 posts. Each group gets one tag, varying ages and acceptance probabilities. It exercises gaps and playbooks. It does not represent long posts, multiple tags, stale-answer review or production traffic. The notebook changes one parameter group at a time and compares Spearman rank correlation with top-ten overlap. A next evaluation would ask editors to label a held-out set and compare precision at ten against a simple volume ordering.
