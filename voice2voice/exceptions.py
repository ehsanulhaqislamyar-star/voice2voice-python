class Voice2VoiceError(Exception):
    """Base exception for SDK errors."""


class APIError(Voice2VoiceError):
    """An HTTP/API error returned by the Voice2Voice server."""

    def __init__(self, status_code: int, message: str, detail=None):
        self.status_code = status_code
        self.message = message
        self.detail = detail
        super().__init__(f"HTTP {status_code}: {message}")


class AuthenticationError(APIError):
    """The admin token was missing or rejected."""


class QuotaExceededError(APIError):
    """The visitor has exhausted their processing quota."""

    def __init__(self, status_code: int, message: str, detail=None):
        super().__init__(status_code, message, detail)
        self.limit_seconds = detail.get("limit_seconds") if isinstance(detail, dict) else None
        self.used_seconds = detail.get("used_seconds") if isinstance(detail, dict) else None
        self.remaining_seconds = detail.get("remaining_seconds") if isinstance(detail, dict) else None
        self.requested_seconds = detail.get("requested_seconds") if isinstance(detail, dict) else None
        self.reset_at = detail.get("reset_at") if isinstance(detail, dict) else None
