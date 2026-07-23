"""
Provider-agnostic AI client.

OpenAI, Anthropic, Groq (free-tier, OpenAI-compatible), and a local Mock
provider are all wrapped behind a single `complete_json` / `complete_text`
interface, so the rest of the app (scenario generator, AI employee chat,
evaluation engine) never needs to know which provider is active. Switch
providers per-request via `provider` param, or globally via
settings.AI_PROVIDER_DEFAULT.
"""
import json
import os
import random
from abc import ABC, abstractmethod
from typing import Any

from anthropic import Anthropic
from openai import OpenAI

from app.core.config import settings


class AIProviderError(Exception):
    pass


class BaseAIProvider(ABC):
    @abstractmethod
    def complete_text(self, system_prompt: str, user_prompt: str, max_tokens: int = 1000) -> str:
        ...

    def complete_json(self, system_prompt: str, user_prompt: str, max_tokens: int = 1500) -> dict[str, Any]:
        """Ask the model to respond with strict JSON, then parse it."""
        json_instruction = (
            "\n\nCRITICAL: Respond ONLY with valid minified JSON. No markdown code fences, "
            "no preamble, no explanation. Just the raw JSON object."
        )
        raw = self.complete_text(system_prompt + json_instruction, user_prompt, max_tokens)
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`")
            if cleaned.lower().startswith("json"):
                cleaned = cleaned[4:]
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise AIProviderError(f"Model did not return valid JSON: {exc}\nRaw: {raw[:500]}") from exc


class OpenAIProvider(BaseAIProvider):
    def __init__(self):
        self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = settings.OPENAI_MODEL

    def complete_text(self, system_prompt: str, user_prompt: str, max_tokens: int = 1000) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        return response.choices[0].message.content or ""


class AnthropicProvider(BaseAIProvider):
    def __init__(self):
        self.client = Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        self.model = settings.ANTHROPIC_MODEL

    def complete_text(self, system_prompt: str, user_prompt: str, max_tokens: int = 1000) -> str:
        response = self.client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )
        text_blocks = [block.text for block in response.content if block.type == "text"]
        return "".join(text_blocks)


class GroqProvider(BaseAIProvider):
    """
    Groq offers a free tier (no card required) and its API is OpenAI-compatible,
    so we just reuse the OpenAI SDK pointed at Groq's base_url.

    Get a free key at: https://console.groq.com/keys
    Then set in backend/.env:
        AI_PROVIDER_DEFAULT=groq
        GROQ_API_KEY=gsk_...
        GROQ_MODEL=llama-3.3-70b-versatile   (or another free Groq model)
    """

    def __init__(self):
        api_key = os.environ.get("GROQ_API_KEY", "")
        if not api_key:
            raise AIProviderError(
                "GROQ_API_KEY is not set. Get a free key at https://console.groq.com/keys "
                "and add GROQ_API_KEY=... to backend/.env"
            )
        self.client = OpenAI(api_key=api_key, base_url="https://api.groq.com/openai/v1")
        self.model = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")

    def complete_text(self, system_prompt: str, user_prompt: str, max_tokens: int = 1000) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        return response.choices[0].message.content or ""


class MockProvider(BaseAIProvider):
    """
    Zero-cost, zero-network provider for testing the app shell end-to-end
    without any API key. Returns canned-but-varied JSON based on keywords
    found in the prompt, so scenario generation, chat, terminal, and
    evaluation all get *something* plausible back instead of a real call.

    Enable with, in backend/.env:
        AI_PROVIDER_DEFAULT=mock

    NOTE: This is a best-effort guess at your schemas based on the README.
    If a particular endpoint still errors with "Model did not return valid
    JSON" or a Pydantic validation error, share that service file (e.g.
    app/services/scenario_generator.py) and the mock output can be corrected
    to match your exact expected fields exactly.
    """

    def complete_text(self, system_prompt: str, user_prompt: str, max_tokens: int = 1000) -> str:
        combined = f"{system_prompt}\n{user_prompt}".lower()

        if "terminal" in combined or "command" in combined or "shell" in combined:
            return json.dumps(self._mock_terminal_output())
        if "evaluat" in combined or "score" in combined or "grade" in combined:
            return json.dumps(self._mock_evaluation())
        if "chat" in combined or "employee" in combined or "roleplay" in combined:
            return self._mock_chat_reply()
        # default: assume scenario/ticket generation
        return json.dumps(self._mock_scenario())

    def _mock_scenario(self) -> dict[str, Any]:
        return {
            "title": "Employee cannot connect to office Wi-Fi",
            "description": (
                "An employee reports their laptop can see the office Wi-Fi network but "
                "fails to connect, showing 'Cannot connect to this network'."
            ),
            "root_cause": "Saved Wi-Fi profile has an outdated/incorrect security key stored locally.",
            "department": "Sales",
            "company": "Acme Corp",
            "os": "Windows 11",
            "difficulty": "easy",
            "priority": "P3_medium",
            "ideal_steps": [
                "Ask the user to forget the saved network",
                "Reconnect and re-enter the current Wi-Fi password",
                "Confirm connectivity with a ping test",
            ],
            "employee_name": "Jordan Lee",
            "employee_personality": "Slightly impatient but cooperative",
        }

    def _mock_chat_reply(self) -> str:
        replies = [
            "Hi, thanks for looking into this. My laptop still shows the Wi-Fi icon with an X on it.",
            "I already tried restarting, still not connecting.",
            "Oh interesting, I didn't know you could forget a network. Let me try that.",
            "That worked! I'm connected now, thank you.",
        ]
        return random.choice(replies)

    def _mock_terminal_output(self) -> dict[str, Any]:
        return {
            "output": (
                "Pinging 8.8.8.8 with 32 bytes of data:\n"
                "Request timed out.\n"
                "Request timed out.\n\n"
                "Ping statistics for 8.8.8.8:\n"
                "    Packets: Sent = 2, Received = 0, Lost = 2 (100% loss)"
            )
        }

    def _mock_evaluation(self) -> dict[str, Any]:
        return {
            "problem_solving_score": 8,
            "communication_score": 7,
            "technical_score": 8,
            "customer_satisfaction_score": 9,
            "overall_score": 8,
            "feedback": (
                "Good diagnostic approach — you correctly identified the stale Wi-Fi profile "
                "and confirmed the fix with a connectivity test. Consider explaining each step "
                "to the user a bit more proactively next time."
            ),
            "xp_awarded": 50,
            "coins_awarded": 20,
        }


_PROVIDERS: dict[str, type[BaseAIProvider]] = {
    "openai": OpenAIProvider,
    "anthropic": AnthropicProvider,
    "groq": GroqProvider,
    "mock": MockProvider,
}


def get_ai_provider(provider_name: str | None = None) -> BaseAIProvider:
    name = (provider_name or settings.AI_PROVIDER_DEFAULT).lower()
    provider_cls = _PROVIDERS.get(name)
    if not provider_cls:
        raise AIProviderError(f"Unknown AI provider '{name}'. Valid options: {list(_PROVIDERS.keys())}")
    return provider_cls()