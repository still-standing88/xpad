import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from app_info import APP_NAME, APP_VERSION, GITHUB_REPOSITORY
from core.update_signing import sha256_file, sign_file
from core.updates import manifest_name, package_name, version_tuple, windows_architecture
from public_key import PUBLIC_KEY_PEM


def _authenticode(path):
    certificate = os.environ.get("XPAD_SIGNTOOL_THUMBPRINT")
    if not certificate:
        return
    tool = os.environ.get("XPAD_SIGNTOOL", "signtool.exe")
    timestamp = os.environ.get("XPAD_SIGNTOOL_TIMESTAMP", "http://timestamp.digicert.com")
    subprocess.run([tool, "sign", "/sha1", certificate, "/fd", "SHA256", "/tr",
                    timestamp, "/td", "SHA256", str(path)], check=True)
    subprocess.run([tool, "verify", "/pa", str(path)], check=True)


def package_release(source, output, key_path, version=APP_VERSION):
    if sys.platform != "win32":
        raise ValueError("Windows packages must be built on Windows.")
    major, minor, patch = version_tuple(version)
    if version != APP_VERSION or major > 255 or minor > 255 or patch > 65535:
        raise ValueError("Use the version from src/app_info.py within MSI version limits.")
    source, output, key_path = map(lambda value: Path(value).resolve(), (source, output, key_path))
    if not (source / f"{APP_NAME}.exe").is_file():
        raise FileNotFoundError("Compile XPad before packaging the release.")
    if not key_path.is_file():
        raise FileNotFoundError("Pass the release private key with --key or XPAD_RELEASE_KEY.")
    output.mkdir(parents=True, exist_ok=True)
    arch = windows_architecture()
    with TemporaryDirectory(prefix="xpad-release-", dir=output) as staging:
        stage = Path(staging)
        manifest = stage / manifest_name(arch)
        signature = stage / f"{manifest.name}.sig"
        # Check the key before building the installer and archive.
        manifest.write_bytes(b"")
        sign_file(manifest, key_path, signature, PUBLIC_KEY_PEM.encode())
        app = stage / "app"
        shutil.copytree(source, app, ignore=shutil.ignore_patterns(
            "*.pdb", "*.crc32", "*.sha256", "*.sha512", "*.sig", "*-manifest.json"))
        shutil.copy2(ROOT / "LICENSE", app / "LICENSE")
        _authenticode(app / f"{APP_NAME}.exe")
        subprocess.run([
            "powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
            str(ROOT / "installer" / "windows" / "build-msi.ps1"), "-SourceDir", str(app),
            "-OutputDir", str(stage), "-Version", version, "-Architecture", arch,
        ], cwd=ROOT, check=True)
        installer = stage / package_name(version, arch, "msi")
        _authenticode(installer)
        archive = stage / package_name(version, arch, "zip")
        shutil.make_archive(str(archive.with_suffix("")), "zip", root_dir=app)
        packages = {
            kind: {"name": path.name, "size": path.stat().st_size, "sha256": sha256_file(path).hexdigest()}
            for kind, path in (("msi", installer), ("zip", archive))
        }
        manifest.write_text(json.dumps({
            "schema": 1, "version": version, "platform": "windows", "arch": arch,
            "repository": GITHUB_REPOSITORY, "packages": packages,
        }, indent=2) + "\n", encoding="utf-8")
        sign_file(manifest, key_path, signature, PUBLIC_KEY_PEM.encode())
        for path in (installer, archive, manifest, signature):
            published = path.replace(output / path.name)
            print(published)
