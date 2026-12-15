#!/usr/bin/env python3
"""Install the pinned CookCLI release into the repo.

To upgrade, change VERSION and the checksums in ASSETS, then run `tools/check`: the
contract tests show whether the JSON that `mealwyrm` reads has changed.
"""

import argparse
import hashlib
import io
import platform
import sys
import tarfile
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from http.client import HTTPException
from pathlib import Path

VERSION = "0.43.0"


@dataclass(frozen=True)
class Asset:
    """One release archive."""

    name: str
    sha256: str

    @property
    def url(self) -> str:
        return f"https://github.com/cooklang/cookcli/releases/download/v{VERSION}/{self.name}"


# Keyed by (platform.system(), platform.machine()). The musl builds are static, so they
# do not depend on the server's glibc version.
ASSETS = {
    ("Linux", "aarch64"): Asset(
        f"cook-{VERSION}-linux-aarch64-musl.tar.gz",
        "39a03689942287799b2b5525fefa00233f3c3e1d1320767074c19672a52c0589",
    ),
    ("Linux", "x86_64"): Asset(
        f"cook-{VERSION}-linux-x86_64-musl.tar.gz",
        "3212cb61f96a334398c401814607586f9aa34d0528cfc5eb9dd73f65a757ab03",
    ),
}

# The version is in the path so that changing the pin makes the old binary count as
# missing.
COOK = Path(__file__).resolve().parent.parent / ".tools" / f"cookcli-{VERSION}" / "cook"


class InstallError(Exception):
    """A failure whose message is meant for the user."""


def asset_for(system: str, machine: str) -> Asset:
    """Return the archive for a platform; raise InstallError if it is unsupported."""
    try:
        return ASSETS[system, machine]
    except KeyError:
        supported = ", ".join(" ".join(key) for key in ASSETS)
        raise InstallError(
            f"no pinned CookCLI for {system} {machine}; supported platforms: {supported}"
        ) from None


def download(url: str) -> bytes:
    """Return the body at `url`; raise InstallError on any network failure."""
    try:
        with urllib.request.urlopen(url, timeout=60) as response:
            body: bytes = response.read()
            return body
    except (OSError, HTTPException) as error:
        raise InstallError(f"cannot download {url}: {error}") from error


def install(
    asset: Asset, target: Path, fetch: Callable[[str], bytes] = download
) -> None:
    """Put the `cook` binary from `asset` at `target`.

    Raises InstallError, leaving `target` untouched, if the archive's checksum is wrong.
    """
    archive = fetch(asset.url)
    actual = hashlib.sha256(archive).hexdigest()
    if actual != asset.sha256:
        raise InstallError(
            f"checksum mismatch for {asset.url}: expected {asset.sha256}, got {actual}"
        )
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        member = tar.extractfile("cook")
        if member is None:
            raise InstallError(f"{asset.name} has no regular file named cook")
        binary = member.read()
    target.parent.mkdir(parents=True, exist_ok=True)
    # Renamed into place so that an interrupted write never looks installed.
    partial = target.with_suffix(".partial")
    partial.write_bytes(binary)
    partial.chmod(0o755)
    partial.replace(target)


def ensure_installed(
    target: Path, *, offline: bool, fetch: Callable[[str], bytes] = download
) -> None:
    """Install CookCLI at `target` unless it is there; raise InstallError if that fails."""
    if target.exists():
        return
    if offline:
        raise InstallError(
            f"CookCLI {VERSION} is not installed and --offline forbids downloading it; "
            "run tools/check once online"
        )
    install(asset_for(platform.system(), platform.machine()), target, fetch)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Install the pinned CookCLI if it is missing."
    )
    parser.add_argument(
        "--offline", action="store_true", help="fail instead of downloading"
    )
    args = parser.parse_args()
    try:
        ensure_installed(COOK, offline=args.offline)
    except InstallError as error:
        print(f"install_cookcli: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
