# Architecture Notes — Growtrics Video Service (Prototype)

This note summarizes the core runtime boundaries and the job lifecycle for the prototype.

Job lifecycle
- Request received: job record created in the `JobStore` with status `queued`.
- Worker start: `job_manager` sets `started_at` and advances status through stages:
  - `generating_content` (script generation)
  - `generating_visuals` (frame / image generation)
  - `generating_audio` (TTS — not implemented in mock)
  - `compositing` (render / encode)
- Completion: final artifact is stored via the `ArtifactStore`, job status `completed`, and `artifact_id` set.
- Failure/cancel: job moves to `failed` or `cancelled`, including an `error_message` where appropriate.

Persistence / artifact boundary
- `JobStore` (in-memory by default) holds the job state and metadata: timestamps, progress, retry count, and `artifact_id`.
- `ArtifactStore` manages video files and metadata. For the prototype it writes files to `artifacts/` and stores metadata in memory.
- Boundary rule: job state is lightweight and transient; artifacts are binary blobs on disk. The job record references artifacts by id and does not embed binaries.

AI / video-generation boundary
- Content generation (script) is separated from the rendering provider:
  - `script_generator` produces a narration script. It uses curated templates for known queries and a deterministic fallback for arbitrary queries.
  - `VideoGenerationProvider` (abstract) accepts `query` + `content_data` and returns a `VideoGenerationResult` (file path, duration, success/error).
- Provider responsibilities: generate visuals (frames), optionally audio, compose output, and validate the final file.
- The mock provider creates simple text frames and uses `moviepy` when available. A real provider (LLM + TTS + rendering service) can be plugged in by implementing the same interface.

Operational notes
- Progress updates are delivered via progress callbacks during generation and recorded in the job state.
- The job manager implements retries, timeouts, and cooperative cancellation. Providers should support quick exit or be wrapped with timeouts to avoid resource leaks.
- Temporary frame files are created in the artifacts directory with a `tmp_` prefix and are removed after successful rendering.

Next steps to productionize
- Persist jobs and artifacts to durable storage (database + object store).
- Add provider-level cancellation hooks and more robust cleanup on failures.
- Add authentication, rate-limiting, logging/metrics, and retention policies for artifacts.

Questions? I can expand any section into a diagram or a sequence diagram if helpful.
