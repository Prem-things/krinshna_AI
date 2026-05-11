import json
import time
import urllib.request
from dataclasses import dataclass

from botocore.client import BaseClient

from app.config import Settings
from app.services.storage import S3Object, StorageService


@dataclass(frozen=True)
class TranscriptionResult:
    transcript: str
    transcript_key: str | None


class TranscribeService:
    def __init__(self, transcribe: BaseClient, storage: StorageService, settings: Settings) -> None:
        self._transcribe = transcribe
        self._storage = storage
        self._settings = settings

    def transcribe_wav(self, job_name: str, media: S3Object, transcript_key: str) -> TranscriptionResult:
        self._transcribe.start_transcription_job(
            TranscriptionJobName=job_name,
            LanguageCode=self._settings.transcribe_language_code,
            MediaFormat="wav",
            Media={"MediaFileUri": media.uri},
            OutputBucketName=media.bucket,
            OutputKey=transcript_key,
        )

        deadline = time.monotonic() + self._settings.transcribe_timeout_seconds
        job = None
        while time.monotonic() < deadline:
            response = self._transcribe.get_transcription_job(TranscriptionJobName=job_name)
            job = response["TranscriptionJob"]
            status = job["TranscriptionJobStatus"]
            if status == "COMPLETED":
                transcript = self._load_transcript(transcript_key, job)
                self._cleanup_job(job_name)
                return TranscriptionResult(transcript=transcript, transcript_key=transcript_key)
            if status == "FAILED":
                reason = job.get("FailureReason", "unknown failure")
                self._cleanup_job(job_name)
                raise RuntimeError(f"Transcribe job failed: {reason}")
            time.sleep(self._settings.transcribe_poll_seconds)

        self._cleanup_job(job_name)
        raise TimeoutError("Timed out waiting for Amazon Transcribe")

    def _load_transcript(self, transcript_key: str, job: dict) -> str:
        try:
            payload = self._storage.get_json_text(transcript_key)
        except Exception:
            uri = job["Transcript"]["TranscriptFileUri"]
            with urllib.request.urlopen(uri, timeout=15) as response:
                payload = response.read().decode("utf-8")

        data = json.loads(payload)
        transcripts = data.get("results", {}).get("transcripts", [])
        if not transcripts:
            return ""
        return transcripts[0].get("transcript", "").strip()

    def _cleanup_job(self, job_name: str) -> None:
        if not self._settings.transcribe_cleanup_jobs:
            return
        try:
            self._transcribe.delete_transcription_job(TranscriptionJobName=job_name)
        except Exception:
            pass
