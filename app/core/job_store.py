import asyncio
import uuid
from typing import Dict, Optional, List
from datetime import datetime
from app.api.models.requests import JobDetail, JobSummary
from app.api.models.requests import SupportedQueries

class Job:
    def __init__(self, query: str):
        self.job_id = str(uuid.uuid4())
        self.query = query
        self.status = "queued"
        self.created_at = datetime.utcnow()
        self.started_at = None
        self.completed_at = None
        self.progress = 0
        self.current_step = None
        self.error_message = None
        self.artifact_id = None
        self.retry_count = 0
        self.cancelled = False

class JobStore:
    def __init__(self):
        self._jobs: Dict[str, Job] = {}
        self._lock = asyncio.Lock()

    async def create_job(self, query: str) -> Job:
        job = Job(query)
        async with self._lock:
            self._jobs[job.job_id] = job
        return job

    async def get_job(self, job_id: str) -> Optional[Job]:
        async with self._lock:
            return self._jobs.get(job_id)

    async def list_jobs(self) -> List[Job]:
        async with self._lock:
            return list(self._jobs.values())

    async def update_job(self, job_id: str, **kwargs):
        async with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                return None
            for k, v in kwargs.items():
                setattr(job, k, v)
            return job

    async def cancel_job(self, job_id: str):
        async with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                return None
            job.cancelled = True
            job.status = "cancelled"
            return job

# singleton
job_store = JobStore()
