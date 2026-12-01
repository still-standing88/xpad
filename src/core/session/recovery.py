import time
from typing import Optional, List
from core.session.cache import Cache
from core.util.functions import read_file_with_encoding


class Recovery:
    _instance = None

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def __init__(self):
        self._cache = Cache.get_instance()
        self._recovered = set()

    def get_recoverable_docs(self):
        snapshots = self._cache.get_all_snapshots()
        recoverable = []
        for snap in snapshots:
            if snap["doc_path"] not in self._recovered:
                recoverable.append({
                    "doc_path": snap["doc_path"],
                    "timestamp": snap["timestamp"],
                })
        return recoverable

    def recover(self, doc_path):
        content = self._cache.load_snapshot(doc_path)
        if content is not None:
            self._recovered.add(doc_path)
        return content

    def mark_recovered(self, doc_path):
        self._recovered.add(doc_path)

    def has_recovery_data(self):
        snapshots = self._cache.get_all_snapshots()
        return len(snapshots) > 0
