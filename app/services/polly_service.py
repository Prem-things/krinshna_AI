from botocore.client import BaseClient

from app.audio import wrap_pcm16_as_wav
from app.config import Settings


class PollyService:
    def __init__(self, polly: BaseClient, settings: Settings) -> None:
        self._polly = polly
        self._settings = settings

    def synthesize_wav(self, text: str) -> bytes:
        request = {
            "Text": text,
            "TextType": "text",
            "OutputFormat": "pcm",
            "SampleRate": str(self._settings.polly_sample_rate),
            "VoiceId": self._settings.polly_voice_id,
            "Engine": self._settings.polly_engine,
        }
        if self._settings.polly_language_code:
            request["LanguageCode"] = self._settings.polly_language_code

        response = self._polly.synthesize_speech(**request)
        pcm = response["AudioStream"].read()
        return wrap_pcm16_as_wav(pcm, sample_rate=self._settings.polly_sample_rate)
