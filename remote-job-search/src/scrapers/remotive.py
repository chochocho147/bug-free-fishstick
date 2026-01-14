"""Remotive job board scraper."""

from datetime import datetime, date
from typing import Optional

from .base import BaseScraper
from ..models import Job


class RemotiveScraper(BaseScraper):
    """Scraper for Remotive job board using their API."""

    API_URL = "https://remotive.com/api/remote-jobs"

    async def scrape(self, keywords: list[str]) -> list[Job]:
        """
        Scrape jobs from Remotive.

        Args:
            keywords: List of keywords to filter jobs

        Returns:
            List of Job objects
        """
        print(f"[Remotive] Fetching jobs from {self.API_URL}...")

        response = await self.fetch_with_retry(self.API_URL)
        if not response:
            return []

        try:
            data = response.json()
            jobs_data = data.get("jobs", [])
        except Exception as e:
            print(f"[Remotive] Failed to parse JSON: {e}")
            return []

        jobs = []
        for job_data in jobs_data:
            try:
                job = self._parse_job(job_data, keywords)
                if job:
                    jobs.append(job)
            except Exception as e:
                print(f"[Remotive] Error parsing job: {e}")
                continue

        print(f"[Remotive] Found {len(jobs)} matching jobs")
        return jobs

    def _parse_job(self, data: dict, keywords: list[str]) -> Optional[Job]:
        """
        Parse a single job from Remotive API response.

        Args:
            data: Job data dictionary from API
            keywords: Keywords to match and extract skills

        Returns:
            Job object or None if doesn't match filters
        """
        # Extract basic fields
        title = data.get("title", "")
        company = data.get("company_name", "")
        description = data.get("description", "")

        # Filter by keywords if provided
        if keywords:
            text_to_search = f"{title} {company} {description}".lower()
            if not any(keyword.lower() in text_to_search for keyword in keywords):
                return None

        # Extract location
        location = data.get("candidate_required_location", "Worldwide")
        if not location or location.lower() in ["anywhere", "worldwide"]:
            location = "Worldwide"

        # Extract salary (Remotive usually provides salary ranges in text)
        salary_min = data.get("salary_min")
        salary_max = data.get("salary_max")
        salary = data.get("salary", "")

        # Try to parse salary from text if not in structured format
        if not salary_min and salary:
            # Basic salary extraction (can be improved)
            import re
            salary_numbers = re.findall(r'\$?([\d,]+)k?', salary.lower())
            if len(salary_numbers) >= 2:
                try:
                    salary_min = int(salary_numbers[0].replace(',', ''))
                    salary_max = int(salary_numbers[1].replace(',', ''))
                    if 'k' in salary.lower():
                        salary_min *= 1000
                        salary_max *= 1000
                except ValueError:
                    pass

        # Extract job type
        job_type = data.get("job_type", "full-time").lower()

        # Extract date posted
        date_posted = None
        publication_date = data.get("publication_date", "")
        if publication_date:
            try:
                date_posted = datetime.fromisoformat(publication_date.replace('Z', '+00:00')).date()
            except (ValueError, TypeError):
                pass

        # Build job URL
        job_url = data.get("url", "")

        # Extract company URL
        company_url = data.get("company_logo_url") or None  # Not ideal but sometimes available

        # Extract tags/skills
        tags = data.get("tags", [])
        category = data.get("category", "")
        all_text = f"{description} {category} {' '.join(tags)}"
        skills = self.extract_skills(all_text, keywords + tags)

        # Generate job ID
        job_id = Job.generate_job_id(company, title, date_posted)

        return Job(
            job_id=job_id,
            title=title,
            company_name=company,
            company_url=company_url,
            job_url=job_url,
            location_requirements=self.normalize_location(location),
            salary_min=salary_min,
            salary_max=salary_max,
            salary_currency="USD" if salary_min or salary_max else None,
            skills_mentioned=skills,
            job_type=self.normalize_job_type(job_type),
            date_posted=date_posted,
            date_scraped=datetime.now(),
            source="Remotive",
            raw_description=description
        )
