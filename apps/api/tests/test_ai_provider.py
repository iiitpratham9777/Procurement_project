from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from app.agents import ai_provider


@pytest.mark.asyncio
async def test_groq_provider_uses_groq_endpoint_and_model(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        ai_provider,
        "_settings",
        SimpleNamespace(
            ai_provider="groq",
            groq_api_key="test-groq-key",
            groq_model="llama-3.3-70b-versatile",
        ),
    )
    completion = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content="{}"))],
        usage=None,
        model="llama-3.3-70b-versatile",
    )
    client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(create=AsyncMock(return_value=completion))
        )
    )
    client_factory = Mock(return_value=client)
    monkeypatch.setattr("openai.AsyncOpenAI", client_factory)

    provider = ai_provider.get_ai_provider()
    result = await provider.generate(system="system", user="user")

    assert provider.name == "groq"
    assert result.provider == "groq"
    client_factory.assert_called_once_with(
        api_key="test-groq-key",
        base_url="https://api.groq.com/openai/v1",
    )
    assert client.chat.completions.create.await_args.kwargs["model"] == "llama-3.3-70b-versatile"


def test_groq_provider_requires_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        ai_provider,
        "_settings",
        SimpleNamespace(ai_provider="groq", groq_api_key=None),
    )

    with pytest.raises(ValueError, match="GROQ_API_KEY is required"):
        ai_provider.get_ai_provider()
