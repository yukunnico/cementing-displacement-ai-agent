from __future__ import annotations

import json
import os
import urllib.request
from typing import Dict, List


class LLMAdapter:
    """OpenAI-compatible LLM adapter.

    Environment variables:
    - AI_MODEL_BASE_URL: e.g. https://api.example.com/v1/chat/completions
    - AI_MODEL_API_KEY
    - AI_MODEL_NAME

    The project runs without these values. When model access is granted, the
    adapter can be used by the Agent to generate engineering interpretations.
    """

    def __init__(self):
        self.base_url = os.getenv("AI_MODEL_BASE_URL")
        self.api_key = os.getenv("AI_MODEL_API_KEY")
        self.model_name = os.getenv("AI_MODEL_NAME", "xiaomi-model-placeholder")

    @property
    def available(self) -> bool:
        return bool(self.base_url and self.api_key)

    def chat(self, messages: List[Dict[str, str]], temperature: float = 0.2) -> str:
        if not self.available:
            return "LLM API is not configured; using rule-based local diagnosis."
        payload = json.dumps({
            "model": self.model_name,
            "messages": messages,
            "temperature": temperature,
        }).encode("utf-8")
        request = urllib.request.Request(
            self.base_url,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=60) as response:
            data = json.loads(response.read().decode("utf-8"))
        return data["choices"][0]["message"]["content"]
