#!/usr/bin/env python3
"""Command-line interface for remote job search tool."""

import asyncio
import csv
import sys
from pathlib import Path

import click
import yaml

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.aggregator import JobAggregator
from src.database import Database


def load_config(config_path: str = "config.yaml") -> dict:
    """Load configuration from YAML file."""
    config_file = Path(config_path)
    if not config_file.exists():
        click.echo(f"Config file not found: {config_path}")
        click.echo("Using default configuration...")
        return {
            "search": {
                "keywords": ["python", "data", "analytics"],
                "exclude_keywords": [],
                "location": "worldwide",
                "job_types": ["full-time", "contract"]
            },
            "scrapers": {
                "enabled": ["remoteok", "weworkremotely", "remotive"],
                "rate_limit_seconds": 2
            }
        }

    with open(config_file) as f:
        return yaml.safe_load(f)


@click.group()
def cli():
    """Remote job search aggregator tool."""
    pass


@cli.command()
@click.option("--source", type=str, help="Specific scraper to run (remoteok, weworkremotely, remotive)")
@click.option("--keywords", type=str, help="Comma-separated keywords (overrides config)")
@click.option("--config", type=str, default="config.yaml", help="Path to config file")
def aggregate(source, keywords, config):
    """Run job aggregation from configured sources."""
    # Load config
    cfg = load_config(config)

    # Override keywords if provided
    if keywords:
        keyword_list = [k.strip() for k in keywords.split(",")]
    else:
        keyword_list = None

    # Run aggregation
    aggregator = JobAggregator(cfg)

    async def run():
        stats = await aggregator.aggregate(source=source, keywords=keyword_list)
        aggregator.print_summary(stats)

    asyncio.run(run())


@cli.command()
@click.option("--limit", type=int, default=20, help="Number of jobs to display")
@click.option("--source", type=str, help="Filter by source")
@click.option("--format", type=click.Choice(["table", "json", "simple"]), default="table", help="Output format")
def list(limit, source, format):
    """List jobs from database."""
    with Database() as db:
        jobs = db.get_all_jobs(limit=limit, source=source)

    if not jobs:
        click.echo("No jobs found in database.")
        return

    if format == "json":
        import json
        click.echo(json.dumps(jobs, indent=2, default=str))
    elif format == "simple":
        for job in jobs:
            click.echo(f"{job['title']} at {job['company_name']} ({job['source']})")
            click.echo(f"  {job['job_url']}")
            click.echo()
    else:  # table format
        click.echo("\n" + "="*100)
        click.echo(f"{'Title':<40} {'Company':<25} {'Source':<15} {'Location':<20}")
        click.echo("="*100)
        for job in jobs:
            title = job['title'][:38] + ".." if len(job['title']) > 40 else job['title']
            company = job['company_name'][:23] + ".." if len(job['company_name']) > 25 else job['company_name']
            location = job['location_requirements'][:18] + ".." if len(job['location_requirements']) > 20 else job['location_requirements']
            click.echo(f"{title:<40} {company:<25} {job['source']:<15} {location:<20}")
        click.echo("="*100)
        click.echo(f"\nShowing {len(jobs)} jobs\n")


@cli.command()
@click.option("--format", type=click.Choice(["csv", "json"]), default="csv", help="Export format")
@click.option("--output", type=str, required=True, help="Output file path")
@click.option("--source", type=str, help="Filter by source")
def export(format, output, source):
    """Export jobs to file."""
    with Database() as db:
        jobs = db.get_all_jobs(source=source)

    if not jobs:
        click.echo("No jobs found to export.")
        return

    output_path = Path(output)

    if format == "csv":
        with open(output_path, "w", newline="", encoding="utf-8") as f:
            if jobs:
                writer = csv.DictWriter(f, fieldnames=jobs[0].keys())
                writer.writeheader()
                writer.writerows(jobs)
        click.echo(f"Exported {len(jobs)} jobs to {output_path}")
    else:  # json
        import json
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(jobs, f, indent=2, default=str)
        click.echo(f"Exported {len(jobs)} jobs to {output_path}")


@cli.command()
def stats():
    """Show database statistics."""
    with Database() as db:
        total = db.get_job_count()
        remoteok_count = db.get_job_count(source="RemoteOK")
        wwr_count = db.get_job_count(source="WeWorkRemotely")
        remotive_count = db.get_job_count(source="Remotive")

    click.echo("\n" + "="*50)
    click.echo("Database Statistics")
    click.echo("="*50)
    click.echo(f"Total jobs: {total}")
    click.echo(f"RemoteOK: {remoteok_count}")
    click.echo(f"WeWorkRemotely: {wwr_count}")
    click.echo(f"Remotive: {remotive_count}")
    click.echo("="*50 + "\n")


if __name__ == "__main__":
    cli()
