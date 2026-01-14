"""WeWorkRemotely job board scraper."""

from datetime import datetime, date
from typing import Optional
from bs4 import BeautifulSoup

from .base import BaseScraper
from ..models import Job


class WeWorkRemotelyScraper(BaseScraper):
    """Scraper for WeWorkRemotely using RSS feeds."""

    RSS_FEEDS = [
        "https://weworkremotely.com/categories/remote-programming-jobs.rss",
        "https://weworkremotely.com/categories/remote-devops-sysadmin-jobs.rss",
        "https://weworkremotely.com/categories/remote-data-jobs.rss",
        "https://weworkremotely.com/categories/remote-full-stack-programming-jobs.rss",
    ]

    async def scrape(self, keywords: list[str]) -> list[Job]:
        """
        Scrape jobs from WeWorkRemotely.

        Args:
            keywords: List of keywords to filter jobs

        Returns:
            List of Job objects
        """
        print(f"[WeWorkRemotely] Fetching jobs from RSS feeds...")

        all_jobs = []
        for feed_url in self.RSS_FEEDS:
            response = await self.fetch_with_retry(feed_url)
            if not response:
                continue

            try:
                jobs = self._parse_rss(response.text, keywords)
                all_jobs.extend(jobs)
            except Exception as e:
                print(f"[WeWorkRemotely] Error parsing feed {feed_url}: {e}")
                continue

        # Remove duplicates by job_id
        unique_jobs = {job.job_id: job for job in all_jobs}.values()
        jobs_list = list(unique_jobs)

        print(f"[WeWorkRemotely] Found {len(jobs_list)} matching jobs")
        return jobs_list

    def _parse_rss(self, rss_content: str, keywords: list[str]) -> list[Job]:
        """
        Parse jobs from RSS XML content.

        Args:
            rss_content: Raw RSS XML string
            keywords: Keywords to match

        Returns:
            List of Job objects
        """
        soup = BeautifulSoup(rss_content, "xml")
        items = soup.find_all("item")
        jobs = []

        for item in items:
            try:
                job = self._parse_item(item, keywords)
                if job:
                    jobs.append(job)
            except Exception as e:
                print(f"[WeWorkRemotely] Error parsing item: {e}")
                continue

        return jobs

    def _parse_item(self, item, keywords: list[str]) -> Optional[Job]:
        """
        Parse a single RSS item.

        Args:
            item: BeautifulSoup item element
            keywords: Keywords to match

        Returns:
            Job object or None if doesn't match filters
        """
        # Extract basic fields
        title_elem = item.find("title")
        description_elem = item.find("description")
        link_elem = item.find("link")
        pub_date_elem = item.find("pubDate")

        if not title_elem or not description_elem:
            return None

        title = title_elem.get_text(strip=True)
        description_html = description_elem.get_text(strip=True)

        # Filter by keywords if provided
        if keywords:
            text_to_search = f"{title} {description_html}".lower()
            if not any(keyword.lower() in text_to_search for keyword in keywords):
                return None

        # Parse HTML description
        desc_soup = BeautifulSoup(description_html, "html.parser")
        text_description = desc_soup.get_text(separator=" ", strip=True)

        # Extract company name from title (usually formatted as "Company: Job Title")
        company = "Unknown"
        if ":" in title:
            parts = title.split(":", 1)
            company = parts[0].strip()
            title = parts[1].strip() if len(parts) > 1 else title

        # Extract job URL
        job_url = link_elem.get_text(strip=True) if link_elem else ""

        # Extract date posted
        date_posted = None
        if pub_date_elem:
            try:
                from email.utils import parsedate_to_datetime
                date_posted = parsedate_to_datetime(pub_date_elem.get_text(strip=True)).date()
            except (ValueError, TypeError):
                pass

        # Extract location (WeWorkRemotely is primarily "Anywhere")
        location = "Worldwide"

        # Extract skills
        skills = self.extract_skills(text_description, keywords)

        # Determine job type (default to full-time)
        job_type = "full-time"
        if any(term in text_description.lower() for term in ["contract", "freelance"]):
            job_type = "contract"
        elif "part-time" in text_description.lower():
            job_type = "part-time"

        # Generate job ID
        job_id = Job.generate_job_id(company, title, date_posted)

        return Job(
            job_id=job_id,
            title=title,
            company_name=company,
            company_url=None,
            job_url=job_url,
            location_requirements=location,
            salary_min=None,
            salary_max=None,
            salary_currency=None,
            skills_mentioned=skills,
            job_type=self.normalize_job_type(job_type),
            date_posted=date_posted,
            date_scraped=datetime.now(),
            source="WeWorkRemotely",
            raw_description=text_description
        )
