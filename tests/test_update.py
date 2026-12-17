from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path

import pytest

from mumacros.update import (
    GitHubUpdateClient,
    UpdateConfig,
    UpdateConfigurationError,
    UpdateIntegrityError,
    version_key,
)


class FakeResponse(io.BytesIO):
    def __init__(self, value: bytes, headers=None):
        super().__init__(value)
        self.headers = headers or {}

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        self.close()


def test_version_parser_orders_prereleases_before_stable():
    assert version_key("0.5a1") < version_key("0.5b")
    assert version_key("v0.5b") < version_key("0.5rc1")
    assert version_key("0.5rc1") < version_key("0.5")
    assert version_key("0.5") < version_key("0.5.1")
    assert version_key("0.5.1") < version_key("0.6b")


def test_version_parser_rejects_unexpected_tags():
    with pytest.raises(ValueError):
        version_key("latest")


def test_config_load_validates_repository_and_supports_environment_override(tmp_path, monkeypatch):
    config_path = tmp_path / "update_config.json"
    config_path.write_text(json.dumps({
        "github_repository": "OWNER/REPOSITORY",
        "include_prereleases": False,
        "installer_asset": "MuMacros-Setup.exe",
        "request_timeout": 999,
    }), encoding="utf-8")
    with pytest.raises(UpdateConfigurationError):
        UpdateConfig.load(config_path)

    monkeypatch.setenv("MUMACROS_GITHUB_REPOSITORY", "example/mumacros")
    config = UpdateConfig.load(config_path)
    assert config.repository == "example/mumacros"
    assert config.include_prereleases is False
    assert config.request_timeout == 60.0


def test_config_rejects_path_like_installer_asset(tmp_path, monkeypatch):
    monkeypatch.delenv("MUMACROS_GITHUB_REPOSITORY", raising=False)
    path = tmp_path / "update_config.json"
    path.write_text(json.dumps({
        "github_repository": "example/mumacros",
        "installer_asset": "../setup.exe",
    }), encoding="utf-8")
    with pytest.raises(UpdateConfigurationError):
        UpdateConfig.load(path)


def _release(tag: str, *, prerelease=False, digest=None):
    asset = {
        "name": "MuMacros-Setup.exe",
        "browser_download_url": "https://github.com/example/mumacros/releases/download/v1/MuMacros-Setup.exe",
        "size": 4,
    }
    if digest:
        asset["digest"] = f"sha256:{digest}"
    return {
        "tag_name": tag,
        "name": f"MuMacros {tag}",
        "body": "Release notes",
        "html_url": f"https://github.com/example/mumacros/releases/tag/{tag}",
        "published_at": "2026-12-17T00:00:00Z",
        "draft": False,
        "prerelease": prerelease,
        "assets": [asset],
    }


def test_check_selects_latest_semver_and_reports_installer(monkeypatch):
    config = UpdateConfig("example/mumacros", include_prereleases=True)
    client = GitHubUpdateClient(config, current_version="0.5b")
    payload = json.dumps([
        _release("v0.5"),
        _release("v0.6b1", prerelease=True),
        _release("v0.5b"),
    ]).encode()
    monkeypatch.setattr(
        "mumacros.update.urllib.request.urlopen",
        lambda request, timeout, **kwargs: FakeResponse(payload),
    )
    result = client.check_for_updates()
    assert result.update_available is True
    assert result.latest_release.tag_name == "v0.6b1"
    assert result.installer_asset.name == "MuMacros-Setup.exe"


def test_check_can_exclude_prereleases(monkeypatch):
    config = UpdateConfig("example/mumacros", include_prereleases=False)
    client = GitHubUpdateClient(config, current_version="0.5b")
    payload = json.dumps([
        _release("v0.6b1", prerelease=True),
        _release("v0.5"),
    ]).encode()
    monkeypatch.setattr(
        "mumacros.update.urllib.request.urlopen",
        lambda request, timeout, **kwargs: FakeResponse(payload),
    )
    result = client.check_for_updates()
    assert result.latest_release.tag_name == "v0.5"
    # A stable 0.5 release sorts after the 0.5 beta currently installed.
    assert result.update_available is True


def test_download_installer_verifies_digest_and_writes_file(tmp_path, monkeypatch):
    content = b"test"
    checksum = hashlib.sha256(content).hexdigest()
    config = UpdateConfig("example/mumacros")
    client = GitHubUpdateClient(config, current_version="0.5b")
    payload = json.dumps([_release("v0.6", digest=checksum)]).encode()
    responses = [FakeResponse(payload), FakeResponse(content)]

    def fake_urlopen(_request, timeout, **kwargs):
        return responses.pop(0)

    monkeypatch.setattr("mumacros.update.urllib.request.urlopen", fake_urlopen)
    result = client.check_for_updates()
    saved = client.download_installer(result.latest_release, tmp_path)
    assert saved.read_bytes() == content
    assert saved.name == "MuMacros-Setup.exe"


def test_download_discards_integrity_mismatch(tmp_path, monkeypatch):
    content = b"bad!"
    config = UpdateConfig("example/mumacros")
    client = GitHubUpdateClient(config, current_version="0.5b")
    payload = json.dumps([_release("v0.6", digest="0" * 64)]).encode()
    responses = [FakeResponse(payload), FakeResponse(content)]
    monkeypatch.setattr(
        "mumacros.update.urllib.request.urlopen",
        lambda _request, timeout, **kwargs: responses.pop(0),
    )
    result = client.check_for_updates()
    with pytest.raises(UpdateIntegrityError):
        client.download_installer(result.latest_release, tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_download_can_use_release_checksum_manifest(tmp_path, monkeypatch):
    content = b"test"
    checksum = hashlib.sha256(content).hexdigest()
    config = UpdateConfig("example/mumacros")
    client = GitHubUpdateClient(config, current_version="0.5b")
    release = _release("v0.6")
    release["assets"].append({
        "name": "SHA256SUMS.txt",
        "browser_download_url": "https://github.com/example/mumacros/releases/download/v1/SHA256SUMS.txt",
        "size": 90,
    })
    payload = json.dumps([release]).encode()
    manifest = f"{checksum}  MuMacros-Setup.exe\n".encode()
    responses = [FakeResponse(payload), FakeResponse(manifest), FakeResponse(content)]
    monkeypatch.setattr(
        "mumacros.update.urllib.request.urlopen",
        lambda _request, timeout, **kwargs: responses.pop(0),
    )
    result = client.check_for_updates()
    saved = client.download_installer(result.latest_release, tmp_path)
    assert saved.read_bytes() == content


def test_urlopen_uses_certifi_ca_bundle_when_available(monkeypatch):
    import certifi

    monkeypatch.delenv("SSL_CERT_FILE", raising=False)
    config = UpdateConfig("example/mumacros")
    client = GitHubUpdateClient(config, current_version="0.6.1")
    sentinel_context = object()
    observed = {}

    def fake_context(*, cafile):
        observed["cafile"] = cafile
        return sentinel_context

    monkeypatch.setattr("mumacros.update.ssl.create_default_context", fake_context)

    def fake_urlopen(request, timeout, context):
        observed["context"] = context
        observed["timeout"] = timeout
        return FakeResponse(b"{}")

    monkeypatch.setattr("mumacros.update.urllib.request.urlopen", fake_urlopen)
    client._urlopen(client._request("https://api.github.com/test"))
    assert observed["cafile"] == certifi.where()
    assert observed["context"] is sentinel_context
    assert observed["timeout"] == config.request_timeout
