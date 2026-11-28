# Voice2Voice Python SDK

A Python client library for the Voice2Voice Translator API. It provides synchronous and asynchronous clients for language discovery, audio translation, quota inspection, and administrator quota management.

> **Status:** `0.1.0` — early release. The SDK interface and server API may evolve.

## Features

- Synchronous client: `Voice2VoiceClient`
- Asynchronous client: `AsyncVoice2VoiceClient`
- Audio upload and translation
- Download translated audio
- Retrieve supported languages and visitor quota
- Optional administrator operations using a bearer token
- Typed result models and specific API exceptions
- Reusable HTTPX clients and context-manager support
- Persistent anonymous visitor ID (when the server issues the `vt_visitor_id` cookie)

## Requirements

- Python 3.9 or newer
- An accessible Voice2Voice API server
- `httpx` (installed automatically)

## Installation

```bash
python -m pip install voice2voice
```

For development from a local clone:

```bash
python -m pip install -e ".[dev]"
```

## Quick start — synchronous

```python
from voice2voice import Voice2VoiceClient, QuotaExceededError, APIError

try:
    with Voice2VoiceClient() as client:
        languages = client.languages()
        print([(language.code, language.name) for language in languages])

        print("Quota:", client.quota())

        result = client.translate(
            file="sample.mp3",
            source_language="en",
            target_language="es",
            output_format="mp3",
        )

        print("Recognized:", result.recognized_text)
        print("Cleaned:", result.cleaned_text)
        print("Translated:", result.translated_text)
        print("Audio URL:", result.audio_url)

        audio = client.download_audio(result)
        with open(audio.filename, "wb") as output_file:
            output_file.write(audio.content)

except QuotaExceededError as exc:
    print(f"Quota exceeded: {exc.message}")
    print("Remaining seconds:", exc.remaining_seconds)
except APIError as exc:
    print(f"API request failed ({exc.status_code}): {exc.message}")
```

The input file must be readable by the Python process. Language codes and supported audio formats are determined by the API server; retrieve the current language list with `client.languages()` and consult the server's current API documentation for accepted formats and limits.

## Asynchronous usage

Use `async with` to close the asynchronous HTTPX client reliably:

```python
import asyncio
from voice2voice import AsyncVoice2VoiceClient

async def main():
    async with AsyncVoice2VoiceClient() as client:
        languages = await client.languages()
        print([(language.code, language.name) for language in languages])

        result = await client.translate(
            file="sample.mp3",
            source_language="en",
            target_language="es",
            output_format="mp3",
        )

        audio = await client.download_audio(result)
        with open(audio.filename, "wb") as output_file:
            output_file.write(audio.content)

asyncio.run(main())
```

## Configuration

Both clients accept the same configuration options:

```python
from voice2voice import Voice2VoiceClient

client = Voice2VoiceClient(
    base_url="https://your-api.example.com",
    timeout=120.0,
)
```

- `base_url`: API server base URL. Defaults to the hosted Voice2Voice API.
- `visitor_id`: optionally restore a previously obtained anonymous visitor ID.
- `admin_token`: bearer token used only by administrator methods.
- `timeout`: HTTPX request timeout in seconds. Set to `None` to disable the timeout.
- `http_client`: optionally inject an existing `httpx.Client`. The async client accepts an `httpx.AsyncClient`.

When an external HTTPX client is injected, the SDK does **not** close it. The caller remains responsible for its lifecycle. The SDK sends requests to the configured `base_url`, independently of the injected HTTPX client's `base_url`.

Example with an externally managed HTTPX client:

```python
import httpx
from voice2voice import Voice2VoiceClient

transport = httpx.Client(timeout=45.0)

try:
    with Voice2VoiceClient(
        base_url="https://your-api.example.com",
        http_client=transport,
    ) as client:
        print(client.languages())
finally:
    transport.close()
```

## Anonymous visitor identity

The server may issue a `vt_visitor_id` cookie to identify an anonymous visitor and track that visitor's quota. The SDK exposes the current value as:

```python
visitor_id = client.visitor_id
```

If the server has issued the cookie, the SDK attempts to persist it in:

```text
~/.voice2voice/visitor.json
```

The SDK continues working if the file cannot be read or written. You can also pass `visitor_id=...` explicitly to restore an identity. Treat this value as private: do not publish it, commit it to source control, or expose it in logs.

## Administrator operations

Administrator methods require a valid server-issued admin token:

```python
from voice2voice import Voice2VoiceClient

with Voice2VoiceClient(admin_token="YOUR_ADMIN_TOKEN") as client:
    current = client.admin_quota()
    print(current)

    updated = client.update_admin_quota(
        quota_seconds=180,
        period_type="daily",
    )
    print(updated)
```

Keep the token in an environment variable or secret manager rather than hard-coding it. The accepted `period_type` values and quota update semantics are defined by the API server; verify them against the server's current documentation before making changes.

The async client provides the equivalent methods:

```python
await client.admin_quota()
await client.update_admin_quota(
    quota_seconds=180,
    period_type="daily",
)
```

## API methods

| Method | Description |
|---|---|
| `languages()` | Return the languages advertised by the API |
| `translate(file, source_language, target_language, output_format="mp3")` | Upload audio and return translation data |
| `quota()` | Retrieve the current visitor's quota information |
| `download_audio(result_or_url)` | Download generated audio and return an `AudioDownload` |
| `admin_quota()` | Retrieve administrator quota settings |
| `update_admin_quota(quota_seconds, period_type, custom_period_seconds=86400)` | Update administrator quota settings |

For `AsyncVoice2VoiceClient`, use `await` with each method. The async client also provides `aclose()` and async context-manager support.

## Return models

- `Language`: `name`, `code`
- `TranslationResult`: `recognized_text`, `cleaned_text`, `translated_text`, `audio_url`, `audio_filename`, and the original response dictionary in `raw`
- `AudioDownload`: downloaded `content` (`bytes`), `content_type`, and `filename`

These models are immutable dataclasses.

## Error handling

All SDK-specific exceptions inherit from `Voice2VoiceError`.

| Exception | Meaning |
|---|---|
| `Voice2VoiceError` | Base SDK exception |
| `APIError` | An unsuccessful HTTP response; includes `status_code`, `message`, and `detail` |
| `AuthenticationError` | HTTP 401 or 403 response |
| `QuotaExceededError` | HTTP 429 response with the API's `quota_exceeded` error code |

`QuotaExceededError` also exposes quota fields when the server includes them: `limit_seconds`, `used_seconds`, `remaining_seconds`, `requested_seconds`, and `reset_at`.

Network and file-system errors are not converted into `APIError`; handle exceptions such as `httpx.TimeoutException`, `httpx.ConnectError`, and `OSError` where appropriate.

## Development

Clone the repository, then install the development dependencies:

```bash
python -m pip install -e ".[dev]"
```

Run the test suite:

```bash
python -m pytest
```

Build the source distribution and wheel:

```bash
python -m build
```

Validate the distributions:

```bash
python -m twine check dist/*
```

## License

MIT. See [LICENSE](LICENSE).
