import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import app_info


def paragraph(text, heading=False):
    escaped = []
    for char in text:
        if char in "\\{}":
            escaped.append("\\" + char)
        elif ord(char) > 127:
            escaped.append(f"\\u{ord(char)}?")
        else:
            escaped.append(char)
    lead = "\\~" * (len(text) - len(text.lstrip(" ")))
    size = "\\fs28\\b " if heading else "\\fs18 "
    return "\\pard\\sa45" + size + lead + "".join(escaped).lstrip(" ") + "\\b0\\par\n"


def build_rtf():
    notice = [
        f"{app_info.APP_NAME} - {app_info.APP_DESCRIPTION}",
        f"{app_info.APP_COPYRIGHT}. Published by {app_info.APP_PUBLISHER}.",
        "",
        "This program is free software: you can redistribute it and/or modify",
        "it under the terms of the GNU General Public License as published by",
        "the Free Software Foundation, either version 3 of the License, or",
        "(at your option) any later version.",
        "",
        "This program is distributed in the hope that it will be useful, but",
        "WITHOUT ANY WARRANTY; without even the implied warranty of",
        "MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.",
        "",
        f"Source code: {app_info.APP_WEBSITE}",
        f"Support: {app_info.APP_SUPPORT_EMAIL}",
        "",
    ]
    gpl = (ROOT / "LICENSE").read_text(encoding="utf-8").splitlines()
    mit = (ROOT / "LICENSES" / "MIT.txt").read_text(encoding="utf-8").splitlines()
    header = "{\\rtf1\\ansi\\ansicpg1252\\deff0{\\fonttbl{\\f0 Segoe UI;}}\\viewkind4\\uc1\\f0\n"
    body = paragraph(notice[0], heading=True)
    body += "".join(paragraph(line) for line in [*notice[1:], *gpl, "", "Original XPad MIT notice", *mit])
    return header + body + "}\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate the XPad MSI license from the repository licenses.")
    parser.add_argument("--output", type=Path, default=ROOT / "installer" / "windows" / "License.rtf")
    parser.add_argument("--metadata", action="store_true")
    args = parser.parse_args()
    args.output.write_text(build_rtf(), encoding="ascii", newline="\n")
    if args.metadata:
        print(json.dumps({
            "Name": app_info.APP_NAME,
            "Publisher": app_info.APP_PUBLISHER,
            "Version": app_info.APP_VERSION,
            "Description": app_info.APP_DESCRIPTION,
            "Website": app_info.APP_WEBSITE,
            "Support": app_info.APP_SUPPORT_EMAIL,
        }))
