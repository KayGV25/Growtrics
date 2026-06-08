from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from enum import Enum

class SupportedQueries:
    PH = "How does the pH scale work?"
    COVALENT = "Why do atoms form covalent bonds?"
    IONIC_VS_COVALENT = "What is the difference between ionic and covalent bonding?"

    ALL = [PH, COVALENT, IONIC_VS_COVALENT]

class VideoRequest(BaseModel):
    query: str

class ScriptPreviewRequest(BaseModel):
    query: str
    tone: Optional[str] = "concise"

class VideoRequestResponse(BaseModel):
    job_id: str
    query: str
    status: str
    created_at: datetime
    estimated_completion_time: Optional[datetime]

class JobSummary(BaseModel):
    job_id: str
    query: str
    status: str
    created_at: datetime

class JobDetail(JobSummary):
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    progress: int = 0
    current_step: Optional[str]
    error_message: Optional[str]
    artifact_id: Optional[str]

class ScriptPreviewResponse(BaseModel):
    script: str
    estimated_duration_seconds: int
