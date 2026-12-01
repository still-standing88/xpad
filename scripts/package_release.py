import argparse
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
from core.update_signing import sha256_file, sign_file, verify_signed_data
from core.updates import PACKAGE_KINDS, manifest_name, package_name, release_architecture, release_platform, version_tuple
from public_key import PUBLIC_KEY_PEM

DIST = ROOT / "build" / "dist"
RELEASE_TARGETS = (("windows", "x64"), ("macos", "x64"), ("macos", "arm64"), ("linux", "x64"))


def _authenticode(path):
    certificate = os.environ.get("XPAD_SIGNTOOL_THUMBPRINT")
    if not certificate:
        return
    tool = os.environ.get("XPAD_SIGNTOOL", "signtool.exe")
    timestamp = os.environ.get("XPAD_SIGNTOOL_TIMESTAMP", "http://timestamp.digicert.com")
    subprocess.run([tool, "sign", "/sha1", certificate, "/fd", "SHA256", "/tr",
                    timestamp, "/td", "SHA256", str(path)], check=True)
    subprocess.run([tool, "verify", "/pa", str(path)], check=True)


def _windows_packages(source, stage, version, arch):
    app = stage / "app"
    shutil.copytree(source, app, ignore=shutil.ignore_patterns("*.pdb"))
    _authenticode(app / f"{APP_NAME}.exe")
    subprocess.run([
        "powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
        str(ROOT / "installer" / "windows" / "build-msi.ps1"), "-SourceDir", str(app),
        "-OutputDir", str(stage), "-Version", version, "-Architecture", arch,
        "-Python", sys.executable,
    ], cwd=ROOT, check=True)
    installer = stage / package_name(version, arch, "msi")
    _authenticode(installer)
    archive = stage / package_name(version, arch, "zip")
    shutil.make_archive(str(archive.with_suffix("")), "zip", root_dir=app)


def _macos_package(source, stage, target_file):
    # Keep bundle contents intact after Nuitka applies its code signature.
    subprocess.run(["codesign", "--verify", "--deep", "--strict", str(source)], check=True)
    disk = stage / "disk"
    disk.mkdir()
    subprocess.run(["ditto", str(source), str(disk / f"{APP_NAME}.app")], check=True)
    (disk / "Applications").symlink_to("/Applications")
    subprocess.run(["hdiutil", "create", "-volname", APP_NAME, "-srcfolder", str(disk),
                    "-fs", "HFS+", "-format", "UDZO", str(target_file)], check=True)
    subprocess.run(["hdiutil", "verify", str(target_file)], check=True)


def build_packages(source, output, version=APP_VERSION):
    target, arch = release_platform(), release_architecture()
    major, minor, patch = version_tuple(version)
    if version != APP_VERSION or major > 255 or minor > 255 or patch > 65535:
        raise ValueError("Use the version from src/app_info.py within MSI version limits.")
    source, output = Path(source).resolve(), Path(output).resolve()
    if target not in PACKAGE_KINDS or not source.is_dir():
        raise ValueError(f"Unsupported platform or missing standalone build: {source}")
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="xpad-release-", dir=output) as staging:
        stage = Path(staging)
        if target == "windows":
            _windows_packages(source, stage, version, arch)
        elif target == "macos":
            _macos_package(source, stage, stage / package_name(version, arch, "dmg", target))
        else:
            archive = stage / package_name(version, arch, "tar.gz", target)
            # Archive a directory to keep the executable and its libraries together.
            shutil.make_archive(str(archive).removesuffix(".tar.gz"), "gztar",
                                root_dir=source.parent, base_dir=source.name)
        for kind in PACKAGE_KINDS[target]:
            name = package_name(version, arch, kind, target)
            path = (stage / name).replace(output / name)
            print(path)


def sign_packages(directory, key_path, targets, version=APP_VERSION):
    directory, key_path = Path(directory), Path(key_path)
    if not key_path.is_file():
        raise FileNotFoundError("Pass the release private key with --key or XPAD_RELEASE_KEY.")
    artifacts = {}
    for target, arch in targets:
        packages = {}
        for kind in PACKAGE_KINDS[target]:
            path = directory / package_name(version, arch, kind, target)
            if not path.is_file() or not path.stat().st_size:
                raise FileNotFoundError(f"Missing release artifact: {path}")
            packages[kind] = {"name": path.name, "size": path.stat().st_size,
                              "sha256": sha256_file(path).hexdigest()}
        artifacts[target, arch] = packages
    public_key = PUBLIC_KEY_PEM.encode()
    for (target, arch), packages in artifacts.items():
        with TemporaryDirectory(prefix="xpad-sign-", dir=directory) as staging:
            manifest = Path(staging) / manifest_name(arch, target)
            signature = manifest.with_suffix(".json.sig")
            manifest.write_text(json.dumps({
                "schema": 1, "version": version, "platform": target, "arch": arch,
                "repository": GITHUB_REPOSITORY, "packages": packages,
            }, indent=2) + "\n", encoding="utf-8", newline="\n")
            sign_file(manifest, key_path, signature, public_key)
            verify_signed_data(manifest.read_bytes(), signature.read_bytes(), public_key)
            manifest.replace(directory / manifest.name)
            signature.replace(directory / signature.name)


def package_release(source, output, key_path, version=APP_VERSION):
    if not Path(key_path).is_file():
        raise FileNotFoundError("Pass the release private key with --key or XPAD_RELEASE_KEY.")
    build_packages(source, output, version)
    sign_packages(output, key_path, [(release_platform(), release_architecture())], version)


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    package = commands.add_parser("package", help="Package the current platform's compiled app")
    package.add_argument("--output", type=Path, default=DIST / "release")
    sign = commands.add_parser("sign", help="Sign the complete cross-platform release")
    sign.add_argument("--output", type=Path, default=DIST / "release")
    sign.add_argument("--key", default=os.environ.get("XPAD_RELEASE_KEY"))
    args = parser.parse_args()
    if args.command == "package":
        source = DIST / ("app.app" if sys.platform == "darwin" else "app.dist")
        build_packages(source, args.output)
    else:
        if not args.key:
            parser.error("Pass --key or set XPAD_RELEASE_KEY.")
        sign_packages(args.output, args.key, RELEASE_TARGETS)


if __name__ == "__main__":
    main()
