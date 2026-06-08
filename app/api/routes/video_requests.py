from fastapi import APIRouter, HTTPException, status
from app.api.models.requests import VideoRequest, ScriptPreviewRequest, VideoRequestResponse, ScriptPreviewResponse
from app.core.job_store import job_store
from app.core.job_manager import start_job_background
from app.generation.script_generator import generate_script
from datetime import datetime, timedelta

router = APIRouter()

@router.post("/video-requests", response_model=VideoRequestResponse, status_code=status.HTTP_201_CREATED)
async def create_video_request(req: VideoRequest):
    job = await job_store.create_job(req.query)
    est = datetime.utcnow() + timedelta(seconds=60)
    # start background execution
    await start_job_background(job.job_id)
    return VideoRequestResponse(
        job_id=job.job_id,
        query=job.query,
        status=job.status,
        created_at=job.created_at,
        estimated_completion_time=est
    )

@router.post("/video-requests/preview-script", response_model=ScriptPreviewResponse)
async def preview_script(req: ScriptPreviewRequest):
    script, estimated = await generate_script(req.query, req.tone)
    return ScriptPreviewResponse(script=script, estimated_duration_seconds=estimated)
