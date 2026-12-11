"""Tests for optional GitHub Actions CI metadata."""

from __future__ import annotations

from architecture_guardian.evaluation.ci import CIMetadata, read_ci_metadata


def test_reads_github_actions_variables() -> None:
    metadata = read_ci_metadata(
        {
            "GITHUB_SHA": "abc123",
            "GITHUB_REF_NAME": "main",
            "GITHUB_RUN_ID": "42",
            "GITHUB_JOB": "quality-python",
        }
    )

    assert metadata == CIMetadata(
        commit_sha="abc123",
        branch="main",
        pipeline_id="42",
        job_id="quality-python",
    )


def test_pull_request_branch_takes_priority_over_merge_ref() -> None:
    metadata = read_ci_metadata(
        {
            "GITHUB_SHA": "abc123",
            "GITHUB_HEAD_REF": "feature/ci",
            "GITHUB_REF_NAME": "123/merge",
            "GITHUB_RUN_ID": "42",
            "GITHUB_JOB": "test-python-unit",
        }
    )

    assert metadata.branch == "feature/ci"


def test_missing_or_blank_variables_are_none() -> None:
    metadata = read_ci_metadata({"GITHUB_SHA": "  ", "GITHUB_REF_NAME": ""})

    assert metadata.commit_sha is None
    assert metadata.branch is None
    assert metadata.pipeline_id is None
    assert metadata.job_id is None


def test_local_execution_has_empty_experiment_metadata() -> None:
    assert CIMetadata().as_experiment_metadata() == {
        "commit_sha": "",
        "branch": "",
        "pipeline_id": "",
        "job_id": "",
    }
