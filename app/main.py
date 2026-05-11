import logging
from functools import lru_cache

from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response

from app.aws_clients import AwsClients
from app.config import Settings, get_settings
from app.pipeline import KrishnaPipeline
from app.services.bedrock_service import BedrockService
from app.services.polly_service import PollyService
from app.services.storage import StorageService
from app.services.transcribe_service import TranscribeService

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("krishna-backend")

app = FastAPI(title="Krishna Voice Backend", version="0.1.0")


@lru_cache
def build_pipeline() -> KrishnaPipeline:
    settings = get_settings()
    clients = AwsClients(settings)
    storage = StorageService(clients.s3, settings.s3_bucket)
    return KrishnaPipeline(
        storage=storage,
        transcribe=TranscribeService(clients.transcribe, storage, settings),
        bedrock=BedrockService(clients.bedrock, settings),
        polly=PollyService(clients.polly, settings),
        settings=settings,
    )


def get_pipeline() -> KrishnaPipeline:
    return build_pipeline()


@app.get("/health")
def health(settings: Settings = Depends(get_settings)) -> dict:
    return {
        "ok": True,
        "region": settings.aws_region,
        "bedrock_model_id": settings.bedrock_model_id,
        "polly_voice_id": settings.polly_voice_id,
    }


@app.post("/chat/audio")
async def chat_audio(
    request: Request,
    x_krishna_device_id: str | None = Header(default=None),
    pipeline: KrishnaPipeline = Depends(get_pipeline),
) -> Response:
    audio = await request.body()
    if not audio:
        raise HTTPException(status_code=400, detail="Empty audio body")

    try:
        turn = pipeline.handle_audio_turn(audio, device_id=x_krishna_device_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except TimeoutError as exc:
        raise HTTPException(status_code=504, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Voice turn failed")
        raise HTTPException(status_code=500, detail="Krishna backend failed") from exc

    logger.info(
        "session=%s transcript=%r reply=%r",
        turn.session_id,
        turn.transcript[:180],
        turn.reply_text[:180],
    )

    return Response(
        content=turn.response_wav,
        media_type="audio/wav",
        headers={
            "X-Krishna-Session-Id": turn.session_id,
            "X-Krishna-Transcript": _safe_header(turn.transcript),
            "X-Krishna-Reply": _safe_header(turn.reply_text),
        },
    )


def _safe_header(value: str) -> str:
    return value.replace("\r", " ").replace("\n", " ")[:900]
