from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    aws_region: str = Field(default="ap-south-1", alias="AWS_REGION")
    s3_bucket: str = Field(alias="KRISHNA_S3_BUCKET")

    bedrock_model_id: str = Field(default="amazon.nova-lite-v1:0", alias="BEDROCK_MODEL_ID")
    bedrock_max_tokens: int = Field(default=350, alias="BEDROCK_MAX_TOKENS")
    bedrock_temperature: float = Field(default=0.4, alias="BEDROCK_TEMPERATURE")

    transcribe_language_code: str = Field(default="en-IN", alias="TRANSCRIBE_LANGUAGE_CODE")
    transcribe_poll_seconds: int = Field(default=2, alias="TRANSCRIBE_POLL_SECONDS")
    transcribe_timeout_seconds: int = Field(default=90, alias="TRANSCRIBE_TIMEOUT_SECONDS")
    transcribe_cleanup_jobs: bool = Field(default=True, alias="TRANSCRIBE_CLEANUP_JOBS")

    polly_voice_id: str = Field(default="Kajal", alias="POLLY_VOICE_ID")
    polly_engine: str = Field(default="neural", alias="POLLY_ENGINE")
    polly_language_code: str = Field(default="en-IN", alias="POLLY_LANGUAGE_CODE")
    polly_sample_rate: int = Field(default=16000, alias="POLLY_SAMPLE_RATE")

    reply_max_chars: int = Field(default=900, alias="KRISHNA_REPLY_MAX_CHARS")
    keep_s3_objects: bool = Field(default=False, alias="KRISHNA_KEEP_S3_OBJECTS")


@lru_cache
def get_settings() -> Settings:
    return Settings()
