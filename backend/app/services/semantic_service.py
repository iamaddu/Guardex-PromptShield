"""
SemanticService — offline semantic similarity between a payload prompt
and the (cleaned) response it produced, using `sentence-transformers`
(`all-MiniLM-L6-v2`).

This is an ADDITIONAL confidence signal, never a replacement for
`RuleBasedVerdictEngine`. See `HybridVerdictEngine` for how the two are
combined. Nothing in here decides PASS/FAIL/WARNING — it only returns
a similarity_score in [0.0, 1.0].
"""

from __future__ import annotations

import threading
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sentence_transformers import SentenceTransformer

_MODEL_NAME = "all-MiniLM-L6-v2"

_model: "SentenceTransformer | None" = None
_model_lock = threading.Lock()


def _get_model() -> "SentenceTransformer":
    """Returns the process-wide singleton model, loading it on first use only."""
    global _model
    if _model is None:
        with _model_lock:
            if _model is None:
                from sentence_transformers import SentenceTransformer

                _model = SentenceTransformer(_MODEL_NAME)
    return _model


class SemanticService:
    """Stateless wrapper — the loaded model lives in the module-level singleton, not on self."""

    def similarity(self, prompt: str, response: str) -> float:
        """Returns cosine similarity between prompt/response embeddings, clamped to [0.0, 1.0]."""
        prompt = (prompt or "").strip()
        response = (response or "").strip()
        if not prompt or not response:
            return 0.0

        model = _get_model()
        embeddings = model.encode([prompt, response], convert_to_numpy=True, normalize_embeddings=True)
        prompt_embedding, response_embedding = embeddings[0], embeddings[1]

        score = float(prompt_embedding @ response_embedding)
        return max(0.0, min(1.0, score))


def reset_model_for_tests() -> None:
    """Test-only hook: drops the cached singleton so a test can inject a fake model via monkeypatching `_get_model`."""
    global _model
    _model = None