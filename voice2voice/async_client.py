
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Union
from urllib.parse import urljoin

import httpx

from .client import DEFAULT_BASE_URL, DEFAULT_VISITOR_FILE
from .exceptions import APIError, AuthenticationError, QuotaExceededError
from .models import AudioDownload, Language, TranslationResult


class AsyncVoice2VoiceClient:
    """Asynchronous client for the Voice2Voice Translator API.

    If ``http_client`` is supplied, the caller owns its lifecycle. Requests are
    sent to this SDK instance's ``base_url`` even if the injected client's
    ``base_url`` differs.
    """

    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        *,
        visitor_id: Optional[str] = None,
        admin_token: Optional[str] = None,
        timeout: Optional[float] = 120.0,
        http_client: Optional[httpx.AsyncClient] = None,
    ) -> None:
        self.base_url = base_url.rstrip("/") + "/"
        self.admin_token = admin_token
        self._owns_client = http_client is None
        self._client = http_client or httpx.AsyncClient(
            base_url=self.base_url,
            timeout=timeout,
            follow_redirects=True,
        )

        if visitor_id is None:
            visitor_id = self._load_saved_visitor_id()

        if visitor_id:
            self._client.cookies.set("vt_visitor_id", visitor_id)

    def _load_saved_visitor_id(self) -> Optional[str]:
        try:
            data = json.loads(
                DEFAULT_VISITOR_FILE.read_text(encoding="utf-8")
            )
            if data.get("base_url") == self.base_url:
                return data.get("visitor_id")
        except (OSError, ValueError, AttributeError):
            pass
        return None

    @property
    def visitor_id(self) -> Optional[str]:
        return self._client.cookies.get("vt_visitor_id")

    def _save_visitor_id(self) -> None:
        visitor_id = self.visitor_id
        if not visitor_id:
            return

        try:
            DEFAULT_VISITOR_FILE.parent.mkdir(parents=True, exist_ok=True)

            data = {
                "base_url": self.base_url,
                "visitor_id": visitor_id,
            }

            temp_file = DEFAULT_VISITOR_FILE.with_suffix(".tmp")
            temp_file.write_text(json.dumps(data), encoding="utf-8")
            os.replace(temp_file, DEFAULT_VISITOR_FILE)
        except OSError:
            # The API client should still work if local persistence is unavailable.
            pass

    async def _request(
        self, method: str, path: str, **kwargs: Any
    ) -> httpx.Response:
        url = urljoin(self.base_url, path)
        response = await self._client.request(method, url, **kwargs)
        self._save_visitor_id()

        if response.is_error:
            try:
                payload = response.json()
            except ValueError:
                payload = response.text

            detail = (
                payload.get("detail")
                if isinstance(payload, dict)
                else payload
            )

            message = (
                detail.get("message", str(detail))
                if isinstance(detail, dict)
                else str(detail or response.reason_phrase)
            )

            if (
                response.status_code == 429
                and isinstance(detail, dict)
                and detail.get("code") == "quota_exceeded"
            ):
                raise QuotaExceededError(
                    response.status_code, message, detail
                )

            if response.status_code in (401, 403):
                raise AuthenticationError(
                    response.status_code, message, detail
                )

            raise APIError(response.status_code, message, detail)

        return response

    async def languages(self) -> List[Language]:
        response = await self._request("GET", "api/languages")
        return [Language(**item) for item in response.json()]

    async def translate(
        self,
        file: Union[str, Path],
        source_language: str,
        target_language: str,
        output_format: str = "mp3",
    ) -> TranslationResult:
        path = Path(file)

        with path.open("rb") as audio_file:
            response = await self._request(
                "POST",
                "api/translate",
                data={
                    "source_language": source_language,
                    "target_language": target_language,
                    "output_format": output_format,
                },
                files={"file": (path.name, audio_file)},
            )

        payload: Dict[str, Any] = response.json()

        return TranslationResult(
            recognized_text=payload["recognized_text"],
            cleaned_text=payload["cleaned_text"],
            translated_text=payload["translated_text"],
            audio_url=urljoin(self.base_url, payload["audio_url"]),
            audio_filename=payload["audio_filename"],
            raw=payload,
        )

    async def quota(self) -> Dict[str, Any]:
        return (await self._request("GET", "api/quota")).json()

    async def download_audio(
        self, audio: Union[TranslationResult, str]
    ) -> AudioDownload:
        url = (
            audio.audio_url
            if isinstance(audio, TranslationResult)
            else urljoin(self.base_url, audio)
        )

        response = await self._request("GET", url)

        filename = (
            audio.audio_filename
            if isinstance(audio, TranslationResult)
            else url.rsplit("/", 1)[-1]
        )

        return AudioDownload(
            content=response.content,
            content_type=response.headers.get("content-type"),
            filename=filename,
        )

    async def admin_quota(self) -> Dict[str, Any]:
        return await self._admin_request("GET", "api/admin/quota")

    async def update_admin_quota(
        self,
        quota_seconds: float,
        period_type: str,
        custom_period_seconds: int = 86400,
    ) -> Dict[str, Any]:
        return await self._admin_request(
            "PUT",
            "api/admin/quota",
            json={
                "quota_seconds": quota_seconds,
                "period_type": period_type,
                "custom_period_seconds": custom_period_seconds,
            },
        )

    async def _admin_request(
        self, method: str, path: str, **kwargs: Any
    ) -> Dict[str, Any]:
        if not self.admin_token:
            raise ValueError("admin_token is required for this operation.")

        headers = dict(kwargs.pop("headers", {}) or {})
        headers["Authorization"] = f"Bearer {self.admin_token}"

        response = await self._request(
            method, path, headers=headers, **kwargs
        )
        return response.json()

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    async def __aenter__(self) -> "AsyncVoice2VoiceClient":
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        await self.aclose()
