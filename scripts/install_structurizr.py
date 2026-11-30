"""Download and verify the pinned Structurizr WAR."""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import sys
import tempfile
from pathlib import Path
from urllib.request import Request, urlopen

from architecture_guardian.infrastructure.structurizr.version import (
    STRUCTURIZR_VERSION,
    STRUCTURIZR_WAR_FILENAME,
    STRUCTURIZR_WAR_SHA256,
    STRUCTURIZR_WAR_URL,
)

_CHUNK_SIZE = 1024 * 1024


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(_CHUNK_SIZE), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def _download(destination: Path) -> None:
    request = Request(  # noqa: S310 - pinned HTTPS URL
        STRUCTURIZR_WAR_URL,
        headers={"User-Agent": "architecture-guardian/0.1"},
    )
    with (
        urlopen(request, timeout=120) as response,  # noqa: S310 - pinned HTTPS URL
        destination.open("wb") as stream,
    ):
        shutil.copyfileobj(response, stream, length=_CHUNK_SIZE)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dest",
        type=Path,
        default=Path("tools") / "structurizr" / STRUCTURIZR_WAR_FILENAME,
        help="Destination path for the WAR",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Download again even when a valid WAR already exists",
    )
    args = parser.parse_args()
    destination: Path = args.dest
    expected = STRUCTURIZR_WAR_SHA256.upper()

    if destination.is_file() and not args.force:
        if _sha256(destination) == expected:
            destination.chmod(0o644)
            sys.stdout.write(
                f"Structurizr {STRUCTURIZR_VERSION} WAR already present and verified.\n"
            )
            return
        sys.stderr.write("Existing WAR does not match the pinned SHA-256; use --force.\n")
        raise SystemExit(1)

    destination.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        dir=destination.parent,
        suffix=".part",
    )
    os.close(descriptor)
    temporary_path = Path(temporary_name)
    try:
        _download(temporary_path)
        actual = _sha256(temporary_path)
        if actual != expected:
            sys.stderr.write(
                "Downloaded WAR does not match the pinned SHA-256; refusing to install.\n"
            )
            raise SystemExit(1)
        temporary_path.replace(destination)
        destination.chmod(0o644)
    finally:
        temporary_path.unlink(missing_ok=True)

    sys.stdout.write(
        f"Installed Structurizr {STRUCTURIZR_VERSION} WAR at {destination} (SHA-256 {expected}).\n"
    )


if __name__ == "__main__":
    main()
