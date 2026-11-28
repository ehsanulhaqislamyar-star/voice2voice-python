import asyncio

import httpx

from voice2voice import AsyncVoice2VoiceClient, Voice2VoiceClient


def test_sync_injected_client_uses_sdk_base_url_and_remains_open():
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(200, json=[])

    external = httpx.Client(transport=httpx.MockTransport(handler))
    sdk = Voice2VoiceClient(
        base_url="https://api.example.test/root/",
        http_client=external,
    )

    try:
        assert sdk.languages() == []
        assert str(requests[0].url) == "https://api.example.test/root/api/languages"
    finally:
        sdk.close()

    assert not external.is_closed
    external.close()


def test_async_injected_client_uses_sdk_base_url_and_remains_open():
    async def run():
        requests = []

        async def handler(request):
            requests.append(request)
            return httpx.Response(200, json=[])

        external = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        sdk = AsyncVoice2VoiceClient(
            base_url="https://api.example.test/root/",
            http_client=external,
        )

        try:
            assert await sdk.languages() == []
            assert str(requests[0].url) == "https://api.example.test/root/api/languages"
        finally:
            await sdk.aclose()

        assert not external.is_closed
        await external.aclose()

    asyncio.run(run())
