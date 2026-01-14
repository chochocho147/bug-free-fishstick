"""Pydantic models for job data."""

from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, Field
import hashlib


class Job(BaseModel):
    """Model representing a job posting."""

    job_id: str = Field(description="Generated hash of company+title+date")
    title: str
    company_name: str
    company_url: Optional[str] = None
    job_url: str
    location_requirements: str = Field(
        description="Location requirements like 'Worldwide', 'US/EU', 'APAC', etc."
    )
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    salary_currency: Optional[str] = None
    skills_mentioned: list[str] = Field(default_factory=list)
    job_type: str = Field(description="full-time, part-time, contract, etc.")
    date_posted: Optional[date] = None
    date_scraped: datetime = Field(default_factory=datetime.now)
    source: str = Field(description="Which job board")
    raw_description: str

    @staticmethod
    def generate_job_id(company_name: str, title: str, date_posted: Optional[date] = None) -> str:
        """Generate a unique job ID from company name, title, and date."""
        date_str = date_posted.isoformat() if date_posted else "no-date"
        combined = f"{company_name.lower()}|{title.lower()}|{date_str}"
        return hashlib.sha256(combined.encode()).hexdigest()[:16]

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            date: lambda v: v.isoformat(),
        }


class Company(BaseModel):
    """Model representing a company."""

    name: str
    url: Optional[str] = None
    description: Optional[str] = None
