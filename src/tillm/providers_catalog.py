"""Combined provider catalog extending built-in specs with local gateways."""

from __future__ import annotations

from tillm.providers_registry import _PROVIDERS as _BUILTIN_PROVIDERS
from tillm.providers_types import ProviderSpec, UnknownProviderError

_LOCAL_GATEWAY_PROVIDERS: tuple[ProviderSpec, ...] = (
    ProviderSpec(
        "oqllm",
        "OQLLM Proxy (local gateway)",
        "local",
        "OQLLM_API_KEY",
        docs_url="https://oqllm.com/docs",
        openai_base_url="http://127.0.0.1:11437/v1",
        probe_models=("deepseek-v4.1-flash-1017", "d1:2b"),
        default_model="deepseek-v4.1-flash-1017",
        aliases=("oqllm-proxy",),
        models=(
            "deepseek-v4.1-flash-1017",
            "deepseek-v4-pro",
            "d1:2b",
            "d1-omni:2b",
            "glm-5.3",
            "gemini-3.8-flash",
        ),
        notes=(
            "Local OQLLM proxy; routes to OpenRouter DeepSeek-1017, SubLLM, "
            "and Liquid d1:2b (d1-omni:2b for audio/voice)."
        ),
    ),
)

_PROVIDERS: tuple[ProviderSpec, ...] = _BUILTIN_PROVIDERS + _LOCAL_GATEWAY_PROVIDERS


def normalize_provider_id(raw: str) -> str:
    """Resolve a provider id or alias to its canonical provider identifier."""
    token = (raw or "").strip().lower()
    for spec in _PROVIDERS:
        if token == spec.id or token in spec.aliases:
            return spec.id
    return token


def get_provider_spec(provider_id: str) -> ProviderSpec:
    """Return the ProviderSpec for a canonical id or alias, raising on unknown."""
    normalized = normalize_provider_id(provider_id)
    for spec in _PROVIDERS:
        if spec.id == normalized:
            return spec
    known = ", ".join(s.id for s in _PROVIDERS)
    raise UnknownProviderError(f"unknown provider {provider_id!r} (known: {known})")


def iter_provider_specs() -> tuple[ProviderSpec, ...]:
    """Return all registered built-in and local gateway provider specs."""
    return _PROVIDERS
