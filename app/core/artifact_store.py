import asyncio
import os
import uuid
from datetime import datetime
from typing import Optional, Dict

class ArtifactMetadata:
    def __init__(self, job_id: str, file_path: str, file_type: str = "video/mp4", duration_seconds: int = 0):
        self.artifact_id = str(uuid.uuid4())
        self.job_id = job_id
        self.file_path = file_path
        self.file_type = file_type
        self.file_size = os.path.getsize(file_path) if os.path.exists(file_path) else 0
        self.duration_seconds = duration_seconds
        self.created_at = datetime.utcnow()

class ArtifactStore:
    def __init__(self):
        self._artifacts: Dict[str, ArtifactMetadata] = {}
        self._lock = asyncio.Lock()

    async def store_video(self, job_id: str, video_path: str, duration_seconds: int = 0) -> ArtifactMetadata:
        meta = ArtifactMetadata(job_id=job_id, file_path=video_path, duration_seconds=duration_seconds)
        async with self._lock:
            self._artifacts[meta.artifact_id] = meta
        return meta

    async def get_artifact(self, artifact_id: str) -> Optional[ArtifactMetadata]:
        async with self._lock:
            return self._artifacts.get(artifact_id)

    async def get_video_path(self, artifact_id: str) -> Optional[str]:
        async with self._lock:
            meta = self._artifacts.get(artifact_id)
            return meta.file_path if meta else None

    async def delete_artifact(self, artifact_id: str):
        async with self._lock:
            return self._artifacts.pop(artifact_id, None)

    async def cleanup_old_artifacts(self, retention_days: int):
        # noop for now
        return

artifact_store = ArtifactStore()
