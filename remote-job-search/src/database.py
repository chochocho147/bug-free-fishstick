"""SQLite database setup and operations."""

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional
from .models import Job


class Database:
    """Database manager for job storage."""

    def __init__(self, db_path: str = "data/jobs.db"):
        """Initialize database connection."""
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row
        self._create_tables()

    def _create_tables(self):
        """Create database tables if they don't exist."""
        cursor = self.conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                job_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                company_name TEXT NOT NULL,
                company_url TEXT,
                job_url TEXT NOT NULL,
                location_requirements TEXT NOT NULL,
                salary_min INTEGER,
                salary_max INTEGER,
                salary_currency TEXT,
                skills_mentioned TEXT,
                job_type TEXT NOT NULL,
                date_posted TEXT,
                date_scraped TEXT NOT NULL,
                source TEXT NOT NULL,
                raw_description TEXT NOT NULL,
                first_seen TEXT NOT NULL,
                last_seen TEXT NOT NULL
            )
        """)
        self.conn.commit()

    def upsert_job(self, job: Job) -> tuple[bool, str]:
        """
        Insert or update a job in the database.

        Returns:
            tuple: (is_new, status_message)
        """
        cursor = self.conn.cursor()
        now = datetime.now().isoformat()

        # Check if job exists
        cursor.execute("SELECT job_id, first_seen FROM jobs WHERE job_id = ?", (job.job_id,))
        existing = cursor.fetchone()

        if existing:
            # Update last_seen for existing job
            cursor.execute("""
                UPDATE jobs
                SET last_seen = ?,
                    date_scraped = ?,
                    raw_description = ?,
                    job_url = ?,
                    skills_mentioned = ?
                WHERE job_id = ?
            """, (
                now,
                job.date_scraped.isoformat(),
                job.raw_description,
                job.job_url,
                ",".join(job.skills_mentioned),
                job.job_id
            ))
            self.conn.commit()
            return False, f"Updated existing job: {job.title} at {job.company_name}"
        else:
            # Insert new job
            cursor.execute("""
                INSERT INTO jobs (
                    job_id, title, company_name, company_url, job_url,
                    location_requirements, salary_min, salary_max, salary_currency,
                    skills_mentioned, job_type, date_posted, date_scraped,
                    source, raw_description, first_seen, last_seen
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                job.job_id,
                job.title,
                job.company_name,
                job.company_url,
                job.job_url,
                job.location_requirements,
                job.salary_min,
                job.salary_max,
                job.salary_currency,
                ",".join(job.skills_mentioned),
                job.job_type,
                job.date_posted.isoformat() if job.date_posted else None,
                job.date_scraped.isoformat(),
                job.source,
                job.raw_description,
                now,
                now
            ))
            self.conn.commit()
            return True, f"Inserted new job: {job.title} at {job.company_name}"

    def get_all_jobs(self, limit: Optional[int] = None, source: Optional[str] = None) -> list[dict]:
        """Get all jobs from database."""
        cursor = self.conn.cursor()

        query = "SELECT * FROM jobs"
        params = []

        if source:
            query += " WHERE source = ?"
            params.append(source)

        query += " ORDER BY date_scraped DESC"

        if limit:
            query += " LIMIT ?"
            params.append(limit)

        cursor.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]

    def get_job_count(self, source: Optional[str] = None) -> int:
        """Get count of jobs in database."""
        cursor = self.conn.cursor()

        if source:
            cursor.execute("SELECT COUNT(*) FROM jobs WHERE source = ?", (source,))
        else:
            cursor.execute("SELECT COUNT(*) FROM jobs")

        return cursor.fetchone()[0]

    def get_new_jobs_since(self, since: datetime, source: Optional[str] = None) -> int:
        """Get count of jobs added since a specific datetime."""
        cursor = self.conn.cursor()

        if source:
            cursor.execute(
                "SELECT COUNT(*) FROM jobs WHERE first_seen >= ? AND source = ?",
                (since.isoformat(), source)
            )
        else:
            cursor.execute(
                "SELECT COUNT(*) FROM jobs WHERE first_seen >= ?",
                (since.isoformat(),)
            )

        return cursor.fetchone()[0]

    def close(self):
        """Close database connection."""
        self.conn.close()

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
