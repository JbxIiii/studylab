"""Les clés API ne doivent jamais sortir du backend."""

from __future__ import annotations

import io
import logging

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.logging import SecretMaskingFilter, configure_logging

FAKE_KEY = "sk-ant-test-NE-DOIT-JAMAIS-SORTIR-1234567890"


@pytest.fixture
def with_fake_key(monkeypatch: pytest.MonkeyPatch) -> str:
    monkeypatch.setenv("ANTHROPIC_API_KEY", FAKE_KEY)
    get_settings.cache_clear()
    return FAKE_KEY


def test_key_is_loaded_but_hidden_in_repr(with_fake_key: str) -> None:
    settings = get_settings()
    assert settings.anthropic_api_key is not None
    assert settings.anthropic_api_key.get_secret_value() == with_fake_key
    assert with_fake_key not in repr(settings)
    assert with_fake_key not in str(settings.model_dump())


def test_key_never_appears_in_api_responses(with_fake_key: str) -> None:
    from app.main import create_app

    with TestClient(create_app()) as client:
        for path in ("/api/v1/health", "/openapi.json", "/api/v1/nexiste-pas"):
            assert with_fake_key not in client.get(path).text


def test_logs_mask_secrets() -> None:
    stream = io.StringIO()
    logger = logging.getLogger("studylab.test.secrets")
    handler = logging.StreamHandler(stream)
    logger.addHandler(handler)
    try:
        configure_logging([FAKE_KEY])
        logger.warning("appel refusé avec la clé %s", FAKE_KEY)
    finally:
        logger.removeHandler(handler)
    output = stream.getvalue()
    assert FAKE_KEY not in output
    assert "***" in output


def test_longest_secret_is_masked_first() -> None:
    masking = SecretMaskingFilter(["abc", "abcdef"])
    assert masking.mask("x abcdef y abc") == "x *** y ***"


def test_empty_key_in_env_means_no_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "   ")
    get_settings.cache_clear()
    assert get_settings().openai_api_key is None
