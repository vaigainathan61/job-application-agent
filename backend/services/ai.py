import json

import httpx

from backend.config.config import settings


class AIError(Exception):
    pass


def chat_completion(messages: list[dict], json_mode: bool = False) -> dict:
    if settings.ai_provider == "ollama":
        return _ollama_chat(messages, json_mode)
    return _mistral_chat(messages, json_mode)


def _mistral_chat(messages: list[dict], json_mode: bool) -> dict:
    if not settings.mistral_api_key:
        raise AIError("Mistral API key is not configured")
    payload = {"model": settings.mistral_model, "messages": messages}
    if json_mode:
        payload["response_format"] = {"type": "json_object"}
    try:
        with httpx.Client(timeout=60) as client:
            response = client.post(
                "https://api.mistral.ai/v1/chat/completions",
                headers={"Authorization": f"Bearer {settings.mistral_api_key}"},
                json=payload,
            )
            response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
        return json.loads(content)
    except (httpx.HTTPError, KeyError, IndexError, json.JSONDecodeError) as exc:
        raise AIError(f"Mistral request failed: {exc}")


def _ollama_chat(messages: list[dict], json_mode: bool) -> dict:
    payload = {
        "model": settings.ollama_model,
        "messages": messages,
        "stream": False,
    }
    if json_mode:
        payload["format"] = "json"
    try:
        with httpx.Client(timeout=120) as client:
            response = client.post(
                f"{settings.ollama_base_url}/api/chat", json=payload
            )
            response.raise_for_status()
        content = response.json()["message"]["content"]
        return json.loads(content)
    except (httpx.HTTPError, KeyError, json.JSONDecodeError) as exc:
        raise AIError(f"Ollama request failed: {exc}")
