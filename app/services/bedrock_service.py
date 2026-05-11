from botocore.client import BaseClient

from app.config import Settings
from app.prompts import SYSTEM_PROMPT, build_user_prompt


class BedrockService:
    def __init__(self, bedrock: BaseClient, settings: Settings) -> None:
        self._bedrock = bedrock
        self._settings = settings

    def generate_reply(self, transcript: str, gita_context: str) -> str:
        response = self._bedrock.converse(
            modelId=self._settings.bedrock_model_id,
            system=[{"text": SYSTEM_PROMPT}],
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "text": build_user_prompt(
                                transcript=transcript,
                                gita_context=gita_context,
                                max_chars=self._settings.reply_max_chars,
                            )
                        }
                    ],
                }
            ],
            inferenceConfig={
                "maxTokens": self._settings.bedrock_max_tokens,
                "temperature": self._settings.bedrock_temperature,
            },
        )

        parts = response.get("output", {}).get("message", {}).get("content", [])
        text = " ".join(part.get("text", "") for part in parts if "text" in part).strip()
        if not text:
            return "I heard you, but I could not form a clear response. Please ask again slowly."
        return text[: self._settings.reply_max_chars]
