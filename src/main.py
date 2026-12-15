"""
Main entry point for the KB Optimizer pipeline.
Orchestrates scraping, signal processing, recommendations, and draft generation.
"""

import argparse
import json
import os
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from recommender.recommendation_engine import RecommendationEngine
from scraper.forum_scraper import StackOverflowScraper, save_to_json
from signals.signal_processor import SignalProcessor


class KBOptimizer:
    """Main pipeline orchestrator."""

    def __init__(self, output_dir: str = "output"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True, parents=True)

        self.scraper = None
        self.signal_processor = SignalProcessor()
        self.recommendation_engine = RecommendationEngine()
        self.draft_generator = None

    def run_pipeline(
        self,
        forum_type: str = "stackoverflow",
        tag: str | None = None,
        limit: int = 100,
        days_back: int = 30,
        generate_drafts: bool = False,
        api_key: str | None = None,
        answer_limit: int = 50,
    ):
        """
        Run the complete KB optimization pipeline.

        Args:
            forum_type: Type of forum to scrape
            tag: Tag to filter by (optional)
            limit: Max questions to scrape
            days_back: Look back N days
            generate_drafts: Whether to generate LLM drafts
            api_key: OpenAI API key for draft generation
        """
        if answer_limit < 0:
            raise ValueError("answer_limit must be nonnegative")
        print("=" * 80)
        print("KB OPTIMIZER PIPELINE")
        print("=" * 80)
        print(f"Forum: {forum_type}")
        print(f"Tag: {tag or 'all'}")
        print(f"Limit: {limit} questions")
        print(f"Period: Last {days_back} days")
        print()

        # Step 1: Scrape forum data
        print("[1/5] Scraping forum data...")
        if forum_type == "stackoverflow":
            self.scraper = StackOverflowScraper()
        else:
            raise ValueError(f"Unsupported forum type: {forum_type}")

        questions = self.scraper.scrape_questions(
            tag=tag, limit=limit, days_back=days_back
        )
        print(f"  ✓ Scraped {len(questions)} questions")

        # Save raw data
        questions_file = self.output_dir / "questions.json"
        save_to_json(questions, str(questions_file))
        print(f"  ✓ Saved to {questions_file}")

        # Step 2: Collect answers for questions
        print("\n[2/5] Collecting answers...")
        answers = {}
        for i, q in enumerate(
            questions[:answer_limit], 1
        ):  # Limit to avoid rate limits
            if i % 10 == 0:
                print(f"  Progress: {i}/{min(answer_limit, len(questions))}")
            if not q.answer_count:
                continue
            q_answers = self.scraper.scrape_answers(q.post_id)
            if q_answers:
                answers[q.post_id] = [vars(a) for a in q_answers]

        print(f"  ✓ Collected answers for {len(answers)} questions")

        # Convert questions to dict format
        questions_dict = [vars(q) for q in questions]

        # Step 3: Process signals
        print("\n[3/5] Processing signals...")
        signals = self.signal_processor.process(questions_dict, answers)
        print(f"  ✓ Identified {len(signals)} signals")

        for sig in signals[:5]:
            print(
                f"    - [{sig.signal_type}] {sig.topic} (severity: {sig.severity:.2f})"
            )

        # Save signals
        signals_file = self.output_dir / "signals.json"
        signals_dict = [vars(s) for s in signals]
        with open(signals_file, "w") as f:
            json.dump(signals_dict, f, indent=2, default=str)
        print(f"  ✓ Saved to {signals_file}")

        # Step 4: Generate recommendations
        print("\n[4/5] Generating recommendations...")
        recommendations = self.recommendation_engine.generate_recommendations(
            signals_dict
        )
        print(f"  ✓ Generated {len(recommendations)} recommendations")

        # Save recommendations
        recs_file = self.output_dir / "recommendations.json"
        self.recommendation_engine.to_json(str(recs_file))
        print(f"  ✓ Saved to {recs_file}")

        # Generate report
        report = self.recommendation_engine.generate_report()
        report_file = self.output_dir / "recommendations_report.txt"
        with open(report_file, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"  ✓ Report saved to {report_file}")

        # Step 5: Generate drafts (optional)
        if generate_drafts:
            print("\n[5/5] Generating KB article drafts...")
            api_key = api_key or os.getenv("OPENAI_API_KEY")
            if not api_key:
                print("  ⚠ No API key provided, skipping draft generation")
            else:
                from drafts.draft_generator import DraftGenerator

                self.draft_generator = DraftGenerator(api_key=api_key)
                drafts_dir = self.output_dir / "drafts"
                drafts_dir.mkdir(exist_ok=True)

                # Generate drafts for top 5 recommendations
                for rec in recommendations[:5]:
                    print(f"  Drafting: {rec.title}")

                    # Get evidence questions
                    evidence = [
                        q for q in questions_dict if q["post_id"] in rec.evidence_urls
                    ]

                    try:
                        draft = self.draft_generator.generate_draft(
                            vars(rec),
                            evidence,
                            [
                                a
                                for q in evidence
                                for a in answers.get(q["post_id"], [])
                            ],
                        )

                        draft_file = drafts_dir / f"{rec.recommendation_id}.md"
                        self.draft_generator.save_draft(draft, str(draft_file))
                        print(f"    ✓ Saved to {draft_file}")
                    except Exception as e:
                        print(f"    ✗ Error: {e}")
        else:
            print("\n[5/5] Skipping draft generation (use --generate-drafts to enable)")

        print("\n" + "=" * 80)
        print("PIPELINE COMPLETE")
        print("=" * 80)
        print(f"\nResults saved to: {self.output_dir.absolute()}")
        print("\nTop recommendation:")
        if recommendations:
            top = recommendations[0]
            print(f"  [{top.recommendation_id}] {top.title}")
            print(f"  Priority: {top.priority:.2f} | Effort: {top.effort_estimate}")
            print(f"  {top.rationale}")


def main():
    parser = argparse.ArgumentParser(description="KB Optimizer Pipeline")
    parser.add_argument("--forum", default="stackoverflow", help="Forum type to scrape")
    parser.add_argument("--tag", help="Filter by tag")
    parser.add_argument(
        "--limit", type=int, default=100, help="Max questions to scrape"
    )
    parser.add_argument("--days", type=int, default=30, help="Look back N days")
    parser.add_argument(
        "--generate-drafts", action="store_true", help="Generate LLM drafts"
    )
    parser.add_argument("--api-key", help="OpenAI API key for draft generation")
    parser.add_argument("--output", default="output", help="Output directory")

    parser.add_argument(
        "--answer-limit",
        type=int,
        default=50,
        help="Check answers for the first N questions",
    )
    args = parser.parse_args()

    optimizer = KBOptimizer(output_dir=args.output)
    try:
        optimizer.run_pipeline(
            forum_type=args.forum,
            tag=args.tag,
            limit=args.limit,
            days_back=args.days,
            generate_drafts=args.generate_drafts,
            api_key=args.api_key,
            answer_limit=args.answer_limit,
        )
    except (RuntimeError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
