"""Minimal asynchronous Voice2Voice SDK example."""

import asyncio

from voice2voice import AsyncVoice2VoiceClient


async def main() -> None:
    async with AsyncVoice2VoiceClient() as client:
        languages = await client.languages()
        print("Supported languages:")
        for language in languages:
            print(f"{language.code} - {language.name}")

        result = await client.translate(
            file="sample.mp3",
            source_language="en",
            target_language="es",
            output_format="mp3",
        )
        print("Recognized:", result.recognized_text)
        print("Translated:", result.translated_text)

        audio = await client.download_audio(result)
        output_path = audio.filename or "translated-audio.mp3"
        with open(output_path, "wb") as output_file:
            output_file.write(audio.content)
        print("Saved audio to:", output_path)


if __name__ == "__main__":
    asyncio.run(main())
