"""Download a verified release asset and place its tree on the stick."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
import logging
from pathlib import Path
import shutil
from typing import Protocol

from cursor_portable.download.http_client import UrllibClient
from cursor_portable.failure import Failure
from cursor_portable.models import HostSystem

LOGGER = logging.getLogger(__name__)

Progress = Callable[[str], None]
ReleaseDocument = dict[str, object]
ChooseAsset = Callable[
    [ReleaseDocument, HostSystem, str],
    tuple[str, str] | Failure,
]
Checksum = Callable[[ReleaseDocument, str, Path], str | Failure]
LoadRelease = Callable[[UrllibClient, str, str], ReleaseDocument | Failure]
DetectArch = Callable[[], str | Failure]
FetchArchive = Callable[[HostSystem, str, Path, Progress | None], Path | Failure]
Unpack = Callable[[Path, Path], Failure | None]
LocateRoot = Callable[[Path], Path | Failure]
Announce = Callable[[Path, Progress | None], None]
MatchesTree = Callable[[Path], bool]


class HttpsDownload(Protocol):
    """Keyword signature shared with ``download_https``."""

    def __call__(
        self,
        url: str,
        destination: Path,
        *,
        minimum_bytes: int,
        expected_sha256: str | None = None,
        timeout: float = 1800.0,
        progress: Progress | None = None,
        progress_label: str | None = None,
    ) -> Failure | None:
        """Download one HTTPS URL."""
        ...


class DownloadCheck(Protocol):
    """Keyword signature shared with ``check_download``."""

    def __call__(
        self,
        path: Path,
        *,
        minimum_bytes: int,
        expected_sha256: str | None,
    ) -> Failure | None:
        """Refuse a short file or a hash mismatch."""
        ...


@dataclass(frozen=True)
class AssetRequest:
    """One verified file from a GitHub latest-release document."""

    code: str
    release_url: str
    system: HostSystem
    arch: str
    downloads: Path
    minimum_bytes: int
    progress_label: str
    progress: Progress | None
    client: UrllibClient
    choose: ChooseAsset
    checksum: Checksum
    download: HttpsDownload
    verify: DownloadCheck
    load_release: LoadRelease


@dataclass(frozen=True)
class TreeRequest:
    """How to recognize, fetch, and unpack one stick runtime."""

    title: str
    directory: str
    kept_progress: str
    downloading: str
    extracting: str
    extract_name: str
    create_extract_dir: bool
    matches: MatchesTree
    is_stale: MatchesTree
    announce_stale: Announce
    fetch: FetchArchive
    unpack: Unpack
    locate: LocateRoot


def report(progress: Progress | None, message: str) -> None:
    """Log a progress line and forward it to the wizard when one is attached."""
    LOGGER.info("%s", message)
    if progress is not None:
        progress(message)


def fetch_verified_asset(request: AssetRequest) -> Path | Failure:
    """Download the chosen release asset and require its SHA-256."""
    loaded = request.load_release(request.client, request.release_url, request.code)
    if isinstance(loaded, Failure):
        return loaded
    selected = request.choose(loaded, request.system, request.arch)
    if isinstance(selected, Failure):
        return selected
    name, url = selected
    expected = request.checksum(loaded, name, request.downloads)
    if isinstance(expected, Failure):
        return expected
    archive = request.downloads / name
    failure = _download_verified(request, url, archive, expected)
    if failure is not None:
        return failure
    return archive


def place_runtime_tree(
    request: TreeRequest,
    *,
    system: HostSystem,
    destination: Path,
    arch: str | None,
    progress: Progress | None,
    detect_arch: DetectArch,
) -> Failure | None:
    """Keep a matching tree, otherwise download it and copy it into place."""
    folder = destination / request.directory
    if request.matches(folder):
        LOGGER.info("Using the %s already in %s", request.title, folder)
        report(progress, request.kept_progress)
        return None
    if request.is_stale(folder):
        request.announce_stale(folder, progress)
    chosen = _chosen_arch(arch, detect_arch)
    if isinstance(chosen, Failure):
        return chosen
    report(progress, request.downloading)
    archive = request.fetch(
        system,
        chosen,
        destination / "downloads",
        progress,
    )
    if isinstance(archive, Failure):
        return archive
    extracted = destination / "downloads" / request.extract_name
    _prepare_extract(extracted, create=request.create_extract_dir)
    report(progress, request.extracting)
    unpacked = request.unpack(archive, extracted)
    if unpacked is not None:
        return unpacked
    root = request.locate(extracted)
    if isinstance(root, Failure):
        return root
    _replace_tree(folder, root)
    LOGGER.info("Installed portable %s in %s", request.title, folder)
    return None


def _download_verified(
    request: AssetRequest,
    url: str,
    archive: Path,
    expected: str,
) -> Failure | None:
    failure = request.download(
        url,
        archive,
        minimum_bytes=request.minimum_bytes,
        expected_sha256=expected,
        progress=request.progress,
        progress_label=request.progress_label,
    )
    if failure is not None:
        return failure
    return request.verify(
        archive,
        minimum_bytes=request.minimum_bytes,
        expected_sha256=expected,
    )


def _chosen_arch(arch: str | None, detect_arch: DetectArch) -> str | Failure:
    if arch:
        return arch
    return detect_arch()


def _prepare_extract(path: Path, *, create: bool) -> None:
    if path.exists():
        shutil.rmtree(path)
    if create:
        path.mkdir(parents=True)


def _replace_tree(folder: Path, root: Path) -> None:
    if folder.exists():
        shutil.rmtree(folder)
    shutil.copytree(root, folder)
