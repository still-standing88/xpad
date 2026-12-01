import hmac
import json
import platform
import re
import sys
import tempfile
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

import requests
from cryptography.exceptions import InvalidSignature

from app_info import APP_NAME, APP_VERSION, GITHUB_REPOSITORY
from core.update_signing import verify_signed_data
from public_key import PUBLIC_KEY_PEM


class UpdateError(RuntimeError):
    pass


class UpdateCancelled(UpdateError):
    pass


def version_tuple(value):
    if not isinstance(value, str) or not re.fullmatch(r"v?\d{1,5}\.\d{1,5}\.\d{1,5}", value, re.ASCII):
        raise UpdateError("Expected a stable three-part version, such as v1.2.3.")
    return tuple(map(int, value.removeprefix("v").split(".")))


PACKAGE_KINDS = {"windows": ("msi", "zip"), "macos": ("dmg",), "linux": ("tar.gz",)}


def release_platform():
    return {"win32": "windows", "darwin": "macos"}.get(sys.platform, sys.platform)


def release_architecture():
    machine = platform.machine().lower()
    if sys.maxsize <= 2**32 and sys.platform == "win32":
        return "x86"
    return {"amd64": "x64", "x86_64": "x64", "aarch64": "arm64"}.get(machine, machine)


def manifest_name(arch, target="windows"):
    return f"{target}-{arch}-manifest.json"


def package_name(version, arch, kind, target="windows"):
    return f"{APP_NAME}-{version}-{target}-{arch}.{kind}"


@dataclass(frozen=True)
class Package:
    name: str
    size: int
    sha256: str


@dataclass(frozen=True)
class Release:
    version: str
    packages: dict[str, Package]
    assets: dict[str, int]


class UpdateClient:
    def __init__(self, token="", repository=GITHUB_REPOSITORY, public_key=PUBLIC_KEY_PEM.encode()):
        self._root = f"https://api.github.com/repos/{repository}"
        self._repo = repository
        self._key = public_key
        self._headers = {"User-Agent": f"{APP_NAME}/{APP_VERSION}",
                         "Accept": "application/vnd.github+json"}
        if token:
            self._headers["Authorization"] = f"Bearer {token}"

    def _asset_response(self, name, asset_id, version):
        if "Authorization" in self._headers:
            url = f"{self._root}/releases/assets/{asset_id}"
            headers = {**self._headers, "Accept": "application/octet-stream"}
        else:
            url = f"https://github.com/{self._repo}/releases/download/v{version}/{name}"
            headers = {"User-Agent": self._headers["User-Agent"]}
        return requests.get(url, headers=headers, stream=True, timeout=(8, 20))

    @staticmethod
    def _check_cancel(cancel):
        if cancel and cancel.is_set():
            raise UpdateCancelled()

    def _small_asset(self, name, asset_id, version, limit, cancel):
        data = bytearray()
        with self._asset_response(name, asset_id, version) as response:
            response.raise_for_status()
            for chunk in response.iter_content(8192):
                self._check_cancel(cancel)
                data.extend(chunk)
                if len(data) > limit:
                    raise UpdateError(f"Release asset exceeds the size limit: {name}")
        return bytes(data)

    def check(self, current=APP_VERSION, arch=None, cancel=None, target=None):
        arch = arch or release_architecture()
        target = target or release_platform()
        self._check_cancel(cancel)
        with requests.get(f"{self._root}/releases/latest", headers=self._headers,
                          timeout=(8, 20)) as response:
            if response.status_code == 404:
                raise UpdateError("No published XPad release was found.")
            response.raise_for_status()
            metadata = response.json()
        self._check_cancel(cancel)
        tag = metadata.get("tag_name", "")
        if version_tuple(tag) <= version_tuple(current):
            return None
        version = tag.removeprefix("v")
        if tag != f"v{version}":
            raise UpdateError("The GitHub release tag must be prefixed with v.")
        assets = {asset["name"]: asset["id"] for asset in metadata.get("assets", [])
                  if isinstance(asset.get("id"), int) and isinstance(asset.get("name"), str)}
        name = manifest_name(arch, target)
        if name not in assets or f"{name}.sig" not in assets:
            raise UpdateError(f"No signed update manifest is available for {target} {arch}.")
        manifest = self._small_asset(name, assets[name], version, 64 * 1024, cancel)
        signature = self._small_asset(f"{name}.sig", assets[f"{name}.sig"], version, 4096, cancel)
        try:
            verify_signed_data(manifest, signature, self._key)
        except InvalidSignature as error:
            raise UpdateError("The update manifest has an invalid signature.") from error
        return self._read_manifest(manifest, version, arch, assets, target)

    def _read_manifest(self, data, version, arch, assets, target):
        manifest = json.loads(data)
        expected = {"schema": 1, "version": version, "platform": target,
                    "arch": arch, "repository": self._repo}
        if any(manifest.get(key) != value for key, value in expected.items()):
            raise UpdateError("The signed update does not match this release or platform.")
        packages = {}
        for kind, entry in manifest["packages"].items():
            if kind not in PACKAGE_KINDS.get(target, ()):
                continue
            name = package_name(version, arch, kind, target)
            size, digest = entry["size"], entry["sha256"]
            if (entry["name"] != name or name not in assets or type(size) is not int
                    or size <= 0 or not re.fullmatch(r"[a-f0-9]{64}", digest)):
                raise UpdateError(f"The signed release contains invalid package information: {name}")
            packages[kind] = Package(name, size, digest)
        if not packages:
            raise UpdateError("The signed release contains no compatible packages.")
        return Release(version, packages, assets)

    def download(self, release, kind, directory, cancel=None, progress=None):
        package = release.packages[kind]
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        destination = directory / package.name
        total = 0
        digest = sha256()
        with tempfile.NamedTemporaryFile(dir=directory, suffix=".part", delete=False) as output:
            temporary = Path(output.name)
            try:
                with self._asset_response(package.name, release.assets[package.name], release.version) as response:
                    response.raise_for_status()
                    for chunk in response.iter_content(128 * 1024):
                        self._check_cancel(cancel)
                        total += len(chunk)
                        if total > package.size:
                            raise UpdateError("The download exceeds the signed package size.")
                        output.write(chunk)
                        digest.update(chunk)
                        if progress:
                            progress(total, package.size)
                self._check_cancel(cancel)
                if total != package.size or not hmac.compare_digest(digest.hexdigest(), package.sha256):
                    raise UpdateError("The download does not match the signed SHA-256 checksum.")
                output.close()
                temporary.replace(destination)
            finally:
                output.close()
                temporary.unlink(missing_ok=True)
        return destination
