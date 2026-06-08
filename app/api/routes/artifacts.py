from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from app.core.artifact_store import artifact_store
import os

router = APIRouter()

@router.get("/artifacts/{artifact_id}")
async def get_artifact(artifact_id: str):
    meta = await artifact_store.get_artifact(artifact_id)
    if not meta:
        raise HTTPException(status_code=404, detail="Artifact not found")
    return {
        "artifact_id": meta.artifact_id,
        "job_id": meta.job_id,
        "file_type": meta.file_type,
        "file_size": meta.file_size,
        "duration_seconds": meta.duration_seconds,
        "created_at": meta.created_at,
        "download_url": f"/api/v1/artifacts/{meta.artifact_id}/download",
        "stream_url": f"/api/v1/artifacts/{meta.artifact_id}/stream",
    }

@router.get("/artifacts/{artifact_id}/download")
async def download_artifact(artifact_id: str):
    path = await artifact_store.get_video_path(artifact_id)
    if not path or not os.path.exists(path):
        raise HTTPException(status_code=404, detail="Artifact file not found")
    return FileResponse(path, media_type="video/mp4", filename=os.path.basename(path))

@router.get("/artifacts/{artifact_id}/stream")
async def stream_artifact(artifact_id: str):
    # For prototype, stream == download
    return await download_artifact(artifact_id)
