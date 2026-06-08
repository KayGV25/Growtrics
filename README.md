# Growtrics Video Service (Prototype)

Small FastAPI prototype that accepts educational topic requests and produces short mock video artifacts.

Setup

1. Create and activate a virtual environment (Windows):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Install Python dependencies:

```bash
python -m pip install -r requirements.txt
```

Run

Start the server locally:

```bash
uvicorn app.main:app --reload --port 8000
```

API

Default test queries (included as templates):

	- "How does the pH scale work?"
	- "Why do atoms form covalent bonds?"
	- "What is the difference between ionic and covalent bonding?"

Endpoints (examples)

- Create video job

	- POST `/api/v1/video-requests`
	- Body: JSON `{ "query": "<topic text>" }`
	- Success: `201 Created` with body:

	```json
	{
	  "job_id": "<uuid>",
	  "query": "How does the pH scale work?",
	  "status": "queued",
	  "created_at": "2024-01-15T10:30:00Z",
	  "estimated_completion_time": "2024-01-15T10:35:00Z"
	}
	```

	Example curl:

	```bash
	curl -X POST -H "Content-Type: application/json" -d '{"query":"How does the pH scale work?"}' http://localhost:8000/api/v1/video-requests
	```

	Notes: the service accepts arbitrary free-text queries. Curated templates are used for the three default queries; otherwise a generic fallback script is generated.

- Preview script

	- POST `/api/v1/video-requests/preview-script`
	- Body: JSON `{ "query": "<topic>", "tone": "concise" }`
	- Success: `200 OK` with body:

	```json
	{ "script": "<narration text>", "estimated_duration_seconds": 90 }
	```

- List jobs

	- GET `/api/v1/jobs`
	- Success: `200 OK` with list of recent jobs and metadata

- Job detail

	- GET `/api/v1/jobs/{job_id}`
	- Success: `200 OK` with job lifecycle fields (`status`, `progress`, `current_step`, `artifact_id`, timestamps)

- Cancel job

	- POST `/api/v1/jobs/{job_id}/cancel`
	- Success: `200 OK` with job id and updated status (`cancelled`)

- Artifact download

	- GET `/api/v1/artifacts/{artifact_id}/download` — returns the generated video file

Testing

Run tests (if present):

```bash
python -m pytest -q
```

Notes

- Default curated queries exist for quick testing, but the service accepts arbitrary free-text queries and generates a simple fallback script.
- Generated videos and temporary frames are stored under the `artifacts/` directory (configurable in `app/config.py`). Temporary `tmp_` frame files are cleaned up after successful rendering.
- For real video generation, install `moviepy`, `Pillow`, and `imageio-ffmpeg` in the same environment.

