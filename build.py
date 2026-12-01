import platform
import subprocess
import sys
from pathlib import Path

from invoke.tasks import task

ROOT = Path(__file__).resolve().parent
SRC_ENTRY = ROOT / "src" / "app.py"
OUTPUT_DIR = ROOT / "build" / "dist"
ICON_PATH = ROOT / "assets" / "icon.ico"

sys.path.insert(0, str(ROOT / "src"))
from app_info import APP_NAME, APP_VERSION, APP_PUBLISHER, APP_COPYRIGHT, APP_DESCRIPTION, APP_BUNDLE_ID


@task
def compile_assets(c):
    """Keep the existing Invoke entry point for assets loaded at runtime."""
    print("XPad has no assets to precompile.")


@task
def compile(c, target_platform=None, app_name=APP_NAME, version=APP_VERSION, compiler=None, debug_build=False):
    """Build a native Nuitka standalone distribution for the current host."""
    host = platform.system().lower()
    requested = target_platform.lower() if target_platform else host
    if host not in {"windows", "darwin", "linux"} or requested not in {host, "macos" if host == "darwin" else host}:
        raise ValueError(f"XPad must be built on the target OS (current host: {host}).")
    if version != APP_VERSION:
        raise ValueError("Set APP_VERSION in src/app_info.py before building this release.")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, str(ROOT / "scripts" / "translate_compile.py")], cwd=ROOT, check=True)

    name = f"{app_name}.exe" if host == "windows" else app_name
    mode = "app-dist" if host == "darwin" else "standalone"
    args = [
        sys.executable, "-m", "nuitka", f"--mode={mode}", "--lto=no",
        "--include-package=core", "--include-package=gui",
        f"--include-data-dir={ROOT / 'lang'}=lang",
        "--noinclude-data-files=lang/**/*.po", "--noinclude-data-files=lang/*.pot",
        f"--include-data-files={ROOT / 'LICENSE'}=LICENSE",
        f"--include-data-dir={ROOT / 'LICENSES'}=LICENSES",
        f"--output-dir={OUTPUT_DIR}", f"--output-filename={name}",
        f"--company-name={APP_PUBLISHER}", f"--product-name={app_name}",
        f"--file-version={version}", f"--product-version={version}",
        f"--file-description={APP_DESCRIPTION}", f"--copyright={APP_COPYRIGHT}",
        f"--report={OUTPUT_DIR / 'compilation-report.xml'}", "--assume-yes-for-downloads",
    ]
    if host == "windows":
        args.extend(["--windows-console-mode=disable", f"--windows-icon-from-ico={ICON_PATH}"])
    elif host == "darwin":
        args.extend([f"--macos-app-name={app_name}",
                     f"--macos-signed-app-name={APP_BUNDLE_ID}", f"--macos-app-version={version}"])
    if compiler:
        args.append(f"--{compiler}")
    if debug_build:
        args.append("--debug")

    subprocess.run([*args, str(SRC_ENTRY)], cwd=ROOT, check=True)


if __name__ == "__main__":
    from invoke import Context
    compile(Context())
