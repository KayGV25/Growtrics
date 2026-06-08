# Implementation Plan: FastAPI Chemistry Video Request Service

## Executive Summary

This document provides a comprehensive plan to build a working backend prototype of an AI educational video request service using FastAPI. The project ships three curated chemistry queries as convenient defaults for testing, but the service is designed to accept arbitrary free-text queries so it can generate educational videos for other topics as well.

## 1. System Architecture Overview

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   FastAPI       │     │   Job Manager   │     │  Video Gen      │
│   REST API      │────▶│   (Async)       │────▶│  Pipeline       │
└─────────────────┘     └─────────────────┘     └─────────────────┘
                                │                        │
                                ▼                        ▼
                        ┌─────────────────┐     ┌─────────────────┐
                        │  Job Store      │     │  Artifact       │
                        │  (In-Memory)    │     │  Store (Local)  │
                        └─────────────────┘     └─────────────────┘
```

### Key Design Principles
- **Separation of Concerns**: API layer, business logic, and generation pipeline are decoupled
- **Asynchronous Processing**: Long-running video generation happens in background tasks
- **Provider Abstraction**: Video generation can be mocked now but easily swapped with real providers
- **Clean Boundaries**: Clear interfaces between job state, generation logic, persistence, and artifacts
- **Extensibility**: Architecture designed to support additional STEM topics beyond chemistry

## 2. Project Structure

```
growtrics/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI application entry point
│   ├── config.py               # Configuration settings
│   ├── api/
│   │   ├── __init__.py
│   │   ├── routes/
│   │   │   ├── __init__.py
│   │   │   ├── video_requests.py  # Video request endpoints
│   │   │   └── jobs.py            # Job status and listing endpoints
│   │   └── models/
│   │       ├── __init__.py
│   │       ├── requests.py        # Request/Response models
│   │       ├── schemas.py         # Database/State schemas
│   │       └── enums.py           # Status enums
│   ├── core/
│   │   ├── __init__.py
│   │   ├── job_manager.py         # Job lifecycle management
│   │   ├── job_store.py           # In-memory job persistence
│   │   └── artifact_store.py      # Local file artifact management
│   ├── generation/
│   │   ├── __init__.py
│   │   ├── base.py                # Abstract base class for video generation
│   │   ├── mock_provider.py       # Mock video generation implementation
│   │   ├── pipeline.py            # Video generation pipeline orchestrator
│   │   ├── content_generator.py   # Content generation logic
│   │   ├── script_generator.py    # Script / narration creation and templates
│   │   └── validators.py          # Input/output validation
│   └── utils/
│       ├── __init__.py
│       └── errors.py              # Custom exceptions
├── tests/
│   ├── __init__.py
│   ├── conftest.py                # Pytest fixtures
│   ├── test_api/
│   ├── test_generation/
│   └── test_core/
├── artifacts/                     # Generated video storage
├── logs/                          # Application logs
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## 3. API Design

### 3.1 Endpoints

#### Video Request Endpoints

**POST /api/v1/video-requests**
- Submit a request for a chemistry concept explanation video
- Request body:
  ```json
  {
    "query": "How does the pH scale work?"
  }
  ```
- Response:
  ```json
  {
    "job_id": "uuid-here",
    "query": "How does the pH scale work?",
    "status": "queued",
    "created_at": "2024-01-15T10:30:00Z",
    "estimated_completion_time": "2024-01-15T10:35:00Z"
    }
    ```
- Accepts arbitrary free-text queries (three curated examples provided for testing)
- Returns 201 for successful job creation

#### Script Preview Endpoint (optional)

**POST /api/v1/video-requests/preview-script**
- Generate and return a draft narration script for a given query without creating a job
- Request body:
    ```json
    {
        "query": "How does the pH scale work?",
        "tone": "concise"
    }
    ```
- Response:
    ```json
    {
        "script": "<narration text...>",
        "estimated_duration_seconds": 90
    }
    ```
- Accepts arbitrary free-text queries (three curated examples provided for testing)
- Returns 200 for successful script preview generation

#### Job Management Endpoints

**GET /api/v1/jobs/{job_id}**
- Get detailed status of a specific job
- Response:
  ```json
  {
    "job_id": "uuid-here",
    "query": "How does the pH scale work?",
    "status": "completed",
    "created_at": "2024-01-15T10:30:00Z",
    "started_at": "2024-01-15T10:30:05Z",
    "completed_at": "2024-01-15T10:34:30Z",
    "progress": 100,
    "current_step": "finished",
    "error_message": null,
    "artifact_id": "artifact-uuid-here"
  }
  ```

**GET /api/v1/jobs**
- List all jobs with optional filtering
- Query parameters: `status` (optional), `limit` (optional, default 20)
- Response:
  ```json
  {
    "jobs": [
      {
        "job_id": "uuid-here",
        "query": "How does the pH scale work?",
        "status": "completed",
        "created_at": "2024-01-15T10:30:00Z"
      }
    ],
    "total": 1,
    "page": 1,
    "per_page": 20
  }
  ```

#### Artifact Endpoints

**GET /api/v1/artifacts/{artifact_id}**
- Get metadata for a generated video
- Response:
  ```json
  {
    "artifact_id": "artifact-uuid-here",
    "job_id": "uuid-here",
    "file_type": "video/mp4",
    "file_size": 5242880,
    "duration_seconds": 90,
    "created_at": "2024-01-15T10:34:30Z",
    "download_url": "/api/v1/artifacts/artifact-uuid-here/download",
    "stream_url": "/api/v1/artifacts/artifact-uuid-here/stream"
  }
  ```

**GET /api/v1/artifacts/{artifact_id}/download**
- Download the complete video file
- Returns video file as binary response

**GET /api/v1/artifacts/{artifact_id}/stream**
- Stream the video file for playback
- Returns video file with proper streaming headers

## 4. Data Models

### 4.1 Core Enums

```python
class JobStatus(str, Enum):
    QUEUED = "queued"
    GENERATING_CONTENT = "generating_content"
    GENERATING_VISUALS = "generating_visuals"
    GENERATING_AUDIO = "generating_audio"
    COMPOSITING = "compositing"
    COMPLETED = "completed"
    FAILED = "failed"
```

### 4.2 Request/Response Models

```python
class VideoRequest(BaseModel):
    query: str
    
    @validator('query')
    def validate_supported_query(cls, v):
        supported_queries = [
            "How does the pH scale work?",
            "Why do atoms form covalent bonds?",
            "What is the difference between ionic and covalent bonding?"
        ]
        if v not in supported_queries:
            raise ValueError("Query not currently supported")
        return v

class VideoRequestResponse(BaseModel):
    job_id: str
    query: str
    status: JobStatus
    created_at: datetime
    estimated_completion_time: datetime

class JobDetailResponse(BaseModel):
    job_id: str
    query: str
    status: JobStatus
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    progress: int = 0
    current_step: Optional[str] = None
    error_message: Optional[str] = None
    artifact_id: Optional[str] = None

class ArtifactMetadata(BaseModel):
    artifact_id: str
    job_id: str
    file_type: str
    file_size: int
    duration_seconds: int
    created_at: datetime
    download_url: str
    stream_url: str
```

### 4.3 Internal Job Model

```python
class Job:
    job_id: str
    query: str
    status: JobStatus
    created_at: datetime
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    progress: int
    current_step: Optional[str]
    error_message: Optional[str]
    artifact_id: Optional[str]
    retry_count: int
```

## 5. Video Generation Pipeline

### 5.1 Pipeline Architecture

The generation pipeline is designed as a multi-stage async process with clear handoff points:

```
1. INPUT VALIDATION
    ├─ Validate request format and non-empty query
    ├─ Select a curated template when the query matches a known template
    └─ Otherwise generate a generic educational script (fallback) and proceed

2. SCRIPT GENERATION (DRAFT & PREVIEW)
    ├─ Produce a narrated script for the requested query
    ├─ Allow templates and small configurable variations (tone/length)
    └─ Provide a preview mode (text) so callers can review the script before committing a full job

3. CONTENT GENERATION
    ├─ Generate visual description from the approved script
    ├─ Generate audio script (timing + cues)
    └─ Create scene-by-scene content plan

4. VISUAL GENERATION
    ├─ Generate scenes/images
    └─ Create visual transitions

5. AUDIO GENERATION
    ├─ Generate voiceover
    └─ Add background music (optional)

6. COMPOSITING
    ├─ Combine visuals and audio
    └─ Render final video

7. VALIDATION & QUALITY CHECK
    ├─ Validate output format
    ├─ Check video duration
    └─ Verify audio sync

8. ARTIFACT STORAGE
    ├─ Save video file
    └─ Create artifact record
```

### 5.2 Provider Abstraction

**Base Provider Interface:**

```python
class VideoGenerationProvider(ABC):
    @abstractmethod
    async def generate_video(
        self,
        query: str,
        content_data: dict,
        progress_callback: Optional[Callable[[int, str], None]] = None
    ) -> VideoGenerationResult:
        """Generate video for given chemistry concept"""
        pass
    
    @abstractmethod
    def estimate_generation_time(self, query: str) -> int:
        """Estimate generation time in seconds"""
        pass
    
    @abstractmethod
    def validate_output(self, file_path: str) -> bool:
        """Validate generated video meets quality standards"""
        pass
```

**Mock Provider Implementation:**

The mock provider will:
- Accept the three supported queries
- Simulate realistic generation times (30-90 seconds)
- Use pre-defined or procedurally generated placeholder content
- Produce and optionally return the generated narration script as a previewable artifact
- Return a valid video file format (e.g., MP4)
- Support progress callbacks for real-time updates
- Simulate occasional failures for testing reliability features

**Mock Generation Strategy:**

For each supported query, the mock provider will:
1. Produce a structured narration script for the query and optionally return it for preview
2. Use placeholder visuals (colored backgrounds with text overlays)
3. Use TTS-generated audio or placeholder audio
4. Combine visuals and audio into a simple but coherent video
5. Ensure different queries produce noticeably different content

### 5.3 Content Generation

**Pre-defined Content Templates:**

Since we have exactly three supported queries, we'll create structured content templates that include:

**Query 1: "How does the pH scale work?"**
- Script: Explanation of acidic, neutral, basic ranges
- Visuals: pH scale visualization, example substances
- Audio: Narration with proper pronunciation

**Query 2: "Why do atoms form covalent bonds?"**
- Script: Electron sharing explanation, examples
- Visuals: Atom diagrams, electron sharing animations
- Audio: Clear, educational narration

**Query 3: "What is the difference between ionic and covalent bonding?"**
- Script: Comparison of bonding types
- Visuals: Side-by-side comparison diagrams
- Audio: Structured explanation with examples

### 5.4 Pipeline Orchestration

The pipeline orchestrator will:
- Execute stages sequentially with proper error handling
- Update job status and progress at each stage
- Implement retry logic for transient failures
- Support cancellation requests
- Log detailed information for debugging

## 6. Job Management System

### 6.1 Job Lifecycle

```
REQUEST → QUEUED → GENERATING_CONTENT → GENERATING_VISUALS → GENERATING_AUDIO → COMPOSITING → COMPLETED
                 ↓ (error)               ↓ (error)          ↓ (error)       ↓ (error)
               FAILED                  FAILED             FAILED          FAILED
```

### 6.2 Job Manager Responsibilities

- Create new jobs with unique IDs
- Queue jobs for processing
- Execute jobs asynchronously
- Update job status and progress
- Handle job failures and retries
- Support job cancellation
- Clean up completed/failed jobs after retention period

### 6.3 In-Memory Job Storage

The job store will use a thread-safe in-memory data structure:

```python
class JobStore:
    def __init__(self):
        self._jobs: Dict[str, Job] = {}
        self._lock = asyncio.Lock()
    
    async def create_job(self, query: str) -> Job
    async def get_job(self, job_id: str) -> Optional[Job]
    async def update_job(self, job_id: str, **kwargs)
    async def list_jobs(self, status: Optional[JobStatus] = None) -> List[Job]
    async def delete_job(self, job_id: str)
```

### 6.4 Async Job Execution

Jobs will be executed using `asyncio.create_task()` with proper error handling:

```python
async def execute_job(
    job_id: str,
    provider: VideoGenerationProvider,
    job_store: JobStore,
    artifact_store: ArtifactStore
):
    job = await job_store.get_job(job_id)
    try:
        await job_store.update_job(job_id, status=JobStatus.GENERATING_CONTENT)
        # Pipeline execution with progress updates
        await job_store.update_job(job_id, status=JobStatus.COMPLETED)
    except Exception as e:
        await job_store.update_job(
            job_id,
            status=JobStatus.FAILED,
            error_message=str(e)
        )
```

## 7. Artifact Storage

### 7.1 Local File Storage

Artifacts will be stored in a structured directory:

```
artifacts/
├── {year}/
│   └── {month}/
│       └── {artifact_id}.mp4
```

### 7.2 Artifact Store Interface

```python
class ArtifactStore:
    async def store_video(
        self,
        job_id: str,
        video_path: str,
        metadata: dict
    ) -> ArtifactMetadata
    
    async def get_artifact(self, artifact_id: str) -> Optional[ArtifactMetadata]
    async def get_video_path(self, artifact_id: str) -> Optional[str]
    async def delete_artifact(self, artifact_id: str)
    async def cleanup_old_artifacts(self, retention_days: int)
```

### 7.3 File Naming Strategy

- Artifact IDs: UUIDs
- File names: `{artifact_id}.mp4`
- Directory structure: Organized by date for easier cleanup
- Metadata stored alongside files or in memory

## 8. Reliability and Guardrails

### 8.1 Input Validation

- **Query Validation**: Only accept the three supported queries
- **Request Format**: Validate JSON structure and required fields
- **Rate Limiting**: Prevent abuse (optional but recommended)
- **Content Filtering**: Ensure query text doesn't contain harmful content

### 8.2 Output Validation

- **File Existence**: Ensure video file was created
- **File Format**: Verify correct MIME type (video/mp4)
- **File Size**: Reasonable size limits (e.g., 1-50MB)
- **Duration**: Reasonable duration (e.g., 30-180 seconds)
- **Playback Test**: Basic video file validation

### 8.3 Error Handling Strategy

```python
class GenerationError(Exception):
    """Base class for generation errors"""
    pass

class ContentGenerationError(GenerationError):
    """Content generation failed"""
    pass

class VisualGenerationError(GenerationError):
    """Visual generation failed"""
    pass

class AudioGenerationError(GenerationError):
    """Audio generation failed"""
    pass

class CompositingError(GenerationError):
    """Video compositing failed"""
    pass

class ValidationError(GenerationError):
    """Output validation failed"""
    pass
```

### 8.4 Retry Logic

- **Retryable Errors**: Transient failures (network, timeouts)
- **Non-Retryable Errors**: Permanent failures (invalid input, provider down)
- **Max Retries**: 3 attempts per job
- **Retry Delay**: Exponential backoff (1s, 2s, 4s)
- **Retry Tracking**: Store retry count in job model

### 8.5 Fallback Mechanisms

- **Content Fallback**: Use simplified templates if LLM generation fails
- **Visual Fallback**: Use placeholder visuals if generation fails
- **Audio Fallback**: Use TTS or placeholder audio if generation fails
- **Graceful Degradation**: Partial success is better than complete failure

### 8.6 Timeouts

- **Total Generation Timeout**: 5 minutes per job
- **Stage Timeouts**:
  - Content generation: 60 seconds
  - Visual generation: 120 seconds
  - Audio generation: 60 seconds
  - Compositing: 90 seconds

### 8.7 Monitoring and Logging

- **Structured Logging**: Log all job state transitions
- **Progress Tracking**: Detailed progress information
- **Error Context**: Stack traces and error details
- **Performance Metrics**: Generation time, success rates
- **Debug Mode**: Enable detailed logs for troubleshooting

## 9. Configuration

### 9.1 Environment Variables

```python
# Application Settings
APP_NAME="Growtrics Video Service"
APP_VERSION="0.1.0"
DEBUG=False
LOG_LEVEL="INFO"

# API Settings
API_PREFIX="/api/v1"
MAX_CONCURRENT_JOBS=5
JOB_RETENTION_DAYS=7
ARTIFACT_RETENTION_DAYS=30

# Video Generation Settings
MAX_GENERATION_TIME_SECONDS=300
DEFAULT_VIDEO_DURATION_SECONDS=90
MAX_VIDEO_SIZE_BYTES=52428800

# Storage Settings
ARTIFACTS_DIR="./artifacts"
LOGS_DIR="./logs"

# Provider Settings
VIDEO_PROVIDER="mock"  # Can be changed to real provider
MOCK_GENERATION_TIME_MIN=30
MOCK_GENERATION_TIME_MAX=90
MOCK_FAILURE_RATE=0.05  # 5% failure rate for testing
```

### 9.2 Configuration Module

Centralized configuration management:

```python
class Settings(BaseSettings):
    # Load from environment variables with defaults
    class Config:
        env_file = ".env"
```

## 10. Testing Strategy

### 10.1 Unit Tests

- Test API endpoints with various inputs
- Test job store operations (CRUD)
- Test artifact store operations
- Test content generation logic
- Test validation logic
- Test error handling

### 10.2 Integration Tests

- Test end-to-end video generation flow
- Test job lifecycle management
- Test concurrent job processing
- Test artifact retrieval and streaming
- Test error recovery and retries

### 10.3 Test Data

- Pre-defined test queries
- Mock video files
- Test job states
- Error scenarios

## 11. Implementation Phases

### Phase 1: Foundation (Day 1)
- [ ] Set up project structure
- [ ] Configure FastAPI application
- [ ] Implement basic configuration
- [ ] Set up logging
- [ ] Create data models and enums

### Phase 2: Core API (Day 2)
- [ ] Implement video request endpoint
- [ ] Implement job status endpoint
- [ ] Implement job listing endpoint
- [ ] Implement artifact endpoints
- [ ] Add input validation

### Phase 3: Job Management (Day 3)
- [ ] Implement job store
- [ ] Implement job manager
- [ ] Implement async job execution
- [ ] Add job lifecycle management
- [ ] Add retry logic

### Phase 4: Generation Pipeline (Day 4-5)
- [ ] Create provider base class
- [ ] Implement mock provider
- [ ] Implement pipeline orchestrator
- [ ] Create content templates
- [ ] Add progress tracking

### Phase 5: Artifact Storage (Day 6)
- [ ] Implement artifact store
- [ ] Add file storage logic
- [ ] Implement download endpoint
- [ ] Implement streaming endpoint
- [ ] Add cleanup logic

### Phase 6: Reliability Features (Day 7)
- [ ] Add comprehensive validation
- [ ] Implement error handling
- [ ] Add retry logic
- [ ] Implement fallbacks
- [ ] Add monitoring and logging

### Phase 7: Testing (Day 8)
- [ ] Write unit tests
- [ ] Write integration tests
- [ ] Test all three required queries
- [ ] Test error scenarios
- [ ] Performance testing

### Phase 8: Documentation (Day 9)
- [ ] Write API documentation
- [ ] Create README
- [ ] Add usage examples
- [ ] Document architecture
- [ ] Add deployment guide

## 12. Mock Video Generation Details

### 12.1 Mock Provider Strategy

The mock provider will simulate video generation with:

1. **Content Generation**
   - Pre-written scripts for each query (2-3 paragraphs each)
   - Structured scene descriptions
   - Audio narration scripts

2. **Visual Generation**
   - Simple colored backgrounds
   - Text overlays with key concepts
   - Placeholder diagrams (using basic shapes)
   - Simulated transitions

3. **Audio Generation**
   - Pre-recorded or TTS-generated narration
   - Optional background music (simple loops)
   - Proper timing and pacing

4. **Compositing**
   - Combine visuals and audio
   - Add title screen and credits
   - Ensure proper sync
   - Export as MP4

### 12.2 Mock Generation Process

```python
class MockVideoGenerationProvider(VideoGenerationProvider):
    async def generate_video(self, query: str, content_data: dict, progress_callback=None):
        # Simulate realistic generation time
        duration = random.uniform(30, 90)
        
        # Simulate progress updates
        steps = [
            (10, "generating_content"),
            (30, "generating_visuals"),
            (60, "generating_audio"),
            (85, "compositing"),
            (100, "completed")
        ]
        
        for progress, step in steps:
            if progress_callback:
                await progress_callback(progress, step)
            await asyncio.sleep(duration * (progress/100) * 0.1)
        
        # Generate mock video file
        video_path = await self._create_mock_video(query)
        
        return VideoGenerationResult(
            file_path=video_path,
            duration=int(duration),
            success=True
        )
```

### 12.3 Real Provider Integration Point

When ready to use a real provider:

1. Implement the `VideoGenerationProvider` interface
2. Update configuration to use the new provider
3. The rest of the system remains unchanged
4. Example providers could include:
   - OpenAI Sora
   - Runway ML
   - Stable Video Diffusion
   - Custom solution combining multiple services

## 13. Future Expansion

### 13.1 Adding New Topics

To add new STEM topics:

1. Add new query to `supported_queries` list
2. Create content template in `content_generator.py`
3. Update mock provider if needed
4. Add tests for new query
5. Update documentation

### 13.2 Provider Features

Future enhancements:

- Multiple provider support with fallbacks
- Provider selection based on query type
- Cost optimization strategies
- Quality tier selection
- Custom branding options

### 13.3 Scalability

For production deployment:

- Replace in-memory store with database
- Implement proper queue system (Redis, RabbitMQ)
- Add horizontal scaling support
- Implement proper authentication/authorization
- Add rate limiting and caching
- Implement CDN for artifact delivery

## 14. Success Criteria

### 14.1 Functional Requirements

- [ ] All three chemistry queries work end-to-end
- [ ] Video generation produces coherent, useful content
- [ ] Videos are visibly connected to the query
- [ ] Status tracking is accurate and real-time
- [ ] Artifact retrieval works (download and stream)

### 14.2 Quality Requirements

- [ ] Generated videos are coherent and educational
- [ ] Content is accurate for each chemistry concept
- [ ] Audio and visual are synchronized
- [ ] Video quality is acceptable for prototype
- [ ] System is reliable (doesn't fail randomly)

### 14.3 Cost Efficiency

- [ ] Mock generation is cost-effective
- [ ] Architecture allows easy provider switching
- [ ] Resource usage is reasonable
- [ ] Generation time is acceptable (<5 minutes)

### 14.4 Reliability Requirements

- [ ] Consistent output across multiple runs
- [ ] Proper error handling for all failure modes
- [ ] Retry logic works correctly
- [ ] Validation catches bad outputs
- [ ] System handles concurrent requests

## 15. Risk Mitigation

### 15.1 Technical Risks

| Risk | Impact | Mitigation |
|------|--------|------------|
| Mock generation too simple | Low user acceptance | Make mock videos as educational as possible |
| Job state inconsistencies | Data integrity issues | Use proper locking and validation |
| Concurrent job failures | System instability | Limit concurrent jobs, implement proper error handling |
| File storage issues | Lost artifacts | Implement proper error handling and cleanup |

### 15.2 Implementation Risks

| Risk | Impact | Mitigation |
|------|--------|------------|
| Time overruns | Delayed delivery | Follow phased approach, prioritize core features |
| Complexity explosion | Hard to maintain | Keep architecture simple and modular |
| Testing gaps | Bugs in production | Comprehensive testing strategy |

## 16. Next Steps

1. Review and approve this plan
2. Set up development environment
3. Begin Phase 1 implementation
4. Iterate through remaining phases
5. Test thoroughly with all three queries
6. Deploy and validate

---

This implementation plan provides a clear roadmap for building a robust, scalable video generation service with clean architecture that allows for future expansion and easy integration of real video generation providers.