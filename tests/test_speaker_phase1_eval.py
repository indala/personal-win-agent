import json

import pytest

from scripts.speaker_phase1_eval import (
    ManifestError,
    Match,
    Sample,
    Thresholds,
    build_enrollment_profiles,
    calculate_metrics,
    decide,
    evaluate_manifest,
    load_manifest,
    main,
    match_sample,
    validate_session_disjoint,
    wilson_ci_95,
)


def _sample(
    split,
    session,
    speaker,
    embedding,
    *,
    model="wespeaker",
    bucket="medium",
    duration=1.5,
):
    return Sample(
        split=split,
        session_id=session,
        speaker_id=speaker,
        model=model,
        duration_bucket=bucket,
        embedding=tuple(embedding) if embedding is not None else None,
        duration_seconds=duration,
    )


def _manifest_samples():
    return [
        _sample("enroll", "enroll-alice", "alice", [1.0, 0.0]),
        _sample("enroll", "enroll-bob", "bob", [0.0, 1.0]),
        _sample("enroll", "enroll-unknown", "unknown", [-1.0, -1.0]),
        _sample("calib", "calib-alice", "alice", [0.99, 0.01]),
        _sample("calib", "calib-bob", "bob", [0.01, 0.99]),
        _sample("calib", "calib-unknown", "unknown", [-1.0, 0.0]),
        _sample("eval", "eval-alice", "alice", [0.99, 0.01]),
        _sample("eval", "eval-bob", "bob", [0.01, 0.99]),
        _sample("eval", "eval-unknown", "unknown", [-1.0, 0.0]),
    ]


@pytest.mark.parametrize(
    ("left", "right"),
    [("enroll", "calib"), ("enroll", "eval"), ("calib", "eval")],
)
def test_manifest_rejects_session_overlap_for_every_split_pair(left, right):
    samples = [
        _sample(left, "shared-session", "alice", [1.0, 0.0]),
        _sample(right, "shared-session", "alice", [1.0, 0.0]),
        _sample(
            next(split for split in ("enroll", "calib", "eval") if split not in (left, right)),
            "third-session",
            "alice",
            [1.0, 0.0],
        ),
    ]

    with pytest.raises(ManifestError, match=f"{left} and {right}"):
        validate_session_disjoint(samples)


def test_manifest_loader_uses_manifest_split_and_checks_sessions(tmp_path):
    path = tmp_path / "manifest.jsonl"
    rows = [
        {
            "split": "enroll",
            "session_id": "s1",
            "speaker_id": "alice",
            "model": "wespeaker",
            "duration_bucket": "short",
            "embedding": [1.0, 0.0],
        },
        {
            "split": "eval",
            "session_id": "s2",
            "speaker_id": "unknown",
            "model": "wespeaker",
            "duration_bucket": "short",
            "embedding": [-1.0, 0.0],
        },
        {
            "split": "calib",
            "session_id": "s3",
            "speaker_id": "unknown",
            "model": "wespeaker",
            "duration_bucket": "short",
            "embedding": [-1.0, 0.0],
        },
    ]
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")

    loaded = load_manifest(path)

    assert [sample.split for sample in loaded] == ["enroll", "eval", "calib"]


def test_enrollment_profiles_exclude_unknown_speaker():
    profiles = build_enrollment_profiles(_manifest_samples())

    assert set(profiles["wespeaker"]) == {"alice", "bob"}


def test_three_matching_strategies_score_as_specified():
    samples = [
        _sample("enroll", "e1", "alice", [1.0, 0.0]),
        _sample("enroll", "e2", "alice", [0.0, 1.0]),
        _sample("calib", "c1", "alice", [0.8, 0.6]),
    ]
    profiles = build_enrollment_profiles(samples)
    query = samples[-1]

    centroid = match_sample(query, profiles, "centroid").score
    maximum = match_sample(query, profiles, "max_sample").score
    top_two = match_sample(query, profiles, "top2_mean").score

    assert centroid == pytest.approx(1.4 / (2**0.5))
    assert maximum == pytest.approx(0.8)
    assert top_two == pytest.approx(0.7)


def test_evaluation_calibrates_only_from_calibration_split():
    samples = _manifest_samples()
    original = evaluate_manifest(samples)
    changed_eval = [
        _sample("eval", "eval-alice", "alice", [-1.0, 0.0]),
        *[sample for sample in samples if sample.split != "eval" or sample.session_id != "eval-alice"],
    ]
    changed = evaluate_manifest(changed_eval)

    assert original["threshold_source"].startswith("calib only")
    assert [group["thresholds"] for group in original["groups"]] == [
        group["thresholds"] for group in changed["groups"]
    ]


def test_calibrated_report_has_rates_confidence_intervals_and_frozen_eval():
    report = evaluate_manifest(_manifest_samples())
    group = next(
        item
        for item in report["groups"]
        if item["strategy"] == "centroid"
        and item["model"] == "wespeaker"
        and item["duration_bucket"] == "medium"
    )

    assert group["thresholds"] is not None
    assert group["evaluation"]["genuine_trials"] == 2
    assert group["evaluation"]["impostor_trials"] == 1
    assert "FAR" in group["evaluation"]["wilson_ci_95"]
    assert "FRR" in group["evaluation"]["wilson_ci_95"]
    assert "unknown_false_id_rate" in group["evaluation"]
    assert "household_confusion_rate" in group["evaluation"]
    assert "eer_threshold" in group["evaluation"]
    assert "conservative_threshold" in group["evaluation"]
    assert group["evaluation"]["EER"] is not None
    assert group["evaluation"]["false_rejections"] == 0
    assert group["evaluation"]["false_acceptances"] == 0
    assert report["attribution"]["voxceleb_pretrained_weights"] == "CC BY 4.0"
    assert report["attribution"]["wespeaker_code"] == "Apache-2.0"
    assert 0 < group["thresholds"]["conservative_threshold"] < 0.1


def test_decision_outcomes_cover_short_unavailable_unknown_uncertain_known():
    samples = _manifest_samples()
    samples.extend(
        [
            _sample("eval", "eval-short", "alice", [1.0, 0.0], duration=0.2),
            _sample("eval", "eval-unavailable", "alice", None),
        ]
    )
    report = evaluate_manifest(samples)
    evaluation = next(
        group["evaluation"]
        for group in report["groups"]
        if group["strategy"] == "centroid"
    )

    assert evaluation["outcomes"]["TOO_SHORT"] == 1
    assert evaluation["outcomes"]["UNAVAILABLE"] == 1


@pytest.mark.parametrize(
    ("score", "margin", "duration", "thresholds", "expected"),
    [
        (0.8, 0.2, 1.0, Thresholds(0.7, 0.3, 0.7, 0.7, 0.1, 0.0), "KNOWN"),
        (0.2, 0.2, 1.0, Thresholds(0.7, 0.3, 0.7, 0.7, 0.1, 0.0), "UNKNOWN"),
        (0.5, 0.2, 1.0, Thresholds(0.7, 0.3, 0.7, 0.7, 0.1, 0.0), "UNCERTAIN"),
        (0.8, 0.01, 1.0, Thresholds(0.7, 0.3, 0.7, 0.7, 0.1, 0.0), "UNCERTAIN"),
        (0.8, 0.2, 0.2, Thresholds(0.7, 0.3, 0.7, 0.7, 0.1, 0.0), "TOO_SHORT"),
        (None, None, 1.0, None, "UNAVAILABLE"),
    ],
)
def test_decision_thresholds_cover_all_outcomes(score, margin, duration, thresholds, expected):
    sample = _sample("eval", "decision-session", "alice", [1.0, 0.0], duration=duration)
    match = Match("alice", score, margin)

    assert decide(sample, match, thresholds, min_duration_seconds=0.8) == expected


def test_metrics_include_zero_denominator_as_unavailable_rate():
    metrics = calculate_metrics(
        [_sample("eval", "one", "unknown", [-1.0, 0.0])],
        {},
        None,
        strategy="centroid",
        min_duration_seconds=0.8,
    )

    assert metrics["FAR"] == 0.0
    assert metrics["FRR"] is None
    assert metrics["wilson_ci_95"]["FRR"] is None


def test_wilson_interval_handles_empty_and_boundary_counts():
    assert wilson_ci_95(0, 0) is None
    low, high = wilson_ci_95(0, 10)
    assert low == 0
    assert 0 < high < 1


def test_cli_writes_report_for_manifest(tmp_path):
    manifest_path = tmp_path / "manifest.jsonl"
    output_path = tmp_path / "report.json"
    rows = [
        {
            "split": sample.split,
            "session_id": sample.session_id,
            "speaker_id": sample.speaker_id,
            "model": sample.model,
            "duration_bucket": sample.duration_bucket,
            "embedding": sample.embedding,
            "duration_seconds": sample.duration_seconds,
        }
        for sample in _manifest_samples()
    ]
    manifest_path.write_text(
        "".join(json.dumps(row) + "\n" for row in rows),
        encoding="utf-8",
    )

    assert main(["--manifest", str(manifest_path), "--output", str(output_path)]) == 0

    report = json.loads(output_path.read_text(encoding="utf-8"))
    assert report["schema_version"] == 1
    assert len(report["groups"]) == 3
