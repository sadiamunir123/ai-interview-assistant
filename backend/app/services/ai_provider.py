"""
Pluggable LLM provider layer.

Both Gemini and Claude are supported behind the same interface (`AIProvider`),
selected at runtime via the AI_PROVIDER env var. Every other service
(question generation, evaluation, resume parsing, reports) talks only to
`get_ai_provider()` — swapping providers never touches business logic.
"""
import json
import re
from abc import ABC, abstractmethod

from app.core.config import get_settings

settings = get_settings()


class AIProvider(ABC):
    @abstractmethod
    def generate_text(self, system_prompt: str, user_prompt: str, max_tokens: int = 1024) -> str:
        ...

    def generate_json(self, system_prompt: str, user_prompt: str, max_tokens: int = 1024) -> dict:
        """Ask the model for JSON and parse it defensively (models sometimes wrap in ```json fences)."""
        strict_system = (
            system_prompt
            + "\n\nRespond with ONLY valid JSON. No markdown fences, no preamble, no explanation."
        )
        raw = self.generate_text(strict_system, user_prompt, max_tokens=max_tokens)
        cleaned = re.sub(r"^```(json)?|```$", "", raw.strip(), flags=re.MULTILINE).strip()
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            # Last resort: grab the first {...} block
            match = re.search(r"\{.*\}", cleaned, re.DOTALL)
            if match:
                return json.loads(match.group(0))
            raise


class AIProviderConfigError(RuntimeError):
    """Raised when the selected AI provider is missing required configuration (e.g. no API key)
    or fails to initialize. Caught by a global FastAPI exception handler (see app/main.py) and
    turned into a clean 503 response instead of a raw 500."""


class GeminiProvider(AIProvider):
    def __init__(self):
        if not settings.GEMINI_API_KEY:
            raise AIProviderConfigError(
                "GEMINI_API_KEY is not set. Add it to your .env file, or switch AI_PROVIDER to 'claude'."
            )
        try:
            import google.generativeai as genai
        except ModuleNotFoundError as e:
            raise AIProviderConfigError(
                "The 'google-generativeai' package is not installed. Run "
                "`pip install -r requirements.txt` to install all AI/ML dependencies."
            ) from e

        genai.configure(api_key=settings.GEMINI_API_KEY)
        self._genai = genai
        self._model_name = settings.GEMINI_MODEL

    def generate_text(self, system_prompt: str, user_prompt: str, max_tokens: int = 1024) -> str:
        model = self._genai.GenerativeModel(self._model_name, system_instruction=system_prompt)
        response = model.generate_content(
            user_prompt,
            generation_config={"max_output_tokens": max_tokens, "temperature": 0.6},
        )
        return response.text or ""


class ClaudeProvider(AIProvider):
    def __init__(self):
        if not settings.ANTHROPIC_API_KEY:
            raise AIProviderConfigError(
                "ANTHROPIC_API_KEY is not set. Add it to your .env file, or switch AI_PROVIDER to 'gemini'."
            )
        try:
            import anthropic
        except ModuleNotFoundError as e:
            raise AIProviderConfigError(
                "The 'anthropic' package is not installed. Run "
                "`pip install -r requirements.txt` to install all AI/ML dependencies."
            ) from e

        self._client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        self._model_name = settings.ANTHROPIC_MODEL

    def generate_text(self, system_prompt: str, user_prompt: str, max_tokens: int = 1024) -> str:
        response = self._client.messages.create(
            model=self._model_name,
            max_tokens=max_tokens,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )
        return "".join(block.text for block in response.content if block.type == "text")


_provider_cache: dict[str, AIProvider] = {}


def get_ai_provider(name: str | None = None) -> AIProvider:
    """Returns a cached provider instance. Pass `name` to override the configured default
    (e.g. letting a candidate pick Gemini or Claude per-interview in the UI)."""
    provider_name = name or settings.AI_PROVIDER
    if provider_name not in _provider_cache:
        if provider_name == "gemini":
            _provider_cache[provider_name] = GeminiProvider()
        elif provider_name == "claude":
            _provider_cache[provider_name] = ClaudeProvider()
        else:
            raise ValueError(f"Unknown AI provider: {provider_name}")
    return _provider_cache[provider_name]
