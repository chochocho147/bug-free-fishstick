# Remote Job Search Tool

A Python-based job aggregator that scrapes remote job postings from multiple job boards.

## Features

- Scrapes jobs from RemoteOK, WeWorkRemotely, and Remotive
- Filters jobs by keywords
- Stores jobs in SQLite database with deduplication
- Command-line interface for easy interaction
- Export jobs to CSV or JSON

## Installation

1. Install Python 3.11 or higher

2. Install dependencies:
```bash
pip install -r requirements.txt
```

**Note:** Some job boards (RemoteOK, Remotive) may block automated requests depending on your network environment. The tool implements proper retry logic and user-agent headers, but you may need to configure additional measures (proxy rotation, etc.) for production use.

## Configuration

Edit `config.yaml` to customize your search:

```yaml
search:
  keywords:
    - "data"
    - "analytics"
    - "python"
    - "sql"
  exclude_keywords:
    - "senior staff"
    - "director"
  location: "worldwide"
  job_types:
    - "full-time"
    - "contract"

scrapers:
  enabled:
    - "remoteok"
    - "weworkremotely"
    - "remotive"
  rate_limit_seconds: 2
```

## Usage

### Run All Scrapers

```bash
python cli.py aggregate
```

### Run Specific Scraper

```bash
python cli.py aggregate --source remoteok
```

### Override Keywords

```bash
python cli.py aggregate --keywords "data,analytics,marketing"
```

### List Jobs

Display jobs in table format:
```bash
python cli.py list --limit 20
```

Simple format:
```bash
python cli.py list --format simple --limit 10
```

JSON format:
```bash
python cli.py list --format json --limit 5
```

Filter by source:
```bash
python cli.py list --source remoteok
```

### Export Jobs

Export to CSV:
```bash
python cli.py export --format csv --output jobs.csv
```

Export to JSON:
```bash
python cli.py export --format json --output jobs.json
```

Export from specific source:
```bash
python cli.py export --format csv --output remoteok_jobs.csv --source remoteok
```

### View Statistics

```bash
python cli.py stats
```

## Project Structure

```
remote-job-search/
├── config.yaml          # User settings (keywords, filters)
├── requirements.txt     # Python dependencies
├── cli.py              # Command-line interface
├── README.md           # This file
├── src/
│   ├── __init__.py
│   ├── models.py       # Pydantic models for Job, Company
│   ├── database.py     # SQLite setup and operations
│   ├── aggregator.py   # Orchestrates all scrapers
│   └── scrapers/
│       ├── __init__.py
│       ├── base.py     # Abstract scraper class
│       ├── remoteok.py
│       ├── weworkremotely.py
│       └── remotive.py
└── data/
    └── jobs.db         # SQLite database (created automatically)
```

## Data Model

Each job includes:
- `job_id`: Unique identifier (hash of company + title + date)
- `title`: Job title
- `company_name`: Company name
- `company_url`: Company website
- `job_url`: Job posting URL
- `location_requirements`: Location requirements (e.g., "Worldwide", "US/EU")
- `salary_min/max`: Salary range (if available)
- `salary_currency`: Currency for salary
- `skills_mentioned`: List of extracted skills
- `job_type`: Type of job (full-time, part-time, contract)
- `date_posted`: When the job was posted
- `date_scraped`: When we scraped it
- `source`: Which job board it came from
- `raw_description`: Full job description

## Future Enhancements

Phase 2 will include:
- Advanced skill extraction using NLP
- Email notifications for new jobs
- More job boards (LinkedIn, Indeed)
- Web interface
- Job matching/recommendations

## License

MIT
