import hashlib
import io
import os
import tarfile
from pathlib import Path

import pytest

from install_cookcli import (
    Asset,
    InstallError,
    asset_for,
    download,
    ensure_installed,
    install,
)


def archive_with(name: str, content: bytes) -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
        info = tarfile.TarInfo(name)
        info.size = len(content)
        tar.addfile(info, io.BytesIO(content))
    return buffer.getvalue()


ARCHIVE = archive_with("cook", b"binary")
ASSET = Asset("cook.tar.gz", hashlib.sha256(ARCHIVE).hexdigest())


def no_fetch(url: str) -> bytes:
    raise AssertionError(f"unexpected download of {url}")


def test_installs_an_executable(tmp_path: Path) -> None:
    target = tmp_path / "new" / "cook"
    install(ASSET, target, lambda url: ARCHIVE)
    assert target.read_bytes() == b"binary"
    assert os.access(target, os.X_OK)


def test_checksum_mismatch_installs_nothing(tmp_path: Path) -> None:
    target = tmp_path / "cook"
    with pytest.raises(InstallError, match="checksum mismatch") as error:
        install(ASSET, target, lambda url: archive_with("cook", b"tampered"))
    assert ASSET.sha256 in str(error.value)
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("machine", ["aarch64", "x86_64"])
def test_supported_platforms(machine: str) -> None:
    assert f"linux-{machine}-" in asset_for("Linux", machine).url


@pytest.mark.parametrize(
    ("system", "machine"), [("Darwin", "x86_64"), ("Linux", "riscv64")]
)
def test_unsupported_platform(system: str, machine: str) -> None:
    with pytest.raises(InstallError, match=f"no pinned CookCLI for {system} {machine}"):
        asset_for(system, machine)


def test_present_binary_is_kept(tmp_path: Path) -> None:
    target = tmp_path / "cook"
    target.write_bytes(b"present")
    ensure_installed(target, offline=False, fetch=no_fetch)
    assert target.read_bytes() == b"present"


def test_offline_without_binary(tmp_path: Path) -> None:
    with pytest.raises(InstallError, match="run tools/check once online"):
        ensure_installed(tmp_path / "cook", offline=True, fetch=no_fetch)


def test_failed_download(tmp_path: Path) -> None:
    with pytest.raises(InstallError, match="cannot download"):
        download((tmp_path / "missing").as_uri())
