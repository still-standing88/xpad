#!/usr/bin/env python3
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from core.update_signing import sign_file


def main():
    parser = argparse.ArgumentParser(description="Create a detached RSA-PSS/SHA-256 signature")
    parser.add_argument("--binary", "-b", required=True, type=Path)
    parser.add_argument("--key", "-k", required=True, type=Path)
    parser.add_argument("--output", "-o", required=True, type=Path)
    args = parser.parse_args()
    sign_file(args.binary, args.key, args.output)
    print(f"Signed {args.binary} -> {args.output}")


if __name__ == "__main__":
    main()
