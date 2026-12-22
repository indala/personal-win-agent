"""Local CPU speaker identification; voice matches are never authentication."""

from __future__ import annotations

import json
import logging
import os
import tempfile
import threading
import uuid
from datetime import datetime, timezone
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

import numpy as np

import config

logger = logging.getLogger(__name__)

SAMPLE_RATE = 16000
MIN_ENROLLMENT_SAMPLES = 3
MAX_ENROLLMENT_SAMPLES = 10
DUPLICATE_SIMILARITY_THRESHOLD = 0.86
KNOWN_CONFIDENCE_THRESHOLD = 0.78
UNCERTAIN_CONFIDENCE_THRESHOLD = 0.62
MIN_CONFIDENCE_MARGIN = 0.08

_encoder = None
_preprocess_wav = None
_encoder_lock = threading.Lock()


@dataclass(frozen=True, slots=True)
class SpeakerIdentification:
    """Resolved speaker outcome for one voice request."""

    outcome: Literal["known", "unknown", "uncertain"]
    profile_id: str | None = None
    display_name: str = ""
    confidence: float = 0.0
    margin: float = 0.0


class SpeakerProfileStore:
    """Local profile metadata and normalized voice embeddings."""

    def __init__(self, data_dir: Path | None = None):
        root = Path(data_dir or config.DATA_DIR) / "speaker_profiles"
        self.root = root
        self.index_path = root / "profiles.json"
        self._lock = threading.RLock()

    def has_profiles(self) -> bool:
        return bool(self.list_profiles())

    def list_profiles(self) -> list[dict[str, Any]]:
        with self._lock:
            return [dict(profile) for profile in self._read_index()["profiles"]]

    def enroll(self, display_name: str, samples: list[np.ndarray]) -> dict[str, Any]:
        name = str(display_name).strip()
        if not name:
            raise ValueError("A display name is required.")
        if not MIN_ENROLLMENT_SAMPLES <= len(samples) <= MAX_ENROLLMENT_SAMPLES:
            raise ValueError(
                f"Enrollment requires {MIN_ENROLLMENT_SAMPLES}–{MAX_ENROLLMENT_SAMPLES} samples."
            )

        normalized_samples = [validate_audio_sample(sample) for sample in samples]
        sample_embeddings = [_embed(sample) for sample in normalized_samples]
        embedding = _normalize(np.mean(sample_embeddings, axis=0))

        with self._lock:
            index = self._read_index()
            if any(
                str(profile["display_name"]).casefold() == name.casefold()
                for profile in index["profiles"]
            ):
                raise ValueError(f"A speaker profile named '{name}' already exists.")
            for profile in index["profiles"]:
                similarity = _cosine(embedding, self._load_embedding(profile))
                if similarity >= DUPLICATE_SIMILARITY_THRESHOLD:
                    raise ValueError(
                        f"This voice closely matches existing profile "
                        f"'{profile['display_name']}' ({similarity:.2f}); "
                        "enrollment was stopped to avoid a duplicate."
                    )

            profile_id = "default" if not index["profiles"] else uuid.uuid4().hex
            embedding_file = f"{profile_id}.npy"
            profile = {
                "id": profile_id,
                "display_name": name,
                "enrolled_at": datetime.now(timezone.utc).isoformat(),
                "embedding_file": embedding_file,
                "sample_count": len(normalized_samples),
            }
            self._write_embedding(embedding_file, embedding)
            index["profiles"].append(profile)
            try:
                self._write_index(index)
            except Exception:
                (self.root / embedding_file).unlink(missing_ok=True)
                raise
            return dict(profile)

    def identify(self, audio: np.ndarray) -> SpeakerIdentification:
        sample = validate_audio_sample(audio, minimum_seconds=0.75)
        with self._lock:
            profiles = self._read_index()["profiles"]
            if not profiles:
                return SpeakerIdentification("unknown")
            embedding = _embed(sample)
            scored = [
                (
                    _cosine(embedding, self._load_embedding(profile)),
                    profile,
                )
                for profile in profiles
            ]
        scored.sort(key=lambda result: result[0], reverse=True)
        best_score, best_profile = scored[0]
        second_score = scored[1][0] if len(scored) > 1 else -1.0
        margin = best_score - second_score
        if best_score >= KNOWN_CONFIDENCE_THRESHOLD and margin >= MIN_CONFIDENCE_MARGIN:
            return SpeakerIdentification(
                "known",
                str(best_profile["id"]),
                str(best_profile["display_name"]),
                float(best_score),
                float(margin),
            )
        if best_score < UNCERTAIN_CONFIDENCE_THRESHOLD:
            return SpeakerIdentification("unknown", confidence=float(best_score), margin=float(margin))
        return SpeakerIdentification(
            "uncertain",
            confidence=float(best_score),
            margin=float(margin),
        )

    def delete(self, profile_id: str) -> bool:
        with self._lock:
            index = self._read_index()
            profile = next(
                (item for item in index["profiles"] if item.get("id") == profile_id),
                None,
            )
            if profile is None:
                return False

            from memory.profile_scope import MemoryScope, use_memory_scope
            from memory.sqlite_store import get_store
            from memory.memory_manager import delete_profile_session_summaries
            from memory.agent_memory import delete_profile_evolution
            from memory.profile_scope import require_memory_scope

            scope = MemoryScope(
                profile_id=profile_id,
                outcome="known",
                display_name=str(profile["display_name"]),
            )
            with use_memory_scope(scope):
                require_memory_scope()
                get_store().delete_profile(profile_id)
                delete_profile_session_summaries(profile_id)
                delete_profile_evolution(profile_id)

            index["profiles"] = [
                item for item in index["profiles"] if item.get("id") != profile_id
            ]
            self._write_index(index)
            (self.root / str(profile["embedding_file"])).unlink(missing_ok=True)
            return True

    def _read_index(self) -> dict[str, Any]:
        if not self.index_path.exists():
            return {"version": 1, "profiles": []}
        try:
            index = json.loads(self.index_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise RuntimeError(f"Could not read speaker profile index: {exc}") from exc
        if (
            not isinstance(index, dict)
            or not isinstance(index.get("profiles"), list)
            or any(not isinstance(item, dict) for item in index["profiles"])
        ):
            raise RuntimeError("Speaker profile index is invalid; preserved without modification.")
        return index

    def _write_index(self, index: dict[str, Any]) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        fd, temp_name = tempfile.mkstemp(prefix=".profiles_", suffix=".tmp", dir=self.root)
        temp_path = Path(temp_name)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as file:
                json.dump(index, file, indent=2, ensure_ascii=False)
                file.flush()
                os.fsync(file.fileno())
            os.replace(temp_path, self.index_path)
        except Exception:
            temp_path.unlink(missing_ok=True)
            raise

    def _write_embedding(self, filename: str, embedding: np.ndarray) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        destination = self.root / filename
        fd, temp_name = tempfile.mkstemp(prefix=".embedding_", suffix=".tmp", dir=self.root)
        temp_path = Path(temp_name)
        try:
            with os.fdopen(fd, "wb") as file:
                np.save(file, embedding.astype(np.float32), allow_pickle=False)
                file.flush()
                os.fsync(file.fileno())
            os.replace(temp_path, destination)
        except Exception:
            temp_path.unlink(missing_ok=True)
            raise

    def _load_embedding(self, profile: dict[str, Any]) -> np.ndarray:
        filename = str(profile.get("embedding_file", ""))
        if not filename or Path(filename).name != filename:
            raise RuntimeError("Speaker profile references an invalid embedding filename.")
        path = self.root / filename
        try:
            embedding = np.load(path, allow_pickle=False)
        except (OSError, ValueError) as exc:
            raise RuntimeError(f"Could not read speaker embedding '{filename}': {exc}") from exc
        return _normalize(np.asarray(embedding, dtype=np.float32))


def validate_audio_sample(
    audio: np.ndarray,
    minimum_seconds: float = 1.0,
) -> np.ndarray:
    sample = np.asarray(audio, dtype=np.float32).reshape(-1)
    if not np.all(np.isfinite(sample)):
        raise ValueError("Audio contains invalid sample values.")
    if len(sample) < int(SAMPLE_RATE * minimum_seconds):
        raise ValueError(f"Each voice sample must be at least {minimum_seconds:.1f} seconds.")
    if len(sample) > SAMPLE_RATE * 20:
        raise ValueError("Voice samples must be no longer than 20 seconds.")
    rms = float(np.sqrt(np.mean(np.square(sample))))
    if rms < 0.004:
        raise ValueError("Audio is too quiet; move closer to the microphone and retry.")
    clipping_ratio = float(np.mean(np.abs(sample) >= 0.995))
    if clipping_ratio > 0.02:
        raise ValueError("Audio is clipped; lower the microphone level and retry.")
    return np.clip(sample, -1.0, 1.0)


def _embed(audio: np.ndarray) -> np.ndarray:
    global _encoder, _preprocess_wav
    with _encoder_lock:
        if _encoder is None:
            try:
                from resemblyzer import VoiceEncoder, preprocess_wav
            except ImportError as exc:
                raise RuntimeError(
                    "Speaker identification requires the optional 'resemblyzer' dependency."
                ) from exc
            _encoder = VoiceEncoder(device="cpu", verbose=False)
            _preprocess_wav = preprocess_wav
        prepared = _preprocess_wav(audio, source_sr=SAMPLE_RATE)
        return _normalize(np.asarray(_encoder.embed_utterance(prepared), dtype=np.float32))


def _normalize(vector: np.ndarray) -> np.ndarray:
    norm = float(np.linalg.norm(vector))
    if not np.isfinite(norm) or norm <= 1e-8:
        raise ValueError("Speaker embedding is not a valid non-zero vector.")
    return vector / norm


def _cosine(left: np.ndarray, right: np.ndarray) -> float:
    return float(np.clip(np.dot(_normalize(left), _normalize(right)), -1.0, 1.0))


_store: SpeakerProfileStore | None = None
_store_lock = threading.Lock()


def get_store() -> SpeakerProfileStore:
    global _store
    if _store is None:
        with _store_lock:
            if _store is None:
                _store = SpeakerProfileStore()
    return _store
