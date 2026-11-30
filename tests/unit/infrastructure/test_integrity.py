"""Unit tests for WAR integrity verification."""

from __future__ import annotations

from pathlib import Path

import pytest

from architecture_guardian.application.exceptions import LoadErrorCode, StructurizrToolError
from architecture_guardian.infrastructure.structurizr.integrity import (
    sha256_file,
    verify_war_integrity,
)

_ABC_SHA256 = "BA7816BF8F01CFEA414140DE5DAE2223B00361A396177A9CB410FF61F20015AD"


def test_sha256_file(tmp_path: Path) -> None:
    war = tmp_path / "structurizr.war"
    war.write_bytes(b"abc")

    assert sha256_file(war) == _ABC_SHA256


def test_missing_war_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(StructurizrToolError) as error:
        verify_war_integrity(tmp_path / "missing.war", _ABC_SHA256)

    assert error.value.code is LoadErrorCode.STRUCTURIZR_WAR_NOT_FOUND


def test_mismatched_war_is_rejected(tmp_path: Path) -> None:
    war = tmp_path / "structurizr.war"
    war.write_bytes(b"abc")

    with pytest.raises(StructurizrToolError) as error:
        verify_war_integrity(war, "0" * 64)

    assert error.value.code is LoadErrorCode.STRUCTURIZR_WAR_INTEGRITY_FAILED


def test_matching_war_is_accepted(tmp_path: Path) -> None:
    war = tmp_path / "structurizr.war"
    war.write_bytes(b"abc")

    verify_war_integrity(war, _ABC_SHA256.lower())
