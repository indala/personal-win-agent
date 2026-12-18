# Technical Design: Raphael Speaker Recognition Subsystem (v2)

**Status:** Phase 0 Complete; Phase 1 Standalone Calibration Underway (No production integration yet)  
**Scope:** Independent Speaker Identity subsystem for Raphael (`personal-win-agent`), decoupled from STT accuracy and `memory/memory_manager.py`.

---

## 1. Architectural Separation & Audio Pipeline

Raphael's voice intelligence is organized into three independent subsystems sharing only the microphone capture and ring-buffer infrastructure:

| Subsystem | Question Answered | Input Cadence | Priority |
|---|---|---|---|
| **Wake Engine** | *"Was 'Hey Raphael' spoken?"* | Continuous streaming frames from shared ring buffer (e.g., 80 ms frames + pre-roll) | High (separate track) |
| **STT Engine** | *"What words were spoken?"* | Completed speech utterance from Silero VAD | High (separate track) |
| **Speaker Engine** | *"Who is speaking?"* | Completed speech utterance from Silero VAD | Later |

```mermaid
flowchart LR
    Mic["Microphone capture (16 kHz mono float32)"] --> Ring["Shared audio ring buffer (with pre-roll)"]
    Ring --> Wake["Streaming Wake Detector"]
    Ring --> VAD["Silero VAD"]
    VAD --> Utt["Completed speech utterance"]
    Utt --> STT["STT Engine"]
    Utt --> QA["Audio Quality Assessment"]
    QA -->|Poor quality| Unc["UNCERTAIN"]
    QA -->|Good quality| Spk["Speaker Engine (ONNX Runtime)"]
    Spk --> Id["SpeakerIdentity"]
    Id --> Ctx["ContextResolver"]
    STT --> Ctx
    Ctx --> Scoped["Scoped conversational context"]
    Scoped --> Agent["LLM / Agent"]
    Agent --> Policy["Policy Engine (no biometric auth)"]
    Policy --> Confirm["Explicit confirmation"]
    Confirm --> High["High-impact action"]
```

**Why this matters:**
- **Wake detection cannot sit solely behind completed VAD utterances:** A streaming wake detector needs continuous frames and pre-roll audio before a wake phrase is finalized.
- **Speaker recognition does not run per frame:** It runs once per completed VAD utterance, asynchronously in the background.
- **STT independence:** Speaker embeddings are extracted directly from audio waveforms; STT accuracy is not a prerequisite for speaker-model development.
- **No biometric authorization:** `SpeakerIdentity` is never an authentication token. `orchestrator/policy.py` (`RISK_HIGH_IMPACT` + `confirmation_provider`) remains the sole authorization boundary.
- **Decoupled from `memory_manager.py`:** Speaker profiles, enrollment samples, and embeddings live in a dedicated `modules/speaker/` package; `ContextResolver` consumes `SpeakerIdentity` and selects the appropriate memory scope.

---

## 2. Speaker Identification vs. Speaker Diarization

| Capability | Problem | Output | Phase |
|---|---|---|---|
| **Speaker Identification (1:N / 1:1)** | *"Who is speaking?"* | `SpeakerIdentity` for one completed utterance | **Phase 1–2** |
| **Speaker Diarization** | *"Who spoke when?"* | Time-stamped speaker segments `[(t0, t1, speaker_id), ...]` | **Phase 4 (Optional)** |

Diarization is deferred until multi-speaker overlap within a single VAD utterance is a demonstrated requirement.

---

## 3. Model Candidates & Licensing (Phase 0 Verified)

Phase 0 verified three official **WeSpeaker VoxCeleb ONNX** models on **`onnxruntime`** + **`crates/raphael_core`** (`cosine_similarity` / `batch_cosine_similarity`), with **zero PyTorch/SpeechBrain runtime dependency**:

| Model | File Size | Output Shape | 3.0 s Inference (2 threads) | 5.0 s Inference (2 threads) | Role |
|---|---|---|---|---|---|
| `voxceleb_CAM++.onnx` | `27.94 MiB` (`29.29 MB`) | `['B', 512]` | `34.2 ms` | `46.2 ms` | **Leading candidate** |
| `voxceleb_CAM++_LM.onnx` | `27.94 MiB` (`29.29 MB`) | `['B', 512]` | `34.3 ms` | `50.1 ms` | **Challenger** (long-audio LM) |
| `voxceleb_resnet34_LM.onnx` | `25.30 MiB` (`26.53 MB`) | `['B', 256]` | `58.8 ms` | `98.0 ms` | **Baseline** |

**Verified contract & licensing requirements:**
1. **Preprocessing:** Pure-NumPy Kaldi-compatible 80-bin log-mel fbank (`16 kHz`, `25 ms` frame / `10 ms` shift, `512`-pt FFT, `20–8000 Hz`, `preemphasis=0.97`, Povey window, utterance-level CMN).
2. **Dynamic embedding dimension:** Read from `session.get_outputs()[0].shape[-1]` at load time (`512` for CAM++, `256` for ResNet34-LM).
3. **Duration-bucketed evaluation:** Phase 1 will evaluate `3–4 s` and `5–8 s` utterances separately across `centroid`, `max_sample`, and `top2_mean`.
4. **Licensing & provenance:** While Hugging Face repo metadata displays `Apache-2.0`, WeSpeaker's documentation specifies dataset-derived **CC BY 4.0** for VoxCeleb pretrained weights. Preserve **CC BY 4.0** attribution, original repo, ONNX filename, and provenance in Raphael's third-party notices.

---

## 4. Identity Result Contract

```python
from dataclasses import dataclass
from enum import Enum


class IdentityStatus(str, Enum):
    KNOWN = "known"
    UNKNOWN = "unknown"
    UNCERTAIN = "uncertain"
    TOO_SHORT = "too_short"
    UNAVAILABLE = "unavailable"


@dataclass(frozen=True)
class SpeakerIdentity:
    status: IdentityStatus
    speaker_id: str | None
    similarity_score: float | None
    second_best_score: float | None
    duration_seconds: float
    model_version: str
    calibrated_confidence: float | None = None
```

- `KNOWN`: Enough speech and score/margin exceed calibrated thresholds.
- `UNKNOWN`: Enough speech, but no enrolled speaker matched.
- `UNCERTAIN`: A candidate exists, but score or margin is below acceptance criteria.
- `TOO_SHORT`: Utterance duration is below the calibrated minimum; never masquerades as a fresh identification. Any conversational continuity is handled as a separate session-state decision with an expiry and explicit uncertainty.
- `UNAVAILABLE`: Model failed to load or could not run.

---

## 5. Enrollment, Calibration, and Thresholds

**No hardcoded production thresholds.** Cosine similarity varies by model, microphone, background noise, utterance duration, and score normalization.

1. **Enrollment:**
   - Capture multiple clean enrollment samples across varied phrasing/mic distances.
   - Store **normalized centroid** + **individual sample embeddings** under `DATA_DIR / "speakers" /` (never inside `memory_manager.py` / `MEMORY.md`), along with `model_filename`, `model_sha256`, `source_url`, `preprocessing_version`, and `onnxruntime_version` for upgrade safety.
2. **Calibration utility (required before production):**
   - Use **separate enrollment (5–10 clean clips/speaker) and evaluation (20–30 clips/speaker) recordings** across at least 3 sessions, spanning close mic, normal desktop distance, far-field, and noisy conditions.
   - Compare **`centroid`**, **`max_sample`**, and **`top2_mean`** separately for **`3–4 s`** and **`5–8 s`** duration buckets, reporting **FAR**, **FRR**, **EER**, and recommended thresholds + top-1/top-2 margin.

---

## 6. Context Isolation & Privacy Safeguards

### `ContextResolver` Policy

| `SpeakerIdentity.status` | Permitted Context |
|---|---|
| `KNOWN` (active & authorized for session) | That speaker's private context + shared global settings |
| `UNKNOWN` | Ephemeral guest context (discarded on session end) |
| `UNCERTAIN` | Guest or existing non-private session context (never switch to private context) |
| `TOO_SHORT` | Preserve current session state with expiry & explicit uncertainty (never store a permanent global `current_speaker_id`) |
| `UNAVAILABLE` | No identity-based context switching |

### Biometric vs. Memory Deletion
- **Biometric deletion (`delete_speaker_profile`)**: Atomically removes speaker metadata, centroid embedding, individual sample embeddings, and any retained enrollment WAVs.
- **Conversational memory deletion**: Kept as a **separate** operation requiring explicit user confirmation.
- Embeddings and enrollment audio never leave `DATA_DIR` and are never sent to LLM providers.

---

## 7. Resource Budget & Phase 0 Measurements

Phase 0 measurements on Windows CPU (`threads=2`) are complete (see Section 3 for per-model latencies). Three distinct memory measurements are tracked separately:
- **Model file size:** `27.94 MiB` (`29.29 MB`) for `CAM++` / `CAM++-LM`; `25.30 MiB` (`26.53 MB`) for `ResNet34-LM`.
- **Benchmark process RSS increase:** `+26.8–49.4 MiB` on session load (`146.1 MiB` peak RSS during concurrent `CAM++` + `SAPI5` STT benchmark).
- **Full Raphael process RSS:** To be measured after Phase 2 integration (benchmark RSS excludes PyQt6 HUD, MWS, and orchestrator state).

**Phase 1 Dataset & Acceptance Criteria:**
- Use a **3-way split** (`enroll/` → `calib/` → `eval/`) with **session-disjoint** recordings (`>= 3` sessions) and a manifest recording `speaker_id`, `session_id`, `mic_distance`, `environment`, and `duration_s`.
- Tune thresholds strictly on `calib/` and evaluate frozen thresholds on `eval/`, reporting **FAR**, **FRR**, **EER**, and **False Identification Rate** (household confusion vs. unknown-speaker rejection).

---

## 8. Implementation Phases

- **Phase 0 — Model feasibility (Complete):** Verified `voxceleb_CAM++.onnx`, `voxceleb_CAM++_LM.onnx`, and `voxceleb_resnet34_LM.onnx` contracts, Kaldi 80-bin fbank preprocessing, latency, and concurrency.
- **Phase 1 — Standalone identification & calibration (Current):** Collect multi-speaker `3–8 s` dataset (Mohan, Speaker B, Speaker C, Unknown across 3+ sessions/distances/noise) and evaluate `centroid`, `max_sample`, and `top2_mean` FAR/FRR/EER in `scratch/speaker_phase1_eval.py`. **No production integration.**
- **Phase 2 — Raphael integration:** Add `modules/speaker/`, connect completed VAD utterances in a background worker, and wire `SpeakerIdentity` to `ContextResolver`.
- **Phase 3 — Multi-speaker context:** Household speaker management, identity-aware context isolation, profile lifecycle/deletion, and speaker-switching tests.
- **Phase 4 — Diarization (optional):** Sliding-window segmentation and multi-speaker transcript attribution if needed.
