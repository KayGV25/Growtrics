import asyncio
from typing import Optional
from app.core.job_store import job_store
from app.core.artifact_store import artifact_store
from app.generation.base import VideoGenerationProvider, VideoGenerationResult
from app.generation.mock_provider import MockVideoGenerationProvider
from app.api.models.requests import SupportedQueries
import traceback
from app.config import settings

# provider selection (only mock for now)
_provider: VideoGenerationProvider = MockVideoGenerationProvider()


async def _progress_callback(job_id: str, progress: int, step: str):
    await job_store.update_job(job_id, progress=progress, current_step=step)


async def execute_job(job_id: str):
    job = await job_store.get_job(job_id)
    if not job:
        return

    # mark started
    await job_store.update_job(job_id, status="generating_content", started_at=__import__('datetime').datetime.utcnow())

    # prepare content_data (script)
    try:
        from app.generation.script_generator import generate_script
        script, est = await generate_script(job.query)
        content_data = {"script": script}
    except Exception as e:
        await job_store.update_job(job_id, status="failed", error_message=f"script_generation_error: {e}")
        return

    max_retries = 3
    backoff_base = 1

    while True:
        # check cancellation
        j = await job_store.get_job(job_id)
        if j is None or getattr(j, 'cancelled', False):
            await job_store.update_job(job_id, status="cancelled")
            return

        try:
            # run provider with a total timeout
            timeout = settings.MAX_GENERATION_TIME_SECONDS

            async def cb(p, s):
                return await _progress_callback(job_id, p, s)

            result_task = _provider.generate_video(job.query, content_data, progress_callback=cb)
            result: VideoGenerationResult = await asyncio.wait_for(result_task, timeout=timeout)

            if not result.success:
                raise Exception(result.error_message or "generation_failed")

            # store artifact
            meta = await artifact_store.store_video(job_id, result.file_path, duration_seconds=result.duration_seconds)
            await job_store.update_job(job_id, status="completed", completed_at=__import__('datetime').datetime.utcnow(), progress=100, artifact_id=meta.artifact_id)
            return

        except asyncio.CancelledError:
            await job_store.update_job(job_id, status="cancelled", error_message="cancelled")
            return
        except Exception as e:
            # transient or permanent error handling
            j = await job_store.get_job(job_id)
            retry_count = getattr(j, 'retry_count', 0) if j else 0
            retry_count += 1
            await job_store.update_job(job_id, retry_count=retry_count, status="failed", error_message=str(e))
            if retry_count >= max_retries:
                # give up
                await job_store.update_job(job_id, status="failed", error_message=str(e))
                return
            # backoff then retry
            await asyncio.sleep(backoff_base * (2 ** (retry_count - 1)))


async def start_job_background(job_id: str):
    # schedule execute_job
    asyncio.create_task(execute_job(job_id))
