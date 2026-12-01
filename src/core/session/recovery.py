from core.session.cache import Cache


class Recovery:
    _instance = None

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def __init__(self):
        self._cache = Cache.get_instance()
        self._resolved = set()

    def get_recoverable_docs(self):
        snapshots = self._cache.get_all_snapshots()
        recoverable = []
        for snap in snapshots:
            if snap["doc_path"] not in self._resolved:
                recoverable.append({
                    "doc_path": snap["doc_path"],
                    "timestamp": snap["timestamp"],
                })
        return recoverable

    def recover(self, doc_path):
        content = self._cache.load_snapshot(doc_path)
        self._resolved.add(doc_path)
        return content

    def discard(self, doc_path):
        if not self._cache.discard_snapshot(doc_path):
            return False
        self._resolved.add(doc_path)
        return True
