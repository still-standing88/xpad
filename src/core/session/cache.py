import os
import time
import hashlib
from pathlib import Path
from typing import Optional
from core.util.functions import get_user_data_dir, ensure_dir, write_file_atomic, read_file_with_encoding


class Cache:
    _instance = None

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def __init__(self):
        self._cache_dir = get_user_data_dir() / "cache"
        ensure_dir(self._cache_dir)

    def _doc_to_hash(self, doc_path):
        return hashlib.md5(doc_path.encode("utf-8")).hexdigest()

    def _snapshot_path(self, doc_hash):
        return self._cache_dir / f"{doc_hash}.snapshot"

    def _meta_path(self, doc_hash):
        return self._cache_dir / f"{doc_hash}.meta"

    def save_snapshot(self, doc_path, content):
        h = self._doc_to_hash(doc_path)
        sp = self._snapshot_path(h)
        mp = self._meta_path(h)
        write_file_atomic(sp, content, encoding="utf-8")
        meta = f"{doc_path}\n{int(time.time())}"
        write_file_atomic(mp, meta, encoding="utf-8")

    def load_snapshot(self, doc_path):
        h = self._doc_to_hash(doc_path)
        sp = self._snapshot_path(h)
        if sp.exists():
            return read_file_with_encoding(sp, encoding="utf-8")
        return None

    def has_snapshot(self, doc_path):
        h = self._doc_to_hash(doc_path)
        return self._snapshot_path(h).exists()

    def discard_snapshot(self, doc_path):
        h = self._doc_to_hash(doc_path)
        sp = self._snapshot_path(h)
        mp = self._meta_path(h)
        metadata_removed = False
        try:
            mp.unlink(missing_ok=True)
            metadata_removed = True
        except OSError:
            pass
        try:
            sp.unlink(missing_ok=True)
        except OSError:
            return metadata_removed
        return True

    def clear_cache(self):
        for f in self._cache_dir.iterdir():
            if f.is_file():
                try:
                    f.unlink()
                except OSError:
                    pass

    def clean_old_snapshots(self, max_age_hours=24):
        now = time.time()
        max_age_seconds = max_age_hours * 3600
        for f in self._cache_dir.iterdir():
            if f.is_file() and f.suffix == ".meta":
                try:
                    content = read_file_with_encoding(f, encoding="utf-8")
                    lines = content.strip().split("\n")
                    if len(lines) >= 2:
                        ts = int(lines[1])
                        if now - ts > max_age_seconds:
                            h = f.stem
                            sp = self._snapshot_path(h)
                            if sp.exists():
                                sp.unlink()
                            f.unlink()
                except (OSError, ValueError, IndexError):
                    pass

    def get_all_snapshots(self):
        snapshots = []
        for f in self._cache_dir.iterdir():
            if f.is_file() and f.suffix == ".meta":
                try:
                    content = read_file_with_encoding(f, encoding="utf-8")
                    lines = content.strip().split("\n")
                    if len(lines) >= 2:
                        doc_path = lines[0]
                        ts = int(lines[1])
                        h = f.stem
                        sp = self._snapshot_path(h)
                        if sp.exists():
                            snapshots.append({
                                "doc_path": doc_path,
                                "timestamp": ts,
                                "snapshot_path": str(sp),
                            })
                except (OSError, ValueError, IndexError):
                    pass
        return snapshots
