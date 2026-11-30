"""SHA-256 verification for the pinned Structurizr WAR."""

from __future__ import annotations

import hashlib
from pathlib import Path

from architecture_guardian.application.exceptions import LoadErrorCode, StructurizrToolError

_CHUNK_SIZE = 1024 * 1024


def sha256_file(path: Path) -> str:
    """Compute the SHA-256 digest of a file."""
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(_CHUNK_SIZE), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def verify_war_integrity(path: Path, expected_sha256: str) -> None:
    """Verify that the WAR exists and matches the pinned digest."""
    if not path.is_file():
        raise StructurizrToolError(
            LoadErrorCode.STRUCTURIZR_WAR_NOT_FOUND,
            "Structurizr WAR not found.",
        )
    actual = sha256_file(path)
    if actual != expected_sha256.upper():
        raise StructurizrToolError(
            LoadErrorCode.STRUCTURIZR_WAR_INTEGRITY_FAILED,
            "Structurizr WAR integrity verification failed.",
        )
