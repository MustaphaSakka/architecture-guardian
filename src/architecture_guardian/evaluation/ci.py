"""Optional CI metadata read from GitHub Actions predefined variables."""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class CIMetadata:
    commit_sha: str | None = None
    branch: str | None = None
    pipeline_id: str | None = None
    job_id: str | None = None

    def as_experiment_metadata(self) -> dict[str, str]:
        return {
            "commit_sha": self.commit_sha or "",
            "branch": self.branch or "",
            "pipeline_id": self.pipeline_id or "",
            "job_id": self.job_id or "",
        }


def read_ci_metadata(environ: Mapping[str, str] | None = None) -> CIMetadata:
    """Read GitHub Actions metadata, or return empty values when running locally."""
    values = os.environ if environ is None else environ
    branch = _clean(values.get("GITHUB_HEAD_REF")) or _clean(values.get("GITHUB_REF_NAME"))
    return CIMetadata(
        commit_sha=_clean(values.get("GITHUB_SHA")),
        branch=branch,
        pipeline_id=_clean(values.get("GITHUB_RUN_ID")),
        job_id=_clean(values.get("GITHUB_JOB")),
    )


def _clean(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None
