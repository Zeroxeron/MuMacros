"""GitHub Releases update checking and verified installer downloads.

The updater is deliberately user-initiated. It never replaces a running
executable or starts an installer without an explicit user action.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
import ssl
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .version import CURRENT_VERSION

_API_ROOT = "https://api.github.com/repos/{repository}/releases?per_page=30"
_GITHUB_REPOSITORY_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
_VERSION_RE = re.compile(
    r"^v?(?P<major>\d+)\.(?P<minor>\d+)"
    r"(?:\.(?P<patch>\d+))?"
    r"(?P<stage>alpha|a|beta|b|rc)?(?P<stage_number>\d*)$",
    re.IGNORECASE,
)
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$", re.IGNORECASE)
_MAX_DOWNLOAD_BYTES = 1024 * 1024 * 1024


class UpdateError(RuntimeError):
    """Base error for update configuration, network, and integrity failures."""


class UpdateConfigurationError(UpdateError):
    """The update feed is not configured correctly."""


class UpdateIntegrityError(UpdateError):
    """A downloaded update could not be authenticated with a checksum."""


@dataclass(frozen=True)
class UpdateConfig:
    repository: str
    include_prereleases: bool = True
    installer_asset: str = "MuMacros-Setup.exe"
    request_timeout: float = 10.0

    @classmethod
    def load(cls, path: str | Path) -> "UpdateConfig":
        config_path = Path(path)
        try:
            raw = json.loads(config_path.read_text(encoding="utf-8"))
        except FileNotFoundError as exc:
            raise UpdateConfigurationError(
                f"Update configuration is missing: {config_path}"
            ) from exc
        except (OSError, json.JSONDecodeError) as exc:
            raise UpdateConfigurationError(
                f"Unable to read update configuration: {exc}"
            ) from exc
        if not isinstance(raw, dict):
            raise UpdateConfigurationError("Update configuration must be a JSON object")

        repository = os.environ.get("MUMACROS_GITHUB_REPOSITORY", "").strip()
        if not repository:
            repository = str(raw.get("github_repository", "")).strip()
        if (
            not repository
            or repository.upper() == "OWNER/REPOSITORY"
            or not _GITHUB_REPOSITORY_RE.fullmatch(repository)
        ):
            raise UpdateConfigurationError(
                "Set 'github_repository' in update_config.json to your public "
                "GitHub repository in OWNER/REPOSITORY form."
            )

        installer_asset = str(raw.get("installer_asset", "MuMacros-Setup.exe")).strip()
        if (
            not installer_asset
            or Path(installer_asset).name != installer_asset
            or "/" in installer_asset
            or "\\" in installer_asset
        ):
            raise UpdateConfigurationError("installer_asset must be a plain file name")

        try:
            timeout = float(raw.get("request_timeout", 10.0))
        except (TypeError, ValueError):
            timeout = 10.0
        timeout = min(60.0, max(2.0, timeout))
        include_prereleases = raw.get("include_prereleases", True)
        if not isinstance(include_prereleases, bool):
            include_prereleases = True
        return cls(
            repository=repository,
            include_prereleases=include_prereleases,
            installer_asset=installer_asset,
            request_timeout=timeout,
        )


@dataclass(frozen=True)
class ReleaseAsset:
    name: str
    download_url: str
    size: int
    sha256: str | None = None


@dataclass(frozen=True)
class ReleaseInfo:
    version: str
    tag_name: str
    title: str
    body: str
    release_url: str
    published_at: str
    prerelease: bool
    assets: tuple[ReleaseAsset, ...]

    def find_asset(self, name: str) -> ReleaseAsset | None:
        return next((asset for asset in self.assets if asset.name == name), None)


@dataclass(frozen=True)
class UpdateCheckResult:
    current_version: str
    latest_release: ReleaseInfo
    update_available: bool
    installer_asset: ReleaseAsset | None


class GitHubUpdateClient:
    """Read public GitHub releases and download checksum-verified installers."""

    def __init__(self, config: UpdateConfig, current_version: str = CURRENT_VERSION):
        self.config = config
        self.current_version = current_version

    @classmethod
    def from_file(
        cls, path: str | Path, current_version: str = CURRENT_VERSION
    ) -> "GitHubUpdateClient":
        return cls(UpdateConfig.load(path), current_version=current_version)

    def check_for_updates(self) -> UpdateCheckResult:
        url = _API_ROOT.format(
            repository=urllib.parse.quote(self.config.repository, safe="/")
        )
        payload = self._read_json(url)
        if not isinstance(payload, list):
            raise UpdateError("GitHub returned an unexpected releases response")

        candidates: list[tuple[tuple[int, int, int, int, int], ReleaseInfo]] = []
        for raw in payload:
            if not isinstance(raw, dict) or raw.get("draft"):
                continue
            tag = str(raw.get("tag_name", "")).strip()
            try:
                key = version_key(tag)
            except ValueError:
                continue
            # Respect both GitHub's release flag and the prerelease marker in
            # the semantic tag (e.g. v0.6b1), whichever is more restrictive.
            prerelease = bool(raw.get("prerelease", False)) or key[3] < 3
            if prerelease and not self.config.include_prereleases:
                continue
            release_url = str(raw.get("html_url", ""))
            parsed_release_url = urllib.parse.urlparse(release_url)
            if parsed_release_url.scheme != "https" or parsed_release_url.hostname != "github.com":
                continue

            assets: list[ReleaseAsset] = []
            for item in raw.get("assets", []):
                if not isinstance(item, dict):
                    continue
                name = str(item.get("name", ""))
                download_url = str(item.get("browser_download_url", ""))
                parsed_download_url = urllib.parse.urlparse(download_url)
                if (
                    not name
                    or Path(name).name != name
                    or parsed_download_url.scheme != "https"
                    or parsed_download_url.hostname != "github.com"
                ):
                    continue
                size = item.get("size", 0)
                try:
                    size = max(0, int(size))
                except (TypeError, ValueError):
                    size = 0
                digest = item.get("digest")
                sha256 = None
                if isinstance(digest, str) and digest.lower().startswith("sha256:"):
                    candidate_hash = digest.split(":", 1)[1].lower()
                    if _SHA256_RE.fullmatch(candidate_hash):
                        sha256 = candidate_hash
                assets.append(ReleaseAsset(name, download_url, size, sha256))

            info = ReleaseInfo(
                version=tag.removeprefix("v"),
                tag_name=tag,
                title=str(raw.get("name") or tag),
                body=str(raw.get("body") or ""),
                release_url=release_url,
                published_at=str(raw.get("published_at") or ""),
                prerelease=prerelease,
                assets=tuple(assets),
            )
            candidates.append((key, info))

        if not candidates:
            raise UpdateError(
                "No valid published releases were found in the configured repository."
            )
        latest = max(candidates, key=lambda candidate: candidate[0])[1]
        installer = latest.find_asset(self.config.installer_asset)
        return UpdateCheckResult(
            current_version=self.current_version,
            latest_release=latest,
            update_available=version_key(latest.tag_name) > version_key(self.current_version),
            installer_asset=installer,
        )

    def download_installer(
        self, release: ReleaseInfo, destination_directory: str | Path
    ) -> Path:
        """Download the configured installer and verify its SHA-256 digest.

        The digest comes from GitHub's release-asset metadata when available,
        otherwise from a SHA256SUMS.txt asset attached to the same release.
        An unverified executable is never written to the destination.
        """
        asset = release.find_asset(self.config.installer_asset)
        if asset is None:
            raise UpdateError(
                f"Release {release.tag_name} does not contain "
                f"{self.config.installer_asset}."
            )
        expected_hash = asset.sha256
        if expected_hash is None:
            expected_hash = self._hash_from_manifest(release, asset.name)
        if not expected_hash or not _SHA256_RE.fullmatch(expected_hash):
            raise UpdateIntegrityError(
                "The release does not provide a usable SHA-256 checksum. "
                "Open the release page and download it manually instead."
            )

        directory = Path(destination_directory)
        directory.mkdir(parents=True, exist_ok=True)
        destination = directory / asset.name
        fd, temporary_name = tempfile.mkstemp(
            prefix=f".{asset.name}.", suffix=".download", dir=directory
        )
        digest = hashlib.sha256()
        written = 0
        try:
            request = self._request(asset.download_url, binary=True)
            with os.fdopen(fd, "wb") as output, self._urlopen(request) as response:
                content_length = response.headers.get("Content-Length")
                if content_length:
                    try:
                        if int(content_length) > _MAX_DOWNLOAD_BYTES:
                            raise UpdateError("Installer exceeds the 1 GiB download limit")
                    except ValueError:
                        pass
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    written += len(chunk)
                    if written > _MAX_DOWNLOAD_BYTES:
                        raise UpdateError("Installer exceeds the 1 GiB download limit")
                    digest.update(chunk)
                    output.write(chunk)
                output.flush()
                os.fsync(output.fileno())
            if asset.size and written != asset.size:
                raise UpdateIntegrityError(
                    "Installer size does not match GitHub release metadata."
                )
            actual_hash = digest.hexdigest()
            if actual_hash.lower() != expected_hash.lower():
                raise UpdateIntegrityError(
                    "Installer SHA-256 mismatch; the downloaded file was discarded."
                )
            os.replace(temporary_name, destination)
            return destination
        except Exception:
            try:
                os.close(fd)
            except OSError:
                pass
            try:
                os.unlink(temporary_name)
            except OSError:
                pass
            raise

    def _hash_from_manifest(self, release: ReleaseInfo, asset_name: str) -> str | None:
        manifest = release.find_asset("SHA256SUMS.txt")
        if manifest is None:
            return None
        try:
            request = self._request(manifest.download_url)
            with self._urlopen(request) as response:
                raw = response.read(1024 * 1024 + 1)
            if len(raw) > 1024 * 1024:
                return None
            text = raw.decode("utf-8", errors="replace")
        except (OSError, urllib.error.URLError, UpdateError):
            return None
        for line in text.splitlines():
            parts = line.strip().split()
            if len(parts) >= 2 and parts[-1].lstrip("*") == asset_name:
                candidate = parts[0].lower()
                if _SHA256_RE.fullmatch(candidate):
                    return candidate
        return None

    def _read_json(self, url: str) -> Any:
        request = self._request(url)
        try:
            with self._urlopen(request) as response:
                payload = response.read(4 * 1024 * 1024 + 1)
            if len(payload) > 4 * 1024 * 1024:
                raise UpdateError("GitHub release response is unexpectedly large")
            return json.loads(payload.decode("utf-8"))
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                raise UpdateError(
                    "The configured GitHub repository or its releases could not be found."
                ) from exc
            if exc.code == 403:
                raise UpdateError(
                    "GitHub API rate limit reached. Try again later."
                ) from exc
            raise UpdateError(f"GitHub request failed (HTTP {exc.code}).") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise UpdateError(f"Unable to reach GitHub: {exc}") from exc
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise UpdateError("GitHub returned invalid JSON.") from exc

    def _urlopen(self, request: urllib.request.Request):
        """Open HTTPS requests with a portable, bundled CA trust store.

        Frozen Windows builds cannot reliably discover the host's Python CA
        bundle. ``certifi`` provides a predictable Mozilla CA bundle while
        retaining normal certificate and hostname verification.
        """
        try:
            import certifi
            ca_bundle = os.environ.get("SSL_CERT_FILE") or certifi.where()
            context = ssl.create_default_context(cafile=ca_bundle)
        except ImportError:
            context = ssl.create_default_context()
        return urllib.request.urlopen(
            request,
            timeout=self.config.request_timeout,
            context=context,
        )

    @staticmethod
    def _request(url: str, binary: bool = False) -> urllib.request.Request:
        headers = {
            "User-Agent": f"MuMacros-Updater/{CURRENT_VERSION}",
            "Accept": "application/octet-stream" if binary else "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        return urllib.request.Request(url, headers=headers)


def version_key(value: str) -> tuple[int, int, int, int, int]:
    """Parse versions like 0.5b, v0.5.1, 0.6rc1, or 1.0.0."""
    match = _VERSION_RE.fullmatch(str(value).strip())
    if not match:
        raise ValueError(f"Unsupported version string: {value!r}")
    stage = (match.group("stage") or "").lower()
    stage_rank = {
        "a": 0,
        "alpha": 0,
        "b": 1,
        "beta": 1,
        "rc": 2,
        "": 3,
    }[stage]
    return (
        int(match.group("major")),
        int(match.group("minor")),
        int(match.group("patch") or 0),
        stage_rank,
        int(match.group("stage_number") or 0),
    )
