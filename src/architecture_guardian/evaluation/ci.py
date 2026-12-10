"""Optional CI metadata read from GitLab predefined variables."""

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
    values = os.environ if environ is None else environ
    return CIMetadata(
        commit_sha=_clean(values.get("CI_COMMIT_SHA")),
        branch=_clean(values.get("CI_COMMIT_REF_NAME")),
        pipeline_id=_clean(values.get("CI_PIPELINE_ID")),
        job_id=_clean(values.get("CI_JOB_ID")),
    )


def _clean(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None
