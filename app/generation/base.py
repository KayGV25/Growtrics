from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional, Callable


@dataclass
class VideoGenerationResult:
    file_path: str
    duration_seconds: int
    success: bool = True
    error_message: Optional[str] = None


class VideoGenerationProvider(ABC):
    @abstractmethod
    async def generate_video(self, query: str, content_data: dict, progress_callback: Optional[Callable[[int, str], None]] = None) -> VideoGenerationResult:
        pass

    @abstractmethod
    def estimate_generation_time(self, query: str) -> int:
        pass

    @abstractmethod
    def validate_output(self, file_path: str) -> bool:
        pass
