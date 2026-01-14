"""RemoteOK job board scraper."""

from datetime import datetime, date
from typing import Optional
import httpx

from .base import BaseScraper
from ..models import Job


class RemoteOKScraper(BaseScraper):
    """Scraper for RemoteOK job board using their JSON API."""

    API_URL = "https://remoteok.com/api"

    async def scrape(self, keywords: list[str]) -> list[Job]:
        """
        Scrape jobs from RemoteOK.

        Args:
            keywords: List of keywords to filter jobs

        Returns:
            List of Job objects
        """
        print(f"[RemoteOK] Fetching jobs from {self.API_URL}...")

        response = await self.fetch_with_retry(self.API_URL)
        if not response:
            return []

        try:
            jobs_data = response.json()
        except Exception as e:
            print(f"[RemoteOK] Failed to parse JSON: {e}")
            return []

        # First item in response is metadata, skip it
        if isinstance(jobs_data, list) and len(jobs_data) > 0:
            jobs_data = jobs_data[1:]

        jobs = []
        for job_data in jobs_data:
            try:
                job = self._parse_job(job_data, keywords)
                if job:
                    jobs.append(job)
            except Exception as e:
                print(f"[RemoteOK] Error parsing job: {e}")
                continue

        print(f"[RemoteOK] Found {len(jobs)} matching jobs")
        return jobs

    def _parse_job(self, data: dict, keywords: list[str]) -> Optional[Job]:
        """
        Parse a single job from RemoteOK API response.

        Args:
            data: Job data dictionary from API
            keywords: Keywords to match and extract skills

        Returns:
            Job object or None if doesn't match filters
        """
        # Extract basic fields
        title = data.get("position", "")
        company = data.get("company", "")
        description = data.get("description", "")

        # Filter by keywords if provided
        if keywords:
            text_to_search = f"{title} {company} {description}".lower()
            if not any(keyword.lower() in text_to_search for keyword in keywords):
                return None

        # Extract location
        location = data.get("location", "Worldwide")
        if not location or location.lower() in ["anywhere", "remote"]:
            location = "Worldwide"

        # Extract salary
        salary_min = data.get("salary_min")
        salary_max = data.get("salary_max")
        salary_currency = "USD"  # RemoteOK typically uses USD

        # Extract job type
        job_type = "full-time"  # Default
        if data.get("tags"):
            tags = [tag.lower() for tag in data.get("tags", [])]
            if "contract" in tags or "freelance" in tags:
                job_type = "contract"
            elif "part-time" in tags:
                job_type = "part-time"

        # Extract date posted
        date_posted = None
        if data.get("date"):
            try:
                timestamp = int(data["date"])
                date_posted = datetime.fromtimestamp(timestamp).date()
            except (ValueError, TypeError):
                pass

        # Build job URL
        slug = data.get("slug", "")
        job_url = f"https://remoteok.com/remote-jobs/{slug}" if slug else data.get("url", "")

        # Extract company URL
        company_url = data.get("company_url") or None

        # Extract skills from tags and description
        tags = data.get("tags", [])
        all_text = f"{description} {' '.join(tags)}"
        skills = self.extract_skills(all_text, keywords + tags[:10])  # Include top tags as potential skills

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
            salary_currency=salary_currency if salary_min or salary_max else None,
            skills_mentioned=skills,
            job_type=self.normalize_job_type(job_type),
            date_posted=date_posted,
            date_scraped=datetime.now(),
            source="RemoteOK",
            raw_description=description
        )
