"""Tests for optional GitLab CI metadata."""

from __future__ import annotations

from architecture_guardian.evaluation.ci import CIMetadata, read_ci_metadata


def test_reads_gitlab_variables() -> None:
    metadata = read_ci_metadata(
        {
            "CI_COMMIT_SHA": "abc123",
            "CI_COMMIT_REF_NAME": "main",
            "CI_PIPELINE_ID": "42",
            "CI_JOB_ID": "43",
        }
    )

    assert metadata == CIMetadata(
        commit_sha="abc123",
        branch="main",
        pipeline_id="42",
        job_id="43",
    )


def test_missing_or_blank_variables_are_none() -> None:
    metadata = read_ci_metadata({"CI_COMMIT_SHA": "  ", "CI_COMMIT_REF_NAME": ""})

    assert metadata.commit_sha is None
    assert metadata.branch is None
    assert metadata.pipeline_id is None
    assert metadata.job_id is None


def test_experiment_metadata_uses_empty_strings() -> None:
    assert CIMetadata().as_experiment_metadata() == {
        "commit_sha": "",
        "branch": "",
        "pipeline_id": "",
        "job_id": "",
    }
