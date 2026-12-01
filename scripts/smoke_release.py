import argparse
import json
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("executable", type=Path)
    parser.add_argument("version")
    args = parser.parse_args()
    # WebView2 may briefly hold files after the Windows app has exited.
    with TemporaryDirectory(prefix="xpad-smoke-", ignore_cleanup_errors=os.name == "nt") as directory:
        home = Path(directory)
        result = home / "smoke.json"
        completed = subprocess.run([str(args.executable.resolve()), "--self-test", str(result)],
                                   env={**os.environ, "HOME": str(home), "USERPROFILE": str(home)},
                                   timeout=60)
        if result.is_file():
            print(result.read_text(encoding="utf-8"))
        completed.check_returncode()
        report = json.loads(result.read_text(encoding="utf-8"))
        if not report["passed"] or report["version"] != args.version or not report["frozen"]:
            raise SystemExit(f"Unexpected packaged smoke result: {report}")
