"""Standalone Phase 1 speaker-identification evaluator.

The JSONL manifest supplies precomputed embeddings and is the source of truth
for speaker labels, session IDs, duration buckets, and the enroll/calib/eval split.
This tool has no runtime voice-pipeline integration and performs no network access.

Attribution: VoxCeleb pretrained weights require CC BY 4.0 attribution.
WeSpeaker code is licensed under Apache-2.0. No datasets or model weights are
bundled or redistributed by this evaluator.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

SPLITS = ("enroll", "calib", "eval")
STRATEGIES = ("centroid", "max_sample", "top2_mean")
UNKNOWN = "unknown"
ATTRIBUTION = {
    "voxceleb_pretrained_weights": "CC BY 4.0",
    "wespeaker_code": "Apache-2.0",
    "redistributed_weights": False,
}


class ManifestError(ValueError):
    """Raised when the evaluation manifest is invalid or leaks sessions."""


@dataclass(frozen=True)
class Sample:
    split: str
    session_id: str
    speaker_id: str
    model: str
    duration_bucket: str
    embedding: tuple[float, ...] | None
    duration_seconds: float | None = None


@dataclass(frozen=True)
class Match:
    speaker_id: str | None
    score: float | None
    margin: float | None


@dataclass(frozen=True)
class Thresholds:
    accept_threshold: float
    reject_threshold: float
    eer_threshold: float
    conservative_threshold: float
    min_margin: float
    eer: float


def _required_string(record: dict[str, Any], key: str, line_number: int) -> str:
    value = record.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ManifestError(f"line {line_number}: '{key}' must be a non-empty string")
    return value.strip()


def _parse_sample(record: Any, line_number: int) -> Sample:
    if not isinstance(record, dict):
        raise ManifestError(f"line {line_number}: each manifest row must be a JSON object")
    split = _required_string(record, "split", line_number).lower()
    if split not in SPLITS:
        raise ManifestError(
            f"line {line_number}: split must be one of {', '.join(SPLITS)}"
        )

    raw_embedding = record.get("embedding")
    embedding: tuple[float, ...] | None
    if raw_embedding is None:
        embedding = None
    elif (
        isinstance(raw_embedding, list)
        and raw_embedding
        and all(isinstance(value, (int, float)) and not isinstance(value, bool) for value in raw_embedding)
    ):
        embedding = tuple(float(value) for value in raw_embedding)
        if not all(math.isfinite(value) for value in embedding):
            raise ManifestError(f"line {line_number}: embedding values must be finite")
    else:
        raise ManifestError(f"line {line_number}: 'embedding' must be a non-empty number list or null")

    duration = record.get("duration_seconds")
    if duration is not None:
        if isinstance(duration, bool) or not isinstance(duration, (int, float)):
            raise ManifestError(f"line {line_number}: 'duration_seconds' must be numeric or null")
        duration = float(duration)
        if not math.isfinite(duration) or duration < 0:
            raise ManifestError(f"line {line_number}: 'duration_seconds' must be finite and non-negative")

    return Sample(
        split=split,
        session_id=_required_string(record, "session_id", line_number),
        speaker_id=_required_string(record, "speaker_id", line_number),
        model=_required_string(record, "model", line_number),
        duration_bucket=_required_string(record, "duration_bucket", line_number),
        embedding=embedding,
        duration_seconds=duration,
    )


def validate_session_disjoint(samples: list[Sample]) -> dict[str, bool]:
    """Reject session reuse across any pair of manifest splits."""
    sessions = {
        split: {sample.session_id for sample in samples if sample.split == split}
        for split in SPLITS
    }
    checked: dict[str, bool] = {}
    for left_index, left in enumerate(SPLITS):
        for right in SPLITS[left_index + 1 :]:
            overlap = sessions[left] & sessions[right]
            key = f"{left}_vs_{right}"
            checked[key] = not overlap
            if overlap:
                joined = ", ".join(sorted(overlap))
                raise ManifestError(
                    f"session leakage between {left} and {right}: {joined}"
                )
    missing = [split for split, ids in sessions.items() if not ids]
    if missing:
        raise ManifestError(
            f"manifest must contain all three splits; missing: {', '.join(missing)}"
        )
    return checked


def load_manifest(path: Path) -> list[Sample]:
    """Load JSONL records and validate the manifest's three-way split."""
    samples: list[Sample] = []
    with path.open("r", encoding="utf-8-sig") as stream:
        for line_number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ManifestError(f"line {line_number}: invalid JSON: {exc}") from exc
            samples.append(_parse_sample(record, line_number))
    if not samples:
        raise ManifestError(f"manifest contains no samples: {path}")
    validate_session_disjoint(samples)
    return samples


def _normalize(vector: tuple[float, ...]) -> tuple[float, ...]:
    norm = math.sqrt(sum(value * value for value in vector))
    if norm <= 0 or not math.isfinite(norm):
        raise ManifestError("embeddings must have a finite, non-zero norm")
    return tuple(value / norm for value in vector)


def build_enrollment_profiles(
    samples: list[Sample],
) -> dict[str, dict[str, list[tuple[float, ...]]]]:
    """Build normalized per-model speaker profiles, excluding unknown enrollments."""
    profiles: dict[str, dict[str, list[tuple[float, ...]]]] = defaultdict(
        lambda: defaultdict(list)
    )
    dimensions: dict[str, int] = {}
    for sample in samples:
        if sample.split != "enroll" or sample.embedding is None:
            continue
        if sample.speaker_id.casefold() == UNKNOWN:
            continue
        vector = _normalize(sample.embedding)
        dimension = dimensions.setdefault(sample.model, len(vector))
        if dimension != len(vector):
            raise ManifestError(f"model '{sample.model}' has inconsistent embedding dimensions")
        profiles[sample.model][sample.speaker_id].append(vector)
    return {model: dict(speakers) for model, speakers in profiles.items()}


def _cosine(left: tuple[float, ...], right: tuple[float, ...]) -> float:
    if len(left) != len(right):
        raise ManifestError("query and enrollment embedding dimensions do not match")
    return sum(a * b for a, b in zip(left, right, strict=True))


def _centroid(vectors: list[tuple[float, ...]]) -> tuple[float, ...]:
    size = len(vectors[0])
    mean = tuple(sum(vector[index] for vector in vectors) / len(vectors) for index in range(size))
    return _normalize(mean)


def match_sample(
    sample: Sample,
    profiles: dict[str, dict[str, list[tuple[float, ...]]]],
    strategy: str,
) -> Match:
    """Score one query against enrolled profiles with a selected matching strategy."""
    if strategy not in STRATEGIES:
        raise ValueError(f"unknown matching strategy: {strategy}")
    if sample.embedding is None:
        return Match(None, None, None)
    model_profiles = profiles.get(sample.model, {})
    if not model_profiles:
        return Match(None, None, None)

    query = _normalize(sample.embedding)
    scores: list[tuple[str, float]] = []
    for speaker_id, vectors in model_profiles.items():
        similarities = [_cosine(query, vector) for vector in vectors]
        if strategy == "centroid":
            score = _cosine(query, _centroid(vectors))
        elif strategy == "max_sample":
            score = max(similarities)
        else:
            top_two = sorted(similarities, reverse=True)[:2]
            score = sum(top_two) / len(top_two)
        scores.append((speaker_id, score))

    scores.sort(key=lambda item: (-item[1], item[0]))
    top_speaker, top_score = scores[0]
    margin = top_score - scores[1][1] if len(scores) > 1 else 2.0
    return Match(top_speaker, top_score, margin)


def decide(
    sample: Sample,
    match: Match,
    thresholds: Thresholds | None,
    *,
    min_duration_seconds: float,
) -> str:
    """Return one of KNOWN, UNKNOWN, UNCERTAIN, TOO_SHORT, or UNAVAILABLE."""
    if sample.duration_seconds is not None and sample.duration_seconds < min_duration_seconds:
        return "TOO_SHORT"
    if thresholds is None or match.score is None or match.margin is None:
        return "UNAVAILABLE"
    if match.score < thresholds.reject_threshold:
        return "UNKNOWN"
    if (
        match.score >= thresholds.accept_threshold
        and match.margin >= thresholds.min_margin
    ):
        return "KNOWN"
    return "UNCERTAIN"


def wilson_ci_95(successes: int, trials: int) -> list[float] | None:
    """Calculate a two-sided 95% Wilson score interval for a binomial rate."""
    if trials <= 0:
        return None
    if successes < 0 or successes > trials:
        raise ValueError("successes must be between zero and trials")
    z = 1.959963984540054
    proportion = successes / trials
    denominator = 1 + z * z / trials
    center = (proportion + z * z / (2 * trials)) / denominator
    radius = (
        z
        * math.sqrt(proportion * (1 - proportion) / trials + z * z / (4 * trials * trials))
        / denominator
    )
    return [max(0.0, center - radius), min(1.0, center + radius)]


def _candidate_thresholds(scores: list[float]) -> list[float]:
    candidates = {math.nextafter(min(scores), -math.inf)}
    for score in scores:
        candidates.add(score)
        candidates.add(math.nextafter(score, math.inf))
    return sorted(candidates)


def calibrate_thresholds(
    samples: list[Sample],
    profiles: dict[str, dict[str, list[tuple[float, ...]]]],
    *,
    model: str,
    duration_bucket: str,
    strategy: str,
    target_far: float,
    target_frr: float,
    min_margin: float,
    min_duration_seconds: float,
) -> Thresholds | None:
    """Select thresholds using calibration samples only."""
    model_profiles = profiles.get(model, {})
    if not model_profiles:
        return None
    calibration = [
        sample
        for sample in samples
        if sample.split == "calib"
        and sample.model == model
        and sample.duration_bucket == duration_bucket
        and sample.embedding is not None
        and (
            sample.duration_seconds is None
            or sample.duration_seconds >= min_duration_seconds
        )
    ]
    genuine: list[float] = []
    impostor: list[float] = []
    for sample in calibration:
        match = match_sample(sample, profiles, strategy)
        if match.score is None:
            continue
        is_genuine = (
            sample.speaker_id.casefold() != UNKNOWN
            and sample.speaker_id in model_profiles
        )
        (genuine if is_genuine else impostor).append(match.score)
    if not genuine or not impostor:
        return None

    scores = genuine + impostor
    candidates = _candidate_thresholds(scores)

    def rates(threshold: float) -> tuple[float, float]:
        far = sum(score >= threshold for score in impostor) / len(impostor)
        frr = sum(score < threshold for score in genuine) / len(genuine)
        return far, frr

    eer_threshold = min(
        candidates,
        key=lambda threshold: (
            abs(rates(threshold)[0] - rates(threshold)[1]),
            rates(threshold)[0] + rates(threshold)[1],
            -threshold,
        ),
    )
    eer_far, eer_frr = rates(eer_threshold)

    acceptable = [threshold for threshold in candidates if rates(threshold)[0] <= target_far]
    conservative_threshold = min(acceptable) if acceptable else candidates[-1]
    reject_candidates = [
        threshold for threshold in candidates if rates(threshold)[1] <= target_frr
    ]
    reject_threshold = min(
        conservative_threshold,
        max(reject_candidates) if reject_candidates else candidates[0],
    )
    return Thresholds(
        accept_threshold=conservative_threshold,
        reject_threshold=reject_threshold,
        eer_threshold=eer_threshold,
        conservative_threshold=conservative_threshold,
        min_margin=min_margin,
        eer=(eer_far + eer_frr) / 2,
    )


def calculate_metrics(
    samples: list[Sample],
    profiles: dict[str, dict[str, list[tuple[float, ...]]]],
    thresholds: Thresholds | None,
    *,
    strategy: str,
    min_duration_seconds: float,
) -> dict[str, Any]:
    """Calculate trial counts, error rates, confidence intervals, and outcomes."""
    genuine_trials = false_rejections = impostor_trials = false_acceptances = 0
    unknown_trials = unknown_false_ids = household_confusions = 0
    outcome_counts = {
        "KNOWN": 0,
        "UNKNOWN": 0,
        "UNCERTAIN": 0,
        "TOO_SHORT": 0,
        "UNAVAILABLE": 0,
    }

    for sample in samples:
        match = match_sample(sample, profiles, strategy)
        outcome = decide(
            sample,
            match,
            thresholds,
            min_duration_seconds=min_duration_seconds,
        )
        outcome_counts[outcome] += 1
        is_unknown = sample.speaker_id.casefold() == UNKNOWN
        is_genuine = (
            not is_unknown
            and sample.speaker_id in profiles.get(sample.model, {})
        )
        if is_genuine:
            genuine_trials += 1
            if outcome != "KNOWN" or match.speaker_id != sample.speaker_id:
                false_rejections += 1
            if outcome == "KNOWN" and match.speaker_id != sample.speaker_id:
                household_confusions += 1
        else:
            impostor_trials += 1
            if is_unknown:
                unknown_trials += 1
            if outcome == "KNOWN":
                false_acceptances += 1
                if is_unknown:
                    unknown_false_ids += 1

    far = false_acceptances / impostor_trials if impostor_trials else None
    frr = false_rejections / genuine_trials if genuine_trials else None
    unknown_false_id_rate = (
        unknown_false_ids / unknown_trials if unknown_trials else None
    )
    household_confusion_rate = (
        household_confusions / genuine_trials if genuine_trials else None
    )
    return {
        "genuine_trials": genuine_trials,
        "false_rejections": false_rejections,
        "impostor_trials": impostor_trials,
        "false_acceptances": false_acceptances,
        "FAR": far,
        "FRR": frr,
        "wilson_ci_95": {
            "FAR": wilson_ci_95(false_acceptances, impostor_trials),
            "FRR": wilson_ci_95(false_rejections, genuine_trials),
            "unknown_false_id_rate": wilson_ci_95(unknown_false_ids, unknown_trials),
        },
        "EER": thresholds.eer if thresholds else None,
        "eer_threshold": thresholds.eer_threshold if thresholds else None,
        "conservative_threshold": (
            thresholds.conservative_threshold if thresholds else None
        ),
        "unknown_false_id_rate": unknown_false_id_rate,
        "household_confusion_rate": household_confusion_rate,
        "outcomes": outcome_counts,
    }


def evaluate_manifest(
    samples: list[Sample],
    *,
    target_far: float = 0.01,
    target_frr: float = 0.05,
    min_margin: float = 0.05,
    min_duration_seconds: float = 0.8,
) -> dict[str, Any]:
    """Calibrate per model/strategy/duration bucket, then evaluate frozen thresholds."""
    for name, value in (
        ("target_far", target_far),
        ("target_frr", target_frr),
    ):
        if not 0 <= value <= 1:
            raise ValueError(f"{name} must be between zero and one")
    if not math.isfinite(min_margin) or min_margin < 0:
        raise ValueError("min_margin must be finite and non-negative")
    if not math.isfinite(min_duration_seconds) or min_duration_seconds < 0:
        raise ValueError("min_duration_seconds must be finite and non-negative")

    validate_session_disjoint(samples)
    profiles = build_enrollment_profiles(samples)
    calibration_keys = {
        (sample.model, sample.duration_bucket)
        for sample in samples
        if sample.split == "calib"
    }
    evaluation_keys = {
        (sample.model, sample.duration_bucket)
        for sample in samples
        if sample.split == "eval"
    }
    groups: list[dict[str, Any]] = []
    for model, duration_bucket in sorted(calibration_keys | evaluation_keys):
        for strategy in STRATEGIES:
            thresholds = calibrate_thresholds(
                samples,
                profiles,
                model=model,
                duration_bucket=duration_bucket,
                strategy=strategy,
                target_far=target_far,
                target_frr=target_frr,
                min_margin=min_margin,
                min_duration_seconds=min_duration_seconds,
            )
            calibration_samples = [
                sample
                for sample in samples
                if sample.split == "calib"
                and sample.model == model
                and sample.duration_bucket == duration_bucket
            ]
            evaluation_samples = [
                sample
                for sample in samples
                if sample.split == "eval"
                and sample.model == model
                and sample.duration_bucket == duration_bucket
            ]
            threshold_dict = (
                {
                    "accept_threshold": thresholds.accept_threshold,
                    "reject_threshold": thresholds.reject_threshold,
                    "eer_threshold": thresholds.eer_threshold,
                    "conservative_threshold": thresholds.conservative_threshold,
                    "min_margin": thresholds.min_margin,
                }
                if thresholds
                else None
            )
            groups.append(
                {
                    "model": model,
                    "duration_bucket": duration_bucket,
                    "strategy": strategy,
                    "thresholds": threshold_dict,
                    "calibration": calculate_metrics(
                        calibration_samples,
                        profiles,
                        thresholds,
                        strategy=strategy,
                        min_duration_seconds=min_duration_seconds,
                    ),
                    "evaluation": calculate_metrics(
                        evaluation_samples,
                        profiles,
                        thresholds,
                        strategy=strategy,
                        min_duration_seconds=min_duration_seconds,
                    ),
                }
            )

    return {
        "schema_version": 1,
        "attribution": ATTRIBUTION,
        "split_session_disjoint": validate_session_disjoint(samples),
        "threshold_source": "calib only; eval samples are never used for threshold selection",
        "groups": groups,
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Evaluate precomputed speaker embeddings from a three-way JSONL manifest."
    )
    parser.add_argument("--manifest", type=Path, required=True, help="Path to manifest.jsonl")
    parser.add_argument("--output", type=Path, help="Write JSON results here (default: stdout)")
    parser.add_argument("--target-far", type=float, default=0.01)
    parser.add_argument("--target-frr", type=float, default=0.05)
    parser.add_argument("--min-margin", type=float, default=0.05)
    parser.add_argument("--min-duration-seconds", type=float, default=0.8)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        samples = load_manifest(args.manifest)
        report = evaluate_manifest(
            samples,
            target_far=args.target_far,
            target_frr=args.target_frr,
            min_margin=args.min_margin,
            min_duration_seconds=args.min_duration_seconds,
        )
        payload = json.dumps(report, indent=2, allow_nan=False) + "\n"
        if args.output:
            args.output.write_text(payload, encoding="utf-8")
        else:
            sys.stdout.write(payload)
        return 0
    except (OSError, ManifestError, ValueError) as exc:
        print(f"speaker evaluation failed: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
