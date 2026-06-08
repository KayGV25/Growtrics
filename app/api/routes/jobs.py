from fastapi import APIRouter, HTTPException
from app.core.job_store import job_store
from app.api.models.requests import JobSummary, JobDetail

router = APIRouter()

@router.get("/jobs")
async def list_jobs():
    jobs = await job_store.list_jobs()
    return {"jobs": [
        {
            "job_id": j.job_id,
            "query": j.query,
            "status": j.status,
            "created_at": j.created_at
        } for j in jobs
    ], "total": len(jobs)}

@router.get("/jobs/{job_id}")
async def get_job(job_id: str):
    job = await job_store.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return {
        "job_id": job.job_id,
        "query": job.query,
        "status": job.status,
        "created_at": job.created_at,
        "started_at": job.started_at,
        "completed_at": job.completed_at,
        "progress": job.progress,
        "current_step": job.current_step,
        "error_message": job.error_message,
        "artifact_id": job.artifact_id
    }


@router.post("/jobs/{job_id}/cancel")
async def cancel_job(job_id: str):
    job = await job_store.cancel_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return {"job_id": job.job_id, "status": job.status}
