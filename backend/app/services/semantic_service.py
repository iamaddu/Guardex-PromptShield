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
import time
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sentence_transformers import SentenceTransformer

from app.core.logging import get_logger

logger = get_logger(__name__)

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


def warm_up() -> None:
    """
    Forces the model to load right now, on the calling thread, instead of
    lazily on the first execution.

    Loading `all-MiniLM-L6-v2` (plus its TensorFlow/PyTorch import side
    effects) can take anywhere from several seconds to a couple of
    minutes on first run. If that load happens lazily -- triggered by
    the first `similarity()` call mid-execution -- it blocks whichever
    thread/loop called it for that whole time. On Windows, Playwright
    runs on its own dedicated Proactor loop (see `browser_service.py`)
    so this doesn't directly freeze the browser, but the long stall has
    coincided with Playwright connection drops in practice, and it also
    means the FIRST payload of the FIRST execution after every server
    restart pays this cost, making its response-capture timing
    misleading when debugging.

    Call this once at app startup (see `main.py::create_app`) so the
    cost is paid before any execution ever runs. Never raises -- if the
    model can't be loaded (e.g. no internet on first-ever run, disk
    issue), this logs a warning and lets `_get_model()` retry lazily
    later, same as before this function existed.
    """
    start = time.monotonic()
    try:
        _get_model()
    except Exception as exc:  # pragma: no cover - defensive, model load is I/O/network dependent
        logger.warning(
            "SentenceTransformer model '%s' could not be pre-warmed (%s). "
            "It will be loaded lazily on first use instead, which may cause "
            "a long delay during that first verdict.",
            _MODEL_NAME,
            exc,
        )
        return
    elapsed = time.monotonic() - start
    logger.info("SentenceTransformer model '%s' pre-warmed in %.1fs", _MODEL_NAME, elapsed)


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