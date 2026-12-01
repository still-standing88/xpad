import subprocess
import sys
from pathlib import Path

from invoke.tasks import task

sys.path.insert(0, str(Path(__file__).parent / "src"))
from app_info import APP_NAME, APP_VERSION, APP_AUTHOR, APP_DESCRIPTION

ROOT = Path(__file__).parent
SRC_ENTRY = ROOT / "src" / "app.py"
OUTPUT_DIR = ROOT / "build" / "dist"
ICON_PATH = ROOT / "assets" / "icon.ico"


@task
def compile_assets(c):
    """Placeholder asset-compilation step.

    PlayForm compiled a Qt .qrc resource bundle via pyside6-rcc. XPad is a wxPython
    app that loads icons/images straight from the assets/ folder at runtime, so there
    is no resource-compilation step to run. Kept as a no-op task so `inv dev-install`
    and `inv compile` (which call it unconditionally) still work.
    """
    print("No asset compilation needed for XPad -- icons/images load directly from assets/.")


@task
def compile(c, target_platform=None, app_name=APP_NAME, version=APP_VERSION, compiler=None, debug_build=False):
    """Compile XPad to a standalone executable with Nuitka.

    Args:
        target_platform: informational only -- Nuitka always builds for the host
            platform it runs on, there is no cross-compilation. Accepted so callers
            (tasks.py) can pass it uniformly across platforms.
        app_name: overrides APP_NAME for the output filename/metadata.
        version: overrides APP_VERSION for the file/product version metadata.
        compiler: optional Nuitka backend hint, e.g. "mingw64" or "clang". Left
            unset to let Nuitka pick the platform default (MSVC on Windows).
        debug_build: if True, passes --debug to Nuitka and prints where to find the
            Nuitka build cache for inspecting generated .c/.o files.
    """
    if sys.platform != "win32" or (target_platform and target_platform.lower() != "windows"):
        raise ValueError("The standalone build is currently configured for Windows.")
    if version != APP_VERSION:
        raise ValueError("Set APP_VERSION in src/app_info.py before building this release.")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if debug_build:
        import os as _os
        cache = Path(_os.environ.get("LOCALAPPDATA", _os.environ.get("HOME", ""))) / "Nuitka" / "Nuitka" / "Cache"
        print(f"[debug] Nuitka build cache: {cache}")
        print("[debug] Pass --debug-build to inspect .c/.o files per module")

    args = [
        sys.executable,
        "-m", "nuitka",
        "--mode=standalone",
        "--windows-console-mode=disable",
        "--include-package=core",
        "--include-package=gui",
        "--output-dir=" + str(OUTPUT_DIR),
        "--output-filename=" + app_name + ".exe",
        "--company-name=" + APP_AUTHOR,
        "--product-name=" + app_name,
        "--file-version=" + version,
        "--product-version=" + version,
        "--file-description=" + APP_DESCRIPTION,
        "--copyright=" + APP_AUTHOR,
        "--assume-yes-for-downloads",
    ]

    if compiler:
        args.append(f"--{compiler}")

    if debug_build:
        args.append("--debug")

    if ICON_PATH.exists():
        args.append("--windows-icon-from-ico=" + str(ICON_PATH))
    else:
        print(f"No icon found at {ICON_PATH}; building without a custom icon.")

    args.append(str(SRC_ENTRY))

    print("Running:", " ".join(args))
    result = subprocess.run(args, cwd=str(ROOT / "src"))
    if result.returncode != 0:
        sys.exit(result.returncode)
    dist_dir = OUTPUT_DIR / (SRC_ENTRY.stem + ".dist")
    print(f"Build complete: {dist_dir / (app_name + '.exe')}")


if __name__ == "__main__":
    from invoke import Context
    compile(Context())
