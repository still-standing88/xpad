import codecs
import encodings
import json
import locale
import os
import sys
import tempfile
import shutil
from pathlib import Path
from datetime import datetime
from typing import Union, Optional

try:
    from charset_normalizer import detect
    from charset_normalizer.constant import IANA_SUPPORTED
except ImportError:
    import chardet as detect
    IANA_SUPPORTED = ("ascii", "utf_8", "utf_16", "utf_32", "latin_1")

from app_info import DATA_DIR_NAME


def get_user_data_dir() -> Path:
    home = Path.home()
    data_dir = home / DATA_DIR_NAME
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir


def write_json(path: Union[str, Path], data: dict) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(suffix=".tmp", dir=str(p.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
        os.replace(tmp_path, p)
    except Exception:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise


def load_json(path: Union[str, Path]) -> dict:
    p = Path(path)
    if not p.exists():
        return {}
    try:
        with open(p, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return {}


def get_supported_encodings() -> list:
    return sorted(IANA_SUPPORTED)


def normalize_encoding_name(name: Optional[str]) -> Optional[str]:
    if not name:
        return None
    candidate = encodings.normalize_encoding(name).lower()
    if candidate in IANA_SUPPORTED:
        return candidate
    try:
        canonical = codecs.lookup(name).name
    except LookupError:
        return None
    candidate = encodings.normalize_encoding(canonical).lower()
    if candidate in IANA_SUPPORTED:
        return candidate
    return None


def detect_os_default_encoding() -> str:
    try:
        raw = locale.getpreferredencoding(False)
    except Exception:
        raw = None
    normalized = normalize_encoding_name(raw)
    return normalized or "utf_8"


def detect_encoding(file_path: Union[str, Path]) -> str:
    p = Path(file_path)
    if not p.exists():
        return "utf-8"
    with open(p, "rb") as f:
        raw = f.read(65536)
    if not raw:
        return "utf-8"
    result = detect(raw)
    encoding = result.get("encoding", "utf-8")
    if encoding is None:
        encoding = "utf-8"
    try:
        "test".encode(encoding)
    except (LookupError, UnicodeEncodeError):
        encoding = "utf-8"
    return encoding


def read_file_with_encoding(file_path: Union[str, Path], encoding: Optional[str] = None) -> str:
    p = Path(file_path)
    if not p.exists():
        return ""
    if encoding is None:
        encoding = detect_encoding(p)
    try:
        with open(p, "r", encoding=encoding, errors="replace") as f:
            return f.read()
    except (LookupError, UnicodeDecodeError):
        with open(p, "r", encoding="utf-8", errors="replace") as f:
            return f.read()


def write_file_atomic(file_path: Union[str, Path], content: str, encoding: str = "utf-8") -> None:
    p = Path(file_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(suffix=".tmp", dir=str(p.parent))
    try:
        with os.fdopen(fd, "w", encoding=encoding) as f:
            f.write(content)
        shutil.move(tmp_path, str(p))
    except Exception:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise


def create_backup(file_path: Union[str, Path], backup_dir: str = "") -> None:
    p = Path(file_path)
    if not p.exists():
        return
    target_dir = Path(backup_dir) if backup_dir else p.parent
    target_dir.mkdir(parents=True, exist_ok=True)
    backup_path = target_dir / f"{p.name}.bak"
    shutil.copy2(str(p), str(backup_path))


def ensure_dir(path: Union[str, Path]) -> Path:
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def get_unique_filename(directory: Union[str, Path], base_name: str, extension: str) -> str:
    d = Path(directory)
    d.mkdir(parents=True, exist_ok=True)
    filename = f"{base_name}.{extension}" if not base_name.endswith(f".{extension}") else base_name
    if not (d / filename).exists():
        return filename
    counter = 1
    while True:
        filename = f"{base_name}_{counter}.{extension}"
        if not (d / filename).exists():
            return filename
        counter += 1


def format_timestamp(dt: Optional[datetime] = None, fmt: str = "%Y-%m-%d %H:%M:%S") -> str:
    if dt is None:
        dt = datetime.now()
    return dt.strftime(fmt)


def insert_time_date(fmt: str = "%Y-%m-%d %H:%M:%S") -> str:
    return datetime.now().strftime(fmt)


def deep_merge(base: dict, override: dict) -> dict:
    result = base.copy()
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def is_frozen() -> bool:
    return getattr(sys, "frozen", False) or "__compiled__" in globals()


def is_dev_mode() -> bool:
    return not is_frozen()


def get_app_path() -> str:
    if is_frozen():
        base_dir = Path(sys.argv[0]).resolve().parent
    else:
        base_dir = Path(__file__).resolve().parents[3]
    return str(base_dir)


def set_restart_flag(flag: bool) -> None:
    os.environ["XPAD_RESTART"] = "1" if flag else "0"


def get_restart_flag() -> bool:
    return os.environ.get("XPAD_RESTART", "0") == "1"


def restart_app() -> None:
    """Re-exec the current process in place (does not return)."""
    if is_frozen():
        os.execl(sys.executable, sys.executable, *sys.argv[1:])
    else:
        python = sys.executable
        os.execl(python, python, *sys.argv)
