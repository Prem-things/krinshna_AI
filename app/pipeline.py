import uuid
from dataclasses import dataclass

from app.audio import is_probably_wav
from app.config import Settings
from app.gita_retrieval import format_gita_context, retrieve_gita_context
from app.services.bedrock_service import BedrockService
from app.services.polly_service import PollyService
from app.services.storage import StorageService
from app.services.transcribe_service import TranscribeService


@dataclass(frozen=True)
class VoiceTurn:
    session_id: str
    transcript: str
    reply_text: str
    response_wav: bytes


class KrishnaPipeline:
    def __init__(
        self,
        storage: StorageService,
        transcribe: TranscribeService,
        bedrock: BedrockService,
        polly: PollyService,
        settings: Settings,
    ) -> None:
        self._storage = storage
        self._transcribe = transcribe
        self._bedrock = bedrock
        self._polly = polly
        self._settings = settings

    def handle_audio_turn(self, audio_wav: bytes, device_id: str | None = None) -> VoiceTurn:
        if not is_probably_wav(audio_wav):
            raise ValueError("Expected WAV audio from device")

        session_id = uuid.uuid4().hex
        device_prefix = _safe_key_part(device_id or "unknown-device")
        input_key = f"sessions/{device_prefix}/{session_id}/input.wav"
        transcript_key = f"sessions/{device_prefix}/{session_id}/transcript.json"
        job_name = f"krishna-{session_id}"

        media = self._storage.put_audio(input_key, audio_wav)
        try:
            transcription = self._transcribe.transcribe_wav(job_name, media, transcript_key)
            transcript = transcription.transcript or "The user audio was unclear."
            gita_context = format_gita_context(retrieve_gita_context(transcript))
            reply_text = self._bedrock.generate_reply(transcript, gita_context)
            response_wav = self._polly.synthesize_wav(reply_text)
            return VoiceTurn(
                session_id=session_id,
                transcript=transcript,
                reply_text=reply_text,
                response_wav=response_wav,
            )
        finally:
            if not self._settings.keep_s3_objects:
                self._storage.delete_quietly(input_key)
                self._storage.delete_quietly(transcript_key)


def _safe_key_part(value: str) -> str:
    return "".join(ch if ch.isalnum() or ch in "-_" else "-" for ch in value)[:80]
