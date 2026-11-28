from dataclasses import dataclass
from typing import Any, Dict, Optional


@dataclass(frozen=True)
class Language:
    name: str
    code: str


@dataclass(frozen=True)
class TranslationResult:
    recognized_text: str
    cleaned_text: str
    translated_text: str
    audio_url: str
    audio_filename: str
    raw: Dict[str, Any]


@dataclass(frozen=True)
class AudioDownload:
    content: bytes
    content_type: Optional[str]
    filename: str
