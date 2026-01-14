"""Base scraper class for job boards."""

import asyncio
import re
from abc import ABC, abstractmethod
from typing import Optional
from datetime import datetime
import httpx

from ..models import Job


class BaseScraper(ABC):
    """Abstract base class for job board scrapers."""

    def __init__(self, rate_limit_seconds: float = 2.0):
        """Initialize scraper with rate limiting."""
        self.rate_limit_seconds = rate_limit_seconds
        self.source_name = self.__class__.__name__.replace("Scraper", "")

    @abstractmethod
    async def scrape(self, keywords: list[str]) -> list[Job]:
        """
        Scrape jobs from the job board.

        Args:
            keywords: List of keywords to search for

        Returns:
            List of Job objects
        """
        pass

    async def fetch_with_retry(
        self,
        url: str,
        max_retries: int = 3,
        timeout: float = 30.0
    ) -> Optional[httpx.Response]:
        """
        Fetch URL with retry logic and exponential backoff.

        Args:
            url: URL to fetch
            max_retries: Maximum number of retry attempts
            timeout: Request timeout in seconds

        Returns:
            Response object or None if all retries failed
        """
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
            "Accept": "application/json, text/html, */*",
            "Accept-Language": "en-US,en;q=0.9",
        }

        async with httpx.AsyncClient(timeout=timeout, headers=headers, follow_redirects=True) as client:
            for attempt in range(max_retries):
                try:
                    response = await client.get(url)
                    response.raise_for_status()
                    await asyncio.sleep(self.rate_limit_seconds)
                    return response
                except (httpx.HTTPError, httpx.TimeoutException) as e:
                    if attempt == max_retries - 1:
                        print(f"[{self.source_name}] Failed to fetch {url} after {max_retries} attempts: {e}")
                        return None
                    wait_time = 2 ** attempt
                    print(f"[{self.source_name}] Retry {attempt + 1}/{max_retries} after {wait_time}s...")
                    await asyncio.sleep(wait_time)
        return None

    def extract_skills(self, text: str, skill_keywords: list[str]) -> list[str]:
        """
        Extract skills from job description using keyword matching.

        Args:
            text: Job description text
            skill_keywords: List of skill keywords to look for

        Returns:
            List of matched skills
        """
        text_lower = text.lower()
        found_skills = []

        for skill in skill_keywords:
            # Use word boundaries to match whole words
            pattern = r'\b' + re.escape(skill.lower()) + r'\b'
            if re.search(pattern, text_lower):
                found_skills.append(skill)

        return found_skills

    def normalize_location(self, location: str) -> str:
        """
        Normalize location string to standard format.

        Args:
            location: Raw location string

        Returns:
            Normalized location string
        """
        location = location.strip().lower()

        # Map common variations to standard values
        if any(term in location for term in ["worldwide", "anywhere", "global", "remote"]):
            return "Worldwide"
        elif any(term in location for term in ["us", "usa", "united states", "americas"]):
            if any(term in location for term in ["eu", "europe"]):
                return "US/EU"
            return "US"
        elif any(term in location for term in ["eu", "europe", "european"]):
            return "EU"
        elif any(term in location for term in ["apac", "asia", "pacific"]):
            return "APAC"
        elif any(term in location for term in ["latam", "latin america", "south america"]):
            return "LATAM"

        # Return original if no match
        return location.title()

    def normalize_job_type(self, job_type: str) -> str:
        """
        Normalize job type string.

        Args:
            job_type: Raw job type string

        Returns:
            Normalized job type string
        """
        job_type = job_type.lower().strip()

        if "full" in job_type and "time" in job_type:
            return "full-time"
        elif "part" in job_type and "time" in job_type:
            return "part-time"
        elif "contract" in job_type or "freelance" in job_type:
            return "contract"
        elif "intern" in job_type:
            return "internship"

        return job_type
