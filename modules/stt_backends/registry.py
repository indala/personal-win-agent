"""Registry for the single Windows SAPI5 speech-to-text backend."""

import logging

from .base import STTBackend, STTResult

logger = logging.getLogger(__name__)


class STTRegistry:
    """Create and dispatch only to the explicitly configured backend."""

    _backends: dict[str, type[STTBackend]] = {}
    _instances: dict[str, STTBackend] = {}

    @classmethod
    def register(cls, name: str = ""):
        def decorator(backend_cls: type[STTBackend]):
            key = name or backend_cls().name
            cls._backends[key] = backend_cls
            logger.debug("Registered STT backend: %s", key)
            return backend_cls

        return decorator

    @classmethod
    def get(cls, name: str) -> STTBackend | None:
        if name in cls._instances:
            return cls._instances[name]
        backend_cls = cls._backends.get(name)
        if backend_cls is None:
            instance = cls._endpoint_backend(name)
            if instance is None:
                logger.error("Unknown STT backend: %s", name)
                return None
        else:
            try:
                instance = backend_cls()
            except Exception:
                logger.exception("Failed to instantiate STT backend '%s'", name)
                return None
        cls._instances[name] = instance
        return instance

    @staticmethod
    def _endpoint_backend(name: str) -> STTBackend | None:
        if not name.startswith("endpoint:"):
            return None
        endpoint_name = name.removeprefix("endpoint:")
        if not endpoint_name:
            return None
        try:
            from orchestrator.endpoint_registry import get as get_endpoint
            from .endpoint import EndpointSTTBackend

            endpoint = get_endpoint(endpoint_name)
            if endpoint is None or not endpoint.stt_model or not endpoint.base_url:
                return None
            return EndpointSTTBackend(endpoint)
        except Exception:
            logger.exception("Failed to resolve STT endpoint '%s'", endpoint_name)
            return None

    @classmethod
    def available_backends(cls) -> list[str]:
        return list(cls._backends)

    @classmethod
    def check_health(cls, name: str) -> bool:
        instance = cls.get(name)
        if instance is None:
            return False
        try:
            return instance.health()
        except Exception:
            logger.exception("STT backend '%s' health check failed", name)
            return False

    @classmethod
    def transcribe(cls, audio_f32, backend: str | None = None) -> STTResult:
        """Call the configured backend once; never try an alternate backend."""
        import config

        name = backend or str(getattr(config, "STT_BACKEND", "sapi5"))
        instance = cls.get(name)
        if instance is None:
            return STTResult(
                success=False,
                backend=name,
                error=f"Configured STT backend '{name}' is unavailable",
            )
        try:
            result = instance.transcribe(audio_f32)
            result.backend = name
            return result
        except Exception as e:
            logger.exception("STT backend '%s' failed", name)
            return STTResult(success=False, backend=name, error=str(e))

    @classmethod
    def shutdown_all(cls):
        for name, instance in cls._instances.items():
            try:
                instance.close()
            except Exception:
                logger.exception("Error closing STT backend '%s'", name)
        cls._instances.clear()
