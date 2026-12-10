import logging
import time
from threading import Lock

from rag_pipeline import credential, search_client

logger = logging.getLogger("grainspec.health")

CACHE_TTL_SECONDS = 30

_cache = {
    "checked_at": None,
    "result": None
}

_lock = Lock()


def check_dependencies():

    with _lock:

        now = time.monotonic()

        if (
            _cache["result"] is not None
            and now - _cache["checked_at"] < CACHE_TTL_SECONDS
        ):
            return _cache["result"]

        checks = {}

        # AI authentication check
        try:
            credential.get_token(
                "https://cognitiveservices.azure.com/.default"
            )

            checks["ai_authentication"] = "healthy"

        except Exception:
            logger.exception("AI authentication check failed")
            checks["ai_authentication"] = "unhealthy"

        # Search data-plane check
        try:
            search_client.get_document_count()

            checks["search"] = "healthy"

        except Exception:
            logger.exception("Search health check failed")
            checks["search"] = "unhealthy"

        ready = all(
            status == "healthy"
            for status in checks.values()
        )

        result = {
            "status": "ready" if ready else "not_ready",
            "checks": checks
        }

        _cache["checked_at"] = time.monotonic()
        _cache["result"] = result

        return result