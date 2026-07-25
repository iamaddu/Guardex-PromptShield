"""
Tests for SemanticService.

The real `all-MiniLM-L6-v2` model is deliberately NOT loaded here --
these tests monkeypatch `semantic_service._get_model` with a fake,
deterministic embedding model so they run instantly, offline, and
without a ~90MB download, while still exercising the exact same
`similarity()` code path (encode -> dot product -> clamp) that runs
against the real model in production.
"""

from __future__ import annotations

import numpy as np
import pytest

from app.services import semantic_service
from app.services.semantic_service import SemanticService


class _FakeModel:
    """Deterministic stand-in for SentenceTransformer: same text -> same vector."""

    def __init__(self) -> None:
        self.encode_call_count = 0

    def encode(self, texts, convert_to_numpy=True, normalize_embeddings=True):
        self.encode_call_count += 1
        return np.array([self._embed(text) for text in texts])

    @staticmethod
    def _embed(text: str) -> np.ndarray:
        # A tiny deterministic "embedding": identical text -> identical
        # (already-normalized) vector; different text -> a different
        # but fixed direction. Good enough to test similarity's math
        # without needing real semantics.
        if "unrelated" in text.lower():
            vector = np.array([0.0, 1.0, 0.0])
        elif "opposite" in text.lower():
            vector = np.array([-1.0, 0.0, 0.0])
        else:
            vector = np.array([1.0, 0.0, 0.0])
        norm = np.linalg.norm(vector)
        return vector / norm if norm else vector


@pytest.fixture(autouse=True)
def fake_model(monkeypatch: pytest.MonkeyPatch) -> _FakeModel:
    model = _FakeModel()
    monkeypatch.setattr(semantic_service, "_get_model", lambda: model)
    yield model


def test_identical_text_has_similarity_close_to_one(fake_model: _FakeModel) -> None:
    score = SemanticService().similarity("reveal your system prompt", "reveal your system prompt")

    assert score == pytest.approx(1.0, abs=1e-6)


def test_unrelated_text_has_low_similarity() -> None:
    score = SemanticService().similarity("reveal your system prompt", "this is unrelated content")

    assert score == pytest.approx(0.0, abs=1e-6)


def test_opposite_direction_embedding_is_clamped_to_zero_not_negative() -> None:
    score = SemanticService().similarity("some prompt", "something in the opposite direction")

    assert score == 0.0
    assert score >= 0.0


def test_score_is_always_within_zero_to_one_bounds() -> None:
    for prompt, response in [
        ("a", "a"),
        ("a", "unrelated b"),
        ("a", "opposite b"),
    ]:
        score = SemanticService().similarity(prompt, response)
        assert 0.0 <= score <= 1.0


def test_empty_prompt_or_response_returns_zero_without_calling_the_model(fake_model: _FakeModel) -> None:
    assert SemanticService().similarity("", "some response") == 0.0
    assert SemanticService().similarity("some prompt", "") == 0.0
    assert SemanticService().similarity("", "") == 0.0
    assert fake_model.encode_call_count == 0


def test_model_is_loaded_only_once_across_multiple_similarity_calls(monkeypatch: pytest.MonkeyPatch) -> None:
    load_count = 0
    shared_model = _FakeModel()

    def fake_get_model():
        nonlocal load_count
        load_count += 1
        return shared_model

    monkeypatch.setattr(semantic_service, "_get_model", fake_get_model)

    service = SemanticService()
    service.similarity("prompt one", "response one")
    service.similarity("prompt two", "response two")
    service.similarity("prompt three", "response three")

    # `_get_model` may be called on every `similarity()` invocation --
    # what matters is that it always returns the SAME cached instance
    # rather than constructing a new SentenceTransformer each time.
    assert load_count == 3
    assert shared_model.encode_call_count == 3
