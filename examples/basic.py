"""Minimal synchronous Voice2Voice SDK example."""

from voice2voice import Voice2VoiceClient


def main() -> None:
    with Voice2VoiceClient() as client:
        print("Supported languages:")
        for language in client.languages():
            print(f"{language.code} - {language.name}")

        print("Quota:", client.quota())

        result = client.translate(
            file="sample.mp3",
            source_language="en",
            target_language="es",
            output_format="mp3",
        )
        print("Recognized:", result.recognized_text)
        print("Translated:", result.translated_text)

        audio = client.download_audio(result)
        output_path = audio.filename or "translated-audio.mp3"
        with open(output_path, "wb") as output_file:
            output_file.write(audio.content)
        print("Saved audio to:", output_path)


if __name__ == "__main__":
    main()
