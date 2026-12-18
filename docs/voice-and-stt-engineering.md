# Raphael Voice Identity & Offline STT Engineering Plan

> **Status:** Exploratory / Benchmarking in progress (`2026-12-17`)  
> **Source:** Extracted and structured from [conversion.md](file:///e:/mohan/raphael/docs/conversion.md)  
> **Goal:** Find the best local/offline engineering design for **Speaker Recognition (Voice Biometrics)** and **Indian-Accented English + Telugu/Hindi Code-Switched Speech-to-Text (STT)** on Windows laptops (4–8+ GB RAM, CPU-first, no GPU required).

---

## 1. High-Level Separation of Concerns

Keep **Voice Identity (who is speaking)** and **Speech Recognition (what was said)** decoupled from **Raphael's Agent Orchestration** (`RaphaelController → RaphaelOrchestrator → LLM → ToolOrchestrator → ToolExecutor`):

```text
Microphone Audio (16 kHz mono)
  ├──► Noise Reduction + Silero VAD + Segmentation
  │       ├──► Voice Identity Engine (ECAPA-TDNN + Anti-Spoofing / PAD)
  │       │       └──► SpeakerIdentity (known user / unknown guest)
  │       └──► STT Engine Interface (SraVaani / Faster-Whisper / Future)
  │               └──► Raw Transcript ──► Transcript Normalization
  └──► ContextResolver + PermissionManager ──► RaphaelOrchestrator
```

### Core Architectural Rules
1. **Never run audio/ML inference on the PySide6 UI thread.** Always use a dedicated background worker process or controlled worker thread.
2. **Load model weights once** (shared across all users), separate from per-utterance transcription/embedding calls.
3. **Preserve raw + normalized transcripts** separately for debugging and evaluation.
4. **Never automatically translate** Telugu or Hindi into English during STT; transcription and translation are separate stages.
5. **Isolate speaker contexts:**
   - **Speaker context:** personal preferences & history (never leaked across users).
   - **Conversation context:** current session (shared only when explicitly in a shared session).
   - **Global context:** shared Raphael settings.
   - **Unknown speakers:** never force-match to the closest known profile; route to an isolated temporary guest context with calibrated FAR/FRR thresholds.

---

## 2. Speaker Recognition (Voice Biometrics) Subsystem

| Component | Responsibility | Candidate Tech |
| :--- | :--- | :--- |
| VAD | Speech vs. silence/noise without clipping edges | Silero VAD |
| Speaker Embeddings | Extract 192-d speaker vectors (multiple enrollment samples per user) | ECAPA-TDNN (`SpeechBrain` / ONNX Runtime CPU) |
| Profile & Embedding Store | Store registered speaker metadata + multiple embeddings | SQLite |
| Identity Resolver | Cosine similarity against enrolled profiles + calibrated threshold | NumPy / SQLite |
| Anti-Spoofing (PAD) | Replay / AI-cloned voice / voice-conversion defense | Dedicated PAD check + permission gating |
| Diarization (Phase 2+) | Multi-speaker / overlapping speech segmentation | Deferred until single-speaker pipeline is solid |

### Hardware Feasibility (CPU-Only Windows)
- **4 GB RAM, CPU:** Possible, constrained.
- **8 GB RAM, CPU:** Recommended minimum.
- **Optimization target:** Export ECAPA-TDNN to **ONNX Runtime (CPU)** to reduce PyTorch runtime footprint (benchmark PyTorch vs. ONNX before committing).
- **Prototype milestone:** Standalone Python test enrolling 3 voices, comparing live/recorded clips with background noise, returning identified speaker or `Unknown`.

---

## 3. Offline STT for Indian English & Telugu/Hindi Code-Switching

### Target Requirements
- **Speech profile:** Indian-accented English with natural mid-sentence Telugu and Hindi words (code-switching).
- **Priority:** Balanced accuracy, latency, and RAM for ordinary Windows desktops/laptops.
- **Transcript output:** Native script initially (`Please open ఈ ఫైల్ and check करो`), with mixed output as an optional future mode (avoiding a premature transliteration layer during initial ASR benchmarking).
- **Mode:** Fully offline transcription first, with streaming/partial transcription as a future capability.

### Acceptance Criteria (Initial Engineering Targets)
| Metric | Initial Target |
| :--- | :--- |
| Mixed-language WER | `< 20%` |
| Technical-term accuracy | `> 90%` |
| Real-Time Factor (`RTF = transcription_time / audio_duration`) | `< 0.8` |
| Peak additional RAM | `< 2.5 GB` |
| Missing / truncated utterances | As close to `0` as possible |

### Model Shortlist (Benchmark Order)
1. **SraVaani 1.0 (Primary candidate):** ~430M params (~900 MB FP16), 65 Indian languages/dialects (EN/HI/TE), designed for unknown-language & code-mixed input; PyTorch + ONNX exports available. *(Note: published Hindi accuracy is stronger than Telugu—measure both separately.)*
2. **Whisper Small (`faster-whisper`, `int8` CPU) (Baseline):** ~500M params; practical CPU quantization baseline for EN/HI/TE, though mid-sentence code-switching may be weaker.
3. **AI4Bharat IndicConformer (600M) (Specialist comparison):** Strong on Telugu-heavy / Hindi-heavy speech, but forcing a language ID is awkward for intra-sentence code-switching.
4. **SraVaani 0.5-live (Streaming candidate):** Evaluate CPU latency/RAM if live partial transcripts become a hard requirement.
5. **Vaani-1 ASR (809M FP16, ~1.6 GB) (EN-IN reference):** Reported 4.67% WER (MonsoonASR `en-IN`) / 6.88% WER (Svarah), but targets Indian English + Hindi rather than Telugu code-switching and has a larger RAM footprint.

### Common Failure Modes to Isolate in Harness
- **Acoustic mismatch** on Indian English pronunciation and regional accents.
- **VAD clipping** truncating sentence starts/ends.
- **Audio preprocessing** mismatches (sample rate != 16 kHz mono, channel mixing, normalization).
- **Mid-word chunking** hurting decoding context.
- **Decoding settings** (language detection, beam search).
- **Domain/technical vocabulary** (names, code terms, Indian schemes/numbers).

---

## 4. Windows Built-in STT Baseline Results (Tested via `mws` MCP)

Tested on **Windows 11 Pro (build 26300)** using `mws` MCP:

- **Installed built-in options:**
  - `MS-1033-80-DESK` (`System.Speech` legacy offline recognizer, English US).
  - `VoiceAccess.exe` (Windows 11 on-device dictation/control, UI-driven).
  - Voice typing (`Win + H`, cloud-based, UI-driven).
- **Test 1 — Synthetic TTS → WAV (`MS-1033-80-DESK`):**
  - Clean synthetic sentence recognized accurately (`0.67`–`0.70` confidence, ~1.3s total).
- **Test 2 — Real Episode Audio (`E:\mohan\youtube-studio\episodes\india-social-security\editions\en\audio`, `s01`–`s17`, ~11 min / 659s, scored against `.srt`):**
  - **Overall WER:** **66.9%** (926 errors / 1,384 reference words).
  - **Best / Worst segments:** `s02` (41%), `s13` (49%), `s06` (52%) vs. `s04` (83%), `s05` (82%), `s09` (79%).
  - **Confidence:** `0.20`–`0.36`.
  - **Speed:** `57s` for `659s` of audio (~11.5× faster than real time).
  - **Failure causes:** Legacy acoustic model failed on Indian accents, MP3 compression, and India-specific terms (`"lakh"` → `"lockerbie"`/`"lock up"`, `"PMSBY"` → `"pianist levi"`, `"Sukanya Samriddhi"` garbled).
- **Conclusion:** Built-in legacy Windows Speech Recognition (`MS-1033-80-DESK`) is **not viable** for Raphael STT.

---

## 5. Next Engineering Steps (Benchmark Harness First)

Before wiring any STT or Speaker ID engine into Raphael:
1. **Build an independent Python benchmark harness** using identical 16 kHz mono WAV preprocessing and VAD across all candidate models.
2. **Assemble a representative evaluation dataset** (30–50+ recordings with verified reference transcripts):
   - Pure Indian-accented English (including technical/programming terms and numbers),
   - Telugu-mixed English, Hindi-mixed English,
   - Quiet vs. noisy mic conditions, short commands vs. longer speech,
   - Existing `s01–s17` episode audio for immediate EN-IN comparison against the 66.9% baseline.
3. **Measure separately per language bucket** (EN, TE, HI, mixed):
   - Cold-start load time, warm transcription latency & RTF,
   - Peak RSS / RAM and CPU utilization,
   - WER, CER, code-switch accuracy, and technical-term accuracy.
4. **Select the winning STT engine** (`SraVaani 1.0` vs. `faster-whisper` `small` `int8` vs. `IndicConformer`) and then design Raphael's decoupled background worker integration.
