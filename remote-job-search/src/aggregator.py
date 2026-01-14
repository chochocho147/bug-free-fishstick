"""Job aggregator that orchestrates all scrapers."""

import asyncio
from datetime import datetime
from typing import Optional

from .database import Database
from .scrapers import RemoteOKScraper, WeWorkRemotelyScraper, RemotiveScraper


class JobAggregator:
    """Orchestrates job scraping from multiple sources."""

    def __init__(self, config: dict, db_path: str = "data/jobs.db"):
        """
        Initialize the aggregator.

        Args:
            config: Configuration dictionary
            db_path: Path to SQLite database
        """
        self.config = config
        self.db_path = db_path
        self.scrapers = self._initialize_scrapers()

    def _initialize_scrapers(self) -> dict:
        """Initialize all available scrapers."""
        rate_limit = self.config.get("scrapers", {}).get("rate_limit_seconds", 2)

        all_scrapers = {
            "remoteok": RemoteOKScraper(rate_limit_seconds=rate_limit),
            "weworkremotely": WeWorkRemotelyScraper(rate_limit_seconds=rate_limit),
            "remotive": RemotiveScraper(rate_limit_seconds=rate_limit),
        }

        # Filter by enabled scrapers
        enabled = self.config.get("scrapers", {}).get("enabled", list(all_scrapers.keys()))
        return {name: scraper for name, scraper in all_scrapers.items() if name in enabled}

    async def aggregate(
        self,
        source: Optional[str] = None,
        keywords: Optional[list[str]] = None
    ) -> dict:
        """
        Run aggregation from all or specific scrapers.

        Args:
            source: Specific scraper to run (None = all)
            keywords: Keywords to search for (None = use config)

        Returns:
            Dictionary with aggregation statistics
        """
        # Get keywords from config if not provided
        if keywords is None:
            keywords = self.config.get("search", {}).get("keywords", [])

        # Determine which scrapers to run
        if source:
            if source not in self.scrapers:
                raise ValueError(f"Unknown scraper: {source}. Available: {list(self.scrapers.keys())}")
            scrapers_to_run = {source: self.scrapers[source]}
        else:
            scrapers_to_run = self.scrapers

        # Track start time for counting new jobs
        start_time = datetime.now()

        # Run scrapers concurrently
        print(f"\nStarting aggregation with {len(scrapers_to_run)} scrapers...")
        print(f"Keywords: {', '.join(keywords)}\n")

        tasks = []
        for name, scraper in scrapers_to_run.items():
            tasks.append(self._run_scraper(name, scraper, keywords))

        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Collect statistics
        stats = {
            "total_jobs": 0,
            "total_new": 0,
            "by_source": {},
            "start_time": start_time,
        }

        with Database(self.db_path) as db:
            for i, (name, _) in enumerate(scrapers_to_run.items()):
                result = results[i]

                if isinstance(result, Exception):
                    print(f"[{name}] Failed with error: {result}")
                    stats["by_source"][name] = {"jobs": 0, "new": 0, "error": str(result)}
                    continue

                jobs, new_count = result
                total_count = db.get_job_count(source=name)

                stats["by_source"][name] = {
                    "jobs": len(jobs),
                    "new": new_count,
                    "total_in_db": total_count
                }
                stats["total_jobs"] += len(jobs)
                stats["total_new"] += new_count

        return stats

    async def _run_scraper(self, name: str, scraper, keywords: list[str]) -> tuple[list, int]:
        """
        Run a single scraper and save results to database.

        Args:
            name: Scraper name
            scraper: Scraper instance
            keywords: Keywords to search

        Returns:
            Tuple of (jobs list, new jobs count)
        """
        try:
            # Scrape jobs
            jobs = await scraper.scrape(keywords)

            # Save to database
            new_count = 0
            with Database(self.db_path) as db:
                for job in jobs:
                    is_new, _ = db.upsert_job(job)
                    if is_new:
                        new_count += 1

            return jobs, new_count

        except Exception as e:
            print(f"[{name}] Error during scraping: {e}")
            raise

    def print_summary(self, stats: dict):
        """
        Print aggregation summary.

        Args:
            stats: Statistics dictionary from aggregate()
        """
        print("\n" + "="*60)
        print("Aggregation Complete")
        print("="*60)

        for source, source_stats in stats["by_source"].items():
            if "error" in source_stats:
                print(f"- {source}: ERROR - {source_stats['error']}")
            else:
                print(
                    f"- {source}: {source_stats['jobs']} jobs "
                    f"({source_stats['new']} new, {source_stats['total_in_db']} total in DB)"
                )

        print("-"*60)
        print(f"Total: {stats['total_jobs']} jobs, {stats['total_new']} new since last run")
        print("="*60 + "\n")
