from fastapi import FastAPI
from app.config import settings
from app.api.routes import video_requests, jobs, artifacts

app = FastAPI(title=settings.APP_NAME)

app.include_router(video_requests.router, prefix=f"{settings.API_PREFIX}")
app.include_router(jobs.router, prefix=f"{settings.API_PREFIX}")
app.include_router(artifacts.router, prefix=f"{settings.API_PREFIX}")

@app.get("/healthz")
async def healthz():
    return {"status": "ok"}
